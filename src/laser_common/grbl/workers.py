"""Envoi du G-Code et dialogue en arrière-plan avec GRBL, sans Qt.

Ces classes et fonctions s'exécutent dans le thread de l'appelant et préviennent par des fonctions
passées à leur création. Laser Studio les enveloppe dans des QThread (controllers/workers.py) qui
transforment ces appels en signaux ; le Compagnon les lancera dans des threading.Thread."""
import time

from laser_common.grbl.journal import exchange_logger
from laser_common.grbl.streaming import EMPTY, ERROR, OK, STATUS, CharacterCountingStream, classify, gcode_lines

# Même nom que laser_studio.core.debug_log.LOGGER_NAME : le journal de gravure de Laser Studio le capte.
log = exchange_logger("laser_studio.gravure")


def _ignore(*_args):
    """Fonction de rappel par défaut : rien à prévenir."""


def hold_then_reset(usb, ser, on_status=None, hold_timeout=3.0, poll_interval=0.2):
    """Arrête la machine sans perdre sa position, puis vide GRBL :
    1. feed hold (« ! ») : décélération sans perte de pas, laser coupé en mode laser ($32=1) ;
    2. attente de l'arrêt complet (Hold:0, ou Idle s'il n'y avait plus rien à exécuter), `hold_timeout` s au plus ;
    3. reset logiciel (0x18) : vide le buffer de GRBL et coupe le laser.
    Le reset a lieu même si l'arrêt complet n'est pas confirmé (ou en cas d'ALARM). Renvoie True si l'arrêt
    complet a été confirmé avant le reset (position fiable). Prend lui-même le verrou du port série."""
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
    """Envoi séquentiel du G-Code à GRBL : lectures et écritures sur le port, au bon rythme. Ce qu'il faut
    envoyer et ce que veulent dire les réponses est dans streaming.py (CharacterCountingStream, classify).

    Sans Qt : run() s'exécute dans le thread de l'appelant (QThread dans Laser Studio, threading.Thread
    dans le Compagnon) et prévient par les fonctions passées à la création, appelées depuis ce thread :

    - on_progress(envoyées, total) ;
    - on_log(texte) : messages pour la console ;
    - on_status(état, x, y, z) : position pendant le job (NaN : inconnue), d'après les rapports de statut
      GRBL (« <...> ») obtenus par des requêtes « ? » envoyées par ce même envoi (voir _status_poll_interval), pour ne
      jamais se disputer le port série avec un autre thread ;
    - on_connection_lost() : coupure probable (USB débranché) ;
    - on_lines_sent(lignes) : lignes envoyées, par paquets (au plus ~10 appels par seconde, voir
      _flush_sent_lines : un appel par ligne saturerait l'interface sur un long job) ;
    - on_lines_acked(n) : lignes acceptées par GRBL (« ok » reçus), au même rythme.

    `since` (usb.last_reset relevé par l'appelant avant ses vérifications) : un reset demandé depuis arrête
    l'envoi, même s'il est arrivé avant que l'envoi soit connu de l'arrêt d'urgence.

    `error_stop_text` : message de console après l'arrêt de la machine sur erreur GRBL (traduit par
    l'appelant)."""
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
        """« ok » reçus depuis le début du job."""
        return self.stream.acked

    @property
    def stopped_by_user(self):
        """Vrai si l'envoi a été arrêté par l'utilisateur (Reset, arrêt d'urgence)."""
        return self._stopped_by_user

    def _flush_sent_lines(self, force=False):
        """Émet les lignes envoyées et le nombre de « ok » reçus depuis la dernière émission
        (toutes les SENT_LINES_INTERVAL s, ou tout de suite si `force`)."""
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
        """Demande l'arrêt de l'envoi ; run() ne le comptera pas comme une fin propre."""
        log.info("Streamer : arrêt demandé par l'utilisateur")
        self.is_running = False
        self._stopped_by_user = True

    def _stop_machine_after_error(self, ser):
        """GRBL vient de refuser une ligne (error:N) : il continue pourtant d'exécuter les lignes déjà
        acceptées dans son buffer (jusqu'à 127 caractères : déplacements, laser allumé...). On arrête donc la
        machine (hold_then_reset). Si l'arrêt complet n'est pas confirmé à temps (ou en cas d'ALARM), la
        position est considérée perdue (position_lost) : un homing sera reproposé.
        Doit être appelée HORS du verrou du port série (elle le prend elle-même)."""
        self.stopped_on_error = True
        stopped = hold_then_reset(self.usb, ser, self.on_status, self._hold_timeout, self._idle_poll_interval)
        self.position_lost = not stopped
        self.on_log(self.error_stop_text)

    def _wait_until_idle(self, ser):
        """Attend que GRBL passe à l'état Idle (planificateur vide, plus aucun
        mouvement). Tant que la machine est en mouvement (Run, Hold, Jog...)
        on attend sans limite de durée : un dernier trajet lent peut être long,
        et l'utilisateur garde la main (Reset/Stop). Renvoie True si Idle est
        atteint ; False en cas d'alarme, d'arrêt demandé ou si GRBL cesse de
        répondre. Lève une exception si le port se ferme."""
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
        """Envoie tout le G-Code ; renvoie True pour une fin propre (tout envoyé, GRBL revenu à Idle)."""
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
    """Interroge périodiquement GRBL (requête temps réel « ? ») pour suivre la position machine et l'état
    courant (DRO) quand aucun envoi n'est actif (repos, jog, homing...). Pendant un envoi, c'est
    GcodeStreamer qui s'en charge : le sondage doit alors être mis en pause (pause() / resume()) pour que
    deux threads ne se disputent jamais le port série.

    Sans Qt, comme GcodeStreamer : on_status(état, x, y, z) (NaN : position inconnue), on_connection_lost()
    (port perdu : erreur du port, ou port absent de la liste du système) et on_unresponsive(muet) (le graveur
    ne répond plus : True, puis de nouveau : False) sont appelées depuis le thread qui exécute run()."""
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
        """Termine la boucle de run()."""
        self.is_running = False

    def pause(self):
        """Suspend le sondage (pendant un envoi, qui tient le port)."""
        log.debug("StatusPoll : pause")
        self._paused = True

    def resume(self):
        """Reprend le sondage, compteur de demandes sans réponse remis à zéro."""
        log.debug("StatusPoll : reprise")
        self._missed = 0
        self._paused = False

    def poll_once(self):
        """Une demande d'état. Faux quand le port est perdu (le sondage s'arrête alors)."""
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
        """Sonde toutes les `interval_sec` secondes, jusqu'à stop() ou la perte du port. Bloquant : à lancer dans un
        thread."""
        while self.is_running:
            if not self._paused and not self.poll_once():
                break
            time.sleep(self.interval_sec)


def send_commands(usb_controller, commands, on_log=None, since=None):
    """Envoie une commande ou une liste de commandes, l'une après l'autre ; renvoie la réponse de GRBL à
    chacune, dans l'ordre. on_log(texte) reçoit « > commande / < réponse » pour la console.
    Un reset (arrêt d'urgence) annule les commandes qui restent ; `since` : usb.last_reset relevé par un appelant
    qui a attendu avant d'envoyer (départ d'un thread)."""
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
    """Tente de rouvrir le port série après une coupure USB survenue en cours de job ; True si la liaison
    est rétablie. Rouvre uniquement la LIAISON, ne relance JAMAIS le job : après une coupure, la position
    réelle de la machine n'est plus fiable, reprendre l'envoi à l'aveugle serait dangereux (collision,
    gravure décalée). C'est à l'utilisateur de décider de la suite (homing, relance manuelle)."""
    for _ in range(max_attempts):
        if usb_controller.connect(port, baudrate):
            return True
        time.sleep(delay_sec)
    return False
