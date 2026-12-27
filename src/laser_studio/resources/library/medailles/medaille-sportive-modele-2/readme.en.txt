================================================================================
  SPORTS MEDAL - MODEL 2
  Laser Studio Pro library model
================================================================================

Authors:     Antoine Le Morvan (medal); OpenMoji, HfG Schwäbisch
             Gmünd (pictograms)
Technique:   Engraving + laser cutting
Licence:     CC BY-SA 4.0 — https://creativecommons.org/licenses/by-sa/4.0/


--------------------------------------------------------------------------------
  OVERVIEW
--------------------------------------------------------------------------------

This medal takes up the drawing of model 1 with OpenMoji pictograms.
The design is chosen in the details ("Pattern" list):

  Swimming, Dribble, Handball, Water polo, Fencing, Weightlifting, Football

It comes in two shapes ("Shape" list):

  Hexagonal   →  original shape
  Round

and in several results ("Result" list):

  1st place   →  competition podium
  2nd place   →  competition podium
  3rd place   →  competition podium
  Star        →  special Youth Challenge award

The name of the competition is changed in the details ("Compétition
de XXXX" field), before importing.

The medal is a single laser-cut piece, with a hole to
thread a ribbon or a cord through.


--------------------------------------------------------------------------------
  ENGRAVING AND CUTTING WITH LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. In the details:
       - choose the design (one of the pictograms);
       - choose the shape (hexagonal or round);
       - choose the result (1st, 2nd or 3rd place, or Star);
       - replace "Compétition de XXXX" with the name of your competition.
     The "Preview" tab shows the medal as it will be
     imported.

  2. Click "Import". The medal arrives on two layers:
       - Engraving: the black background, the design, the branches and the number;
       - Cut: the outline of the medal and the ribbon hole.

     The name of the competition is left unengraved in the black band:
     it is therefore imported as a path, and not as an editable text.
     To change it, go back to the details and import again. The
     number, however, stays an editable text in the vector editor.

  3. In the "Configure" tab, choose the material profile of your
     board (or set the speed, power and passes of each layer).
     Examples for 3 mm plywood (test on an offcut):
       - Engraving: 2000–3000 mm/min, 30–50 %
       - Cut: 500–800 mm/min, 80–100 %, passes depending on the thickness

  4. Check that "Safe cutting order" is ticked (Settings →
     GRBL Configuration): engraving is done before cutting, and the
     ribbon hole before the outline. This way, the medal does not move before
     the end.

  5. Click "Calculate the G-code", check the path in the "Engrave" tab,
     position the board ("Frame"), then "Start".

  For a series (1st, 2nd, 3rd place): import the medal several
  times, one per variant, and spread them over the board ("Auto-nesting"
  in the vector editor).


--------------------------------------------------------------------------------
  FINISH
--------------------------------------------------------------------------------

  Ribbon / cord:
    - Satin ribbon (15 mm wide) for a neat look
    - Waxed cord or paracord for a sportier style
    - Colour to match the colours of the club or the competition

  Optional:
    - Lightly sand the edges with a Dremel after cutting
      for a softer feel
    - Apply a coat of varnish or oil to protect the wood
      and make the engraving stand out


--------------------------------------------------------------------------------
  MATERIAL TIPS
--------------------------------------------------------------------------------

  Lime or poplar plywood (3 mm)
    → Warm, natural look, very contrasting engraving
    → Ideal for a handmade, authentic look

  Birch plywood (3 mm)
    → Smoother surface, slightly more premium look
    → Very good value for money for series


--------------------------------------------------------------------------------
  LICENCE
--------------------------------------------------------------------------------

  The pictograms come from OpenMoji (https://openmoji.org), by the
  HfG Schwäbisch Gmünd, under the CC BY-SA 4.0 licence. They have been
  scaled to the medal; their strokes are engraved with their thickness.

  This medal, which contains them, is therefore also under the
  CC BY-SA 4.0 licence: you may use, modify and share it, including
  for commercial use, by crediting the authors and sharing
  your versions under the same licence.
  https://creativecommons.org/licenses/by-sa/4.0/


--------------------------------------------------------------------------------
  CONTACT & SHARING
--------------------------------------------------------------------------------

  If you use these medals at your competitions, feel free to
  share your results and your laser settings!
  Any feedback on the materials used or the finishes is welcome.


================================================================================
  Happy cutting, and great competitions!
================================================================================
