"""Interface language (remembered between sessions) and translation."""

from PyQt6.QtCore import QLibraryInfo, QLocale, QTranslator

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n.translations import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, TRANSLATIONS

_current_lang = None
FALLBACK_LANGUAGE = "en"


def system_language(ui_languages=None):
    """First preferred language of the system that the interface can display, otherwise English. QLocale reads
    LANGUAGE/LANG on Linux and the language preferences on Windows and macOS.

    Args:
        ui_languages: language names in order of preference, None for those of the system.

    Returns:
        A supported language code.
    """
    if ui_languages is None:
        ui_languages = QLocale.system().uiLanguages()
    for name in ui_languages:
        code = name.replace("_", "-").split("-")[0].lower()
        if code in SUPPORTED_LANGUAGES:
            return code
    return FALLBACK_LANGUAGE


def get_current_language():
    """Currently selected language (remembered between sessions).

    Returns:
        The language code.
    """
    global _current_lang
    if _current_lang is None:
        stored = ui_preferences().get("language")
        # Premier démarrage (ou valeur inconnue) : la langue du système.
        _current_lang = stored if stored in SUPPORTED_LANGUAGES else system_language()
    return _current_lang


def set_language(lang_code):
    """Change the remembered language. Takes effect at the next launch.

    Args:
        lang_code: supported language code, others are ignored.
    """
    global _current_lang
    if lang_code not in SUPPORTED_LANGUAGES:
        return
    _current_lang = lang_code
    ui_preferences().set("language", lang_code)


def install_qt_translator(app):
    """Translate the texts belonging to Qt (standard Yes / No / Cancel buttons of dialog boxes, context menus of
    fields) into the interface language: qtbase_<language>.qm, shipped with Qt (PyQt6, qt6-qttranslations package
    on Fedora). Without this file, Qt keeps English. Return the installed translator or None.

    Args:
        app: Qt application.

    Returns:
        The installed translator, or None.
    """
    lang = get_current_language()
    if lang == "en":
        return None
    translator = QTranslator(app)          # enfant de l'application : vit aussi longtemps qu'elle
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if not translator.load(f"qtbase_{lang}", folder):
        return None
    app.installTranslator(translator)
    return translator


def tr(key):
    """Return the translated text for the given key, in the currently selected language.

    Args:
        key: translation key.

    Returns:
        The text, or the key itself if unknown.
    """
    entry = TRANSLATIONS.get(key)
    if not entry:
        return key
    lang = get_current_language()
    return entry.get(lang) or entry.get(DEFAULT_LANGUAGE) or key
