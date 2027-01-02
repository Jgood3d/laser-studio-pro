# Cómo grabar o cortar con una imagen vectorial

La pestaña **Preparar** es el editor vectorial. Ahí se prepara todo trabajo que mezcla **grabado, marcado y
corte**: una pieza recortada con una decoración grabada, un texto marcado sobre una forma, varios objetos en
la misma plancha…

Si la idea de vector es nueva para usted, empiece por la página [Las imágenes vectoriales](images-vectorielles.md).

## Por dónde empezar

¿Es nuevo? Este es el camino más corto, de la idea a la pieza:

1. **Ponga un dibujo en el lienzo**: importe un archivo (vea
   [Importar un dibujo](#importar-un-dibujo)), parta de un modelo de la
   [biblioteca](outil-bibliotheque.md) o de un [generador](outils.md), o
   dibuje con las herramientas de la barra izquierda (vea
   [Añadir y dibujar](#añadir-y-dibujar)).
2. **Diga al láser qué hacer con cada elemento** dándole una capa: grabado,
   marcado o corte (vea [Asignar una capa](#asignar-una-capa)).
3. **Compruebe** con la [Vista láser](#vista-láser): el orden de corte y los
   problemas (objeto fuera de la mesa, trazado abierto…) aparecen en el
   dibujo.
4. Pase a la etapa **Configurar** para ajustar la velocidad y la potencia de
   cada capa (vea [Capas y materiales](calques-et-materiaux.md)), y luego a la
   etapa **Grabar**.

Algunas palabras aparecen a menudo en esta página (las demás están en el
[glosario](../glossaire.md)):

- **objeto**: todo lo que está en el lienzo (forma, texto, trazado importado,
  imagen, grupo);
- **forma**: un rectángulo, un círculo, un polígono… que conserva sus ajustes
  (tamaño, número de lados, radio de las esquinas) mientras no toque sus
  nodos;
- **trazado**: un contorno hecho de **nodos** (los puntos) unidos por
  **segmentos**, rectos o curvos. Las curvas son **curvas de Bézier**: cada
  nodo tiene dos **manejadores** que ajustan la curvatura;
- **contorno cerrado**: un trazado cuyo final se une con su inicio. Solo un
  contorno cerrado puede grabarse relleno.

¿Ya conoce un programa de dibujo vectorial? Los atajos se parecen a los de
Inkscape, y los de los nodos siguen a Blender. Todos los comandos, con su
lugar y su atajo, están reunidos en la
[referencia de comandos](#referencia-de-comandos), al final de la página.

## El principio: una capa por elemento

Cada elemento del dibujo está en una **capa**, y es la capa la que decide lo que hace el láser: grabar,
marcar o cortar. Así se puede aplicar una capa distinta:

- a **un solo elemento** (un círculo, una letra, un trazo);
- a **un grupo de elementos** (un logotipo entero, todos los cortes interiores);
- a **todo el dibujo**.

Es lo que permite grabar, marcar o cortar **todo o parte** de una imagen vectorial. Una forma se muestra con
el color de su capa: ve de un vistazo lo que se grabará, marcará o cortará.

## Importar un dibujo

**Importar SVG / DXF / imagen** (o arrastre y suelte el archivo en el editor). Un SVG llega tal como lo
muestra su programa de dibujo (Inkscape, Illustrator…):

- **sus capas y grupos se conservan**: cada uno se convierte en un grupo en la lista de objetos, con su
  nombre;
- **cada objeto va a una capa según su color**: negro o gris oscuro a **grabado**, rojo a **corte**, verde
  a **marcado** (los tonos cercanos también cuentan); cualquier otro color va a la primera capa de corte;
- **el blanco colocado sobre un grabado lo vacía**: un texto blanco sobre una banda negra queda sin grabar,
  como en pantalla. Los dos objetos forman una **Diferencia** en la lista: el texto sigue siendo editable,
  y **Desagrupar** devuelve la forma llena. Un objeto blanco que no cubre ningún grabado (el fondo de la
  página, por ejemplo) va a la capa **Ignorado**, y no se graba nada;
- **un texto sigue siendo texto**, editable con un doble clic, con sus líneas y su espaciado entre letras;
- **lo que Laser Studio Pro no sabe leer** (imágenes, degradados y motivos, puntas de flecha, texto sobre
  un trazado) no se importa: un mensaje le dice qué y cuánto. Convierta esos elementos en trazados o en un
  color liso antes de exportar; una imagen se importa aparte;
- **lo que está oculto en el archivo** (capa oculta, objeto invisible o transparente) va a la capa
  **Ignorado**: no se muestra ni se graba nada, pero la cabeza láser de la lista lo hace reaparecer.
  Práctico para un modelo que contiene varias variantes;
- **lo que oculta un trazado de recorte** (clipPath) o una máscara no se graba: solo se conserva la parte
  visible en pantalla;
- **una línea de puntos** da trazos discontinuos (líneas de plegado o de perforación), no un trazo
  continuo;
- abajo a la izquierda de la mesa, desplazado a la derecha la distancia de **sobrebarrido** cuando está
  activado, para que el cabezal tenga sitio para pasarse por la izquierda.

Si el editor ya contiene objetos (un primer llavero, por ejemplo), Laser Studio Pro pregunta qué hacer con
el nuevo dibujo:

- **Añadir sin tocar los objetos**: llega en el mismo lugar, encima;
- **Eliminar los objetos presentes**: los sustituye;
- **Añadir a la derecha**: se coloca a la derecha de los objetos presentes;
- **Añadir encima**: se coloca encima de los objetos presentes.

Lo mismo vale para la biblioteca, los generadores (caja, bola de Navidad, llavero, puzzle), la
vectorización y Stencil Studio. El puzzle conserva la posición elegida en su ventana (ajustado a la
imagen), salvo si lo añade a la derecha o encima. **Ctrl+Z** deshace la adición de una vez, objetos
eliminados incluidos.

Un DXF llega agrupado en la primera capa de corte. Para dar capas distintas a sus partes, **desagrúpelo**:
clic derecho › **Desagrupar**. Cada trazado se convierte en un objeto separado.

El menú **Archivo** es más rápido cuando se sabe lo que se quiere:

- **Abrir un archivo…** sustituye el dibujo de la placa mostrada, tras una confirmación;
- **Añadir un archivo…** conserva siempre los objetos presentes y solo pregunta dónde colocar el nuevo (igual que
  el botón sobre el lienzo);
- **Recargar el último archivo** vuelve a leer el último SVG, DXF o imagen importado, por ejemplo tras un retoque en
  Inkscape. La nueva versión ocupa el lugar de la anterior: se conservan la posición, la rotación, el tamaño y la
  capa elegidos en LSP. Los demás retoques hechos en LSP en ese dibujo (nodos, texto) se pierden; **Ctrl+Z** los
  recupera. Si el dibujo se desagrupó o se eliminó, o si LSP se reinició, el archivo se importa de nuevo, con la
  pregunta habitual;
- **Archivos importados recientemente**: los diez últimos.

## Asignar una capa

1. Seleccione uno o varios objetos: clic, después **Mayús + clic** para añadir otros, o dibuje un recuadro
   a su alrededor.
2. Elija la capa en la lista **Capa** del panel de propiedades, o clic derecho › **Asignar a la capa**.

Para manejar varios objetos como uno solo, agrúpelos (véase abajo): cada uno conserva su capa.

## Importar una imagen para grabar

**Importar SVG / DXF / imagen** también acepta una foto o un dibujo en PNG, JPEG, BMP, WebP o TIFF (o
arrastre y suelte la imagen en el lienzo cuando se muestra el editor). La imagen llega en blanco y negro a
su tamaño original (según su resolución, 96 DPI por defecto), reducida si sobresale de la mesa, en la capa
**grabado**. Se mueve, gira y redimensiona como cualquier objeto.

Si la imagen tiene bordes vacíos (blancos o transparentes) alrededor del dibujo, una pregunta propone **Solo el
dibujo** o **Toda la página**, con el tamaño obtenido. Solo el dibujo se superpone más fácilmente a un corte, y
conserva su tamaño real cuando la página, mayor que la mesa, se habría reducido. La imagen entera queda en el
proyecto: **Recortar** permite cambiar de opinión, o **Quitar los márgenes** de una imagen ya importada.

Cuando es la única seleccionada, la imagen muestra los ajustes de una imagen en el panel de propiedades:
**brillo**, **contraste**, **gamma**, **nitidez**, **aplicar un filtro** (efecto cómic), **material** (con
**+** para guardar sus ajustes como material y **−** para eliminar los suyos), **negativo**, **algoritmo**
de tramado, **imagen ya tramada** y **resolución** (líneas/mm, DPI o focal). Pertenecen a cada imagen: dos
fotos del mismo proyecto pueden tener ajustes distintos, guardados con el proyecto.

La barra de edición, arriba del lienzo, muestra entonces las acciones de la imagen: **recortar**, **girar**
a la izquierda o a la derecha, **espejos** horizontal y vertical, **restablecer** los ajustes,
**eliminar**, **comparar los algoritmos** y **mostrar el original**. El lienzo muestra la imagen tramada tal
como se grabará; **mostrar el original** la muestra sin ajustes ni tramado. El recorte conserva toda la
imagen en el proyecto: puede ampliar el marco más tarde.

## La lista de objetos

A la derecha del lienzo, la lista **Objetos** muestra todo lo que hay en la cuadrícula, de arriba abajo de
la pila, con la capa de cada uno. Un clic en una línea selecciona el objeto en el lienzo (**Mayús + clic** o
**Ctrl + clic** para elegir varios); sus propiedades aparecen justo debajo. Haga doble clic en un nombre
para cambiarlo.

En cada línea:

- el **ojo**, en la primera columna, oculta el objeto en el lienzo para ver más claro, incluido un objeto
  dentro de un grupo (el grupo se dibuja sin él). Un objeto oculto **se sigue grabando**: su nombre pasa a
  cursiva.
- el **candado**, en la segunda columna, bloquea el objeto: ya no se puede hacer clic en él en el lienzo y
  no tiene recuadro de transformación (práctico para una plantilla o una imagen de fondo). Se sigue grabando
  y siempre se puede elegir en la lista; clic derecho en el lienzo › **Desbloquear todo** los libera a
  todos.
- la **cabeza láser**, en la tercera columna (haz rojo: el objeto se graba), pone el objeto en la capa
  **Ignorado** al hacer clic: ya no se muestra, ni se graba ni se corta, y su nombre y la cabeza láser
  quedan tachados. El objeto recuerda su capa: otro clic se la devuelve, con sus ajustes de grabado o de
  corte. En un grupo, actúa sobre todos sus objetos, y cada uno recupera su propia capa; en un grupo
  combinado, un objeto ignorado deja de contar en la operación.
- la **papelera**, al final, elimina el objeto. En un grupo, lo saca del grupo (un grupo vaciado también
  desaparece). **Ctrl+Z** lo deshace. **Supr** hace lo mismo con todas las líneas elegidas en la lista.

Un objeto oculto o ignorado ya no reacciona al ratón en el lienzo, pero puede elegirlo en la lista: su
contorno aparece en gris punteado y sus propiedades se abren. Elegir una capa en la lista **Capa** hace
reaparecer un objeto ignorado en esa capa (para un grupo, en todos sus objetos).

Cambiar la capa de un grupo (lista **Capa** de las propiedades, o clic derecho › **Asignar a la capa**) la
cambia para todos los objetos del grupo.

## Agrupar y combinar (operaciones booleanas)

Los botones bajo la lista:

- **Subir** / **Bajar**: cambia el lugar del objeto en la pila.
- **Agrupar** (Ctrl+G): los objetos se mueven en bloque, y cada uno conserva su capa y su relleno. Un grupo
  se despliega en la lista para mostrar sus objetos.
- **Desagrupar** (Ctrl+Mayús+G): devuelve los objetos del grupo, en su sitio. Un texto vuelve a ser texto
  editable.
- **Combinar**: agrupa los objetos conservando una sola superficie, grabada en la capa del objeto de abajo:

| Operación | Lo que se graba |
|-----------|------------------|
| Unión | Todo lo que cubre al menos un objeto |
| Diferencia | El interior del objeto de abajo, menos el de los objetos de encima (para vaciar una forma) |
| Intersección | Solo la parte común a todos los objetos |
| Exclusión | Lo que cubre un solo objeto; los solapamientos quedan vacíos |

Las curvas de los objetos siguen siendo curvas en el resultado: una unión de una curva de Bézier y un
trazo, puesta en edición de nodos, conserva los nodos y las asas de la curva.

Para una diferencia, el orden cuenta: despliegue el grupo y use **Subir** / **Bajar** en sus objetos. Elegir
otra operación con el grupo seleccionado la cambia; **Agrupar** vuelve a un grupo simple. Las mismas
opciones están en **Más › Combinar** de la barra de edición, y en el clic derecho en la lista cuando hay
varios objetos seleccionados en ella (Agrupar, Unión, Diferencia, Intersección, Exclusión, Desagrupar).

Más directo: **Unión**, **Diferencia**, **Intersección** y **Exclusión** del menú **Combinar** de la barra de
edición, arriba del lienzo (aparece en cuanto se eligen dos objetos), o con el teclado **Alt + +**,
**Alt + -**, **Alt + \*** y **Alt + ^**. Como en Inkscape, funden directamente los objetos en **un solo
trazado**, con un único conjunto de nodos, en la capa del objeto de abajo. Con **Mayús + clic** en la
entrada, obtiene en cambio el grupo combinado descrito arriba, cuyos objetos siguen siendo editables.

- **Dividir** (mismo menú, o **Alt + /**): los objetos que se solapan se sustituyen por todas las zonas que
  recortan, una por objeto; dos círculos que se cruzan dan tres piezas. Práctico para la marquetería y las
  plantillas.
- **Aplanar en trazado** (**Más**, en un grupo combinado): el grupo se convierte en un trazado simple, para
  editarlo nodo a nodo; sus objetos ya no se pueden recuperar.
- **Vista previa**: deje el ratón un momento sobre una operación del menú, y el resultado aparece en azul
  en el lienzo, antes de hacer clic. Con una selección muy compleja, no hay vista previa; un mensaje lo
  indica abajo de la ventana, y el clic funciona con normalidad.
- **Perforar con el objeto de arriba** (**Más › Combinar**, dos objetos o más): el objeto de arriba recorta
  su forma en cada uno de los demás, que siguen separados, y después desaparece.
- **Cortar con la línea** (**Más**, en un trazo abierto y formas): el trazo corta de lado a lado las formas
  que atraviesa; cada trozo se convierte en un objeto. El trazo se queda, para volver a cortar.
- **Editar los objetos de un grupo**: un doble clic en un grupo lo abre; sus objetos se editan uno a uno, y
  el resto del dibujo, atenuado, ya no se puede pulsar. Lo que dibuje o pegue mientras tanto va al grupo.
  Un grupo dentro del grupo se abre igual. **Esc** (sin nada seleccionado) lo cierra, con la misma
  operación. Guardado o grabado mientras está abierto, se guarda o se graba como si estuviera cerrado.
- **Editar los nodos de un objeto de un grupo**, sin abrir el grupo: herramienta **Nodos** (**N**) y
  después un clic en el trazo del objeto. **Intro** o **Esc** terminan: el grupo sigue siendo un grupo, y
  una unión o una diferencia se recalcula. Una forma modificada se convierte en trazado; un texto no se
  convierte.
- **Soldar las partes superpuestas** (**Más › Trazado**, en un trazado): una estrella dibujada con un solo
  trazo que se cruza, o piezas unidas que se solapan, dejan un agujero donde se solapan (el lienzo lo
  muestra). Soldar las convierte en una sola superficie, grabada por completo. Un texto se suelda
  automáticamente: letras apretadas que se tocan ya no dejan agujero, y el interior de una «o» sigue vacío.

## Las herramientas del editor

### Clic derecho, barra de edición y búsqueda

**El clic derecho en una selección es corto**: Cortar, Copiar, Pegar, Duplicar, **Capa**, **Orden**, una
línea propia de lo elegido (**Editar nodos** en una forma, **Agrupar** en varios objetos, **Desagrupar** en
un grupo, **Recortar la imagen** en una imagen, **Editar el croquis** en un croquis) y después
**Eliminar**. Todas las demás acciones (Trazado, Transformar, Combinar, Bloquear, Seleccionar…) están en la
barra de edición, arriba del lienzo, y en su menú **Más**; la búsqueda **F3** también las encuentra:
escriba algunas letras de su nombre. En un espacio vacío, el clic derecho propone añadir una forma o una
guía, seleccionar, los zooms y **Eliminar todo**.

### Las mismas teclas para todas las herramientas

Bajo el lienzo, una línea dice lo que espera la
herramienta y qué teclas son útiles en ese momento.

- **Esc** cancela lo empezado (la herramienta sigue seleccionada); un segundo Esc vuelve a la selección; en
  selección, deselecciona todo. En nodos, primero deselecciona los nodos elegidos y después sale.
- **Intro** confirma: termina un trazo o una curva, aplica las cotas escritas. Nada en curso: vuelta a la
  selección.
- **Retroceso** o **Ctrl+Z** mientras dibuja quita el último punto (o la última cifra escrita).
- **Clic derecho** durante un trazo o una curva lo termina; durante otra forma, la cancela; sin nada en
  curso, vuelve a la selección.
- **Doble clic** termina un trazo o una curva en el punto pulsado.
- **Espacio** mantenido: la vista sigue al ratón, sin soltar el dibujo.
- Una letra por herramienta: **V** selección, **N** nodos, **R** rectángulo, **P** polígono, **C** círculo,
  **E** elipse, **L** polilínea, **B** curva, **M** medir, **K** modificar, **S** tijeras, **T** texto. La
  información emergente de cada botón lo recuerda.

### Cortar, copiar, agrupar con el teclado

En los objetos elegidos:

| Tecla | Efecto |
| --- | --- |
| **Ctrl+X**, **Ctrl+C** | cortar, copiar |
| **Ctrl+V**, **Ctrl+Mayús+V** | pegar al lado, pegar en el sitio |
| **Ctrl+D** | duplicar |
| **Ctrl+G**, **Ctrl+Mayús+G** | agrupar, desagrupar |
| **Ctrl+Mayús+C** | convertir en trazado |
| **Supr** | eliminar |
| **Ctrl+Z**, **Ctrl+Y** | deshacer, rehacer |
| **Ctrl+0** | ver toda la mesa (en un teclado AZERTY, con o sin **Mayús**) |

Estas teclas también funcionan cuando acaba de hacer clic en la lista de objetos. En nodos, **Ctrl+X**
disuelve los nodos elegidos; solo corta objetos enteros. En la lista, **Supr** en un objeto de un grupo solo
quita ese objeto; en el lienzo, elimina el grupo.

### Mayús, Alt y Ctrl durante un gesto

**Mayús, Alt y Ctrl** significan lo mismo en todas partes, y se leen durante el gesto: pulsarlas o
soltarlas cambia la vista previa.

| Gesto | Mayús | Alt | Ctrl |
| --- | --- | --- | --- |
| Rectángulo | base en pasos de 15°, después un cuadrado | — | sin ajuste |
| Elipse | un círculo | desde el centro | sin ajuste |
| Círculo, polígono | vértice en pasos de 15° (polígono) | desde un borde: el diámetro | sin ajuste |
| Polilínea, curva | segmento en pasos de 15° (horizontal, vertical, 45°…) | — | sin ajuste |
| Mover con el ratón | en un solo eje | deja una copia en el lugar de partida | sin la cuadrícula |
| Clic en un objeto | añadir o quitar de la selección | el objeto de debajo | añadir o quitar |
| Flechas | 10 mm | 0,1 mm | — |
| Rueda | desplazamiento horizontal | — | — |

### El ajuste

Mientras dibuja o mide, el cursor se engancha a los puntos de los objetos, cada uno con su
símbolo y su nombre al lado: extremo o esquina (cuadrado), mitad de un lado o de un arco (triángulo), centro
(círculo), cuadrante de un círculo o una elipse (rombo), intersección de dos contornos (cruz). Si no, se
alinea con la vertical o la horizontal de uno de esos puntos (línea rosa punteada), después con una guía y
después con la **cuadrícula magnética** (abajo del menú **Vista › Ajuste**, con su paso). Este menú
**Ajuste** elige los objetivos; mantener **Ctrl** los desactiva todos. Al mover objetos, sus bordes y su
centro se alinean con los de otros objetos (desmarque «Alineación» para evitarlo), y una pieza se coloca a
la **misma separación** que otras dos piezas vecinas (las dos separaciones iguales aparecen en rosa).

En el mismo menú: el **radio de ajuste** (pequeño, medio, grande: la distancia en pantalla a la que el
cursor es atraído) y la forma de la **cuadrícula magnética**: cuadrada, **isométrica** (triángulos, para
dibujar en perspectiva) o **polar** (círculos y radios cada 15° alrededor del centro de la mesa). Los nodos
de las cuadrículas isométrica y polar se muestran tenues cuando la cuadrícula magnética está marcada.

### Tamaño de la hoja

Por defecto, el lienzo tiene el tamaño de la mesa de la máquina. Para dibujar sobre la hoja que va a grabar,
haga clic en el icono de **hoja**, junto al zoom, y elija:

- un tamaño corriente: A5, A4, A3, 20 × 20, 30 × 20, 30 × 30 o 40 × 30 cm;
- **Horizontal** o **Vertical**;
- **A medida**, para un retal por ejemplo;
- **Mesa**, para volver al tamaño de la máquina.

Coloque la hoja en la **esquina inferior izquierda** de la mesa, el origen de la máquina. Cambiar de hoja no
mueve ni redimensiona ningún objeto. El signo ⚠ indica una hoja más grande que la mesa: la máquina solo
alcanza una parte. Antes de grabar, el programa comprueba siempre los límites de la **máquina**, no los de la
hoja. El tamaño elegido se guarda en el proyecto.

### Reglas y guías

Reglas en mm bordean el lienzo, con la posición del cursor marcada en rojo. Arrastrar
desde la regla superior coloca una guía horizontal, desde la izquierda una guía vertical; una guía se mueve
con el ratón y desaparece si se suelta fuera de la mesa. Un **doble clic** en una guía permite escribir su
posición y su ángulo; clic derecho > **Añadir una guía…** coloca una en el punto pulsado, horizontal (0°),
vertical (90°) o **inclinada** (cualquier otro ángulo), que ajusta el dibujo como las demás. Las guías se
guardan con el proyecto y nunca se graban. En Linux, Alt + arrastrar a veces mueve toda la ventana: el
escritorio (KDE, GNOME) se reserva este gesto; se puede cambiar en sus ajustes.

### Recuadro de transformación

La selección está rodeada por un recuadro azul con ocho asas cuadradas y un
círculo encima:

- una **esquina** cambia el ancho y el alto a la vez (**Mayús**: manteniendo las proporciones), un **medio**
  una sola dirección; el lado opuesto se queda en su sitio, o el punto de anclaje con **Alt**;
- **Ctrl** + un **medio** inclina la selección (el lado opuesto se queda en su sitio); los objetos inclinados
  se convierten en trazados;
- el **círculo** gira la selección alrededor del punto de anclaje (**Mayús**: en pasos de 15°);
- el **punto de anclaje** (la cruz del centro, en un recuadro lo bastante grande) se arrastra a cualquier
  sitio: la rotación y Alt parten de él. Vuelve al centro cuando cambia la selección;
- el tamaño, el ángulo o la inclinación aparecen cerca del cursor. Durante el gesto, **escriba el valor**
  deseado («55», «5cm», «30°», Tab para la cota siguiente) y después **Intro**; **Esc** lo devuelve todo, y
  **Ctrl+Z** lo deshace después de una vez.

**Transformar…** (**Ctrl+Mayús+M**, o **Más › Transformar**): desplazamiento, escala en %, rotación e
inclinación con números. Con **copias**, cada copia recibe la transformación de la anterior: una fila de
piezas cada vez más pequeñas, una espiral de copias que giran.

### Escalar según una medida

Un plano importado a una escala incorrecta: mida una cota conocida con la
herramienta **Medir**, seleccione el dibujo y después **Más › Transformar** › *Escalar según la medida…* y
escriba la longitud real.

Con el teclado: **Mayús+H** espejo izquierda-derecha, **Mayús+V** espejo arriba-abajo (alrededor del centro
de la selección), **Mayús+R** cuarto de vuelta, **[** y **]** giran 15° (también en **Más › Transformar**).

### Vista previa y cotas escritas

Mientras dibuja, la forma final aparece punteada, rellena con el color de
la capa, y pasa a **rojo** si sobresale de la mesa. Junto al cursor, sus cotas siguen al ratón. Basta con
escribir un número para fijar la cota entre corchetes: el ratón ya solo ajusta las demás. **Tab** (o **x**)
pasa a la cota siguiente, **Mayús+Tab** vuelve a la anterior, **Intro** aplica.

- Rectángulo y elipse: ancho y después alto («30x20» y después Intro da un rectángulo recto de 30 × 20 mm).
  Un ancho solo da la base de un rectángulo, en la dirección del cursor, y después escribe o arrastra su
  profundidad.
- Círculo y polígono: el radio.
- Polilínea, curva y medida: la longitud y después el ángulo (0° hacia la derecha). Intro coloca el punto;
  sin nada escrito, Intro termina el trazado.
- Las unidades se escriben después del número (**mm** por defecto, **cm**, **m**, **in**, **°**), una coma
  vale como separador decimal, y se admiten cálculos: «2,5cm», «1in+3», «120/4».

## Añadir y dibujar

- **+ Texto** (o **T**): haga clic en el lienzo donde quiere escribir y escriba directamente; **Intro**,
  **Esc** o un clic en otro sitio terminan (**Mayús + Intro**: nueva línea). Un doble clic en el texto abre
  después su ventana: fuente, negrita, cursiva, tamaño, espaciado entre letras, recto o curvado en un
  círculo. Clic derecho › Añadir forma › Texto abre directamente esa ventana.
  **Texto variable**: los campos entre llaves se sustituyen en el dibujo y al grabar: `{date}`
  (12/12/2026), `{heure}` (hora), `{annee}` (año) y `{n}`, el número de copia en **Duplicar en serie**
  (`{n:03}` lo escribe con tres cifras: 001, 002…). «Lote {n} — {date}» se actualiza solo.
- La barra de herramientas a la izquierda del lienzo empieza por las herramientas que actúan sobre el
  dibujo: **Selección**, **Nodos** y **Croquis**; tras un separador vienen las que añaden: **Texto** y
  después las formas.
- Formas, en la barra de herramientas a la izquierda del lienzo: **Rectángulo**, **Polígono**, **Círculo** y
  **Elipse**, arrastrando en el lienzo o con dos clics (Esc para cancelar). El rectángulo y la elipse van de
  una esquina a otra de su recuadro (**Mayús**: cuadrado, círculo; **Alt**: desde el centro); el círculo y el
  polígono se dibujan desde su centro (hacia un vértice para el polígono, de seis lados al principio, que
  sigue al cursor).
- Los botones con una pequeña flecha tienen otros **modos** (clic mantenido, o vuelva a escribir la letra de
  la herramienta para pasar al siguiente):
  - Rectángulo: **Rectángulo (2 esquinas)**, **Rectángulo de 3 puntos (inclinado)** (base y después
    profundidad), **Ranura** (los dos centros y después el ancho: un óvalo alargado para espigas y
    ranuras);
  - Polígono: **Polígono regular**, **Estrella** (cinco puntas al principio) o **Espiral** (del centro al
    radio exterior, cuatro vueltas al principio, ajustable en las propiedades);
  - Círculo: **Círculo (centro y radio)**, **Círculo de 2 puntos** (el diámetro), **Círculo de 3 puntos**
    (el círculo que pasa por tres puntos, para encontrar un agujero en la foto de la cámara), **Arco de 3
    puntos** (inicio, fin y después un punto por el que pasa).
- El tamaño y la posición de una forma se cambian en las propiedades, bajo la lista de objetos, así como el
  **número de lados** de un polígono, las **puntas** y el **radio interior** de una estrella, y el **radio de
  esquina** de un rectángulo, un polígono o una estrella (esquinas redondeadas).
- **X** en una selección la convierte en **líneas de construcción**: punteadas, ajustan el dibujo pero nunca
  se graban; **X** de nuevo las vuelve normales (también en **Más**). Para un trazo: la **Polilínea**, abajo.
- **Polilínea** y **Curva de Bézier**: un clic coloca cada punto, **Intro**, un doble clic o un clic derecho
  terminan el trazado (**Retroceso** quita el último punto, **Esc** abandona). Cada punto colocado se marca
  con un punto amarillo (con sus asas para una curva). Un clic en el primer punto cierra la forma y termina
  el trazado: se vuelve azul cuando el cursor está encima. La polilínea une los puntos con rectas; la curva
  pasa por los puntos manteniéndose suave. Con **Mayús** pulsada, el segmento desde el punto anterior sigue
  un ángulo múltiplo de 15° (horizontal, vertical, 45°…). Con la cuadrícula magnética activa, cada punto se
  ajusta a la cuadrícula (5 mm por defecto, ajustable en la barra del editor). La herramienta sigue activa
  para el trazado siguiente. Después, cada **Intro** alterna: una primera vez, vuelta a la selección (el
  objeto dibujado sigue seleccionado); después se abren sus nodos, para arrastrar las asas de una curva;
  después vuelta a la selección, y así sucesivamente. Este ir y venir también funciona después de un
  rectángulo, un polígono, un círculo o una elipse.
- En la **Polilínea**, la tecla **A** alterna entre recta y **arco tangente**: el segmento siguiente
  prolonga el anterior y se curva hasta el punto pulsado (práctico para los bordes redondeados de una
  pieza). **A** de nuevo vuelve a las rectas.
- Formas ya hechas, con **clic derecho › Añadir** en el lienzo: un **Punto (marca de taladro)** (pequeño
  círculo de 0,5 mm en la capa de corte, para marcar un taladro) y un **Agujero para tornillo** (M2 a M8, al
  diámetro de paso). En una selección, **Más › Trazado** propone también **Círculos concéntricos…**
  (alrededor de un círculo: número y separación, negativa hacia dentro) y **Añadir muescas…** en un
  rectángulo (almenas que encajan: ancho de las almenas, profundidad igual al grosor del material).
- **Medir**: medir una distancia en el lienzo.
- **Modificar** (**K**, bajo Medir) retoca los trazados con un clic, como el menú Modificar de Fusion. Al
  pasar el ratón, lo que va a cambiar aparece en rojo; la herramienta sigue activa, y cada clic se deshace
  con Ctrl+Z. Sus modos (clic mantenido en el botón, o **K** de nuevo):
  - **Recortar**: un clic quita el trozo de contorno entre los dos cruces que lo rodean (un contorno que no
    cruza nada se va entero);
  - **Alargar**: un clic cerca del extremo de un trazo lo prolonga hasta el contorno siguiente;
  - **Empalme** y **Chaflán**: un clic en una esquina la redondea o la corta; **Mayús + clic** trata todas
    las esquinas del contorno. Escriba el radio (o la distancia) y después **Intro**: se mantiene para los
    clics siguientes (2 mm y 1 mm al principio);
  - **Desplazar**: un clic elige el objeto, el ratón ajusta la distancia (hacia fuera o hacia dentro), o
    escríbala; un segundo clic o **Intro** añade el contorno desplazado.
  - **Puente de sujeción**: un clic en un contorno cerrado de un objeto que se corta coloca ahí un puente
    (la pieza sigue sujeta a la plancha); un clic en un puente lo quita, arrastrarlo lo desplaza por el
    contorno. Los puentes colocados a mano sustituyen, en ese contorno, a los repartidos por la capa, y
    siguen al objeto cuando se mueve o cambia de tamaño.
  - **Rellenar una región**: un clic en una zona cerrada por varios trazos que se cruzan (incluso objetos
    separados) crea la forma de esa zona, en la capa de las formas dibujadas.
  Una forma retocada se convierte en trazado.
- **Tijeras** (**S**): un clic corta un trazado en el punto pulsado, sin que
  haga falta un cruce. El tramo entre dos cortes queda seleccionado: **Supr**
  lo quita. **Mayús + clic** quita el segmento hasta el siguiente nodo o
  cruce. **Esc** vuelve a la selección.
- **Biblioteca** (menú *Herramientas*) y **Generadores** (al principio de la barra de edición, arriba del
  lienzo: caja, puzzle, bola de Navidad, llavero, posavasos, guirnalda): véase
  [Las herramientas](outils.md).
- **Vectorizar una imagen**, junto a *Importar SVG / DXF / imagen*: abre la pestaña *Vectorización de
  imagen*, para convertir una foto o un dibujo en trazado. Estos dos botones grandes solo están en un lienzo
  vacío; después, **Añadir un archivo**, en el mismo lugar, añade un SVG, un DXF o una imagen al dibujo
  actual. El menú **Archivo** también lo ofrece (véase más arriba).
- En un lienzo vacío, la pantalla de bienvenida propone empezar o retomar:
  - **Importar un archivo** (SVG, DXF o imagen);
  - **Dibujar**: la pantalla de bienvenida se desvanece para dejarle dibujar textos y formas con las
    herramientas de la izquierda; vuelve cuando se vacía el lienzo;
  - **Partir de un modelo**: un menú con la **Biblioteca de modelos** y cada uno de los generadores (caja,
    puzzle, bola de Navidad, llavero…);
  - **retomar un proyecto**: los cuatro últimos proyectos, con su fecha («ayer», «hace 4 días»), y **Abrir
    otro proyecto…**. Todos los proyectos recientes siguen en **Archivo › Proyectos recientes**.

  También puede arrastrar un archivo a cualquier parte de la ventana. Para vectorizar una foto, use
  **Vectorizar una imagen**, arriba, o importe la imagen.

## Retocar un trazado

Estos comandos cambian un trazado entero, sin pasar por sus nodos. Están en
el menú **Más › Trazado** de la barra de edición, que solo muestra los que se
aplican a la selección, y en la búsqueda **F3**.

- **Simplificar** (**Ctrl + L**, repetible): menos nodos, con una precisión
  de una décima de milímetro; útil tras una vectorización o una importación.
- **Suavizar**: un trazado anguloso se convierte en una curva suave que pasa
  por los mismos nodos.
- **Invertir el sentido**: el láser recorre el contorno en el otro sentido.
- **Cerrar huecos…**: une los extremos casi juntos (un DXF importado trazo a
  trazo se convierte en un contorno cerrado, que se puede grabar relleno).
- **Cerrar la forma** (**Más**, en un trazo o una curva abierta): une el
  último punto con el primero, con una recta para un trazo, con una curva
  para una curva.
- **Contorno del trazo…**: un trazo se convierte en la superficie de su
  anchura, para grabar o cortar.
- **Desplazar contorno…** (también en el menú **Trazados y textos**) añade un
  contorno a la distancia elegida, hacia fuera o hacia dentro, y pide un
  número de copias: 3 copias a 2 mm dan contornos a 2, 4 y 6 mm. Las esquinas
  del contorno agrandado son redondeadas, sea cual sea la forma (también un
  rectángulo), las formas que se tocan forman un solo contorno y los agujeros
  se encogen. En un texto, el contorno agrandado rodea todas las letras, con
  los agujeros tapados, como la base de un llavero. Para desplazar con el
  ratón, vea el modo **Desplazar** de la herramienta **Modificar** (**K**).
- **Agrandar el contorno** (**Ctrl + )**) y **Encoger el contorno**
  (**Ctrl + (**): la primera pulsación crea un contorno a 1 mm alrededor del
  objeto elegido, las siguientes agrandan o encogen ese mismo contorno 1 mm,
  esté elegido el objeto o su contorno. De vuelta a 0 mm, el contorno
  desaparece. Varias pulsaciones seguidas se deshacen con un solo
  **Ctrl+Z**.
- **Puentes de plantilla…** (en un texto o una forma): en una plantilla, el
  interior de las letras cerradas (O, A, B, D…) caería al cortar; una barra
  de material, de la anchura elegida, lo une al resto. El texto se convierte
  en trazado.
- **Convertir en trazado** (**Ctrl+Mayús+C**, botón de la barra de edición, también en **Más › Trazado** y
  en la búsqueda de acciones **F3**): el texto, la forma (rectángulo, elipse, polígono, estrella, espiral…)
  o el croquis se convierte en un trazado normal con nodos editables, en el mismo sitio, con el mismo
  tamaño, rotación, espejos y capa; los agujeros de las letras siguen siendo agujeros. Ya no se puede volver
  a escribir ni ajustar por sus cotas. En un grupo, se convierten sus objetos, subgrupos incluidos: el grupo
  sigue siendo un grupo, con su operación (para hacer de él un solo trazado, use **Aplanar en trazado**).
  Varios objetos se convierten a la vez, en un solo paso de deshacer; los trazados y las imágenes de la
  selección se quedan como están.

**Soldar las partes superpuestas**, **Círculos concéntricos…**, **Añadir
muescas…** y **Hacer paramétrico (croquis)** están en el mismo menú: vea
[Agrupar y combinar](#agrupar-y-combinar-operaciones-booleanas),
[Añadir y dibujar](#añadir-y-dibujar) y
[El croquis paramétrico](#el-croquis-paramétrico).

## Editar

- Un objeto en **grabado relleno** tiene el interior en gris y se selecciona con un clic en cualquier parte
  de su interior. Un objeto en **corte**, **marcado** o **perforación** se selecciona con un clic en su
  trazo: un clic dentro de un contorno de corte alcanza lo que rodea (el texto de un llavero, por ejemplo).

- Panel de propiedades: posición **X / Y**, **Ancho**, **Alto**, **Rotación (°)** y **Anclaje** (la esquina
  que se queda en su sitio cuando cambia el tamaño, para una forma). El ancho y el alto se aplican a
  cualquier objeto (trazado importado, texto, imagen, grupo) y a varios objetos a la vez: todo el conjunto
  cambia de tamaño, y su esquina inferior izquierda se queda en su sitio. El botón de la cadena a la derecha
  de los dos valores **mantiene la proporción**: el alto sigue al ancho, y al revés.
- Para un texto, el panel muestra también su **texto**, su **fuente**, **negrita** y **cursiva**, su
  **tamaño**, el **espaciado entre letras** y su **estiramiento** (en %): editables directamente, y el lienzo
  sigue con cada tecla. Cambiar su alto cambia también su tamaño de fuente; su ancho también si se mantiene
  la proporción, si no el texto se estira (letras más anchas o más estrechas, misma altura). Un texto en
  círculo o sobre un trazado no se estira: la proporción queda entonces mantenida. El arco, el texto sobre
  trazado y los preajustes siguen en la ventana Texto (doble clic).
- **La barra de edición sigue al objeto elegido.** Arriba del lienzo, con los nombres escritos: sin
  selección, **Generadores**, **Deshacer** (Ctrl+Z), **Rehacer** (Ctrl+Y) y **Disponer**; una forma o un
  texto añaden **Editar selección**, **Girar 90°**, **Duplicar**, el icono **Convertir en trazado** (si hay algo que convertir), **Trazados y textos** y **Eliminar**; dos
  objetos o más, **Combinar**; una imagen, sus propias acciones (recortar, girar, espejos, restablecer,
  tramado, original). **Más** reúne todas las demás acciones de la selección: Trazado, Transformar, Orden,
  Bloquear, Línea de construcción, Seleccionar…
- **Eliminar todo**: clic derecho en un espacio vacío (una pregunta pide confirmación).
- **Acercar** (Ctrl++), **Alejar** (Ctrl+-) y toda la mesa (Ctrl+0): los botones **+** y **−**, siempre
  visibles arriba a la derecha del lienzo, el clic derecho en un espacio vacío, o la rueda del ratón, que
  hace zoom alrededor del puntero: el punto al que apunta se queda bajo el ratón, así que reencuadra
  mientras hace zoom.
- **Encuadrar todas las piezas** (tecla **4**: en un teclado AZERTY, la tecla «' 4» de la fila superior, con
  o sin Mayús, o el 4 del teclado numérico), junto a los botones **−** y **+**: el zoom se ajusta para
  mostrar todas las piezas de la escena, con un pequeño margen, aunque haya un objeto elegido; en un lienzo
  vacío, toda la mesa.

## Editar los nodos (curvas de Bézier)

Un trazado está hecho de **nodos** unidos por **segmentos**. Editar sus nodos
cambia su forma punto por punto: mover una esquina, redondear una curva,
añadir o quitar puntos.

### Entrar y salir

- **Entrar**: un **doble clic en un trazado**, o **Intro** en el objeto
  seleccionado; o el botón **Nodos** (**N**), bajo la flecha **Selección**
  de la barra izquierda, y luego un clic en un trazado; o **Trazados y
  textos › Editar nodos** en la barra de edición. Un texto solo se abre así
  con clic derecho › **Editar nodos**: un doble clic en un texto abre su
  ventana Texto.
- **Salir**: **Intro** o **Esc**, la flecha **Selección** (**V**), o elegir
  otro objeto (clic en el lienzo, lista de objetos, **Tab**): los cambios se
  conservan.
- Una forma solo se convierte en trazado si modifica sus nodos: salir sin
  cambiar nada la deja como estaba. El trazado conserva su nombre, su capa y
  su lugar en la pila, y **Ctrl+Z** devuelve la forma. Los ajustes de una
  forma (tamaño, lados, esquinas) se cambian mejor en las propiedades, bajo
  la lista de objetos.
- Un texto cuyos nodos se han modificado ya no se puede reescribir: la línea
  de ayuda, bajo el dibujo, se lo advierte.
- En un grupo, haga clic en el objeto que quiere editar. Para fundir un grupo
  combinado en un solo trazado: **Más › Aplanar en trazado**.
- **Explotar en segmentos** (menú **Trazados y textos**) corta un trazado en
  trozos separados, sin pasar por los nodos.

### Elegir nodos y segmentos

- Una curva muestra sus nodos reales (cuatro para una elipse): arrastrarla
  por un nodo conserva la curva, y un **doble clic** en ella añade un nodo
  sin deformarla.
- Un **clic en un nodo** lo elige (se vuelve azul) y muestra sus
  **manejadores de curva**: arrastrarlos cambia la curva.
- **Mayús + clic** añade o quita un nodo de la elección, un **recuadro**
  trazado en el vacío elige los nodos que contiene, **Ctrl + A** los elige
  todos y **L** elige todo el trazado bajo el ratón. Arrastrar uno de ellos
  los mueve juntos.
- Un **clic en un segmento** (el trazo entre dos nodos) lo elige con sus dos
  nodos: se engrosa en azul, y arrastrarlo lo mueve. **Mayús + clic** elige
  varios segmentos.

### Quitar, dividir, unir

El clic derecho ofrece las acciones que se aplican a la elección; cada una
tiene también su tecla:

- **Supr** (o **Ctrl + X**, «disolver») quita los nodos elegidos conservando
  la forma lo mejor posible; **X** quita el nodo con los segmentos que lo
  tocan: el trazado se abre.
- **Supr** en un segmento (clic derecho › **Eliminar segmento**) lo quita:
  un contorno cerrado se abre en ese lugar, un trazado abierto se corta en
  dos.
- **Disolver segmento** (**Ctrl + X**): sus dos nodos se quitan, el contorno
  sigue cerrado y la curva pasa lo mejor posible por donde estaban.
- **Dividir segmento…** (**Ctrl + R**): unos puntos blancos muestran los
  nodos que se van a añadir, a intervalos regulares; la **rueda** añade o
  quita, **Intro** los añade (sin cambiar la forma), **Esc** cancela.
- Dos nodos elegidos: **Fusionar los dos nodos** (**M**), en el centro, en el
  primero o en el último seleccionado; **Unir los dos extremos** (**F**) los
  une con una recta (con un solo nodo elegido, **F** cierra su trazado).
- **Separar en un objeto nuevo** (**P**): los segmentos elegidos se
  convierten en un objeto aparte.

### Colocar al milímetro y ajustar

- Los campos **X** e **Y** de las propiedades muestran la posición de los
  nodos elegidos, en la mesa: escribir un valor los coloca ahí. Con varios
  nodos, un valor en **rojo** es el del primero, los demás difieren; escribir
  uno los pone todos en él, lo que los alinea de una vez.
- Un nodo arrastrado **se ajusta** como al dibujar: a los otros nodos, a los
  puntos medios, centros e intersecciones, luego a las guías y a la
  cuadrícula magnética; una línea rosa de puntos muestra que está alineado
  con otro nodo.
- Al arrastrar, **Mayús** lo mantiene en la horizontal o la vertical de su
  punto de partida y **Ctrl** desactiva el ajuste; **Alt** al arrastrar un
  manejador de curva lo mueve solo (el nodo se vuelve agudo).
- Las **flechas** mueven los nodos elegidos 1 mm (**Mayús**: 10 mm,
  **Alt**: 0,1 mm), como los objetos.

### Las teclas de Blender

**Teclas, las mismas que en Blender**, actúan sobre los nodos o segmentos
elegidos. El ratón ajusta el gesto sin botón pulsado; un clic o **Intro** lo
confirma, un clic derecho o **Esc** lo cancela:

| Tecla | Efecto |
| --- | --- |
| **G** | mover con el ratón; **X** o **Y** después: en un solo eje |
| **G** y después **G** | deslizar a lo largo del trazado, recto o curvo |
| **S** | acercar o alejar los nodos de su centro; **X** o **Y**: en un solo eje |
| **B** | cortar una esquina entre dos segmentos rectos; la **rueda** añade puntos para redondearla |
| **R** | girar alrededor del centro de los nodos elegidos; **Mayús**: en pasos de 15° |
| **O** | edición proporcional: durante **G**, **S** o **R**, los nodos vecinos siguen suavemente, hasta el radio ajustado con la **rueda**; **O** de nuevo la detiene |
| **E** | prolongar un trazado abierto: un nuevo nodo sale del extremo elegido |
| **F** | unir dos extremos con una recta; con un solo nodo elegido, cerrar su trazado |
| **L** | elegir todo el trazado bajo el ratón |
| **P** | separar los segmentos elegidos en un nuevo objeto |
| **Ctrl + R** | dividir el segmento bajo el ratón (o los segmentos elegidos) |
| **X** | eliminar: el nodo se va con los segmentos que lo tocan, el trazado se abre |
| **Ctrl + X** | disolver: el nodo se va, sus vecinos siguen unidos (como **Supr** en un nodo) |
| **M** | fusionar dos nodos vecinos, o dos extremos: en el centro, en el primero o en el último elegido |

Un **valor escrito** durante el gesto sustituye al ratón: **G X 10** y luego
**Intro** mueve 10 mm a la derecha, **G Y -5** 5 mm hacia abajo, **R 45**
gira 45°, **S 2** duplica la separación y **S X 0** alinea los nodos en una
misma vertical.

Por eso las letras **R**, **P**, **E**, **L**, **B**, **M** y **S** no eligen
herramienta durante la edición de nodos: salga primero (**V** o **Intro**).

### Tipos de nodos y de segmentos

La barra que aparece arriba del lienzo durante la edición de nodos (y el clic
derecho en un nodo) cambia los nodos elegidos, como en Inkscape:

- **Nodo agudo**: sus dos manejadores se mueven por separado (un ángulo);
- **Nodo suave**: sus manejadores quedan alineados (la curva pasa sin
  ángulo); en una esquina, aparecen manejadores que la redondean;
- **Nodo simétrico**: alineados y de la misma longitud;
- **Suavizado automático**: manejadores colocados según los nodos vecinos, y
  recolocados cuando se mueven (arrastrar un manejador a mano lo convierte en
  nodo suave);
- **Segmentos a rectas** o **Segmentos a curvas**: los segmentos entre dos
  nodos elegidos, o si no los que tocan el nodo elegido;
- **Punto de inicio**: el nodo elegido se convierte en el punto donde el
  láser entra en el contorno.

## Vista láser

El interruptor **Vista láser**, arriba a la derecha del lienzo (junto al menú **Vista**), muestra sobre el
dibujo lo que hará la máquina, y se actualiza mientras dibuja:

- el trazo que sigue realmente el láser en las capas de contorno, en naranja punteado: desplazado por el
  kerf si la compensación está activa, abierto en los puentes de sujeción;
- el **orden de corte** (un número al inicio de cada trazado, el interior antes que el exterior si el orden
  seguro está activo) y el **sentido** (una flecha);
- en rojo, los **problemas de geometría**, con el motivo al lado: objeto **fuera de la mesa**, **trazado
  abierto** en una capa de relleno (no se rellenará), **detalle más fino que el punto del láser** (un trazo
  que rellenar más fino que el punto, un agujero que cortar más pequeño que dos veces el punto: solo
  quedaría un punto quemado; tamaño del punto en los ajustes de la máquina), objeto **duplicado** (cortado
  dos veces), **contornos de corte que se cruzan**. Haga clic en el objeto para elegirlo y corregirlo.

## Organizar

- **Elegir con el ratón**: un **recuadro arrastrado hacia la derecha** (azul) elige los objetos que están
  enteramente dentro; **hacia la izquierda** (verde), los que toca. **Alt + arrastrar** en un espacio vacío
  dibuja un **lazo** a mano alzada (**Mayús** añade a la selección). **Alt + clic** en un objeto elige el
  que está **debajo** (cada clic baja un nivel, y después vuelve al primero). Al pasar el ratón, el objeto
  que elegiría un clic se ilumina en azul. **Tab** / **Mayús + Tab** pasan al objeto siguiente o anterior
  (Esc vacía la selección, y Tab sale entonces del lienzo).
- **Más › Seleccionar** (o clic derecho en un espacio vacío): los objetos de la **Misma capa**, del **Mismo
  tipo** o del **Mismo tamaño** que la selección, **Invertir la selección** (Ctrl + I), y los **Trazados
  abiertos** (un trazo, un contorno mal cerrado de un DXF: para comprobar antes de cortar).
- El **clic derecho** se adapta a lo que se pulsa. En un objeto o la selección, es corto (véase arriba); el
  menú **Más** de la barra de edición solo propone lo que se aplica a la selección, con las entradas menos
  habituales guardadas en submenús: **Trazado** (simplificar, suavizar, desplazar, puentes de plantilla,
  círculos concéntricos, muescas, hacer paramétrico…), **Transformar** (tamaño, Transformar…, rotación,
  espejos, matriz circular), **Orden** y **Duplicar** (duplicar, en serie, plantilla); **Combinar** agrupa
  también Dividir y Perforar. En un espacio vacío, el clic derecho propone **Añadir forma**, una guía,
  **Seleccionar**, los zooms y **Eliminar todo**. En la edición de nodos, solo las acciones del nodo o del
  segmento pulsado.
- Clic derecho › **Orden**: **Traer al frente** (Inicio), **Subir un nivel** (RePág), **Bajar un nivel**
  (AvPág), **Enviar al fondo** (Fin). El orden cuenta para una diferencia.
- **Ctrl + Mayús + V** pega en el mismo lugar que el original (Ctrl + V lo desplaza 5 mm).
- **Pegar una imagen copiada en otro sitio**: una captura de pantalla, una imagen copiada en el navegador o
  en un programa de dibujo se pega con **Ctrl + V**. Llega al centro de la vista, en la capa de grabado, a
  su tamaño original (reducida si sobresale de la mesa). Ctrl + V siempre pega lo último copiado: un
  Ctrl + C en el editor toma el relevo de la imagen.
- **Alineación / distribución**: una fila de botones, bajo las propiedades de la selección, alinea los
  objetos a la izquierda, al centro, arriba…, o los reparte a intervalos iguales (tres objetos como mínimo).
  El botón **⋯** elige respecto a qué alinear: **toda la selección** (por defecto), **el primer objeto
  elegido** (no se mueve, los demás van hacia él) o **la mesa** (basta un solo objeto: a la derecha de la
  mesa, centrado…). También propone **distribuir con una separación** escrita en milímetros, en horizontal o
  en vertical (dos objetos como mínimo, el más a la izquierda o el más bajo se queda en su sitio).
  Con el teclado: **Ctrl + Alt + flecha** alinea con el borde correspondiente, **Ctrl + Alt + C** centra
  (Alt + flecha sola sigue siendo el pequeño desplazamiento).
- **Ajustar a la cuadrícula** (menú **Vista › Ajuste**, con su paso) para colocar los objetos al milímetro.
- **Duplicar en serie**, **Anidado automático** y **Plantilla de colocación**: el menú **Disponer** de la
  barra de edición. Estas herramientas y el **texto sobre un objeto** se describen en
  [Las herramientas](outils.md).
- **Matriz circular…** (menú **Disponer**, o **Más › Transformar**): copia
  la selección sobre un círculo, como las horas de un reloj. Ajuste los
  **Ejemplares (original incluido)**, el **Radio** (0: alrededor del centro de
  la selección), el **Arco cubierto** (360° para una vuelta completa, menos
  para un abanico) y **Girar las copias con el círculo**. El original queda
  arriba, el centro del círculo está bajo la selección.
- **Pantalla completa** para trabajar con más comodidad.

## El croquis paramétrico

Para una pieza técnica (caja, soporte, plantilla), un **croquis** conserva los vínculos entre los trazos:
cambia una cota, y el resto sigue.

1. **Empezar un croquis**, de dos maneras:
   - el botón **Croquis** de la barra de la izquierda (o clic derecho › Añadir forma › **+ Croquis**) abre
     un croquis vacío, con la **Polilínea** lista. Este botón es un interruptor: queda pulsado mientras haya
     un croquis abierto, y un segundo clic lo cierra. Dibuje dentro con la Polilínea (**L**), el Rectángulo
     (**R**), el Polígono (**P**) o el Círculo (**C**): cada forma dibujada se une al croquis en lugar de
     convertirse en un objeto separado. Un trazo que sale de un punto del croquis se engancha a él (el
     ajuste lo muestra), y un trazo casi horizontal o vertical (a menos de 3°) pasa a serlo. **Esc** vuelve
     a la elección, sin salir del croquis; una herramienta de curva (Bézier, elipse…) lo cierra. Un croquis
     que queda vacío desaparece;
   - o dibuje la pieza como de costumbre (rectas, rectángulos, polígonos, círculos), elíjala y después
     **Más › Trazado** › **Hacer paramétrico (croquis)**. Las rectas horizontales y verticales siguen
     siéndolo, y los extremos que se tocan se convierten en un solo punto. Un trazado curvo queda aparte.
2. El croquis se abre (más tarde: doble clic en él). Un clic elige un punto, un trazo o un círculo,
   **Mayús + clic** añade otros. Arrastrar un punto o un trazo lo mueve: el croquis se recalcula conservando
   sus restricciones.
3. Ponga las **restricciones** sobre la elección, con el clic derecho o con **Mayús** y una letra (las
   letras solas siguen siendo las de las herramientas de dibujo): **Mayús + H** horizontal, **Mayús + V**
   vertical, **Mayús + P** paralelo, **Mayús + L** perpendicular, **Mayús + E** misma longitud (o mismo
   diámetro), **Mayús + M** en el centro de un trazo (un punto, o el centro de un círculo, y un trazo),
   **Mayús + F** fijar un punto. **Supr** quita las restricciones de la elección. Una restricción que
   contradice a las demás se rechaza.
4. **D** coloca una **cota**: un trazo (longitud), dos puntos (distancia) o un círculo (diámetro). Escriba un
   número o una expresión de los parámetros, como `largeur` o `2 * epaisseur + 0,1`. Un doble clic en una
   cota la cambia.
5. Clic derecho › **Parámetros…**: un parámetro por línea, por ejemplo `epaisseur = 3`. Cambie a
   `epaisseur = 5`: todos los croquis que lo usan se recalculan. Los parámetros se guardan con el proyecto.

**Colores**: lo que todavía puede moverse está en **azul**; lo que las restricciones sujetan por completo
toma el color del dibujo. La barra inferior indica cuántos **grados de libertad** quedan. Fije un punto para
anclar el croquis en la mesa. **Esc** o **Intro** salen del croquis.

El croquis se graba y se corta como los demás objetos, en su capa. El recuadro de transformación lo mueve, lo
gira y lo escala (las cotas siguen la escala).

## El orden de corte

La casilla **Orden de corte seguro** (*Archivo › Ajustes › Configuración GRBL*) hace que el programa grabe
antes de cortar, y corte el interior de una pieza antes que su contorno. Si no, una pieza ya suelta puede
moverse o caer, y el resto del trabajo quedaría desplazado. Déjela marcada.

Por defecto, toda la plancha se graba antes del primer corte: si el grabado se detiene, ninguna pieza está
terminada. La casilla **Grabar y cortar pieza por pieza** (misma página, o la ventana *Duplicar en serie*)
graba y después corta cada pieza antes de pasar a la siguiente, de abajo arriba: una interrupción solo
pierde la pieza en curso. Una pieza es un contorno cortado, con todo lo que contiene (agujeros, grabados,
texto); lo que no está en ninguna pieza va al final. Esta elección se guarda en el proyecto.

**Seguir la lista de objetos.** La casilla **Grabar en el orden de la lista**, bajo la lista **Objetos**, hace que
el trabajo siga esta lista de arriba abajo: cada objeto se termina antes del siguiente, sea cual sea su capa.
Cambie el orden con las flechas bajo la lista y genere de nuevo el G-Code. La vista láser muestra el orden de los
contornos.

- Un grupo cuenta como un solo objeto: su contenido conserva el orden habitual (grabado y después corte).
- Ponga los cortes al final de la lista. Si un cambio pone un corte antes que un grabado, el programa pide
  confirmación; **No** devuelve el objeto a su sitio. Una pieza cortada antes que su contenido también se avisa al
  iniciar: puede haberse movido.
- Muchos objetos grabados uno a uno tardan más que la capa entera barrida de una vez.

Esta elección se guarda en el proyecto. Sustituye a **pieza por pieza**: marcar una desmarca la otra. Los bordes
comunes no se fusionan entonces.

## Algunos casos de uso

**Un llavero de madera con un nombre**
El contorno y el agujero de la anilla en la capa **Corte**, el nombre en la capa **Grabado**. El grabado se
hace primero y después se recorta la pieza.

**Un posavasos con un logotipo**
Un círculo en **Corte**. El logotipo importado, desagrupado: sus superficies llenas en **Grabado**, su
contorno fino en **Marcado**, para subrayar el dibujo sin profundizar.

**Una caja para montar**
El generador de cajas coloca las caras en **Corte** y los números de montaje en **Grabado**. Una vez que
domine la caja, desactive el grabado de los números.

**Una serie de nombres**
Prepare un ejemplar (contorno en **Corte**, nombre en **Grabado**) y después **Duplicar en serie** con la
lista de nombres: un objeto por nombre, dispuesto en la plancha.

**Marcar sin cortar**
Para comprobar una posición antes de cortar un material caro, ponga temporalmente el contorno en
**Marcado**: el láser traza una línea ligera en lugar de atravesar.

## Referencia de comandos

Todos los comandos del editor, con el lugar donde encontrarlos y su atajo. Un comando atenuado en la búsqueda **F3** dice por qué no es posible en ese momento (nada elegido, hacen falta dos objetos…).

**Herramientas de la barra izquierda**

| Herramienta | Tecla |
| --- | --- |
| Selección | **V** |
| Nodos | **N** |
| Polilínea | **L** |
| Curva de Bézier | **B** |
| Rectángulo | **R** |
| Polígono | **P** |
| Círculo | **C** |
| Elipse | **E** |
| Medir | **M** |
| Modificar | **K** |
| Tijeras | **S** |
| + Texto | **T** |
| Croquis | |

| Comando | Dónde encontrarlo | Atajo |
| --- | --- | --- |
| Recortar la imagen | barra de edición (imagen elegida) |  |
| Girar la imagen 90° a la izquierda | barra de edición (imagen elegida) |  |
| Girar la imagen 90° a la derecha | barra de edición (imagen elegida) |  |
| Espejo horizontal | barra de edición (imagen elegida) |  |
| Espejo vertical | barra de edición (imagen elegida) |  |
| Restablecer ajustes de imagen | barra de edición (imagen elegida) |  |
| Algoritmo de tramado | barra de edición (imagen elegida) |  |
| Eliminar | barra de edición | **Supr** |
| Generadores | barra de edición |  |
| Deshacer | barra de edición | **Ctrl+Z** |
| Rehacer | barra de edición | **Ctrl+Y** |
| Editar selección | barra de edición |  |
| Girar 90° | barra de edición | **Mayús+R** |
| Duplicar | barra de edición | **Ctrl+D** |
| Convertir en trazado | barra de edición | **Ctrl+Mayús+C** |
| Unión | barra de edición › Combinar | **Alt++** |
| Diferencia | barra de edición › Combinar | **Alt+-** |
| Intersección | barra de edición › Combinar | **Alt+\*** |
| Exclusión | barra de edición › Combinar | **Alt+^** |
| Dividir | barra de edición › Combinar | **Alt+/** |
| Duplicar en serie… | barra de edición › Disponer |  |
| Matriz circular… | barra de edición › Disponer |  |
| Anidado automático | barra de edición › Disponer |  |
| Plantilla de colocación… | barra de edición › Disponer |  |
| Unión | barra de edición › Mayús + clic (grupo editable) |  |
| Diferencia | barra de edición › Mayús + clic (grupo editable) |  |
| Intersección | barra de edición › Mayús + clic (grupo editable) |  |
| Exclusión | barra de edición › Mayús + clic (grupo editable) |  |
| Cortar alrededor… | barra de edición › Más |  |
| Cortar con la línea | barra de edición › Más |  |
| Aplanar en trazado | barra de edición › Más |  |
| Cerrar la forma | barra de edición › Más |  |
| Bloquear | barra de edición › Más |  |
| Línea de construcción (nunca grabada) | barra de edición › Más | **X** |
| Resincronizar el texto con su objeto | barra de edición › Más |  |
| Perforar con el objeto de arriba | barra de edición › Más › Combinar |  |
| Redimensionar… | barra de edición › Más › Transformar |  |
| Transformar… | barra de edición › Más › Transformar | **Ctrl+Mayús+M** |
| Escalar según la medida… | barra de edición › Más › Transformar |  |
| Voltear horizontalmente | barra de edición › Más › Transformar | **Mayús+H** |
| Voltear verticalmente | barra de edición › Más › Transformar | **Mayús+V** |
| Soldar las partes superpuestas | barra de edición › Más › Trazado |  |
| Puentes de plantilla… | barra de edición › Más › Trazado |  |
| Círculos concéntricos… | barra de edición › Más › Trazado |  |
| Añadir muescas… | barra de edición › Más › Trazado |  |
| Hacer paramétrico (croquis) | barra de edición › Más › Trazado |  |
| Simplificar | barra de edición › Más › Trazado | **Ctrl+L** |
| Suavizar | barra de edición › Más › Trazado |  |
| Invertir el sentido | barra de edición › Más › Trazado |  |
| Cerrar huecos… | barra de edición › Más › Trazado |  |
| Contorno del trazo… | barra de edición › Más › Trazado |  |
| Agrandar el contorno | barra de edición › Más › Trazado | **Ctrl+)** |
| Encoger el contorno | barra de edición › Más › Trazado | **Ctrl+(** |
| Explotar en segmentos | barra de edición › Trazados y textos |  |
| Desplazar contorno… | barra de edición › Trazados y textos |  |
| Editar nodos | barra de edición › Trazados y textos | **N** |
| Curvar el texto sobre el trazado | barra de edición › Trazados y textos |  |
| Texto de medalla (arriba + abajo)… | barra de edición › Trazados y textos |  |
| Alejar | encima del dibujo | **Ctrl+-** |
| Acercar | encima del dibujo | **Ctrl++** |
| Encuadrar todas las piezas | encima del dibujo | **4** |
| Alinear a la izquierda | Alineación / distribución | **Ctrl+Alt+←** |
| Centrar horizontalmente | Alineación / distribución |  |
| Alinear a la derecha | Alineación / distribución | **Ctrl+Alt+→** |
| Alinear arriba | Alineación / distribución | **Ctrl+Alt+↑** |
| Centrar verticalmente | Alineación / distribución |  |
| Alinear abajo | Alineación / distribución | **Ctrl+Alt+↓** |
| Distribuir horizontalmente | Alineación / distribución |  |
| Distribuir verticalmente | Alineación / distribución |  |
| Alinear con toda la selección | Alineación / distribución |  |
| Alinear con el primer objeto elegido | Alineación / distribución |  |
| Alinear con la mesa | Alineación / distribución |  |
| Distribuir horizontalmente con una separación… | Alineación / distribución |  |
| Distribuir verticalmente con una separación… | Alineación / distribución |  |
| Nodo agudo | barra de nodos |  |
| Nodo suave | barra de nodos |  |
| Nodo simétrico | barra de nodos |  |
| Suavizado automático | barra de nodos |  |
| Segmentos a rectas | barra de nodos |  |
| Segmentos a curvas | barra de nodos |  |
| Punto de inicio | barra de nodos |  |
| Agrupar | clic derecho | **Ctrl+G** |
| Desagrupar | clic derecho | **Ctrl+Mayús+G** |
| Desbloquear todo | clic derecho |  |
| Editar el croquis | clic derecho |  |
| Ver toda la cama | clic derecho | **Ctrl+0** |
| Eliminar todo | clic derecho |  |
| + Croquis | clic derecho › Añadir forma |  |
| En el centro | clic derecho › Fusionar los dos nodos (en edición de nodos) |  |
| En el primero seleccionado | clic derecho › Fusionar los dos nodos (en edición de nodos) |  |
| En el último seleccionado | clic derecho › Fusionar los dos nodos (en edición de nodos) |  |
| Traer al frente | clic derecho › Orden | **Inicio** |
| Subir un nivel | clic derecho › Orden | **RePág** |
| Bajar un nivel | clic derecho › Orden | **AvPág** |
| Enviar al fondo | clic derecho › Orden | **Fin** |
| Misma capa | clic derecho › Seleccionar |  |
| Mismo tipo | clic derecho › Seleccionar |  |
| Mismo tamaño | clic derecho › Seleccionar |  |
| Invertir la selección | clic derecho › Seleccionar | **Ctrl+I** |
| Trazados abiertos | clic derecho › Seleccionar |  |
| Salir de edición de nodos | clic derecho (en edición de nodos) |  |
| Eliminar segmento (abre el trazado) | clic derecho (en edición de nodos) | **Supr** |
| Disolver segmento (quita sus dos nodos) | clic derecho (en edición de nodos) | **Ctrl+X** |
| Dividir segmento… (rueda: número de nodos, Intro: confirmar) | clic derecho (en edición de nodos) | **Ctrl+R** |
| Eliminar nodo (abre el trazado) | clic derecho (en edición de nodos) | **X** |
| Disolver nodo (conserva la forma) | clic derecho (en edición de nodos) | **Ctrl+X** |
| Unir los dos extremos | clic derecho (en edición de nodos) | **F** |
| Separar en un objeto nuevo | clic derecho (en edición de nodos) | **P** |
| Horizontal | clic derecho (en un croquis) | **Mayús+H** |
| Vertical | clic derecho (en un croquis) | **Mayús+V** |
| Paralelos | clic derecho (en un croquis) | **Mayús+P** |
| Perpendiculares | clic derecho (en un croquis) | **Mayús+L** |
| Misma longitud (o mismo diámetro) | clic derecho (en un croquis) | **Mayús+E** |
| En el centro del trazo | clic derecho (en un croquis) | **Mayús+M** |
| Fijar el punto | clic derecho (en un croquis) | **Mayús+F** |
| Acotar… | clic derecho (en un croquis) | **D** |
| Quitar las restricciones de la selección | clic derecho (en un croquis) | **Supr** |
| Parámetros… | clic derecho (en un croquis) |  |
| Salir del croquis | clic derecho (en un croquis) |  |
| Copiar | teclado | **Ctrl+C** |
| Cortar (al portapapeles) | teclado | **Ctrl+X** |
| Pegar | teclado | **Ctrl+V** |
| Pegar en el sitio | teclado | **Ctrl+Mayús+V** |
| Seleccionar el objeto siguiente | teclado |  |
| Seleccionar el objeto anterior | teclado |  |
| Centrar en horizontal y vertical | teclado | **Ctrl+Alt+C** |
| Girar 15° a la izquierda | teclado | **[** |
| Girar 15° a la derecha | teclado | **]** |
