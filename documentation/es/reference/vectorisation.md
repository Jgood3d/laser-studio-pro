# La vectorización de imagen

La vectorización convierte una imagen hecha de puntos (un logotipo en PNG, un dibujo escaneado, la foto de
un boceto) en **dibujo vectorial**: trazados nítidos, que se pueden ampliar sin desenfoque, modificar nodo a
nodo y sobre todo **cortar** con el láser. Para la diferencia entre los dos tipos de imagen, véase
[Las imágenes vectoriales](../aide/images-vectorielles.md).

![La herramienta Vectorización de imagen: los ajustes a la izquierda, la imagen original en el centro, el resultado a la derecha (interfaz en francés)](../images/screenshots/02-onglet-vectorisation-d-image.png)

## Cuándo usarla

- **Sí** para un logotipo, un pictograma, un texto, un dibujo de líneas, una silueta: formas nítidas y
  bien contrastadas.
- **No** para una foto que se quiere grabar tal cual: impórtela en **Preparar**, donde el tramado reproduce
  sus matices (véase [Cómo grabar una imagen](../aide/graver-une-image.md)). Una foto vectorizada se
  convierte en un cartel de unas pocas manchas de color, lo que también puede ser un efecto buscado.

## Dónde encontrarla

- Menú **Herramientas › Vectorización de imagen**;
- o, en un lienzo vacío de **Preparar**, el botón grande **Vectorizar una imagen**.

La herramienta se abre como un paso más, en la cabecera de la ventana, y se cierra con su cruz.

La pantalla tiene tres partes: los **Ajustes** a la izquierda, la **Imagen original** en el centro, la
**Vista previa SVG** a la derecha (botones **−**, **Ajustar** y **+** para el zoom). El resultado se vuelve a
calcular solo con cada cambio de ajuste; bajo los botones, una línea indica el número de trayectos generados.

Para cargar una imagen (PNG o JPEG): botón **Cargar imagen (o arrastrar y soltar)**, arrastrar el archivo
sobre la ventana, o **Ctrl+V** para pegar una imagen copiada en otro sitio. La barra encima de la imagen
permite girarla o quitarla.

## Los ajustes

| Ajuste | Qué hace |
|---|---|
| **Modo** | **Blanco y negro**: todo lo oscuro se convierte en una sola forma negra. **Color**: la imagen se reduce a unos pocos colores, y cada color se convierte en un trazado aparte. |
| **Render** | **Relleno (grabado)**: formas llenas, para grabar. **Contorno (corte)**: solo el borde de las formas, que el láser seguirá. |
| **Línea central (evita líneas duplicadas)** | Solo en blanco y negro. Un trazo dibujado se reduce a una sola línea, por su centro, en lugar de quedar rodeado por sus dos bordes. Ideal para un dibujo de líneas que se graba en una sola pasada. |
| **Umbral de relleno sólido (px)** | Con la línea central: por encima de este grosor, en píxeles de la imagen, una zona sigue siendo una forma llena en lugar de reducirse a una línea. Las manchas grandes siguen llenas, los trazos finos se convierten en líneas. |
| **Grosor de línea** | El grosor, en milímetros, de los trazos del contorno y de las líneas centrales en el archivo SVG. Cambia la visualización, no el ancho del trazo del láser. |
| **Umbral automático** | Marcado, el programa elige por sí mismo dónde está el límite entre claro y oscuro. |
| **Umbral** | Desmarque **Umbral automático** para ajustar este límite a mano: hacia la izquierda, solo cuentan los tonos muy oscuros; hacia la derecha, también los grises. |
| **Invertir** | Intercambia lo claro y lo oscuro: para un dibujo blanco sobre fondo negro. |
| **Suavizado** | Suaviza la imagen antes del cálculo: menos pequeñas irregularidades en los bordes. 0: ninguno. |
| **Simplificación** | 0: el trazado sigue la imagen lo más de cerca posible. Cuanto más sube el valor, menos nodos hay y más suaves son las curvas, a costa de los pequeños detalles. |
| **Área mínima** | Las manchas más pequeñas que esta superficie (en píxeles de la imagen) se ignoran: útil contra el polvo de un escaneo. |
| **Número de colores** | Solo en modo **Color**: el número de colores conservados (de 2 a 32). |

**Tamaño de salida**: **Ancho**, **Alto** y **Unidad** (mm, cm o pulgadas) del dibujo producido. **Mantener
proporciones** conserva la relación ancho / alto de la imagen.

## Recuperar el resultado

- **Enviar al editor vectorial**: el dibujo llega al lienzo de **Preparar**, listo para colocarlo,
  modificarlo, grabarlo o cortarlo. Las formas llenas van a las capas como en un archivo SVG importado (el
  negro a grabado, el rojo a corte); los contornos y las líneas centrales van a la capa de corte. Cambie
  después la capa de un objeto si hace falta (véase
  [Cómo grabar o cortar con una imagen vectorial](../aide/graver-decouper-vectoriel.md)).
- **Exportar como SVG…**: guarda el dibujo en un archivo, para retomarlo en Inkscape u otro programa.

## Ejemplo: cortar un logotipo en contrachapado

1. **Herramientas › Vectorización de imagen**, y después cargue el logotipo (negro sobre fondo blanco).
2. **Modo**: **Blanco y negro**; **Render**: **Contorno (corte)**.
3. Mire la vista previa: ¿agujeros o manchas parásitas? Aumente un poco el **Suavizado** y el **Área
   mínima**. ¿Bordes escalonados? Suba la **Simplificación** a 1 o 2.
4. **Ancho**: 100 mm, **Mantener proporciones** marcado.
5. Haga clic en **Enviar al editor vectorial**.
6. En **Preparar**, coloque el logotipo; compruebe en **Configurar** la velocidad, la potencia y las pasadas
   de la capa de corte, y después genere y grabe como de costumbre.

## Trampas y consejos

- **Parta de una imagen nítida**, bastante grande (al menos 1000 píxeles de ancho para un logotipo) y bien
  contrastada. Una imagen borrosa o un JPEG muy comprimido dan bordes mordidos.
- **Un dibujo de líneas cortado dos veces**: en **Contorno (corte)**, cada trazo tiene dos bordes, es decir,
  dos trazados uno al lado del otro. Marque **Línea central** para conservar solo uno.
- **Todo sale negro o todo ha desaparecido**: desmarque **Umbral automático** y ajuste el **Umbral** a mano,
  o pruebe **Invertir**.
- **Demasiados nodos** (editor lento, corte a tirones): suba la **Simplificación**.
- **En color**, conserve pocos colores: cada uno se convierte en un trazado que hay que poner en su capa.
- Para **grabar** una foto, no use esta herramienta: impórtela directamente en **Preparar**.
