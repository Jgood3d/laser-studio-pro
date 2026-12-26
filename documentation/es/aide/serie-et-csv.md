# Grabar una serie (lista CSV)

[‹ Volver a las herramientas](outils.md)

**Duplicar en serie…** reproduce un modelo (un llavero, una medalla, una etiqueta…) en varios ejemplares
dispuestos en la plancha. Cada ejemplar puede recibir su propio texto: una lista de nombres escrita a mano o
leída de un archivo CSV (combinación de correspondencia), o un número que avanza solo.

## Preparar el modelo

1. Dibuje un ejemplar: por ejemplo el contorno en la capa **Corte** y el nombre en la capa **Grabado**.
2. Seleccione **todo** el ejemplar (clic, Ctrl + clic o rectángulo de selección): contorno, grabado y texto
   forman juntos un ejemplar. Para un nombre distinto en cada ejemplar, el texto del modelo debe formar
   parte de la selección.
3. Menú **Disponer** de la barra de edición, arriba del lienzo, › **Duplicar en serie…** (también en el
   menú **Más › Duplicar**, o con la búsqueda **F3**).

El original pasa a ser el primer ejemplar.

## Los ajustes

- **Número de ejemplares**: se ignora en cuanto se introduce una lista de textos; entonces hay un ejemplar
  por línea.
- **Texto a personalizar**: si la selección contiene varios textos, el que cambia de un ejemplar a otro.
- **Un texto por ejemplar (uno por línea)**: la lista de nombres; **Importar un CSV…**, al lado, la llena
  desde un archivo (véase más abajo). 500 ejemplares como máximo.
- **Mantener cada texto centrado en la posición original**: un nombre corto o largo queda centrado en el
  lugar del texto del modelo. Si un texto sobresale del motivo, un mensaje nombra los ejemplares afectados.
- **Disposición**:
  - **Cuadrícula**: **Columnas**, **Separación horizontal**, **Separación vertical** (distancia de borde a
    borde entre dos ejemplares) y **Filas siguientes** (**Hacia arriba** o **Hacia abajo**). La ventana
    muestra la superficie de la serie y avisa si supera el área de trabajo de la máquina.
  - **Organización automática (anidado)**: cada ejemplar se coloca como un bloque, lo más junto posible en
    una hoja cuyo tamaño indica usted, con su esquina inferior izquierda, la separación entre piezas, el
    margen, las rotaciones permitidas (ninguna por defecto, para que los textos queden en el buen sentido)
    y la precisión. **Evitar los objetos ya presentes** no cubre los objetos del lienzo fuera de la
    selección (un lote duplicado justo antes, por ejemplo): desmárquelo si un marco o un fondo ocupa toda
    la hoja. Las demás casillas son las del **Anidado automático** (véase
    [Las herramientas](outils.md#anidado-automático)).
- **Grabar y cortar pieza por pieza**: cada ejemplar se graba y después se corta antes del siguiente, de
  abajo arriba; una interrupción solo hace perder la pieza en curso. Véase *El orden de corte* en
  [Grabar o cortar en vectorial](graver-decouper-vectoriel.md).
- **Cortar una sola vez las aristas comunes**: para ejemplares colocados borde con borde, una arista
  compartida solo se corta una vez.

Los ajustes se guardan para la próxima vez, salvo la lista de textos. Toda la serie se deshace con un solo
**Ctrl + Z**.

## Importar una lista CSV

**Importar un CSV…** toma la lista de un archivo exportado por una hoja de cálculo (Excel, LibreOffice,
Google Sheets) o de un simple archivo de texto (`.csv`, `.txt`, `.tsv`). El separador (punto y coma, coma,
tabulación o barra vertical) y la codificación se reconocen solos.

La ventana **Importar una lista (CSV)** propone:

- **La primera fila es un encabezado («Nombre»…)**: marcada de entrada si la primera fila lo parece;
- **Columna de los nombres**: la columna a leer, por su título o su número; la que se llama «Nombre» (o
  «Prénom»…) se elige de entrada;
- **Quitar duplicados** (marcada por defecto).

Debajo, una vista previa de la lista y el número de nombres, con los duplicados quitados y los nombres de
más por encima del límite. **OK** sustituye la lista de la ventana por la del archivo. Las filas vacías se
ignoran.

El mismo botón existe en los generadores que fabrican series: la [Bola de Navidad](outil-boule-de-noel.md),
el [Llavero](outil-porte-cles.md) y el [Posavasos](outil-dessous-de-verre.md).

## Numerar los ejemplares

Sin lista, un texto que contiene `{n}` se numera: «N.º {n}» da «N.º 1», «N.º 2»…; `{n:03}` escribe el
número con tres cifras (001, 002…). Los demás campos del texto variable siguen disponibles: `{date}`,
`{heure}` y `{annee}`.

## Ejemplo: una serie de llaveros

1. Un llavero: contorno y agujero de la anilla en **Corte**, «Lea» en **Grabado**.
2. Seleccione los tres objetos y después **Duplicar en serie…**.
3. **Importar un CSV…**: el archivo de la clase, columna «Nombre».
4. **Disposición**: **Organización automática (anidado)**, al tamaño de su plancha, y después **OK**.
5. Compruebe en **Grabar** que todo cabe en la plancha, y lance.

Para grabar la misma serie sobre objetos ya cortados, véase la [Plantilla de colocación](gabarit.md).
