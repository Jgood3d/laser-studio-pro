""""Update the library" window: library used now, choice of the channel, download with its progress, return to the
library provided with the application. No connection before the click on "Download".

The work is in installed.py, called in a separate thread (BackgroundPreview); the window only reads the progress of the
`Task`, and tells through `changed` whether the catalogue must be read again.
"""
from PyQt6.QtCore import QDate, QLocale, Qt, QTimer
from PyQt6.QtWidgets import (
    QDialog, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QRadioButton, QVBoxLayout,
)

from laser_studio.plugin_api import app_version, format_numbers, get_current_language, get_logger, tr
from laser_studio.plugin_ui import BackgroundPreview

from . import installed
from .download import Cancelled, Task
from .package import CHANNELS, STABLE, LibraryUpdateError

log = get_logger()

PROGRESS_MS = 100
MIN_WIDTH = 540


def _text(muted=False):
    label = QLabel()
    label.setWordWrap(True)
    if muted:
        label.setStyleSheet("color: palette(placeholder-text);")
    return label


def _date(text):
    """"2027-01-31T10:00:00Z" -> the day, written as in the language of the interface."""
    day = QDate.fromString(text[:10], Qt.DateFormat.ISODate)
    return QLocale(get_current_language()).toString(day, QLocale.FormatType.LongFormat)


def error_text(error):
    """Sentence for the user: what happened, and that the library did not change.

    Args:
        error: exception of `installed.install` or `installed.restore`.

    Returns:
        The translated text.
    """
    if isinstance(error, LibraryUpdateError):
        text = tr(f"library.update.err.{error.code}").format(detail=error.detail, version=app_version())
    else:
        text = tr("library.update.err.unexpected").format(detail=error)
    return f"{text} {tr('library.update.unchanged')}"


class UpdateDialog(QDialog):
    """Window of the "Update…" button. `store`: module `installed`, replaceable for tests. After exec(), `changed`:
    the library is no longer the same.
    """

    def __init__(self, parent=None, store=installed):
        super().__init__(parent)
        self.setWindowTitle(tr("library.update.title"))
        self.setMinimumWidth(MIN_WIDTH)
        self.changed = False
        self._store = store
        self._task = None                      # download in progress
        self._worker = BackgroundPreview(self._prepare, self._deliver, delay_ms=0, parent=self)
        self._timer = QTimer(self)
        self._timer.setInterval(PROGRESS_MS)
        self._timer.timeout.connect(self._show_progress)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)
        self.current_label = _text()
        layout.addWidget(self.current_label)
        self.problem_label = _text()
        self.problem_label.setProperty("warning", True)
        layout.addWidget(self.problem_label)
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(line)
        self.channels = {}
        for channel in CHANNELS:
            button = QRadioButton(tr(f"library.update.{channel}"))
            button.setMinimumHeight(24)      # the theme draws the checked mark larger: no cut, no jump
            self.channels[channel] = button
            layout.addWidget(button)
            hint = _text(muted=True)
            hint.setText(tr(f"library.update.{channel}_hint"))
            hint.setIndent(24)                 # under the text of the button
            layout.addWidget(hint)
        layout.addSpacing(4)
        privacy = _text(muted=True)
        privacy.setText(tr("library.update.privacy"))
        layout.addWidget(privacy)
        self.progress = QProgressBar()
        self.progress.setAccessibleName(tr("library.update.title"))
        layout.addWidget(self.progress)
        self.message_label = _text()
        layout.addWidget(self.message_label)
        layout.addStretch(1)
        layout.addLayout(self._buttons())
        manifest = self._refresh_status()
        self.channels[manifest.channel if manifest else STABLE].setChecked(True)
        self._set_busy(False)
        self.download_button.setFocus()

    def _fit(self):
        """Grow with the texts: Qt does not enlarge an open window whose labels take one more line."""
        self.layout().activate()
        needed = self.layout().totalHeightForWidth(self.width())
        if needed > self.height():
            self.resize(self.width(), needed)

    def _buttons(self):
        row = QHBoxLayout()
        self.restore_button = QPushButton(tr("library.update.restore"))
        self.restore_button.setAutoDefault(False)
        self.restore_button.clicked.connect(self.restore)
        row.addWidget(self.restore_button)
        row.addStretch(1)
        row.addSpacing(24)
        self.close_button = QPushButton()      # "Cancel" during a download
        self.close_button.setAutoDefault(False)
        self.close_button.clicked.connect(self._close_or_cancel)
        row.addWidget(self.close_button)
        self.download_button = QPushButton(tr("library.update.download"))
        self.download_button.setProperty("role", "primary")
        self.download_button.setDefault(True)
        self.download_button.clicked.connect(self.start)
        row.addWidget(self.download_button)
        return row

    def channel(self):
        """Chosen channel.

        Returns:
            One of `package.CHANNELS`.
        """
        return next((key for key, button in self.channels.items() if button.isChecked()), STABLE)

    def busy(self):
        """True during a download.

        Returns:
            True while the thread works for this window.
        """
        return self._task is not None

    def _refresh_status(self):
        """Library used now; returns the manifest of the downloaded one, or None."""
        status = self._store.status()
        manifest = status.manifest
        if status.root:
            name = tr("library.update.current_downloaded").format(
                channel=tr(f"library.update.{manifest.channel}"), date=_date(manifest.date))
        else:
            name = tr("library.update.current_provided").format(version=app_version())
        self.current_label.setText(f"{tr('library.update.current')} <b>{name}</b>")
        self.problem_label.setText(tr(f"library.update.problem.{status.problem}") if status.problem else "")
        self.problem_label.setVisible(bool(status.problem))
        self._installed = bool(status.root or status.problem)
        return manifest

    def _set_busy(self, busy):
        for button in self.channels.values():
            button.setEnabled(not busy)
        self.download_button.setEnabled(not busy)
        self.restore_button.setEnabled(not busy and self._installed)
        self.close_button.setText(tr("common.cancel") if busy else tr("library.update.close"))
        self.progress.setVisible(busy)
        if busy:
            self._show_progress()
            self._timer.start()
        else:
            self._timer.stop()
        self._fit()

    def _say(self, text):
        self.message_label.setText(text)
        self._fit()

    # -- download

    def start(self):
        """"Download": the library of the chosen channel, in a separate thread."""
        if self.busy():
            return
        self._task = Task()
        self._set_busy(True)
        self._worker.run_now()

    def _prepare(self):
        task, channel = self._task, self.channel()
        return lambda: self._store.install(channel, task)

    def _show_progress(self):
        task = self._task
        if task is None:
            return
        self.progress.setRange(0, task.total)               # 0: unknown, the bar comes and goes
        self.progress.setValue(task.done)
        if not task.total:
            self._say(tr("library.update.connecting"))
        elif task.done < task.total:
            self._say(format_numbers(tr("library.update.progress"), done=task.done / 1e6, total=task.total / 1e6))
        else:
            self._say(tr("library.update.installing"))

    def _deliver(self, result, error):
        self._task = None
        if error is None:
            self.changed = self.changed or result == installed.INSTALLED
            self._say(tr(f"library.update.{result}"))
        elif isinstance(error, Cancelled):
            self._say(tr("library.update.cancelled"))
        else:
            if not isinstance(error, LibraryUpdateError):
                log.error("Bibliothèque : mise à jour impossible", exc_info=error)
            else:
                log.warning("Bibliothèque : mise à jour impossible : %s", error)
            self._say(error_text(error))
        self._refresh_status()
        self._set_busy(False)

    def cancel(self):
        """Stop the download: the library stays as it was. The thread ends by itself, without being waited for.

        Returns:
            False if it is too late (the library is being switched): the result arrives in a moment.
        """
        if self._task is None:
            return True
        if not self._task.cancel():
            return False
        self._worker.cancel()
        self._deliver(None, Cancelled())
        return True

    def _close_or_cancel(self):
        if self.busy():
            self.cancel()
        else:
            self.reject()

    def reject(self):
        """Close (button, Esc, cross); a download in progress is cancelled first."""
        if self.cancel():
            super().reject()

    # -- return to the provided library

    def restore(self):
        """"Return to the original library": the downloaded one is removed."""
        try:
            self._store.restore()
        except LibraryUpdateError as e:
            self._say(error_text(e))
            return
        self.changed = True
        self._refresh_status()
        self._set_busy(False)
        self._say(tr("library.update.restored"))
