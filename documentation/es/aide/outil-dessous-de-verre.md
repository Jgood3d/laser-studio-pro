# Posavasos

[‹ Volver a las herramientas](outils.md)

**Herramientas › Posavasos…** Un posavasos redondo o cuadrado, con un borde decorativo, un agujero para
colgar, y un texto y una imagen grabados. Se pueden disponer varios posavasos en serie en la plancha. La
vista previa tiene una pestaña **Plano**, una pestaña **3D** y una pestaña **Serie**.

Los ajustes están ordenados en secciones, las de esta página. Las elecciones (forma, borde, agujero,
contenido, grabado de imagen) se hacen con un clic en botones; los valores que se regulan a ojo (tamaño,
profundidad y número de motivos, altura del texto, tamaño de imagen) tienen un control deslizante junto a su
campo. Una opción sin efecto queda oculta: la sección **Imagen** solo aparece si graba una imagen, la
sección **Texto** solo si graba un texto, el redondeo de las esquinas solo para el cuadrado. Los ajustes que
se cambian poco están plegados bajo **Más ajustes**.

La vista previa **Plano** hace zoom (botones arriba a la derecha, rueda, arrastrar; doble clic para
encuadrar). La línea bajo la vista previa da el tamaño del posavasos, su número para una serie y lo que
falla. Lo que no se puede grabar (texto fuera de la pieza o sobre el agujero) aparece ahí **en rojo**, lo
que puede romperse al cortar **en naranja**.

Cuando algo falla, aparece una alerta bajo la sección en cuestión, con el botón que lo corrige cuando la
corrección es sencilla: **Reducir el texto**, **Poner el agujero en el borde**, **Pasar a N motivos**.

## Forma y borde { #forme-et-bordure }

- **Forma**: redonda o cuadrada con esquinas redondeadas, de 50 a 150 mm (diámetro o lado). El **Radio de
  esquina** del cuadrado llega hasta la mitad del tamaño.
- **Borde**: liso, encaje, engranaje, onda o perlado. La **profundidad** de los motivos va de 0,5 mm a una
  cuarta parte del tamaño.
- **Número de motivos**: el campo se detiene en el número que cabe para la profundidad elegida. Más
  motivos, más juntos, dejarían tiras de madera demasiado finas, que se rompen al cortar. Las zonas donde
  quedan menos de 1,5 mm de material aparecen **en naranja** en la vista previa **Plano**: la alerta
  propone el mayor número de motivos que las hace desaparecer (**Pasar a N motivos**); también puede reducir
  la profundidad.

## Agujero para colgar { #trou-de-suspension }

**Agujero (colgar)**: **Ninguno**, **Borde** o **Centro**. El agujero, de 2 mm hasta un tercio del tamaño,
se coloca en el **centro** o en el **borde**. En el borde, siempre conserva 2 mm de madera por encima,
medidos desde el hueco más profundo del borde: la pared no se rompe cuando se cuelga el posavasos.

## Texto { #texte }

- **Texto**: el campo muestra 3 líneas; **Importar un CSV…**, al lado, lo llena con una columna de un
  archivo. Con **Un posavasos por línea (lote)** (sección **Serie**), cada línea da un posavasos (una serie
  de nombres, por ejemplo); desmarcado, todas las líneas van en la misma pieza.
- **Altura del texto**: es la altura de las **mayúsculas** (la letra «H»), de 4 mm al 55 % del tamaño de la
  pieza. 12 mm pedidos dan una «H» grabada de 12 mm, sea cual sea la fuente. La bola de Navidad, la
  guirnalda y el llavero siguen la misma regla.
- **Reducir si el texto sobresale** (marcado por defecto): un texto demasiado largo para la pieza se reduce
  para dejar 1,5 mm de madera alrededor. Si su altura baja de 4 mm, un aviso lo indica: acorte el texto o
  agrande la pieza. Desmarcado, el texto conserva su altura: lo que sobresale sale en rojo en la vista
  previa, y la alerta propone **Reducir el texto**.
- **Más ajustes**: **Espaciado**, **desplazamiento** y **rotación** mueven el texto en la pieza. Un texto
  que toca el agujero, o pasa a menos de 1 mm (el borde del agujero se quemaría), se señala bajo la sección;
  con el agujero en el centro, la alerta propone **Poner el agujero en el borde**.
- Los caracteres que la fuente no sabe dibujar (un emoji, por ejemplo) se señalan: no se grabarán.

Los ajustes guardados con una versión anterior, en la que la altura era la de la fuente, se convierten una
vez al abrirlos: las piezas conservan el mismo tamaño de texto.

## Imagen { #image }

Una imagen se graba en **Vectorial** (contornos) o en **Ráster** (puntos, como una foto), con su **Tamaño de
imagen**; su **desplazamiento**, brillo y contraste están en **Más ajustes**. **Ajustar a la forma** reduce
la imagen para que quede entera dentro del corte. Una imagen vectorial siempre se recorta a 1 mm del borde:
el grabado no toca el corte.

## Serie { #série }

La sección **Serie** dispone varios posavasos en la plancha del grabador:

- las líneas del texto (en lote) y los **modelos** añadidos con **Añadir a la plancha** (texto, imagen o
  ambos);
- el número de **Ejemplares** de cada modelo;
- el tamaño de la **hoja** y la **separación** entre piezas.

La pestaña **Serie** de la vista previa muestra la plancha tal como se colocará. La disposición se queda con
la mejor colocación entre una cuadrícula (recta, o al tresbolillo para los redondos) y el anidado:
6 posavasos redondos de 90 mm caben en una hoja de 300 × 200 mm. Los ejemplares que no caben se anuncian
abajo de la ventana **antes** de colocar, y se colocan en una 2.ª hoja junto a la primera. Un posavasos más
grande que la hoja se omite, con un mensaje. **Importar** pasa a ser **Colocar N posavasos**, y el tamaño
de la hoja se recuerda para la próxima vez.

Una vez colocados, una notificación da el número de piezas y el tamaño del conjunto.

## Mensajes { #messages }

Un ajuste imposible aparece en rojo abajo de la ventana, con el límite que respetar («Tamaño fuera de
rango: de 50 a 150 mm»), e **Importar** queda en gris hasta que se corrija (salvo si hay una plancha
lista). **Restablecer**, abajo de la ventana, vuelve a poner la forma, el texto, la imagen y los ejemplares
por defecto; los textos, el archivo de imagen, los modelos de la plancha y las capas se mantienen.
