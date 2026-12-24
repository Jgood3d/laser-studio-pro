# Laser Studio Pro

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/jb3dlaser)

*[Version française](README.md)*

## Overview

Laser Studio Pro is GRBL control software for laser engravers and cutters, with:
- image engraving (dithering, grayscale, resolution tied to the spot size),
- material selector (dark or light background) to engrave in negative or positive,
- color / glass separation (black layer to engrave, color layer to print, backlight simulation, 1:1 scale PDF),
- vector cutting and engraving, SVG and DXF import, PNG/JPEG → SVG conversion,
- finger-joint box generator (X/Y/Z dimensions, text or SVG decoration),
- layer management, with their settings remembered per machine,
- guided calibration: test matrix, bidirectional scan offset and dot gain for glass,
- G-Code generation and 2D preview, job queue,
- machine profiles (dimensions, focal spot, GRBL settings, materials),
- project export/import, autosave,
- multilingual interface (Français, English, Deutsch, Español).

The detailed version history is in [`CHANGELOG.md`](CHANGELOG.md) (in French).

## Why is Laser Studio Pro free, and will it stay free?

Laser Studio Pro was built by laser engraving enthusiasts for laser engraving enthusiasts, and because the reference software, LaserGRBL, has not evolved since early 2025.

Its developers chose the [GNU GPL version 3](https://www.gnu.org/licenses/gpl-3.0.html) free software license (see [License](#license)) so that this software stays free and open source. Everyone is free to use it, at no cost, for all their projects, to copy its code, to modify it, to improve it and to share the result with the community. The GPL also guarantees that it will stay that way: any modified version that is redistributed must be published under the same license, with its source code.

## License

Laser Studio Pro is free software: you can redistribute it and/or modify it under the terms of the [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html) as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version (GPL-3.0-or-later).

It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. The full text of the license is in the [`LICENSE`](LICENSE) file.

## Installation

| System | Versions | Installation |
|---|---|---|
| Windows | 10 and 11 | Installer `LaserStudioPro_Setup-<version>-Windows.exe`, from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page |
| macOS | Apple Silicon (arm64) and Intel (x86_64) | Disk image `LaserStudioPro_<version>_macos_arm64.dmg` or `…_macos_x86_64.dmg`, from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page |
| Fedora | 43, 44, 45 | [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) repository: `dnf copr enable` then `dnf install` (see below) |
| RHEL, CentOS Stream, Rocky Linux, AlmaLinux | 10 | Same [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) repository, with EPEL and CRB (see below) |
| RHEL, CentOS Stream, Rocky Linux, AlmaLinux | 9 | AppImage `LaserStudioPro-<version>-x86_64.AppImage` (releases after 3.0.2), from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page, or from the git repository with Python 3.12 (see below) |
| Ubuntu | 25.04 and later | Package `laser-studio-pro_<version>_all.deb`, from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page |
| Ubuntu | 22.04 and 24.04 | AppImage `LaserStudioPro-<version>-x86_64.AppImage`, from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page |
| Debian | 13 (trixie) | Package `laser-studio-pro_<version>_all.deb`, from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page |
| Debian | 12 (bookworm) | AppImage `LaserStudioPro-<version>-x86_64.AppImage`, from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page |
| Others (Windows, Linux, macOS) | Python 3.10 to 3.14 | From the git repository, with pip (see below) |

The AppImage runs without installation: `chmod +x LaserStudioPro-<version>-x86_64.AppImage` then `./LaserStudioPro-<version>-x86_64.AppImage`.

### Windows

Download the installer from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page and run it.

Warning: Windows security may block the installation or the first start of the software as long as the installer is not signed.

### Fedora (Copr)

On Fedora 43, 44 and 45 (x86_64 and aarch64), Laser Studio Pro installs from the [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) repository, using Fedora's libraries:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro
sudo dnf install laser-studio-pro
```

The application appears in the applications menu (Stencil Studio with a right click on its icon) and can also be started with `laser-studio-pro`. Updates arrive with the system updates. Stencil Studio's AI subject detection is optional: `sudo dnf install --setopt=install_weak_deps=False python3-onnxruntime`. Access to the serial port requires membership of the `dialout` group (see below).

### RHEL, CentOS Stream, Rocky Linux and AlmaLinux 10 (Copr)

On the Red Hat Enterprise Linux 10 family (x86_64 and aarch64), the same Copr repository provides Laser Studio Pro. It relies on [EPEL](https://docs.fedoraproject.org/en-US/epel/), which also needs the CRB repository. Enable EPEL and CRB first:

```bash
# CentOS Stream, Rocky Linux, AlmaLinux
sudo dnf config-manager --set-enabled crb
sudo dnf install epel-release

# Red Hat Enterprise Linux
sudo subscription-manager repos --enable codeready-builder-for-rhel-10-$(arch)-rpms
sudo dnf install https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm
```

Then, on all of them:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro epel-10-$(arch)
sudo dnf install laser-studio-pro
```

The Copr also provides two libraries missing from EPEL 10 (`python3-pyqtgraph`, `python3-svg-path`). Stencil Studio's AI subject detection is not available: `onnxruntime` is not in EPEL 10. Everything else (menu, `dialout`) works as on Fedora.

### RHEL, Rocky Linux and AlmaLinux 9 (AppImage or pip)

These distributions do not ship PyQt6: there is no RPM package, but two other ways to install Laser Studio Pro (x86_64).

**AppImage** (releases after 3.0.2): download `LaserStudioPro-<version>-x86_64.AppImage` from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page, then:

```bash
sudo dnf install fuse-libs                 # FUSE 2, to mount the AppImage
chmod +x LaserStudioPro-<version>-x86_64.AppImage
./LaserStudioPro-<version>-x86_64.AppImage
```

Without `fuse-libs`, the `--appimage-extract-and-run` option starts the AppImage without mounting it.

**pip**, with the distribution's Python 3.12 (the default Python 3.9 is too old). Some of the xcb libraries Qt needs come from [EPEL](https://docs.fedoraproject.org/en-US/epel/):

```bash
sudo dnf install epel-release
sudo dnf install git python3.12 xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms \
    xcb-util-renderutil libxkbcommon-x11
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3.12 -m venv ~/laser-studio-pro-venv
~/laser-studio-pro-venv/bin/pip install -r requirements-linux.txt
```

then start `main.py` from the project folder with `~/laser-studio-pro-venv/bin/python` (see below). Update: `git pull` then the same `pip install` command. Either way, access to the serial port requires membership of the `dialout` group (see below).

### Debian and Ubuntu (.deb)

On Debian 13 (trixie) or Ubuntu 25.04 and later, download `laser-studio-pro_<version>_all.deb` from the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page, then:

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

The package uses the system's Python libraries (PyQt6, OpenCV, NumPy…) and installs the menu entry. Ubuntu 24.04, too old for PyQt6 6.7, uses the AppImage. Building and choosing a package: `packaging/debian/README.md`.

### With pip (Windows, Linux, macOS)

Python 3.10 to 3.14 works: the Python shipped with the distribution is enough (Ubuntu 22.04 and later, Debian 12 and 13, recent Fedora). Install the dependencies for your system:

```bash
pip install -r requirements-windows.txt    # Windows
pip install -r requirements-linux.txt      # Linux
```

`numba` is optional: it speeds up dithering; the application works without it (but dithering is about a hundred times slower).
On Linux, the user must belong to the `dialout` group to access the serial port. Add the user to the group:

```bash
sudo usermod -aG dialout $USER
```

Log out and back in for the group membership to take effect (then check with `groups`).

### Installing in a virtual environment (recommended)

A virtual environment keeps the project's dependencies separate from the system's. From the project folder, create it, activate it, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-linux.txt
```

On Debian and Ubuntu, the `venv` module is a separate package: `sudo apt install python3-venv`.

> **Note**: the dependencies (numpy 2) accept Python 3.10 to 3.14; pip picks the numpy version that matches the installed Python. An environment mixing two Python versions causes the error `ModuleNotFoundError: No module named 'PyQt6'` even though PyQt6 is installed: if in doubt, delete `.venv` and create it again.

The environment must be activated (`source .venv/bin/activate`) in each new terminal before starting the application. To leave it, use `deactivate`.

## Starting the application (dev/pip)

Run `main.py` from the project folder.

```bash
source .venv/bin/activate
python main.py
```

At startup, a safety warning asks for confirmation. Its "Don't show at every startup" box limits it to a reminder every 30 startups. For testing and development, the `NOWARNING` environment variable turns it off completely:

```bash
NOWARNING=1 python main.py
```

The interface language is chosen in File › Settings… › Language and theme.

## Screenshots

Prepare: draw, import a photo, an SVG or DXF file, or start from a generator, on a single canvas:

![Prepare](docs/screenshots/en/04-prepare.png)

Color / glass separation (black layer to engrave, color layer to print, simulation):

![Color / glass separation](docs/screenshots/en/03-color-glass-separation.png)

Engrave: the laser path preview in the material's colors, the launch block and the job position on the bed:

![Engrave](docs/screenshots/en/06-engrave.png)

Interface in German (also in French and Spanish):

![German interface](docs/screenshots/31-interface-en-allemand.png)

Every tab, settings page and main window is shown at the end of the [French README](README.md#captures-de-chaque-onglet-et-page) (French interface).

## What's new

The new features of each version are presented on the [releases](https://github.com/Jgood3d/laser-studio-pro/releases) page; the details, version by version, are in the [CHANGELOG](CHANGELOG.md) (in French).

## For developers

- [CONTRIBUTING.md](CONTRIBUTING.md): project structure, building, tests, simulated engraver and debug log;
- [ARCHITECTURE.md](ARCHITECTURE.md): role of each folder and file, glossary of the code objects;
- [BUILD.md](BUILD.md): building for Windows, Linux and macOS;
- [CODE_SIGNING.md](CODE_SIGNING.md): code signing policy for the Windows binary;
- [CHANGELOG.md](CHANGELOG.md): detailed version history.

These documents are written in French.

## Acknowledgements

Main contributors:

- Julien ([@Jgood3d](https://github.com/Jgood3d))
- Antoine ([@alemorvan](https://github.com/alemorvan))

Thanks to everyone who contributes to the project, tests the features and reports bugs.

Reference software: Laser Studio Pro is inspired by [LaserGRBL](https://github.com/arkypita/LaserGRBL), by Arkypita, free laser engraving software for GRBL.
