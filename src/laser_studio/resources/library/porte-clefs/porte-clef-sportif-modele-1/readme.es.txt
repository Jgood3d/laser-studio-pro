================================================================================
  LLAVERO DEPORTIVO - MODELO 1
  Modelo de la biblioteca de Laser Studio Pro
================================================================================

Técnica:     Grabado + corte láser
Licencia:    CC BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/

--------------------------------------------------------------------------------
  PRESENTACIÓN
--------------------------------------------------------------------------------

Este llavero lleva un motivo deportivo en un marco grabado, con un agujero
para la anilla. El motivo se elige en la ficha (lista «Motivo»):

  Remo (diagonal)               →  bote de remo en estilo rombos, en diagonal
                                   (por defecto)
  Remo (horizontal)             →  el mismo bote, en horizontal
  Baloncesto (uno contra uno)   →  dos jugadores en un uno contra uno
  Kayak, Surf, Natación, Carrera, Ciclismo, Balón de baloncesto, Balonmano,
  Voleibol, Gimnasia, Artes marciales  →  pictogramas deportivos


--------------------------------------------------------------------------------
  GRABAR Y CORTAR CON LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. En la ficha, elegir el motivo. La pestaña «Vista previa» muestra el
     llavero tal como se importará.

  2. Hacer clic en «Importar». El llavero (50 × 50 mm) llega en dos capas:
       - Grabado: el marco y el motivo (grabado relleno);
       - Corte: el contorno del llavero y el agujero de la anilla.

  3. En la pestaña «Configurar», elegir el perfil de material de su
     tablero (o ajustar la velocidad, la potencia y las pasadas de cada capa).
     Ejemplos para contrachapado de 3 mm (pruebe con un recorte):
       - Grabado: 2000–3000 mm/min, 30–50 %
       - Corte: 500–800 mm/min, 80–100 %, pasadas según el grosor

  4. Comprobar que «Orden de corte seguro» está marcado (Ajustes →
     Configuración GRBL): el grabado se hace antes del corte, y el
     agujero de la anilla antes del contorno. Así, la pieza no se mueve hasta
     el final.

  5. Hacer clic en «Calcular el G-code», revisar el recorrido en la pestaña
     «Grabar», colocar el tablero («Encuadrar») y luego «Iniciar».

  Para una serie (club, competición): importar el llavero una vez
  y luego duplicarlo («Duplicar en serie…» o «Anidado automático» en el
  editor vectorial) para llenar el tablero.

  /!\ Haga siempre una prueba con un recorte de material antes de la pieza
  final.


--------------------------------------------------------------------------------
  CONSEJOS DE MATERIALES
--------------------------------------------------------------------------------

  Este llavero se adapta a varios materiales:

  Contrachapado de tilo o de chopo (3-4 mm)
    → Aspecto cálido, grabado contrastado, corte fácil
    → Ideal para un resultado artesanal y natural

  Acrílico (2–3 mm)
    → Aspecto más moderno y brillante
    → El grabado será más claro (efecto esmerilado) sobre fondo de color

  Cuero (2 mm)
    → Aspecto prémium, muy apreciado para los recuerdos de club
    → Reducir la potencia de grabado para no quemar


--------------------------------------------------------------------------------
  LICENCIA DE LOS PICTOGRAMAS
--------------------------------------------------------------------------------

  Los pictogramas deportivos (kayak, surf, natación, carrera, ciclismo, balón
  de baloncesto, balonmano, voleibol, gimnasia, artes marciales) proceden de
  Material Symbols, de Google, con licencia Apache 2.0 (texto completo en
  LICENCE-material-symbols.txt, en la raíz de la biblioteca). Se han ajustado a la escala del llavero.
  https://github.com/google/material-design-icons


--------------------------------------------------------------------------------
  CONTACTO & COMPARTIR
--------------------------------------------------------------------------------

  Si realiza este llavero para su club, sus deportistas o una
  competición, ¡no dude en compartir sus resultados!
  Cualquier comentario sobre los ajustes láser utilizados es bienvenido.
