"""Gestionnaire de connexion USB / GRBL."""
import logging
import time
import threading
import re
import serial
import serial.tools.list_ports

from laser_common.grbl.simulator import SIMULATED_PORT, SimulatedGrblSerial, simulation_speed

# Même nom que laser_studio.core.debug_log.LOGGER_NAME : le journal de gravure de Laser Studio le capte.
log = logging.getLogger("laser_studio.gravure")

# Rapport de statut GRBL temps réel, ex : "<Idle|MPos:0.000,0.000,0.000|FS:0,0>"
# ou avec WPos (coordonnées travail) selon le firmware/réglage $10.
_STATUS_RE = re.compile(r'<([A-Za-z]+)[^|>]*\|(?:MPos|WPos):(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)')
# Décalage de l'origine de travail (G92, G54…), envoyé de temps en temps et aussitôt après un changement.
_WCO_RE = re.compile(r'\|WCO:(-?[\d.]+),(-?[\d.]+),(-?[\d.]+)')


class LaserUSBController:
    """Gestionnaire de connexion USB / GRBL"""
    def __init__(self):
        self.ser = None
        self._lock = threading.Lock()
        # Dernier statut connu (mis à jour par CommandThread/GCodeStreamerThread/
        # StatusPollThread dès qu'une ligne "<...>" est reçue) — lu par l'UI
        # pour l'affichage DRO (position/état machine en direct).
        self.last_state = None
        self.last_x = None
        self.last_y = None
        self.last_z = None
        self.work_offset = (0.0, 0.0, 0.0)   # dernier WCO reçu : MPos - WCO = position de travail
        # Retenus même après une déconnexion (voir disconnect) : nécessaires
        # pour tenter une reconnexion automatique sur le MÊME port après une
        # coupure USB en cours de job (voir ReconnectThread dans controllers/workers.py).
        self.last_port = None
        self.last_baudrate = 115200

    @staticmethod
    def parse_status_line(line):
        """Parse une ligne de rapport de statut GRBL temps réel. Renvoie
        (état, x, y, z) ou None si la ligne ne correspond pas au format
        attendu."""
        m = _STATUS_RE.match(line.strip())
        if not m:
            return None
        state = m.group(1)
        try:
            x, y, z = float(m.group(2)), float(m.group(3)), float(m.group(4))
        except ValueError:
            return None
        return state, x, y, z

    def update_last_status(self, line):
        """Parse une ligne de statut et met à jour last_state/x/y/z si elle
        est valide. Renvoie (état, x, y, z) en coordonnées de travail, celles du G-Code et de l'aperçu :
        une position machine (MPos, $10=1) est corrigée du dernier décalage WCO reçu, pour qu'après un
        « Origine ici » (G92 X0 Y0) la tête soit en 0:0. None si la ligne n'est pas un statut."""
        parsed = self.parse_status_line(line)
        if parsed:
            wco = _WCO_RE.search(line)
            if wco:
                self.work_offset = tuple(float(v) for v in wco.groups())
            if "|MPos:" in line:
                state, x, y, z = parsed
                ox, oy, oz = self.work_offset
                parsed = (state, x - ox, y - oy, z - oz)
            if parsed[0] != self.last_state:
                log.info("GRBL : état %s -> %s (%r)", self.last_state, parsed[0], line.strip())
            self.last_state, self.last_x, self.last_y, self.last_z = parsed
        return parsed

    def query_status(self, timeout=0.5):
        """Envoie une requête de statut temps réel ('?', un seul caractère —
        GRBL y répond immédiatement sans consommer le buffer RX du G-Code en
        cours, contrairement à une commande classique terminée par '\\n') et
        lit la réponse. Réservé à l'utilisation hors streaming actif (voir
        StatusPollThread) : pendant un job, c'est GCodeStreamerThread qui
        interroge lui-même périodiquement, pour éviter toute concurrence
        d'accès au port série entre deux threads.

        None : pas de réponse dans le délai. Une erreur du port (câble débranché) n'est pas avalée : elle
        remonte (OSError, dont serial.SerialException) pour que StatusPollThread ferme la connexion."""
        with self._lock:
            if not (self.ser and self.ser.is_open):
                return None
            self.ser.write(b'?')
            start = time.time()
            while time.time() - start < timeout:
                line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                if line.startswith('<'):
                    return self.update_last_status(line)
            return None

    def port_present(self):
        """Faux si le port de la connexion n'est plus dans la liste du système : sous Windows, un port
        débranché reste « ouvert », et c'est souvent le seul signe du débranchement."""
        port = self.last_port
        if not port or port == SIMULATED_PORT:
            return True
        return any(info.device == port for info in serial.tools.list_ports.comports())

    def is_connected(self):
        return bool(self.ser and self.ser.is_open)

    # Attente maximale d'une première réponse de GRBL à la connexion : une carte ESP32 (Grbl_ESP32, FluidNC)
    # met plusieurs secondes à démarrer, Wi-Fi compris ; une carte Arduino redémarrée à l'ouverture, ~2 s.
    CONNECT_TIMEOUT = 10.0
    _STATUS_POLL_INTERVAL = 0.5

    def connect(self, port, baudrate=115200):
        """Ouvre `port` et attend que GRBL réponde, comme LaserGRBL : port ouvert sans DTR ni RTS (pas de
        redémarrage matériel de la carte), réinitialisation logicielle (Ctrl-X), puis demande d'état « ? »
        répétée jusqu'au premier rapport « <…> ». Faux si le port ne s'ouvre pas ou si rien ne répond en
        CONNECT_TIMEOUT secondes (mauvais port, mauvaise vitesse, autre protocole que GRBL)."""
        log.info("USB : connexion à %s (%d baud)", port, baudrate)
        try:
            speed = simulation_speed()
            if speed is not None and port == SIMULATED_PORT:
                # Graveur simulé (variable LASER_STUDIO_SIMULATION) : même échange qu'avec une vraie carte.
                ser = SimulatedGrblSerial(port, baudrate, timeout=0.2, speed=speed)
            else:
                # Ports vus par le système, avec leur puce USB (CH340, CP210x…) : premier indice au support.
                for info in serial.tools.list_ports.comports():
                    log.info("USB : port disponible %s : %s [%s]", info.device, info.description, info.hwid)
                ser = serial.Serial()
                ser.port, ser.baudrate, ser.timeout = port, baudrate, 0.2
                # Fixés avant l'ouverture : DTR/RTS levés redémarrent beaucoup de cartes (ESP32 de la Longer
                # Ray5, Arduino), dont certaines mettent trop longtemps à répondre ensuite.
                ser.dtr = False
                ser.rts = False
                ser.open()
            self.ser = ser
            if not self._wait_for_grbl(port):
                ser.close()
                self.ser = None
                return False
            ser.timeout = 1
            self.last_port = port
            self.last_baudrate = baudrate
            log.info("USB : connecté à %s", port)
            # Identification du firmware et de la carte ([VER:…], [OPT:…], [Machine:…] chez Longer).
            self.send_command("$I")
            return True
        except Exception as e:
            log.exception("USB : échec de connexion à %s", port)
            print(f"Erreur connexion : {e}")
            if self.ser is not None:
                try:
                    self.ser.close()
                except Exception:   # port à moitié ouvert : rien de plus à fermer
                    pass
            self.ser = None
            return False

    def _wait_for_grbl(self, port):
        """Réinitialise GRBL (Ctrl-X) puis l'interroge (« ? ») jusqu'à son premier rapport d'état. Les lignes
        reçues entre-temps (accueil « Grbl 1.1h », [MSG:…]) vont au journal : elles identifient la machine."""
        ser = self.ser
        ser.reset_input_buffer()
        ser.write(b"\x18")
        start = time.monotonic()
        next_poll = start       # « ? » tout de suite : une carte déjà prête répond sans attendre
        while time.monotonic() - start < self.CONNECT_TIMEOUT:
            if time.monotonic() >= next_poll:
                ser.write(b"?")
                next_poll = time.monotonic() + self._STATUS_POLL_INTERVAL
            line = ser.readline().decode("utf-8", errors="replace").strip()
            if line.startswith("<"):
                self.update_last_status(line)
                log.info("USB : premier état reçu après %.1f s : %s", time.monotonic() - start, line)
                return True
            if line:
                log.info("USB : message à la connexion : %s", line)
        log.error("USB : aucune réponse de GRBL sur %s en %.0f s : vérifier le port, la vitesse (baud) et "
                  "qu'aucun autre logiciel n'utilise ce port", port, self.CONNECT_TIMEOUT)
        return False

    def disconnect(self):
        log.info("USB : déconnexion")
        with self._lock:
            if self.ser and self.ser.is_open:
                try:
                    self.ser.close()
                except Exception:   # port déjà perdu (câble débranché) : rien à fermer
                    pass
            self.ser = None
        self.last_state = None
        self.work_offset = (0.0, 0.0, 0.0)
        self.last_x = None
        self.last_y = None
        self.last_z = None

    # Commandes dont la réponse « ok » n'arrive qu'à la fin d'un mouvement
    # physique (cycle de homing) : elles dépassent largement 2 s.
    SLOW_COMMAND_TIMEOUT = 90.0
    DEFAULT_COMMAND_TIMEOUT = 2.0

    def send_command(self, cmd, timeout=None):
        """Envoie une commande et lit la réponse jusqu'à 'ok' / 'error' /
        'ALARM'. `timeout` (secondes) : par défaut 2 s, porté à 90 s pour le
        homing ($H, $HX...) afin de ne pas renvoyer une réponse tronquée
        pendant que la machine est encore en mouvement."""
        if timeout is None:
            timeout = (self.SLOW_COMMAND_TIMEOUT if cmd.strip().upper().startswith("$H")
                       else self.DEFAULT_COMMAND_TIMEOUT)
        with self._lock:
            if not (self.ser and self.ser.is_open):
                return "Non connecté"
            try:
                self.ser.write(f"{cmd.strip()}\n".encode())
                response_lines = []
                start_time = time.time()
                while True:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        response_lines.append(line)
                        if line == 'ok' or line.startswith(('error', 'ALARM')):
                            break
                    if time.time() - start_time > timeout:
                        log.warning("USB : commande %r sans réponse finale après %.1f s", cmd.strip(), timeout)
                        break
                log.info("USB : commande %r -> %r", cmd.strip(), response_lines)
                return "\n".join(response_lines) if response_lines else "Pas de réponse"
            except Exception as e:
                log.exception("USB : commande %r, connexion perdue", cmd.strip())
                try:
                    self.ser.close()
                except Exception:   # port déjà perdu : la déconnexion est déjà journalisée ci-dessus
                    pass
                self.ser = None
                return f"ERROR: Connexion perdue ({e})"

    def send_raw_byte(self, raw_bytes):
        with self._lock:
            if self.ser and self.ser.is_open:
                try:
                    log.info("USB : commande temps réel %r", raw_bytes)
                    self.ser.write(raw_bytes)
                    self.ser.flush()
                except Exception as e:
                    print(f"Erreur envoi commande temps réel : {e}")
