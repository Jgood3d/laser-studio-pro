# Puzzle

[‹ Back to the tools](outils.md)

**Tools › Puzzle generator…** The settings are sorted into sections, which a click on their title folds
or unfolds (the state is remembered):

- **Puzzle size**: width and height. If an image is on the canvas (selected, or the only one), the
  puzzle takes its size and place when the window opens; **Fit to the image** takes them again after a
  change, and "Fitted to the image" confirms it. Engrave the image, then cut the puzzle over it.
  **Choose an image…** takes a photo from the disk, without going through the canvas: it shows under the
  cut, the puzzle fits itself to it (at the size an image import would give it) and its name shows next
  to the button. For this puzzle, it replaces the canvas image; the bin removes it (back to the canvas
  image, if there is one). "Import" then places the image and the cut together on the canvas, fitted to
  each other; a single Ctrl+Z removes both. The photo is remembered for the next opening; if the file has
  disappeared, the window says so discreetly and opens without an image.
- **Pieces**: **By number** (24, 48, 100, 300 or "Other…"), the closest grid of square pieces is computed
  and shown ("Grid 13 × 7 = 91 pieces of 9.2 × 9.3 mm": the real number may differ a little from the
  number asked for); or **Columns × rows**, as you like. The first time, the puzzle has about 24 pieces.
- **Piece shape**: **Classic** style (pieces with tabs) or **Wavy** (grid without tabs). The size of the
  tabs, the width of their head and that of the neck are set with sliders, in % of the smallest side of
  a piece: the shape stays the same when the grid changes. **Irregularity** shifts the tabs along the
  sides and varies their size (0 %: all the same and centered). **Seed** is the puzzle's number: same
  settings and same seed give the same puzzle, to make a lost piece again; **New seed** offers another
  one.
- **Cutting and position** (folded to begin with): cut layer, width of the laser line (the outer outline
  is enlarged by half the line, so that the finished puzzle has the requested size) and X / Y position.

**Reset**, at the bottom of the window, puts back the default number of pieces, shape, irregularity and
line; the size, position, seed and layer stay.

The preview shows the whole puzzle, as it will be cut: the outline in red, the cuts between pieces in
blue. Under the preview, the number of pieces, the size of one piece and that of the puzzle; at the
bottom of the window, "Preview up to date", or "Computing the preview…" if the computation takes a
while. Zoom with the − and + buttons, the wheel or Ctrl++ / Ctrl+-, move the view by dragging it; the fit
button or a double-click goes back to the whole puzzle. With an image (on the canvas, or chosen in the
window), **Image below** shows it under the cut: you see where the cuts go on the photo. **Numbers**
numbers the pieces, from left to right and from top to bottom; the numbers are only in the preview, they
are not engraved. An impossible setting (pieces smaller than 3 mm, for example) outlines the field in
question in red, the preview and the bottom of the window (in red) say what to fix, and "Import" stays
grayed out until it is fixed. "Import" places exactly the puzzle of the preview.
