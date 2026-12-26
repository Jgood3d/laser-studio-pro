"""G-Code sending and background dialogue with GRBL, without Qt.

These classes and functions run in the caller's thread and report through functions passed at creation. Laser
Studio wraps them in QThreads (controllers/workers.py) that turn these calls into signals; the Compagnon will run
them in threading.Thread.
"""
import time

from laser_common.grbl.journal import exchange_logger
from laser_common.grbl.streaming import EMPTY, ERROR, OK, STATUS, CharacterCountingStream, classify, gcode_lines

# Même nom que laser_studio.core.debug_log.LOGGER_NAME : le journal de gravure de Laser Studio le capte.
log = exchange_logger("laser_studio.gravure")


def _ignore(*_args):
    """Default callback: nothing to report."""


def hold_then_reset(usb, ser, on_status=None, hold_timeout=3.0, poll_interval=0.2):
    """Stop the machine without losing its position, then empty GRBL:
    1. feed hold ("!"): deceleration without losing steps, laser off in laser mode ($32=1);
    2. wait for the complete stop (Hold:0, or Idle if there was nothing left to execute), `hold_timeout` s at most;
    3. soft reset (0x18): empties GRBL's buffer and turns the laser off.
    The reset happens even if the complete stop is not confirmed (or in case of ALARM). Return True if the complete
    stop was confirmed before the reset (reliable position). Takes the serial port lock itself.

    Args:
        usb: the `LaserUSBController`, for its lock and status parsing.
        ser: the open serial port.
        on_status: called with (state, x, y, z) for each report, None to ignore them.
        hold_timeout: longest wait for the complete stop, in seconds.
        poll_interval: seconds between two status requests.

    Returns:
        True if the complete stop was confirmed.
    """
    on_status = on_status or _ignore
    stopped = False
    try:
        with usb._lock:
            ser.write(b'!')
        deadline = time.time() + hold_timeout
        last_poll = 0.0
        while not stopped and time.time() < deadline:
            with usb._lock:
                now = time.time()
                if now - last_poll >= poll_interval:
                    ser.write(b'?')
                    last_poll = now
                while ser.in_waiting > 0:
                    resp = ser.readline().decode('utf-8', errors='ignore').strip()
                    if resp.startswith('<'):
                        parsed = usb.update_last_status(resp)
                        if parsed:
                            on_status(*parsed)
                        if resp.startswith(('<Hold:0', '<Idle')):
                            stopped = True
                    if resp.startswith(('ALARM', '<Alarm')):
                        deadline = 0      # GRBL s'est déjà arrêté seul, position non garantie
            time.sleep(0.02)
        with usb._lock:
            ser.write(b'\x18')
    except Exception:
        log.warning("Arrêt de la machine : séquence d'arrêt interrompue", exc_info=True)
        stopped = False
    return stopped


class GcodeStreamer:
    """Sequential sending of the G-Code to GRBL: reads and writes on the port, at the right pace. What to send and
    what the replies mean is in streaming.py (CharacterCountingStream, classify).

    Without Qt: run() executes in the caller's thread (QThread in Laser Studio, threading.Thread in the Compagnon)
    and reports through the functions passed at creation, called from that thread:

    - on_progress(sent, total);
    - on_log(text): messages for the console;
    - on_status(state, x, y, z): position during the job (NaN: unknown), from the GRBL status reports ("<...>")
      obtained through "?" requests sent by this same sending (see _status_poll_interval), so as never to fight
      over the serial port with another thread;
    - on_connection_lost(): probable disconnection (USB unplugged);
    - on_lines_sent(lines): lines sent, in batches (at most ~10 calls per second, see _flush_sent_lines: one call
      per line would swamp the interface on a long job);
    - on_lines_acked(n): lines accepted by GRBL ("ok" received), at the same pace.

    `since` (usb.last_reset noted by the caller before its checks): a reset requested since then stops the sending,
    even if it arrived before the sending was known to the emergency stop.

    `error_stop_text`: console message after the machine was stopped on a GRBL error (translated by the caller).
    """
    SENT_LINES_INTERVAL = 0.1

    def __init__(self, usb_controller, gcode_text, *, on_progress=None, on_log=None, on_status=None,
                 on_connection_lost=None, on_lines_sent=None, on_lines_acked=None, error_stop_text="", since=None):
        self.usb = usb_controller
        self._since = since
        self.on_progress = on_progress or _ignore
        self.on_log = on_log or _ignore
        self.on_status = on_status or _ignore
        self.on_connection_lost = on_connection_lost or _ignore
        self.on_lines_sent = on_lines_sent or _ignore
        self.on_lines_acked = on_lines_acked or _ignore
        self.error_stop_text = error_stop_text
        self.stream = CharacterCountingStream(gcode_lines(gcode_text))
        self.lines = self.stream.lines
        self.is_running = True
        self._stopped_by_user = False
        # Secondes entre deux requêtes '?' pendant le job : 5 par seconde (limite conseillée par GRBL),
        # pour que le point rouge de l'aperçu 2D suive la tête sans à-coups.
        self._status_poll_interval = 0.2
        # Fin de job : GRBL répond « ok » dès qu'il a ACCEPTÉ une ligne, pas
        # quand le mouvement est terminé. Après le dernier « ok », on attend
        # donc que la machine repasse à l'état Idle avant d'annoncer la fin.
        self._idle_poll_interval = 0.2    # secondes entre deux requêtes '?' pendant l'attente
        self._idle_reply_timeout = 8.0    # aucun rapport de statut pendant ce délai : liaison considérée perdue
        # Arrêt de la machine sur erreur GRBL (voir _stop_machine_after_error).
        self._hold_timeout = 3.0          # délai maxi pour que le feed hold soit complet (Hold:0)
        self.stopped_on_error = False     # True si la machine a été arrêtée suite à une erreur GRBL
        self.position_lost = False        # True si ce reset a eu lieu machine encore en mouvement
        self._sent_batch = []
        self._last_sent_emit = 0.0
        self._acked_emitted = 0

    @property
    def acked(self):
        """"ok" received since the start of the job."""
        return self.stream.acked

    @property
    def stopped_by_user(self):
        """True if the sending was stopped by the user (Reset, emergency stop)."""
        return self._stopped_by_user

    def _flush_sent_lines(self, force=False):
        """Emit the sent lines and the number of "ok" received since the last emission (every SENT_LINES_INTERVAL s,
        or right away if `force`).

        Args:
            force: emit even if `SENT_LINES_INTERVAL` has not elapsed.
        """
        now = time.time()
        if not force and now - self._last_sent_emit < self.SENT_LINES_INTERVAL:
            return
        if self._sent_batch:
            self.on_lines_sent(self._sent_batch)
            self._sent_batch = []
        if self.acked != self._acked_emitted:
            self.on_lines_acked(self.acked)
            self._acked_emitted = self.acked
        # Avancement au même rythme : à chaque tour de boucle (~1000 par seconde), il encombrait l'interface.
        self.on_progress(self.stream.next_index, self.stream.total)
        self._last_sent_emit = now

    def stop(self):
        """Ask for the sending to stop; run() will not count it as a clean end."""
        log.info("Streamer : arrêt demandé par l'utilisateur")
        self.is_running = False
        self._stopped_by_user = True

    def _stop_machine_after_error(self, ser):
        """GRBL has just refused a line (error:N): it nevertheless goes on executing the lines already accepted in its
        buffer (up to 127 characters: moves, laser on...). The machine is therefore stopped (hold_then_reset). If
        the complete stop is not confirmed in time (or in case of ALARM), the position is considered lost
        (position_lost): homing will be offered again. Must be called OUTSIDE the serial port lock (it takes it
        itself).

        Args:
            ser: the open serial port.
        """
        self.stopped_on_error = True
        stopped = hold_then_reset(self.usb, ser, self.on_status, self._hold_timeout, self._idle_poll_interval)
        self.position_lost = not stopped
        self.on_log(self.error_stop_text)

    def _wait_until_idle(self, ser):
        """Wait for GRBL to reach the Idle state (planner empty, no more movement). As long as the machine is moving
        (Run, Hold, Jog...) the wait has no time limit: a slow last move can be long, and the user keeps control
        (Reset/Stop). Return True if Idle is reached; False in case of alarm, requested stop or if GRBL stops
        replying. Raise an exception if the port closes.

        Args:
            ser: the open serial port.

        Returns:
            True if Idle is reached.

        Raises:
            Exception: the port is closed.
        """
        last_poll = 0.0
        last_reply = time.time()
        last_logged_state = None
        log.info("Streamer : tous les « ok » reçus, attente de l'état Idle")
        while self.is_running:
            state = None
            with self.usb._lock:
                if not (ser and ser.is_open):
                    raise Exception("Connexion perdue")
                now = time.time()
                if now - last_poll >= self._idle_poll_interval:
                    try:
                        ser.write(b'?')
                    except Exception:   # plusieurs fois par seconde : la coupure est vue au tour suivant
                        pass
                    last_poll = now
                while ser.in_waiting > 0:
                    resp = ser.readline().decode('utf-8', errors='ignore').strip()
                    log.debug("RX (attente Idle) %r", resp)
                    if resp.startswith('<'):
                        parsed = self.usb.update_last_status(resp)
                        if parsed:
                            last_reply = time.time()
                            state = parsed[0]
                            self.on_status(*parsed)
                    elif resp.startswith(('ALARM', 'error')):
                        log.error("Streamer : %s pendant l'attente de Idle", resp)
                        self.on_log(f"!!! ERREUR GRBL : {resp}")
                        return False
            if state is not None and state != last_logged_state:
                log.info("Streamer : état GRBL %s", state)
                last_logged_state = state
            if state == 'Idle':
                return True
            if state == 'Alarm':
                self.on_log("!!! GRBL en état ALARM à la fin du job")
                return False
            if time.time() - last_reply > self._idle_reply_timeout:
                log.error("Streamer : aucun rapport de statut depuis %.1f s (attente de Idle)",
                          self._idle_reply_timeout)
                self.on_log("!!! GRBL ne répond plus (attente de la fin du mouvement)")
                return False
            time.sleep(0.02)
        return False

    def run(self):
        """Send the whole G-Code; return True for a clean end (everything sent, GRBL back to Idle).

        Returns:
            True for a clean end, False otherwise.
        """
        total = len(self.lines)
        clean_finish = True
        t_start = time.time()
        log.info("Streamer : démarrage, %d lignes à envoyer", total)
        if total == 0:
            log.warning("Streamer : aucune ligne à envoyer (G-Code vide ou uniquement des commentaires)")

        with self.usb._lock:
            if not (self.usb.ser and self.usb.ser.is_open):
                log.error("Streamer : port série fermé au démarrage (ser=%r), fin immédiate", self.usb.ser)
                return False
            ser = self.usb.ser
            log.info("Streamer : port %s, %d baud, %d octet(s) en attente avant purge",
                     getattr(ser, "port", "?"), getattr(ser, "baudrate", 0), ser.in_waiting)
            try:
                ser.reset_input_buffer()
            except Exception:
                log.exception("Streamer : échec de reset_input_buffer")

        stream = self.stream
        last_status_poll = time.time()
        # Diagnostic : compteurs et détection d'un envoi bloqué (plus aucune réponse de GRBL).
        ok_count = 0
        last_rx = time.time()
        last_stall_log = 0.0
        STALL_WARNING_S = 5.0
        grbl_error = False
        try:
            while not stream.all_sent and self.is_running:
                # Autant de lignes que le tampon de GRBL peut en recevoir (character counting).
                while self.is_running:
                    data = stream.next_to_send()
                    if data is None:
                        break
                    with self.usb._lock:
                        if not (ser and ser.is_open):
                            raise Exception("Connexion perdue")
                        if self._since is not None and self.usb.last_reset is not self._since:
                            log.warning("Streamer : reset demandé, envoi abandonné")
                            self.stop()
                            self.position_lost = True
                        # Arrêt demandé pendant l'attente du verrou : le reset est peut-être déjà parti, une ligne
                        # envoyée après lui serait exécutée.
                        if not self.is_running:
                            break
                        ser.write(data)
                    line = stream.mark_sent()
                    log.debug("TX #%d %r (buffer %d/%d)", stream.next_index, line, stream.occupancy,
                              stream.buffer_size)
                    self._sent_batch.append(line)

                with self.usb._lock:
                    if not (ser and ser.is_open):
                        raise Exception("Connexion perdue")

                    # Requête de statut temps réel ('?', un seul caractère non
                    # bufferisé par GRBL) à intervalle régulier, pour le DRO
                    # (position/état machine) pendant le job — sans perturber
                    # le streaming : GRBL y répond immédiatement, sans jamais
                    # consommer le buffer RX du G-Code en cours d'envoi.
                    now = time.time()
                    if now - last_status_poll >= self._status_poll_interval:
                        try:
                            ser.write(b'?')
                        except Exception:   # plusieurs fois par seconde : la coupure est vue au tour suivant
                            pass
                        last_status_poll = now

                    while ser.in_waiting > 0:
                        resp = ser.readline().decode('utf-8', errors='ignore').strip()
                        kind = classify(resp)
                        if kind == EMPTY:
                            continue
                        last_rx = time.time()
                        log.debug("RX %r", resp)

                        if kind == OK:
                            ok_count += 1
                            if not stream.acknowledge():
                                log.warning("Streamer : « ok » reçu alors qu'aucune ligne n'est en attente")
                        elif kind == ERROR:
                            log.error("Streamer : %s en réponse à la ligne %r (ligne n° %d, %d « ok » reçus)",
                                      resp, stream.first_pending, ok_count + 1, ok_count)
                            self.on_log(f"!!! ERREUR GRBL : {resp}")
                            clean_finish = False
                            grbl_error = True
                            self.is_running = False
                            break
                        elif kind == STATUS:
                            parsed = self.usb.update_last_status(resp)
                            if parsed:
                                self.on_status(*parsed)
                        else:
                            log.info("Streamer : message GRBL non traité %r", resp)

                    now = time.time()
                    if stream.pending and now - last_rx > STALL_WARNING_S and now - last_stall_log > STALL_WARNING_S:
                        log.warning("Streamer : aucune réponse de GRBL depuis %.1f s ; %d ligne(s) en attente "
                                    "d'un « ok » (%r…), dernier état %s",
                                    now - last_rx, stream.pending, stream.first_pending, self.usb.last_state)
                        last_stall_log = now

                if not self.is_running:
                    break

                self._flush_sent_lines()
                time.sleep(0.001)

            log.info("Streamer : %d/%d lignes envoyées, %d en attente d'un « ok »",
                     stream.next_index, total, stream.pending)
            while stream.pending and self.is_running:
                with self.usb._lock:
                    if not (ser and ser.is_open):
                        # Port fermé avant d'avoir reçu tous les « ok » : ce n'est
                        # pas une fin propre.
                        clean_finish = False
                        break
                    if ser.in_waiting > 0:
                        resp = ser.readline().decode('utf-8', errors='ignore').strip()
                        kind = classify(resp)
                        log.debug("RX (fin) %r", resp)
                        if kind != EMPTY:
                            last_rx = time.time()
                        if kind == OK:
                            ok_count += 1
                            stream.acknowledge()
                        elif kind == ERROR:
                            log.error("Streamer : %s en réponse à la ligne %r", resp, stream.first_pending)
                            self.on_log(f"!!! ERREUR GRBL : {resp}")
                            clean_finish = False
                            grbl_error = True
                            break
                        elif kind == STATUS:
                            parsed = self.usb.update_last_status(resp)
                            if parsed:
                                self.on_status(*parsed)
                    else:
                        now = time.time()
                        if now - last_rx > STALL_WARNING_S and now - last_stall_log > STALL_WARNING_S:
                            log.warning("Streamer : aucune réponse de GRBL depuis %.1f s en fin de job ; "
                                        "%d ligne(s) en attente d'un « ok » (%r…)",
                                        now - last_rx, stream.pending, stream.first_pending)
                            last_stall_log = now
                        time.sleep(0.01)
                self._flush_sent_lines()

            # Erreur GRBL : arrêter la machine, qui exécuterait sinon la fin de son buffer.
            if grbl_error:
                self._stop_machine_after_error(ser)

            # Tous les « ok » sont reçus : la machine peut encore bouger.
            # On n'annonce la fin qu'une fois GRBL revenu à l'état Idle.
            if clean_finish and self.is_running and not stream.pending and not self._wait_until_idle(ser):
                clean_finish = False

        except Exception as e:
            log.exception("Streamer : exception pendant l'envoi")
            self.on_log(f"!!! ERREUR STREAMING : {e}")
            clean_finish = False
            # Signale une coupure probable (USB débranché, driver qui
            # décroche...) pour que l'UI propose une reconnexion automatique
            # — voir ReconnectThread plus bas et MachineConnection._on_stream_connection_lost
            # (controllers/machine_connection.py). Le job lui-même reste arrêté :
            # jamais de reprise automatique de l'envoi (position potentiellement
            # plus fiable après une coupure).
            self.on_connection_lost()

        # Arrêt demandé par l'utilisateur (Reset / Arrêt d'urgence) : ce n'est
        # pas une fin propre — sinon l'interface annonçait « Terminé » et la
        # file d'attente enchaînait sur le job suivant.
        if self._stopped_by_user:
            clean_finish = False

        self._flush_sent_lines(force=True)
        log.info("Streamer : fin en %.1f s, %d/%d lignes envoyées, %d « ok » reçus, fin propre=%s, "
                 "arrêt utilisateur=%s", time.time() - t_start, stream.next_index, total, ok_count,
                 clean_finish, self._stopped_by_user)
        return clean_finish


class StatusPoller:
    """Periodically poll GRBL ("?" real time request) to follow the machine position and current state (DRO) when no
    sending is active (idle, jog, homing...). During a sending, GcodeStreamer takes care of it: polling must then
    be paused (pause() / resume()) so that two threads never fight over the serial port.

    Without Qt, like GcodeStreamer: on_status(state, x, y, z) (NaN: unknown position), on_connection_lost() (port
    lost: port error, or port absent from the system list) and on_unresponsive(silent) (the engraver no longer
    replies: True, then again: False) are called from the thread running run().
    """
    # Demandes sans réponse avant « Ne répond pas » : chacune attend jusqu'à 1 s (délai de lecture du port),
    # soit environ 3 s. Compter les demandes plutôt que le temps : une attente du port pendant un homing
    # (CommandThread le garde jusqu'à 90 s) ne passe pas pour un silence.
    MISSED_REPLIES_LIMIT = 3
    PORT_CHECK_SEC = 2.0             # liste des ports du système relue plus rarement : elle est lente

    def __init__(self, usb_controller, interval_sec=0.2, *, on_status=None, on_connection_lost=None,
                 on_unresponsive=None):
        self.on_status = on_status or _ignore
        self.on_connection_lost = on_connection_lost or _ignore
        self.on_unresponsive = on_unresponsive or _ignore
        self.usb = usb_controller
        self.interval_sec = interval_sec
        self.is_running = True
        self._paused = False
        self._missed = 0
        self._silent = False
        self._last_port_check = time.monotonic()

    def stop(self):
        """End the run() loop."""
        self.is_running = False

    def pause(self):
        """Suspend polling (during a sending, which holds the port)."""
        log.debug("StatusPoll : pause")
        self._paused = True

    def resume(self):
        """Resume polling, with the count of unanswered requests reset."""
        log.debug("StatusPoll : reprise")
        self._missed = 0
        self._paused = False

    def poll_once(self):
        """One status request. False when the port is lost (polling then stops).

        Returns:
            False if the port is lost, True otherwise.
        """
        try:
            if not self.usb.is_connected() or not self._port_still_listed():
                log.warning("StatusPoll : port déconnecté, arrêt du polling")
                self.on_connection_lost()
                return False
            result = self.usb.query_status()
        except OSError:
            log.warning("StatusPoll : erreur du port, arrêt du polling", exc_info=True)
            self.on_connection_lost()
            return False
        if result:
            self._missed = 0
            if self._silent:
                self._silent = False
                self.on_unresponsive(False)
            self.on_status(*result)
        else:
            self._missed += 1
            if self._missed >= self.MISSED_REPLIES_LIMIT and not self._silent:
                log.warning("StatusPoll : %d demandes d'état sans réponse", self._missed)
                self._silent = True
                self.on_unresponsive(True)
        return True

    def _port_still_listed(self):
        now = time.monotonic()
        if now - self._last_port_check < self.PORT_CHECK_SEC:
            return True
        self._last_port_check = now
        return self.usb.port_present()

    def run(self):
        """Poll every `interval_sec` seconds, until stop() or the loss of the port. Blocking: to run in a thread."""
        while self.is_running:
            if not self._paused and not self.poll_once():
                break
            time.sleep(self.interval_sec)


def send_commands(usb_controller, commands, on_log=None, since=None):
    """Send a command or a list of commands, one after the other; return GRBL's reply to each, in order. on_log(text)
    receives "> command / < reply" for the console. A reset (emergency stop) cancels the remaining commands;
    `since`: usb.last_reset noted by a caller that waited before sending (thread start).

    Args:
        usb_controller: the `LaserUSBController`.
        commands: one command line or a list of them.
        on_log: called with the console text, None to ignore it.
        since: value of `last_reset` noted earlier, None to take the current one.

    Returns:
        The replies, one per command actually sent.
    """
    on_log = on_log or _ignore
    since = since or usb_controller.last_reset
    responses = []
    for cmd in commands if isinstance(commands, list) else [commands]:
        res = usb_controller.send_command(cmd, since=since)
        responses.append(res)
        on_log(f"> {cmd}\n< {res}")
        if usb_controller.last_reset is not since:
            break
    return responses


def reconnect(usb_controller, port, baudrate=115200, max_attempts=5, delay_sec=2.0):
    """Try to reopen the serial port after a USB disconnection that happened during a job; True if the link is
    restored. Only reopens the LINK, NEVER restarts the job: after a disconnection, the real position of the
    machine is no longer reliable, resuming the sending blindly would be dangerous (collision, shifted engraving).
    It is up to the user to decide what comes next (homing, manual restart).

    Args:
        usb_controller: the `LaserUSBController`.
        port: serial port to reopen.
        baudrate: speed in baud.
        max_attempts: number of attempts.
        delay_sec: pause after a failed attempt, in seconds.

    Returns:
        True if the link is restored.
    """
    for _ in range(max_attempts):
        if usb_controller.connect(port, baudrate):
            return True
        time.sleep(delay_sec)
    return False
