================================================================================
  HOUSE NUMBER
  Laser Studio Pro library model
================================================================================

Technique:   Engraving + laser cutting
Size:        130 × 80 mm

--------------------------------------------------------------------------------
  OVERVIEW
--------------------------------------------------------------------------------

Number plate to fix on a front wall, a gate or a letter
box: a large number, a line of text below it (family name, street,
house name) and two 4 mm fixing holes.

The shape is chosen in the details ("Shape" choice): rounded rectangle,
oval or octagon.

The number ("Number" field) and the line of text ("Name or street" field)
are entered in the details, with their font and size. The default
font, Rubik bold, comes with Laser Studio Pro: it is
available on every computer. The number has a 40 mm font height:
it fits up to 3 digits; for 4 digits, reduce its size to about
30 mm.


--------------------------------------------------------------------------------
  ENGRAVING AND CUTTING WITH LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In the details, choose the shape and enter the number and the text.
     The "Preview" tab shows the plate as it will be imported.

  2. Click "Import". The plate arrives on two layers:
       - Engraving: the number and the text (which stay editable in the
         vector editor);
       - Cut: the outline and the two holes.

  3. In the "Configure" tab, choose the material profile of your
     board (or set the speed, power and passes of each layer).
     Examples for 4 to 6 mm plywood (test on an offcut):
       - Engraving: 2000–3000 mm/min, 40–60 %
       - Cut: 300–600 mm/min, 90–100 %, several passes

  4. Check that "Safe cutting order" is ticked (Settings →
     GRBL Configuration): engraving is done before cutting, and the
     holes before the outline.

  5. Click "Calculate the G-code", check the path in the "Engrave" tab,
     position the board ("Frame"), then "Start".


--------------------------------------------------------------------------------
  OUTDOOR FINISH
--------------------------------------------------------------------------------

  - A plate placed outdoors must be protected: sand it, then apply a
    marine varnish or an exterior wood stain on all faces and
    edges, including inside the holes. Plan to renew it.
  - Paint the number before varnishing so that it stands out (exterior paint).
  - Fix with stainless steel or brass-plated flat-head 3.5 mm screws.
    An "exterior" or "marine" plywood resists moisture much better.


--------------------------------------------------------------------------------
  FONT
--------------------------------------------------------------------------------

  Rubik, by the Rubik project authors, under the SIL Open Font License 1.1
  (text in resources/fonts/OFL-Rubik.txt).
