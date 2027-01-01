# Update, uninstall

A new version of Laser Studio Pro installs over the old one: your projects, your machines, your layers
and your settings are kept. Uninstalling the program does not erase them either. This page explains how
to do it on each system, where your data is stored, and how to start from scratch if something goes
wrong.

What is new in each version is described in [What's new](nouveautes/index.md). Before any update or
uninstallation, **close Laser Studio Pro**.

## Windows { #windows }

**Update.** Download the new installer `LaserStudioPro_Setup-<version>-Windows.exe` from the
[releases page](https://github.com/Jgood3d/laser-studio-pro/releases/latest) and run it. It reuses the
folder of the previous installation and replaces the old version. Windows may show "Windows protected
your PC" again: see [Installation](installation.md#windows) to get past this message.

**Uninstall.** Open **Settings › Apps › Installed apps** (on Windows 10: **Settings › Apps**), look for
**Laser Studio Pro**, then **Uninstall**. The association of `.lsp` projects is removed at the same time.

## macOS { #macos }

**Update.** Download the new disk image (`…_macos_arm64.dmg` or `…_macos_x86_64.dmg`), open it and drag
**LaserStudioPro** to **Applications**; agree to replace the old version. macOS may again refuse to open
it at first start: see [Installation](installation.md#macos).

**Uninstall.** Drag **LaserStudioPro** from the **Applications** folder to the Trash, then empty it.

## Fedora, RHEL, CentOS Stream, Rocky Linux and AlmaLinux { #rpm }

Installed from the Copr repository (see [Installation](installation.md#fedora)), Laser Studio Pro is a
package like any other.

**Update.** New versions come with the system updates (Software, or the `sudo dnf upgrade` command). To
update only Laser Studio Pro:

```bash
sudo dnf upgrade laser-studio-pro
```

**Uninstall.**

```bash
sudo dnf remove laser-studio-pro
```

To remove the Copr repository too:

```bash
sudo dnf copr remove alemorvan/laser-studio-pro
```

## Debian and Ubuntu (.deb package) { #debian }

**Update.** Download the new `laser-studio-pro_<version>_all.deb`, then run the same command as for the
installation:

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

**Uninstall.**

```bash
sudo apt remove laser-studio-pro
```

## AppImage { #appimage }

**Update.** Download the new AppImage, make it executable
(`chmod +x LaserStudioPro-<version>-x86_64.AppImage`), run it, then delete the old one.

**Uninstall.** Simply delete the `.AppImage` file: nothing else was installed.

## From source { #sources }

**Update.** In the repository folder, with the environment activated:

```bash
git pull
pip install -r requirements-linux.txt      # requirements-windows.txt on Windows
```

**Uninstall.** Delete the repository folder (the `.venv` environment is inside it).

## Where your data is { #donnees }

Your **projects** (`.lsp`) are where you saved them: none of the operations on this page touch them. The
rest is stored in two places, which stay in place after an uninstallation.

**The preferences**: the chosen machine and its profiles, the layers and materials, the language, the
theme, the window layout, the recent projects.

| System | Location |
|---|---|
| Windows | registry, key `HKEY_CURRENT_USER\Software\LaserStudioPro` |
| macOS | folder `~/Library/Preferences/`, files `com.laserstudiopro.UIConfig.plist`, `com.laserstudiopro.MachineConfig.plist` and `com.laserstudiopro.AppConfig.plist` |
| Linux | folder `~/.config/LaserStudioPro/` |

**The data**: the automatic backup of the current project, the queue, the engraving history, the macros,
your own machines (`machines` folder), the camera settings, your presets (image, text, box), the
thumbnails of the design library and the downloaded library, if any (`library-downloaded` folder).

| System | Location |
|---|---|
| Windows | `%APPDATA%\LaserStudioPro\` |
| macOS | `~/Library/Application Support/LaserStudioPro/` |
| Linux | `~/.local/share/LaserStudioPro/` |

The **Help › Diagnostic log…** menu shows the exact path of the data folder on your computer (line
"Données").

The designs of the library come with the program: they are replaced on each update, without you having to
do anything. Between two versions, the **Update…** button of the library
[gets the new designs](aide/outil-bibliotheque.md#mettre-a-jour).

**To change computers or keep a copy**, export your materials (**Configure** step, `.json` file) and your
macros (**File › Settings…**, **Macros** page, `.yaml` file), or copy the data folder.

## Starting from scratch { #repartir-de-zero }

If Laser Studio Pro behaves strangely (badly placed window, inconsistent settings, crash at startup), you
can make it forget everything to find it again as on the first start. It is better to **rename** the
folders than to delete them: you will be able to go back.

1. Close Laser Studio Pro.
2. Set the **preferences** aside, depending on your system (see just below).
3. Start Laser Studio Pro again. The **First steps** window comes back: choose your machine as on the
   first day (see the [first start](guide/premier-demarrage.md)).
4. If the problem persists, close the application again and also rename the **data** folder (table
   above). Careful: you then lose the automatic backup, the queue, the history, the macros and the
   machines you added, unless you take them back from the renamed folder.

**On Linux**, rename the `~/.config/LaserStudioPro/` folder, for example to `LaserStudioPro.old`.

**On Windows**, the preferences are in the registry. Open the registry editor (Windows key, type
`regedit`), go to `HKEY_CURRENT_USER\Software\LaserStudioPro`, use **File › Export** to keep a copy, then
delete the `LaserStudioPro` key. To go back, double-clicking the exported file puts it back in place.

**On macOS**, type in the Terminal. The first three lines keep a copy on the Desktop; the next three erase
the preferences:

```bash
defaults export com.laserstudiopro.UIConfig ~/Desktop/UIConfig.plist
defaults export com.laserstudiopro.MachineConfig ~/Desktop/MachineConfig.plist
defaults export com.laserstudiopro.AppConfig ~/Desktop/AppConfig.plist
defaults delete com.laserstudiopro.UIConfig
defaults delete com.laserstudiopro.MachineConfig
defaults delete com.laserstudiopro.AppConfig
```

If nothing helps, ask for help and attach the diagnostic log: see [Getting help](obtenir-de-l-aide.md).
