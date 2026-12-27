# El kerf

## Qué es

Al cortar, el láser no corta según una línea infinitamente fina: quema una pequeña banda de material,
centrada en el recorrido. La anchura de esta banda se llama **kerf** (o sangría de corte). En un grabador de
diodo, suele ser de 0,1 a 0,2 mm; depende del tamaño del punto, del enfoque, del material y de su grosor.

Resultado: una pieza cortada es un poco **más pequeña** que el dibujo (medio kerf por cada lado), y un
agujero un poco **más grande**. En una medalla no se nota. En una caja con uniones de dedos o una tapa que
debe encajar, marca la diferencia entre un montaje que aguanta y uno que baila.

## Medirlo

1. Dibuje un cuadrado de 20 mm y córtelo en su material, sin compensación.
2. Mida el cuadrado obtenido con un calibre, por ejemplo 19,85 mm.
3. El kerf es la diferencia: 20 − 19,85 = **0,15 mm**.

Para más precisión, corte una fila de 5 o 10 cuadrados uno al lado de otro y divida la diferencia total por
el número de cuadrados.

Para una caja con uniones de dedos, la página de la [herramienta Caja](../aide/outil-boite.md#la-matière-et-le-kerf)
propone otro método: un pequeño peine de prueba, que se ajusta hasta que encaje firme a mano.

## Compensarlo

**En la capa de corte.** En el paso **Configurar**, haga clic en la capa **Corte**: su panel derecho propone
**Compensar el kerf (mm)**. Introduzca su kerf y marque la casilla: los contornos exteriores se desplazan
hacia fuera y los agujeros hacia dentro medio kerf, para que la pieza y sus agujeros conserven las cotas del
dibujo. Los trazados abiertos no cambian. Desmarcar desactiva la compensación sin perder el valor.

**En las herramientas.** La [caja con uniones de dedos](../aide/outil-boite.md) tiene su propio ajuste de
kerf, que agranda cada pieza para que los dedos encajen sin holgura. No compense dos veces: si la
herramienta ya compensa, deje desmarcada la compensación de la capa (o al revés).

**Para comprobarlo**, el interruptor **Vista láser** del paso **Preparar** muestra el trazo real del láser
sobre el dibujo, desplazado por el kerf cuando la compensación está activa, con los puentes de sujeción y el
orden de corte.

## Ajustes relacionados

El panel de la capa de corte también contiene:

- **Puentes de sujeción (número)** y **Ancho de un puente (mm)**: pequeños tramos que no se cortan en cada
  contorno exterior, para que la pieza siga sujeta a la plancha hasta el final del trabajo;
- **Arco de entrada y salida (radio, mm)**: el láser se enciende en el desecho, junto al contorno, y se une
  a él con un cuarto de círculo, para que la marca de perforación no quede en el borde de la pieza.

En **Archivo › Ajustes… › Configuración GRBL**, **Cortar una sola vez las aristas comunes** evita cortar dos
veces el borde compartido por dos piezas colocadas una junto a otra; se aplica después de la compensación
del kerf.
