"""Interface texts, in each language (TRANSLATIONS dictionary).

The texts are sorted by area in i18n/texts/ (one TEXTS dictionary per module: app, vector, plate3d, generators,
camera, image, machine, macros, materials, relief). To add a text: a key in the module of its area, and its
translation in each language of SUPPORTED_LANGUAGES (French at least). A key defined in two modules stops the
loading (ImportError).

Note on translation quality: French and English are carefully proofread. German and Spanish are a reasonable first
pass but have not been proofread by a native speaker — a review is welcome before considering them final.
"""
from laser_studio.i18n.texts import app
from laser_studio.i18n.texts import camera
from laser_studio.i18n.texts import compagnon
from laser_studio.i18n.texts import generators
from laser_studio.i18n.texts import image
from laser_studio.i18n.texts import machine
from laser_studio.i18n.texts import macros
from laser_studio.i18n.texts import materials
from laser_studio.i18n.texts import plate3d
from laser_studio.i18n.texts import relief
from laser_studio.i18n.texts import vector

SUPPORTED_LANGUAGES = {"fr": "Français", "en": "English", "de": "Deutsch", "es": "Español"}
DEFAULT_LANGUAGE = "fr"

TEXT_MODULES = (app, camera, compagnon, generators, image, machine, macros, materials,
                plate3d, relief, vector)


def _merge(modules):
    merged = {}
    for module in modules:
        for key, value in module.TEXTS.items():
            if key in merged:
                raise ImportError(f"clé de traduction définie deux fois : {key} ({module.__name__})")
            merged[key] = value
    return merged


# Clé -> { code_langue: texte }. Une clé absente ou une langue manquante
# retombe automatiquement sur le français, puis sur la clé elle-même :
# jamais de plantage ni de texte vide à cause d'une traduction manquante.
TRANSLATIONS = _merge(TEXT_MODULES)


def add_texts(texts, source):
    """Add the translations of a plugin (`source`: its name, for the message), all or nothing: an already defined key
    raises ValueError and nothing is added. tr() finds them as soon as they are added.

    Args:
        texts: translations by language, by key.
        source: name of the plugin.

    Raises:
        ValueError: a key is already defined.
    """
    taken = sorted(set(texts) & set(TRANSLATIONS))
    if taken:
        raise ValueError(f"clés de traduction déjà définies : {', '.join(taken)} ({source})")
    TRANSLATIONS.update(texts)
