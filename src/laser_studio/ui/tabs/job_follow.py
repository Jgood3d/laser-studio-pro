"""Follow-up tab of an engraving, on a machine of a Compagnon or a USB engraver (controllers/job_follow.py).

At the top, the machine, the state of the engraving, its progress and its buttons (pause, resume, stop, emergency
stop); below, the 2D preview of its G-Code, with the head and the already engraved strokes in red. The view emits
the requests of the user; the window connects them to the JobFollow of the tab:

    tab = JobFollowTab(follow.label, follow.gcode_text, layer_colors, resumable=follow.local)
    tab.pause_requested.connect(follow.pause)
    tab.resume_in_panel_requested.connect(...)    # USB engraving stopped before the end: resume it from
    "Engrave"
    follow.progress.connect(tab.set_progress)
    tab.done_acknowledged.connect(...)            # "OK" of "The engraving ended successfully"
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QMessageBox, QProgressBar, QPushButton, QVBoxLayout, QWidget

from laser_studio.i18n import tr
from laser_studio.ui.tabs.preview_2d import Preview2DTab

# États de controllers/job_follow.py -> clé du texte affiché.
STATE_KEYS = {"starting": "follow.state_starting", "running": "follow.state_running",
              "paused": "follow.state_paused", "finished": "follow.state_finished",
              "cancelled": "follow.state_cancelled", "interrupted": "follow.state_interrupted",
              "refused": "follow.state_refused"}
ACTIVE = ("starting", "running", "paused")


class JobFollowTab(QWidget):
    """Follow-up tab of one engraving."""

    pause_requested = pyqtSignal()
    resume_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    emergency_stop_requested = pyqtSignal()
    resume_in_panel_requested = pyqtSignal()
    done_acknowledged = pyqtSignal()                     # « OK » de la boîte de fin de gravure

    def __init__(self, machine_label, gcode_text, layer_colors=None, parent=None, *, resumable=()):
        super().__init__(parent)
        # États d'où la gravure se reprend depuis « Graver » : USB, arrêtée avant la fin (le port y retourne) ;
        # Compagnon, interrompue seulement (il ne reprend pas une gravure annulée).
        self.resumable = resumable
        self.done_box = None                                 # boîte de fin de gravure ouverte
        self.machine_label = machine_label
        self._gcode_text, self._layer_colors = gcode_text, layer_colors
        self.state = "starting"
        self.machine_name = QLabel(f"<b>{machine_label}</b>")
        self.state_label = QLabel()
        self.queue_label = QLabel()                          # file d'attente : « Job 2/5 : nom »
        self.queue_label.hide()
        self._queue_position = None
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.pause_button = QPushButton(tr("menu.job.pause"))
        self.pause_button.clicked.connect(self._pause_or_resume)
        self.stop_button = QPushButton(tr("follow.stop"))
        self.stop_button.clicked.connect(self.stop_requested)
        self.emergency_button = QPushButton(tr("menu.job.emergency_stop"))
        self.emergency_button.setObjectName("emergency_stop")
        self.emergency_button.clicked.connect(self.emergency_stop_requested)
        self.resume_in_panel_button = QPushButton(tr("follow.resume_in_panel"))
        self.resume_in_panel_button.setToolTip(tr("follow.resume_in_panel_tip"))
        self.resume_in_panel_button.clicked.connect(self.resume_in_panel_requested)
        header = QHBoxLayout()
        for widget in (self.machine_name, self.queue_label, self.state_label):
            header.addWidget(widget)
        header.addWidget(self.progress_bar, 1)
        for widget in (self.pause_button, self.stop_button, self.emergency_button, self.resume_in_panel_button):
            header.addWidget(widget)
        self.preview = Preview2DTab(None)
        self.preview.job_stats_panel.hide()                  # statistiques de préparation : rien à montrer ici
        self.preview.display_options_changed.connect(self._draw)
        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.preview, 1)
        self._draw()
        self.set_state("starting")

    def _draw(self):
        self.preview.show_gcode(self._gcode_text, self._layer_colors)

    def _pause_or_resume(self):
        (self.resume_requested if self.state == "paused" else self.pause_requested).emit()

    def set_job(self, gcode_text, index, count, name):
        """Queue: the job `index` (from 1) out of `count`, named `name`, is running; the preview shows its G-Code.

        Args:
            gcode_text: G-Code of the running job.
            index: position in the queue, from 1.
            count: number of jobs.
            name: name of the job.
        """
        self._queue_position = f"{index}/{count}"
        self.queue_label.setText(tr("follow.queue_job").format(index=index, count=count, name=name))
        self.queue_label.show()
        self._gcode_text = gcode_text
        self._draw()                                         # même G-Code que le job d'avant : tracé remis à zéro
        self.progress_bar.setValue(0)

    def title(self):
        """Title of the tab: the machine, its place in the queue, and the progress during the engraving.

        Returns:
            The tab title: machine, queue position, then percentage or state.
        """
        machine = self.machine_label if self._queue_position is None else \
            f"{self.machine_label} — {self._queue_position}"
        if self.state in ("running", "paused"):
            return f"{machine} — {self.progress_bar.value()} %"
        return f"{machine} — {self.state_label.text()}"

    def set_state(self, state):
        """State of the engraving (controllers/job_follow.py): text, useful buttons, end of the red path.

        Args:
            state: state name of controllers/job_follow.py, such as "running", "paused" or "finished".
        """
        self.state = state
        self.state_label.setText(tr(STATE_KEYS.get(state, "follow.state_running")))
        active = state in ACTIVE
        self.pause_button.setText(tr("follow.resume" if state == "paused" else "menu.job.pause"))
        self.pause_button.setEnabled(state in ("running", "paused"))
        self.stop_button.setEnabled(active)
        self.emergency_button.setEnabled(active)
        self.resume_in_panel_button.setVisible(state in self.resumable)
        if not active and state != "refused":
            self.preview.finish_burn(state == "finished")
        if state == "finished":
            self.progress_bar.setValue(100)

    def show_done(self):
        """"The engraving ended successfully": non blocking box (no waiting loop while the engraver gives back its
        link); "OK" emits done_acknowledged.
        """
        box = QMessageBox(QMessageBox.Icon.Information, tr("follow.done_title"), tr("follow.done_text"),
                          QMessageBox.StandardButton.Ok, self)
        box.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        box.finished.connect(lambda _result: self.done_acknowledged.emit())
        box.open()
        self.done_box = box

    def set_progress(self, acked, total):
        """Lines of the G-Code engraved (acknowledged by GRBL) out of `total`.

        Args:
            acked: number of lines acknowledged by GRBL.
            total: number of lines of the G-Code.
        """
        self.preview.set_lines_acked(acked)
        self.progress_bar.setValue(int(100 * acked / total) if total else 0)

    def set_head_position(self, x, y):
        """Position of the head: red dot, and strokes engraved so far during the engraving.

        Args:
            x: head X in mm.
            y: head Y in mm.
        """
        self.preview.set_head_position(x, y)
        if self.state in ("running", "paused"):
            self.preview.update_burn(x, y)
