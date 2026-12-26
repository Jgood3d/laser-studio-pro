"""Bundled fonts (resources/fonts/): available on all systems, whatever the installed fonts. Used by the models of
the library and the vector editor (texts).

    load_bundled_fonts()      # after the creation of QApplication

Add a font: drop the .ttf / .otf file into resources/fonts/, with its licence (a free licence compatible with the
GPL, OFL for instance).
"""
import os

from PyQt6.QtGui import QFontDatabase

from laser_studio.core.paths import RESOURCES_DIRNAME, resource_candidates

FONTS_DIRNAME = "fonts"
FONT_EXTENSIONS = (".ttf", ".otf")
# Default font of the handwritten texts of the templates (bundled).
SCRIPT_FONT = "Dancing Script"
# Default font of the generators (garland, key ring, coasters, bauble): bundled, in regular and
# bold, it gives the same part on every system ("Sans Serif" changes from one system to another).
TEXT_FONT = "Rubik"

_loaded = None


def bundled_font_files():
    """Font files of resources/fonts/ (beside the executable and in the bundle).

    Returns:
        The paths of the bundled font files.
    """
    files = []
    for folder in resource_candidates(FONTS_DIRNAME):
        if os.path.basename(os.path.dirname(folder)) != RESOURCES_DIRNAME or not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            path = os.path.join(folder, name)
            if name.lower().endswith(FONT_EXTENSIONS) and path not in files:
                files.append(path)
    return files


def load_bundled_fonts():
    """Register the bundled fonts (only once). Return the names of the added families.

    Returns:
        The names of the font families added.
    """
    global _loaded
    if _loaded is None:
        _loaded = []
        for path in bundled_font_files():
            font_id = QFontDatabase.addApplicationFont(path)
            if font_id >= 0:
                _loaded += [f for f in QFontDatabase.applicationFontFamilies(font_id) if f not in _loaded]
    return list(_loaded)
