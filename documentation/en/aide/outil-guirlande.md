# Garland / Name

[‹ Back to the tools](outils.md)

**Tools › Garland / Name…** Two uses, a single text setting. The type is chosen with the two buttons at
the top of the page: **Garland to hang** or **Name to stand**. The settings are sorted into sections that
fold (Text, Hanging or Base, Letters, Drawing inside the letters, Layers); a folded section sums up its
settings in its title ("Letters · gap 4 mm · parts joined"), and the page reopens as you left it. Only
the settings useful for the current choice are shown.

## Text { #texte }

One line per row ("Merry" then "Christmas"), 6 lines and 80 characters at most. The **letter height** is
that of the capitals (the "H"), from 10 to 300 mm.

**Font**: "Italic" is grayed out when the font has no italic style. A character missing from the font (an
emoji) is flagged, then left out; a font that gives no outline is called "unreadable". Thin handwriting
at a small size (Dancing Script at 20 mm) triggers the "Thin letters" alert: parts thinner than 1.2 mm
may break; enlarge the letters, tick Bold or thicken the outline.

## Size and bed { #taille-et-plateau }

Under the preview, a line gives the size of the whole set, the number of pieces and whether the set
**fits on the bed** of your engraver. If it is larger, the bed appears dotted in the preview and an alert,
under the text, says so: a **Split after "Merry"** button breaks the line in the middle of the longest
line. Importing is still allowed: if it goes past the material sheet (the nesting one, otherwise the
bed), the placed pieces are selected and the notification offers **auto-nesting** to lay them out.

## Garland to hang { #guirlande-à-suspendre }

Each letter becomes a piece. In the **Hanging** section, the **holes**:

- **Ear**: an ear above the letter, to hang it on a string. The string appears dotted in the preview,
  without being cut. A narrow letter (i, l, j) only has one ear, in the center; when an ear sticks out
  of its letter, the gap between letters is counted from the ear: two pieces never touch.
- **In the letter**: a hole drilled in the letter, to link the letters together. It always keeps at least
  1.6 mm of material around it: if the letter is too thin (often under 30 mm high), it has no hole and an
  alert says so, with the **Use ears** button.
- **None**: letters without holes.

**Per letter**: 1 hole (in the center) or 2 (one on each side).

## Name to stand { #prénom-à-poser }

A word in a single piece (**Pieces: One word**) or one piece per letter, standing on a **base**, chosen by
button; a sentence under the buttons says what each one does:

- **Feet**: a plinth under the word has notches the width of the plywood (thickness + clearance); each
  foot, cut from the same plywood, slots into it. With two feet per piece, the name stands both ways.
- **Flat base**: a flat slotted base receives tenons. Untick **Bar under the letters** so that the tenon
  starts directly from the bottom of each letter (separate letters, a tenon where the letter has
  material).
- **Notch**: no bar, each letter is a piece with a notch (two for a letter with two legs) at its bottom,
  where a cross-shaped foot slots in.
- **None**: the letters alone.

The plywood thickness is under the buttons; the height of the plinth, the depth of the notches, the size
of the feet and of the flat base are in the folded **Plinth and feet** subsection. The feet are laid out
under the text.

## Letters { #lettres }

Gap between the letters (at least 1 mm for a garland, with separate pieces), between the lines,
thickened outline around the letters.

**Join detached parts**: dots and accents (i, ë), and for a name to stand the hyphen, the apostrophe or
the bars of an "=", are connected to the rest of the piece by a bridge, as short as possible, so as not to
fall out when cutting. The bridges added are green in the preview. Between two letters ("Jean-Baptiste"),
the bridge shows: untick the box to remove it, and glue the part on by hand.

## Drawing inside the letters { #dessin-dans-les-lettres }

Stars, dots, hearts, snowflakes, your SVG file or an image (traced as for keychains), one per letter or
scattered, engraved or cut out (openwork). A drawing that doesn't fit entirely in a letter is left out.
Scattered and cut out, two drawings stay at least 1.6 mm apart, so that the wall between them holds when
cutting.

With an image or an SVG, the **Covers the letter** layout fills the letter (or the whole line): set the
enlargement (10 to 1000 %) and the offset; what goes past the edge of the letter is cut off. It is
engraved: as **vector** (outlines), or as **raster** (grayscale): the image is then placed on the canvas,
linked to its piece, where the **dithering** is set (image preset, algorithm) as for any image, and the
cut is placed right on top of it.

## Preview { #aperçu }

The preview has a **Flat layout** tab and a **3D** tab. The flat layout zooms (wheel, buttons or Ctrl++ /
Ctrl+-), moves by dragging, and fits again with a double-click; the raster image appears faintly on the
letters. It is computed in the background: the page doesn't freeze while you type, and "Computing…"
shows at the bottom if the computation takes a while. The generators window goes **full screen** with the
button or F11.

An impossible setting (empty text, hole too large…) shows in red at the bottom of the window, and
**Import** stays grayed out until it is fixed. **Import** says how many pieces will be placed. **Reset**,
at the bottom of the window, puts back the default settings; the text, the font, the drawing files and
the layers stay.

## Fonts and licenses { #polices-et-licences }

The fonts supplied with Laser Studio Pro (Rubik, Dancing Script) are under the SIL OFL 1.1 license: you
can engrave and cut what you make with them, including to sell it. A font from your system, your SVG file
or your image fall under their own license. The patterns (stars, hearts, dots, snowflakes) are drawn by
the software.
