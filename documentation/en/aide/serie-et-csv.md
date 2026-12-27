# Engraving a series (CSV list)

[‹ Back to the tools](outils.md)

**Duplicate in series…** reproduces a design (a keychain, a medal, a tag…) in several copies laid out on the
sheet. Each copy can get its own text: a list of names typed by hand or read from a CSV file (mail merge),
or a number that counts up by itself.

## Preparing the design

1. Draw one copy: for example the outline on the **Cut** layer and the name on the **Engraving** layer.
2. Select the **whole** copy (click, Ctrl + click or selection rectangle): outline, engraving and text
   together make one copy. For a different name on each copy, the text of the design must be part of the
   selection.
3. **Arrange** menu of the editing bar, at the top of the canvas, › **Duplicate in series…** (also in the
   **More › Duplicate** menu, or through the **F3** search).

The original becomes the first copy.

## The settings

- **Number of copies**: ignored as soon as a list of texts is entered; there is then one copy per line.
- **Text to customize**: if the selection holds several texts, the one that changes from copy to copy.
- **One text per copy (one per line)**: the list of names; **Import a CSV…**, next to it, fills it from a
  file (see below). 500 copies at most.
- **Keep each text centered on the original position**: a short or long name stays centred in place of the
  design's text. If a text goes beyond the design, a message names the copies concerned.
- **Layout**:
  - **Grid**: **Columns**, **Horizontal spacing**, **Vertical spacing** (edge-to-edge distance between two
    copies) and **Following rows** (**Upwards** or **Downwards**). The window shows the footprint of the
    series, and warns if it exceeds the machine work area.
  - **Automatic arrangement (nesting)**: each copy is placed as one block, as tightly as possible on a
    sheet whose size you give, with its bottom-left corner, the spacing between parts, the margin, the
    allowed rotations (none by default, so that texts keep their direction) and the precision. **Avoid
    objects already present** does not cover the canvas objects outside the selection (a batch duplicated
    just before, for example): untick it if a frame or background fills the whole sheet. The other boxes
    are those of **Auto-nesting** (see [The tools](outils.md#auto-nesting)).
- **Engrave and cut piece by piece**: each copy is engraved then cut before the next one, from bottom to
  top; an interruption only loses the current piece. See *The cutting order* in
  [Vector engraving and cutting](graver-decouper-vectoriel.md).
- **Cut shared edges only once**: for copies placed edge to edge, a shared edge is cut only once.

The settings are kept for next time, except the list of texts. The whole series is undone with a single
**Ctrl + Z**.

## Importing a CSV list

**Import a CSV…** takes the list from a file exported by a spreadsheet (Excel, LibreOffice, Google Sheets)
or from a plain text file (`.csv`, `.txt`, `.tsv`). The separator (semicolon, comma, tab or vertical bar)
and the encoding are recognised automatically.

The **Import a list (CSV)** window offers:

- **The first row is a header (“First name”…)**: ticked automatically if the first row looks like one;
- **Names column**: the column to read, by its title or number; the one called "First name" (or
  "Prénom"…) is chosen automatically;
- **Remove duplicates** (ticked by default).

Below, a preview of the list and the number of names, with the duplicates removed and the extra names
beyond the limit. **OK** replaces the list of the window with the one from the file. Empty rows are
ignored.

The same button exists in the generators that make series: the
[Christmas ornament](outil-boule-de-noel.md), the [Keychain](outil-porte-cles.md) and the
[Coaster](outil-dessous-de-verre.md).

## Numbering the copies

Without a list, a text that contains `{n}` is numbered: "No. {n}" gives "No. 1", "No. 2"…; `{n:03}`
writes the number with three digits (001, 002…). The other variable text fields remain available:
`{date}`, `{heure}` and `{annee}`.

## Example: a series of keychains

1. One keychain: outline and ring hole on **Cut**, "Lea" on **Engraving**.
2. Select the three objects, then **Duplicate in series…**.
3. **Import a CSV…**: the class file, "First name" column.
4. **Layout**: **Automatic arrangement (nesting)**, at the size of your sheet, then **OK**.
5. Check in **Engrave** that everything fits on the sheet, and start.

To engrave the same series on objects that are already cut, see the [Placement jig](gabarit.md).
