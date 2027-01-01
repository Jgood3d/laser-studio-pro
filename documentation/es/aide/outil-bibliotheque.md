# Biblioteca de modelos

[‹ Volver a las herramientas](outils.md)

**Herramientas › Biblioteca…** (o el botón del lienzo vacío): la primera página de la ventana de los
generadores. Modelos listos para grabar, ordenados por categoría: medallas, llaveros, tótems, bolas de
Navidad, escritorio…

## Encontrar un modelo

- **Buscar un modelo…**: escriba una o varias palabras («bola nombre»); cada palabra se busca en el
  título, la descripción, las palabras clave y la categoría, sin tener en cuenta los acentos.
- **Categorías**: cada una muestra el número de modelos encontrados; una categoría sin resultado aparece en
  gris. Cuando nada coincide, **Borrar la búsqueda** vuelve a mostrar todos los modelos.
- **Orden**: los más recientes primero, o por nombre.
- Bajo cada miniatura, «Ajustable» señala un modelo cuyas dimensiones se pueden ajustar, «Foto» un modelo
  que viene con una foto. Para un montaje (lámpara, banco, caja de luz…), la miniatura es la foto de la
  pieza montada.

## La ficha del modelo

Un doble clic, **Intro** o **Detalles…** abre la ficha del modelo en la misma ventana; **‹ Todos los
modelos** (o Alt+Izquierda) vuelve a la cuadrícula. A la izquierda, los ajustes, ordenados en secciones
plegables:

- **Modelo**: las opciones (forma, motivo…);
- **Material**: el grosor de la madera (de 2,5 a 6 mm para todos los montajes) y la **Holgura de las
  ranuras** (0,1 mm por defecto) que se añade al grosor en cada ranura. Mida su tabla; si el montaje queda
  demasiado apretado, aumente la holgura. Se recuerda de un modelo a otro;
- **Dimensiones**, **Decoración**, **Nombres** para los modelos ajustables;
- **Textos**: contenido, fuente y tamaño de cada texto;
- **Imágenes**: cuando el modelo reserva una zona para una imagen (el reloj, por ejemplo), haga clic en
  **Elegir una imagen…** y después encuádrela: arrástrela, haga zoom con la rueda o el control deslizante,
  doble clic para volver a centrarla. Solo se graba la parte visible en la zona, dentro de su forma.

A la derecha, la vista previa sigue sus elecciones; se calcula sin bloquear la ventana. Debajo: el tamaño de
lo que se importará y el número de piezas. Las pestañas muestran también la **Foto** de la pieza terminada,
el **Archivo SVG** y la **Licencia**: autores, licencia (lo que permite hacer), origen, créditos e
instrucciones de montaje. Si el modelo es más grande que la mesa de su grabador, un aviso lo indica (o
indica que cabe una vez girado): la importación sigue siendo posible.

Si el modelo sobresale de la mesa, la importación propone **repartir sus piezas en varias placas** (u ordenarlas
en una sola si basta). Cada pieza queda entera, con sus agujeros y grabados. Encima del lienzo, la barra **Placa**
cambia de una a otra, añade una (**+**) o quita una (**−**). El grabado solo afecta a la placa mostrada; **Poner
todo en cola** las calcula todas y las añade a la cola de trabajos, que espera entre dos placas a que haya cambiado
el material. Para un dibujo ya en el editor: **Repartir en varias placas…**, en el menú del anidado.

**Importar** coloca el modelo en el editor, con los ajustes de la ficha; desde la cuadrícula, se importa con
sus ajustes por defecto. **Restablecer** vuelve a poner los ajustes por defecto del modelo (en la ficha) o
borra la búsqueda (en la cuadrícula). La ventana recuerda la categoría, la búsqueda, el orden y el último
modelo abierto.

## Recibir los nuevos modelos { #mettre-a-jour }

**Actualizar…**, debajo de la cuadrícula, descarga la última biblioteca sin cambiar la versión de Laser Studio
Pro. La ventana indica la biblioteca en uso (original o descargada, con su canal y su fecha). Elija un canal y
después **Descargar**:

- **Estable**: los modelos terminados;
- **Desarrollo**: modelos **en preparación**. Todavía pueden cambiar: haga antes una prueba en un retal.

La descarga (unos pocos megabytes) se puede cancelar en cualquier momento. Los modelos aparecen enseguida en la
cuadrícula. El archivo recibido se comprueba antes de usarlo: si hay un corte o un error, su biblioteca queda
como estaba.

- La biblioteca descargada **sustituye** a la incluida con el programa: un modelo retirado o con otro nombre
  desaparece, por tanto, de la cuadrícula. **Volver a la biblioteca original** la borra y usa de nuevo la del
  programa.
- Sus proyectos no cambian: un modelo ya importado queda tal cual. Sus propios modelos, añadidos en una carpeta
  `resources/library/` junto al programa, se conservan; si uno tiene el mismo nombre que un modelo descargado,
  se muestra el suyo.
- Cuando instala una versión de Laser Studio Pro más reciente que la biblioteca descargada, el programa vuelve a
  usar la suya.
- **Requiere una versión más reciente de Laser Studio Pro**: este modelo usa una función que su versión no
  tiene. Puede verlo, pero no importarlo.

Laser Studio Pro solo se conecta a Internet cuando hace clic en **Descargar**.

Para añadir sus propios modelos, véase
[Modelos de la biblioteca](https://jgood3d.github.io/laser-studio-pro/contribuer/modeles-bibliotheque/) (en
francés).

La ventana de los generadores, sus botones y sus atajos se describen en [Las herramientas](outils.md).
