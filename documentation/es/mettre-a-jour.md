# Actualizar, desinstalar

Una nueva versión de Laser Studio Pro se instala encima de la anterior: sus proyectos, sus máquinas, sus
capas y sus ajustes se conservan. Desinstalar el programa tampoco los borra. Esta página explica cómo
hacerlo en cada sistema, dónde se guardan sus datos y cómo empezar de cero si hay un problema.

Las novedades de cada versión se describen en [Novedades](nouveautes/index.md). Antes de cualquier
actualización o desinstalación, **cierre Laser Studio Pro**.

## Windows { #windows }

**Actualizar.** Descargue el nuevo instalador `LaserStudioPro_Setup-<version>-Windows.exe` de la
[página de versiones publicadas](https://github.com/Jgood3d/laser-studio-pro/releases/latest) y ejecútelo.
Retoma la carpeta de la instalación anterior y sustituye la versión antigua. Windows puede volver a mostrar
«Windows protegió su PC»: véase [Instalación](installation.md#windows) para pasar este mensaje.

**Desinstalar.** Abra **Configuración › Aplicaciones › Aplicaciones instaladas** (en Windows 10:
**Configuración › Aplicaciones**), busque **Laser Studio Pro** y después **Desinstalar**. La asociación de
los proyectos `.lsp` se retira al mismo tiempo.

## macOS { #macos }

**Actualizar.** Descargue la nueva imagen de disco (`…_macos_arm64.dmg` o `…_macos_x86_64.dmg`), ábrala y
arrastre **LaserStudioPro** a **Aplicaciones**; acepte sustituir la versión antigua. macOS puede volver a
negarse a abrirla en el primer arranque: véase [Instalación](installation.md#macos).

**Desinstalar.** Arrastre **LaserStudioPro** de la carpeta **Aplicaciones** a la Papelera y después
vacíela.

## Fedora, RHEL, CentOS Stream, Rocky Linux y AlmaLinux { #rpm }

Instalado desde el repositorio Copr (véase [Instalación](installation.md#fedora)), Laser Studio Pro es un
paquete como los demás.

**Actualizar.** Las nuevas versiones llegan con las actualizaciones del sistema (Software, o el comando
`sudo dnf upgrade`). Para actualizar solo Laser Studio Pro:

```bash
sudo dnf upgrade laser-studio-pro
```

**Desinstalar.**

```bash
sudo dnf remove laser-studio-pro
```

Para retirar también el repositorio Copr:

```bash
sudo dnf copr remove alemorvan/laser-studio-pro
```

## Debian y Ubuntu (paquete .deb) { #debian }

**Actualizar.** Descargue el nuevo `laser-studio-pro_<version>_all.deb` y vuelva a ejecutar el mismo
comando que en la instalación:

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

**Desinstalar.**

```bash
sudo apt remove laser-studio-pro
```

## AppImage { #appimage }

**Actualizar.** Descargue la nueva AppImage, hágala ejecutable
(`chmod +x LaserStudioPro-<version>-x86_64.AppImage`), ejecútela y después borre la antigua.

**Desinstalar.** Basta con borrar el archivo `.AppImage`: no se ha instalado nada más.

## Desde el código fuente { #sources }

**Actualizar.** En la carpeta del repositorio, con el entorno activado:

```bash
git pull
pip install -r requirements-linux.txt      # requirements-windows.txt en Windows
```

**Desinstalar.** Borre la carpeta del repositorio (el entorno `.venv` está dentro).

## Dónde están sus datos { #donnees }

Sus **proyectos** (`.lsp`) están donde los guardó: ninguna de las operaciones de esta página los toca. El
resto se guarda en dos lugares, que siguen ahí tras una desinstalación.

**Las preferencias**: la máquina elegida y sus perfiles, las capas y los materiales, el idioma, el tema, la
disposición de la ventana, los proyectos recientes.

| Sistema | Ubicación |
|---|---|
| Windows | registro, clave `HKEY_CURRENT_USER\Software\LaserStudioPro` |
| macOS | carpeta `~/Library/Preferences/`, archivos `com.laserstudiopro.UIConfig.plist`, `com.laserstudiopro.MachineConfig.plist` y `com.laserstudiopro.AppConfig.plist` |
| Linux | carpeta `~/.config/LaserStudioPro/` |

**Los datos**: la copia de seguridad automática del proyecto en curso, la cola de espera, el historial de
grabados, las macros, sus propias máquinas (carpeta `machines`), los ajustes de las cámaras, sus preajustes
(de imagen, de texto, de caja), las miniaturas de la biblioteca de modelos y la biblioteca descargada, si la
hay (carpeta `library-downloaded`).

| Sistema | Ubicación |
|---|---|
| Windows | `%APPDATA%\LaserStudioPro\` |
| macOS | `~/Library/Application Support/LaserStudioPro/` |
| Linux | `~/.local/share/LaserStudioPro/` |

El menú **Ayuda › Registro de diagnóstico…** muestra la ruta exacta de la carpeta de datos en su ordenador
(línea «Données»).

Los modelos de la biblioteca vienen con el programa: se sustituyen en cada actualización, sin que usted
tenga que hacer nada. Entre dos versiones, el botón **Actualizar…** de la biblioteca
[recibe los nuevos modelos](aide/outil-bibliotheque.md#mettre-a-jour).

**Para cambiar de ordenador o guardar una copia**, exporte sus materiales (paso **Configurar**, archivo
`.json`) y sus macros (**Archivo › Ajustes…**, página **Macros**, archivo `.yaml`), o copie la carpeta de
datos.

## Empezar de cero { #repartir-de-zero }

Si Laser Studio Pro se comporta de forma extraña (ventana mal colocada, ajustes incoherentes, cierre
inesperado al arrancar), puede hacer que lo olvide todo para encontrarlo como en el primer arranque. Es
mejor **renombrar** las carpetas que borrarlas: podrá volver atrás.

1. Cierre Laser Studio Pro.
2. Aparte las **preferencias**, según su sistema (véase justo debajo).
3. Vuelva a abrir Laser Studio Pro. La ventana **Primeros pasos** vuelve: elija su máquina como el primer
   día (véase el [primer arranque](guide/premier-demarrage.md)).
4. Si el problema continúa, cierre de nuevo la aplicación y renombre también la carpeta de **datos** (tabla
   de arriba). Atención: pierde entonces la copia de seguridad automática, la cola de espera, el historial,
   las macros y las máquinas que añadió, salvo que las recupere de la carpeta renombrada.

**En Linux**, renombre la carpeta `~/.config/LaserStudioPro/`, por ejemplo a `LaserStudioPro.antiguo`.

**En Windows**, las preferencias están en el registro. Abra el editor del registro (tecla Windows, escriba
`regedit`), vaya a `HKEY_CURRENT_USER\Software\LaserStudioPro`, haga **Archivo › Exportar** para guardar una
copia y después borre la clave `LaserStudioPro`. Para volver atrás, un doble clic en el archivo exportado la
vuelve a poner en su sitio.

**En macOS**, escriba en el Terminal. Las tres primeras líneas guardan una copia en el Escritorio; las tres
siguientes borran las preferencias:

```bash
defaults export com.laserstudiopro.UIConfig ~/Desktop/UIConfig.plist
defaults export com.laserstudiopro.MachineConfig ~/Desktop/MachineConfig.plist
defaults export com.laserstudiopro.AppConfig ~/Desktop/AppConfig.plist
defaults delete com.laserstudiopro.UIConfig
defaults delete com.laserstudiopro.MachineConfig
defaults delete com.laserstudiopro.AppConfig
```

Si nada funciona, pida ayuda adjuntando el registro de diagnóstico: véase
[Obtener ayuda](obtenir-de-l-aide.md).
