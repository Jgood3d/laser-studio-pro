"""Simple dictionary based translation system, without external dependency (no Qt Linguist .ts/.qm files to compile).
The language change is remembered and applied at the next launch of the application — no "hot" refresh of the
already built interface, which avoids having to keep track of and rebuild every displayed widget one by one.

Usage: from i18n import tr
       menu_bar.addMenu(tr("menu.file"))

The texts are in i18n/texts/ (one module per area, assembled by i18n/translations.py), the chosen language and tr()
in i18n/language.py.
"""

from laser_studio.i18n.language import get_current_language, set_language, tr
from laser_studio.i18n.translations import (
    DEFAULT_LANGUAGE,
    SUPPORTED_LANGUAGES,
    TRANSLATIONS,
)

__all__ = [
    "DEFAULT_LANGUAGE",
    "SUPPORTED_LANGUAGES",
    "TRANSLATIONS",
    "get_current_language",
    "set_language",
    "tr",
]
