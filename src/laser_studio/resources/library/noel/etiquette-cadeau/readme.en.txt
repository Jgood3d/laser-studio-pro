================================================================================
  GIFT TAG - NAME
  Laser Studio Pro library model
================================================================================

Technique:   Engraving + laser cutting
Size:        20 × 50 mm

--------------------------------------------------------------------------------
  OVERVIEW
--------------------------------------------------------------------------------

Tag to hang on a gift: a hole for the string at the top, a
cut-out decoration at the bottom, and a first name engraved lengthwise.

The decoration is chosen in the details ("Decoration" choice): gift box or
fir tree.

The first name is entered in the details ("First name" field), with its font and
size. The default font, Dancing Script, comes with Laser Studio
Pro: it is available on every computer. For a long first name,
reduce the size: it must fit between the hole and the gift box.


--------------------------------------------------------------------------------
  ENGRAVING AND CUTTING WITH LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In the details, enter the first name. The "Preview" tab shows
     the tag as it will be imported.

  2. Click "Import". The tag arrives on two layers:
       - Engraving: the first name (filled engraving), which stays a text
         editable in the vector editor;
       - Cut: the outline, the hole and the cut-out decoration.

  3. In the "Configure" tab, choose the material profile of your
     board (or set the speed, power and passes of each layer).
     Examples for 3 mm plywood (test on an offcut):
       - Engraving: 2000–3000 mm/min, 30–50 %
       - Cut: 500–800 mm/min, 80–100 %, passes depending on the thickness

  4. Check that "Safe cutting order" is ticked (Settings →
     GRBL Configuration): engraving is done before cutting, and the
     cut-outs before the outline. This way, the tag does not move before the end.

  5. Click "Calculate the G-code", check the path in the "Engrave" tab,
     position the board ("Frame"), then "Start".

  For the whole family: import the tag, then "Duplicate in series"
  or one import per first name, and "Auto-nesting" to spread them out.


--------------------------------------------------------------------------------
  FINISH
--------------------------------------------------------------------------------

  - Thread a string or a ribbon through the hole.
  - The small pieces of the decoration are thin: cut on a very
    flat board, and sand gently.


--------------------------------------------------------------------------------
  FONT
--------------------------------------------------------------------------------

  Dancing Script, by Impallari Type, under the SIL Open Font License 1.1
  (text in resources/fonts/OFL-DancingScript.txt).
