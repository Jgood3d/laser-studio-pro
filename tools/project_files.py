"""Fichiers Python de l'application, analysés par les outils et les tests.

Ce sont les fichiers de src/laser_studio/ et ceux de ses paquets ui/, core/,
grbl/, i18n/, image/, controllers/ et vector/, avec leurs sous-dossiers, plus
les plugins (src/laser_studio_plugins/). Les autres dossiers (tests, tools,
stencil_studio, .venv...) ne sont pas concernés.
"""

import glob
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Code de l'application (disposition src/, voir pyproject.toml).
ROOT = os.path.join(REPO, "src", "laser_studio")
# Plugins : du code de l'application, rangé à part (voir laser_studio/plugin_loader.py).
PLUGINS_ROOT = os.path.join(REPO, "src", "laser_studio_plugins")

# Paquets de l'application, parcourus avec leurs sous-dossiers.
PACKAGES = ("ui", "grbl", "i18n", "image", "controllers", "core", "vector")


def python_files(root=ROOT):
    """Chemins des fichiers .py de l'application, triés."""
    files = glob.glob(os.path.join(root, "*.py"))
    for package in PACKAGES:
        pattern = os.path.join(root, package, "**", "*.py")
        files += glob.glob(pattern, recursive=True)
    if os.path.abspath(root) == os.path.abspath(ROOT):      # l'application, pas un dossier de test
        files += glob.glob(os.path.join(PLUGINS_ROOT, "**", "*.py"), recursive=True)
    return sorted(files)


def display_name(path, root=ROOT):
    """Nom à afficher dans un rapport : chemin relatif à la racine.

    ui/about/dialog.py et ui/dialogs/…/dialog.py restent ainsi distincts.
    """
    path = os.path.abspath(path)
    if path.startswith(os.path.abspath(root) + os.sep):
        return os.path.relpath(path, root)
    if path.startswith(os.path.abspath(PLUGINS_ROOT) + os.sep):
        return os.path.join("laser_studio_plugins", os.path.relpath(path, PLUGINS_ROOT))
    return os.path.basename(path)
