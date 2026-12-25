# Installation

Laser Studio Pro lässt sich unter Windows, macOS und Linux installieren. Die Dateien zum Herunterladen
finden Sie auf der [Seite der Veröffentlichungen](https://github.com/Jgood3d/laser-studio-pro/releases/latest):
Nehmen Sie die Datei für Ihr System aus der Liste **Assets**, unten bei der Version.

| System | Versionen | Was Sie brauchen |
|---|---|---|
| [Windows](#windows) | 10 und 11 | Installationsprogramm `LaserStudioPro_Setup-<version>-Windows.exe` |
| [macOS](#macos) | Apple Silicon (arm64) und Intel (x86_64) | Disk-Image `LaserStudioPro_<version>_macos_arm64.dmg` oder `…_macos_x86_64.dmg` |
| [Fedora](#fedora) | 43, 44, 45 | [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/)-Repository |
| [RHEL, CentOS Stream, Rocky Linux, AlmaLinux](#rhel-10) | 10 | dasselbe Copr-Repository, mit EPEL und CRB |
| [Debian, Ubuntu](#debian-ubuntu) | Debian 13, Ubuntu 25.04 und neuer | Paket `laser-studio-pro_<version>_all.deb` |
| [Andere Linux](#appimage) | Ubuntu 22.04 und 24.04, Debian 12, RHEL / Rocky / Alma 9… (x86_64) | `LaserStudioPro-<version>-x86_64.AppImage` |
| [Aus dem Quellcode](#sources) | Python 3.10 bis 3.14 | das Git-Repository und pip |

!!! warning "Sicherheit zuerst"

    Ein Lasergravierer ist eine gefährliche Maschine: Lassen Sie ihn während der Arbeit nie
    unbeaufsichtigt, tragen Sie eine zur Wellenlänge passende Schutzbrille, lüften Sie die Dämpfe ab
    und halten Sie einen Feuerlöscher bereit. Gravieren Sie nie PVC oder Vinyl: Sie setzen giftige und
    ätzende Gase frei.

## Windows { #windows }

1. Laden Sie `LaserStudioPro_Setup-<version>-Windows.exe` herunter.
2. Starten Sie die Datei. Das Installationsprogramm schlägt einen Ordner unter *Program Files* vor
   (Sie können ihn ändern) und, wenn Sie es ankreuzen, eine Verknüpfung auf dem Desktop.
3. Laser Studio Pro erscheint im Startmenü. Ein Doppelklick auf ein `.lsp`-Projekt öffnet es direkt.

**Windows zeigt „Der Computer wurde durch Windows geschützt“?** Das ist normal: Das
Installationsprogramm ist nicht digital signiert (ein Signaturzertifikat ist teuer, und die
Programme, die freier Software eines schenken, verlangen ein bereits sehr bekanntes Projekt). Windows
SmartScreen misstraut jedem nicht signierten Programm, das es selten sieht. Um fortzufahren:

1. Klicken Sie auf **Weitere Informationen**.
2. Prüfen Sie, dass als Herausgeber „Unbekannter Herausgeber“ steht und dass die Datei wirklich von
   der [Seite der Veröffentlichungen](https://github.com/Jgood3d/laser-studio-pro/releases/latest)
   des Projekts stammt.
3. Klicken Sie auf **Trotzdem ausführen**.

Auch Ihr Virenschutz kann eine Bestätigung verlangen. Dieselbe Meldung kann bei jeder neuen Version
wiederkommen.

**Der Gravierer erscheint nicht in der Liste der Anschlüsse?** Oft fehlt der USB-Treiber der
Steuerplatine (ein Treiber „CH340“ oder „CP210x“, vom Hersteller geliefert). Die Schaltfläche
**Port nicht gefunden?** neben der Liste der Anschlüsse erklärt, was zu installieren ist.

## macOS { #macos }

1. Laden Sie das Disk-Image für Ihren Mac herunter: `…_macos_arm64.dmg` für einen Mac mit Apple
   Silicon (Chip M1, M2, M3…), `…_macos_x86_64.dmg` für einen Mac mit Intel-Prozessor. Das Menü
   **Apple › Über diesen Mac** zeigt den Chip Ihres Macs.
2. Öffnen Sie das Disk-Image und ziehen Sie **LaserStudioPro** in den Ordner **Programme**.

**macOS verweigert das Öffnen der Anwendung?** Sie ist nicht mit einem Apple-Entwicklerkonto
signiert: Gatekeeper blockiert sie beim ersten Start. Klicken Sie mit der rechten Maustaste (oder
Ctrl-Klick) auf die Anwendung und dann auf **Öffnen**. Erscheint diese Auswahl bei neueren
macOS-Versionen nicht, öffnen Sie gleich nach dem Öffnungsversuch **Systemeinstellungen ›
Datenschutz & Sicherheit** und klicken Sie auf **Dennoch öffnen**. Oder im Terminal:

```bash
xattr -dr com.apple.quarantine /Applications/LaserStudioPro.app
```

Das ist nur einmal pro Version nötig.

## Fedora { #fedora }

Unter Fedora 43, 44 und 45 (x86_64 und aarch64) wird Laser Studio Pro aus dem
[Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/)-Repository des Projekts
installiert:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro
sudo dnf install laser-studio-pro
```

Die Anwendung erscheint im Anwendungsmenü (Stencil Studio per Rechtsklick auf ihr Symbol) und
startet auch mit dem Befehl `laser-studio-pro`. Updates kommen mit denen des Systems.

Die KI-Motiverkennung von Stencil Studio ist optional; so fügen Sie sie hinzu:

```bash
sudo dnf install --setopt=install_weak_deps=False python3-onnxruntime
```

Vergessen Sie nicht die [Rechte am USB-Anschluss](#port-usb-linux).

## RHEL, CentOS Stream, Rocky Linux und AlmaLinux 10 { #rhel-10 }

Dasselbe Copr-Repository bedient die Familie von Red Hat Enterprise Linux 10 (x86_64 und aarch64).
Es stützt sich auf [EPEL](https://docs.fedoraproject.org/en-US/epel/), das auch das Repository CRB
benötigt. Aktivieren Sie zuerst EPEL und CRB:

```bash
# CentOS Stream, Rocky Linux, AlmaLinux
sudo dnf config-manager --set-enabled crb
sudo dnf install epel-release

# Red Hat Enterprise Linux
sudo subscription-manager repos --enable codeready-builder-for-rhel-10-$(arch)-rpms
sudo dnf install https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm
```

Dann auf all diesen Distributionen:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro epel-10-$(arch)
sudo dnf install laser-studio-pro
```

Die KI-Motiverkennung von Stencil Studio ist dort nicht verfügbar (`onnxruntime` gibt es in EPEL 10
nicht). Der Rest ist wie unter Fedora, [Rechte am USB-Anschluss](#port-usb-linux) inbegriffen.

## Debian und Ubuntu { #debian-ubuntu }

Unter Debian 13 (trixie) oder Ubuntu 25.04 und neuer laden Sie `laser-studio-pro_<version>_all.deb`
herunter, dann:

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

Das Paket nutzt die Python-Bibliotheken des Systems und legt den Menüeintrag an. Für eine neue
Version laden Sie das neue Paket herunter und führen denselben Befehl erneut aus.

Ubuntu 22.04 und 24.04 sowie Debian 12, zu alt für dieses Paket, verwenden das [AppImage](#appimage).

## AppImage (andere Linux) { #appimage }

Das AppImage ist eine einzelne Datei, die ohne Installation startet (x86_64):

```bash
chmod +x LaserStudioPro-<version>-x86_64.AppImage
./LaserStudioPro-<version>-x86_64.AppImage
```

Es braucht FUSE 2, um sich einzuhängen: Paket `fuse-libs` unter RHEL, Rocky Linux und AlmaLinux 9,
`libfuse2` (oder `libfuse2t64` unter Ubuntu 24.04) unter Debian und Ubuntu. Ohne FUSE 2 startet die
Option `--appimage-extract-and-run` das AppImage, ohne es einzuhängen.

## Rechte am USB-Anschluss (Linux) { #port-usb-linux }

Unter Linux muss Ihr Benutzer zur Gruppe `dialout` gehören, um über den USB-Anschluss mit dem
Gravierer zu sprechen:

```bash
sudo usermod -aG dialout $USER
```

Melden Sie sich ab und wieder an, damit die Änderung wirkt (der Befehl `groups` muss dann `dialout`
anzeigen). Erscheint der Anschluss immer noch nicht, probieren Sie ein anderes USB-Kabel: Manche
laden nur und übertragen keine Daten.

## Aus dem Quellcode { #sources }

Für andere Systeme, oder um die Entwicklungsversion auszuprobieren, startet Laser Studio Pro aus dem
Git-Repository mit Python 3.10 bis 3.14:

```bash
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-linux.txt      # requirements-windows.txt unter Windows
python main.py
```

Unter Debian und Ubuntu ist das Modul `venv` ein eigenes Paket: `sudo apt install python3-venv`.
Zum Aktualisieren: `git pull`, dann derselbe Befehl `pip install`.

Einige Hinweise:

- `numba` ist optional: Es beschleunigt das Rastern von Fotos (etwa hundertfach). Ohne es
  funktioniert die Anwendung, aber das Rastern ist langsam.
- Die Umgebung muss in jedem neuen Terminal aktiviert werden (`source .venv/bin/activate`), bevor
  Sie `python main.py` starten.
- Der Fehler `ModuleNotFoundError: No module named 'PyQt6'`, obwohl PyQt6 installiert ist, kommt fast
  immer von einer Umgebung, die zwei Python-Versionen mischt: Löschen Sie `.venv` und legen Sie es neu
  an.
- Unter Linux: Vergessen Sie nicht die [Rechte am USB-Anschluss](#port-usb-linux).

**RHEL, Rocky Linux und AlmaLinux 9** haben PyQt6 nicht in ihren Repositorys. Neben dem
[AppImage](#appimage) startet Laser Studio Pro dort aus dem Quellcode mit dem Python 3.12 der
Distribution (das Standard-Python 3.9 ist zu alt); einige der von Qt benötigten Bibliotheken kommen
aus EPEL:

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

## Beim ersten Start

Beim Start fragt eine Sicherheitswarnung nach einer Bestätigung: Ein Lasergravierer darf nie
unbeaufsichtigt arbeiten. Ihr Kästchen „Nicht bei jedem Start anzeigen“ beschränkt sie auf eine
Erinnerung alle 30 Starts. Die Oberfläche folgt der Sprache Ihres Systems (sonst Englisch); sie lässt
sich unter **Datei › Einstellungen… › Sprache und Design** ändern (Deutsch, Englisch, Französisch
oder Spanisch). Das Fenster **Erste Schritte** führt Sie dann: Gravierer im Katalog wählen,
verbinden, Referenzfahrt ausführen und eine Rahmenfahrt ausprobieren.

Die ausführliche Anleitung zum ersten Start gibt es vorerst
[auf Französisch](https://jgood3d.github.io/laser-studio-pro/guide/premier-demarrage/).

## Der Compagnon (Raspberry Pi)

Der Compagnon, mit dem Sie aus der Ferne über einen Raspberry Pi (oder einen PC) gravieren, der am
Gravierer angeschlossen ist, wird separat installiert: siehe die
[Seite des Compagnon](https://jgood3d.github.io/laser-studio-pro/compagnon/) (auf Französisch).
