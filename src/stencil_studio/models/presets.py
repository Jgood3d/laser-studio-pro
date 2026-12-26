"""Saved settings of Stencil Studio ("Save as..." in the page): a `presets.json` file.

    store = PresetsStore()
    store.save({"My setting": {...}})
    store.load()                            # {} if missing or unreadable
    store.export_to("laser_presets.json")   # all of them, in a file to keep or share
    store.import_from("laser_presets.json") # added to one's own; PresetsFileError if it is not one
"""
import json
import os
import sys

# Folder of the stencil_studio package.
PACKAGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_dir():
    """Folder of the writable data (saved settings).

    In the folder of the Studio if it is writable; otherwise (frozen executable, install in Program Files or by a
    package...) in the profile of the user.

    Returns:
        The path of the folder, created if needed.
    """
    if not getattr(sys, "frozen", False) and os.access(PACKAGE_DIR, os.W_OK):
        return PACKAGE_DIR
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    d = os.path.join(base, "StencilStudio")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        return PACKAGE_DIR
    return d


SETTINGS_FORMAT = "laser-stencil-studio"      # settings file of a plate ("Enregistrer les réglages", Save settings)


class PresetsFileError(ValueError):
    """The file is not a file of saved settings; the message is the English text of the Stencil catalogue."""


class PresetsStore:
    """Saved settings, by name, in a JSON file (`presets.json` of `data_dir()` by default)."""

    def __init__(self, path=None):
        self.path = path or os.path.join(data_dir(), "presets.json")

    def load(self):
        """Read the saved settings.

        Returns:
            The settings by name, `{}` if the file is missing or unreadable.
        """
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                o = json.load(f)
            return o if isinstance(o, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self, obj):
        """Replace the saved settings, atomically (temporary file then replacement).

        Args:
            obj: Settings by name.

        Raises:
            OSError: The file cannot be written.
        """
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def export_to(self, path):
        """Write all the saved settings to a file (that of "Export" in the web page).

        Args:
            path: File to write.

        Raises:
            OSError: The file cannot be written.
        """
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.load(), f, ensure_ascii=False, indent=2)

    def import_from(self, path):
        """Add the saved settings of an exported file (web page or Qt page).

        A name already used is replaced, as in the web page, and entries that are not settings are ignored.

        Args:
            path: Exported file.

        Returns:
            The names added, sorted.

        Raises:
            OSError: A file cannot be read or written.
            ValueError: Unreadable JSON, or `PresetsFileError` for another kind of file.
        """
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data.get("format") == SETTINGS_FORMAT:
            raise PresetsFileError('This file holds the settings of one plate: open it with "Load settings".')
        found = {str(name): values for name, values in data.items() if isinstance(values, dict)} \
            if isinstance(data, dict) else {}
        if not found:
            raise PresetsFileError("This file holds no saved settings.")
        presets = self.load()
        presets.update(found)
        self.save(presets)
        return sorted(found)
