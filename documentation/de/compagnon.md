# Pakete von Laser Studio Compagnon (Debian, RPM)

Zwei Pakete: `.deb` für Debian und Raspberry Pi OS (unten), RPM für Fedora und RHEL 10 (Rocky Linux,
AlmaLinux, CentOS Stream; siehe [RPM-Paket](#paquet-rpm-fedora-rhel-10)).

## Debian-Paket

`build-deb.sh` baut `laser-studio-compagnon_<version>_all.deb`: ein einziges Paket für Raspberry Pi (arm64)
und PC (amd64), mit den Python-Bibliotheken von Debian (Flask, cryptography, zeroconf, Gunicorn…). OpenCV
(`python3-opencv`, Kameras) wird nur empfohlen: Ohne es funktioniert der Compagnon ohne Kamera. APIFlask, das
in Debian fehlt, ist in `/usr/lib/laser-compagnon` mitgeliefert: Das Wheel von PyPI wird beim Bauen
heruntergeladen und über seine SHA-256-Prüfsumme geprüft (`APIFLASK_VERSION` / `APIFLASK_SHA256` im Skript;
zusammen zu aktualisieren).

**Unterstützte Systeme**: Debian 13 (trixie) und neuer, also das aktuelle Raspberry Pi OS (64 Bit).

### Installieren

```bash
sudo apt install ./laser-studio-compagnon_1.0.0_all.deb
```

Die Installation:

- legt den Systembenutzer `laser-compagnon` an (der Dienst läuft nie als root);
- legt `/var/lib/laser-compagnon` (Daten) und `/etc/laser-compagnon/tls` (Zertifikat) mit Rechten `700` an;
- erzeugt das HTTPS-Zertifikat und zeigt seinen Fingerabdruck an;
- aktiviert und startet den Dienst `laser-studio-compagnon` (Port 8443), der im lokalen Netzwerk (mDNS)
  angekündigt wird.

Danach, um Laser Studio zu koppeln: `sudo laser-compagnon pair --admin` (6-stelliger Code, 5 Minuten). Von
root gestartet, läuft der Befehl unter dem Benutzer des Dienstes.

**Webseite**: `https://<Adresse des Compagnon>:8443/`, in einem Browser (auch auf dem Telefon). Maschinen und
Gravuren live, Dateien, Steuerung, Kameras, Verwaltung. Anmeldung mit dem Administratorpasswort
(`sudo laser-compagnon set-password` zum Festlegen) oder mit einem Code von `laser-compagnon pair` (Bediener,
oder Administrator mit `--admin`). Der Browser warnt vor dem selbstsignierten Zertifikat: Vergleichen Sie
seinen Fingerabdruck mit dem von `laser-compagnon fingerprint` angezeigten, bevor Sie es annehmen.

| Inhalt | Ort |
| --- | --- |
| Einstellungen | `/etc/laser-compagnon/config.toml` (dann `sudo systemctl restart laser-studio-compagnon`) |
| Zertifikat und Schlüssel | `/etc/laser-compagnon/tls/` |
| Daten, gekoppelte Clients, Maschinen | `/var/lib/laser-compagnon/` |
| Protokoll | `journalctl -u laser-studio-compagnon` und `/var/lib/laser-compagnon/logs/compagnon.log` (3 × 1 MB) |
| Makros | `/var/lib/laser-compagnon/macros.yaml` (über die API geändert, `PUT /api/1/macros`) |

Die Webseite zeigt auch die Makros (Bestätigung verlangt, wenn ein Makro den Laser einschaltet) und für den
Administrator eine G-Code-Konsole und den Systemzustand (freier Speicherplatz, Temperatur).
`GET /api/1/logs` (Administrator) lädt die Protokolle des Dienstes und der letzten Gravuren als ZIP herunter,
zum Beilegen zu einer Meldung.

**Ruhezustand**: Während einer Gravur verhindert der Compagnon den Ruhezustand des PCs und die Wirkung des
Zuklappens eines Laptops (`systemd-inhibit`, sichtbar mit `systemd-inhibit --list`). Dafür installiert das
Paket eine polkit-Regel (`/usr/share/polkit-1/rules.d/50-laser-studio-compagnon.rules`), die das dem Benutzer
`laser-compagnon` erlaubt, und nur ihm; `polkitd` muss installiert sein (vom Paket empfohlen). Außerhalb von
Gravuren bleibt der Ruhezustand erlaubt: Ein Compagnon im Ruhezustand antwortet nicht mehr; deaktivieren Sie
dann den Ruhezustand des PCs, wenn er erreichbar bleiben muss.

**Herunterfahren und Neustart aus der Ferne**: Ein Administrator der API fährt den Computer des Compagnon
herunter oder startet ihn neu (`POST /api/1/system/power`, `{"action": "poweroff"}` oder `"reboot"`; in Laser
Studio die Schaltflächen unter *Datei › Einstellungen › Laser Studio Compagnon*). Während einer Gravur
verweigert. Dieselbe polkit-Regel erlaubt diese beiden Aktionen dem Benutzer `laser-compagnon`, auch bei
anderen offenen Sitzungen, aber nie gegen die Sperre eines anderen Programms (zum Beispiel eines laufenden
Updates). Nach einem Update von einer Version ohne diese Regel verweigert polkit (`power_refused`), bis das
Paket aktuell ist.

**Update während einer Gravur**: verweigert (das Stoppen des Dienstes würde die Gravur stoppen). Warten Sie das
Ende ab oder brechen Sie die Gravur ab und starten Sie dann `apt upgrade` erneut; um das zu übergehen:
`sudo LASER_COMPAGNON_FORCE=1 apt upgrade`.

Simulierter Lasergravierer, um ohne Maschine zu testen: `sudo systemctl edit laser-studio-compagnon`, `[Service]`
und dann `Environment=LASER_STUDIO_SIMULATION=1` hinzufügen und den Dienst neu starten.

`apt remove` behält die Daten; `apt purge` löscht die Daten und das Zertifikat (die Clients müssen nach einer
Neuinstallation erneut gekoppelt werden).

### Bauen

```bash
packaging/compagnon/build-deb.sh            # → dist/deb/laser-studio-compagnon_<version>_all.deb
packaging/compagnon/build-deb.sh --test     # installiert dann, startet und befragt den Dienst, und entfernt ihn
```

- Unter Debian oder Ubuntu mit `dpkg-buildpackage` wird vor Ort gebaut (zuerst
  `build-essential debhelper dh-python python3-all ca-certificates` installieren); sonst in einem Container
  `debian:trixie` (podman, sonst docker). Zugang zu PyPI nötig (APIFlask).
- **Version**: die aus `src/laser_compagnon/__init__.py` bei einem Tag (Release von Laser Studio); sonst eine
  Entwicklungsversion `<version>~git<JJJJMMTT>.<Anzahl Commits>.<Commit>`.
- Die Release-CI (`.github/workflows/release.yml`, Job `debian`) baut dieses Paket zusammen mit dem von Laser
  Studio, prüft, dass der Dienst antwortet, und hängt es an das Release an.

## RPM-Paket (Fedora, RHEL 10) { #paquet-rpm-fedora-rhel-10 }

`laser-studio-compagnon.spec` liefert denselben Dienst für Fedora und EPEL 10 (Rocky Linux, AlmaLinux, CentOS
Stream 10), mit den Python-Bibliotheken der Distribution. Es wird im Copr von Laser Studio gebaut
(`alemorvan/laser-studio-pro`, siehe `packaging/fedora/README.md`):

```bash
sudo dnf copr enable alemorvan/laser-studio-pro     # unter RHEL 10 zuerst: sudo dnf install epel-release
sudo dnf install laser-studio-compagnon
sudo systemctl enable --now laser-studio-compagnon
sudo firewall-cmd --permanent --add-port=8443/tcp --add-service=mdns && sudo firewall-cmd --reload
sudo laser-compagnon pair --admin
```

Unterschiede zum `.deb`:

- **Mitgelieferte Bibliotheken**: APIFlask und drei seiner Abhängigkeiten, die in Fedora und EPEL fehlen
  (`apispec`, `webargs`, `flask-marshmallow` 1.3.0, die letzte, die marshmallow 3 akzeptiert). Ihre Wheels
  sind Quellen des Spec, von `.copr/Makefile` von PyPI heruntergeladen und in `%prep` über ihre
  SHA-256-Prüfsumme geprüft (Versionen und Prüfsummen zusammen im Spec zu ändern).
- **Unter EPEL 10** fehlen auch `python3-flask-httpauth` und `python3-zeroconf`: Es sind die Fedora-Pakete,
  unverändert im Copr neu gebaut.
- **Dienst**: installiert, aber weder aktiviert noch gestartet (Fedora-Regel); `systemctl enable --now` und
  den Port in firewalld öffnen (8443 und mDNS, damit Laser Studio ihn findet).
- **Kameras**: `python3-opencv` wird nur vorgeschlagen (das von Fedora zieht VTK und Qt nach, etwa 600
  Pakete): `sudo dnf install python3-opencv`, um sie zu nutzen.
- **Benutzer** `laser-compagnon`: von `sysusers.d` angelegt (`laser-compagnon.sysusers`); unter EL 10 von
  `%pre` (das rpm von EL 10 würde ihn erst am Ende der Installation anlegen, nach dem Zertifikat).
- `dnf remove` behält Daten und Zertifikat (kein purge bei RPM): Löschen Sie `/var/lib/laser-compagnon` und
  `/etc/laser-compagnon/tls` von Hand, um von vorn zu beginnen. Das Update während einer Gravur wird ebenso
  verweigert (`sudo LASER_COMPAGNON_FORCE=1 dnf upgrade`, um das zu übergehen).

Lokal bauen und testen (gleiches Prinzip wie beim Paket von Laser Studio):

```bash
make -f .copr/Makefile srpm outdir=dist/srpm spec=packaging/compagnon/laser-studio-compagnon.spec
mock -r fedora-44-x86_64 --resultdir=dist/rpm --rebuild dist/srpm/laser-studio-compagnon-*.src.rpm
```

Unter EPEL 10 zuerst die beiden Abhängigkeiten (Fedora-Quellen) bauen, dann den Compagnon darüber:

```bash
dnf download --source python3-flask-httpauth python3-zeroconf
mock -r rocky+epel-10-x86_64 --chain --localrepo=dist/el10 \
    python-flask-httpauth-*.src.rpm python-zeroconf-*.src.rpm dist/srpm/laser-studio-compagnon-*.src.rpm
```

`%check` importiert jedes Modul des Dienstes: Eine fehlende Abhängigkeit lässt den Bau scheitern.

## Den Compagnon aus Laser Studio Pro verwenden

Kopplung, Gravieren aus der Ferne und Gravieren auf mehreren Lasergravierern parallel sind unter
[Die Werkzeuge](aide/outils.md#laser-studio-compagnon) beschrieben.
