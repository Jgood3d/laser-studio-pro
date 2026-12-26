# Guirnalda / Nombre

[‹ Volver a las herramientas](outils.md)

**Herramientas › Guirnalda / Nombre…** Dos usos, un solo ajuste del texto. El tipo se elige con los dos
botones de arriba de la página: **Guirnalda para colgar** o **Nombre para apoyar**. Los ajustes están
ordenados en secciones que se pliegan (Texto, Colgado o Base, Letras, Dibujo dentro de las letras, Capas);
una sección plegada resume sus ajustes en su título («Letras · separación 4 mm · piezas unidas»), y la
página se vuelve a abrir como la dejó. Solo se muestran los ajustes útiles para la elección actual.

## Texto { #texte }

Una línea por fila («Feliz» y después «Navidad»), 6 líneas y 80 caracteres como máximo. La **Altura de las
letras** es la de las mayúsculas (la «H»), de 10 a 300 mm.

**Fuente**: «Cursiva» queda en gris cuando la fuente no tiene estilo cursivo. Un carácter ausente de la
fuente (un emoji) se señala y después se omite; una fuente que no da ningún contorno se llama «ilegible».
Una letra manuscrita fina en tamaño pequeño (Dancing Script a 20 mm) activa la alerta «Letras finas»: las
partes de menos de 1,2 mm pueden romperse; agrande las letras, marque Negrita o engrose el contorno.

## Tamaño y mesa { #taille-et-plateau }

Bajo la vista previa, una línea da el tamaño del conjunto, el número de piezas y si el conjunto **cabe en la
mesa** de su grabador. Si es más grande, la mesa aparece con línea de puntos en la vista previa y una
alerta, bajo el texto, lo indica: un botón **Cortar después de «Feliz»** divide la línea en medio de la
línea más larga. La importación sigue permitida: si sobresale de la hoja de material (la del anidado, si no
la mesa), las piezas colocadas quedan seleccionadas y la notificación propone el **Anidado automático**
para repartirlas.

## Guirnalda para colgar { #guirlande-à-suspendre }

Cada letra se convierte en una pieza. En la sección **Colgado**, los **Agujeros**:

- **Oreja**: una oreja encima de la letra, para colgarla de un cordel. El cordel aparece con línea de puntos
  en la vista previa, sin cortarse. Una letra estrecha (i, l, j) solo tiene una oreja, en el centro; cuando
  una oreja sobresale de su letra, la separación entre letras se cuenta desde la oreja: dos piezas nunca se
  tocan.
- **En la letra**: un agujero perforado en la letra, para unir las letras entre sí. Siempre conserva al
  menos 1,6 mm de material alrededor: si la letra es demasiado fina (a menudo por debajo de 30 mm de alto),
  no tiene agujero y una alerta lo indica, con el botón **Usar orejas**.
- **Ninguno**: letras sin agujeros.

**Por letra**: 1 agujero (en el centro) o 2 (uno a cada lado).

## Nombre para apoyar { #prénom-à-poser }

Una palabra en una sola pieza (**Piezas: Una palabra**) o una pieza por letra, sobre una **Base**, elegida
con un botón; una frase bajo los botones dice lo que hace cada una:

- **Pies**: una base bajo la palabra tiene muescas del ancho del contrachapado (grosor + holgura); cada pie,
  cortado en el mismo contrachapado, encaja en ella. Con dos pies por pieza, el nombre se sostiene en ambos
  sentidos.
- **Base plana**: una base plana con ranura recibe espigas. Desmarque **Barra bajo las letras** para que la
  espiga salga directamente de la parte inferior de cada letra (letras separadas, una espiga donde la letra
  tiene material).
- **Muesca**: sin barra, cada letra es una pieza con una muesca (dos para una letra con dos patas) en su
  parte inferior, donde encaja un pie en cruz.
- **Ninguna**: las letras solas.

El grosor del contrachapado está bajo los botones; la altura de la base, la profundidad de las muescas, el
tamaño de los pies y de la base plana están en la subsección plegada **Base y pies**. Los pies se disponen
bajo el texto.

## Letras { #lettres }

Separación entre las letras (al menos 1 mm para una guirnalda, con piezas separadas), entre las líneas,
contorno engrosado alrededor de las letras.

**Unir las partes sueltas**: los puntos y los acentos (i, ë), y para un nombre para apoyar el guion, el
apóstrofo o las barras de un «=», se unen al resto de la pieza con un puente, lo más corto posible, para no
caerse al cortar. Los puentes añadidos salen en verde en la vista previa. Entre dos letras («Juan-Pablo»),
el puente se ve: desmarque la casilla para quitarlo, y pegue la parte a mano.

## Dibujo dentro de las letras { #dessin-dans-les-lettres }

Estrellas, puntos, corazones, copos de nieve, su archivo SVG o una imagen (trazada como en los llaveros),
uno por letra o en trama, grabado o recortado (calado). Un dibujo que no cabe entero en una letra se omite.
En trama y recortados, dos dibujos quedan separados al menos 1,6 mm, para que la pared entre ellos aguante
el corte.

Con una imagen o un SVG, la disposición **Cubre la letra** llena la letra (o toda la línea): ajuste la
ampliación (10 a 1000 %) y el desplazamiento; lo que sobresale del borde de la letra se recorta. Se graba:
en **vectorial** (contornos) o en **raster** (escala de grises): la imagen se coloca entonces en el lienzo,
vinculada a su pieza, donde se ajusta el **tramado** (preajuste de imagen, algoritmo) como para cualquier
imagen, y el corte se coloca justo encima.

## Vista previa { #aperçu }

La vista previa tiene una pestaña **Plano** y una pestaña **3D**. El plano hace zoom (rueda, botones o
Ctrl++ / Ctrl+-), se mueve arrastrando y se vuelve a encuadrar con un doble clic; la imagen raster aparece
tenue sobre las letras. Se calcula en segundo plano: la página no se congela mientras escribe, y
«Calculando…» aparece abajo si el cálculo tarda. La ventana de los generadores pasa a **pantalla completa**
con el botón o F11.

Un ajuste imposible (texto vacío, agujero demasiado grande…) aparece en rojo abajo de la ventana, e
**Importar** queda en gris hasta que se corrija. **Importar** indica cuántas piezas se colocarán.
**Restablecer**, abajo de la ventana, vuelve a poner los ajustes por defecto; el texto, la fuente, los
archivos del dibujo y las capas se mantienen.

## Fuentes y licencias { #polices-et-licences }

Las fuentes que acompañan a Laser Studio Pro (Rubik, Dancing Script) tienen licencia SIL OFL 1.1: puede
grabar y cortar lo que haga con ellas, incluso para venderlo. Una fuente de su sistema, su archivo SVG o su
imagen dependen de su propia licencia. Los motivos (estrellas, corazones, puntos, copos de nieve) los dibuja
el programa.
