"""Background threads (QThread): image processing, G-Code streaming, G-Code generation (job, relief and test
matrix), command execution.

The dialogue with GRBL (sending, polling, commands, reconnection) is in laser_common/grbl/workers.py (without Qt,
shared with the Compagnon): the threads of this file only call it and emit its events as signals.

The G-Code generation itself is in the gcode/ package (without Qt): AdvancedGCodeWorker, ReliefGCodeWorker and
TestMatrixWorker only call it in a thread.
"""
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
    """Processing and dithering of the image in a thread (image.dithering.process_image): the interface stays fluid
    during slow ditherings (Stucki, Jarvis).
    """
    finished = pyqtSignal(np.ndarray, object)

    def __init__(self, raw_image, params):
        super().__init__()
        self.raw_image = raw_image
        self.params = params

    def run(self):
        """Process the image and emit finished, if there is a result."""
        result = process_image(self.raw_image, self.params)
        if result is not None:
            self.finished.emit(*result)


class GCodeStreamerThread(QThread):
    """Sending of the G-Code to GRBL in a Qt thread. All the work is done by GcodeStreamer
    (laser_common/grbl/workers.py, without Qt); this thread turns its calls into signals.
    """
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
        """Number of lines acknowledged by GRBL."""
        return self.core.acked

    @property
    def stopped_by_user(self):
        """True if the user stopped the sending."""
        return self.core.stopped_by_user

    @property
    def stopped_on_error(self):
        """True if the sending stopped on a GRBL error."""
        return self.core.stopped_on_error

    @property
    def position_lost(self):
        """True if the position of the machine was lost."""
        return self.core.position_lost

    def stop(self):
        """Ask the sending to stop."""
        self.core.stop()

    def run(self):
        """Send the G-Code, then emit finished_signal with the result."""
        self.finished_signal.emit(self.core.run())


class StatusPollThread(QThread):
    """Polling of the GRBL state in a Qt thread: the work is done by StatusPoller (laser_common/grbl/workers.py,
    without Qt); this thread turns its calls into signals.
    """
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
        """Stop the polling."""
        self.core.stop()

    def pause(self):
        """Suspend the polling."""
        self.core.pause()

    def resume(self):
        """Resume the polling."""
        self.core.resume()

    def poll_once(self):
        """Query the state once.

        Returns:
            What the `poll_once` of the core returns.
        """
        return self.core.poll_once()

    def run(self):
        """Poll the state until stopped."""
        self.core.run()


class AdvancedGCodeWorker(QThread):
    """Thread of optimized G-Code generation (RLE and overscan). The G-Code is emitted as `object`: see
    JobController.generated.
    """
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
        """Generate the G-Code; nothing is emitted as a result if the computation is cancelled."""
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
    """Reading of the preview of a G-Code (parse_preview_cached) in a thread: that of an imported file of millions
    of lines froze the window for several seconds. The preview then takes it back already read. Nothing is
    emitted besides `finished` (QThread): a read error will be reported by the preview, which reads the G-Code
    again.
    """

    def __init__(self, gcode_text, layer_colors):
        super().__init__()
        self.gcode_text = gcode_text
        self.layer_colors = layer_colors

    def run(self):
        """Parse the preview of the G-Code, to fill the cache."""
        try:
            with cancellable(self.isInterruptionRequested):      # JobController.shutdown
                parse_preview_cached(self.gcode_text, self.layer_colors)
        except Exception:                                       # Cancelled compris : l'aperçu relira le texte
            pass


class ReliefGCodeWorker(QThread):
    """Thread generating the G-Code of a relief engraving (gcode.relief.relief_gcode): one image engraving per
    layer, hence a computation which may last on a fine relief with many layers.
    """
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
        """Generate the G-Code of the relief; nothing is emitted as a result if the computation is cancelled."""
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
    """Sending of commands in a Qt thread (send_commands, laser_common/grbl/workers.py)."""
    log_signal = pyqtSignal(str)
    finished_signal = pyqtSignal()

    def __init__(self, usb_controller, commands):
        super().__init__()
        self.usb = usb_controller
        self.commands = commands
        self._since = usb_controller.last_reset      # un reset avant le départ du thread compte aussi
        self.responses = []           # réponse de GRBL à chaque commande, dans l'ordre

    def run(self):
        """Send the commands, keep the replies, then emit finished_signal."""
        self.responses = send_commands(self.usb, self.commands, on_log=self.log_signal.emit, since=self._since)
        self.finished_signal.emit()


class TestMatrixWorker(QThread):
    """Thread generating a test matrix Speed vs Power (Engraving) or Speed vs Passes (Cutting)."""
    finished = pyqtSignal(object, int, float, float)    # G-Code, lignes, puissance moyenne, durée (s)

    def __init__(self, params):
        super().__init__()
        self.params = params

    def run(self):
        """Generate the G-Code of the test matrix and emit it."""
        self.finished.emit(*build_test_matrix_gcode(self.params))


class ReconnectThread(QThread):
    """Reopening of the serial port after a USB cut, in a Qt thread (reconnect, laser_common/grbl/workers.py): the
    link only, never the job.
    """
    reconnected = pyqtSignal(bool)

    def __init__(self, usb_controller, port, baudrate=115200, max_attempts=5, delay_sec=2.0):
        super().__init__()
        self.usb = usb_controller
        self.port = port
        self.baudrate = baudrate
        self.max_attempts = max_attempts
        self.delay_sec = delay_sec

    def run(self):
        """Try to reopen the port and emit reconnected with the outcome."""
        self.reconnected.emit(reconnect(self.usb, self.port, self.baudrate, self.max_attempts, self.delay_sec))
