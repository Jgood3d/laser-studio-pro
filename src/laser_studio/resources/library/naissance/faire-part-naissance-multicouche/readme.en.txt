================================================================================
  BIRTH ANNOUNCEMENT - LAYERED CARD
  Laser Studio Pro library model
================================================================================

Technique:   Engraving + laser cutting, 2 layers
Size:        2 parts of 105 × 150 mm

--------------------------------------------------------------------------------
  OVERVIEW
--------------------------------------------------------------------------------

A card in two layers, to stack:
  - the BACK (on the right when imported): the first name engraved, then the date, time,
    weight, length and town;
  - the FRONT FACE (on the left when imported): same outline, with a window
    that shows the first name on the back.

The window is chosen in the details ("Window" choice): star, heart,
cloud or teddy bear. The first name on the back places itself in the centre of the chosen
window: changing the window moves it.

The texts are entered in the details, each with its font and size:
First name (Dancing Script), then Date, Time, Weight, Size (the baby's length) and Town (Rubik). For
a card without time or town, delete these texts in the vector editor
after importing (select, Del key).

--------------------------------------------------------------------------------
  ENGRAVING AND CUTTING WITH LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In the details, choose the window and enter the texts. The
     "Preview" tab shows the piece as it will be imported.

  2. Click "Import". The model arrives on two layers:
       - Engraving: on the back, the first name and the details;
       - Cut: the two outlines and the window of the front face.

  3. In the "Configure" tab, choose the material profile of your
     board (or set the speed, power and passes of each layer).
     Examples for 3 mm plywood (test on an offcut):
       - Engraving: 2000–3000 mm/min, 30–50 %
       - Cut: 500–800 mm/min, 80–100 %, passes depending on the thickness

  4. Check that "Safe cutting order" is ticked (Settings →
     GRBL Configuration): engraving is done before cutting, and the
     openings before the outline.

  5. Click "Calculate the G-code", check the path in the "Engrave" tab,
     position the board ("Frame"), then "Start".

--------------------------------------------------------------------------------
  ASSEMBLY
--------------------------------------------------------------------------------

  - Cut both parts from the same board, or the front face in another
    colour (dark wood, card, thick paper) for better contrast:
    in that case import the model, and separate the two parts in the editor.
  - Lay the front face on the back, outlines aligned, and glue at the four
    corners with wood glue; for more relief, glue small spacers
    (1–3 mm) between the two.
  - The first name is engraved on the back, where the window is: check on
    the preview that the first name fits well inside the window (reduce its size
    for a long first name).

--------------------------------------------------------------------------------
  FONTS
--------------------------------------------------------------------------------

  Dancing Script, by Impallari Type, and Rubik, by the Rubik project authors,
  under the SIL Open Font License 1.1 (texts in resources/fonts/).
