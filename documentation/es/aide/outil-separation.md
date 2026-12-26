# Separación de color / vidrio

[‹ Volver a las herramientas](outils.md)

**Herramientas › Separación de color / vidrio** prepara una imagen en color para una **caja de luz**: una
placa de vidrio pintada de negro, grabada con láser, con una película impresa en color pegada por detrás. La
imagen se separa en dos capas del mismo tamaño:

- la **capa negra (grabado)**, las sombras y los detalles: el láser quita la pintura donde la imagen es
  clara;
- la **capa de color (impresión)**, los colores, para imprimir en película transparente o papel vegetal.

La herramienta se abre como un paso más del encabezado y se cierra con su cruz. F1 abre esta página.

## La pantalla { #lécran }

A la izquierda, los ajustes, ordenados en secciones que se pliegan con un clic en su título. Los valores que
se ajustan a ojo tienen un deslizador junto a su campo; las elecciones (encuadre, soporte) se hacen con
botones. A la derecha, cuatro vistas previas, elegidas con los botones de arriba de la zona:

- **Original**: la imagen cargada, con un marco rojo alrededor de la zona conservada cuando está recortada;
- **Grabado**: la capa negra, tal como la recibirá el láser;
- **Impresión**: la capa de color;
- **Simulación**: el resultado esperado, delante de una luz.

La vista previa se amplía (botones, rueda del ratón, Ctrl++ / Ctrl+-, doble clic para verlo todo). La línea
de debajo da el tamaño de la placa y el de los dos archivos. Abajo, **Restablecer** devuelve todos los
ajustes a sus valores por defecto, el estado indica **Calculando…** durante un cálculo, y **Exportar los
archivos de impresión…** siempre está visible. La ventana no se congela durante los cálculos.

Los ajustes se conservan de una vez para otra (no en el proyecto).

## Cargar una imagen { #charger-une-image }

**Elegir…**, o arrastre una foto a la pestaña. La placa toma sus proporciones y una imagen llamada
**Separación** aparece en el lienzo de **Preparar**: es la capa negra, con los ajustes del vidrio (fondo
negro, negativo, espejo horizontal, porque se graba la parte trasera del vidrio).

El brillo, el contraste, la gamma, el tramado y la resolución se ajustan en esta imagen, en **Preparar**,
como en cualquier foto (vea [Cómo grabar una imagen](graver-une-image.md)). Las vistas previas siguen. El
grabado se lanza desde **Grabar**.

## Los ajustes { #les-réglages }

**Placa de vidrio**: **Mantener las proporciones de la imagen**, **Ancho (mm)**, **Alto (mm)** y, cuando las
proporciones son libres, el **Encuadre**: **Recortar** corta lo que sobresale, **Estirar** deforma la imagen.
Si la placa no cabe en una hoja A4, una alerta avisa de que el PDF no se creará, con el botón **Ajustar a
A4**.

**Recorte**: activo cuando las proporciones son libres y el encuadre está en **Recortar**. **Zoom (%)** y la
posición eligen la parte conservada.

**Capa negra (grabado)**: **Ganancia de punto (%)** compensa los puntos quemados que se expanden y aclaran
los tonos medios (0: sin corrección).

**Capa de color (impresión)**: el **Soporte** (**Película transparente**, **Papel vegetal**) ajusta de una vez
la saturación, la claridad y la difusión; pasa a **Personalizado** en cuanto mueve uno de estos ajustes.
**Saturación (%)**, **Claridad (%)**, **Resolución de impresión (DPI)** (300 sirve para la mayoría de las
impresoras) e **Imprimir en espejo** (película pegada con la tinta hacia fuera).

**Simulación de la retroiluminación**: **Difusión de luz (mm)** e **Intensidad (%)** solo cambian la vista
previa **Simulación**.

## Ajustar la ganancia de punto { #régler-lengraissement-du-point }

1. **Probar la ganancia de punto…** prepara una cuadrícula de prueba en **Grabar**. Si ya se muestra un
   G-Code, la herramienta pregunta antes de sustituirlo.
2. Grábela en su vidrio con sus ajustes habituales. Tiene una fila por valor (0, 5, 10, 15 y 20, escritos a
   la izquierda) y 11 casillas, de 0 % a 100 %.
3. Delante de una luz, elija la fila cuyas casillas pasan de forma uniforme del negro al claro (la casilla
   del 50 % a medio camino).
4. Lleve su valor a **Ganancia de punto (%)**.

## Exportar { #exporter }

**Exportar los archivos de impresión…** pide una carpeta y escribe en ella, según el nombre de la imagen:
`…_gravure.png` (la capa negra), `…_couleur.png` (la capa de color a la resolución de impresión) y
`…_couleur.pdf` (la misma a escala exacta, si la placa cabe en una hoja A4). Si ya hay archivos de una
exportación anterior en la carpeta, la herramienta pregunta antes de sustituirlos.

Imprima el PDF **al 100 %**, sin escalar, y pegue la película en la parte trasera del vidrio, bien alineada
con el grabado.

## Trampas { #pièges }

- **El grabado se lee al revés**: se ha desmarcado el **Espejo horizontal** de la imagen «Separación»; debe
  seguir marcado.
- **La película no coincide con el grabado**: el PDF se imprimió con escalado. Vuelva a imprimir al 100 %.
- **Colores apagados** una vez iluminados: suba la **Saturación**, o pruebe **Papel vegetal**.
- **Tonos medios demasiado claros**: aumente la **Ganancia de punto (%)**.
