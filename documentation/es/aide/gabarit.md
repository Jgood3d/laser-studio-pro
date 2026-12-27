# Plantilla de colocación

[‹ Volver a las herramientas](outils.md)

Para grabar objetos ya fabricados (llaveros, bolígrafos, abrebotellas, placas compradas hechas), hay que
colocarlos siempre en el mismo sitio. La **plantilla de colocación** es una placa con un hueco por objeto,
con su forma y su tamaño, con un poco de holgura: usted la corta una vez, la fija en el área de trabajo, y
cada objeto colocado en su hueco cae justo bajo su grabado.

## Abrir la herramienta

Seleccione el objeto a alojar (su contorno, o el dibujo que se grabará encima) y después menú **Disponer**
de la barra de edición › **Plantilla de colocación…** (también en **Más › Duplicar**, o con la búsqueda
**F3**). Las dimensiones del objeto se toman de la selección; sin selección, escriba el ancho y el alto del
objeto.

## Los ajustes

- **Ancho del objeto** y **Alto del objeto**: corríjalos si hace falta, por ejemplo según una medida con
  el calibre.
- **Holgura alrededor del objeto**: el espacio que se deja a cada lado, para colocar y retirar el objeto
  con facilidad (normalmente de 0,2 a 0,5 mm, según el láser y el material).
- **Forma de los huecos**: **Rectángulo** (con **Radio de las esquinas de los huecos**) o **Elipse /
  círculo**.
- **Huecos a lo ancho** y **Huecos a lo alto**: el número de huecos (400 como máximo).
- **Separación horizontal entre objetos** y **Separación vertical entre objetos**: la distancia de borde a
  borde entre dos objetos vecinos, la misma noción que en *Duplicar en serie*. Debe ser mayor que el doble
  de la holgura; si no, los huecos se solapan.
- **Filas siguientes**: **Hacia arriba** (primer hueco abajo a la izquierda) o **Hacia abajo**.
- **Borde de la placa** y **Radio de las esquinas de la placa**.
- **Añadir una placa de fondo maciza (mismo contorno)**: una segunda placa, sin huecos, para pegar debajo y
  cerrar el fondo.
- **Posición de la placa**: **Junto a la selección**, **Alrededor de la selección (el 1.er hueco rodea el
  objeto)** o **Posición X / Y**.
- **Capa de corte**: la capa de los contornos de la placa y de los huecos.

Bajo los ajustes, la ventana indica el tamaño de un hueco y de la placa, el paso entre huecos y el grosor de
la pared entre dos huecos. Avisa si la pared es frágil (menos de 2 mm: aumente la separación o reduzca la
holgura) y si la placa supera el área de trabajo. La plantilla se deshace con un solo **Ctrl + Z**.

## Grabar una serie en la plantilla

Los huecos se disponen como los ejemplares de [Duplicar en serie](serie-et-csv.md): con las mismas
columnas, las mismas separaciones y el mismo sentido de las filas, cada ejemplar cae en su hueco.

1. Dibuje el grabado de un objeto, en su sitio sobre el objeto.
2. **Plantilla de colocación…**, posición **Alrededor de la selección**, y corte la placa (y la placa de
   fondo) en un retal. No mueva más la placa, o marque su sitio en el área de trabajo.
3. Borre los contornos de la plantilla del lienzo (o desactive su capa), seleccione el grabado y después
   **Duplicar en serie…** con las mismas columnas, separaciones y sentido de las filas.
4. Coloque los objetos en sus huecos y lance el grabado.

> **Consejo**: para comprobar la colocación antes de grabar objetos reales, pase el grabado a la capa
> **Marcado**, a baja potencia, y láncelo sobre un trozo de papel colocado sobre la plantilla.
