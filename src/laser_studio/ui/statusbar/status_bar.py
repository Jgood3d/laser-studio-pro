"""Status bar of the main window: messages, progress, estimated duration and engraver state."""

import math

from PyQt6.QtCore import QEvent, Qt, QTimer, pyqtSignal
from PyQt6.QtWidgets import QLabel, QProgressBar, QSizePolicy, QStatusBar

from laser_studio.core.constants import STATUS_BAR_MESSAGE_DURATION
from laser_studio.i18n import tr
from laser_studio.ui.machine.status.state import STATE_COLORS, UNKNOWN_STATE_COLOR, state_text
from laser_studio.ui.widgets import AutoHideLabel

# Repères en tête des anciens messages de console : inutiles dans la barre d'état.
CONSOLE_MARKERS = (">>>", "!!!", ";")


# Pastille des gravures en cours dans leurs onglets : la couleur d'un graveur en marche.
ENGRAVING_COLOR = STATE_COLORS["Run"]

# Repère orange devant « G-Code à régénérer » (balisage seulement, le texte est traduit).
STALE_MARK = '<span style="color:#e6a700">⚠</span>&nbsp;'

def status_text(text):
    """One line message for the status bar: console marks (">>> ", "!!!", "; ") and "--- … ---" frames removed,
    lines joined by "—".

    Args:
        text: message written for a log, possibly on several lines.

    Returns:
        The one line text, "" if nothing remains.
    """
    lines = []
    for line in str(text).splitlines():
        line = line.strip()
        for marker in CONSOLE_MARKERS:
            if line.startswith(marker):
                line = line[len(marker):].strip()
                break
        if line.startswith("---") and line.endswith("---"):
            line = line.strip("-").strip()
        if line:
            lines.append(line)
    return " — ".join(lines)


class _HintLabel(QLabel):
    """One line, shortened with "…" to the width left to it; the whole text in a tooltip."""

    def __init__(self):
        super().__init__()
        self.setObjectName("status_hint")
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        self.full_text = ""

    def set_full_text(self, text):
        self.full_text = text
        self.setToolTip(text)
        self._elide()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._elide()

    def _elide(self):
        self.setText(self.fontMetrics().elidedText(self.full_text, Qt.TextElideMode.ElideRight, self.width()))


class StatusBar(QStatusBar):
    """Status bar: information messages and progress of the generation.

    Messages go through a separate label, and not through the showMessage() of Qt, which would hide the progress.
    Usage:

        window.setStatusBar(StatusBar(window))
        window.statusBar().show_info("Image chargée", "/chemin/image.png")
        window.statusBar().show_log(">>> Connecté sur COM3")   # log text: "Connecté sur COM3"
        window.statusBar().show_progress(40, "Génération en cours… 40%")
        window.statusBar().hide_progress(delay_ms=1500)
        window.statusBar().show_busy("Lecture du G-Code…")      # "": erased
        window.statusBar().set_duration("Temps Estimé: 12 min 30 s")    # None: nothing
        window.statusBar().set_machine("Idle", 12.5, 30.0)                 # None: disconnected
        window.statusBar().set_engravings(2)       # running engravings in their tabs, added to the state
        window.statusBar().set_hint("Clic : choisir · …")   # hint of the editor tool; "": none
    """

    # Clic sur la pastille du graveur : la fenêtre ouvre l'onglet « Graveur » du panneau du bas.
    machine_clicked = pyqtSignal()
    # Clic sur « G-Code à régénérer » : la fenêtre relance la génération.
    regenerate_clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.message_label = self._message_label()
        self.progress_label = AutoHideLabel("")
        self.progress_bar = self._progress_bar()
        self.addWidget(self.message_label, 1)
        self.hint_label = _HintLabel()
        self.hint_label.hide()
        self.addWidget(self.hint_label, 1)
        self.addWidget(self.progress_label)
        self.addWidget(self.progress_bar, 1)
        self.duration_label = QLabel()
        self.duration_label.setVisible(False)
        self.addPermanentWidget(self.duration_label)
        self.stale_label = QLabel()
        self.stale_label.setText(STALE_MARK + tr("status.gcode_stale"))
        self.stale_label.setToolTip(tr("status.gcode_stale_tip"))
        self.stale_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.stale_label.installEventFilter(self)
        self.stale_label.setVisible(False)
        self.addPermanentWidget(self.stale_label)
        self.machine_label = QLabel()
        self.machine_label.setToolTip(tr("status.machine_tip"))
        self.machine_label.installEventFilter(self)
        self.addPermanentWidget(self.machine_label)
        self._machine = (None, None, None)
        self._engravings = 0
        self.set_machine(None)
        self.message_timer = self._message_timer()
        self.progress_hide_timer = self._progress_hide_timer()

    def show_info(self, text, tooltip=None):
        """Show `text` for STATUS_BAR_MESSAGE_DURATION milliseconds.

        The tooltip gives `tooltip` (full text, for instance with the file path) or, failing that, `text`.

        Args:
            text: message to show, "" to clear.
            tooltip: full text of the tooltip, None for `text`.
        """
        self.message_label.setText(text)
        self.message_label.setToolTip(tooltip or text)
        if text:
            self.message_timer.start(STATUS_BAR_MESSAGE_DURATION)
        self._show_hint()

    def set_hint(self, text):
        """Hint of the active tool of the vector editor, on one line (shortened, whole in a tooltip); "": none
        (other tab). A message goes before it; the hint comes back when the message is erased.

        Args:
            text: hint of the active tool, "" for none.
        """
        self.hint_label.set_full_text(text)
        self._show_hint()

    def _show_hint(self):
        self.hint_label.setVisible(bool(self.hint_label.full_text) and not self.message_label.text())

    def show_log(self, text):
        """Message of an action written for a log (several lines, ">>> " and "; " marks, "---" frames): one line in
        the bar (status_text), the full text in a tooltip. Nothing is shown if no text remains.

        Args:
            text: message of an action, with its console marks.
        """
        short = status_text(text)
        if short:
            self.show_info(short, str(text).strip())

    def show_progress(self, percent, text):
        """Show the progress: bar at `percent` %, label `text`.

        Cancels a hiding still pending (hide_progress with delay): a new generation launched right after the
        previous one stays visible.

        Args:
            percent: progress from 0 to 100.
            text: label beside the bar.
        """
        self.progress_hide_timer.stop()
        self.progress_bar.setValue(percent)
        self.progress_bar.setVisible(True)
        self.progress_label.setText(text)

    def show_busy(self, text):
        """Long task without percentage ("Lecture du G-Code…" (reading the G-Code)) instead of the progress; ""
        erases it.

        Args:
            text: label of the running task, "" to erase it.
        """
        self.progress_hide_timer.stop()
        self.progress_bar.setVisible(False)
        self.progress_label.setText(text)

    def hide_progress(self, delay_ms=0):
        """Hide the progress, right away or after `delay_ms` ms.

        Args:
            delay_ms: delay in milliseconds, 0 to hide at once.
        """
        if delay_ms:
            self.progress_hide_timer.start(delay_ms)
        else:
            self.progress_hide_timer.stop()
            self._hide_progress_now()

    def set_duration(self, text):
        """Estimated duration of the last generated G-Code (text ready to show); None hides it.

        Args:
            text: translated estimated duration, None to hide it.
        """
        self.duration_label.setText(text or "")
        self.duration_label.setVisible(bool(text))

    def set_gcode_stale(self, stale):
        """"G-Code à régénérer" (to generate again): the displayed G-Code no longer matches the settings
        (JobController).

        Args:
            stale: True if the G-Code no longer matches the settings.
        """
        self.stale_label.setVisible(bool(stale))

    def set_machine(self, state, x=None, y=None):
        """Pill of the GRBL state (colours of the machine panel) and head position; `state` None: engraver
        disconnected (or free: its engravings have gone into their tabs, see set_engravings).

        Args:
            state: GRBL state name, or None when disconnected.
            x: head X in mm, or None.
            y: head Y in mm, or None.
        """
        self._machine = (state, x, y)
        engravings = ""
        if self._engravings:
            key = "status.engravings_one" if self._engravings == 1 else "status.engravings_many"
            engravings = tr(key).format(count=self._engravings)
        color = STATE_COLORS.get(state, UNKNOWN_STATE_COLOR)
        text = tr("status.disconnected") if state is None else state_text(state)
        if state is None and engravings:
            # Panneau libre pendant des gravures en onglets : pas « déconnecté », elles tournent.
            color, text, engravings = ENGRAVING_COLOR, engravings, ""
        if state is not None and x is not None and y is not None and not math.isnan(x):
            text += f"  ·  X {x:.2f}  Y {y:.2f}"
        if engravings:
            text += f"  ·  {engravings}"
        self.machine_label.setText(f'<span style="color:{color}">●</span>&nbsp;{text}')

    def set_engravings(self, count):
        """Number of engravings running in their tabs: instead of "Engraver disconnected" when the panel is free,
        otherwise added to the state of the engraver of the panel.

        Args:
            count: number of engravings running in their tabs.
        """
        self._engravings = count
        self.set_machine(*self._machine)

    def eventFilter(self, watched, event):
        """Emit machine_clicked or regenerate_clicked on a click on the corresponding label.

        Args:
            watched: object that receives the event.
            event: Qt event.

        Returns:
            True for a click on the machine pill or the stale label.
        """
        if event.type() == QEvent.Type.MouseButtonRelease and watched in (self.machine_label, self.stale_label):
            (self.machine_clicked if watched is self.machine_label else self.regenerate_clicked).emit()
            return True
        return super().eventFilter(watched, event)

    def _hide_progress_now(self):
        self.progress_bar.setVisible(False)
        self.progress_label.setText("")

    def _message_label(self):
        """Label of the messages: it takes the free room, even if it has to clip."""
        label = AutoHideLabel("")
        label.setSizePolicy(
            QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred
        )
        return label

    def _progress_bar(self):
        """Progress bar, hidden outside generation."""
        bar = QProgressBar()
        bar.setRange(0, 100)
        bar.setValue(0)
        bar.setVisible(False)
        bar.setMaximumHeight(16)
        return bar

    def _message_timer(self):
        """Timer which erases the message once the delay has elapsed."""
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self.show_info(""))
        return timer

    def _progress_hide_timer(self):
        """Timer of the delayed hiding of the progress (cancellable)."""
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(self._hide_progress_now)
        return timer
