# Cómo grabar una imagen

Una foto, un dibujo o un logotipo se graban desde la pestaña **Preparar**, el editor: importa la imagen en
el lienzo, la ajusta, y Laser Studio Pro la convierte en puntos grabados, línea tras línea. Puede convivir
con textos, formas y un corte en la misma pieza (véase
[Cómo grabar o cortar con una imagen vectorial](graver-decouper-vectoriel.md)).

## En resumen

1. Haga clic en **Importar** en la pestaña *Preparar*, o arrastre y suelte el archivo en la ventana (PNG,
   JPEG, BMP, WebP o TIFF). La imagen se convierte en un objeto del lienzo; al seleccionarla, muestra sus
   **ajustes** en el panel de propiedades y sus **botones** arriba del lienzo.
2. Dele el **tamaño** deseado, como a cualquier objeto (asas, o ancho y alto en las propiedades).
3. Elija el **preajuste de imagen** (fondo claro o fondo negro) y la **capa** de la imagen.
4. Ajuste **brillo, contraste, gamma y nitidez** mirando la vista previa.
5. Elija el **algoritmo de tramado**.
6. **Genere el G-code** y compruébelo en *Grabar*.

## Tamaño y posición

La imagen se mueve, gira y redimensiona en el lienzo como cualquier objeto del editor; su tamaño y su
posición se leen en el panel de propiedades.

La **posición del trabajo en la mesa** (anclaje del origen, desplazamiento X y desplazamiento Y) se ajusta
en la pestaña *Grabar*, donde ve el trabajo sobre la mesa dibujada con línea de puntos. La casilla
**Optimizar el recorrido** está al lado, en el marco **Generación**: cambia el orden de los trazados en el
G-Code generado, no la visualización.

Al importarla, la imagen se inserta a su tamaño original, o reducida si sobresale del área de trabajo. La
barra de edición, arriba del lienzo, también permite **girarla** 90°, **voltearla** (espejo horizontal o
vertical) y **eliminarla**.

**Recortar la imagen** (misma barra) abre la imagen entera: dibuje el marco que conservar, muévalo
arrastrando dentro, redimensiónelo por sus esquinas y sus bordes (**Mantener las proporciones** si lo
desea). La imagen conserva su lugar y su escala: solo desaparece lo que queda fuera del marco. El marco se
puede seguir cambiando: vuelva a abrir el recorte para ampliarlo, o haga clic en **Toda la imagen** para
volver a la imagen completa.

## El preajuste de imagen

El láser no graba igual sobre todas las superficies. La lista **Preajuste de imagen** del panel de la imagen
ajusta de una vez el fondo, el negativo, los tonos, la nitidez y el tramado; **+** guarda sus ajustes como
preajuste propio, **−** elimina uno. Una imagen que nunca ha tocado recibe el preajuste propuesto por el
**material** del proyecto (lista **Material** de *Preparar*); una imagen que ha ajustado conserva sus
ajustes.

- **Fondo claro** (madera, cartón, cuero): el láser **oscurece** lo que quema. Se graban las zonas oscuras
  de la imagen.
- **Fondo negro** (aluminio anodizado, vidrio pintado, pizarra, acrílico negro): el láser **aclara** lo que
  quema. La imagen se invierte automáticamente para que el resultado se parezca a la foto.

Elegir el preajuste marca o desmarca por usted la casilla **Invertir colores (negativo)**, que también puede
ajustar a mano.

## La capa de grabado

La imagen se graba con la **potencia** y la **velocidad** de una capa en modo *Grabado relleno*: la capa de
la imagen, elegida en el panel de propiedades como para cualquier objeto. Si varias imágenes se solapan, la
zona común se graba dos veces. Los ajustes de la capa se cambian en la pestaña *Configurar*. Véase
[Entender las capas y los materiales](calques-et-materiaux.md).

## Los ajustes de la imagen

| Ajuste | Efecto |
|------------|--------|
| Brillo | Aclara u oscurece toda la imagen |
| Contraste | Separa claros y oscuros: la imagen se vuelve más nítida |
| Gamma | Aclara u oscurece los tonos medios, sin tocar el negro ni el blanco |
| Nitidez | Realza los contornos: rostros, pequeños detalles y textos destacan mejor. Por encima de 60, pueden aparecer halos |
| Aplicar un filtro | **Efecto cómic**: oscurece el borde de los trazos para un aspecto de cómic. Se abre una ventana con dos controles deslizantes, y la vista previa los sigue en directo: **Radio de la máscara** (en mm sobre la pieza: radio pequeño, trazos finos; radio grande, trazos gruesos y zonas negras) y **Porcentaje de negro** (más alto: más negro alrededor de los trazos). **OK** conserva el efecto, **Cancelar** devuelve la imagen anterior. Elegir de nuevo «Efecto cómic» permite ajustarlo, «Ninguno» lo quita |

Cada ajuste se deshace con **Ctrl+Z** y se rehace con **Ctrl+Y**. **Restablecer** (barra del lienzo) pone
los ajustes a cero, conservando el recorte y la resolución. El botón **Mostrar el original** muestra las
imágenes del lienzo sin ajustes ni tramado; un segundo clic vuelve a la imagen tramada. Solo es una vista:
el grabado no depende de ella.

## Grabar una imagen ya tramada (Image-R, GIMP…)

Si otro programa ya ha tramado su imagen (en blanco y negro), ábrala y marque **Imagen ya tramada (grabar
tal cual)**, bajo la lista de algoritmos. Cada punto se graba entonces exactamente como en su archivo: sin
ajuste de tonos, nitidez ni nuevo tramado (esos campos quedan en gris).

- **Resolución**: al activarla, sigue los píxeles de la imagen (1 píxel = 1 línea de grabado). Un PNG que
  contiene sus DPI (254 DPI dan 10 líneas/mm) llega al tamaño correcto. Al desactivarla, vuelve el modo de
  resolución anterior.
- **Cambio de tamaño**: sin suavizado (vecino más cercano), para no difuminar los puntos; el tamaño en mm se
  puede seguir cambiando.
- **Negativo y espejos**: siempre disponibles.
- Si la imagen no es en blanco y negro (una foto en grises, por ejemplo), la barra de estado le avisa:
  simplemente se umbralizaría, sin tramado.

## El tramado

Un láser no sabe hacer gris: en cada punto, graba o no graba. El **tramado** imita los matices variando la
densidad de los puntos grabados, como en un periódico impreso.

| Algoritmo | Resultado |
|------------|-------|
| Floyd-Steinberg | El más común, bueno para fotos |
| Jarvis, Judice & Ninke, Stucki | Grano más fino y suave, muy bueno para retratos |
| Atkinson | Contraste fuerte, claros y oscuros nítidos |
| Sierra, Sierra Lite, Burkes | Variantes cercanas a Floyd-Steinberg; Sierra Lite es la más rápida |
| Bayer 2x2, 4x4, 8x8 | Trama regular con patrón, efecto gráfico o retro |
| Seuil Simple (Binaire) | Blanco o negro, sin matices: ideal para un logotipo o un texto |
| Niveaux de Gris | Sin puntos: la potencia del láser varía según el gris (véase [los modos de grabado](modes-de-gravure.md)) |

Los nombres de los algoritmos se muestran tal como aparecen en el programa, donde algunos conservan su
nombre francés.

¿Duda? El botón **Algoritmo de tramado** (barra de arriba del lienzo) muestra una miniatura de su imagen para
cada algoritmo, con sus ajustes actuales. Haga clic en el que le guste.

## La resolución

La resolución es el número de **líneas por milímetro** grabadas. Dos maneras de ajustarla:

- **Líneas / mm**: usted introduce el valor.
- **Focal láser (spot)**: el valor se calcula a partir del tamaño del punto de su láser (botón
  **Configurar focal del láser >**).

Un indicador dice si la separación entre líneas es adecuada: *demasiado fino* (las líneas se solapan y el
material se quema), *zona recomendada*, o *grueso* (se ven rayas). En general, de 5 a 10 líneas/mm
convienen a un láser de diodo.

> **Consejo**: antes de un grabado importante, haga una prueba en un retal del mismo material con
> **Herramientas › Matriz de prueba**, que puede grabar una zona de su imagen con varias potencias y
> velocidades.
