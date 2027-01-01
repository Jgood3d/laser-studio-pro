# Aktualisieren, deinstallieren

Eine neue Version von Laser Studio Pro wird über die alte installiert: Ihre Projekte, Ihre Maschinen, Ihre
Ebenen und Ihre Einstellungen bleiben erhalten. Auch das Deinstallieren des Programms löscht sie nicht.
Diese Seite erklärt das Vorgehen für jedes System, wo Ihre Daten liegen und wie Sie bei Problemen bei null
anfangen.

Die Neuerungen jeder Version sind unter [Neuigkeiten](nouveautes/index.md) beschrieben. Schließen Sie vor
jeder Aktualisierung oder Deinstallation **Laser Studio Pro**.

## Windows { #windows }

**Aktualisieren.** Laden Sie das neue Installationsprogramm `LaserStudioPro_Setup-<version>-Windows.exe`
von der [Seite der Veröffentlichungen](https://github.com/Jgood3d/laser-studio-pro/releases/latest)
herunter und starten Sie es. Es übernimmt den Ordner der vorigen Installation und ersetzt die alte Version.
Windows kann erneut „Der Computer wurde durch Windows geschützt“ anzeigen: Siehe
[Installation](installation.md#windows), um diese Meldung zu überspringen.

**Deinstallieren.** Öffnen Sie **Einstellungen › Apps › Installierte Apps** (unter Windows 10:
**Einstellungen › Apps**), suchen Sie **Laser Studio Pro** und wählen Sie **Deinstallieren**. Die
Verknüpfung der `.lsp`-Projekte wird dabei ebenfalls entfernt.

## macOS { #macos }

**Aktualisieren.** Laden Sie das neue Disk-Image herunter (`…_macos_arm64.dmg` oder `…_macos_x86_64.dmg`),
öffnen Sie es und ziehen Sie **LaserStudioPro** in **Programme**; bestätigen Sie das Ersetzen der alten
Version. macOS kann das Öffnen beim ersten Start erneut verweigern: siehe
[Installation](installation.md#macos).

**Deinstallieren.** Ziehen Sie **LaserStudioPro** aus dem Ordner **Programme** in den Papierkorb und leeren
Sie ihn.

## Fedora, RHEL, CentOS Stream, Rocky Linux und AlmaLinux { #rpm }

Aus dem Copr-Repository installiert (siehe [Installation](installation.md#fedora)), ist Laser Studio Pro ein
Paket wie jedes andere.

**Aktualisieren.** Neue Versionen kommen mit den Systemaktualisierungen (Software oder der Befehl
`sudo dnf upgrade`). Um nur Laser Studio Pro zu aktualisieren:

```bash
sudo dnf upgrade laser-studio-pro
```

**Deinstallieren.**

```bash
sudo dnf remove laser-studio-pro
```

Um auch das Copr-Repository zu entfernen:

```bash
sudo dnf copr remove alemorvan/laser-studio-pro
```

## Debian und Ubuntu (.deb-Paket) { #debian }

**Aktualisieren.** Laden Sie das neue `laser-studio-pro_<version>_all.deb` herunter und führen Sie dann
denselben Befehl wie bei der Installation aus:

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

**Deinstallieren.**

```bash
sudo apt remove laser-studio-pro
```

## AppImage { #appimage }

**Aktualisieren.** Laden Sie das neue AppImage herunter, machen Sie es ausführbar
(`chmod +x LaserStudioPro-<version>-x86_64.AppImage`), starten Sie es und löschen Sie dann das alte.

**Deinstallieren.** Löschen Sie einfach die `.AppImage`-Datei: Sonst wurde nichts installiert.

## Aus dem Quellcode { #sources }

**Aktualisieren.** Im Ordner des Repositorys, mit aktivierter Umgebung:

```bash
git pull
pip install -r requirements-linux.txt      # requirements-windows.txt unter Windows
```

**Deinstallieren.** Löschen Sie den Ordner des Repositorys (die Umgebung `.venv` liegt darin).

## Wo Ihre Daten liegen { #donnees }

Ihre **Projekte** (`.lsp`) liegen dort, wo Sie sie gespeichert haben: Keiner der Vorgänge auf dieser Seite
berührt sie. Der Rest liegt an zwei Orten, die nach einer Deinstallation bestehen bleiben.

**Die Einstellungen**: die gewählte Maschine und ihre Profile, die Ebenen und Materialien, die Sprache, das
Design, die Anordnung des Fensters, die zuletzt geöffneten Projekte.

| System | Ort |
|---|---|
| Windows | Registrierung, Schlüssel `HKEY_CURRENT_USER\Software\LaserStudioPro` |
| macOS | Ordner `~/Library/Preferences/`, Dateien `com.laserstudiopro.UIConfig.plist`, `com.laserstudiopro.MachineConfig.plist` und `com.laserstudiopro.AppConfig.plist` |
| Linux | Ordner `~/.config/LaserStudioPro/` |

**Die Daten**: die automatische Sicherung des aktuellen Projekts, die Warteschlange, der Gravurverlauf, die
Makros, Ihre eigenen Maschinen (Ordner `machines`), die Kameraeinstellungen, Ihre Voreinstellungen (Bild,
Text, Box), die Vorschaubilder der Vorlagenbibliothek und gegebenenfalls die heruntergeladene Bibliothek
(Ordner `library-downloaded`).

| System | Ort |
|---|---|
| Windows | `%APPDATA%\LaserStudioPro\` |
| macOS | `~/Library/Application Support/LaserStudioPro/` |
| Linux | `~/.local/share/LaserStudioPro/` |

Das Menü **Hilfe › Diagnoseprotokoll…** zeigt den genauen Pfad des Datenordners auf Ihrem Computer (Zeile
„Données“).

Die Vorlagen der Bibliothek werden mit dem Programm geliefert: Sie werden bei jeder Aktualisierung ersetzt,
ohne dass Sie etwas tun müssen. Zwischen zwei Versionen
[holt die Schaltfläche **Aktualisieren…** der Bibliothek die neuen Vorlagen](aide/outil-bibliotheque.md#mettre-a-jour).

**Um den Computer zu wechseln oder eine Kopie aufzubewahren**, exportieren Sie Ihre Materialien (Schritt
**Konfigurieren**, `.json`-Datei) und Ihre Makros (**Datei › Einstellungen…**, Seite **Makros**,
`.yaml`-Datei), oder kopieren Sie den Datenordner.

## Bei null anfangen { #repartir-de-zero }

Wenn sich Laser Studio Pro seltsam verhält (falsch platziertes Fenster, widersprüchliche Einstellungen,
Absturz beim Start), können Sie es alles vergessen lassen, damit es wieder wie beim ersten Start ist. Es ist
besser, die Ordner **umzubenennen**, als sie zu löschen: So können Sie zurück.

1. Schließen Sie Laser Studio Pro.
2. Legen Sie die **Einstellungen** je nach System beiseite (siehe direkt darunter).
3. Starten Sie Laser Studio Pro neu. Das Fenster **Erste Schritte** erscheint wieder: Wählen Sie Ihre
   Maschine wie am ersten Tag (siehe [Erster Start](guide/premier-demarrage.md)).
4. Wenn das Problem bleibt, schließen Sie die Anwendung erneut und benennen Sie auch den **Datenordner** um
   (Tabelle oben). Achtung: Sie verlieren dann die automatische Sicherung, die Warteschlange, den Verlauf,
   die Makros und Ihre hinzugefügten Maschinen, es sei denn, Sie holen sie aus dem umbenannten Ordner zurück.

**Unter Linux** benennen Sie den Ordner `~/.config/LaserStudioPro/` um, zum Beispiel in
`LaserStudioPro.alt`.

**Unter Windows** liegen die Einstellungen in der Registrierung. Öffnen Sie den Registrierungs-Editor
(Windows-Taste, `regedit` eingeben), gehen Sie zu `HKEY_CURRENT_USER\Software\LaserStudioPro`, wählen Sie
**Datei › Exportieren**, um eine Kopie aufzubewahren, und löschen Sie dann den Schlüssel `LaserStudioPro`.
Um zurückzugehen, stellt ein Doppelklick auf die exportierte Datei ihn wieder her.

**Unter macOS** geben Sie im Terminal ein. Die ersten drei Zeilen legen eine Kopie auf dem Schreibtisch ab;
die drei folgenden löschen die Einstellungen:

```bash
defaults export com.laserstudiopro.UIConfig ~/Desktop/UIConfig.plist
defaults export com.laserstudiopro.MachineConfig ~/Desktop/MachineConfig.plist
defaults export com.laserstudiopro.AppConfig ~/Desktop/AppConfig.plist
defaults delete com.laserstudiopro.UIConfig
defaults delete com.laserstudiopro.MachineConfig
defaults delete com.laserstudiopro.AppConfig
```

Wenn nichts hilft, bitten Sie um Hilfe und hängen Sie das Diagnoseprotokoll an: siehe
[Hilfe erhalten](obtenir-de-l-aide.md).
