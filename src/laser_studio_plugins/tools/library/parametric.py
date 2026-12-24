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
_PATHS = {}            # (générateur, dimensions) -> SVG déjà écrit : le générateur n'est appelé qu'une fois


def default_values(item):
    """{clé: valeur par défaut} des dimensions de `item` ({} pour un modèle ordinaire)."""
    return {p.key: p.default for p in item.parameters}


def resolve_values(item, values=None):
    """Dimensions à utiliser : celles de `values` bornées au minimum et au maximum du modèle et ramenées au pas du
    réglage (ou au choix permis le plus proche), la valeur par défaut pour toute clé absente ou illisible. Les clés
    inconnues sont ignorées."""
    resolved = {}
    for parameter in item.parameters:
        try:
            value = float((values or {}).get(parameter.key, parameter.default))
        except (TypeError, ValueError):
            value = parameter.default
        value = min(max(value, parameter.minimum), parameter.maximum)
        if parameter.choices:
            value = min(parameter.choices, key=lambda choice: abs(choice - value))
        else:
            # Au pas du réglage, compté depuis le minimum : 3,25 prénoms ou « cartouches = 0,5 » n'arrivent jamais au
            # générateur.
            steps = round((value - parameter.minimum) / parameter.step)
            value = min(round(parameter.minimum + steps * parameter.step, 6), parameter.maximum)
        resolved[parameter.key] = value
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
    resolved = resolve_values(item, values)
    key = (item.builder, item.svg_path, tuple(sorted(resolved.items())))
    path = _PATHS.get(key)
    if path is not None and os.path.isfile(path):
        return path
    content = build(resolved)
    name = hashlib.sha1(content.encode("utf-8")).hexdigest()[:12]
    stem = os.path.splitext(os.path.basename(item.svg_path))[0]
    path = os.path.join(_temp_dir(), f"{stem}-{name}.svg")
    if not os.path.isfile(path):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    _PATHS[key] = path
    return path
