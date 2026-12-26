"""Controller: prevent sleep according to the mode chosen in the preferences.

Modes (`ui_preferences` key `power/inhibit_mode`):
- ``during_job`` (default): from stream_starting to stream_ended (queue included);
- ``while_connected``: as long as the engraver is connected;
- ``never``: no inhibition.

Box ``power/keep_display`` (default False): also keep the screen on.

    controller = PowerInhibitController(engraver, connection, log=window.log_message)
    # later, on closing:
    controller.shutdown()
"""
from __future__ import annotations

from PyQt6.QtCore import QObject

from laser_studio.core.power import NullInhibitor, create_inhibitor
from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr

MODE_DURING_JOB = "during_job"
MODE_WHILE_CONNECTED = "while_connected"
MODE_NEVER = "never"
MODE_KEY = "power/inhibit_mode"
DISPLAY_KEY = "power/keep_display"


class PowerInhibitController(QObject):
    """Listen to the signals of the engraver and of the connection, manage a single inhibitor."""

    def __init__(self, engraver, connection, log=None, other_jobs=lambda: False, parent=None):
        """`other_jobs()`: true if a USB engraving followed in a tab is not finished
        (JobFollowController.local_active); call refresh() when this changes.

        Args:
            engraver: engraver controller.
            connection: machine connection.
            log: function receiving the messages, or None.
            other_jobs: tells whether a followed USB engraving is running.
            parent: Qt parent.
        """
        super().__init__(parent)
        self._other_jobs = other_jobs
        self._engraver = engraver
        self._connection = connection
        self._log = log or (lambda _msg: None)
        self._inhibitor = None
        self._streaming = False
        self._connected = bool(getattr(connection, "is_connected", lambda: False)())

        engraver.stream_starting.connect(self._on_stream_starting)
        engraver.stream_ended.connect(self._on_stream_ended)
        connection.connection_changed.connect(self._on_connection_changed)

        # Appliquer l'état initial (ex. reconnexion au démarrage).
        self._sync()

    def mode(self) -> str:
        """Chosen sleep prevention mode (during_job if the stored value is unknown).

        Returns:
            One of the `MODE_` constants.
        """
        value = ui_preferences().get(MODE_KEY, MODE_DURING_JOB)
        if value not in (MODE_DURING_JOB, MODE_WHILE_CONNECTED, MODE_NEVER):
            return MODE_DURING_JOB
        return value

    def keep_display(self) -> bool:
        """True if the screen must also be kept on.

        Returns:
            The stored choice.
        """
        return ui_preferences().get_bool(DISPLAY_KEY, False)

    def set_mode(self, mode: str) -> None:
        """Save the sleep prevention mode and apply it.

        Args:
            mode: one of the `MODE_` constants.
        """
        if mode not in (MODE_DURING_JOB, MODE_WHILE_CONNECTED, MODE_NEVER):
            mode = MODE_DURING_JOB
        ui_preferences().set(MODE_KEY, mode)
        self._sync()

    def set_keep_display(self, keep: bool) -> None:
        """Save whether the screen must be kept on and apply it.

        Args:
            keep: True to keep the screen on.
        """
        ui_preferences().set(DISPLAY_KEY, bool(keep))
        self._sync()

    def _on_stream_starting(self, _gcode=None):
        self._streaming = True
        self._sync()

    def _on_stream_ended(self, _clean=None):
        self._streaming = False
        self._sync()

    def _on_connection_changed(self, connected: bool):
        self._connected = bool(connected)
        self._sync()

    def _should_inhibit(self) -> bool:
        mode = self.mode()
        if mode == MODE_NEVER:
            return False
        if mode == MODE_WHILE_CONNECTED:
            return self._connected
        # during_job
        return self._streaming or self._other_jobs()

    def refresh(self) -> None:
        """An engraving followed in a tab has started or ended."""
        self._sync()

    def _sync(self) -> None:
        want = self._should_inhibit()
        if want and self._inhibitor is None:
            self._acquire()
        elif not want and self._inhibitor is not None:
            self._release()

    def _acquire(self) -> None:
        reason = tr("power.inhibit_reason")
        keep = self.keep_display()
        try:
            inhibitor = create_inhibitor(reason, keep_display=keep)
        except Exception as exc:
            self._log(tr("power.inhibit_failed").format(error=exc))
            self._inhibitor = None
            return
        if isinstance(inhibitor, NullInhibitor) or type(inhibitor).__name__ == "NullInhibitor":
            # NullInhibitor : moyen indisponible. On le mémorise pour ne pas
            # spammer la console à chaque synchro, et on prévient une fois.
            self._inhibitor = inhibitor
            self._log(tr("power.inhibit_unavailable"))
            return
        self._inhibitor = inhibitor
        self._log(tr("power.inhibit_active"))

    def _release(self) -> None:
        if self._inhibitor is None:
            return
        try:
            self._inhibitor.release()
        except Exception as exc:
            self._log(tr("power.release_failed").format(error=exc))
        self._inhibitor = None

    def shutdown(self) -> None:
        """To call when the application closes: always lifts the inhibition."""
        self._streaming = False
        self._connected = False
        self._release()
