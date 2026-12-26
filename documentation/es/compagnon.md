# Paquetes de Laser Studio Compagnon (Debian, RPM)

Dos paquetes: `.deb` para Debian y Raspberry Pi OS (abajo), RPM para Fedora y RHEL 10 (Rocky Linux,
AlmaLinux, CentOS Stream; véase [Paquete RPM](#paquet-rpm-fedora-rhel-10)).

## Paquete Debian

`build-deb.sh` construye `laser-studio-compagnon_<versión>_all.deb`: un único paquete para Raspberry Pi
(arm64) y PC (amd64), que usa las bibliotecas Python de Debian (Flask, cryptography, zeroconf, Gunicorn…).
OpenCV (`python3-opencv`, cámaras) solo se recomienda: sin él, el Compagnon funciona sin cámaras. APIFlask,
que no está en Debian, va incluido en `/usr/lib/laser-compagnon`: el wheel de PyPI se descarga en la
construcción y se comprueba con su huella SHA-256 (`APIFLASK_VERSION` / `APIFLASK_SHA256` en el script;
actualícelos juntos).

**Sistemas admitidos**: Debian 13 (trixie) y posteriores, es decir, el Raspberry Pi OS actual (64 bits).

### Instalar

```bash
sudo apt install ./laser-studio-compagnon_1.0.0_all.deb
```

La instalación:

- crea el usuario del sistema `laser-compagnon` (el servicio nunca se ejecuta como root);
- crea `/var/lib/laser-compagnon` (datos) y `/etc/laser-compagnon/tls` (certificado), con permisos `700`;
- genera el certificado HTTPS y muestra su huella;
- activa e inicia el servicio `laser-studio-compagnon` (puerto 8443), anunciado en la red local (mDNS).

Después, para emparejar Laser Studio: `sudo laser-compagnon pair --admin` (código de 6 cifras, válido
5 minutos). Lanzada como root, la orden se ejecuta como el usuario del servicio.

**Página web**: `https://<dirección del Compagnon>:8443/`, en un navegador (teléfonos incluidos). Máquinas y
grabados en directo, archivos, control, cámaras, administración. Inicie sesión con la contraseña de
administrador (`sudo laser-compagnon set-password` para definirla), o con un código de
`laser-compagnon pair` (operador, o administrador con `--admin`). El navegador avisa del certificado
autofirmado: compare su huella con la que muestra `laser-compagnon fingerprint` antes de aceptarlo.

| Contenido | Ubicación |
| --- | --- |
| Ajustes | `/etc/laser-compagnon/config.toml` (después `sudo systemctl restart laser-studio-compagnon`) |
| Certificado y clave | `/etc/laser-compagnon/tls/` |
| Datos, clientes emparejados, máquinas | `/var/lib/laser-compagnon/` |
| Registro | `journalctl -u laser-studio-compagnon`, y `/var/lib/laser-compagnon/logs/compagnon.log` (3 × 1 MB) |
| Macros | `/var/lib/laser-compagnon/macros.yaml` (se modifica por la API, `PUT /api/1/macros`) |

La página web muestra también las macros (se pide confirmación si una macro enciende el láser) y, para el
administrador, una consola G-Code y el estado del sistema (espacio libre en disco, temperatura).
`GET /api/1/logs` (administrador) descarga en ZIP los registros del servicio y de los últimos grabados,
para adjuntarlos a un informe.

**Suspensión**: durante un grabado, el Compagnon impide que el PC se suspenda y bloquea el efecto de cerrar
la tapa de un portátil (`systemd-inhibit`, visible con `systemd-inhibit --list`). Para ello, el paquete
instala una regla polkit (`/usr/share/polkit-1/rules.d/50-laser-studio-compagnon.rules`) que lo permite al
usuario `laser-compagnon`, y solo a él; `polkitd` debe estar instalado (recomendado por el paquete). Fuera
de los grabados, la suspensión sigue permitida: un Compagnon suspendido ya no responde, así que desactive la
suspensión del PC si debe seguir accesible.

**Apagado y reinicio a distancia**: un administrador de la API puede apagar o reiniciar el ordenador del
Compagnon (`POST /api/1/system/power`, `{"action": "poweroff"}` o `"reboot"`; en Laser Studio, botones en
*Archivo › Ajustes › Laser Studio Compagnon*). Se rechaza durante un grabado. La misma regla polkit permite
estas dos acciones al usuario `laser-compagnon`, incluso con otras sesiones abiertas, pero nunca contra el
bloqueo de otro programa (una actualización en curso, por ejemplo). Tras actualizar desde una versión sin
esta regla, polkit lo rechaza (`power_refused`) hasta que el paquete esté al día.

**Actualización durante un grabado**: rechazada (parar el servicio detendría el grabado). Espere al final, o
cancele el grabado, y vuelva a lanzar `apt upgrade`; para forzar: `sudo LASER_COMPAGNON_FORCE=1 apt upgrade`.

Grabador simulado, para probar sin máquina: `sudo systemctl edit laser-studio-compagnon`, añada `[Service]`
y después `Environment=LASER_STUDIO_SIMULATION=1`, y reinicie el servicio.

`apt remove` conserva los datos; `apt purge` borra los datos y el certificado (habrá que volver a emparejar
los clientes tras una reinstalación).

### Construir

```bash
packaging/compagnon/build-deb.sh            # → dist/deb/laser-studio-compagnon_<versión>_all.deb
packaging/compagnon/build-deb.sh --test     # después instala, inicia y consulta el servicio, y lo purga
```

- En Debian o Ubuntu con `dpkg-buildpackage`, la construcción se hace en el sitio (instale antes
  `build-essential debhelper dh-python python3-all ca-certificates`); en otros sistemas, en un contenedor
  `debian:trixie` (podman, si no docker). Hace falta acceso a PyPI (APIFlask).
- **Versión**: la de `src/laser_compagnon/__init__.py` en una etiqueta (release de Laser Studio); si no, una
  versión de desarrollo `<versión>~git<AAAAMMDD>.<número de commits>.<commit>`.
- La CI de release (`.github/workflows/release.yml`, trabajo `debian`) construye este paquete junto con el
  de Laser Studio, comprueba que el servicio responde y lo adjunta a la release.

## Paquete RPM (Fedora, RHEL 10) { #paquet-rpm-fedora-rhel-10 }

`laser-studio-compagnon.spec` proporciona el mismo servicio para Fedora y EPEL 10 (Rocky Linux, AlmaLinux,
CentOS Stream 10), con las bibliotecas Python de la distribución. Se construye en el Copr de Laser Studio
(`alemorvan/laser-studio-pro`, véase `packaging/fedora/README.md`):

```bash
sudo dnf copr enable alemorvan/laser-studio-pro     # en RHEL 10, antes: sudo dnf install epel-release
sudo dnf install laser-studio-compagnon
sudo systemctl enable --now laser-studio-compagnon
sudo firewall-cmd --permanent --add-port=8443/tcp --add-service=mdns && sudo firewall-cmd --reload
sudo laser-compagnon pair --admin
```

Diferencias con el `.deb`:

- **Bibliotecas incluidas**: APIFlask, y tres de sus dependencias ausentes de Fedora y EPEL (`apispec`,
  `webargs`, `flask-marshmallow` 1.3.0, la última que acepta marshmallow 3). Sus wheels son fuentes del
  spec, descargadas de PyPI por `.copr/Makefile` y comprobadas con su huella SHA-256 en `%prep` (versiones
  y huellas que se cambian juntas en el spec).
- **En EPEL 10**, también faltan `python3-flask-httpauth` y `python3-zeroconf`: son los paquetes de Fedora,
  reconstruidos tal cual en el Copr.
- **Servicio**: instalado, pero ni activado ni iniciado (regla de Fedora); `systemctl enable --now`, y abra
  el puerto en firewalld (8443, y mDNS para que Laser Studio lo encuentre).
- **Cámaras**: `python3-opencv` solo se sugiere (el de Fedora arrastra VTK y Qt, unos 600 paquetes):
  `sudo dnf install python3-opencv` para usarlas.
- **Usuario** `laser-compagnon`: creado por `sysusers.d` (`laser-compagnon.sysusers`); en EL 10, por `%pre`
  (el rpm de EL 10 solo lo crearía al final de la instalación, después del certificado).
- `dnf remove` conserva los datos y el certificado (no hay purga en RPM): borre a mano
  `/var/lib/laser-compagnon` y `/etc/laser-compagnon/tls` para empezar de cero. La actualización durante un
  grabado se rechaza igual (`sudo LASER_COMPAGNON_FORCE=1 dnf upgrade` para forzar).

Construir y probar en local (mismo principio que el paquete de Laser Studio):

```bash
make -f .copr/Makefile srpm outdir=dist/srpm spec=packaging/compagnon/laser-studio-compagnon.spec
mock -r fedora-44-x86_64 --resultdir=dist/rpm --rebuild dist/srpm/laser-studio-compagnon-*.src.rpm
```

En EPEL 10, construya primero las dos dependencias (fuentes de Fedora) y después el Compagnon encima:

```bash
dnf download --source python3-flask-httpauth python3-zeroconf
mock -r rocky+epel-10-x86_64 --chain --localrepo=dist/el10 \
    python-flask-httpauth-*.src.rpm python-zeroconf-*.src.rpm dist/srpm/laser-studio-compagnon-*.src.rpm
```

`%check` importa cada módulo del servicio: una dependencia que falte hace fallar la construcción.

## Usar el Compagnon desde Laser Studio Pro

El emparejamiento, el grabado a distancia y el grabado en varios grabadores en paralelo se describen en
[Herramientas y generadores](aide/outils.md#laser-studio-compagnon).
