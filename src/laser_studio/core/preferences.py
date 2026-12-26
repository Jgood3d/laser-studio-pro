"""Remembered preferences of Laser Studio Pro (QSettings), in a single place.

    from laser_studio.core.preferences import ui_preferences

    prefs = ui_preferences()
    prefs.get_bool("show_job_queue", True)
    prefs.set("app_theme", "new_dusk")      # written right away (Windows included)

Three settings files: `ui_preferences()` (UIConfig: interface, theme, language, tabs, recent projects…),
`machine_preferences()` (MachineConfig: bed, machine profiles, resolution) and `app_preferences()` (default
settings of the application: camera, material of the 2D preview).

The values read back are converted (`get_bool`, `get_int`, `get_float`, `get_list`): depending on the system,
QSettings returns "true" / "1" instead of True, a string instead of a number, or a single string instead of a list.

Tests: `with in_memory():` replaces the real files with dictionaries, without writing anything on the user's
computer.

Separate settings folder: with `--config-dir FOLDER` (or the `LASER_STUDIO_CONFIG_DIR` variable), the three files
are .ini files of that folder, on all systems (neither registry nor plist), and the data (automatic save, presets,
logs…) go into its data/ subfolder (see core/paths.py). An empty folder gives a neutral first start, without
touching the usual settings.
"""
import os
from contextlib import contextmanager

from PyQt6.QtCore import QSettings

ORGANIZATION = "LaserStudioPro"
UI_CONFIG = "UIConfig"
MACHINE_CONFIG = "MachineConfig"
APP_CONFIG = "AppConfig"          # réglages par défaut de l'application ; un nom explicite, car QSettings() sans
                                   # nom d'application ne mémorise rien (la caméra et les préréglages se perdaient)

CONFIG_DIR_ENV = "LASER_STUDIO_CONFIG_DIR"
CONFIG_DIR_OPTION = "--config-dir"

_TRUE = (True, "true", "True", "1", 1)


class MemoryStore:
    """In memory store, with the QSettings methods used here (tests)."""

    def __init__(self, values=None):
        self.values = dict(values or {})

    def value(self, key, default=None):
        """Value of `key`, or `default`.

        Args:
            key: name of the setting.
            default: value if absent.

        Returns:
            The stored value.
        """
        return self.values.get(key, default)

    def setValue(self, key, value):
        """Store `value` under `key`.

        Args:
            key: name of the setting.
            value: value to store.
        """
        self.values[key] = value

    def remove(self, key):
        """Forget `key`.

        Args:
            key: name of the setting.
        """
        self.values.pop(key, None)

    def sync(self):
        """Nothing to write to disk."""


class Preferences:
    """Settings of one file: converted reading with a default value, immediate writing."""

    def __init__(self, store):
        self.store = store

    def get(self, key, default=None):
        """Raw value of `key`, or `default`.

        Args:
            key: name of the setting.
            default: value if absent.

        Returns:
            The stored value.
        """
        return self.store.value(key, default)

    def get_bool(self, key, default=False):
        """Value of `key` as a boolean, or `default` if absent.

        Args:
            key: name of the setting.
            default: value if absent.

        Returns:
            The boolean.
        """
        value = self.store.value(key, None)
        return default if value is None else value in _TRUE

    def get_int(self, key, default=0):
        """Value of `key` as an integer, or `default` if absent or unreadable.

        Args:
            key: name of the setting.
            default: value if absent or unreadable.

        Returns:
            The integer.
        """
        try:
            return int(self.store.value(key, default))
        except (TypeError, ValueError):
            return default

    def get_float(self, key, default=0.0):
        """Value of `key` as a float, or `default` if absent or unreadable.

        Args:
            key: name of the setting.
            default: value if absent or unreadable.

        Returns:
            The float.
        """
        try:
            return float(self.store.value(key, default))
        except (TypeError, ValueError):
            return default

    def get_list(self, key):
        """Remembered list ([] if absent); a single value becomes a one item list.

        Args:
            key: name of the setting.

        Returns:
            The list.
        """
        value = self.store.value(key, None)
        if value is None or value == "":
            return []
        return list(value) if isinstance(value, (list, tuple)) else [value]

    def set(self, key, value):
        """Store `value` under `key` and write right away.

        Args:
            key: name of the setting.
            value: value to store.
        """
        self.store.setValue(key, value)
        self.store.sync()  # écriture immédiate sous Windows

    def remove(self, key):
        """Forget `key` and write right away.

        Args:
            key: name of the setting.
        """
        self.store.remove(key)
        self.store.sync()


def config_dir():
    """Separate settings folder (--config-dir or LASER_STUDIO_CONFIG_DIR), or None: usual locations.

    Returns:
        The absolute path, or None.
    """
    path = os.environ.get(CONFIG_DIR_ENV, "").strip()
    return os.path.abspath(os.path.expanduser(path)) if path else None


def take_config_dir_option(argv):
    """Remove "--config-dir FOLDER" (or "--config-dir=FOLDER") from `argv`, modified in place, and keep it in
    LASER_STUDIO_CONFIG_DIR: a single source of truth, inherited by the processes started afterwards. Return the
    folder, or None without the option. To call before the first reading of a setting.

    Args:
        argv: command line arguments, program name first.

    Returns:
        The folder, or None.
    """
    for i, arg in enumerate(argv[1:], 1):
        if arg == CONFIG_DIR_OPTION and i + 1 < len(argv):
            path = argv[i + 1]
            del argv[i:i + 2]
        elif arg.startswith(CONFIG_DIR_OPTION + "="):
            path = arg.split("=", 1)[1]
            del argv[i]
        else:
            continue
        os.environ[CONFIG_DIR_ENV] = path
        return config_dir()
    return None


# Magasins en mémoire actifs (in_memory), par fichier ; None : vrais fichiers.
_memory = None


def _preferences(application):
    if _memory is not None:
        return Preferences(_memory.setdefault(application, MemoryStore()))
    folder = config_dir()
    if folder:
        store = QSettings(os.path.join(folder, application + ".ini"), QSettings.Format.IniFormat)
    else:
        store = QSettings(ORGANIZATION, application)
    return Preferences(store)


def ui_preferences():
    """Interface preferences (UIConfig).

    Returns:
        The preferences object.
    """
    return _preferences(UI_CONFIG)


def machine_preferences():
    """Machine preferences (MachineConfig).

    Returns:
        The preferences object.
    """
    return _preferences(MACHINE_CONFIG)


def app_preferences():
    """Default settings of the application.

    Returns:
        The preferences object.
    """
    return _preferences(APP_CONFIG)


@contextmanager
def in_memory(ui=None, machine=None, app=None):
    """During the block, the preferences are dictionaries (starting values as parameters); returns {file: MemoryStore}
    to read back what was written.

    Args:
        ui: starting interface values.
        machine: starting machine values.
        app: starting application values.

    Yields:
        The memory stores, by file name.
    """
    global _memory
    previous = _memory
    _memory = {UI_CONFIG: MemoryStore(ui), MACHINE_CONFIG: MemoryStore(machine), APP_CONFIG: MemoryStore(app)}
    try:
        yield _memory
    finally:
        _memory = previous
