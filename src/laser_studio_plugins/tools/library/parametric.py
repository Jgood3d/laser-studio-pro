"""Modèles paramétriques de la bibliothèque : valeurs des dimensions et fichier SVG qui en découle, sans Qt.

Le catalogue (catalog.py) donne à un modèle ses `parameters` ; builders.py calcule le SVG. Ce module fait le lien :
il borne les valeurs saisies et fournit, à l'aperçu comme à l'import, le chemin d'un SVG. Aux dimensions par
défaut, c'est le fichier du modèle ; sinon un fichier calculé, dans un dossier temporaire du lancement.
"""
import atexit
import hashlib
import os
import shutil
import tempfile

from .builders import BUILDERS

_TEMP_DIR = None


def default_values(item):
    """{clé: valeur par défaut} des dimensions de `item` ({} pour un modèle ordinaire)."""
    return {p.key: p.default for p in item.parameters}


def resolve_values(item, values=None):
    """Dimensions à utiliser : celles de `values` bornées au minimum et au maximum du modèle, la valeur par
    défaut pour toute clé absente ou illisible. Les clés inconnues sont ignorées."""
    resolved = {}
    for parameter in item.parameters:
        try:
            value = float((values or {}).get(parameter.key, parameter.default))
        except (TypeError, ValueError):
            value = parameter.default
        resolved[parameter.key] = min(max(value, parameter.minimum), parameter.maximum)
    return resolved


def is_default(item, values=None):
    """Vrai si `values` redonne les dimensions par défaut (le SVG du dossier est alors le bon)."""
    resolved = resolve_values(item, values)
    return all(abs(resolved[key] - value) < 1e-9 for key, value in default_values(item).items())


def _temp_dir():
    global _TEMP_DIR
    if _TEMP_DIR is None or not os.path.isdir(_TEMP_DIR):
        _TEMP_DIR = tempfile.mkdtemp(prefix="lsp-library-")
        atexit.register(shutil.rmtree, _TEMP_DIR, ignore_errors=True)
    return _TEMP_DIR


def svg_path(item, values=None):
    """Chemin du SVG de `item` pour les dimensions `values`. Un modèle ordinaire, ou des dimensions par
    défaut : le fichier du modèle. Sinon le SVG calculé par le générateur du modèle, écrit une fois par jeu de
    dimensions dans un dossier temporaire."""
    build = BUILDERS.get(item.builder)
    if build is None or not item.parameters or is_default(item, values):
        return item.svg_path
    content = build(resolve_values(item, values))
    name = hashlib.sha1(content.encode("utf-8")).hexdigest()[:12]
    stem = os.path.splitext(os.path.basename(item.svg_path))[0]
    path = os.path.join(_temp_dir(), f"{stem}-{name}.svg")
    if not os.path.isfile(path):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    return path
