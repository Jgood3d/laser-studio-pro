# Llavero

[‹ Volver a las herramientas](outils.md)

**Herramientas › Generador de llaveros...** Un nombre recortado sobre una base que sigue la forma de las
letras, con una anilla a la izquierda, a la derecha o arriba. Ajuste la altura del texto (la de las
mayúsculas, la letra «H»), el espaciado entre letras y el borde. Con la casilla marcada, todo lo que el
borde no une (punto de una i, acento, letra o palabra demasiado separadas para un borde pequeño o espacios
grandes) se sujeta a la pieza con un puente, por el camino más corto: nada se cae al cortar. Con una
imagen, la misma casilla une los trozos sueltos. La anilla se acerca hasta morder la propia pieza (según el
valor de **Solapamiento**), aunque una letra inclinada o un islote alejen el borde del marco: nunca queda
flotando al lado.

Arriba de la ventana, la tabla enumera los llaveros que hay que hacer: una línea por nombre (o por imagen,
con la fuente **Imagen**) y, en la columna **Copias**, cuántos hacer. **Añadir** crea una línea (doble clic
o escriba para poner el nombre; con una imagen, elija uno o varios archivos), **Quitar** elimina las líneas
elegidas. **Pegar una lista** añade nombres copiados de otro sitio (hoja de cálculo, texto), uno por línea,
e **Importar un CSV…** los de una columna de un archivo CSV. Los ajustes de debajo (fuente, altura, borde,
modo, anilla…) se aplican a todas las líneas. Nombres e imágenes quedan en dos listas separadas: cambiar de
fuente no hace perder nada.

Con un solo llavero, la vista previa lo muestra solo. En cuanto hay varios, muestra toda la plancha, copias
incluidas, dispuesta como se colocará en la plancha de anidado (el tamaño de la mesa por defecto; una pieza
puede girarse un cuarto de vuelta para ahorrar sitio, nunca se pone del revés). Abajo de la ventana: el
número de llaveros y la plancha; el botón dice lo que hará, por ejemplo **Colocar 10 llaveros**. Una pieza
sin sitio en la plancha se señala en la vista previa. **Separación**, en la sección **Plancha**, ajusta el
espacio entre dos piezas. La vista **3D** muestra la placa de la línea elegida.

Los ajustes están ordenados en secciones: **Texto** (o **Imagen** y **Grabado** para una imagen),
**Placa**, **Anilla**, **Plancha** y **Capas**. Un clic en el título de una sección la pliega o la
despliega; la ventana lo recuerda en la siguiente apertura. Plancha y Capas están plegadas al principio. Los
ajustes que se regulan a ojo (altura, espaciado, borde, brillo, contraste, umbral, suavizado) tienen un
control deslizante junto a su campo, y los dos diámetros de la anilla están en la misma línea. El modo
(grabado, 2 capas, letras para pegar) y la posición de la anilla se eligen con un clic en botones uno al
lado de otro; la información emergente de cada modo lo explica. **N** y **C**, junto a la fuente: negrita
y cursiva.

Un valor que impide fabricar la pieza (agujero más grande que la anilla, imagen ilegible…) se rodea de rojo,
y su sección se despliega si estaba plegada. La vista previa conserva la última pieza válida, atenuada, bajo
el mensaje que explica el problema, repetido en rojo abajo de la ventana; **Importar** queda en gris y el
marco rojo desaparece en cuanto el valor vuelve a ser correcto.

Encima de la vista previa, puntos de color indican lo que muestra cada trazo (corte en rojo, grabado o
contorno en azul, letras recortadas en verde, según el modo). Las lupas, la rueda o Ctrl++ y Ctrl+- hacen
zoom; arrastre la vista previa para moverse, y el botón de encuadre (o un doble clic) vuelve a toda la
pieza. Bajo la vista previa: las dimensiones de la pieza (o de la plancha); abajo de la ventana: «Vista
previa actualizada».

La vista previa se calcula aparte: la ventana responde durante el cálculo, y «Calculando la vista previa…»
aparece abajo de la ventana si tarda. **Importar** (o **Colocar 10 llaveros**) toma la pieza o la plancha de
la vista previa, sin volver a calcularla.

**Restablecer**, abajo de la ventana, vuelve a poner los tamaños, el borde, la anilla, la forma, la
detección y el desplazamiento por defecto; el nombre, la imagen, la fuente y las capas se mantienen.
