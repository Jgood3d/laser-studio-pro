================================================================================
  CHRISTMAS ORNAMENT - CUT-OUT NAME
  Laser Studio Pro library model
================================================================================

Technique:   Laser cutting (a single layer)
Size:        80 × 95 mm

--------------------------------------------------------------------------------
  OVERVIEW
--------------------------------------------------------------------------------

Openwork Christmas ornament: fir branches, holly, pine cones, moon and snowflakes,
with a loop to hang it on the tree. A bar crosses the window; the
first name sits on it, in the centre.

The bar is not drawn in the model: it is calculated on import, under
the baseline of the first name. So it follows its size: the bigger the first name,
the thicker the bar (20 % of the size, 2.5 mm minimum), and it
crosses the whole window to attach to the ornament on each side.

The first name is not engraved: it is cut out. The window is cut away all around
the letters, which stay in material and hold by their foot, in the bar.
The counters (a, e, o, p…) are cut out separately.

The first name is entered in the details ("First name" field), with its font and
size (16 mm by default). The default font, Dancing Script, comes
with Laser Studio Pro. The first name stays centred; for a long first name, reduce the
size (the window is about 70 mm wide).

--------------------------------------------------------------------------------
  GOOD TO KNOW
--------------------------------------------------------------------------------

  - The letters are slightly thickened (0.35 mm on each side): handwriting
    script is thin, it would break once cut out.
  - The dot of an i or an accent is connected to nothing: it falls out when cutting
    ("Joséphine", "Zoé"). Glue it back afterwards, or choose a first name without one.
  - Do not go below 10 mm: the strokes of the letters would be too thin.
  - The first name must stay inside the window: otherwise a letter would touch the
    branches, which does no harm, but does not look nice.

--------------------------------------------------------------------------------
  CUTTING WITH LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In the details, enter the first name. The "Preview" tab shows the ornament
     as it will be imported.

  2. Click "Import". The ornament arrives on the
     Cut layer, as a single path.

  3. In the "Configure" tab, choose the material profile of your board.
     Example for 3 mm plywood (test on an offcut):
     500–800 mm/min, 80–100 %, passes depending on the thickness.

  4. Check that "Safe cutting order" is ticked (Settings → GRBL
     Configuration): the cut-outs are cut before the outline, the ornament does not move
     before the end.

  5. Click "Calculate the G-code", check the path in the "Engrave" tab,
     position the board ("Frame"), then "Start".

  For the whole family: import the ornament once per first name, then
  spread them over the board ("Auto-nesting" in the vector editor).

--------------------------------------------------------------------------------
  FONT
--------------------------------------------------------------------------------

  Dancing Script, by Impallari Type, under the SIL Open Font License 1.1
  (text in resources/fonts/OFL-DancingScript.txt).
