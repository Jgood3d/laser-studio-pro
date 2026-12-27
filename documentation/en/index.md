---
hide:
  - toc
---

# Laser Studio Pro

<div class="lsp-accroche" markdown>

**The free and open source creative studio for your GRBL laser engraver.**
Prepare a photo, draw or import your shapes, create a box, a puzzle or a keychain in a few settings,
then drive your engraver all the way to the finished piece: everything happens in one program, on
Windows, macOS and Linux.

[Download Laser Studio Pro](#download){ .md-button .md-button--primary }
[Installation](installation.md){ .md-button }

</div>

![The Prepare step: a dithered photo on the bed, ready to engrave](images/screenshots/en/04-prepare.png)

## Watch the video

Getting started with Laser Studio Pro in a few minutes (in French). More videos are on the [Laser Studio Pro YouTube channel](https://www.youtube.com/@LaserStudioPro).

<div class="lsp-video">
<iframe src="https://www.youtube-nocookie.com/embed/aAe80fY_a7U?start=38" title="Getting started with Laser Studio Pro" loading="lazy" allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe>
</div>

## What you can do

<div class="grid cards" markdown>

-   **Engrave your photos**

    ---

    Image presets, brightness, contrast and sharpness, several dithering methods: the photo is
    adjusted and checked before the first board gets warm.
    [Engrave a photo](guide/graver-une-photo.md)

-   **Cut and engrave vector shapes**

    ---

    A full vector editor: shapes, text, Bézier nodes, boolean operations, SVG and DXF import,
    image vectorization, automatic nesting of parts.
    [The vector editor](aide/graver-decouper-vectoriel.md)

-   **Create without drawing**

    ---

    Tools build the piece for you: finger-joint box, puzzle, Christmas ornament, keychain,
    coaster, name garland, and a library of ready-made models.
    [The tools](aide/outils.md)

-   **Find the right settings**

    ---

    Layers and materials remembered for each machine, test matrix to find speed and power,
    catalog of machines on the market.
    [Layers and materials](guide/calques-et-materiaux.md)

-   **Engrave with confidence**

    ---

    Preview of the laser path in the colors of the material, framing, pause and resume,
    emergency stop button always visible.
    [During the engraving](guide/pendant-la-gravure.md)

-   **Go further**

    ---

    Relief engraving, color / glass separation for light boxes, Stencil Studio for stencils,
    and the [Compagnon](compagnon.md) to engrave remotely from a Raspberry Pi.
    See also [Relief engraving](reference/gravure-en-relief.md) and
    [Color / glass separation](reference/separation-couleur-verre.md).
    [Detailed help](aide/index.md)

</div>

## In pictures

<div class="grid" markdown>

![The Engrave step: laser path preview and launch](images/screenshots/en/06-engrave.png)

![Color / glass separation](images/screenshots/en/03-color-glass-separation.png)

![Laser path simulation](images/shot-path-simulation.png)

![The keychain generator](images/shot-keychain-generator.png)

</div>

And the result, on painted glass: the black layer engraved, the color layer printed, then both put
together with a light behind.

<div class="grid" markdown>

![The black layer engraved on painted glass](images/result-black-layer.jpg)

![The result, backlit](images/result-backlit.jpg)

</div>

## Download { #download }

Laser Studio Pro is free, with no account and no ads. The latest version is on the project's
[releases page](https://github.com/Jgood3d/laser-studio-pro/releases/latest).

| Your system | File to take | |
|---|---|---|
| **Windows** 10 and 11 | `LaserStudioPro_Setup-<version>-Windows.exe` | [Download](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Apple Silicon (M1, M2…) | `LaserStudioPro_<version>_macos_arm64.dmg` | [Download](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **macOS** Intel | `LaserStudioPro_<version>_macos_x86_64.dmg` | [Download](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Fedora** 43 to 45, **RHEL / Rocky / Alma** 10 | Copr repository, updated with the system | [Install](installation.md#fedora){ .md-button } |
| **Debian** 13, **Ubuntu** 25.04 and newer | `laser-studio-pro_<version>_all.deb` | [Download](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |
| **Other Linux** (Ubuntu 22.04 and 24.04, Debian 12, RHEL 9…) | `LaserStudioPro-<version>-x86_64.AppImage` | [Download](https://github.com/Jgood3d/laser-studio-pro/releases/latest){ .md-button } |

Each system has its small quirks at first start (Windows warning, unsigned application on macOS,
USB port permissions on Linux): the [Installation](installation.md) page explains them step by step.

## Is your engraver compatible?

Laser Studio Pro drives laser engravers and cutters running **GRBL firmware** and connected over
**USB**: that is the case of most diode engravers on the market, the ones that work with LaserGRBL or
with LightBurn in GRBL mode. The built-in catalog already knows models from Atomstack, Creality,
Elegoo, Longer, Ortur, Sculpfun and xTool, among others: you choose your machine at first start, and
its dimensions are set automatically. The team's reference engravers are the Elegoo Phecda 10 W and 20 W, and the
Longer Ray5 (two axes, no Z) works since version 3.0.6.

Machines that do not speak GRBL (Ruida controllers of CO2 lasers, galvo lasers, recent xTool models
such as the S1 or F1) are not supported. Everything is explained in
[Compatible engravers](materiel/graveurs-compatibles.md), with the engravers already tried.

## First steps

1. **[Install](installation.md)** Laser Studio Pro and read the [safety rules](guide/securite.md): a laser
   engraver must never run unattended, and protective glasses suited to its wavelength are a must.
2. At first start, the **First steps** window guides you: choose your machine, connect, home the
   machine, try a framing ([First start](guide/premier-demarrage.md)).
3. Find the right settings for your material with a [test matrix](guide/trouver-les-reglages.md).
4. Make your first piece: [a photo](guide/graver-une-photo.md),
   [a medal](guide/creer-une-medaille.md) or [a keychain with a name](guide/porte-cles-prenom.md).

Something wrong? The [frequently asked questions](faq.md) and the [It doesn't work, what now?](guide/depannage.md)
page answer the most common questions. In the software, the **F1** key opens this documentation.

## Why is Laser Studio Pro free, and will it stay free? { #gratuit }

--8<-- "README.md:free"

Need help? Write to [laserstudiopro.support@proton.me](mailto:laserstudiopro.support@proton.me), or
join the community from **Help › About and support…** in the software.

## License

Laser Studio Pro is free software, under the [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html)
version 3 or (at your option) any later version (GPL-3.0-or-later). The full text is in the
[LICENSE](https://github.com/Jgood3d/laser-studio-pro/blob/main/LICENSE) file of the repository.
