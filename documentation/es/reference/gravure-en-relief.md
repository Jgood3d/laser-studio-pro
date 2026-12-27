# El grabado en relieve

El grabado en relieve rebaja el material a más o menos profundidad según la imagen: un rostro, un escudo o
un paisaje sobresalen de la madera en volumen, en lugar de quedar simplemente dibujados en la superficie.

## El principio

Un láser de diodo no tiene una profundidad ajustable: a igual velocidad y potencia, retira más o menos el
mismo espesor en cada pasada. Por eso Laser Studio Pro graba el relieve **por capas**, como una impresora 3D
al revés:

- la imagen, en escala de grises, sirve de **mapa de profundidad**: por defecto, el negro es lo más
  profundo y el blanco queda en la superficie;
- esos grises se reparten en un número de **capas** que usted elige;
- la pasada 1 graba todo lo que debe bajar al menos una capa, la pasada 2 todo lo que debe bajar al menos
  dos capas, y así sucesivamente. Un punto de la capa 5 se graba 5 veces.

El mejor punto de partida es un **mapa de profundidad** (*depth map*): una imagen en gris hecha para eso,
que se encuentra en los sitios de modelos o que generan algunos programas de 3D. Una foto corriente también
sirve, pero sus sombras y reflejos se convierten en huecos y bultos.

## Dónde encontrarlo

Menú **Herramientas › Grabado en relieve**. La herramienta se abre como un paso más, a la derecha de
**Preparar**, **Configurar** y **Grabar**, en la cabecera de la ventana. Su cruz la cierra; el menú
**Herramientas** la vuelve a abrir.

La pantalla tiene tres partes:

- a la izquierda, la **Imagen de origen**;
- en el centro, el **Relieve calculado**: claro = superficie, oscuro = profundo. Arrastre para moverse,
  rueda para ampliar;
- a la derecha, la columna de ajustes, de arriba abajo.

Para cargar la imagen: botón **Cargar imagen (o arrastrar y soltar)**, botón **Abrir una imagen** en el
centro de la vista previa vacía, o arrastre el archivo sobre la ventana. La barra encima de la vista previa
permite girar la imagen o quitarla.

## Los ajustes

Cada ajuste muestra una explicación cuando se deja el ratón encima. La vista previa se actualiza con cada
cambio.

### Tamaño

| Ajuste | Qué hace |
|---|---|
| **Ancho (mm)** y **Alto (mm)** | El tamaño del relieve en la pieza. |
| **Mantener la proporción** | Marcado, cambiar una dimensión cambia la otra para conservar las proporciones de la imagen. |
| **Líneas por mm (grabado)** | La separación entre dos líneas de grabado. En gris: se toma del tamaño del punto del láser (véase [Enfoque y tamaño del punto](../comprendre/focale.md)). |

Justo debajo, el marco **Posición del trabajo en la mesa** (**Punto de anclaje**, **Desplazamiento X (mm)**,
**Desplazamiento Y (mm)**) sitúa el relieve en la mesa. Son los mismos ajustes que para un trabajo
corriente: véase [Origen, homing y encuadre](../comprendre/origine-et-cadrage.md).

### Imagen

| Ajuste | Qué hace |
|---|---|
| **Estirar el contraste automáticamente** | Los puntos más oscuros pasan a ser lo más profundo, los más claros la superficie, y el resto se reparte entre ambos. Útil para un mapa de profundidad en el que ningún punto es realmente blanco: sin esto, la primera capa graba toda la superficie. |
| **Punto negro** y **Punto blanco** | Ajuste a mano del mismo principio, de 0 (negro) a 255 (blanco): hasta el punto negro, es lo más profundo; a partir del punto blanco, es la superficie, sin grabar. |
| **Ignorar el fondo (dejarlo intacto)** | Solo se graba el sujeto; lo que lo rodea queda en la superficie, aunque sea oscuro. El sujeto se detecta por su detalle: funciona aunque el fondo no sea liso. |
| **Margen alrededor del sujeto (mm)** | Con la casilla anterior: la distancia grabada más allá del borde del sujeto. Un valor negativo recorta el borde, útil si un halo oscuro rodea al sujeto. |

### Profundidad

| Ajuste | Qué hace |
|---|---|
| **Capas** | El número de capas de profundidad (de 2 a 64). Más capas: un relieve más fino, pero un trabajo más largo. |
| **Pasadas por capa** | Cada capa se graba este número de veces seguidas: se rebaja más hondo sin añadir capas. Más allá de unas pocas pasadas, el material se ennegrece y el láser rebaja cada vez menos. |
| **Profundidad por pasada (mm)** | El espesor que retira una pasada, medido en su material (véase más abajo). Solo sirve para mostrar la **profundidad máxima estimada**; 0 significa «desconocida». |
| **Curva de profundidad** | 1: la profundidad sigue el gris de la imagen. Por encima de 1, solo los tonos más oscuros rebajan; por debajo de 1, los tonos medios ya rebajan mucho. |
| **Suavizado (mm)** | Un ligero desenfoque que suaviza los escalones entre dos capas. 0: ninguno. |
| **Invertir (lo claro es lo más profundo)** | Para un mapa de alturas hecho al revés, por ejemplo el de un molde o un hueco. |
| **Profundidades medidas (mm)** | Opcional. Las profundidades medidas en la matriz de prueba en relieve para 1 pasada, 2 pasadas, 3 pasadas…, separadas por espacios (por ejemplo `0,05 0,11 0,16 0,20`). Con estas medidas, las capas, las pasadas por capa y la curva se deducen de las medidas: el relieve sigue de verdad los milímetros, aunque el láser rebaje cada vez menos. |

Debajo de este marco, una línea indica la profundidad máxima estimada y después el estado de las medidas
introducidas (ninguna, tenidas en cuenta o ilegibles: hacen falta al menos dos números crecientes).

### Láser

| Ajuste | Qué hace |
|---|---|
| **Velocidad (mm/min)** y **Potencia (%)** | Iguales en cada pasada. Encuéntrelas con la matriz de prueba en relieve: la profundidad de una pasada depende del material. |
| **Sentido de las líneas** | El sentido de grabado de una pasada a otra. **Sentido invertido en cada pasada** (la opción propuesta) reparte el calor y evita marcas. También existen **Siempre en el mismo sentido**, **Alterna 0° / 90° (rayado cruzado)** y **Giratorio 0° / 45° / 90° / 135°**; los dos últimos tardan más en grabar. |

### Corte

| Ajuste | Qué hace |
|---|---|
| **Cortar alrededor del relieve** | Una vez grabadas todas las capas, corta un contorno alrededor del relieve. |
| **Forma** | **Rectángulo**, **Círculo / elipse** o **Silueta de la imagen** (el contorno del sujeto). |
| **Margen (mm)** | La distancia entre el borde del relieve y el corte. |

La velocidad, la potencia, las pasadas, la compensación del kerf, los puentes y los arcos de entrada de este
corte son los de la **capa de corte**, ajustada en el paso **Configurar** (véase
[El paso Configurar](configurer.md) y [El kerf](../comprendre/kerf.md)). Sin capa en modo Corte, un mensaje
le pide que añada una.

### La parte inferior de la columna

Una línea resume el trabajo: número de capas usadas, número de pasadas y **tiempo estimado** (sin las
aceleraciones ni el corte). El botón **Generar el G-Code del relieve** calcula las pasadas y las muestra en
el paso **Grabar**. El envío al láser se hace después como para cualquier grabado: véase
[El paso Grabar](graver.md).

## Encontrar la velocidad, la potencia y la profundidad por pasada

La matriz de prueba tiene un modo pensado para el relieve: **Herramientas › Matriz de prueba**, modo
**Relieve**.

1. Cada casilla de la matriz es una pequeña **escalera**: su primera franja se graba una vez, la segunda
   dos veces, y así hasta el número de **Escalones de la escalera**.
2. Grabe la matriz en un retal de su material.
3. Elija la casilla cuyo fondo está limpio y cuyos escalones son nítidos. En la vista previa del paso
   **Grabar**, un clic en esa casilla copia su velocidad y su potencia al grabado en relieve.
4. Mida la profundidad de cada escalón (galga de profundidad o pie de rey): el primero da la
   **Profundidad por pasada**, todos juntos forman las **Profundidades medidas**.

La segunda fase, **Relieve afinado (alrededor de un ajuste)**, graba una cuadrícula más ajustada alrededor
del ajuste encontrado, con franjas lo bastante anchas para medirlas con facilidad. Véase también
[La matriz de prueba](parametres.md#la-matriz-de-prueba).

## Ejemplo: un escudo en relieve en contrachapado

1. **Herramientas › Grabado en relieve**, y después cargue el mapa de profundidad del escudo.
2. **Ancho (mm)**: 80. La altura sigue.
3. ¿El fondo de la imagen es gris oscuro? Marque **Estirar el contraste automáticamente**, o **Ignorar el
   fondo (dejarlo intacto)**.
4. **Capas**: 10; **Pasadas por capa**: 1.
5. Con la matriz de prueba en relieve, ha encontrado 2000 mm/min al 80 % y 0,08 mm por pasada: introduzca
   estos valores. Se muestra la profundidad máxima estimada: 0,80 mm.
6. Mire la vista previa: el escudo debe salir en claro, los huecos en oscuro. Si no, pruebe **Invertir**.
7. Marque **Cortar alrededor del relieve**, forma **Silueta de la imagen**, margen 2 mm.
8. Haga clic en **Generar el G-Code del relieve**, compruebe el trayecto en **Grabar**, haga un encuadre y
   luego lance el grabado.

## Trampas y consejos

- **No se graba nada**: con sus ajustes, ningún punto llega a la primera capa. Compruebe **Invertir**, la
  **Curva de profundidad** y el **Punto blanco**.
- **Se rebaja toda la superficie**: su imagen no tiene un blanco real. Marque **Estirar el contraste
  automáticamente** o baje el **Punto blanco**.
- **El relieve es mucho menos profundo de lo previsto**: el material ennegrecido frena el láser. Añada
  pasadas con prudencia, o introduzca las **Profundidades medidas**, que lo tienen en cuenta.
- **El trabajo es largo**: es normal, cada capa es un grabado completo. El tiempo estimado se muestra antes
  de lanzar; menos capas o un relieve más pequeño lo reducen.
- **El humo y el calor**: muchas pasadas en el mismo sitio calientan la pieza. La asistencia de aire ayuda,
  y la vigilancia sigue siendo imprescindible (véanse las [reglas de seguridad](../guide/securite.md)).
- **La madera clara y homogénea** (tilo, arce, contrachapado de abedul) da relieves más regulares que una
  madera de vetas marcadas.
