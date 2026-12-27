# Glosario

Las palabras del grabado láser y de Laser Studio Pro, explicadas en una o dos frases, con un enlace a la
página que las trata con más detalle.

## A

**Alarma**: estado de seguridad del grabador (mensaje `ALARM:` seguido de un número): se niega a moverse
mientras no se haya desbloqueado. Véase [Errores y alarmas de GRBL](materiel/erreurs-grbl.md).

**Anidado**: colocación automática de las piezas lo más juntas posible en la placa, para desperdiciar el
mínimo de material. Véase [Las herramientas](aide/outils.md#anidado-automático).

**Arco de entrada y salida**: en el corte, el láser se enciende junto al contorno y se une a él con un cuarto
de círculo, para que la marca de la perforación no caiga en el borde de la pieza. Véase [El
kerf](comprendre/kerf.md).

**Asistencia de aire (air assist)**: un pequeño compresor sopla aire sobre el punto del láser. Aleja el humo y
las llamas, da cortes más limpios y ensucia menos la lente. Se enciende capa por capa (comando `M8`). Véase
[Entender las capas y los materiales](aide/calques-et-materiaux.md).

## C

**Capa**: un grupo de objetos grabados con los mismos ajustes: modo (grabado relleno, corte, marcado),
velocidad, potencia, número de pasadas. Cada objeto del dibujo pertenece a una capa. Véase [Entender las capas
y los materiales](aide/calques-et-materiaux.md).

**Compagnon**: pequeño programa instalado en una Raspberry Pi (o un PC) conectada al grabador, que permite
grabar a distancia desde Laser Studio Pro. Véase [Compagnon](compagnon.md).

**Corte**: modo de capa en el que el láser sigue el contorno de los objetos, despacio y con fuerza, para
atravesar el material. Véase [El paso Configurar](reference/configurer.md).

## D

**Desbloquear**: comando (`$X`) que saca al grabador de una alarma. Hágalo solo después de haber revisado la
máquina. Véase [Errores y alarmas de GRBL](materiel/erreurs-grbl.md).

**Dibujo vectorial**: un dibujo descrito por trazados (líneas, curvas) y no por puntos. Se amplía sin
desenfoque y se puede cortar. Véase [Las imágenes vectoriales](aide/images-vectorielles.md).

**DPI**: *dots per inch*, puntos por pulgada (una pulgada = 25,4 mm). Otra forma de expresar la resolución de
una imagen: 254 DPI equivalen a 10 líneas por mm. Véase [Cómo grabar una
imagen](aide/graver-une-image.md#la-resolución).

**DXF**: formato de archivo de dibujo técnico, procedente de los programas de CAD. Se importa como un SVG.
Véase [Cómo grabar o cortar con una imagen vectorial](aide/graver-decouper-vectoriel.md).

## E

**Encuadre**: el cabezal del láser recorre el contorno del trabajo, con el láser apenas encendido, para
comprobar que cae bien sobre la pieza antes de grabar. Véase [Origen, homing y
encuadre](comprendre/origine-et-cadrage.md).

**Enfoque**: la distancia correcta entre el láser y el material, aquella en la que el punto de luz es más
pequeño y más intenso. Véase [Enfoque y tamaño del punto](comprendre/focale.md).

**Escala de grises**: una imagen sin colores, hecha solo de grises, del negro al blanco. Véase [Entender los
modos de grabado](aide/modes-de-gravure.md).

## F

**Final de carrera**: pequeño interruptor situado al final de un eje. Avisa al grabador de que el cabezal ha
llegado al borde; es necesario para el homing. Véase [Origen, homing y
encuadre](comprendre/origine-et-cadrage.md).

## G

**G-Code**: el lenguaje que entiende el grabador: líneas de texto como «ve a X 10 Y 20» o «enciende el láser
al 50 %». Laser Studio Pro lo calcula a partir de su dibujo y después lo envía línea a línea. Véase
[Grabadores compatibles](materiel/graveurs-compatibles.md).

**Ganancia de punto**: sobre vidrio pintado, cada punto quemado se extiende un poco; los tonos medios salen
más claros de lo previsto. La separación de color / vidrio sabe compensarlo. Véase [La separación de color /
vidrio](reference/separation-couleur-verre.md).

**Grabado en relieve**: grabar el material a más o menos profundidad según una imagen, por capas sucesivas,
para obtener un volumen. Véase [El grabado en relieve](reference/gravure-en-relief.md).

**Grabado relleno**: modo de capa en el que el láser barre el interior de las formas, línea tras línea, como
una impresora. Así se graban también las imágenes. Véase [El paso Configurar](reference/configurer.md).

**GRBL**: el pequeño programa que funciona en la placa electrónica de la mayoría de los grabadores de diodo.
Recibe el G-Code y mueve los motores y el láser. Laser Studio Pro habla con los grabadores GRBL. Véase
[Grabadores compatibles](materiel/graveurs-compatibles.md).

## H

**Homing (vuelta al origen)**: el cabezal va a tocar sus finales de carrera para conocer su posición exacta en
la mesa. Un grabador sin finales de carrera no sabe hacerlo, lo que no impide grabar. Véase [Origen, homing y
encuadre](comprendre/origine-et-cadrage.md).

## I

**Imagen de mapa de bits**: una imagen hecha de puntos (píxeles): foto, PNG, JPEG. Se graba línea a línea, con
tramado. Lo contrario de vectorial. Véase [Las imágenes vectoriales](aide/images-vectorielles.md).

## J

**Jog**: mover el cabezal a mano, con las flechas del panel **Grabadora**, por ejemplo para colocarlo encima
de la pieza. Véase [El paso Grabar](reference/graver.md).

## K

**Kerf (sangría)**: el ancho de la franja de material que quema el láser al cortar, a menudo de 0,1 a 0,2 mm.
Por eso una pieza cortada es un poco más pequeña que el dibujo. Véase [El kerf](comprendre/kerf.md).

## L

**Láser de diodo**: el tipo de láser de los grabadores domésticos más comunes: un pequeño módulo montado en el
cabezal. Laser Studio Pro está hecho para ellos. Véase [Grabadores
compatibles](materiel/graveurs-compatibles.md).

**Líneas por mm**: el número de líneas grabadas por milímetro cuando el láser barre una superficie o una
imagen. Cuantas más hay, más fino y más largo es el grabado; de 5 a 10 suelen bastar. Véase [Cómo grabar una
imagen](aide/graver-une-image.md#la-resolución).

## M

**M3 y M4**: las dos formas de encender el láser en GRBL. **M3** mantiene una potencia fija; **M4** (dinámica)
baja la potencia cuando el cabezal frena, lo que evita esquinas demasiado quemadas. Véase [Entender los modos
de grabado](aide/modes-de-gravure.md).

**Macro**: unas líneas de G-Code que se envían al grabador con un clic (encender la asistencia de aire, ir a
un punto…). Véase [Ajustes](reference/parametres.md#macros).

**Mapa de profundidad**: una imagen en escala de grises en la que cada gris da una profundidad. Sirve para el
grabado en relieve. Véase [El grabado en relieve](reference/gravure-en-relief.md).

**Marcado**: modo de capa en el que el láser sigue el contorno de los objetos sin atravesar el material: un
trazo grabado en la superficie. Véase [El paso Configurar](reference/configurer.md).

**Material (perfil)**: un conjunto de ajustes de capas (velocidad, potencia, pasadas) guardado para un
material: contrachapado de 3 mm, cuero, pizarra… Véase [Entender las capas y los
materiales](aide/calques-et-materiaux.md).

**Matriz de prueba**: una cuadrícula de pequeños cuadrados grabados cada uno con una velocidad y una potencia
distintas, para encontrar de un vistazo el ajuste adecuado para un material. Véase [Cómo encontrar los ajustes
adecuados para un material](guide/trouver-les-reglages.md).

**Mesa (área de trabajo)**: la superficie que puede recorrer el cabezal, en milímetros. Su tamaño se ajusta en
los **Ajustes del grabador**. Véase [Ajustes](reference/parametres.md).

## N

**Negativo**: invertir lo claro y lo oscuro de una imagen. Imprescindible en un material oscuro (pizarra,
vidrio pintado, aluminio anodizado), en el que el láser aclara lo que quema. Véase [Cómo grabar una
imagen](aide/graver-une-image.md).

## O

**Origen**: el punto de partida del trabajo, a partir del cual el grabador coloca el dibujo: una esquina de la
pieza, su centro o la posición actual del cabezal. Véase [Origen, homing y
encuadre](comprendre/origine-et-cadrage.md).

## P

**Parada de emergencia**: el botón rojo **PARADA DE EMERGENCIA** (tecla **F9**) apaga el láser y detiene la
máquina en el acto. Véase [Durante el grabado](guide/pendant-la-gravure.md).

**Pasada**: un recorrido completo del láser sobre una capa. Para cortar un material grueso, se hacen varias
pasadas mejor que una sola demasiado lenta. Véase [Velocidad, potencia y
pasadas](comprendre/vitesse-puissance-passes.md).

**Potencia**: la fuerza del láser, en porcentaje de su máximo. Véase [Velocidad, potencia y
pasadas](comprendre/vitesse-puissance-passes.md).

**Puente (sujeción)**: un pequeño tramo que se deja sin cortar en el contorno de una pieza, para que siga
unida a la placa hasta el final del trabajo. Después se separa con un cúter. Véase [El
kerf](comprendre/kerf.md).

**Puerto USB (puerto serie)**: la toma por la que el ordenador habla con el grabador. En Windows a veces
necesita un controlador («CH340» o «CP210x»); en Linux, permisos. Véase [Instalación](installation.md).

## S

**Separación de color / vidrio**: preparar una imagen en color para una caja de luz: las sombras grabadas en
vidrio pintado, los colores impresos en una película pegada detrás. Véase [La separación de color /
vidrio](reference/separation-couleur-verre.md).

**Sobrebarrido (overscan)**: en el grabado relleno, el cabezal se pasa un poco por cada lado, con el láser
apagado, para haber alcanzado su velocidad cuando graba. Sin él, los bordes salen más oscuros. Véase [Entender
los modos de grabado](aide/modes-de-gravure.md#el-sobrebarrido).

**SVG**: el formato de dibujo vectorial más corriente, que leen Inkscape y la mayoría de los programas de
dibujo. Véase [Las imágenes vectoriales](aide/images-vectorielles.md).

## T

**Tamaño del punto (spot)**: el diámetro del punto de luz del láser, una vez bien enfocado: a menudo de 0,08 a
0,1 mm para un diodo. Laser Studio Pro lo usa para proponer la separación entre líneas. Véase [Enfoque y
tamaño del punto](comprendre/focale.md).

**Tramado**: un láser no hace grises: en cada punto, graba o no. El tramado imita los matices mediante la
densidad de los puntos, como una foto en un periódico. Véase [Cómo grabar una
imagen](aide/graver-une-image.md#el-tramado).

## V

**Vectorización**: convertir una imagen de mapa de bits (un logotipo en PNG, por ejemplo) en dibujo vectorial.
Véase [La vectorización de imagen](reference/vectorisation.md).

**Velocidad**: la velocidad del cabezal durante el grabado, en milímetros por minuto (mm/min). Cuanto más
lenta, más quema el láser. Véase [Velocidad, potencia y pasadas](comprendre/vitesse-puissance-passes.md).
