# Coaster

[‹ Back to the tools](outils.md)

**Tools › Coaster…** A round or square coaster, with a decorative border, a hanging hole, and engraved
text and image. Several coasters can be laid out in series on the sheet. The preview has a **Flat
layout** tab, a **3D** tab and a **Series** tab.

The settings are sorted into sections, those of this page. The choices (shape, border, hole, content,
image engraving) are made with a click on buttons; the values you adjust by eye (size, depth and number
of patterns, text height, image size) have a slider next to their field. An option with no effect is
hidden: the **Image** section only appears if you engrave an image, the **Text** section only if you
engrave text, the corner rounding only for the square. Rarely changed settings are folded under **More
settings**.

The **Flat layout** preview zooms (buttons at the top right, wheel, drag; double-click to fit). The line
under the preview gives the size of the coaster, their number for a series, and what is wrong. What
cannot be engraved (text outside the piece or on the hole) is shown **in red** there, what risks
breaking when cutting **in orange**.

When something is wrong, an alert shows under the section in question, with the button that fixes it
when the fix is simple: **Shrink the text**, **Move the hole to the edge**, **Use N patterns**.

## Shape and border { #forme-et-bordure }

- **Shape**: round or square with rounded corners, from 50 to 150 mm (diameter or side). The square's
  **Corner radius** goes up to half the size.
- **Border**: smooth, lace, gear, wave or beads. The **depth** of the patterns goes from 0.5 mm to a
  quarter of the size.
- **Pattern count**: the field stops at the number that fits for the chosen depth. More patterns, closer
  together, would leave strips of wood too thin, which break when cutting. Areas where less than 1.5 mm
  of material is left are shown **in orange** in the **Flat layout** preview: the alert offers the
  largest number of patterns that makes them disappear (**Use N patterns**); you can also reduce the
  depth.

## Hanging hole { #trou-de-suspension }

**Hole**: **None**, **Edge** or **Center**. The hole, from 2 mm up to a third of the size, is placed in the
**center** or at the **edge**. At the edge, it always keeps 2 mm of wood above it, measured from the
deepest hollow of the border: the wall doesn't tear when the coaster is hung.

## Text { #texte }

- **Text**: the field shows 3 lines; **Import a CSV…**, next to it, fills it with a column of a file.
  With **One coaster per line (batch)** (**Series** section), each line makes one coaster (a series of
  names, for example); unticked, all the lines go on the same piece.
- **Text height**: this is the height of the **capitals** (the letter "H"), from 4 mm to 55 % of the size
  of the piece. 12 mm requested gives a 12 mm engraved "H", whatever the font. The Christmas ornament,
  the garland and the keychain follow the same rule.
- **Shrink if the text overflows** (ticked by default): text too long for the piece shrinks to keep
  1.5 mm of wood around it. If its height goes below 4 mm, a warning says so: shorten the text or
  enlarge the piece. Unticked, the text keeps its height: what overflows is red in the preview, and the
  alert offers **Shrink the text**.
- **More settings**: **spacing**, **offset** and **rotation** move the text on the piece. Text that
  touches the hole, or comes within 1 mm of it (the edge of the hole would burn), is flagged under the
  section; with the hole in the center, the alert offers **Move the hole to the edge**.
- Characters the font cannot draw (an emoji, for example) are flagged: they won't be engraved.

Settings saved with a previous version, where the height was that of the font, are converted once when
opened: the pieces keep the same text size.

## Image { #image }

An image is engraved as **Vector** (outlines) or **Raster** (dots, like a photo), with its **size**; its
**offset**, brightness and contrast are under **More settings**. **Fit inside shape** shrinks the image so
that it stays whole inside the cut. A vector image is always trimmed 1 mm from the edge: the engraving
doesn't touch the cut.

## Series { #série }

The **Series** section lays out several coasters on the engraver's sheet:

- the lines of the text (in batch) and the **designs** added with **Add to sheet** (text, image or both);
- the number of **copies** of each design;
- the size of the **sheet** and the **gap** between pieces.

The **Series** tab of the preview shows the sheet as it will be placed. The layout keeps the best
placement between a grid (straight, or staggered for round ones) and nesting: 6 round 90 mm coasters fit
on a 300 × 200 mm sheet. The copies that don't fit are announced at the bottom of the window **before**
placing, and placed on a 2nd sheet next to the first one. A coaster larger than the sheet is left out,
with a message. **Import** becomes **Place N coasters**, and the sheet size is remembered for next time.

Once placed, a notification gives the number of pieces and the size of the whole set.

## Messages { #messages }

An impossible setting shows in red at the bottom of the window, with the limit to respect ("Size out of
range: from 50 to 150 mm"), and **Import** stays grayed out until it is fixed (unless a sheet is ready).
**Reset**, at the bottom of the window, puts back the default shape, text, image and copies; the texts,
the image file, the designs of the sheet and the layers stay.
