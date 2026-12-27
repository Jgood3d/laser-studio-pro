# Laser Studio Pro

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/jb3dlaser)

*Version française : [README_FR.md](README_FR.md)*

## Overview

<!-- The "--8<--" markers let the documentation website reuse these passages
(documentation/, see ARCHITECTURE.md); they do not show on GitHub. -->

Laser Studio Pro is GRBL control software for laser engravers and cutters, with the following features:

- image engraving (dithering, grayscale, resolution tied to the spot size),
- vector cutting, marking and engraving: SVG or DXF import, or image vectorization (PNG/JPEG → SVG),
- material selector (dark or light background) to engrave in negative or positive,
- guided calibration: test matrix, bidirectional scan offset and dot gain for glass,
- G-Code generation and 2D preview, job queue,
- machine profiles (dimensions, focal spot, GRBL settings, materials),
- project export/import, autosave,
- and many tools that make Laser Studio a real creative studio:
  - finger-joint box, keychain and Christmas ornament generators,
  - a gallery of examples to import,
  - color / glass separation (black layer to engrave, color layer to print, backlight simulation, 1:1 scale PDF),
- multilingual interface (Français, English, Deutsch, Español).

Engraving is built on layers, with settings remembered per machine and per layer, so you can fine-tune the options and the number of engraving or cutting passes. For example, you can set up a normal cutting layer and a reinforced cutting layer (higher laser power and more passes).

The full documentation is on the [documentation website](https://jgood3d.github.io/laser-studio-pro/en/), and presentation videos are on the [Laser Studio Pro YouTube channel](https://www.youtube.com/@LaserStudioPro).

The detailed version history is in [`CHANGELOG.md`](CHANGELOG.md) (in French).

## Why is Laser Studio Pro free, and will it stay free?

<!-- --8<-- [start:free] -->

Laser Studio Pro was built by laser engraving enthusiasts for laser engraving enthusiasts, and because the reference software, LaserGRBL, has not evolved since early 2025.

Its developers chose the [GNU GPL version 3](https://www.gnu.org/licenses/gpl-3.0.html) free software license (see [License](#license)) so that this software stays free and open source. Everyone is free to use it, at no cost, for all their projects, to copy its code, to modify it, to improve it and to share the result with the community. The GPL also guarantees that it will stay that way: any modified version that is redistributed must be published under the same license, with its source code.

<!-- --8<-- [end:free] -->

## License

Laser Studio Pro is free software: you can redistribute it and/or modify it under the terms of the [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html) as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version (GPL-3.0-or-later).

It is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. The full text of the license is in the [`LICENSE`](LICENSE) file.

## Installation

Step-by-step instructions for each system (Windows warning, unsigned application on macOS, USB port permissions on Linux, running from source) are on the **[Installation page of the documentation website](https://jgood3d.github.io/laser-studio-pro/en/installation/)**.

| System | Versions | What you need |
|---|---|---|
| [Windows](https://jgood3d.github.io/laser-studio-pro/en/installation/#windows) | 10 and 11 | installer `LaserStudioPro_Setup-<version>-Windows.exe` ([latest release](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [macOS](https://jgood3d.github.io/laser-studio-pro/en/installation/#macos) | Apple Silicon (arm64) and Intel (x86_64) | disk image `LaserStudioPro_<version>_macos_arm64.dmg` or `…_macos_x86_64.dmg` ([latest release](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [Fedora](https://jgood3d.github.io/laser-studio-pro/en/installation/#fedora) | 43, 44, 45 | [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) repository: `sudo dnf copr enable alemorvan/laser-studio-pro` then `sudo dnf install laser-studio-pro` |
| [RHEL, CentOS Stream, Rocky Linux, AlmaLinux](https://jgood3d.github.io/laser-studio-pro/en/installation/#rhel-10) | 10 | same Copr repository, with EPEL and CRB |
| [Debian, Ubuntu](https://jgood3d.github.io/laser-studio-pro/en/installation/#debian-ubuntu) | Debian 13, Ubuntu 25.04 and newer | package `laser-studio-pro_<version>_all.deb` ([latest release](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [Other Linux](https://jgood3d.github.io/laser-studio-pro/en/installation/#appimage) | Ubuntu 22.04 and 24.04, Debian 12, RHEL / Rocky / Alma 9… (x86_64) | `LaserStudioPro-<version>-x86_64.AppImage` ([latest release](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [From source](https://jgood3d.github.io/laser-studio-pro/en/installation/#sources) | Python 3.10 to 3.14 | the git repository and pip |

## Starting the application (dev/pip)

Run `main.py` from the project folder, once the virtual environment is set up ([running from source](https://jgood3d.github.io/laser-studio-pro/en/installation/#sources)).

```bash
source .venv/bin/activate
python main.py
```

At startup, a safety warning asks for confirmation. Its "Don't show at every startup" box limits it to a reminder every 30 startups. For testing and development, the `NOWARNING` environment variable turns it off completely:

```bash
NOWARNING=1 python main.py
```

To start from blank settings without losing yours (trial, demo, testing a new version), the `--config-dir` option keeps all settings and data (autosave, presets, logs) in the given folder; an empty folder gives a first start. The `LASER_STUDIO_CONFIG_DIR` environment variable does the same:

```bash
python main.py --config-dir ~/laser-studio-trial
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

Every tab, settings page and main window is shown at the end of the [French README](README_FR.md#captures-de-chaque-onglet-et-page) (French interface).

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
