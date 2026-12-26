"""Log of the model changes (LASER_STUDIO_DEBUG=1).

Settings typed on the keyboard in a text field (start and end G-Code, $$ settings, name of a layer) change at
each keystroke: the model is indeed updated every time (generation always reads the right value), but the log
writes only ONE line, once typing is over (DELAY_MS without keystroke), with the value before typing and the
final value.
"""
from PyQt6.QtCore import QCoreApplication, QObject, QTimer

from laser_common.grbl.journal import exchange_logger
from laser_studio.core.debug_log import LOGGER_NAME

log = exchange_logger(f"{LOGGER_NAME}.modeles")


def short(value, limit=60):
    r"""Readable value in the log (long texts are cut, newlines stay visible as \n).

    Args:
        value: anything.
        limit: maximum length.

    Returns:
        The text.
    """
    text = repr(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


class ChangeLog(QObject):
    """Write the changes of a model: right away (now) or grouped until the end of typing (later)."""

    DELAY_MS = 1500

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pending = {}
        self._timer = None

    @staticmethod
    def now(prefix, changes, before):
        """Write "prefix setting old -> new, …" on one line.

        Args:
            prefix: start of the line.
            changes: {setting: new value}.
            before: {setting: old value}.
        """
        if changes:
            log.info("%s %s", prefix,
                     ", ".join(f"{k} {short(before[k])} -> {short(v)}" for k, v in changes.items()))

    def later(self, key, prefix, field, old, new):
        """Keep a change of `field`, written at the end of typing. `key` groups the successive keystrokes of a same
        field; `prefix` is a function called at writing time (the name may have changed).

        Args:
            key: groups the changes of a same field.
            prefix: function giving the start of the line.
            field: setting name.
            old: value before.
            new: value after.
        """
        entry = self._pending.get(key)
        if entry is None:
            self._pending[key] = [prefix, field, old, new]
        else:
            entry[0], entry[3] = prefix, new
        if QCoreApplication.instance() is None:
            # Pas de boucle d'événements (script, test sans application) : tout de suite.
            self.flush()
            return
        if self._timer is None:
            self._timer = QTimer(self)
            self._timer.setSingleShot(True)
            self._timer.setInterval(self.DELAY_MS)
            self._timer.timeout.connect(self.flush)
        self._timer.start()

    def flush(self):
        """Write the kept changes right away (end of typing)."""
        pending, self._pending = self._pending, {}
        for prefix, field, old, new in pending.values():
            if old != new:
                log.info("%s %s %s -> %s", prefix(), field, short(old), short(new))
