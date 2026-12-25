================================================================================
  TARJETA DE NACIMIENTO - TARJETA DE VARIAS CAPAS
  Modelo de la biblioteca de Laser Studio Pro
================================================================================

Técnica:     Grabado + corte láser, 2 capas
Tamaño:      2 piezas de 105 × 150 mm

--------------------------------------------------------------------------------
  PRESENTACIÓN
--------------------------------------------------------------------------------

Una tarjeta de dos capas, para superponer:
  - el FONDO (a la derecha al importar): el nombre grabado, y luego la fecha, la hora,
    el peso, la talla y la ciudad;
  - la CARA DELANTERA (a la izquierda al importar): mismo contorno, con una ventana
    que deja ver el nombre del fondo.

La ventana se elige en la ficha (opción «Ventana»): estrella, corazón,
nube u osito. El nombre del fondo se coloca solo en el centro de la ventana
elegida: cambiar de ventana lo recoloca.

Los textos se introducen en la ficha, cada uno con su fuente y su tamaño:
Nombre (Dancing Script), y luego Fecha, Hora, Peso, Tamaño (la talla del bebé) y Ciudad (Rubik). Para
una tarjeta sin hora ni ciudad, borrar esos textos en el editor vectorial
tras importar (selección, tecla Supr).

--------------------------------------------------------------------------------
  GRABAR Y CORTAR CON LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. En la ficha, elegir la ventana e introducir los textos. La pestaña
     «Vista previa» muestra la pieza tal como se importará.

  2. Hacer clic en «Importar». El modelo llega en dos capas:
       - Grabado: en el fondo, el nombre y los datos;
       - Corte: los dos contornos y la ventana de la cara delantera.

  3. En la pestaña «Configurar», elegir el perfil de material de su
     tablero (o ajustar la velocidad, la potencia y las pasadas de cada capa).
     Ejemplos para contrachapado de 3 mm (pruebe con un recorte):
       - Grabado: 2000–3000 mm/min, 30–50 %
       - Corte: 500–800 mm/min, 80–100 %, pasadas según el grosor

  4. Comprobar que «Orden de corte seguro» está marcado (Ajustes →
     Configuración GRBL): el grabado se hace antes del corte, y las
     aberturas antes del contorno.

  5. Hacer clic en «Calcular el G-code», revisar el recorrido en la pestaña
     «Grabar», colocar el tablero («Encuadrar») y luego «Iniciar».

--------------------------------------------------------------------------------
  MONTAJE
--------------------------------------------------------------------------------

  - Cortar las dos piezas en el mismo tablero, o la cara delantera en otro
    color (madera oscura, cartón, papel grueso) para un mejor contraste:
    en ese caso, importar el modelo y separar las dos piezas en el editor.
  - Colocar la cara delantera sobre el fondo, con los contornos alineados, y pegar en las cuatro
    esquinas con cola de carpintero; para más relieve, pegar pequeños calzos
    (1–3 mm) entre las dos.
  - El nombre está grabado en el fondo, en el lugar de la ventana: comprobar en
    la vista previa que el nombre cabe bien en la ventana (reducir su tamaño
    para un nombre largo).

--------------------------------------------------------------------------------
  FUENTES
--------------------------------------------------------------------------------

  Dancing Script, de Impallari Type, y Rubik, de los autores del proyecto Rubik,
  con licencia SIL Open Font License 1.1 (textos en resources/fonts/).
