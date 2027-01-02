# Design library

[‹ Back to the tools](outils.md)

**Tools › Library…** (or the button of the empty canvas): the first page of the generators window.
Ready-to-engrave models, sorted by category: medals, keyrings, totems, Christmas ornaments, desk…

## Finding a model

- **Search**: type one or more words ("bauble name"); each word is looked for in the title, the
  description, the keywords and the category, ignoring accents.
- **Categories**: each one shows the number of models found; a category with no result is grayed out.
  When nothing matches, **Clear the search** brings back all the models.
- **Sort**: most recent first, or by name.
- Under each thumbnail, "Adjustable" flags a model whose dimensions can be set, "Photo" a model that
  comes with a photo. For an assembly (lamp, bench, light box…), the thumbnail is the photo of the
  assembled piece.

## The model page

A double-click, **Enter** or **Details…** opens the model page in the same window; **‹ All designs** (or
Alt+Left) goes back to the grid. On the left, the settings, sorted into sections you can fold:

- **Design**: the options (shape, pattern…);
- **Material**: the thickness of the wood (from 2.5 to 6 mm for all assemblies) and the **slot
  clearance** (0.1 mm by default) added to the thickness in each slot. Measure your board; if the
  assembly is too tight, increase the clearance. It is remembered from one model to the next;
- **Dimensions**, **Decoration**, **Names** for adjustable models;
- **Texts**: content, font and size of each text;
- **Images**: when the model sets aside an area for an image (the clock, for example), click **Choose an
  image…**, then frame it: drag it, zoom with the wheel or the slider, double-click to center it again.
  Only the part visible in the area is engraved, inside its shape.

On the right, the preview follows your choices; it is computed without blocking the window. Below: the
size of what will be imported and the number of pieces. The tabs also show the **Photo** of the finished
piece, the **SVG file** and the **License**: authors, license (what it allows you to do), origin,
credits and assembly instructions. If the model is larger than your engraver's bed, a warning says so
(or says that it fits once rotated): importing is still possible.

If the model overflows the bed, the import offers to **spread its parts over several plates** (or to arrange
them on a single one if that is enough). Each part stays whole, with its holes and engravings. Above the canvas,
the **Plate** bar switches between them, adds one (**+**) or removes one (**−**). Engraving only concerns the
displayed plate; **Queue all plates** computes them all and adds them to the job queue, which waits between two
plates until you have changed the material. For a drawing already in the editor, use **Spread over several
plates…** in the menu that holds the nesting.

**Import** places the model in the editor, with the settings of the model page; from the grid, it is
imported with its default settings. **Reset** puts back the model's default settings (in the model page)
or clears the search (in the grid). The window remembers the category, the search, the sort and the last
model opened.

## Getting the new designs { #mettre-a-jour }

**Update…**, below the grid, downloads the latest library without changing the version of Laser Studio Pro.
The window shows the library in use (original or downloaded, with its channel and date). Choose a channel,
then **Download**:

- **Stable**: the finished designs;
- **Development**: designs **in preparation**. They may still change: try them on scrap material first.

The download (a few megabytes) can be cancelled at any time. The designs appear in the grid at once. The file
received is checked before it is used: if the connection drops or an error occurs, your library stays as it
was.

- The downloaded library **replaces** the one provided with the software: a design which was removed or
  renamed therefore disappears from the grid. **Return to the original library** deletes it and goes back to
  that of the software.
- Your projects do not change: a design already imported stays as it is. Your own designs, added in a
  `resources/library/` folder next to the program, are kept; if one has the same name as a downloaded design,
  yours is shown.
- When you install a version of Laser Studio Pro more recent than the downloaded library, the software goes
  back to its own.
- **Requires a more recent version of Laser Studio Pro**: this design uses a feature your version does not
  have. You can look at it, but not import it.

When the stable library has new designs, a message says so above the grid, with the **Update…** button. The
cross closes it until the next new designs. Laser Studio Pro asks GitHub at most once a day; nothing is
downloaded until you click **Download**. To stop being told: **File › Settings… › Language and theme**.

To add your own models, see
[Library models](https://jgood3d.github.io/laser-studio-pro/contribuer/modeles-bibliotheque/) (in
French).

The generators window, its buttons and its shortcuts are described in [The tools](outils.md).
