# -*- mode: python ; coding: utf-8 -*-
"""Spec PyInstaller — Laser Studio Pro pour Windows et Linux.

Utilisé par packaging/windows/build.bat et packaging/linux/build-linux.sh
(macOS a le sien : packaging/macos/LaserStudioPro.spec). Depuis la racine
du dépôt :

    pyinstaller --noconfirm packaging/pyinstaller/LaserStudioPro.spec

Dossier dist/LaserStudioPro/ par défaut (démarrage rapide, base de
l'installeur Windows et de l'AppImage). LSP_ONEFILE=1 : un seul
exécutable dist/LaserStudioPro.

Les fichiers que l'application n'utilise pas (modules Qt QML, traductions
d'autres langues…) sont retirés par bundle_filter.prune.
"""
import os
import sys

from PyInstaller.utils.hooks import collect_submodules

REPO_ROOT = os.path.dirname(os.path.dirname(SPECPATH))  # SPECPATH = packaging/pyinstaller/
sys.path.insert(0, SPECPATH)
# Pour collect_submodules("laser_studio_plugins") et ("laser_studio") : sans src/, il ne trouve rien et ne le dit pas.
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))
from bundle_filter import check_modules, prune  # noqa: E402

ONEFILE = os.environ.get("LSP_ONEFILE") == "1"
NAME = "LaserStudioPro"
ICON = os.path.join(REPO_ROOT, "src", "laser_studio", "resources", "laser_studio_pro.ico")


def windows_version_info():
    """Nom du produit et version dans les propriétés de l'exe Windows (onglet Détails), d'après APP_VERSION :
    la signature du code (SignPath) demande le même nom et la même version à chaque compilation. None hors
    Windows."""
    if sys.platform != "win32":
        return None
    import re
    from PyInstaller.utils.win32.versioninfo import (FixedFileInfo, StringFileInfo, StringStruct, StringTable,
                                                     VarFileInfo, VarStruct, VSVersionInfo)
    with open(os.path.join(REPO_ROOT, "src", "laser_studio", "core", "version.py"), encoding="utf-8") as f:
        version = re.search(r'^APP_VERSION = "([\d.]+)"', f.read(), re.M).group(1)
    numbers = tuple(int(n) for n in (version.split(".") + ["0"] * 4)[:4])
    strings = [StringStruct("CompanyName", "Laser Studio Pro"),
               StringStruct("FileDescription", "Laser Studio Pro"),
               StringStruct("ProductName", "Laser Studio Pro"),
               StringStruct("ProductVersion", version),
               StringStruct("FileVersion", version),
               StringStruct("InternalName", NAME),
               StringStruct("OriginalFilename", NAME + ".exe"),
               StringStruct("LegalCopyright", "GPL-3.0-or-later")]
    return VSVersionInfo(ffi=FixedFileInfo(filevers=numbers, prodvers=numbers),
                         kids=[StringFileInfo([StringTable("040C04B0", strings)]),
                               VarFileInfo([VarStruct("Translation", [0x040C, 1200])])])


VERSION_INFO = windows_version_info()

# Images, logo, icônes Breeze : tout src/laser_studio/resources/ (cherché par
# find_resource). Stencil Studio : le dossier est copié en données
# (locales, resources/ : police et modèle d'IA) ET ses modules sont déclarés en
# hiddenimports, pour que PyInstaller embarque aussi cv2 / numpy / scipy /
# Pillow qu'ils utilisent.
datas = [
    (os.path.join(REPO_ROOT, "src", "laser_studio", "resources"), "resources"),
    (os.path.join(REPO_ROOT, "src", "stencil_studio"), "stencil_studio"),
]
hiddenimports = [
    "serial",
    "stencil_studio.models.session",
    "stencil_studio.models.presets",
    "stencil_studio.core",
    "stencil_studio.engrave",
    "stencil_studio.lightbox",
    "stencil_studio.subject_ai",
    "onnxruntime",                      # détourage IA, importé à l'usage : invisible pour l'analyse de PyInstaller
    "stencil_studio.i18n",
    "scipy.spatial",
    "scipy.ndimage",
] + collect_submodules("serial")
# Plugins : chargés à l'exécution (laser_studio/plugin_loader.py), invisibles pour l'analyse de PyInstaller.
# Sans cette ligne, l'exécutable démarre sans aucun outil.
hiddenimports += collect_submodules("laser_studio_plugins")
# Modules de l'application prêtés aux plugins (LENT_MODULES de laser_studio/plugin_api.py), importés par leur nom à la
# première demande : invisibles eux aussi. Tous les modules de l'application sont donc déclarés.
hiddenimports += collect_submodules("laser_studio")

a = Analysis(
    [os.path.join(REPO_ROOT, "main.py")],
    pathex=[os.path.join(REPO_ROOT, "src")],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
a.binaries = prune(a.binaries)
a.datas = prune(a.datas)
# Un module absent ne se verrait qu'à l'ouverture de l'outil qui s'en sert : la compilation s'arrête ici.
check_modules(a.pure, os.path.join(REPO_ROOT, "src"))

pyz = PYZ(a.pure)

if ONEFILE:
    exe = EXE(
        pyz,
        a.scripts,
        a.binaries,
        a.datas,
        [],
        name=NAME,
        debug=False,
        strip=False,
        upx=False,
        console=False,
        icon=ICON,
        version=VERSION_INFO,
    )
else:
    exe = EXE(
        pyz,
        a.scripts,
        [],
        exclude_binaries=True,
        name=NAME,
        debug=False,
        strip=False,
        upx=False,
        console=False,
        icon=ICON,
        version=VERSION_INFO,
    )
    coll = COLLECT(
        exe,
        a.binaries,
        a.datas,
        strip=False,
        upx=False,
        name=NAME,
    )
