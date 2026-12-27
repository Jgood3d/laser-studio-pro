# Keychain

[‹ Back to the tools](outils.md)

**Tools › Keychain generator...** A name cut out on a base that follows the shape of the letters, with a
ring on the left, on the right or at the top. Set the height of the text (that of the capitals, the
letter "H"), the letter spacing and the border. With the box ticked, everything the border doesn't
connect (dot of an i, accent, letter or word too far apart for a small border or large spaces) is
attached to the piece by a bridge, by the shortest way: nothing falls out when cutting. With an image,
the same box connects the detached pieces. The ring is brought closer until it bites into the piece
itself (by the **Overlap** value), even when a slanted letter or an island pushes the edge of the frame
away: it never floats beside it.

At the top of the window, the table lists the keychains to make: one row per name (or per image, with
the **Image** source), and in the **Copies** column, how many to make. **Add** creates a row
(double-click or type to write the name; with an image, choose one or more files), **Remove** deletes
the chosen rows. **Paste a list** adds names copied elsewhere (spreadsheet, text), one per line, and
**Import a CSV…** those of a column of a CSV file. The settings below (font, height, border, mode,
ring…) apply to all the rows. Names and images stay in two separate lists: changing source loses
nothing.

With a single keychain, the preview shows it alone. As soon as there are several, it shows the whole
sheet, copies included, laid out as it will be placed on the nesting sheet (the bed size by default; a
piece may be turned a quarter turn there to save room, never placed upside down). At the bottom of the
window: the number of keychains and the sheet; the button says what it will do, for example **Place 10
keychains**. A piece with no room on the sheet is flagged on the preview. **Gap**, in the **Sheet**
section, sets the space between two pieces. The **3D** view shows the plate of the chosen row.

The settings are sorted into sections: **Text** (or **Image** and **Engraving** for an image), **Plate**,
**Ring**, **Sheet** and **Layers**. A click on a section's title folds or unfolds it; the window
remembers it at the next opening. Sheet and Layers are folded to begin with. The settings you adjust by
eye (height, spacing, border, brightness, contrast, threshold, smoothing) have a slider next to their
field, and the two diameters of the ring are on the same line. The mode (engraved, 2 layers, letters to
glue) and the position of the ring are chosen with a click on buttons side by side; each mode's tooltip
explains it. **B** and **I** (shown in the software's language), next to the font: bold and italic.

A value that prevents the piece from being made (hole larger than the ring, unreadable image…) is
outlined in red, and its section unfolds if it was folded. The preview keeps the last valid piece,
faded, under the message that explains the problem, repeated in red at the bottom of the window;
**Import** stays grayed out and the outline disappears as soon as the value is right again.

Above the preview, colored dots say what each line shows (cut in red, engraving or outline in blue, cut
letters in green, depending on the mode). The magnifying glasses, the wheel or Ctrl++ and Ctrl+- zoom;
drag the preview to move around, and the fit button (or a double-click) goes back to the whole piece.
Under the preview: the dimensions of the piece (or of the sheet); at the bottom of the window: "Preview
up to date".

The preview is computed separately: the window responds during the computation, and "Computing the
preview…" shows at the bottom of the window if it takes a while. **Import** (or **Place 10 keychains**)
takes the piece or the sheet of the preview, without computing it again.

**Reset**, at the bottom of the window, puts back the default sizes, border, ring, shape, detection and
offset; the name, image, font and layers stay.
