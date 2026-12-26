# Enfoque y tamaño del punto

## El enfoque

El haz de un láser de diodo se concentra mediante una lente: es más fino a cierta distancia bajo el cabezal,
la **distancia focal**. Es la altura a la que debe estar la superficie del material. Demasiado alto o
demasiado bajo, el punto se ensancha: el grabado se vuelve borroso y pálido, y el corte ya no atraviesa.

Cada grabador tiene su manera de ajustar esta altura: un calzo suministrado que se pone bajo el cabezal, una
rueda, una distancia indicada en el manual. Siga el método del fabricante y **repítalo cada vez que cambie
el grosor del material**. Un grabado borroso o demasiado ancho casi siempre se debe a un enfoque olvidado.

Laser Studio Pro no ajusta la altura del cabezal: la mayoría de los grabadores de diodo no tienen eje Z
motorizado.

> **Consejo**: para comprobar el enfoque, grabe algunas líneas cortas a baja potencia, cambiando un poco la
> altura entre cada línea: la línea más fina indica la altura correcta.

## El tamaño del punto

Una vez bien enfocado, el punto de luz conserva una pequeña anchura: el **tamaño del punto**, a menudo entre
0,06 y 0,15 mm para un diodo. Algunos fabricantes lo publican, y el
[catálogo de máquinas](../materiel/graveurs-compatibles.md) lo incluye cuando se conoce.

Se indica en **Archivo › Ajustes… › Ajustes del grabador**, campo **Tamaño del punto (focal)**. Laser Studio
Pro lo usa para:

- proponer el número adecuado de **líneas por milímetro** al grabar una imagen: líneas más juntas que el
  punto se solapan y queman, líneas más separadas dejan rayas;
- ajustar la **separación entre líneas** de las capas de grabado relleno. Cuando el pequeño botón a la
  derecha del campo está pulsado («vinculado al tamaño del punto»), la separación sigue el tamaño del punto y
  se actualiza sola si cambia de lente o de láser; haga clic en él para desvincularlo y ajustar la
  separación a mano.

## El punto no siempre es redondo

En muchos diodos, el punto es un pequeño rectángulo, más largo en un sentido que en el otro (por ejemplo
0,07 × 0,13 mm en la Elegoo Phecda 20 W). Por eso un grabado puede ser más nítido en un sentido: el ajuste
**Sentido de las líneas** de la capa permite grabar en el sentido en que el punto es más fino.

## Véase también

- [Velocidad, potencia y pasadas](vitesse-puissance-passes.md)
- [El kerf](kerf.md): la anchura de material retirada al cortar, ligada al tamaño del punto.
