# Installation

Laser Studio Pro installs on Windows, macOS and Linux. The files to download are on the
[releases page](https://github.com/Jgood3d/laser-studio-pro/releases/latest): take the one for your
system in the **Assets** list, at the bottom of the release.

| System | Versions | What you need |
|---|---|---|
| [Windows](#windows) | 10 and 11 | installer `LaserStudioPro_Setup-<version>-Windows.exe` |
| [macOS](#macos) | Apple Silicon (arm64) and Intel (x86_64) | disk image `LaserStudioPro_<version>_macos_arm64.dmg` or `…_macos_x86_64.dmg` |
| [Fedora](#fedora) | 43, 44, 45 | [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) repository |
| [RHEL, CentOS Stream, Rocky Linux, AlmaLinux](#rhel-10) | 10 | same Copr repository, with EPEL and CRB |
| [Debian, Ubuntu](#debian-ubuntu) | Debian 13, Ubuntu 25.04 and newer | package `laser-studio-pro_<version>_all.deb` |
| [Other Linux](#appimage) | Ubuntu 22.04 and 24.04, Debian 12, RHEL / Rocky / Alma 9… (x86_64) | `LaserStudioPro-<version>-x86_64.AppImage` |
| [From source](#sources) | Python 3.10 to 3.14 | the git repository and pip |

After installing, read the [safety rules](guide/securite.md) then follow the
[first start](guide/premier-demarrage.md). See also [Update, uninstall](mettre-a-jour.md).

!!! warning "Safety first"

    A laser engraver is a dangerous machine: never leave it unattended while it works, wear
    protective glasses suited to its wavelength, ventilate the fumes and keep an extinguisher close
    by. Never engrave PVC or vinyl: they release toxic and corrosive gases.

## Windows { #windows }

1. Download `LaserStudioPro_Setup-<version>-Windows.exe`.
2. Run it. The installer suggests a folder in *Program Files* (you can change it) and, if you tick
   it, a desktop shortcut.
3. Laser Studio Pro appears in the Start menu. Double-clicking a `.lsp` project opens it directly.

**Windows shows "Windows protected your PC"?** That is expected: the installer is not digitally
signed (a code signing certificate is expensive, and the programs that offer one to free software
require a project that is already very well known). Windows SmartScreen distrusts any unsigned
program it rarely sees. To continue:

1. click **More info**;
2. check that the publisher is "Unknown publisher" and that the file really comes from the project's
   [releases page](https://github.com/Jgood3d/laser-studio-pro/releases/latest);
3. click **Run anyway**.

Your antivirus may also ask for a confirmation. The same message may come back with each new version.

**The engraver does not appear in the port list?** The USB driver of the engraver's board is often
missing (a "CH340" or "CP210x" driver, provided by the manufacturer). The **Port not showing up?**
button, next to the port list, explains what to install.

## macOS { #macos }

1. Download the disk image for your Mac: `…_macos_arm64.dmg` for an Apple Silicon Mac (M1, M2,
   M3… chip), `…_macos_x86_64.dmg` for a Mac with an Intel processor. The **Apple › About This Mac**
   menu shows your Mac's chip.
2. Open the disk image and drag **LaserStudioPro** to the **Applications** folder.

**macOS refuses to open the application?** It is not signed with an Apple developer account:
Gatekeeper blocks it at first start. Right-click (or Ctrl-click) the application, then **Open**. On
recent macOS versions, if that choice does not appear, open **System Settings › Privacy & Security**
right after the attempt to open it, then click **Open Anyway**. Another way, in the Terminal:

```bash
xattr -dr com.apple.quarantine /Applications/LaserStudioPro.app
```

This only needs to be done once per version.

## Fedora { #fedora }

On Fedora 43, 44 and 45 (x86_64 and aarch64), Laser Studio Pro installs from the project's
[Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) repository:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro
sudo dnf install laser-studio-pro
```

The application appears in the applications menu (Stencil Studio with a right-click on its icon)
and also starts with the `laser-studio-pro` command. Updates come with the system's.

Stencil Studio's AI subject detection is optional; to add it:

```bash
sudo dnf install --setopt=install_weak_deps=False python3-onnxruntime
```

Do not forget the [USB port permissions](#port-usb-linux).

## RHEL, CentOS Stream, Rocky Linux and AlmaLinux 10 { #rhel-10 }

The same Copr repository serves the Red Hat Enterprise Linux 10 family (x86_64 and aarch64). It
relies on [EPEL](https://docs.fedoraproject.org/en-US/epel/), which also needs the CRB repository.
First enable EPEL and CRB:

```bash
# CentOS Stream, Rocky Linux, AlmaLinux
sudo dnf config-manager --set-enabled crb
sudo dnf install epel-release

# Red Hat Enterprise Linux
sudo subscription-manager repos --enable codeready-builder-for-rhel-10-$(arch)-rpms
sudo dnf install https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm
```

Then, on all these distributions:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro epel-10-$(arch)
sudo dnf install laser-studio-pro
```

Stencil Studio's AI subject detection is not available there (`onnxruntime` is not in EPEL 10).
The rest is as on Fedora, [USB port permissions](#port-usb-linux) included.

## Debian and Ubuntu { #debian-ubuntu }

On Debian 13 (trixie), or Ubuntu 25.04 and newer, download `laser-studio-pro_<version>_all.deb`,
then:

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

The package uses the system's Python libraries and installs the menu entry. For a new version,
download the new package and run the same command again.

Ubuntu 22.04 and 24.04, and Debian 12, too old for this package, use the [AppImage](#appimage).

## AppImage (other Linux) { #appimage }

The AppImage is a single file that runs without installation (x86_64):

```bash
chmod +x LaserStudioPro-<version>-x86_64.AppImage
./LaserStudioPro-<version>-x86_64.AppImage
```

It needs FUSE 2 to mount itself: package `fuse-libs` on RHEL, Rocky Linux and AlmaLinux 9,
`libfuse2` (or `libfuse2t64` on Ubuntu 24.04) on Debian and Ubuntu. Without FUSE 2, the
`--appimage-extract-and-run` option starts the AppImage without mounting it.

## USB port permissions (Linux) { #port-usb-linux }

On Linux, your user must belong to the `dialout` group to talk to the engraver over the USB port:

```bash
sudo usermod -aG dialout $USER
```

Log out and back in for the change to take effect (the `groups` command must then show `dialout`).
If the port still does not appear, try another USB cable: some are for charging only and do not
carry data.

## From source { #sources }

For other systems, or to try the development version, Laser Studio Pro runs from the git repository
with Python 3.10 to 3.14:

```bash
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-linux.txt      # requirements-windows.txt on Windows
python main.py
```

On Debian and Ubuntu, the `venv` module is a separate package: `sudo apt install python3-venv`.
To update: `git pull`, then the same `pip install` command.

A few details:

- `numba` is optional: it speeds up photo dithering (about a hundred times). Without it, the
  application works, but dithering is slow.
- The environment must be activated (`source .venv/bin/activate`) in each new terminal before
  running `python main.py`.
- The error `ModuleNotFoundError: No module named 'PyQt6'` while PyQt6 is installed almost always
  comes from an environment mixing two Python versions: delete `.venv` and create it again.
- On Linux, do not forget the [USB port permissions](#port-usb-linux).

**RHEL, Rocky Linux and AlmaLinux 9** do not have PyQt6 in their repositories. Besides the
[AppImage](#appimage), Laser Studio Pro runs there from source with the distribution's Python 3.12
(the default Python 3.9 is too old); some of the libraries Qt needs come from EPEL:

```bash
sudo dnf install epel-release
sudo dnf install git python3.12 xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms \
    xcb-util-renderutil libxkbcommon-x11
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3.12 -m venv ~/laser-studio-pro-venv
~/laser-studio-pro-venv/bin/pip install -r requirements-linux.txt
~/laser-studio-pro-venv/bin/python main.py
```

## At first start

A safety warning asks for a confirmation at startup: a laser engraver must never work unattended.
Its "Don't show at every startup" box limits it to a reminder every 30 startups. The interface follows
your system's language (English otherwise); it can be changed in **File › Settings… › Language and
theme** (English, French, German or Spanish). The **First steps** window then guides you to choose your machine and connect: choose your
engraver in the catalog, connect, home the machine, and try a framing.

The detailed guide of the first start is in [First start](guide/premier-demarrage.md).

## The Compagnon (Raspberry Pi)

The Compagnon, which lets you engrave remotely from a Raspberry Pi (or a PC) connected to the
engraver, installs separately: see the [Compagnon page](compagnon.md).
