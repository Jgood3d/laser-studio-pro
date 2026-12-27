"""Ce que PyInstaller embarque sans que Laser Studio Pro s'en serve.

Utilisé par les fichiers .spec (packaging/pyinstaller/LaserStudioPro.spec
pour Windows et Linux, packaging/macos/LaserStudioPro.spec pour macOS) :

    from bundle_filter import prune
    a.binaries = prune(a.binaries)
    a.datas = prune(a.datas)

Mesuré sur la compilation Linux du 2026-11-15 (1,1 Go décompressé) :

- modules Qt jamais chargés (~67 Mo) : l'application n'utilise que des
  widgets, pas de QML. Liste obtenue par `ldd` sur les modules PyQt6 et
  les plugins Qt embarqués : aucune autre bibliothèque n'en dépend ;
- les modules QML de Qt (dossier qml/, ~15 Mo), pour la même raison ;
- les traductions de Qt autres que nos 4 langues.

QtWebEngine n'est plus utilisé (Stencil Studio est en widgets Qt) :
PyInstaller ne l'embarque plus. Il reste dans la liste, avec QtQuick,
QtQml, QtPositioning et QtWebChannel qu'il retenait, au cas où un paquet
installé sur la machine de compilation l'importerait encore.

Les noms sont comparés sans préfixe ni extension, pour que la même liste
serve sous Linux (libQt6Quick3D.so.6), Windows (Qt6Quick3D.dll) et macOS
(QtQuick3D.framework).

check_modules fait l'inverse : il arrête la compilation si un module de
l'application n'est pas embarqué.
"""

import os
import re

# Paquets de l'application dont chaque module doit être dans l'exécutable.
APP_PACKAGES = ("laser_common", "laser_studio", "laser_studio_plugins")

# Modules Qt (nom sans « Qt6 » ni « Qt ») dont aucune bibliothèque utilisée
# ne dépend. Chaque nom couvre aussi ceux qui le prolongent : « Quick »
# couvre Quick3D, QuickControls2, QuickWidgets… ; « WebEngine » couvre
# WebEngineCore, WebEngineWidgets et QtWebEngineProcess.
UNUSED_QT_MODULES = (
    "Multimedia",
    "Positioning",
    "Qml",
    "Quick",
    "RemoteObjects",
    "Sensors",
    "ShaderTools",
    "SpatialAudio",
    "StateMachine",
    "TextToSpeech",
    "WebChannel",
    "WebEngine",
    "WebSockets",
)

# Langues de l'application (en : anglais, langue par défaut de Qt).
KEPT_LANGUAGES = ("fr", "en", "de", "es")

_QT_MODULE = re.compile(
    r"(?:^|/)(?:lib)?Qt6?(" + "|".join(UNUSED_QT_MODULES) + r")[A-Za-z0-9]*(?:\.|$)"
)
# Traductions de Qt : qtbase_fr.qm, qt_help_de.qm…
_QT_TRANSLATION = re.compile(r"/translations/[a-z_]+?_([a-z]{2})(?:_[A-Z]{2})?\.qm$")


def is_unused(dest):
    """Vrai si le fichier (chemin de destination dans le bundle) ne sert pas."""
    path = dest.replace("\\", "/")
    if "/Qt6/qml/" in path or path.startswith("PyQt6/Qt6/qml/"):
        return True
    if _QT_MODULE.search(path):
        return True
    match = _QT_TRANSLATION.search(path)
    return bool(match) and match.group(1) not in KEPT_LANGUAGES


def prune(toc):
    """Liste PyInstaller (a.binaries, a.datas) sans les fichiers inutiles."""
    return [entry for entry in toc if not is_unused(entry[0])]


def app_modules(src):
    """Noms des modules de l'application (APP_PACKAGES) trouvés dans le dossier `src`, sans les __main__."""
    names = set()
    for package in APP_PACKAGES:
        for folder, _folders, files in os.walk(os.path.join(src, package)):
            parts = os.path.relpath(folder, src).split(os.sep)
            for file in files:
                stem, extension = os.path.splitext(file)
                if extension == ".py" and stem != "__main__":
                    names.add(".".join(parts if stem == "__init__" else [*parts, stem]))
    return names


def check_modules(pure, src):
    """Arrête la compilation (SystemExit) si un module de l'application manque dans la liste PyInstaller `pure`
    (a.pure) : un module importé par son nom est invisible pour l'analyse, et l'exécutable démarre quand même."""
    missing = sorted(app_modules(src) - {entry[0] for entry in pure})
    if missing:
        raise SystemExit("Modules de l'application absents de l'exécutable : " + ", ".join(missing))
