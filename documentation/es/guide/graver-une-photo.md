# 6. Cómo grabar una foto

**Ejemplo: «Nunca he grabado nada y quiero grabar una foto de mi perro en una tablilla de madera de
10 × 10 cm».**

## Paso 1 — Elegir una buena foto

Una foto **bien contrastada**, con un motivo nítido y un fondo sencillo, da los mejores resultados. Evite
las fotos oscuras o borrosas: el grabado no puede salvar una mala foto.

## Paso 2 — Cargar la foto

1. Abra el paso **Preparar** (arriba de la ventana). Elija primero su material en la lista **Material**,
   arriba a la derecha del lienzo: la foto recibirá enseguida el preajuste de imagen correspondiente
   (paso 4).
2. En el lienzo vacío, haga clic en **Importar un archivo** (o en el botón grande **Importar SVG / DXF /
   imagen**, encima del lienzo), o simplemente arrastre el archivo a la ventana. Se aceptan PNG, JPEG,
   BMP, WebP y TIFF.

![El lienzo vacío de Preparar: importar un archivo, dibujar o partir de un modelo](images/17-accueil-du-canevas.png)

La foto se convierte en un objeto del lienzo. Al seleccionarla, muestra sus ajustes en el panel de
propiedades, a la derecha, y sus botones en la barra encima del lienzo (recortar, girar, voltear,
eliminar…).

![La foto en el lienzo: la vista previa tramada, sus ajustes a la derecha](images/14-photo-reglages.png)

## Paso 3 — Ajustar el tamaño

En el **panel de propiedades**, a la derecha, bajo los ajustes de la imagen, introduzca el **Ancho**
deseado en milímetros (aquí 100), o arrastre las asas de la foto. Deje cerrada la pequeña cadena a la
derecha de los campos **Ancho** y **Alto** (**Mantener la proporción**): la altura sigue y la foto no se
deforma.

> **Empiece en pequeño.** Una foto de 30 cm tarda varias horas; una de 10 cm, una media hora. El tiempo
> estimado aparece abajo a la derecha de la ventana en cuanto se calcula el G-Code; el botón del
> cronómetro, arriba de la ventana (**Estimar el tiempo de grabado**), también lo da, sin calcularlo todo.

## Paso 4 — Elegir el preajuste de imagen

En los ajustes de la foto, la lista **Preajuste de imagen** propone ajustes de partida para cada material.
Si eligió el material antes de importar la foto, ya tiene su preajuste; si no, elija:

- **Madera clara**, **Cuero** o **Corcho**: el láser oscurece lo que quema;
- **Pizarra**, **Aluminio anodizado**, **Vidrio pintado de negro**…: el láser aclara, y el programa invierte
  la foto (**Invertir colores (negativo)**) para que el resultado se le parezca.

## Paso 5 — Ajustar la imagen

Ajuste **Brillo**, **Contraste** y **Gamma** mirando la foto en el lienzo; un poco de **Nitidez** (de 20
a 40) realza los detalles, por ejemplo los ojos de un retrato. Cada cambio se deshace con **Ctrl+Z**.

En madera, una vista previa un poco **más clara** de lo deseado suele ser lo correcto: la madera se oscurece
al grabarla.

## Paso 6 — Elegir el tramado

Un láser no sabe hacer gris: en cada punto, graba o no graba. El **tramado** imita los matices mediante la
densidad de los puntos, como una foto en un periódico.

- **Floyd-Steinberg**: la elección correcta para una primera foto.
- **Jarvis, Judice & Ninke** o **Stucki**: un grano más fino, muy bueno para los retratos.
- **Seuil Simple (Binaire)** (umbral simple): blanco o negro, sin matices, para un logotipo o un texto.

Los nombres de los tramados aparecen tal cual en el programa. El tramado se elige en la lista
**Algoritmo**, en los ajustes de la foto. ¿Duda? El botón **Algoritmo de tramado**, en la barra encima del
lienzo cuando la foto está seleccionada, muestra su foto con cada tramado: haga clic en el que le guste.

## Paso 7 — Comprobar la capa

La foto se graba con los ajustes de su capa (en modo *Grabado relleno*, **Grabado** por defecto), elegida en
el panel de propiedades. En el paso **Configurar**, compruebe que está seleccionado el **material**
correcto, con la potencia encontrada en el capítulo 5.

## Paso 8 — Comprobar en Grabar

Abra el paso **Grabar**: el G-Code se calcula solo, sin botón que pulsar, y se recalcula tras cada cambio.
Ve lo que hará el láser, con los colores del material elegido, la posición en la mesa, el número de líneas
y el **tiempo estimado**. Una foto grande tarda más en calcularse: el cálculo arranca igualmente solo, y
**Cancelar** lo detiene si hace falta.

![El paso Grabar: el trabajo en la mesa, su posición y sus estadísticas](images/15-photo-apercu-2d.png)

El botón **Simular** (▶, a la derecha de la vista previa) reproduce el recorrido del láser en unos quince
segundos.

## Paso 9 — Colocar, encuadrar, grabar

Arriba a la derecha de **Grabar**, el bloque **Lanzamiento** tiene un solo botón grande cuyo texto le dice
lo que queda por hacer: **Conectar**, **Origen** (homing), **Encuadrar** y después **Iniciar**. Sígalo:

1. Ponga la tablilla en la mesa y haga el **enfoque** (§ 3.5).
2. Haga clic en **Encuadrar** (o F6): el cabezal recorre el contorno de la foto. Ajuste la tablilla si hace
   falta y vuelva a encuadrar.
3. Póngase las **gafas** y encienda la extracción.
4. Haga clic en **Iniciar** (o **Ctrl+Intro**). Una única ventana resume la seguridad y lo que pueda fallar;
   léala y confirme.

![Antes de cada grabado, una única ventana de confirmación](images/12-confirmation-avant-gravure.png)

5. Una **cuenta atrás** de 5 segundos, con un pitido suave cada segundo, le da tiempo de ponerse las gafas.
   **Cancelar** (o Esc) lo detiene todo.

![La cuenta atrás: tiempo para ponerse las gafas de protección](images/12b-compte-a-rebours.png)

6. El grabado se abre en su propia pestaña, junto a **Grabar**. **Quédese junto a la máquina** durante todo
   el grabado: en la pestaña, el trazo rojo muestra lo ya grabado, con el avance en porcentaje.

Una vez terminado el grabado, espere unos segundos a que se disipe el humo antes de abrir la tapa; limpie la
superficie con un paño ligeramente húmedo para quitar el hollín.
