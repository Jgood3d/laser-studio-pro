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
- [Stencil Studio](outil-stencil.md): una foto o un dibujo se convierte en una placa para recortar;
- [Código QR](outil-code-qr.md): enlace, texto o Wi-Fi para grabar.

### La ventana de los generadores

Comparten una ventana. A la izquierda, la lista de herramientas en dos grupos: **Plantillas** (la
biblioteca) y **Crear** (los generadores), cada uno con una línea que lo describe. Cuando la ventana es
estrecha (menos de 1400 píxeles de ancho, en la pantalla de un portátil por ejemplo), la lista solo conserva
los iconos, para dejar sitio a los ajustes: pase el ratón por encima de un icono para leer el nombre de la
herramienta.

La pequeña flecha **«** arriba de la lista, o **Ctrl+B**, la pliega para dar todo el ancho a la herramienta; la
flecha **»** (o Ctrl+B) la vuelve a abrir. Esta elección se conserva para las próximas veces. Con la lista
plegada, **Ctrl+Av Pág** y **Ctrl+Re Pág** pasan de una herramienta a otra.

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

Reproduce la selección en varios ejemplares, en cuadrícula o anidados automáticamente, cada uno con su
propio texto (lista de nombres, archivo CSV, número): véase [Grabar una serie](serie-et-csv.md).

### Anidado automático

El **Anidado automático** (menú **Disponer** de la barra de edición, arriba del lienzo del editor vectorial)
coloca las piezas lo más juntas posible en la plancha, para ahorrar material. Tiene en cuenta la forma real
de las piezas: una pieza pequeña puede meterse en el hueco de una grande. Los contornos que están dentro de
una pieza (agujeros, detalles grabados) se quedan con ella y giran con ella. Las piezas se colocan de la más
grande a la más pequeña, abajo a la izquierda primero; **Ctrl+Z** deshace la operación.

Los ajustes de la ventana:

- **Piezas a colocar**: **La selección** o **Todos los objetos** (de las capas activas);
- **Ancho de la hoja**, **Alto de la hoja** y su **esquina inferior izquierda** (X, Y): la hoja que se
  llena, que puede ser solo una parte de la mesa;
- **Separación entre piezas** (2 mm al principio) y **Margen en el borde de la hoja** (3 mm);
- **Rotaciones permitidas**: ninguna, 0° y 90°, cuartos de vuelta, o cada 45° (más posibilidades de
  colocar las piezas, pero más lento);
- **Precisión de la cuadrícula**: rápida (2 mm), normal (1 mm) o precisa (0,5 mm, más lenta); más fina,
  aprieta más las piezas;
- **Colocar las piezas pequeñas en los huecos de las letras (O, D, A…)**: el hueco de una pieza cortada
  recibe las piezas más pequeñas que caben en él, antes que la hoja. Solo cuentan los contornos de corte;
  **Hueco mínimo** deja libre un hueco demasiado estrecho (el agujero de un llavero);
- **Piezas contiguas: colocarlas borde con borde (aristas comunes)**: tras colocarlas, cada pieza se
  empuja contra sus vecinas; dos piezas de bordes rectos comparten entonces una arista, cortada una sola
  vez si **Cortar una sola vez las aristas comunes** está marcado (*Archivo › Ajustes › Configuración
  GRBL*). **Separación de piezas contiguas**: 0 mm sin compensación del kerf, si no el ancho del kerf,
  para que cada pieza conserve sus medidas.

### Plantilla de colocación

Corta una placa con un hueco por objeto, para grabar objetos ya fabricados siempre en el mismo sitio:
véase [Plantilla de colocación](gabarit.md).

### Texto sobre un objeto

Elija un texto y una forma, y después **Trazados y textos › Curvar el texto sobre el trazado** (o F3): el
texto sigue el contorno de la forma. Texto sobre un círculo y texto de medalla: véase
[Texto sobre un contorno](texte-sur-un-contour.md).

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

### Láser de enfoque

**Herramientas › Encender el láser para enfocar** enciende el láser a baja potencia (3 % por defecto), donde está
el cabezal, para ajustar su altura hasta obtener el punto más fino. Un segundo clic lo apaga. También se apaga
solo a los 30 segundos, antes de cualquier desplazamiento pedido en la aplicación, y al desconectarse o cerrar la
aplicación.

La potencia se ajusta en **Archivo › Ajustes… › Configuración GRBL**, **Potencia del enfoque**, y no puede superar
el 5 %.

!!! danger "Un láser sigue siendo peligroso a unos pocos %"
    Puede dañar los ojos de forma irreversible, directamente o por reflejo, y un punto inmóvil puede quemar o
    inflamar el material. Lleve gafas adecuadas a su láser, quédese junto a la máquina y elija la potencia más
    baja que sea suficiente. Si el ordenador se bloquea o el cable se desconecta, la aplicación ya no puede apagar
    el láser: corte la alimentación del grabador.

### Matriz de prueba

**Herramientas › Matriz de prueba** graba una cuadrícula de cuadrados, cada uno con una potencia y una
velocidad distintas. En un retal de su material, muestra de un vistazo el ajuste correcto, que después
copia en su perfil de material. La prueba también puede hacerse a partir de una imagen: un archivo elegido,
o la imagen seleccionada en el lienzo (o la única del lienzo), con sus ajustes.

**Más pruebas en línea (MGL)…** abre en el navegador el [multigenerador de Kpc29Laser](https://kpc29laser.fr/MGL/MGL.html),
un sitio independiente: corte, kerf, profundidad, cuadrícula de colocación. Elija **LaserGRBL**, descargue el
archivo `.nc` y ábralo con **Archivo › Importar G-Code existente**. Sus potencias van de 0 a 1000: solo son
correctas si el S-Max de su máquina (`$30`) es 1000. Mire la vista previa antes de empezar.

**Más pruebas en línea (MGL) – versión beta…** abre la [próxima versión del mismo sitio](https://kpc29laser.fr/beta/mgl/index.html), aún en
pruebas: puede haber errores. Elija allí **Laser Studio Pro** como programa; el archivo `.nc` se abre de la misma
manera, con la misma precaución para el S-Max.

### Cámara

Una webcam sobre el área de trabajo muestra la plancha bajo el dibujo del editor vectorial, para colocar
el trabajo exactamente sobre la pieza: véase [La cámara](camera.md).

### Historial de grabados

**Archivo › Historial de grabados…** enumera cada trabajo enviado al grabador, del más reciente al más
antiguo: fecha, resultado (terminado, detenido, error GRBL), **duración real**, **duración estimada** y la
**diferencia** entre ellas, distancia grabada, número de líneas y máquina. La parte inferior de la ventana da
el tiempo total de grabado.

**Exportar (CSV)…** abre el historial en una hoja de cálculo, con además la velocidad y la potencia máximas,
el tamaño total y los ajustes de la máquina. El historial se queda en el ordenador (archivo
`historique-gravures.jsonl` en la carpeta de datos); **Vaciar el historial** lo borra.

### Macros

Una macro envía algunas líneas de G-code con un clic, desde el marco **Trabajos** del panel del
grabador: véase [Macros](macros.md).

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

Cada grabado tiene su propia pestaña, y el panel **Grabadora** queda libre enseguida para lanzar el
siguiente en otro grabador: véase [Varios grabadores en paralelo](graveuses-en-parallele.md).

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
