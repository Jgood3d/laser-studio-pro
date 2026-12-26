"""Model of the user macros: the list (grbl.macros.Macro), read and saved in macros.yaml, and a signal when it
changes.

    macros = MacrosModel()          # reads macros.yaml if it exists
    macros.changed.connect(panel_refresh)
    macros.set_macros(new_ones)    # replaces the list and saves it
"""
import os

from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.core.debug_log import get_logger
from laser_studio.core.paths import get_autosave_dir
from laser_common.grbl.macros import FILE_NAME, MacroError, dump_macros, load_macros

log = get_logger()


def default_path():
    """Path of macros.yaml.

    Returns:
        The file path.
    """
    return os.path.join(get_autosave_dir(), FILE_NAME)


class MacrosModel(QObject):
    """`path`: macros file (macros.yaml in the data folder by default). If it is unreadable, the list stays empty,
    `load_error` keeps the error (MacroError) and the file is not overwritten as long as the user has not saved
    new macros.
    """

    changed = pyqtSignal()

    def __init__(self, path=None, parent=None):
        super().__init__(parent)
        self.path = path or default_path()
        self.macros = []
        self.load_error = None
        self.load()

    def load(self):
        """Read the macros file; a missing file gives an empty list."""
        self.load_error = None
        try:
            with open(self.path, encoding="utf-8") as f:
                self.macros = load_macros(f.read())
        except FileNotFoundError:
            self.macros = []
        except MacroError as error:
            log.warning("Macros : fichier %s illisible (%s %s)", self.path, error.code, error.info)
            self.macros, self.load_error = [], error
        self.changed.emit()

    def save(self):
        """Write macros.yaml (OSError if the folder is not writable)."""
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(dump_macros(self.macros))
        os.replace(tmp, self.path)          # le fichier n'est jamais à moitié écrit
        self.load_error = None

    def set_macros(self, macros):
        """Replace the list, save it, and notify the views.

        Args:
            macros: `Macro` list.
        """
        self.macros = list(macros)
        self.save()
        self.changed.emit()

    def visible_for(self, profile_name):
        """(rank, macro) of the macros that show up for the machine profile `profile_name`.

        Args:
            profile_name: machine profile name.

        Returns:
            [(rank, macro), …].
        """
        return [(index, macro) for index, macro in enumerate(self.macros) if macro.shown_for(profile_name)]
