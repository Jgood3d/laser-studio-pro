# Stencil Studio

[‹ Back to the tools](outils.md)

**Tools › Stencil Studio (new version)…** A photo or a drawing becomes a plate to cut: a stencil, a plate
for a light effect, a dithered photo or a QR code. The tool sits in the generators window, with the others.

The previous version stays in the **Tools › Stencil Studio** menu, unchanged.

## Step by step { #pas-à-pas }

1. Open an image (**Choose an image…** button of the **Image** section, or drag it onto the page).
   **Canvas image** takes the image already placed in the editor. The style is chosen from the image:
   **Portrait** for a photo, **Line art** for a drawing, **Silhouette** for a logo. You can change it.
2. In the **Photo** tab, frame the image (mouse wheel, drag) and, if needed, outline the subject to
   isolate it.
3. Set the shape and the size of the plate, then look at the **Stencil** tab: details too small, which would
   be removed, are in orange; links too thin are in blue. The alert's button fixes it in one click ("Keep
   them with bridges", "Widen them").
4. The **Render** tab shows the plate in wood, backlit (choose the material and the colour of the light at
   the top of the preview). **Assembled** shows the stacked plates of a layered relief, or the light box
   put together; **Box** shows its parts to cut.
5. Click **Import**.

## Settings, views and statistics { #réglages-vues-et-statistiques }

- The **Search a setting…** field, above the settings, keeps only those whose name or help contains the
  searched word (accents ignored) and opens their sections; empty it to go back to the previous display.
- A changed setting shows **↺** to the right of its field: a click puts it back to its starting value. Its
  section shows a **•**.
- Each rendering has its ready-made style in the **Rendering** section (halftone dots, lines, low poly, QR
  code, layered relief); **Standard** puts back the settings that this style changes.
- The **Render** tab also offers **Material**, **Original** and **Overlay** (the photo under the result), to
  check the computation.
- Under the tabs, the complete statistics of the last computation: contours, bridges, removed pieces,
  threshold, share of the subject, duration, and the summary of the box in its views.

## Layered relief { #relief-en-couches }

The **Layered relief** rendering cuts several plates to stack and glue: the first one, at the back, is solid;
the next ones are more and more open. Alignment holes help line them up: the border widens by itself to
carry them.

To separate the plates by colour (**Details** section, "Separate the plates by": "Dominant colours"), the
**Colour picker** lets you choose the colours by clicking on the photo (eight at most). Click a plate's
colour to change it; the arrows change the order of the plates. **Esc** stops the picker.

The **Render** tab then shows each plate in its own colour, not in wood. The order goes from back to front;
"Light areas are the deepest" or a new image brings the automatic order back.

On import, each plate lands on its own layer (LAYER_1, LAYER_2…), each with its own colour: you can cut
them one after the other.

## Manual bridges and guides { #ponts-manuels-et-guides }

In the **Stencil** tab, **Manual bridge** keeps attached a part that the computation cuts loose: draw a small
stroke across the cut. Drag a bridge to move it, click it to remove it. **Clear manual bridges** removes
them all.

In **Low poly**, **Low poly guides** places markers for the facets: a click places a vertex (eye, nose, tip
of an ear), a drag places an edge; a click on a guide removes it.

**Ctrl+Z** also undoes bridges and guides.

## Hanging loop and text on the ring { #accroche-et-texte-dans-lanneau }

The **Hanging loop** section adds a hole or a tab to hang the plate. **Text on the ring** writes a text at
the top and bottom of the border (round, oval and rectangular shapes); the border widens to carry it.

## Light box { #caisson-lumineux }

The folded **Light box** section prepares the box that lights the plate from behind: front, diffuser, frames
and back, or finger-jointed walls that follow the shape.

- **Add the parts of the light box to the import**: the parts are placed to the right of the plate, on the
  cutting layer.
- **Add the flexibility test to the import**: strips to cut in your real material, to choose the walls that
  bend best.
- **Save the diffuser template (PDF)…**: the diffuser at real size, to print at 100 % (no scaling) to
  trace its outline on the diffusing sheet.
- **Export**: the parts of the box or the flexibility test alone, in SVG or DXF, saved to a file without
  going through the editor.

## My settings { #mes-réglages }

In the **Rendering** section, **My settings** keeps your settings under a name (**⋯** button, **Save as…**)
to call them back later; **⋯**, **Delete** removes the chosen settings. The frame and the subject, specific
to each image, are not saved.

**⋯**, **Export my settings…** writes them all to a file, to keep or to share; **Import my settings…** adds
those of such a file (also exported from the previous version of Stencil Studio). **Save settings** and
**Load settings** keep in a file the settings of a plate with its frame and its subject; both versions of
Stencil Studio read them back.

## In the editor { #dans-léditeur }

The outlines are put on their layers: cutting, frame marking, engraving. A plate of a multi-layer piece gets
its own layer, created if needed. **Ctrl+Z** undoes the addition in one go.

The image, the settings and the window size are kept for the next opening. **Reset** puts the settings
back to their starting values; the image stays. In the page, **Ctrl+Z** undoes the last setting.
