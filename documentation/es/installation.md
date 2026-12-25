# Instalación

Laser Studio Pro se instala en Windows, macOS y Linux. Los archivos que hay que descargar están en la
[página de versiones publicadas](https://github.com/Jgood3d/laser-studio-pro/releases/latest): tome el
de su sistema en la lista **Assets**, al final de la versión.

| Sistema | Versiones | Lo que necesita |
|---|---|---|
| [Windows](#windows) | 10 y 11 | instalador `LaserStudioPro_Setup-<version>-Windows.exe` |
| [macOS](#macos) | Apple Silicon (arm64) e Intel (x86_64) | imagen de disco `LaserStudioPro_<version>_macos_arm64.dmg` o `…_macos_x86_64.dmg` |
| [Fedora](#fedora) | 43, 44, 45 | repositorio [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) |
| [RHEL, CentOS Stream, Rocky Linux, AlmaLinux](#rhel-10) | 10 | el mismo repositorio Copr, con EPEL y CRB |
| [Debian, Ubuntu](#debian-ubuntu) | Debian 13, Ubuntu 25.04 y posteriores | paquete `laser-studio-pro_<version>_all.deb` |
| [Otros Linux](#appimage) | Ubuntu 22.04 y 24.04, Debian 12, RHEL / Rocky / Alma 9… (x86_64) | `LaserStudioPro-<version>-x86_64.AppImage` |
| [Desde el código fuente](#sources) | Python 3.10 a 3.14 | el repositorio git y pip |

!!! warning "La seguridad ante todo"

    Un grabador láser es una máquina peligrosa: nunca lo deje sin vigilancia mientras trabaja, lleve
    gafas de protección adecuadas a su longitud de onda, ventile los humos y tenga un extintor a mano.
    Nunca grabe PVC ni vinilo: desprenden gases tóxicos y corrosivos.

## Windows { #windows }

1. Descargue `LaserStudioPro_Setup-<version>-Windows.exe`.
2. Ejecútelo. El instalador propone una carpeta en *Program Files* (puede cambiarla) y, si lo marca,
   un acceso directo en el escritorio.
3. Laser Studio Pro aparece en el menú Inicio. Un doble clic en un proyecto `.lsp` lo abre
   directamente.

**¿Windows muestra «Windows protegió su PC»?** Es normal: el instalador no está firmado digitalmente
(un certificado de firma es caro, y los programas que lo ofrecen al software libre exigen un proyecto
ya muy conocido). Windows SmartScreen desconfía de todo programa no firmado que ve poco. Para
continuar:

1. haga clic en **Más información**;
2. compruebe que el editor es «Editor desconocido» y que el archivo procede de la
   [página de versiones publicadas](https://github.com/Jgood3d/laser-studio-pro/releases/latest) del
   proyecto;
3. haga clic en **Ejecutar de todas formas**.

Su antivirus también puede pedir una confirmación. El mismo mensaje puede volver con cada nueva
versión.

**¿El grabador no aparece en la lista de puertos?** A menudo falta el controlador USB de la placa del
grabador (un controlador «CH340» o «CP210x», proporcionado por el fabricante). El botón
**¿No aparece el puerto?**, junto a la lista de puertos, explica qué instalar.

## macOS { #macos }

1. Descargue la imagen de disco de su Mac: `…_macos_arm64.dmg` para un Mac con Apple Silicon (chip
   M1, M2, M3…), `…_macos_x86_64.dmg` para un Mac con procesador Intel. El menú
   **Apple › Acerca de este Mac** indica el chip de su Mac.
2. Abra la imagen de disco y arrastre **LaserStudioPro** a la carpeta **Aplicaciones**.

**¿macOS se niega a abrir la aplicación?** No está firmada con una cuenta de desarrollador de Apple:
Gatekeeper la bloquea en el primer arranque. Haga clic derecho (o Ctrl+clic) en la aplicación y luego
en **Abrir**. En las versiones recientes de macOS, si esa opción no aparece, abra **Ajustes del
Sistema › Privacidad y seguridad** justo después del intento de apertura y haga clic en **Abrir
igualmente**. Otra forma, en el Terminal:

```bash
xattr -dr com.apple.quarantine /Applications/LaserStudioPro.app
```

Solo hay que hacerlo una vez por versión.

## Fedora { #fedora }

En Fedora 43, 44 y 45 (x86_64 y aarch64), Laser Studio Pro se instala desde el repositorio
[Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) del proyecto:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro
sudo dnf install laser-studio-pro
```

La aplicación aparece en el menú de aplicaciones (Stencil Studio con un clic derecho en su icono) y
también se inicia con el comando `laser-studio-pro`. Las actualizaciones llegan con las del sistema.

La detección del sujeto por IA de Stencil Studio es opcional; para añadirla:

```bash
sudo dnf install --setopt=install_weak_deps=False python3-onnxruntime
```

No olvide los [permisos del puerto USB](#port-usb-linux).

## RHEL, CentOS Stream, Rocky Linux y AlmaLinux 10 { #rhel-10 }

El mismo repositorio Copr sirve a la familia Red Hat Enterprise Linux 10 (x86_64 y aarch64). Se apoya
en [EPEL](https://docs.fedoraproject.org/en-US/epel/), que también necesita el repositorio CRB. Active
primero EPEL y CRB:

```bash
# CentOS Stream, Rocky Linux, AlmaLinux
sudo dnf config-manager --set-enabled crb
sudo dnf install epel-release

# Red Hat Enterprise Linux
sudo subscription-manager repos --enable codeready-builder-for-rhel-10-$(arch)-rpms
sudo dnf install https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm
```

Luego, en todas estas distribuciones:

```bash
sudo dnf copr enable alemorvan/laser-studio-pro epel-10-$(arch)
sudo dnf install laser-studio-pro
```

La detección del sujeto por IA de Stencil Studio no está disponible (`onnxruntime` no existe en EPEL
10). El resto es como en Fedora, [permisos del puerto USB](#port-usb-linux) incluidos.

## Debian y Ubuntu { #debian-ubuntu }

En Debian 13 (trixie), o Ubuntu 25.04 y posteriores, descargue `laser-studio-pro_<version>_all.deb`
y luego:

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

El paquete usa las bibliotecas Python del sistema e instala la entrada del menú. Para una nueva
versión, descargue el nuevo paquete y repita el mismo comando.

Ubuntu 22.04 y 24.04, y Debian 12, demasiado antiguas para este paquete, usan la [AppImage](#appimage).

## AppImage (otros Linux) { #appimage }

La AppImage es un solo archivo que se ejecuta sin instalación (x86_64):

```bash
chmod +x LaserStudioPro-<version>-x86_64.AppImage
./LaserStudioPro-<version>-x86_64.AppImage
```

Necesita FUSE 2 para montarse: paquete `fuse-libs` en RHEL, Rocky Linux y AlmaLinux 9, `libfuse2` (o
`libfuse2t64` en Ubuntu 24.04) en Debian y Ubuntu. Sin FUSE 2, la opción
`--appimage-extract-and-run` inicia la AppImage sin montarla.

## Permisos del puerto USB (Linux) { #port-usb-linux }

En Linux, su usuario debe pertenecer al grupo `dialout` para comunicarse con el grabador por el
puerto USB:

```bash
sudo usermod -aG dialout $USER
```

Cierre la sesión y vuelva a abrirla para que el cambio se aplique (el comando `groups` debe mostrar
entonces `dialout`). Si el puerto sigue sin aparecer, pruebe otro cable USB: algunos solo sirven para
cargar y no transmiten datos.

## Desde el código fuente { #sources }

Para otros sistemas, o para probar la versión en desarrollo, Laser Studio Pro se ejecuta desde el
repositorio git con Python 3.10 a 3.14:

```bash
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-linux.txt      # requirements-windows.txt en Windows
python main.py
```

En Debian y Ubuntu, el módulo `venv` es un paquete aparte: `sudo apt install python3-venv`. Para
actualizar: `git pull` y luego el mismo comando `pip install`.

Algunos detalles:

- `numba` es opcional: acelera el tramado de las fotos (unas cien veces). Sin él, la aplicación
  funciona, pero el tramado es lento.
- El entorno debe activarse (`source .venv/bin/activate`) en cada nuevo terminal antes de ejecutar
  `python main.py`.
- El error `ModuleNotFoundError: No module named 'PyQt6'` aunque PyQt6 esté instalado casi siempre
  viene de un entorno que mezcla dos versiones de Python: borre `.venv` y vuelva a crearlo.
- En Linux, no olvide los [permisos del puerto USB](#port-usb-linux).

**RHEL, Rocky Linux y AlmaLinux 9** no tienen PyQt6 en sus repositorios. Además de la
[AppImage](#appimage), Laser Studio Pro se ejecuta allí desde el código fuente con el Python 3.12 de
la distribución (el Python 3.9 por defecto es demasiado antiguo); parte de las bibliotecas que Qt
necesita vienen de EPEL:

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

## En el primer arranque

Una advertencia de seguridad pide una confirmación al inicio: un grabador láser nunca debe trabajar
sin vigilancia. Su casilla «No mostrar en cada inicio» la limita a un recordatorio cada 30 inicios.
La interfaz sigue el idioma de su sistema (si no, el inglés); se puede cambiar en
**Archivo › Ajustes… › Idioma y tema** (español, alemán, francés o inglés). La ventana
**Primeros pasos** le guía después: elegir su grabador en el catálogo, conectarse, hacer un homing y
probar un encuadre.

La guía detallada del primer arranque está por ahora
[en francés](https://jgood3d.github.io/laser-studio-pro/guide/premier-demarrage/).

## El Compagnon (Raspberry Pi)

El Compagnon, que permite grabar a distancia desde una Raspberry Pi (o un PC) conectada al grabador,
se instala aparte: vea la [página del Compagnon](https://jgood3d.github.io/laser-studio-pro/compagnon/)
(en francés).
