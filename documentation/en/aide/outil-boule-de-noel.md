# Christmas ornament

[‹ Back to the tools](outils.md)

**Tools › Christmas ornament…** An openwork bauble to hang on the tree, with a name and a motif:
snowflakes, stars, fir trees, Santa Claus, snowman, presents, holly, bell, candle, garland… A list of
names gives one bauble per name. The preview has a **Flat layout** tab, which shows the outlines that are
really cut (the wheel zooms), and a **3D** tab.

The settings are sorted into sections, those of this page. A setting with no effect is hidden: the
outline only appears for an engraved name, the number and size of the motifs only if a motif is chosen,
the hole only if the bauble has a hanger.

## Starting from a model { #partir-dun-modèle }

The band at the top shows the models drawn with your name and your font. A click on a model copies its
settings (motif, layout, band, fill…); the name, the font, the dimensions and the layers stay yours, and
everything can still be changed afterwards. The model whose settings exactly match the page stays
selected.

## Name { #prénom }

- **Names**: one name per line, one bauble per name (100 at most). **Import a CSV…** fills the list from
  a spreadsheet.
- **Font**, **Bold**, **Italic**: all the system fonts. The fonts supplied with the software (Rubik,
  Dancing Script) are under the SIL OFL license: you can engrave and sell your baubles; a system font
  keeps its own license. A character the font cannot draw (an emoji, for example) is flagged under the
  name: it would be missing from the cut.
- **The name is**:
    - **Cut out**: the letters are cut out of the wood and welded to the ring, the bauble is openwork;
    - **Engraved on a band**: the name is engraved on a solid band across the bauble, with an engraved
      outline around it if you tick it.
- **Letters held by** (cut-out name): **One bar** under the letters, **Two bars** (below and above), or
  **The ring only**, for a wide cursive font that touches the ring on both sides.
- **Join dots and accents** (ticked by default): the dot of an i or a j, an accent, a diaeresis, a hyphen
  or a letter that touches nothing would be separate pieces, which would fall out when cutting. They are
  connected to the rest by 1.5 mm **bridges**, drawn **in green** in the preview. With the box unticked,
  what will fall out is drawn **in amber** and a warning offers the three ways out: join, two bars or
  engrave.
- **Letter height**: this is the height of the **capitals** (the letter "H"), as in the other text tools;
  in automatic mode, the name fills the free space. **Vertical position**: the height of the name
  relative to the center of the bauble.

A long name becomes small: under **4 mm** high, cut-out letters are too thin to hold; under **3 mm**,
engraved letters are hard to read. A warning says so, without blocking the import: enlarge the bauble,
shorten the name or engrave it. A name longer than 40 characters is refused.

## Bauble { #boule }

- **Diameter**: from 30 to 400 mm. **Ring**: the width of the wooden circle, up to a quarter of the
  diameter (the field stops there).
- **Hanger**: a ring, a stopper, a cap, or none. The wall around the string hole is at least 1.8 mm, and
  3 % of the diameter on a large bauble, which is heavier.
- **Silhouette**: the bauble alone or with reindeer antlers.

## Motif { #motif }

The motif, its layout (hanging from the ring, top and bottom, top or bottom), its style, the number of
motifs and their size. **Distance from the ring** brings them closer to the center; **Stem** sets the
width of the thread connecting a hanging motif to the ring (automatic by default). The stars and the
"Star" snowflake are held by their body, not by a point, and no attachment goes below 1.2 mm.

## Pattern fill { #remplissage }

Stripes, lattice, knit, waves or leaves above and below the name, with the pattern step.

## Layers and sheet { #calques-et-feuille }

The cut layer, the engraving layer (engraved name) and the size of the material sheet.

## Series of names { #série-de-prénoms }

With several names, a list shows the **state** of each one: ✓, the number of bridges added, or what is
wrong (piece that would fall out, letters too small, missing character, name too long). Click a name to
see its bauble in the preview. The bottom of the window gives the number of baubles and sheets; the
baubles are computed while you type, and the import only places them.

The baubles are laid out in a grid on sheets of the chosen size, placed side by side. If the series takes
more than one, the baubles are selected after the import and the message offers **Auto-nesting** to lay
them out as tightly as possible.

## On the canvas { #sur-le-canevas }

Each bauble is **a group**: its outline, its insides and its engraving move with one click (double-click
to enter the group). The outlines go on the cut layer, the engraved name and its outline on the
engraving layer.

**Reset**, at the bottom of the window, puts back the default dimensions, hanger, motifs, cut-out name,
bridges and fill; the names, the font, the layers and the sheet are kept. An impossible setting (ring too
wide for the diameter…) is reported in red in the same place, and **Import** stays grayed out until it
is fixed.
