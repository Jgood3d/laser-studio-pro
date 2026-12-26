# Las imágenes vectoriales

## Dos maneras de describir una imagen

Una **imagen de mapa de bits** (foto JPEG, PNG…) es una cuadrícula de pequeños cuadrados de color, los
*píxeles*. Describe muy bien los matices de una foto, pero al ampliarla los píxeles se ven y los bordes se
vuelven dentados.

Una **imagen vectorial** (SVG, DXF…) no contiene píxeles: describe **formas geométricas** por sus
coordenadas. En lugar de decir «estos 10 000 píxeles son negros», dice «un círculo de 20 mm de diámetro,
centrado aquí». Se puede ampliar tanto como se quiera, y el trazo sigue perfectamente nítido.

## ¿Qué es un vector?

Un dibujo vectorial está hecho de **trazados**. Un trazado es una serie de puntos unidos por segmentos
rectos o por **curvas de Bézier**, cuya forma se ajusta con asas.

- Un trazado **cerrado** vuelve a su punto de partida: delimita una superficie (un círculo, un corazón, una
  letra).
- Un trazado **abierto** tiene dos extremos: es una simple línea.

Cada trazado puede tener:

- un **contorno** (trazo): la línea que sigue el trazado, con un grosor y un color;
- un **relleno**: el color de la superficie interior de un trazado cerrado.

Un texto también es una forma vectorial: cada letra se dibuja con trazados.

## Por qué es ideal para el láser

El láser se desplaza de un punto a otro: un trazado vectorial le da directamente el recorrido que seguir.
Es lo que permite **cortar** y **marcar** con precisión, a la cota exacta.

En el editor vectorial, cada elemento se asigna a una capa:

| Elemento del dibujo | Capa aconsejada |
|-----------------------------|------------------|
| Contorno exterior de una pieza, agujeros | Corte (el láser sigue el trazado y atraviesa) |
| Línea decorativa, línea de plegado | Marcado (el láser sigue el trazado en superficie) |
| Superficie rellena, texto relleno | Grabado relleno (el láser barre el interior) |

La misma forma puede servir dos veces: un círculo se puede grabar relleno y después recortar, duplicándolo
en dos capas. Cómo hacerlo se explica en
[Cómo grabar o cortar con una imagen vectorial](graver-decouper-vectoriel.md).

## ¿De dónde vienen los dibujos vectoriales?

- **Programas de dibujo**: Inkscape (gratuito), Illustrator, o programas de CAD para los archivos DXF.
  Impórtelos con **Herramientas › Importar SVG / DXF / imagen…**
- **El editor de Laser Studio Pro**: texto, formas sencillas y los generadores del menú Herramientas (véase
  [Las herramientas](outils.md)).
- **La biblioteca de modelos**, lista para grabar.
- **La pestaña Vectorización de imagen**, que convierte una imagen de mapa de bits (un logotipo, un dibujo
  de líneas) en trazados vectoriales, en blanco y negro o en color. Véase
  [La vectorización de imagen](../reference/vectorisation.md).

> **Consejo**: la vectorización da buenos resultados con dibujos nítidos y contrastados. Una foto
> impórtela tal cual en el editor: graba los matices mediante el tramado.
