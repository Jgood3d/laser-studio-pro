# Laser Studio Compagnon packages (Debian, RPM)

Two packages: `.deb` for Debian and Raspberry Pi OS (below), RPM for Fedora and RHEL 10 (Rocky Linux,
AlmaLinux, CentOS Stream; see [RPM package](#paquet-rpm-fedora-rhel-10)).

## Debian package

`build-deb.sh` builds `laser-studio-compagnon_<version>_all.deb`: a single package for Raspberry Pi
(arm64) and PC (amd64), using Debian's Python libraries (Flask, cryptography, zeroconf, Gunicorn…).
OpenCV (`python3-opencv`, cameras) is only recommended: without it, the Compagnon works without cameras.
APIFlask, which is not in Debian, is bundled in `/usr/lib/laser-compagnon`: the PyPI wheel is downloaded
at build time and checked against its SHA-256 hash (`APIFLASK_VERSION` / `APIFLASK_SHA256` in the
script; update them together).

**Supported systems**: Debian 13 (trixie) and newer, so current Raspberry Pi OS (64-bit).

### Install

```bash
sudo apt install ./laser-studio-compagnon_1.0.0_all.deb
```

The installation:

- creates the system user `laser-compagnon` (the service never runs as root);
- creates `/var/lib/laser-compagnon` (data) and `/etc/laser-compagnon/tls` (certificate), with mode `700`;
- generates the HTTPS certificate and shows its fingerprint;
- enables and starts the `laser-studio-compagnon` service (port 8443), announced on the local network (mDNS).

Then, to pair Laser Studio: `sudo laser-compagnon pair --admin` (6-digit code, valid 5 minutes).
Run as root, the command runs as the service user.

**Web page**: `https://<Compagnon address>:8443/`, in a browser (phones included). Machines and live
engravings, files, control, cameras, administration. Log in with the administrator password
(`sudo laser-compagnon set-password` to set it), or with a code from `laser-compagnon pair` (operator, or
administrator with `--admin`). The browser warns about the self-signed certificate: compare its fingerprint
with the one shown by `laser-compagnon fingerprint` before accepting it.

| Content | Location |
| --- | --- |
| Settings | `/etc/laser-compagnon/config.toml` (then `sudo systemctl restart laser-studio-compagnon`) |
| Certificate and key | `/etc/laser-compagnon/tls/` |
| Data, paired clients, machines | `/var/lib/laser-compagnon/` |
| Log | `journalctl -u laser-studio-compagnon`, and `/var/lib/laser-compagnon/logs/compagnon.log` (3 × 1 MB) |
| Macros | `/var/lib/laser-compagnon/macros.yaml` (changed through the API, `PUT /api/1/macros`) |

The web page also shows the macros (confirmation asked if a macro turns the laser on) and, for the
administrator, a G-Code console and the system state (free disk space, temperature). `GET /api/1/logs`
(administrator) downloads the logs of the service and of the latest engravings as a ZIP, to attach to a
report.

**Sleep**: during an engraving, the Compagnon prevents the PC from going to sleep, and blocks the effect of
closing a laptop lid (`systemd-inhibit`, visible with `systemd-inhibit --list`). For this, the package
installs a polkit rule (`/usr/share/polkit-1/rules.d/50-laser-studio-compagnon.rules`) that allows it for
the `laser-compagnon` user, and that user only; `polkitd` must be installed (recommended by the package).
Outside engravings, sleep stays allowed: a sleeping Compagnon no longer answers, so disable the PC's sleep
if it must stay reachable.

**Remote shutdown and restart**: an API administrator can shut down or restart the Compagnon's computer
(`POST /api/1/system/power`, `{"action": "poweroff"}` or `"reboot"`; in Laser Studio, buttons in
*File › Settings › Laser Studio Compagnon*). Refused during an engraving. The same polkit rule allows these
two actions for the `laser-compagnon` user, even with other sessions open, but never against another
program's block (an update in progress, for example). After updating from a version without this rule,
polkit refuses (`power_refused`) until the package is up to date.

**Update during an engraving**: refused (stopping the service would stop the engraving). Wait for the end,
or cancel the engraving, then run `apt upgrade` again; to override: `sudo LASER_COMPAGNON_FORCE=1 apt upgrade`.

Simulated engraver, to try without a machine: `sudo systemctl edit laser-studio-compagnon`, add
`[Service]` then `Environment=LASER_STUDIO_SIMULATION=1`, and restart the service.

`apt remove` keeps the data; `apt purge` deletes the data and the certificate (clients will have to be
paired again after a reinstall).

### Build

```bash
packaging/compagnon/build-deb.sh            # → dist/deb/laser-studio-compagnon_<version>_all.deb
packaging/compagnon/build-deb.sh --test     # then installs, starts and queries the service, and purges
```

- On Debian or Ubuntu with `dpkg-buildpackage`, the build runs in place (first install
  `build-essential debhelper dh-python python3-all ca-certificates`); elsewhere, in a `debian:trixie`
  container (podman, otherwise docker). Access to PyPI is needed (APIFlask).
- **Version**: the one in `src/laser_compagnon/__init__.py` on a tag (Laser Studio release); otherwise a
  development version `<version>~git<YYYYMMDD>.<number of commits>.<commit>`.
- The release CI (`.github/workflows/release.yml`, `debian` job) builds this package along with Laser
  Studio's, checks that the service answers, and attaches it to the release.

## RPM package (Fedora, RHEL 10) { #paquet-rpm-fedora-rhel-10 }

`laser-studio-compagnon.spec` provides the same service for Fedora and EPEL 10 (Rocky Linux, AlmaLinux,
CentOS Stream 10), using the distribution's Python libraries. It is built in Laser Studio's Copr
(`alemorvan/laser-studio-pro`, see `packaging/fedora/README.md`):

```bash
sudo dnf copr enable alemorvan/laser-studio-pro     # on RHEL 10, first: sudo dnf install epel-release
sudo dnf install laser-studio-compagnon
sudo systemctl enable --now laser-studio-compagnon
sudo firewall-cmd --permanent --add-port=8443/tcp --add-service=mdns && sudo firewall-cmd --reload
sudo laser-compagnon pair --admin
```

Differences from the `.deb`:

- **Bundled libraries**: APIFlask, and three of its dependencies missing from Fedora and EPEL
  (`apispec`, `webargs`, `flask-marshmallow` 1.3.0, the last one that accepts marshmallow 3). Their wheels
  are sources of the spec, downloaded from PyPI by `.copr/Makefile` and checked against their SHA-256 hash
  in `%prep` (versions and hashes to change together in the spec).
- **On EPEL 10**, `python3-flask-httpauth` and `python3-zeroconf` are missing too: they are the Fedora
  packages, rebuilt as-is in the Copr.
- **Service**: installed, but neither enabled nor started (Fedora rule); `systemctl enable --now`, and open
  the port in firewalld (8443, and mDNS so that Laser Studio can find it).
- **Cameras**: `python3-opencv` is only suggested (Fedora's pulls in VTK and Qt, about 600 packages):
  `sudo dnf install python3-opencv` to use them.
- **User** `laser-compagnon`: created by `sysusers.d` (`laser-compagnon.sysusers`); on EL 10, by
  `%pre` (EL 10's rpm would only create it at the end of the installation, after the certificate).
- `dnf remove` keeps the data and the certificate (no purge in RPM): delete `/var/lib/laser-compagnon`
  and `/etc/laser-compagnon/tls` by hand to start from scratch. Updating during an engraving is refused
  in the same way (`sudo LASER_COMPAGNON_FORCE=1 dnf upgrade` to override).

Build and try locally (same principle as the Laser Studio package):

```bash
make -f .copr/Makefile srpm outdir=dist/srpm spec=packaging/compagnon/laser-studio-compagnon.spec
mock -r fedora-44-x86_64 --resultdir=dist/rpm --rebuild dist/srpm/laser-studio-compagnon-*.src.rpm
```

On EPEL 10, first build the two dependencies (Fedora sources), then the Compagnon on top:

```bash
dnf download --source python3-flask-httpauth python3-zeroconf
mock -r rocky+epel-10-x86_64 --chain --localrepo=dist/el10 \
    python-flask-httpauth-*.src.rpm python-zeroconf-*.src.rpm dist/srpm/laser-studio-compagnon-*.src.rpm
```

`%check` imports each module of the service: a missing dependency makes the build fail.

## Using the Compagnon from Laser Studio Pro

Pairing, remote engraving and engraving on several engravers in parallel are described in
[Tools and generators](aide/outils.md#laser-studio-compagnon).
