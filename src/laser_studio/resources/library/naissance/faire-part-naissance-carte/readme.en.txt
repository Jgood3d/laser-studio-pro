================================================================================
  BIRTH ANNOUNCEMENT - CARD
  Laser Studio Pro library model
================================================================================

Technique:   Engraving + laser cutting
Size:        105 × 150 mm

--------------------------------------------------------------------------------
  OVERVIEW
--------------------------------------------------------------------------------

Flat card: the first name in large letters in the centre, an engraved decoration above it (and a
small frieze at the bottom), then the date, time, weight, length and town
in small letters.

The decoration is chosen in the details ("Decoration" choice): stars, clouds or
moon.

The texts are entered in the details, each with its font and size:
First name (Dancing Script), then Date, Time, Weight, Size (the baby's length) and Town (Rubik). For
a card without time or town, delete these texts in the vector editor
after importing (select, Del key).

--------------------------------------------------------------------------------
  ENGRAVING AND CUTTING WITH LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In the details, choose the decoration and enter the texts. The
     "Preview" tab shows the piece as it will be imported.

  2. Click "Import". The model arrives on two layers:
       - Engraving: the decoration, the first name and the details (texts editable in the vector editor);
       - Cut: the outline of the card.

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

  To send the card to the whole family: import the model, then
  "Duplicate in series" and "Auto-nesting".

--------------------------------------------------------------------------------
  FINISH
--------------------------------------------------------------------------------

  - Gently sand the edges. Colour the engraving with water-based paint or
    ink to make it stand out, or leave the wood bare.
  - 3 mm poplar or birch plywood engraves very sharply.

--------------------------------------------------------------------------------
  FONTS
--------------------------------------------------------------------------------

  Dancing Script, by Impallari Type, and Rubik, by the Rubik project authors,
  under the SIL Open Font License 1.1 (texts in resources/fonts/).
