"""Base of the "flat" settings models (one name -> one value): machine settings (MachineConfig), GRBL configuration
(GrblConfig)…

Each subclass declares its fields in FIELDS. The values are read as attributes (`machine.bed_w`) and are only
modified through `update(...)`, which converts types, emits `changed` only for what really changed, and writes
the old and new value to the debug log (LASER_STUDIO_DEBUG=1).
"""

from PyQt6.QtCore import QObject, pyqtSignal

from laser_common.grbl.journal import exchange_logger
from laser_studio.core.debug_log import LOGGER_NAME
from laser_studio.models.change_log import ChangeLog, short as _short

log = exchange_logger(f"{LOGGER_NAME}.modeles")


class SettingsModel(QObject):
    """Named settings, with their type and default value.

    FIELDS: {name: (type, default value)}. CHOICES: {name: allowed values} (optional). TYPED_FIELDS: settings
    typed on the keyboard (texts), written to the log only once at the end of typing (see change_log.py). LABEL:
    prefix of the log lines.

    Signal changed({name: new value}): only what changed.
    """

    FIELDS = {}
    CHOICES = {}
    TYPED_FIELDS = ()
    LABEL = "Réglages"

    changed = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._values = {name: default for name, (_cast, default) in self.FIELDS.items()}
        self._log = ChangeLog(self)

    def __getattr__(self, name):
        # Appelé seulement si l'attribut n'existe pas normalement.
        values = self.__dict__.get("_values")
        if values is not None and name in values:
            return values[name]
        raise AttributeError(f"{type(self).__name__} n'a pas de réglage « {name} »")

    def get(self, name):
        """Value of the setting `name`.

        Args:
            name: setting name.

        Returns:
            Its value.
        """
        return self._values[name]

    def to_dict(self):
        """All the settings as a {name: value} dictionary.

        Returns:
            A copy of the values.
        """
        return dict(self._values)

    def _validated(self, fields):
        values = {}
        for name, value in fields.items():
            cast = self.FIELDS[name][0]
            try:
                value = cast(value)
            except (TypeError, ValueError):
                log.warning("%s : valeur ignorée pour %s : %s", self.LABEL, name, _short(value))
                continue
            choices = self.CHOICES.get(name)
            if choices is not None and value not in choices:
                log.warning("%s : valeur ignorée pour %s : %s", self.LABEL, name, _short(value))
                continue
            values[name] = value
        return values

    def update(self, **fields):
        """Change settings. Return what changed ({name: value}), empty if nothing changed (no signal is then
        emitted). An unknown name is a programming error (KeyError); an unusable value is ignored.

        Args:
            **fields: settings to change.

        Returns:
            The changed settings.

        Raises:
            KeyError: unknown setting name.
        """
        unknown = set(fields) - set(self.FIELDS)
        if unknown:
            raise KeyError(f"{self.LABEL} : réglages inconnus : {sorted(unknown)}")
        changes, before = {}, {}
        for name, value in self._validated(fields).items():
            if self._values[name] != value:
                before[name] = self._values[name]
                self._values[name] = value
                changes[name] = value
        if changes:
            prefix = f"{self.LABEL} :"
            self._log.now(prefix, {k: v for k, v in changes.items() if k not in self.TYPED_FIELDS},
                          before)
            for name in self.TYPED_FIELDS:
                if name in changes:
                    self._log.later(name, lambda: prefix, name, before[name], changes[name])
            self.changed.emit(changes)
        return changes

    def flush_log(self):
        """Write the typing in progress to the log right away."""
        self._log.flush()

    def load(self, data):
        """Take over the known settings of `data` (dictionary of a profile, of a file); the other keys are ignored.
        Return what changed.

        Args:
            data: dictionary of settings.

        Returns:
            The changed settings.
        """
        if not isinstance(data, dict):
            return {}
        return self.update(**{k: v for k, v in data.items() if k in self.FIELDS})
