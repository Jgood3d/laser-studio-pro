================================================================================
  BOLA DE NAVIDAD - NOMBRE RECORTADO
  Modelo de la biblioteca de Laser Studio Pro
================================================================================

Técnica:     Corte láser (una sola capa)
Tamaño:      80 × 95 mm

--------------------------------------------------------------------------------
  PRESENTACIÓN
--------------------------------------------------------------------------------

Bola de Navidad calada: ramas de abeto, acebo, piñas, luna y copos de nieve,
con una anilla para colgarla del árbol. Una barra atraviesa la ventana; el
nombre se apoya sobre ella, en el centro.

La barra no está dibujada en el modelo: se calcula al importar, bajo
la línea de base del nombre. Por eso sigue su tamaño: cuanto más grande es el nombre,
más gruesa es la barra (20 % del tamaño, 2,5 mm como mínimo), y
atraviesa toda la ventana para sujetarse a la bola por cada lado.

El nombre no se graba: se recorta. La ventana está calada alrededor
de las letras, que quedan en material y se sujetan por su pie, en la barra.
Los contragrafismos (a, e, o, p…) se recortan aparte.

El nombre se introduce en la ficha (campo «Nombre»), con su fuente y su
tamaño (16 mm por defecto). La fuente por defecto, Dancing Script, se incluye
con Laser Studio Pro. El nombre queda centrado; para un nombre largo, reducir el
tamaño (la ventana mide unos 70 mm de ancho).

--------------------------------------------------------------------------------
  CONVIENE SABER
--------------------------------------------------------------------------------

  - Las letras están ligeramente engrosadas (0,35 mm por cada lado): la letra
    manuscrita es fina, se rompería una vez recortada.
  - El punto de una i o un acento no está unido a nada: cae al cortar
    («Joséphine», «Zoé»). Péguelo después, o elija un nombre sin ellos.
  - No bajar de 10 mm: los trazos de las letras quedarían demasiado finos.
  - El nombre debe quedar dentro de la ventana: si no, una letra tocaría las
    ramas, lo cual no molesta, pero no queda bonito.

--------------------------------------------------------------------------------
  CORTAR CON LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. En la ficha, introducir el nombre. La pestaña «Vista previa» muestra la bola
     tal como se importará.

  2. Hacer clic en «Importar». La bola llega en la
     capa Corte, en un solo trazado.

  3. En la pestaña «Configurar», elegir el perfil de material de su tablero.
     Ejemplo para contrachapado de 3 mm (pruebe con un recorte):
     500–800 mm/min, 80–100 %, pasadas según el grosor.

  4. Comprobar que «Orden de corte seguro» está marcado (Ajustes → Configuración
     GRBL): los calados se cortan antes del contorno, la bola no se mueve
     hasta el final.

  5. Hacer clic en «Calcular el G-code», revisar el recorrido en la pestaña
     «Grabar», colocar el tablero («Encuadrar») y luego «Iniciar».

  Para toda la familia: importar la bola una vez por nombre y luego
  repartirlas en el tablero («Anidado automático» en el editor vectorial).

--------------------------------------------------------------------------------
  FUENTE
--------------------------------------------------------------------------------

  Dancing Script, de Impallari Type, con licencia SIL Open Font License 1.1
  (texto en resources/fonts/OFL-DancingScript.txt).
