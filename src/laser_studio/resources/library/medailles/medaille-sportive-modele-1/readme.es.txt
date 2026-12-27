================================================================================
  MEDALLA DEPORTIVA - MODELO 1
  Modelo de la biblioteca de Laser Studio Pro
================================================================================

Autor:       Antoine Le Morvan
Técnica:     Grabado + corte láser
Licencia:    CC BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/


--------------------------------------------------------------------------------
  PRESENTACIÓN
--------------------------------------------------------------------------------

Esta medalla está pensada para premiar a los competidores. Existe
con dos motivos, a elegir en la ficha (lista «Motivo»):

  Remo                          →  un remero de skiff
  Baloncesto (uno contra uno)   →  dos jugadores en un uno contra uno
  Kayak, Surf, Natación, Carrera, Ciclismo, Balón de baloncesto, Balonmano,
  Voleibol, Gimnasia, Artes marciales  →  pictogramas deportivos

en dos formas (lista «Forma»):

  Hexagonal   →  forma original
  Redonda

y en varios resultados (lista «Resultado»):

  1.er puesto →  podio de competición
  2.º puesto  →  podio de competición
  3.er puesto →  podio de competición
  Estrella    →  recompensa especial Challenge Joven

El nombre de la competición se modifica en la ficha (campo «Compétition
de XXXX»), antes de importar.

La medalla es una pieza única cortada con láser, con un agujero para
pasar una cinta o un cordón.


--------------------------------------------------------------------------------
  GRABAR Y CORTAR CON LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. En la ficha:
       - elegir el motivo (remo, baloncesto o uno de los pictogramas);
       - elegir la forma (hexagonal o redonda);
       - elegir el resultado (1.er, 2.º o 3.er puesto, o Estrella);
       - sustituir «Compétition de XXXX» por el nombre de su competición.
     La pestaña «Vista previa» muestra la medalla tal como se
     importará.

  2. Hacer clic en «Importar». La medalla llega en dos capas:
       - Grabado: el fondo negro, el motivo, las ramas y el número;
       - Corte: el contorno de la medalla y el agujero de la cinta.

     El nombre de la competición está en reserva (no grabado) en la banda negra:
     por eso se importa como un trazado, y no como un texto modificable.
     Para cambiarlo, volver a la ficha e importar de nuevo. El
     número, en cambio, sigue siendo un texto modificable en el editor vectorial.

  3. En la pestaña «Configurar», elegir el perfil de material de su
     tablero (o ajustar la velocidad, la potencia y las pasadas de cada capa).
     Ejemplos para contrachapado de 3 mm (pruebe con un recorte):
       - Grabado: 2000–3000 mm/min, 30–50 %
       - Corte: 500–800 mm/min, 80–100 %, pasadas según el grosor

  4. Comprobar que «Orden de corte seguro» está marcado (Ajustes →
     Configuración GRBL): el grabado se hace antes del corte, y el
     agujero de la cinta antes del contorno. Así, la medalla no se mueve hasta
     el final.

  5. Hacer clic en «Calcular el G-code», revisar el recorrido en la pestaña
     «Grabar», colocar el tablero («Encuadrar») y luego «Iniciar».

  Para una serie (1.er, 2.º, 3.er puesto): importar la medalla varias
  veces, una por variante, y repartirlas en el tablero («Anidado
  automático» en el editor vectorial).


--------------------------------------------------------------------------------
  ACABADO
--------------------------------------------------------------------------------

  Cinta / cordón:
    - Cinta de satén (15 mm de ancho) para un acabado cuidado
    - Cordón encerado o paracord para un estilo más deportivo
    - Color adaptado a los colores del club o de la competición

  Opcional:
    - Lijar ligeramente los bordes con una Dremel tras el corte
      para un tacto más suave
    - Aplicar una capa de barniz o de aceite para proteger la madera
      y hacer resaltar el grabado


--------------------------------------------------------------------------------
  CONSEJOS DE MATERIALES
--------------------------------------------------------------------------------

  Contrachapado de tilo o de chopo (3 mm)
    → Aspecto cálido y natural, grabado muy contrastado
    → Ideal para un aspecto artesanal y auténtico

  Contrachapado de abedul (3 mm)
    → Superficie más lisa, aspecto algo más prémium
    → Muy buena relación calidad / precio para series


--------------------------------------------------------------------------------
  LICENCIA DE LOS PICTOGRAMAS
--------------------------------------------------------------------------------

  Los pictogramas deportivos (kayak, surf, natación, carrera, ciclismo, balón
  de baloncesto, balonmano, voleibol, gimnasia, artes marciales) proceden de
  Material Symbols, de Google, con licencia Apache 2.0 (texto completo en
  LICENCE-material-symbols.txt, en la raíz de la biblioteca). Se han ajustado a la escala de la medalla.
  https://github.com/google/material-design-icons


--------------------------------------------------------------------------------
  CONTACTO & COMPARTIR
--------------------------------------------------------------------------------

  Si utiliza estas medallas en sus competiciones, ¡no dude en
  compartir sus resultados y sus ajustes láser!
  Cualquier comentario sobre los materiales utilizados o los acabados es bienvenido.


================================================================================
  ¡Buen corte y buenas competiciones!
================================================================================
