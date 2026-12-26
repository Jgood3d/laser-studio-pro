"""Mise en place commune des tests, à importer avant tout module du projet :

    import support  # noqa: F401
    ...
    cls.app = support.qapp()

L'import met src/ et tests/ au chemin, choisit l'affichage hors écran, force le français et envoie réglages et
données (préférences, macros, sauvegarde automatique…) dans un dossier temporaire vide : un test ne lit ni n'écrit
rien chez l'utilisateur.
"""
import atexit
import os
import shutil
import sys
import tempfile

TESTS = os.path.dirname(os.path.abspath(__file__))
for _path in (TESTS, os.path.join(os.path.dirname(TESTS), "src")):
    sys.path.insert(0, _path)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

_home = tempfile.mkdtemp(prefix="laser-studio-tests-")
atexit.register(shutil.rmtree, _home, ignore_errors=True)
os.environ["XDG_CONFIG_HOME"] = os.environ["XDG_DATA_HOME"] = _home
os.environ.pop("LASER_STUDIO_CONFIG_DIR", None)
if sys.platform in ("win32", "darwin"):          # XDG n'y est pas lu (base de registre, plist)
    os.environ["LASER_STUDIO_CONFIG_DIR"] = _home

try:
    from laser_studio.i18n import language
except ImportError:          # PyQt6 absent : les tests de Qt s'ignorent d'eux-mêmes
    pass
else:
    language._current_lang = "fr"       # les tests lisent les textes français, quelle que soit la langue du poste

# Parcours complets des tests les plus lents (toutes les surfaces, tous les modèles et leurs options…) : la CI les
# lance chaque semaine ; la suite ordinaire n'en prend qu'un échantillon.
EXHAUSTIVE = os.environ.get("LSP_TESTS_EXHAUSTIFS") == "1"

_app = None


def qapp():
    """La QApplication unique du processus, créée au premier appel."""
    global _app
    from PyQt6.QtWidgets import QApplication
    _app = QApplication.instance() or QApplication([])
    return _app
