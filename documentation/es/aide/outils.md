# Las herramientas

Laser Studio Pro reúne herramientas para dar rienda suelta a su creatividad: elige algunos ajustes, la
herramienta dibuja la pieza y la envía al editor vectorial, con el corte y el grabado ya repartidos en sus
capas. Después puede retocarla como cualquier dibujo.

La mayoría de las herramientas están en el menú **Herramientas**. Las herramientas de disposición se abren
desde el editor vectorial.

## Crear una pieza

La biblioteca de modelos y los generadores tienen cada uno su página:

- [Biblioteca de modelos](outil-bibliotheque.md): modelos listos para grabar;
- [Caja](outil-boite.md): caja con uniones de dedos a medida;
- [Puzzle](outil-puzzle.md): para cortar, sobre una foto;
- [Bola de Navidad](outil-boule-de-noel.md): bola con nombre y motivos;
- [Llavero](outil-porte-cles.md): nombre o imagen, en serie;
- [Posavasos](outil-dessous-de-verre.md): redondo o cuadrado, texto o imagen;
- [Guirnalda / Nombre](outil-guirlande.md): letras para colgar o para apoyar;
- [Stencil Studio](outil-stencil.md): una foto o un dibujo se convierte en una placa para recortar.

### La ventana de los generadores

Comparten una ventana. A la izquierda, la lista de herramientas en dos grupos: **Plantillas** (la
biblioteca) y **Crear** (los generadores), cada uno con una línea que lo describe. Cuando la ventana es
estrecha (menos de 1400 píxeles de ancho, en la pantalla de un portátil por ejemplo), la lista solo conserva
los iconos, para dejar sitio a los ajustes: pase el ratón por encima de un icono para leer el nombre de la
herramienta.

Arriba, el nombre y la descripción de la herramienta mostrada; a la derecha, el botón **?** (o F1) abre su
página de ayuda en el navegador, y el botón de pantalla completa (o F11) agranda la ventana. En el centro,
los ajustes y la vista previa de la herramienta. Abajo, los mismos botones para todas las herramientas:

- **Restablecer**, a la izquierda, devuelve los ajustes de la herramienta mostrada a sus valores de partida
  (su información emergente dice lo que se conserva); está en gris para la biblioteca, que no tiene
  ajustes;
- en el centro, el estado de la vista previa («Vista previa actualizada», «Calculando la vista previa…») o,
  en rojo, lo que impide fabricar la pieza: **Importar** queda entonces en gris hasta que se corrija;
- **Cancelar** e **Importar**, a la derecha. **Importar** añade la pieza (o el modelo) mostrada; a veces dice
  lo que va a hacer («Colocar 10 llaveros»).

El menú **Herramientas** abre la ventana en la herramienta elegida; el botón **Generadores**, al principio
de la barra de edición del editor vectorial, en la última usada. Con el teclado, las flechas cambian de
herramienta en la lista, **Ctrl+AvPág** y **Ctrl+RePág** pasan a la herramienta siguiente o anterior desde
cualquier sitio, y Tab va de la lista a los ajustes y después a los botones de abajo.

No se pierde nada de lo que ajusta: los ajustes de cada herramienta se conservan aunque cierre la ventana
con **Cancelar**, Esc o la cruz, y de un arranque de Laser Studio Pro al siguiente. La ventana se vuelve a
abrir en la última herramienta mostrada, con el tamaño y en el lugar donde la dejó (en una pantalla
conectada si la suya ya no lo está). La capa de corte y la capa de grabado elegidas en una herramienta las
usan las demás; si no, cada herramienta propone la primera capa del modo adecuado.

## Disposición

Estas herramientas actúan sobre los objetos del editor vectorial: barra de edición arriba del lienzo (y su
menú **Más**), o la búsqueda **F3**.

### Duplicar en serie

Reproduce la selección en varios ejemplares, dispuestos en cuadrícula o anidados automáticamente. Cada copia
puede recibir su propio texto: introduzca una lista de nombres, uno por línea, y obtendrá un llavero por
nombre. Sin lista, un texto que contiene `{n}` se numera: «N.º {n}» da «N.º 1», «N.º 2»… (`{n:03}`: 001,
002…).

La casilla **Grabar y cortar pieza por pieza** hace que cada copia se grabe y después se corte antes de pasar
a la siguiente (véase *El orden de corte* en
[Cómo grabar o cortar con una imagen vectorial](graver-decouper-vectoriel.md)).

### Anidado automático

El **Anidado automático** (menú **Disponer** de la barra de edición, arriba del lienzo del editor vectorial)
coloca las piezas lo más juntas posible en la plancha, para ahorrar material. Tiene en cuenta la forma real
de las piezas: una pieza pequeña puede meterse en el hueco de una grande. Ajuste el tamaño de la plancha, la
separación entre piezas y las rotaciones permitidas.

### Plantilla de colocación

Corta una plancha con un alojamiento por objeto, con su forma y su tamaño, con un poco de holgura. Coloque en
ella sus llaveros, bolígrafos o abrebotellas: siempre se grabarán en el mismo sitio. Los alojamientos se
disponen como las copias de *Duplicar en serie*, para que cada grabado caiga justo sobre su alojamiento.

### Texto sobre un objeto

Elija un texto y una forma, y después **Más › Curvar el texto sobre el trazado** (o F3) hace que el texto
siga el contorno de la forma, un círculo por ejemplo.

## Preparar las imágenes

### Vectorización de imagen

La pestaña **Vectorización de imagen** convierte una imagen (logotipo, dibujo de líneas) en dibujo
vectorial, en blanco y negro o en color, y después la envía al editor. Véase
[Las imágenes vectoriales](images-vectorielles.md) y
[La vectorización de imagen](../reference/vectorisation.md).

### Comparar los algoritmos de tramado

En la barra de una imagen del lienzo, el botón **Algoritmo de tramado** muestra una miniatura de su imagen
para cada algoritmo de tramado, con sus ajustes actuales. Haga clic en la miniatura que le guste para elegir
ese algoritmo.

### Separación de color / vidrio

La pestaña **Separación de color / vidrio** prepara una imagen en color sobre vidrio: la parte oscura se
graba en el vidrio, el color se imprime en una película transparente pegada detrás. La parte que se graba
llega al lienzo de *Preparar* como imagen, con los ajustes del vidrio (fondo negro, negativo, espejo), que
se pueden cambiar como los de cualquier imagen. Una simulación muestra el resultado retroiluminado, y una
cuadrícula de prueba ayuda a ajustar la ganancia de punto. Véase
[Separación de color / vidrio](outil-separation.md).

## Ajustar la máquina

### Matriz de prueba

**Herramientas › Matriz de prueba** graba una cuadrícula de cuadrados, cada uno con una potencia y una
velocidad distintas. En un retal de su material, muestra de un vistazo el ajuste correcto, que después
copia en su perfil de material. La prueba también puede hacerse a partir de una imagen: un archivo elegido,
o la imagen seleccionada en el lienzo (o la única del lienzo), con sus ajustes.

### Cámara

**Archivo › Ajustes › Cámara**: una cámara sobre la mesa muestra la plancha en el editor vectorial, para
colocar el dibujo exactamente sobre la pieza. Dos asistentes guían los ajustes: la calibración del objetivo
(con un tablero de ajedrez impreso) y después la alineación con la mesa (con marcas grabadas).

La cámara también puede estar conectada a un **Laser Studio Compagnon**: sus cámaras aparecen en la lista
(«Compagnon Taller / Webcam») y se usan como una webcam del ordenador, asistentes incluidos. Cada imagen es
una foto tomada por el Compagnon en el momento de la petición.

**Herramientas › Vista de cámara en directo…** abre la imagen de la cámara elegida en **Archivo › Ajustes ›
Cámara**, en una ventana aparte: puede dejarla abierta durante el grabado, ponerla en una segunda pantalla y
agrandarla. **Corregir la distorsión** aplica la calibración del objetivo (en gris mientras el objetivo no
esté calibrado). Abajo, el tamaño de la imagen y el número de imágenes por segundo (solo unas pocas con una
cámara del Compagnon). La cámara solo está encendida mientras la ventana está abierta.

La **alineación** usa 4 marcas (AprilTag de 40 mm) en las esquinas de la mesa, impresas en una hoja o
grabadas. Su orientación no importa. El pórtico puede ocultar algunas: haga 2 o 3 capturas, moviéndolo entre
ellas, y el asistente conserva todas las marcas que ha visto. Da el tamaño de una celda en píxeles (6 px o
más para una detección fiable). Indique también la **Altura de las etiquetas**: 0 si están impresas en una
hoja colocada sobre la mesa, el grosor del material si están grabadas en él. Las marcas impresas se quedan
en su sitio: no se repite la alineación para cada pieza.

**Fondo de cámara**: en el editor vectorial, el menú **Vista**, arriba a la derecha del lienzo: «Fondo de
cámara» muestra la imagen de la cámara bajo la cuadrícula, y «Actualizar la imagen de la cámara» la vuelve a
capturar (después de colocar o mover el material). Cada vez, el programa pide el **grosor del material**,
medido desde la mesa: la parte superior de una pieza gruesa se ve más alta que las marcas y parece
desplazada hacia los bordes de la imagen, y esta corrección la devuelve a su lugar real. Indique 0 si la
pieza está plana sobre la mesa.

Estas dos alturas también se ajustan en **Archivo › Ajustes › Cámara**: «Altura de las etiquetas»
(compartida con el asistente de alineación) y «Grosor del material» (recordado, y usado al actualizar la
imagen de la cámara).

### Historial de grabados

**Archivo › Historial de grabados…** enumera cada trabajo enviado al grabador, del más reciente al más
antiguo: fecha, resultado (terminado, detenido, error GRBL), **duración real**, **duración estimada** y la
**diferencia** entre ellas, distancia grabada, número de líneas y máquina. La parte inferior de la ventana da
el tiempo total de grabado.

**Exportar (CSV)…** abre el historial en una hoja de cálculo, con además la velocidad y la potencia máximas,
el tamaño total y los ajustes de la máquina. El historial se queda en el ordenador (archivo
`historique-gravures.jsonl` en la carpeta de datos); **Vaciar el historial** lo borra.

### Macros

Una macro envía algunas líneas de G-code con un clic: mover el cabezal 20 mm, volver al origen de la
máquina, encender un puntero a baja potencia… Sus botones aparecen bajo las acciones del trabajo (encuadre,
origen, repetir), junto a los movimientos manuales.

**Archivo › Ajustes…**, página *Macros*, o el botón a la derecha de las acciones del trabajo, abre el editor
(**Guardar** aplica la lista, **Descartar los cambios** vuelve a la lista guardada):

- **Añadir**, **Duplicar**, **Eliminar**, **Subir**, **Bajar**: la lista de macros, en el orden de los
  botones;
- **Nombre** (el texto del botón) e **Información** (texto emergente);
- **Pedir confirmación antes de enviar**;
- **Perfiles de máquina**: las máquinas donde aparece la macro. Ninguna casilla marcada: todas las máquinas;
- **G-Code**: una orden por línea. Los comentarios después de «;» se quitan.

Una macro solo se envía si el grabador está conectado, y nunca mientras se envía un trabajo. Si **enciende el
láser** (M3 o M4 con una potencia S superior a 0), se marca con un ⚠ y siempre se pide confirmación, con
**No** por defecto.

Las macros se guardan en el archivo `macros.yaml`, en la carpeta de datos de Laser Studio Pro.
**Exportar…** e **Importar…** permiten compartirlas. El archivo también se puede leer y editar a mano:

```yaml
macros:
  - name: Mover +20 X +10 Y
    tooltip: Mueve el cabezal, láser apagado
    gcode: |
      G91
      G0 X20 Y10
      G90
  - name: Puntero 1 %
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

> **Atención**: en G91 (movimientos relativos), acuérdese de volver a G90 al final de la macro, si no el
> siguiente trabajo arrancaría en el lugar equivocado.

## Laser Studio Compagnon { #laser-studio-compagnon }

El Compagnon es un pequeño ordenador (una Raspberry Pi, por ejemplo) conectado al grabador por USB: recibe
los grabados por la red y los ejecuta él mismo, incluso con este ordenador apagado. Se instala aparte
(paquete `laser-studio-compagnon`).

La página **Laser Studio Compagnon** de **Archivo › Ajustes** lo empareja con Laser Studio, de una vez por
todas:

1. Se enumeran los Compagnon encontrados en la red local; haga clic en el suyo, o introduzca su dirección
   (por ejemplo `192.168.1.20`, o `atelier.local:8443`) y después **Comprobar el certificado**.
2. En el Compagnon, ejecute `sudo laser-compagnon pair`. Muestra un código de 6 cifras y la **huella** de su
   certificado: compruebe que es la misma que en Laser Studio. Si difiere, no lo empareje: puede que otro
   aparato responda en su lugar.
3. Introduzca el código (válido 5 minutos) y después **Emparejar**.

El Compagnon se une a la lista de Compagnon emparejados; **Olvidar** lo quita. **Reiniciar…** y
**Apagar…** reinician o apagan el ordenador del Compagnon elegido en la lista, tras confirmación: para ello,
debe haberse emparejado con un código de administrador (`sudo laser-compagnon pair --admin`), y no debe
haber ningún grabado en curso. Un Compagnon apagado se vuelve a encender allí donde está. Laser Studio
comprueba su certificado en cada conexión: si cambia, la conexión se rechaza. Si cambia de dirección en la
red, se encuentra de nuevo sin volver a emparejarlo.

### Grabar con el Compagnon

Una vez emparejado, cada grabador conectado al Compagnon aparece en la lista de puertos del panel
**Grabadora**, como «Compagnon Taller / Phecda». Un Compagnon encendido después de Laser Studio, o un
grabador recién conectado a él, aparece ahí en menos de 30 segundos, o enseguida con el botón de
actualizar junto a la lista. **Conectar** se une a él como a un grabador USB: posición en directo,
movimientos, homing, desbloqueo, origen de trabajo, encuadre, pausa, reanudación y parada de emergencia
funcionan como de costumbre.

**Enviar al láser** envía el G-code al Compagnon (con la miniatura de la vista previa 2D y la duración
estimada), que lo graba él mismo: el avance se muestra en Laser Studio, pero puede cerrar la aplicación o
apagar este ordenador, y el grabado continúa. Cuando se vuelve a conectar al grabador mientras graba (desde
este ordenador u otro), Laser Studio encuentra de nuevo el grabado: su G-code aparece en la vista previa 2D,
con lo ya grabado, y el avance continúa como si se hubiera lanzado desde aquí (pausa, parada, fin del
grabado).

### Varios grabadores en paralelo

En un grabador de Compagnon, **Enviar al láser** abre una pestaña de seguimiento para este grabado, con el
nombre del grabador: vista previa 2D de su G-code con el cabezal y las líneas ya grabadas, avance, y sus
botones **Pausa** / **Reanudar**, **Detener** y **Parada de emergencia**. El panel **Grabadora** queda libre
de inmediato: prepare el siguiente trabajo, elija otro grabador (del mismo Compagnon o de otro) y láncelo;
cada grabado tiene su pestaña.

Un grabador cuya pestaña está abierta aparece en gris en la lista de puertos: cierre su pestaña (la cruz)
para volver a elegirlo. Cerrar la pestaña de un grabado sin terminar pide confirmación y no lo detiene:
continúa en el Compagnon. La **Parada de emergencia** del encabezado (F9) detiene todos los grabados en
curso; la de una pestaña solo detiene el suyo. Igualmente, la **Pausa** / **Reanudar** del encabezado se
aplica a todos, la de una pestaña solo al suyo. Un grabador ocupado por su pestaña no se puede volver a
conectar al panel.

**▶ Ejecutar cola (una tras otra)** (pestaña *Cola de trabajos* del panel inferior) envía toda la cola a
**una sola** pestaña de grabado, en el grabador del panel (USB o Compagnon): muestra el trabajo actual y su
lugar en la cola («Trabajo 2/5»), su estado y su avance. Cada trabajo que termina bien lanza el siguiente;
el primero que falla (parada, alarma, corte de luz) detiene la cola, y la pestaña muestra dónde. El grabador
queda ocupado, en gris en la lista de puertos, hasta el final de la cola. Una vez terminada, la cola se
vacía; si se detiene, se queda en la pestaña *Cola de trabajos*.

Un grabado USB detenido antes del final (parada, alarma, corte de luz) se reanuda desde su pestaña:
**Reanudar desde Grabar** cierra la pestaña, devuelve el grabador al panel inferior con su punto de parada y
abre **Grabar**, donde el bloque *Lanzamiento* lleva a **Desbloquear**, **Origen** y después **Reanudar el
trabajo** (F8). La reanudación arranca entonces en una nueva pestaña de grabado: su vista previa muestra
todo el trabajo con las líneas ya grabadas, y el historial de grabados anota «reanudado en la línea N». Una
reanudación solo se puede lanzar una vez. El panel inferior debe estar libre (desconecte antes otro
grabador), y tras un corte de luz hay que esperar a que el puerto se vuelva a abrir.

Un grabado de Compagnon **interrumpido** (parada de emergencia, corte de luz, error del grabador) se reanuda
de la misma manera: **Reanudar desde Grabar** cierra la pestaña, conecta el panel inferior a esa máquina y
abre **Grabar**. Un grabado cancelado no se puede reanudar. En general, conectar el panel a una máquina de
Compagnon cuyo último grabado se interrumpió propone reanudarlo: mismo bloque *Lanzamiento*, misma
confirmación, mismo F8. Es el Compagnon el que reanuda el grabado, y rechaza:

- una reanudación sin nuevo homing si la posición se ha perdido: haga **Origen** y después reanude. Solo una
  máquina cuyos ajustes dicen que no tiene homing ($22=0) reanuda sin él, con el aviso habitual; en caso de
  duda (ajustes ilegibles), el homing es obligatorio;
- una segunda reanudación del mismo grabado, aunque dos ordenadores hagan clic a la vez.

Solo se propone el último grabado de la máquina: si le siguió otro, la pieza probablemente ha cambiado; los
anteriores quedan en el historial de la pestaña **Compagnon**. Un Compagnon demasiado antiguo para hacer
estas comprobaciones se señala: Laser Studio exige entonces el homing por sí mismo, e invita a actualizar el
paquete del Compagnon.

Los grabados que ya están en curso en los Compagnon cuando arranca Laser Studio (lanzados antes de cerrarlo,
o desde otro ordenador) vuelven a abrir cada uno su pestaña, con su G-code descargado del Compagnon y lo ya
grabado. Igualmente, conectar el panel **Grabadora** a un grabador que está grabando abre la pestaña de su
grabado y libera el panel.

Un grabador USB también tiene su pestaña de seguimiento: el panel **Grabadora** le pasa el enlace serie ya
abierto (sin volver a abrirlo, así se conserva el homing) y queda libre para otro grabador. Este ordenador
envía él mismo las líneas: la pestaña no se cierra hasta que el grabado termina o se detiene, y salir de
Laser Studio lo detiene. Al cerrar la pestaña, el grabador vuelve al panel, todavía conectado; tras una
parada, **Reanudar** en el panel vuelve a empezar desde donde se detuvo el grabado.

### La pestaña Compagnon

La pestaña **Compagnon** del panel inferior muestra lo que hay en un Compagnon (elegido arriba;
**Actualizar** vuelve a leer su lista):

- los **archivos** que guarda, con su vista previa (la miniatura de la vista previa 2D, enviada con el
  archivo), su fecha, sus dimensiones (leídas del G-code), su número de líneas y su duración estimada. Elija
  un archivo y una máquina y después **Grabar**: tras confirmación (pieza en su sitio, nadie cerca del
  láser), el Compagnon lo graba directamente, sin volver a pasar por la preparación. **Cambiar nombre…** (o
  un doble clic en el archivo) cambia su nombre, **Eliminar** lo quita del Compagnon;
- **Enviar el G-code actual** deja ahí el G-code de la consola **sin grabarlo**: se une a la lista, con la
  duración estimada y una miniatura de la vista previa 2D, para grabarlo más tarde (desde esta pestaña, u
  otro ordenador). Laser Studio pide su nombre, y avisa antes si el G-code es anterior a un cambio de
  ajustes;
- el **historial** de sus grabados: fecha, máquina y resultado (terminado, cancelado, interrumpido). Para un
  grabado interrumpido (parada de emergencia, corte de luz), **Reanudar el grabado** vuelve a empezar donde
  se detuvo; si la posición se ha perdido, haga antes el homing (si no, el Compagnon lo rechaza). Un grabado
  solo se puede reanudar una vez.

### Consola, ajustes GRBL y macros

La **consola** del panel **Grabadora** y las **macros** también pasan por el Compagnon: cada línea se envía
al grabador, y su respuesta aparece en la consola. `$H` lanza el homing como el botón. La lectura de los
ajustes (`$$`) muestra los ajustes GRBL del grabador, y una línea como `$110=3000` los modifica (se vuelven
a leer de inmediato).

La consola, las macros y la escritura de ajustes exigen un ordenador emparejado como **administrador**
(código dado por `sudo laser-compagnon pair --admin`); si no, la consola lo indica. Los movimientos, el
encuadre (rectángulo o ajustado a las piezas), el homing y los grabados siguen permitidos para todos los
ordenadores emparejados. Durante un grabado, la consola se rechaza: la parada pasa por **Pausa** o **Parada
de emergencia**.

Si el grabador está **en pausa** al conectar (estado «Hold»), la consola lo indica: haga clic en
**Reanudar** (botón verde, F8). Sus ajustes se leen después (en pausa, GRBL se niega a darlos).

---

*La versión anterior de Stencil Studio (menú **Herramientas › Stencil Studio**), el taller de plantillas y efectos de luz, tiene su propia documentación aparte.*
