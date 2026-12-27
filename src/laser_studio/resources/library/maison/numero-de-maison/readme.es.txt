================================================================================
  NÚMERO DE CASA
  Modelo de la biblioteca de Laser Studio Pro
================================================================================

Técnica:     Grabado + corte láser
Tamaño:      130 × 80 mm

--------------------------------------------------------------------------------
  PRESENTACIÓN
--------------------------------------------------------------------------------

Placa de número para fijar en una fachada, una verja o un buzón:
un número grande, una línea de texto debajo (apellido, calle,
nombre de la casa) y dos agujeros de fijación de 4 mm.

La forma se elige en la ficha (opción «Forma»): rectángulo redondeado,
óvalo u octógono.

El número (campo «Número») y la línea de texto (campo «Nombre o calle»)
se introducen en la ficha, con su fuente y su tamaño. La fuente
por defecto, Rubik negrita, se incluye con Laser Studio Pro: está
disponible en todos los ordenadores. El número tiene una altura de fuente de 40 mm:
caben hasta 3 cifras; para 4 cifras, reducir su tamaño a unos
30 mm.


--------------------------------------------------------------------------------
  GRABAR Y CORTAR CON LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. En la ficha, elegir la forma e introducir el número y el texto.
     La pestaña «Vista previa» muestra la placa tal como se importará.

  2. Hacer clic en «Importar». La placa llega en dos capas:
       - Grabado: el número y el texto (que siguen siendo modificables en el
         editor vectorial);
       - Corte: el contorno y los dos agujeros.

  3. En la pestaña «Configurar», elegir el perfil de material de su
     tablero (o ajustar la velocidad, la potencia y las pasadas de cada capa).
     Ejemplos para contrachapado de 4 a 6 mm (pruebe con un recorte):
       - Grabado: 2000–3000 mm/min, 40–60 %
       - Corte: 300–600 mm/min, 90–100 %, varias pasadas

  4. Comprobar que «Orden de corte seguro» está marcado (Ajustes →
     Configuración GRBL): el grabado se hace antes del corte, y los
     agujeros antes del contorno.

  5. Hacer clic en «Calcular el G-code», revisar el recorrido en la pestaña
     «Grabar», colocar el tablero («Encuadrar») y luego «Iniciar».


--------------------------------------------------------------------------------
  ACABADO PARA EXTERIOR
--------------------------------------------------------------------------------

  - Una placa colocada en el exterior debe protegerse: lijar y luego aplicar un
    barniz marino o un lasur de exterior en todas las caras y los
    cantos, también dentro de los agujeros. Prever renovarlo.
  - Pintar el número antes del barniz para que resalte (pintura de exterior).
  - Fijar con tornillos de acero inoxidable o latonados de cabeza plana de 3,5 mm.
    Un contrachapado «de exterior» o «marino» resiste mucho mejor la humedad.


--------------------------------------------------------------------------------
  FUENTE
--------------------------------------------------------------------------------

  Rubik, de los autores del proyecto Rubik, con licencia SIL Open Font License 1.1
  (texto en resources/fonts/OFL-Rubik.txt).
