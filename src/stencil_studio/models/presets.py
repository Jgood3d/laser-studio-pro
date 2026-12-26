"""Réglages enregistrés de Stencil Studio (« Enregistrer sous... » dans la
page) : un fichier presets.json.

    store = PresetsStore()
    store.save({"Mon réglage": {...}})
    store.load()                            # {} si absent ou illisible
    store.export_to("laser_presets.json")   # tous, dans un fichier à garder ou à partager
    store.import_from("laser_presets.json") # ajoutés aux siens ; PresetsFileError si ce n'en est pas un
"""
import json
import os
import sys

# Dossier du paquet stencil_studio.
PACKAGE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data_dir():
    """Dossier des données modifiables (réglages mémorisés). Dans le dossier du Studio si on peut y écrire ; sinon (LSP compilé
    avec PyInstaller, installation dans Program Files ou par un paquet...) dans le profil de l'utilisateur."""
    if not getattr(sys, "frozen", False) and os.access(PACKAGE_DIR, os.W_OK):
        return PACKAGE_DIR
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
    d = os.path.join(base, "StencilStudio")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        return PACKAGE_DIR
    return d


SETTINGS_FORMAT = "laser-stencil-studio"      # fichier de réglages d'une plaque (« Enregistrer les réglages »)


class PresetsFileError(ValueError):
    """The file is not a file of saved settings; the message is the English text of the Stencil catalogue."""


class PresetsStore:
    def __init__(self, path=None):
        self.path = path or os.path.join(data_dir(), "presets.json")

    def load(self):
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                o = json.load(f)
            return o if isinstance(o, dict) else {}
        except (OSError, ValueError):
            return {}

    def save(self, obj):
        """Écriture atomique (fichier temporaire puis remplacement)."""
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        os.replace(tmp, self.path)

    def export_to(self, path):
        """Writes all saved settings to `path` (the file of « Export » in the web page). Raises OSError."""
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.load(), f, ensure_ascii=False, indent=2)

    def import_from(self, path):
        """Adds the saved settings of an exported file (web page or Qt page); a name already used is replaced, like
        in the web page, and entries that are not settings are ignored. Returns the names added. Raises OSError,
        ValueError (unreadable JSON) or PresetsFileError (another kind of file)."""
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
