# Preguntas frecuentes

## El programa

### ¿Laser Studio Pro es realmente gratuito?

Sí: gratuito, sin cuenta, sin publicidad, sin versión de pago oculta. Es software libre, bajo licencia GNU
GPL versión 3 o posterior: puede usarlo, copiarlo, estudiarlo y modificarlo. La página de inicio explica
[por qué seguirá siéndolo](index.md#gratuit).

### ¿En qué sistemas funciona?

Windows 10 y 11, macOS (Apple Silicon e Intel) y Linux: Fedora, RHEL y derivados, Debian, Ubuntu y las demás
distribuciones mediante el AppImage. Véase [Instalación](installation.md).

### ¿Hace falta conexión a Internet?

No. Laser Studio Pro funciona completamente sin conexión y no envía ningún dato (sin telemetría). Solo se
conecta a Internet en dos casos, ambos opcionales:

- la detección de motivos por IA de Stencil Studio descarga su modelo la primera vez;
- la biblioteca de modelos se actualiza desde GitHub, solo cuando hace clic en **Descargar** en
  [su ventana de actualización](aide/outil-bibliotheque.md#mettre-a-jour). Laser Studio Pro nunca busca
  actualizaciones por sí mismo.

La tecla **F1** abre esta documentación en línea; se puede generar una versión para leer sin
conexión desde el repositorio (`python tools/build_docs.py zip`).

### ¿En qué idiomas está la interfaz?

Francés, inglés, alemán y español. En el primer arranque, la interfaz toma el idioma del sistema (inglés si
no es uno de los cuatro). Se cambia en **Archivo › Ajustes… › Idioma y tema**; el cambio se aplica en el
siguiente arranque.

### ¿Por qué Windows o macOS muestran un aviso al instalar?

Porque los archivos no están firmados digitalmente: un certificado de firma es caro, y los programas que lo
ofrecen al software libre piden un proyecto ya muy conocido. La aplicación no es peligrosa por ello, siempre
que la descargue de la [página de versiones](https://github.com/Jgood3d/laser-studio-pro/releases/latest)
del proyecto. La página [Instalación](installation.md) explica cómo saltarse el aviso en
[Windows](installation.md#windows) y [macOS](installation.md#macos).

### ¿Dónde se guardan mis ajustes?

- **Sus proyectos** (`.lsp`): donde usted los guarde.
- **Los ajustes** (máquina, capas, materiales, idioma, tema…): en la carpeta de configuración de su sistema
  (`~/.config/LaserStudioPro/` en Linux, el registro en Windows, las preferencias del usuario en macOS).
- **Los datos** (copia automática del proyecto, cola de trabajos, historial de grabados, macros, sus propias
  máquinas): `%APPDATA%\LaserStudioPro\` en Windows, `~/Library/Application Support/LaserStudioPro/` en
  macOS, `~/.local/share/LaserStudioPro/` en Linux.

Los perfiles de material se exportan e importan en `.json` (paso **Configurar**), las macros en `.yaml`
(**Ajustes › Macros**): práctico para cambiar de ordenador o compartir sus ajustes.
Véase también [Actualizar, desinstalar](mettre-a-jour.md#donnees), que explica además cómo empezar de cero.

## El grabador

### ¿Mi grabador es compatible?

Si funciona con **GRBL** y se conecta por **USB**, muy probablemente: es el caso de la mayoría de los
grabadores de diodo. Véase [Grabadores compatibles](materiel/graveurs-compatibles.md), que explica también
cómo comprobarlo y lo que no se admite (láseres CO2 con Ruida, galvo, fibra).

### ¿Se puede conectar al grabador por Wi-Fi?

No directamente: Laser Studio Pro habla con el grabador por el cable USB. Para grabar a distancia, instale
el [Compagnon](compagnon.md) en una Raspberry Pi (o un PC) conectada al grabador: Laser Studio Pro le envía
los trabajos por la red.

### El grabador muestra «Alarma» o un mensaje `error:…`

Véase [Errores y alarmas de GRBL](materiel/erreurs-grbl.md): ahí se explica cada código, con lo que hay que
hacer.

### Mi grabador no tiene finales de carrera (sin homing)

No es un problema. Laser Studio Pro lo detecta al conectar y no envía nunca la orden de homing. Lleve el
cabezal a mano a la esquina delantera izquierda antes de encender el grabador: ese será el origen. Véase
[Origen y encuadre](comprendre/origine-et-cadrage.md).

## Los archivos

### ¿Qué archivos se pueden importar?

- Dibujos: **SVG** y **DXF**.
- Imágenes: **PNG**, **JPEG**, **BMP**, **WebP** y **TIFF**.
- Proyectos de Laser Studio Pro: **.lsp** (y los antiguos proyectos `.json`).
- G-Code de otro programa (`.gcode`, `.nc`, `.txt`): **Archivo › Importar G-Code existente
  (.gcode/.nc/.txt)**, para verlo y enviarlo tal cual.

### ¿Se puede abrir un archivo de LightBurn (.lbrn)?

No, este formato no se lee. Exporte su dibujo en **SVG** o **DXF** desde LightBurn y después impórtelo en
Laser Studio Pro. En el otro sentido, **Archivo › Exportar el dibujo vectorial** guarda su dibujo en SVG o
DXF.

### ¿Qué diferencia hay con LightBurn o LaserGRBL?

LaserGRBL es un programa libre, solo para Windows, centrado en el envío de imágenes y de G-Code. LightBurn es
un programa de pago, muy completo, que también controla láseres CO2 y galvo. Laser Studio Pro es libre y
gratuito, funciona en Windows, macOS y Linux, y reúne en un solo programa la preparación de fotos, un editor
vectorial, herramientas que fabrican objetos (cajas, puzzles, llaveros…) y el control del grabador. Solo
controla grabadores GRBL.

## El grabado

### ¿Qué potencia y qué velocidad elegir?

Elija primero su material en la lista **Material**: da valores de partida. Después grabe una **matriz de
prueba** en un retal del mismo material para encontrar los suyos: véase
[Encontrar los ajustes](guide/trouver-les-reglages.md) y
[Velocidad, potencia y pasadas](comprendre/vitesse-puissance-passes.md).

### El grabado sale borroso, o el corte no atraviesa

Un grabado borroso o ancho casi siempre se debe al enfoque: véase
[Enfoque y tamaño del punto](comprendre/focale.md). Para el corte, añada una pasada o baje la velocidad.
Otros casos en [No funciona, ¿qué hago?](guide/depannage.md).

### La pieza cortada no tiene las medidas correctas

El láser retira una pequeña banda de material: el **kerf**. Véase [El kerf](comprendre/kerf.md) para
medirlo y compensarlo.

## El proyecto

### ¿Cómo informar de un problema o proponer una idea?

Véase [Obtener ayuda](obtenir-de-l-aide.md): correo al soporte, comunidad de WhatsApp y página de
incidencias del proyecto en GitHub.

### ¿Cómo apoyar el proyecto?

Dándolo a conocer, compartiendo sus grabados en la comunidad, informando de problemas… o invitando a un café
a los desarrolladores en la página [ko-fi](https://ko-fi.com/jb3dlaser) (el botón con la taza, arriba a la
derecha de la ventana, o **Ayuda › Acerca de y apoyo…**).

¿No conoce una palabra? Véase el [Glosario](glossaire.md).
