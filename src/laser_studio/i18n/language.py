"""Langue de l'interface (mémorisée entre deux sessions) et traduction."""

from PyQt6.QtCore import QLocale

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n.translations import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, TRANSLATIONS

_current_lang = None
FALLBACK_LANGUAGE = "en"


def system_language(ui_languages=None):
    """Première langue préférée du système que l'interface sait afficher,
    sinon l'anglais. QLocale lit LANGUAGE/LANG sous Linux et les préférences
    de langue sous Windows et macOS."""
    if ui_languages is None:
        ui_languages = QLocale.system().uiLanguages()
    for name in ui_languages:
        code = name.replace("_", "-").split("-")[0].lower()
        if code in SUPPORTED_LANGUAGES:
            return code
    return FALLBACK_LANGUAGE


def get_current_language():
    """Langue actuellement sélectionnée (mémorisée entre sessions)."""
    global _current_lang
    if _current_lang is None:
        stored = ui_preferences().get("language")
        # Premier démarrage (ou valeur inconnue) : la langue du système.
        _current_lang = stored if stored in SUPPORTED_LANGUAGES else system_language()
    return _current_lang


def set_language(lang_code):
    """Change la langue mémorisée. Prend effet au prochain lancement."""
    global _current_lang
    if lang_code not in SUPPORTED_LANGUAGES:
        return
    _current_lang = lang_code
    ui_preferences().set("language", lang_code)


def tr(key):
    """Renvoie le texte traduit pour la clé donnée, dans la langue
    actuellement sélectionnée."""
    entry = TRANSLATIONS.get(key)
    if not entry:
        return key
    lang = get_current_language()
    return entry.get(lang) or entry.get(DEFAULT_LANGUAGE) or key
