LED light box with cut-out text
===============================

Plywood box for an LED strip: the text is cut out of the top, the light shines through the letters.
Six parts joined by fingers on every edge (glue optional).

Settings in the details:
  - Wood thickness: 2.5 to 6 mm, in 0.1 mm steps (3, 3.6, 4, 4.5 or 5 mm, depending on the plywood).
    The fingers follow the thickness.
  - Length, width and height: outer dimensions of the box.
  - Cable hole: diameter of the hole drilled in the middle of the back (0 = none). It shrinks by itself if the back
    is not high enough.

Parts on the board: top (with the text) and bottom, front and back, left side and right side.

Lit text: "Lit text" field of the details (content, font, size). It is cut out of the top; its position
is the centre of the top. A bold font (Rubik bold by default) lets more light through.
Closed letters (a, e, o, p, d, b, g, q, 0, 4, 6, 8, 9) get stencil bridges on import: without them, the
centre of the letter would fall out when cutting and light would shine through it too. The bridge is a vertical bar
of material linking the centre to the board, at the top and bottom of the letter; it is 6 % of the text size (at
least 1.2 mm). A text without closed letters ("Emy") stays an editable text after import; with bridges it becomes
a path (to change the text, go back through the details).

LED strip: stick it on the bottom, inside; the cable comes out through the hole in the back. Leave at least 15 mm between
the strip and the top so that the light is even behind the letters.

Finger clearance: the fingers are drawn at the exact wood size; set the kerf compensation of Laser Studio
Pro for a tight fit.
