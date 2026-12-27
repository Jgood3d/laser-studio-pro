# Caja

[‹ Volver a las herramientas](outils.md)

**Herramientas › Generador de cajas…** Una caja con uniones de dedos, cuyas caras encajan como dedos. Los
ajustes están ordenados en secciones, de arriba abajo en el orden en que usted decide: la caja, el material,
la tapa, los compartimentos, el grabado y la decoración, las patas, las capas. Haga clic en el título de una
sección para plegarla: su resumen aparece junto al título («Compartimentos · 2 separador(es)»). La página
recuerda las secciones plegadas.

## Partir de un modelo { #partir-dun-modèle }

**Partir de** propone cajas ya hechas (caja sencilla, joyero, caja de té) y sus propios preajustes. El
modelo elegido se aplica enseguida; el trazo del láser (kerf), la holgura, el ancho de los dedos y el
espacio entre piezas, ajustados para su material, no cambian. El botón **⋯** guarda los ajustes mostrados
con un nombre (la herramienta pregunta antes de sustituir un preajuste con el mismo nombre) o elimina los
suyos. **Restablecer**, abajo de la ventana, vuelve a la caja sencilla; las decoraciones, las capas y el
material de la vista previa 3D se conservan.

## Cotas exteriores o interiores { #cotes-extérieures-ou-intérieures }

- **Exteriores**: el tamaño de la caja cerrada, vista desde fuera.
- **Interiores (útiles)**: el sitio que realmente podrá llenar. La altura va del fondo hasta justo debajo
  de la tapa: bajo la placa y su reborde para una tapa apoyada, bajo la placa corredera, o hasta el borde
  para una caja abierta. Práctico para guardar cartas o tarros de especias.

Una caja mide como máximo 1000 mm de lado.

## Las seis tapas { #les-six-couvercles }

![Las seis tapas](images/boite-couvercles.jpg)

- **Abierta**: sin parte superior (bandeja, vaciabolsillos).
- **Con dedos**: la parte superior se monta como las demás caras, pegada o fija.
- **Apoyada**: una placa del tamaño de la caja y un reborde que se pega debajo, que la centra.
- **Corredera**: la placa se desliza desde delante en una ranura de las paredes; la cara delantera es más
  baja.
- **Bisagra viva**: la pared trasera continúa con una zona ranurada que se dobla y después con la tapa, en
  una sola pieza.
- **Bisagra con eje**: placas perforadas se apilan alrededor de una varilla (no incluida); una de cada dos
  se pega en la pared trasera, las demás en la tapa.

Solo se muestran los ajustes de la tapa elegida: longitud de la zona ranurada, número y forma de las
bisagras, diámetro de la varilla, imanes de cierre, muesca para el dedo. Lo que hay que comprar aparte
(varilla, imanes) aparece bajo la vista previa, en la línea **Necesitará**.

## El material y el kerf { #la-matière-et-le-kerf }

El **kerf** es el ancho de material quemado por el láser, a menudo de 0,1 a 0,2 mm: la herramienta agranda
cada pieza la mitad de ese valor, para que los dedos encajen sin holgura. Para medirlo, corte un pequeño
peine de prueba (una tira de 50 mm con algunos dedos, y la tira que recibe sus ranuras) con un kerf de 0: si
el montaje baila, aumente el kerf 0,02 mm y vuelva a empezar hasta que encaje firme a mano.

En **Ajustes finos**: el ancho de los dedos (automático: tres veces el grosor), la **Holgura de ajuste** de
las piezas que deben deslizarse (tapa apoyada, placa corredera, separadores) y el espacio entre piezas en
la plancha.

## Los compartimentos { #compartiments }

Unos separadores dividen el interior a lo ancho y a lo hondo. Los compartimentos son iguales, o siguen
proporciones: «1:2:1» da un compartimento central el doble de ancho que los otros dos.

## Grabado y decoración { #gravure-et-décor }

- **+ Texto** añade un texto en la cara elegida: escríbalo directamente en la lista. **+ Imagen SVG…**
  añade un dibujo.
- La cara se elige en la lista **Cara**, o con un clic en la cara en el plano de corte.
- Bajo la lista, el editor ajusta la decoración elegida: fuente, altura, negrita, cursiva, desplazamiento.
  También puede arrastrar la decoración con el ratón en la vista previa.
- Una decoración colocada en una cara que la caja no tiene (la parte superior de una caja abierta) se señala
  bajo la vista previa y no se graba.
- La herramienta también puede grabar un motivo en la parte superior (mariposa, hoja, estrella, mandala) y
  el número de cada pieza, para el montaje.

Las decoraciones se conservan con los demás ajustes de una apertura a otra.

## La vista previa { #laperçu }

El **plano de corte** muestra las piezas tal como se colocarán. Se hace zoom con la rueda o con los
botones, se mueve arrastrando y se vuelve a la vista completa con un doble clic. La línea bajo la vista
previa da las dimensiones, el número de piezas, el tamaño de la plancha y si cabe en la mesa. La pestaña
**Caja montada (3D)** muestra la caja montada: arrastre para girarla, abra la tapa, separe las piezas para
ver el montaje, elija el material o guarde la imagen en PNG.

La caja se calcula en segundo plano: la ventana no se congela, ni siquiera con una caja grande o muchos
separadores.

## Los errores { #erreurs }

Una caja imposible (altura demasiado pequeña para el grosor…) se señala en rojo abajo de la ventana, y bajo
el campo en cuestión, rodeado de rojo. Cuando la corrección es segura, un botón la hace con un clic («Poner
18,0 mm»). **Importar** queda en gris hasta que se corrija.

## Importar { #importer }

**Importar** coloca una pieza por objeto en la capa de corte: los agujeros y las ranuras quedan con su
pieza, que se mueve con un solo clic. Los grabados van a la capa de grabado. Si la plancha es más grande que
la mesa, la importación sigue siendo posible: las piezas quedan seleccionadas y **Anidado automático** las
reparte en la mesa.
