================================================================================
  TARJETA DE NACIMIENTO - TARJETA
  Modelo de la biblioteca de Laser Studio Pro
================================================================================

Técnica:     Grabado + corte láser
Tamaño:      105 × 150 mm

--------------------------------------------------------------------------------
  PRESENTACIÓN
--------------------------------------------------------------------------------

Tarjeta plana: el nombre en grande en el centro, una decoración grabada encima (y un
pequeño friso abajo), y luego la fecha, la hora, el peso, la talla y la ciudad
en pequeño.

La decoración se elige en la ficha (opción «Decoración»): estrellas, nubes o
luna.

Los textos se introducen en la ficha, cada uno con su fuente y su tamaño:
Nombre (Dancing Script), y luego Fecha, Hora, Peso, Tamaño (la talla del bebé) y Ciudad (Rubik). Para
una tarjeta sin hora ni ciudad, borrar esos textos en el editor vectorial
tras importar (selección, tecla Supr).

--------------------------------------------------------------------------------
  GRABAR Y CORTAR CON LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. En la ficha, elegir la decoración e introducir los textos. La pestaña
     «Vista previa» muestra la pieza tal como se importará.

  2. Hacer clic en «Importar». El modelo llega en dos capas:
       - Grabado: la decoración, el nombre y los datos (textos modificables en el editor vectorial);
       - Corte: el contorno de la tarjeta.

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

  Para enviar la tarjeta a toda la familia: importar el modelo y luego
  «Duplicar en serie» y «Anidado automático».

--------------------------------------------------------------------------------
  ACABADO
--------------------------------------------------------------------------------

  - Lijar suavemente los bordes. Colorear el grabado con pintura al agua o con
    tinta para que resalte, o dejar la madera al natural.
  - Un contrachapado de chopo o de abedul de 3 mm se graba con gran nitidez.

--------------------------------------------------------------------------------
  FUENTES
--------------------------------------------------------------------------------

  Dancing Script, de Impallari Type, y Rubik, de los autores del proyecto Rubik,
  con licencia SIL Open Font License 1.1 (textos en resources/fonts/).
