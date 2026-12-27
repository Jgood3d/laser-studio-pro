# -*- mode: python ; coding: utf-8 -*-
"""Spec PyInstaller — Laser Studio Pro pour macOS.

Vit dans packaging/macos/, à côté de l'icône .icns, séparément du code source et
des chaînes de build Windows/Linux qui restent à la racine du dépôt.
Les chemins ci-dessous sont dérivés de SPECPATH (dossier de ce fichier,
fourni automatiquement par PyInstaller) pour fonctionner quel que soit le
répertoire courant au moment de l'appel.

Cible l'architecture de la machine de compilation (target_arch=None) :
pas de build universal2, car numba/opencv n'ont pas toujours de wheels
universal2 disponibles. Compiler séparément sur Apple Silicon et sur
Intel si les deux cibles sont nécessaires (voir build_macos.sh).

Utilisation (depuis la racine du dépôt, ou build_macos.sh) :
    pyinstaller packaging/macos/LaserStudioPro.spec
"""
import os
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

REPO_ROOT = os.path.dirname(os.path.dirname(SPECPATH))  # SPECPATH = packaging/macos/

# Numéro de version : lu depuis src/laser_studio/core/version.py (source unique, déjà utilisée
# par l'app elle-même pour l'"À propos") plutôt que dupliqué ici en dur —
# une seule ligne à changer dans src/laser_studio/core/version.py suffit pour toutes les
# plateformes qui en dépendent.
sys.path.insert(0, os.path.join(REPO_ROOT, 'src'))
from laser_studio.core.version import APP_VERSION

# Fichiers que l'application n'utilise pas (modules Qt QML, traductions
# d'autres langues…) : filtre partagé avec Windows et Linux.
sys.path.insert(0, os.path.join(REPO_ROOT, 'packaging', 'pyinstaller'))
from bundle_filter import check_modules, prune

# Ressources embarquées dans le bundle, dans resources/ (retrouvées au
# runtime par core.paths.find_resource()). Ce dossier est partagé avec les
# builds Windows/Linux.
# Stencil Studio : son dossier est copié en données (locales, resources/ : police et modèle
# d'IA) ET ses modules sont déclarés en hiddenimports, comme pour Windows et Linux
# (packaging/pyinstaller/LaserStudioPro.spec).
datas = [
    (os.path.join(REPO_ROOT, 'src', 'laser_studio', 'resources'), 'resources'),
    (os.path.join(REPO_ROOT, 'src', 'stencil_studio'), 'stencil_studio'),
]
datas += collect_data_files('pyqtgraph')

hiddenimports = collect_submodules('pyqtgraph')
hiddenimports += [
    'stencil_studio.models.session',
    'stencil_studio.models.presets',
    'stencil_studio.core',
    'stencil_studio.engrave',
    'stencil_studio.lightbox',
    'stencil_studio.subject_ai',
    'onnxruntime',                      # détourage IA, importé à l'usage : invisible pour l'analyse de PyInstaller
    'stencil_studio.i18n',
    'scipy.spatial',
    'scipy.ndimage',
] + collect_submodules('serial')
# Plugins : chargés à l'exécution (laser_studio/plugin_loader.py), invisibles pour l'analyse de PyInstaller.
# Sans cette ligne, l'exécutable démarre sans aucun outil.
hiddenimports += collect_submodules('laser_studio_plugins')
# Modules de l'application prêtés aux plugins (LENT_MODULES de laser_studio/plugin_api.py), importés par leur nom à la
# première demande : invisibles eux aussi. Tous les modules de l'application sont donc déclarés.
hiddenimports += collect_submodules('laser_studio')

a = Analysis(
    [os.path.join(REPO_ROOT, 'main.py')],
    pathex=[REPO_ROOT, os.path.join(REPO_ROOT, 'src')],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

a.binaries = prune(a.binaries)
a.datas = prune(a.datas)
# Un module absent ne se verrait qu'à l'ouverture de l'outil qui s'en sert : la compilation s'arrête ici.
check_modules(a.pure, os.path.join(REPO_ROOT, 'src'))

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='LaserStudioPro',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    # Cible l'architecture native de la machine de build (arm64 ou x86_64).
    # Ne pas mettre 'universal2' : numba/opencv-python n'ont pas toujours de
    # wheels universal2 à jour.
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=os.path.join(SPECPATH, 'laser_studio_pro.icns'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='LaserStudioPro',
)

app = BUNDLE(
    coll,
    name='LaserStudioPro.app',
    icon=os.path.join(SPECPATH, 'laser_studio_pro.icns'),
    bundle_identifier='com.jb3dlaser.laserstudiopro',
    info_plist={
        'CFBundleName': 'Laser Studio Pro',
        'CFBundleDisplayName': 'Laser Studio Pro',
        'CFBundleShortVersionString': APP_VERSION,
        'CFBundleVersion': APP_VERSION,
        'NSHighResolutionCapable': True,
        'NSHumanReadableCopyright': 'Laser Studio Pro',
        # Projets .lsp (du JSON) : type déclaré par l'application, qui les ouvre au double-clic
        # (QFileOpenEvent, ui/app/file_open.py).
        'UTExportedTypeDeclarations': [{
            'UTTypeIdentifier': 'com.jb3dlaser.laserstudiopro.project',
            'UTTypeDescription': 'Laser Studio Pro project',
            'UTTypeConformsTo': ['public.json'],
            'UTTypeIconFile': 'laser_studio_pro.icns',
            'UTTypeTagSpecification': {'public.filename-extension': ['lsp']},
        }],
        'CFBundleDocumentTypes': [{
            'CFBundleTypeName': 'Laser Studio Pro project',
            'CFBundleTypeRole': 'Editor',
            'LSHandlerRank': 'Owner',
            'LSItemContentTypes': ['com.jb3dlaser.laserstudiopro.project'],
            'CFBundleTypeIconFile': 'laser_studio_pro.icns',
        }],
        # Justification affichée par macOS si l'app demande l'accès à un
        # port série/accessoire USB (carte GRBL).
        'NSUSBAccessSerialNumbersUsageDescription': (
            "Laser Studio Pro communique avec la carte de contrôle GRBL "
            "via un port série USB."
        ),
    },
)
