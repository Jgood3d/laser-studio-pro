# Frequently asked questions

## The software

### Is Laser Studio Pro really free?

Yes: free of charge, no account, no ads, no hidden paid version. It is free software, under the GNU GPL
license version 3 or later: you can use it, copy it, study it and modify it. The home page explains
[why it will stay that way](index.md#gratuit).

### Which systems does it run on?

Windows 10 and 11, macOS (Apple Silicon and Intel), and Linux: Fedora, RHEL and its derivatives, Debian,
Ubuntu, and the other distributions through the AppImage. See [Installation](installation.md).

### Do I need an internet connection?

No. Laser Studio Pro works entirely offline, and sends no data (no telemetry). It only connects to the
internet in three cases, all optional:

- Stencil Studio's AI subject detection downloads its model the first time;
- the design library is updated from GitHub, only when you click **Download** in
  [its update window](aide/outil-bibliotheque.md#mettre-a-jour);
- at most once a day, it asks GitHub whether there is a new version of the software or new designs, and shows
  a message. Nothing about you is sent, and nothing installs by itself. To turn it off: **File › Settings… ›
  Language and theme**, untick **Tell me when a new version is available**.

The **F1** key opens this documentation online; a version to read offline can be produced from the
repository (`python tools/build_docs.py zip`).

### Which languages is the interface in?

French, English, German and Spanish. At first start, the interface takes the system language (English if
it isn't one of the four). Change it in **File › Settings… › Language and theme**; it applies at the next
start.

### Why do Windows or macOS show a warning during installation?

Because the files are not digitally signed: a signing certificate is expensive, and the programs that offer
them to free software require an already well-known project. The application is not dangerous for all
that, as long as you download it from the project's
[releases page](https://github.com/Jgood3d/laser-studio-pro/releases/latest). The
[Installation](installation.md) page explains how to get past the warning on
[Windows](installation.md#windows) and [macOS](installation.md#macos).

### Where are my settings saved?

- **Your projects** (`.lsp`): wherever you save them.
- **Preferences** (machine, layers, materials, language, theme…): in your system's configuration folder
  (`~/.config/LaserStudioPro/` on Linux, the registry on Windows, the user preferences on macOS).
- **Data** (project autosave, job queue, engraving history, macros, your own machines):
  `%APPDATA%\LaserStudioPro\` on Windows, `~/Library/Application Support/LaserStudioPro/` on macOS,
  `~/.local/share/LaserStudioPro/` on Linux.

Material profiles can be exported and imported as `.json` (**Configure** step), and macros as `.yaml`
(**Settings › Macros**): handy for changing computers or sharing your settings.
See also [Update, uninstall](mettre-a-jour.md#donnees), which also explains how to start from scratch.

## The engraver

### Is my engraver compatible?

If it runs **GRBL** and connects over **USB**, very probably: that is the case of most diode engravers. See
[Compatible engravers](materiel/graveurs-compatibles.md), which also explains how to make sure and what is
not supported (Ruida CO2 lasers, galvo, fiber).

### Can I connect to the engraver over Wi-Fi?

Not directly: Laser Studio Pro talks to the engraver through the USB cable. To engrave remotely, install
the [Compagnon](compagnon.md) on a Raspberry Pi (or a PC) connected to the engraver: Laser Studio Pro
sends it the jobs over the network.

### The engraver shows "Alarm", or an `error:…` message

See [GRBL errors and alarms](materiel/erreurs-grbl.md): each code is explained there, with what to do.

### My engraver has no limit switches (no homing)

No problem. Laser Studio Pro detects it on connection and never sends the homing command again. Place the
head by hand in the front left corner before switching the engraver on: that will be the origin. See
[Origin and framing](comprendre/origine-et-cadrage.md).

## Files

### Which files can I import?

- Drawings: **SVG** and **DXF**.
- Images: **PNG**, **JPEG**, **BMP**, **WebP** and **TIFF**.
- Laser Studio Pro projects: **.lsp** (and older `.json` projects).
- G-Code from other software (`.gcode`, `.nc`, `.txt`): **File › Import Existing G-Code**, to view it and
  send it as it is.

### Can I open a LightBurn file (.lbrn)?

No, this format is not read. In LightBurn, export your drawing as **SVG** or **DXF**, then import it into
Laser Studio Pro. The other way round, **File › Export the vector drawing** saves your drawing as SVG or
DXF.

### How is it different from LightBurn or LaserGRBL?

LaserGRBL is free software, for Windows only, focused on sending images and G-Code. LightBurn is paid,
very complete software that also drives CO2 and galvo lasers. Laser Studio Pro is free and open source,
runs on Windows, macOS and Linux, and brings together in a single program photo preparation, a vector
editor, tools that make objects (boxes, puzzles, keychains…) and engraver control. It only drives GRBL
engravers.

## Engraving

### Which power and speed settings should I choose?

First choose your material in the **Material** list: it gives starting values. Then engrave a **test
matrix** on an offcut of the same material to find your own: see
[Finding the settings](guide/trouver-les-reglages.md) and
[Speed, power and passes](comprendre/vitesse-puissance-passes.md).

### The engraving is blurry, or the cut doesn't go through

A blurry or wide engraving almost always comes from the focus: see
[Focus and spot size](comprendre/focale.md). For cutting, add a pass or lower the speed. Other cases are in
[It doesn't work, what now?](guide/depannage.md).

### The cut piece doesn't have the right dimensions

The laser removes a thin strip of material: that is the **kerf**. See [The kerf](comprendre/kerf.md) to
measure and compensate for it.

## The project

### How do I report a problem or suggest an idea?

See [Getting help](obtenir-de-l-aide.md): support e-mail, WhatsApp community, and the project's issue page
on GitHub.

### How can I support the project?

By spreading the word, sharing your engravings in the community, reporting problems… or by buying the
developers a coffee on the [ko-fi](https://ko-fi.com/jb3dlaser) page (the cup button, at the top right of
the window, or **Help › About and support…**).

A word you don't know? See the [Glossary](glossaire.md).
