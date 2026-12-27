# Stencil Studio

[‹ Volver a las herramientas](outils.md)

**Herramientas › Stencil Studio (nueva versión)…** Una foto o un dibujo se convierte en una placa para
cortar: una plantilla, una placa para un efecto luminoso, una foto tramada o un código QR. La herramienta
tiene su sitio en la ventana de los generadores, con las demás.

La versión anterior sigue en el menú **Herramientas › Stencil Studio**, sin cambios.

## Paso a paso { #pas-à-pas }

1. Abra una imagen (botón **Elegir una imagen…** de la sección **Imagen**, o arrástrela a la página).
   **Imagen del lienzo** toma la imagen ya colocada en el editor. El estilo se elige según la imagen:
   **Retrato** para una foto, **Trazo** para un dibujo, **Silueta** para un logotipo. Puede cambiarlo.
2. En la pestaña **Foto**, encuadre la imagen (rueda del ratón, arrastrar) y, si hace falta, rodee el
   sujeto para aislarlo.
3. Ajuste la forma y el tamaño de la placa y mire la pestaña **Plantilla**: los detalles demasiado pequeños,
   que se quitarían, aparecen en naranja; las uniones demasiado finas, en azul. El botón de la alerta lo
   corrige con un clic («Conservarlos con puentes», «Ensancharlas»).
4. La pestaña **Representación** muestra la placa en madera, retroiluminada (elija el material y el color
   de la luz arriba de la vista previa). **Montada** muestra las placas apiladas de un relieve en capas, o la
   caja de luz montada; **Caja** muestra sus piezas para cortar.
5. Haga clic en **Importar**.

## Ajustes, vistas y estadísticas { #réglages-vues-et-statistiques }

- El campo **Buscar un ajuste…**, encima de los ajustes, solo deja los que tienen la palabra buscada en su
  nombre o su ayuda (sin tener en cuenta los acentos) y abre sus secciones; vacíelo para volver a la vista
  anterior.
- Un ajuste cambiado muestra **↺** a la derecha de su campo: un clic lo devuelve a su valor de partida. Su
  sección lleva un **•**.
- Cada resultado tiene su estilo listo para usar en la sección **Resultado** (trama de puntos, líneas, low
  poly, código QR, relieve en capas); **Estándar** devuelve los ajustes que cambia ese estilo.
- La pestaña **Representación** ofrece también **Material**, **Original** y **Superposición** (la foto
  bajo el resultado), para comprobar el cálculo.
- Bajo las pestañas, las estadísticas completas del último cálculo: contornos, puentes, piezas quitadas,
  umbral, parte del sujeto, duración y, en sus vistas, el resumen de la caja.

## Relieve en capas { #relief-en-couches }

El resultado **Relieves en capas** corta varias placas para apilar y pegar: la primera, al fondo, es maciza;
las siguientes están cada vez más caladas. Unos agujeros de alineación ayudan a alinearlas: el borde se
ensancha solo para llevarlos.

Para separar las placas por color (sección **Detalles**, «Separar las placas por»: «Colores dominantes»), el
**Cuentagotas** permite elegir los colores haciendo clic en la foto (ocho como máximo). Haga clic en el color
de una placa para cambiarlo; las flechas cambian el orden de las placas. **Esc** detiene el cuentagotas.

La pestaña **Representación** muestra entonces cada placa en su color, no en madera. El orden va del fondo hacia
delante; «Las zonas claras son las más profundas» o una nueva imagen restablece el orden automático.

Al importar, cada placa llega a su propia capa (LAYER_1, LAYER_2…), cada una de su color: puede cortarlas una
tras otra.

## Puentes manuales y guías { #ponts-manuels-et-guides }

En la pestaña **Plantilla**, **Puente manual** mantiene unida una parte que el cálculo suelta: trace un
pequeño trazo a través del corte. Arrastre un puente para moverlo, haga clic en él para quitarlo. **Borrar
puentes manuales** los quita todos.

En **Low poly**, **Guías low poly** coloca referencias para las facetas: un clic coloca un vértice (ojo,
nariz, punta de una oreja), un arrastre coloca una arista; un clic en una guía la quita.

**Ctrl+Z** también deshace los puentes y las guías.

## Argolla y texto en el anillo { #accroche-et-texte-dans-lanneau }

La sección **Argolla de colgar** añade un agujero o una lengüeta para colgar la placa. **Texto en el anillo**
escribe un texto arriba y abajo del borde (formas redondas, ovaladas y rectangulares); el borde se ensancha
para llevarlo.

## Caja de luz { #caisson-lumineux }

La sección plegada **Caja de luz** prepara la caja que ilumina la placa por detrás: frente, difusor, marcos y
fondo, o paredes con uniones de dedos que siguen la forma.

- **Añadir las piezas de la caja de luz a la importación**: las piezas se colocan a la derecha de la placa,
  en la capa de corte.
- **Añadir la prueba de flexibilidad a la importación**: tiras para cortar en su material real, para elegir
  las paredes que mejor se curvan.
- **Guardar la plantilla del difusor (PDF)…**: el difusor a tamaño real, para imprimir al 100 % (sin
  escalar) y trasladar su contorno a la lámina difusora.
- **Exportar**: las piezas de la caja o la prueba de flexibilidad solas, en SVG o DXF, guardadas en un
  archivo sin pasar por el editor.

## Mis ajustes { #mes-réglages }

En la sección **Resultado**, **Mis ajustes** guarda sus ajustes con un nombre (botón **⋯**, **Guardar
como…**) para recuperarlos más tarde; **⋯**, **Eliminar** borra los ajustes elegidos. El encuadre y el
sujeto, propios de cada imagen, no se guardan.

**⋯**, **Exportar mis ajustes…** los escribe todos en un archivo, para guardarlos o compartirlos; **Importar
mis ajustes…** añade los de un archivo así (también exportado desde la versión anterior de Stencil Studio).
**Guardar ajustes** y **Cargar ajustes** guardan en un archivo los ajustes de una placa con su encuadre y su
sujeto; las dos versiones de Stencil Studio los vuelven a leer.

## En el editor { #dans-léditeur }

Los contornos se colocan en sus capas: corte, marcado del marco, grabado. Una placa de una pieza en varias
capas recibe su propia capa, creada si hace falta. **Ctrl+Z** deshace el añadido de una vez.

La imagen, los ajustes y el tamaño de la ventana se conservan para la próxima apertura. **Restablecer**
devuelve los ajustes a sus valores de partida; la imagen se queda. En la página, **Ctrl+Z** deshace el último
ajuste.
