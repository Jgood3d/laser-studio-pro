# La cámara

Una webcam fijada sobre el área de trabajo fotografía la plancha colocada en el grabador. En el editor
vectorial, esta foto se muestra bajo el dibujo, enderezada y a la escala del área: usted coloca el trabajo
exactamente sobre la pieza, incluso sobre un retal de cualquier forma.

Todo se ajusta de una vez por todas en **Archivo › Ajustes…**, página **Cámara**: elegir la webcam, calibrar
su objetivo y después alinearla al área de trabajo. La calibración y la alineación solo hay que repetirlas si
la cámara se mueve o si cambia el objetivo.

## Elegir la webcam

El marco **Dispositivo** lista las webcams del ordenador (**Webcam**, con su resolución); **Actualizar
lista** las vuelve a buscar después de conectar una. Una webcam conectada a un **Laser Studio Compagnon**
emparejado también aparece, como «Compagnon Taller / Webcam», y se usa igual, asistentes incluidos: cada
imagen es una foto tomada por el Compagnon en el momento de la petición.

El marco **Estado** indica cómo está la webcam elegida: objetivo calibrado o no, alineación hecha o no. Los
ajustes se guardan para cada webcam.

## Preparar la calibración

El marco **Preparar la calibración** proporciona lo que hay que imprimir:

- **Tablero (calibración óptica)**: **Imprimir…** o **PDF…**. Imprímalo al 100 % (tamaño real), sin
  «Ajustar a la página», y péguelo sobre una superficie bien plana (cartón rígido, tabla).
- **AprilTags (alineación de la mesa)**: las marcas cuadradas colocadas en las esquinas del área. Su número
  y su posición se ajustan encima: **Margen marco ↔ borde del área**, **Tamaño de etiqueta** (40 mm por
  defecto), **Columnas** y **Filas** (2 × 2: una etiqueta por esquina) y **Altura de las etiquetas**. La
  línea de debajo confirma cuántas etiquetas caben en su área.
- **Añadir la plantilla de tags al editor vectorial (marcos + números)**: coloca en el editor un marco
  numerado en el sitio exacto de cada etiqueta. Márquelo con el láser, a baja potencia, sobre una plancha
  que ya no se moverá, y pegue cada etiqueta impresa en el marco con el mismo número.

La **Altura de las etiquetas** es la altura de las marcas sobre el área: 0 si están impresas en una hoja
colocada plana sobre el área, el grosor del material si están grabadas o pegadas sobre él. Sirve para
corregir el paralaje del fondo de cámara (véase más abajo).

## Calibrar el objetivo

**Calibrar objetivo…** abre el asistente **Calibración del objetivo**. Mide la distorsión del objetivo (los
bordes de una imagen de webcam suelen estar abombados), para corregirla después.

1. Muestre el tablero (9 × 6 esquinas interiores) a la cámara, con una iluminación uniforme, sin reflejos.
   Cuando aparezcan esquinas verdes en la imagen, pulse **Capturar esta vista**.
2. Repita variando el ángulo y la distancia: al menos 8 vistas. **Borrar vistas** empieza de cero.
3. **Calcular calibración** guarda el resultado y muestra el error de reproyección, en píxeles: cuanto más
   pequeño, mejor.

Si el tablero no se detecta, mejore el contraste (luz, papel bien blanco) o cambie el ángulo. El asistente
también ofrece **Guardar tablero para imprimir…** si le falta.

## Alinear al área de trabajo

**Alinear al área de trabajo…** (después de la calibración del objetivo) abre el asistente **Alineación al
área de trabajo**. Relaciona cada punto de la imagen con su posición en milímetros sobre el área, gracias a
las etiquetas.

1. La primera página retoma los ajustes de las etiquetas de la página Cámara y propone la **Resolución de
   la cámara** («Auto»: la de la webcam). Si sus etiquetas aún no están colocadas, **Añadir AprilTags al
   editor vectorial (para grabar)** las coloca en el editor, para grabarlas directamente: o bien las
   casillas negras de la etiqueta (**Grabar la etiqueta**, sobre un material claro o pintado), o bien su
   fondo y un anillo alrededor (**Grabar el contorno de la etiqueta**, que entonces se lee en negativo).
   Grábelas sin mover la pieza y vuelva a abrir el asistente: los ajustes se conservan.
2. **Siguiente** pasa a las capturas. El pórtico puede ocultar etiquetas: haga 2 o 3 capturas
   (**Capturar para alineación**) moviéndolo entre ellas, por ejemplo todo a la izquierda y después todo a
   la derecha. Las etiquetas detectadas se rodean de verde, las ya recogidas de azul, y la línea de estado
   indica cuáles faltan. **Reiniciar las capturas** empieza de cero.
3. Bajo la imagen, el tamaño de una celda de la etiqueta en píxeles: apunte a 6 px o más. Por debajo, agrande
   las etiquetas, elija una resolución mayor o acerque la cámara.
4. **Calcular alineación** (al menos 3 etiquetas vistas) guarda el resultado, con el error de reproyección
   en milímetros.

La orientación de las etiquetas no importa. Las etiquetas impresas y pegadas se quedan en su sitio: la
alineación no se repite para cada pieza.

## El fondo de cámara en el editor

En el editor vectorial, el menú **Vista**, arriba a la derecha del lienzo, reúne:

- **Fondo de cámara**: muestra (o quita) la foto del área bajo la cuadrícula. La foto se toma al activarlo;
- **Actualizar la imagen de la cámara** (**F4**, o el botón junto al zoom): toma una nueva foto, después de
  colocar o mover el material, con el grosor y la corrección ya ajustados (sin preguntar nada);
- **Ajustes del fondo de cámara…**: el grosor de la pieza y la corrección del desfase (véase más abajo), y
  después se actualiza el fondo. El menú recuerda los ajustes actuales, por ejemplo
  «3 mm · X +0,2 · Y -0,1».

El objetivo debe estar calibrado y la cámara alineada: si no, un mensaje lo recuerda.

En la página **Cámara** de los ajustes, **Mostrar la cámara en el editor** hace lo mismo que **Actualizar
la imagen de la cámara**; **Opacidad de la imagen** hace la foto más o menos transparente, y **Quitar
imagen** la retira del editor.

### Grosor del material y corrección del desfase

La cámara ve la parte superior de una pieza gruesa más alta que las etiquetas: la pieza parece desplazada
hacia los bordes de la imagen. **Ajustes del fondo de cámara…** pide el **grosor del material**, medido
desde el área (0 si la pieza está plana), y la foto vuelve a su lugar real. El grosor se guarda para las
siguientes actualizaciones; también se ajusta en la página **Cámara** (**Grosor del material**).

Si queda un pequeño desfase, la misma ventana ofrece una **corrección de desfase X** e **Y**, en milímetros
(positivo: imagen a la derecha o hacia arriba). Se guarda para cada grosor entero de 1 a 20 mm: la lista
**Preajuste** salta de un grosor a otro y muestra los ya ajustados. **Estimar los demás grosores** llena los
que siguen a cero prolongando la corrección mostrada (una primera aproximación, a comprobar); **Poner este
grosor a cero** borra el mostrado.

Para encontrar la corrección: marque una pequeña cruz con el láser sobre un retal, actualice el fondo de
cámara y desplace la imagen hasta que la cruz fotografiada caiga sobre la cruz dibujada.

## Vista de cámara en directo

**Trabajo › Vista de cámara en directo…** abre la imagen de la cámara elegida en una ventana aparte: déjela
abierta durante el grabado, en una segunda pantalla si quiere, y agrándela. **Corregir la distorsión**
aplica la calibración del objetivo (en gris mientras el objetivo no esté calibrado). Abajo, el tamaño de la
imagen y el número de imágenes por segundo (solo unas pocas con una cámara del Compagnon). La cámara solo
está encendida mientras la ventana está abierta; si deja de responder, **Reintentar** la vuelve a abrir.

> **Seguridad**: la vista en directo no sustituye a la vigilancia. Quédese junto a la máquina durante todo
> el grabado.
