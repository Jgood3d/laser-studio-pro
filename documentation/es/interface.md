# Recorrido por la interfaz

Laser Studio Pro cabe en una sola ventana. Todo el trabajo sigue tres pasos, de izquierda a derecha:
**Preparar** el dibujo, **Configurar** las capas y el material, **Grabar**. Esta página recorre lo que ve en
pantalla.

![La ventana de Laser Studio Pro, paso Preparar: una foto tramada sobre la mesa (interfaz en francés)](images/screenshots/04-onglet-preparer.png)

## El encabezado

La banda superior es la misma en todos los pasos.

- **Los menús** **Archivo**, **Trabajo**, **Herramientas** y **Ayuda** (**Alt+A**, **Alt+T**, **Alt+H**,
  **Alt+Y**). En una pantalla pequeña, pasan detrás del botón **☰**.
- **La insignia LSP y el nombre del proyecto**. Debajo, su estado («Aún no guardado») y el tamaño de la mesa
  de la máquina elegida. Para cambiar el nombre del proyecto, basta con modificarlo aquí.
- **Los pasos** **Preparar**, **Configurar** y **Grabar**. Las herramientas abiertas desde el menú
  **Herramientas** (grabado en relieve, vectorización de imagen, separación de color / vidrio) añaden su
  botón a la derecha; a partir de dos, se agrupan bajo un solo botón **Herramientas (N)**.
- **Una pequeña barra de herramientas**: **Abrir proyecto** y **Estimar el tiempo de grabado**, sin
  calcularlo todo. Un clic derecho permite personalizarla.
- **A la derecha**: **pantalla completa** (F11) y la taza que abre la página de apoyo al proyecto.

En cuanto hay un grabador conectado, el encabezado muestra también una **insignia de estado** (Conectado,
Grabando, Alarma…) y el botón rojo **Parada de emergencia** (**F9**), siempre visible. Durante un grabado,
aparece un botón **Pausa** a su lado; cada grabado lanzado tiene su propia pestaña, junto a los pasos.

## Preparar: el dibujo

Es el editor, mostrado arriba.

- **Encima del lienzo**: **Generadores** (las [herramientas](aide/outils.md) que fabrican cajas, puzzles,
  llaveros…), deshacer y rehacer, **Disponer** (duplicar en serie, anidado automático…). Cuando hay un
  objeto seleccionado, la barra muestra sus propios botones. A la derecha están el **zoom**, el interruptor
  **Vista láser** (el recorrido real del láser sobre el dibujo), la lista **Material** y el menú **Vista**
  (fondo de cámara, ajuste).
- **A la izquierda**, las herramientas de dibujo: selección, nodos, polilínea, texto, trazado, formas, medir,
  tijeras… Pase el ratón por encima de un botón: su información emergente da su nombre y su atajo.
- **En el centro**, el **lienzo**: la mesa de su máquina, a escala, con reglas en milímetros. Suelte en él
  una foto, un SVG o un DXF, o parta de un modelo.
- **A la derecha**, la lista de **Objetos** (visibilidad, bloqueo, capa de cada uno) y, cuando hay un objeto
  seleccionado, sus propiedades: tamaño, posición, ajustes de imagen… **Ctrl+B** pliega esta columna.
- **Abajo**, la barra de estado: la ayuda de la herramienta activa, el **tiempo estimado** y el estado del
  grabador.

Véase [Grabar o cortar con una imagen vectorial](aide/graver-decouper-vectoriel.md) y
[Grabar una imagen](aide/graver-une-image.md).

## Configurar: capas y material

![El paso Configurar (interfaz en francés)](images/screenshots/05-onglet-configurer.png)

El **perfil de material** arriba, la lista de **capas** (Grabado, Corte, Marcado…) con su modo, potencia,
velocidad y pasadas, y a la derecha los demás ajustes de la capa seleccionada. Véase
[El paso Configurar](reference/configurer.md).

## Grabar: la vista previa y el grabador

![El paso Grabar (interfaz en francés)](images/screenshots/06-onglet-graver.png)

En el centro, la **vista previa** del recorrido del láser. A la derecha, el bloque **Lanzamiento** (un solo
botón que le dice lo que sigue: Conectar, Origen, Encuadrar, Iniciar), la visualización, la posición del
trabajo en la mesa y el tiempo estimado. Abajo, el **panel del grabador**: conexión, movimientos manuales,
acciones del trabajo, consola, cola de trabajos. Véase [El paso Grabar](reference/graver.md).

## Ventanas que conviene conocer

- **Primeros pasos** (en el primer arranque, y **Ayuda › Primeros pasos…**): elegir su máquina, conectar,
  hacer el homing, probar un encuadre.

    ![La ventana Primeros pasos (interfaz en francés)](images/screenshots/23-boite-premiers-pas.png)

- **Archivo › Ajustes…**: la máquina, GRBL, macros, cámara, Compagnon, idioma y tema, energía, barra de
  herramientas. Véase [Ajustes](reference/parametres.md).
- **Ayuda › Acerca de y apoyo…**: correo del soporte, comunidad de WhatsApp, página de apoyo. Véase
  [Obtener ayuda](obtenir-de-l-aide.md).
- **Ayuda › Registro de diagnóstico…**: lo que hay que adjuntar a una petición de ayuda.

## Encontrar un comando

¿No recuerda dónde está un comando? Pulse **F3** (o **Ctrl+Mayús+P**) y escriba algunas letras de su
nombre, sin preocuparse por los acentos: la lista indica dónde está y da su atajo. Los principales atajos
están en [Atajos de teclado](guide/raccourcis.md).

## En una pantalla pequeña

En una pantalla de menos de 900 píxeles de alto (un portátil de 15 pulgadas al 125 o 150 %, por ejemplo),
la interfaz se compacta sola: menús detrás de **☰**, campos más compactos, botones solo con icono en la barra
de edición, panel del grabador plegado mientras no se necesita. **Ctrl+B** (columna derecha) y **Ctrl+J**
(panel inferior) dejan todavía más sitio al dibujo.
