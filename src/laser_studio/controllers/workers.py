"""Threads d'arrière-plan (QThread) : traitement d'image, streaming G-Code,
génération du G-Code (job, relief et matrice de test), exécution de commandes.

Le dialogue avec GRBL (envoi, sondage, commandes, reconnexion) est dans laser_common/grbl/workers.py
(sans Qt, partagé avec le Compagnon) : les threads de ce fichier ne font que l'appeler et émettre ses
événements en signaux.

La génération du G-Code elle-même est dans le paquet gcode/ (sans Qt) :
AdvancedGCodeWorker, ReliefGCodeWorker et TestMatrixWorker ne font que l'appeler dans un thread."""
import numpy as np

from PyQt6.QtCore import QThread, pyqtSignal

from laser_common.cancel import Cancelled, cancellable
from laser_studio.gcode.job import build_job_gcode
from laser_studio.gcode.preview import parse_preview_cached
from laser_studio.gcode.relief import HATCH_REVERSE, relief_gcode
from laser_studio.gcode.test_matrix import build_test_matrix_gcode
from laser_common.grbl.workers import GcodeStreamer, StatusPoller, reconnect, send_commands
from laser_studio.i18n import tr
# Calculs sans Qt, réexportés ici pour le code existant (anciens noms).
from laser_studio.image.dithering import process_image


class ImageProcessingWorker(QThread):
    """Traitement et tramage de l'image dans un thread (image.dithering.process_image) :
    l'interface reste fluide pendant les tramages lents (Stucki, Jarvis)."""
    finished = pyqtSignal(np.ndarray, object)

    def __init__(self, raw_image, params):
        super().__init__()
        self.raw_image = raw_image
        self.params = params

    def run(self):
        result = process_image(self.raw_image, self.params)
        if result is not None:
            self.finished.emit(*result)


class GCodeStreamerThread(QThread):
    """Envoi du G-Code à GRBL dans un thread Qt. Tout le travail est fait par GcodeStreamer
    (laser_common/grbl/workers.py, sans Qt) ; ce thread transforme ses appels en signaux."""
    progress = pyqtSignal(int, int)
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal(bool)
    status_updated = pyqtSignal(str, float, float, float)   # DRO pendant le job : état, x, y, z
    connection_lost = pyqtSignal()
    lines_sent = pyqtSignal(list)    # lignes envoyées, par paquets (~10 par seconde au plus)
    lines_acked = pyqtSignal(int)    # « ok » reçus : suivi de la gravure sur l'aperçu 2D (Preview2DTab.update_burn)

    def __init__(self, usb_controller, gcode_text):
        super().__init__()
        self.core = GcodeStreamer(
            usb_controller, gcode_text, on_progress=self.progress.emit, on_log=self.log_signal.emit,
            on_status=self.status_updated.emit, on_connection_lost=self.connection_lost.emit,
            on_lines_sent=self.lines_sent.emit, on_lines_acked=self.lines_acked.emit,
            error_stop_text=tr("laser.error_stop_log"))
        self.lines = self.core.lines

    @property
    def acked(self):
        return self.core.acked

    @property
    def stopped_by_user(self):
        return self.core.stopped_by_user

    @property
    def stopped_on_error(self):
        return self.core.stopped_on_error

    @property
    def position_lost(self):
        return self.core.position_lost

    def stop(self):
        self.core.stop()

    def run(self):
        self.finished_signal.emit(self.core.run())


class StatusPollThread(QThread):
    """Sondage de l'état de GRBL dans un thread Qt : le travail est fait par StatusPoller
    (laser_common/grbl/workers.py, sans Qt) ; ce thread transforme ses appels en signaux."""
    status_updated = pyqtSignal(str, float, float, float)  # état, x, y, z
    connection_lost = pyqtSignal()   # port perdu (erreur du port, ou port absent de la liste du système)
    unresponsive = pyqtSignal(bool)  # le graveur ne répond plus (True), puis de nouveau (False)
    MISSED_REPLIES_LIMIT = StatusPoller.MISSED_REPLIES_LIMIT

    def __init__(self, usb_controller, interval_sec=0.2):
        super().__init__()
        self.core = StatusPoller(usb_controller, interval_sec, on_status=self.status_updated.emit,
                                 on_connection_lost=self.connection_lost.emit,
                                 on_unresponsive=self.unresponsive.emit)

    def stop(self):
        self.core.stop()

    def pause(self):
        self.core.pause()

    def resume(self):
        self.core.resume()

    def poll_once(self):
        return self.core.poll_once()

    def run(self):
        self.core.run()


class AdvancedGCodeWorker(QThread):
    """Thread de génération G-Code optimisé (RLE & Surbalayage). Le G-Code est émis en `object` : voir
    JobController.generated."""
    finished = pyqtSignal(object, int, float, float)    # G-Code, lignes, puissance moyenne, durée (s)
    progress = pyqtSignal(int)  # 0-100 : avancement de la génération
    error = pyqtSignal(str)     # émis si la génération échoue (au lieu de mourir silencieusement)

    def __init__(self, processed_array, params, vector_layers_data=None, layer_colors=None, raster_items=None):
        super().__init__()
        self.raster_items = raster_items or []
        self.processed_array = processed_array
        self.params = params
        # Couleurs de l'aperçu 2D : l'aperçu du job est lu ici, hors de l'interface (voir parse_preview_cached).
        self.layer_colors = layer_colors
        # Données géométriques déjà extraites (thread-safe, pas d'objets Qt) pour
        # les calques de texte/formes créés dans l'éditeur vectoriel.
        self.vector_layers_data = vector_layers_data or {}

    def run(self):
        try:
            with cancellable(self.isInterruptionRequested):      # JobController.cancel
                self._run_impl()
        except Cancelled:
            pass
        except Exception as e:
            import traceback
            self.error.emit(f"{e}\n\n{traceback.format_exc()}")

    def _run_impl(self):
        result = build_job_gcode(self.processed_array, self.params, self.vector_layers_data,
                                 progress=self.progress.emit, raster_items=self.raster_items)
        if self.layer_colors is not None:
            parse_preview_cached(result[0], self.layer_colors)
        self.finished.emit(*result)


class PreviewWorker(QThread):
    """Lecture de l'aperçu d'un G-Code (parse_preview_cached) dans un thread : celui d'un fichier importé de millions
    de lignes figeait la fenêtre plusieurs secondes. L'aperçu le reprend ensuite tout lu. Rien n'est émis en dehors
    de `finished` (QThread) : une erreur de lecture sera signalée par l'aperçu, qui relit le G-Code."""

    def __init__(self, gcode_text, layer_colors):
        super().__init__()
        self.gcode_text = gcode_text
        self.layer_colors = layer_colors

    def run(self):
        try:
            with cancellable(self.isInterruptionRequested):      # JobController.shutdown
                parse_preview_cached(self.gcode_text, self.layer_colors)
        except Exception:                                       # Cancelled compris : l'aperçu relira le texte
            pass


class ReliefGCodeWorker(QThread):
    """Thread de génération du G-Code d'une gravure en relief (gcode.relief.relief_gcode) : une gravure d'image
    par couche, donc un calcul qui peut durer sur un relief fin à beaucoup de couches."""
    finished = pyqtSignal(object, int, float, float)    # G-Code, lignes, puissance moyenne, durée (s)
    progress = pyqtSignal(int)  # 0-100 : avancement de la génération
    error = pyqtSignal(str)     # émis si la génération échoue (au lieu de mourir silencieusement)

    def __init__(self, level_map, params, passes_per_level=1, layer_colors=None, cut=None,
                 hatch=HATCH_REVERSE):
        super().__init__()
        self.level_map = level_map
        self.params = params
        self.passes_per_level = passes_per_level
        self.hatch = hatch               # sens des lignes de chaque passe (gcode.relief.HATCH_MODES)
        self.cut = cut                   # découpe autour du relief (voir gcode.relief.relief_gcode) ou None
        # Couleurs de l'aperçu 2D : l'aperçu est lu ici, hors de l'interface (voir parse_preview_cached).
        self.layer_colors = layer_colors

    def run(self):
        try:
            with cancellable(self.isInterruptionRequested):      # JobController.cancel
                result = relief_gcode(self.level_map, self.params, self.passes_per_level, progress=self.progress.emit,
                                      cut=self.cut, hatch=self.hatch)
                if self.layer_colors is not None:
                    parse_preview_cached(result[0], self.layer_colors)
            self.finished.emit(*result)
        except Cancelled:
            pass
        except Exception as e:
            import traceback
            self.error.emit(f"{e}\n\n{traceback.format_exc()}")


class CommandThread(QThread):
    """Envoi de commandes dans un thread Qt (send_commands, laser_common/grbl/workers.py)."""
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, usb_controller, commands):
        super().__init__()
        self.usb = usb_controller
        self.commands = commands
        self._since = usb_controller.last_reset      # un reset avant le départ du thread compte aussi
        self.responses = []           # réponse de GRBL à chaque commande, dans l'ordre

    def run(self):
        self.responses = send_commands(self.usb, self.commands, on_log=self.log_signal.emit, since=self._since)
        self.finished_signal.emit()


class TestMatrixWorker(QThread):
    """Thread de génération de matrice de test Vitesse vs Puissance (Gravure) ou Vitesse vs Passes (Découpe)"""
    finished = pyqtSignal(object, int, float, float)    # G-Code, lignes, puissance moyenne, durée (s)

    def __init__(self, params):
        super().__init__()
        self.params = params

    def run(self):
        self.finished.emit(*build_test_matrix_gcode(self.params))


class ReconnectThread(QThread):
    """Réouverture du port série après une coupure USB, dans un thread Qt (reconnect,
    laser_common/grbl/workers.py) : la liaison seulement, jamais le job."""
    reconnected = pyqtSignal(bool)

    def __init__(self, usb_controller, port, baudrate=115200, max_attempts=5, delay_sec=2.0):
        super().__init__()
        self.usb = usb_controller
        self.port = port
        self.baudrate = baudrate
        self.max_attempts = max_attempts
        self.delay_sec = delay_sec

    def run(self):
        self.reconnected.emit(reconnect(self.usb, self.port, self.baudrate, self.max_attempts, self.delay_sec))
