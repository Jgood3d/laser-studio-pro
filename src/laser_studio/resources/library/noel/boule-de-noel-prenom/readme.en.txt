================================================================================
  CHRISTMAS ORNAMENT - NAME
  Laser Studio Pro library model
================================================================================

Technique:   Engraving + laser cutting
Size:        80 × 86.7 mm

--------------------------------------------------------------------------------
  OVERVIEW
--------------------------------------------------------------------------------

Christmas ornament with a cut-out snowflake, with a loop to hang it on the
tree. A first name is engraved on the central band.

The first name is entered in the details ("First name" field), with its font and
size. The default font, Dancing Script, comes with Laser Studio
Pro: it is available on every computer. The first name stays centred
on the band; for a long first name, reduce the size.


--------------------------------------------------------------------------------
  ENGRAVING AND CUTTING WITH LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In the details, enter the first name. The "Preview" tab shows the
     ornament as it will be imported.

  2. Click "Import". The ornament arrives on two layers:
       - Engraving: the first name (filled engraving), which stays a text
         editable in the vector editor;
       - Cut: the outline of the ornament, the loop and the snowflake cut-outs.

  3. In the "Configure" tab, choose the material profile of your
     board (or set the speed, power and passes of each layer).
     Examples for 3 mm plywood (test on an offcut):
       - Engraving: 2000–3000 mm/min, 30–50 %
       - Cut: 500–800 mm/min, 80–100 %, passes depending on the thickness

  4. Check that "Safe cutting order" is ticked (Settings →
     GRBL Configuration): engraving is done before cutting, and the
     cut-outs before the outline. This way, the ornament does not move before the end.

  5. Click "Calculate the G-code", check the path in the "Engrave" tab,
     position the board ("Frame"), then "Start".

  For the whole family: import the ornament once per first name, then
  spread them over the board ("Auto-nesting" in the vector editor).


--------------------------------------------------------------------------------
  FINISH
--------------------------------------------------------------------------------

  - Thread a ribbon or a string through the loop.
  - Lightly sand the edges if needed; a coat of varnish or oil
    protects the wood and makes the engraving stand out.


--------------------------------------------------------------------------------
  FONT
--------------------------------------------------------------------------------

  Dancing Script, by Impallari Type, under the SIL Open Font License 1.1
  (text in resources/fonts/OFL-DancingScript.txt).
