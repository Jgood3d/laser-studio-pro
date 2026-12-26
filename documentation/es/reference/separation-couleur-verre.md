# La separación de color / vidrio

Esta herramienta prepara una imagen en color para una **caja de luz**: una placa de vidrio pintada de negro,
grabada con el láser, con una película impresa en color pegada detrás. Iluminado desde atrás, el conjunto da
una imagen luminosa y llena de color.

<div class="grid" markdown>

![La capa negra grabada sobre vidrio pintado](../images/result-black-layer.jpg)

![La capa de color impresa sobre película transparente](../images/result-color-layer.jpg)

![Las dos montadas, retroiluminadas](../images/result-backlit.jpg)

![La misma caja de luz, a la luz del día](../images/result-ambient.jpg)

</div>

## El principio

La imagen se separa en dos **capas** del mismo tamaño:

- la **capa negra (grabado)** lleva las sombras y los detalles. El láser retira la pintura negra del vidrio
  allí donde la imagen es clara: la luz pasa por esos lugares;
- la **capa de color (impresión)** lleva los colores. Se imprime en una película transparente (o papel
  vegetal), pegada detrás del vidrio, bien alineada con el grabado.

La capa negra es una imagen corriente del lienzo de **Preparar**: se ajusta y se graba como cualquier
imagen. La capa de color se exporta como archivo para imprimir.

## Dónde encontrarla

Menú **Herramientas › Separación de color / vidrio**. La herramienta se abre como un paso más, en la
cabecera de la ventana, y se cierra con su cruz.

La pantalla tiene dos partes: la columna de ajustes a la izquierda y cuatro vistas previas a la derecha:

- **Original**: la imagen cargada, con un marco rojo que muestra la zona conservada cuando se recorta;
- **Archivo de grabado**: la capa negra, tal como la recibirá el láser;
- **Archivo de impresión**: la capa de color;
- **Simulación**: el resultado esperado, el grabado y el color superpuestos delante de una luz.

Para cargar la imagen: botón **Cargar imagen (o arrastrar y soltar)**, o arrastre el archivo sobre la
ventana.

## La imagen «Séparation» del lienzo

En cuanto se carga una imagen, aparece en el lienzo de **Preparar** una imagen llamada **Séparation**. Es la
capa negra. Recibe de entrada los ajustes del vidrio:

- **fondo negro** y **negativo** (casilla **Invertir colores (negativo)**): sobre vidrio pintado, el láser
  aclara lo que quema;
- **espejo horizontal**: se graba la parte trasera del vidrio, así que la imagen debe darse la vuelta para
  leerse al derecho desde delante.

El brillo, el contraste, la gamma, el tramado, el negativo, el espejo y la resolución se ajustan en esta
imagen, en **Preparar**, como en cualquier foto (véase [Cómo grabar una imagen](../aide/graver-une-image.md)).
El grabado se lanza después normalmente, desde el paso **Grabar**. Las vistas previas de la separación
siguen estos ajustes.

## Los ajustes

### Placa de vidrio

| Ajuste | Qué hace |
|---|---|
| **Mantener las proporciones de la imagen** | Marcado, la placa conserva la relación ancho / alto de la imagen. |
| **Ancho (mm)** y **Alto (mm)** | El tamaño de la placa, y por tanto de la imagen grabada y de la imagen impresa. |
| **DPI de impresión** | La finura del archivo de color que se imprime. 300 DPI bastan para la mayoría de las impresoras. |
| **Encuadre** | Cuando las proporciones son libres: **Recortar** corta lo que sobresale, **Estirar** deforma la imagen para llenar la placa. |

Debajo, la línea **Resolución de grabado** recuerda la de la imagen «Séparation» del lienzo. Las dimensiones
de la placa son las de esa imagen: así las dos capas tienen exactamente el mismo tamaño.

### Recorte de la imagen

Activo cuando **Mantener las proporciones de la imagen** está desmarcado y el **Encuadre** es **Recortar**.
**Zoom del recorte**, **Posición horizontal** y **Posición vertical** eligen la parte de la imagen que se
conserva (el marco rojo de la vista previa **Original**). **Restablecer recorte** vuelve a la imagen entera.

### Capa negra (grabado)

| Ajuste | Qué hace |
|---|---|
| **Ganancia de punto (%)** | Los puntos quemados se extienden un poco sobre el vidrio, lo que aclara los tonos medios. Aumente este valor si los tonos medios salen demasiado claros tras el grabado. 0: ninguna corrección. |
| **Probar la ganancia de punto…** | Prepara una cuadrícula de prueba para grabar en su vidrio y encontrar el valor adecuado (véase más abajo). |

### Capa de color (impresión)

| Ajuste | Qué hace |
|---|---|
| **Soporte** | **Película transparente** o **Papel vegetal** ajustan de una vez la saturación, la claridad y la difusión de la luz para ese soporte; **Personalizado** conserva sus valores. |
| **Saturación** | La viveza de los colores impresos. El vidrio y la película los apagan: se refuerzan un poco. |
| **Claridad de la capa** | Aclara u oscurece la capa de color. |
| **Espejo horizontal (impresión)** | Márquelo si la película se pega con la tinta hacia fuera (la imagen se ve entonces a través de la película). |

### Simulación de retroiluminación

**Difusión de luz (mm)** e **Intensidad de retroiluminación** solo cambian la vista previa **Simulación**:
imitan la luz de su caja, para juzgar el resultado antes de grabar.

### Exportar

**Exportar separación…** pide una carpeta y escribe en ella tres archivos, con el nombre de la imagen:

- `…_gravure.png`: la capa negra, tal como la recibe el láser (como archivo);
- `…_couleur.png`: la capa de color, a la resolución de impresión;
- `…_couleur.pdf`: la misma, a escala exacta, lista para imprimir. Solo se crea si la placa cabe en una
  hoja A4.

## Ajustar la ganancia de punto

1. Haga clic en **Probar la ganancia de punto…**: aparece una cuadrícula de prueba en el paso **Grabar**.
2. Grábela en su vidrio, con la resolución, la velocidad y la potencia habituales. Tiene una fila por valor
   (0, 5, 10, 15 y 20, escritos a la izquierda) y 11 casillas, del 0 % (pintura intacta) al 100 % (vidrio
   despejado).
3. Ponga el vidrio delante de una luz. Elija la fila cuyas casillas pasan de manera regular del negro al
   claro: la casilla del centro (50 %) debe parecer a medio camino.
4. Lleve el valor de esa fila a **Ganancia de punto (%)**.

## Ejemplo: una caja de luz de 150 × 100 mm

1. Material: una placa de vidrio pintada de negro por un lado, una película transparente para impresora
   (de chorro de tinta o láser según su impresora), un marco con iluminación LED.
2. **Herramientas › Separación de color / vidrio**, y después cargue una imagen colorida y contrastada.
3. **Ancho (mm)**: 150. Con las proporciones conservadas, la altura sigue; para una placa de 100 mm,
   desmarque **Mantener las proporciones de la imagen**, elija **Recortar** y coloque el marco.
4. Si no lo ha hecho ya, ajuste la **Ganancia de punto (%)** con la cuadrícula de prueba.
5. Pase a **Preparar**: ajuste la imagen «Séparation» (brillo, contraste, tramado) mirando la vista previa
   **Simulación** de la separación.
6. Vuelva a la separación, **Soporte**: **Película transparente**, y después **Exportar separación…**.
7. Imprima el PDF **al 100 %**, sin escalado (la opción «Ajustar a la página» de la impresora debe estar
   desactivada).
8. Coloque el vidrio con la pintura hacia arriba, haga un encuadre y luego grabe desde **Grabar**.
9. Limpie el vidrio, pegue la película detrás alineándola con cuidado sobre el grabado, y coloque el
   conjunto en la caja de luz.

## Trampas y consejos

- **El grabado se lee al revés**: se ha desmarcado el espejo horizontal de la imagen «Séparation». Se graba
  la parte trasera del vidrio: debe seguir marcado.
- **La película no coincide con el grabado**: el PDF se imprimió con escalado. Vuelva a imprimirlo al 100 %
  y mida la impresión con una regla.
- **Los colores salen apagados** una vez iluminados: suba la **Saturación**, o pruebe **Papel vegetal**, que
  difunde mejor la luz.
- **Los tonos medios son demasiado claros**: aumente la **Ganancia de punto (%)**.
- **El mensaje «La capa negra aún se está calculando»**: espere un momento antes de exportar.
- **No hay PDF**: la placa supera una hoja A4. Imprima el archivo `…_couleur.png` a su resolución, al
  100 %, con un programa que respete los DPI.
