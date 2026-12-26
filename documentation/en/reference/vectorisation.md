# Image vectorization

Vectorization turns an image made of dots (a PNG logo, a scanned drawing, a photo of a sketch) into a
**vector drawing**: clean paths that can be enlarged without blur, edited node by node and above all
**cut** with the laser. For the difference between the two kinds of images, see
[Vector images](../aide/images-vectorielles.md).

![The Image Vectorization tool: the settings on the left, the original image in the middle, the result on the right](../images/screenshots/02-onglet-vectorisation-d-image.png)

## When to use it

- **Yes** for a logo, a pictogram, a text, a line drawing, a silhouette: sharp, high-contrast shapes.
- **No** for a photo to engrave as it is: import it into **Prepare**, where dithering renders its shades
  (see [How to engrave an image](../aide/graver-une-image.md)). A vectorized photo becomes a poster with
  a few flat areas, which can also be a wanted effect.

## Where to find it

- **Tools › Image Vectorization** menu;
- or, on an empty **Prepare** canvas, the big **Vectorize an image** button.

The tool opens as one more step, in the window header, and closes with its cross.

The screen has three parts: the **Settings** on the left, the **Original image** in the middle, the **SVG
preview** on the right (**−**, **Fit** and **+** buttons for the zoom). The result is recomputed by itself
on every change of setting; below the buttons, a line shows the number of paths generated.

To load an image (PNG or JPEG): the **Load an image (or drag and drop)** button, drag the file onto the
window, or **Ctrl+V** to paste an image copied elsewhere. The bar above the image lets you rotate it or
remove it.

## The settings

| Setting | What it does |
|---|---|
| **Mode** | **Black & white**: everything dark becomes a single black shape. **Color**: the image is reduced to a few colors, and each color becomes a separate path. |
| **Render** | **Fill (engraving)**: solid shapes, to engrave. **Outline (cutting)**: only the edge of the shapes, for the laser to follow. |
| **Centerline (avoids doubled lines)** | In black and white only. A drawn stroke is reduced to a single line, along its middle, instead of being surrounded by its two edges. Ideal for a line drawing to engrave in a single pass. |
| **Solid-fill threshold (px)** | With the centerline: above this thickness, in image pixels, an area stays a solid shape instead of being reduced to a line. Large flat areas stay solid, thin strokes become lines. |
| **Stroke width** | The thickness, in millimeters, of the outline strokes and centerlines in the SVG file. It changes the display, not the width of the laser line. |
| **Auto threshold** | When ticked, the software chooses by itself where the limit between light and dark lies. |
| **Threshold** | Untick **Auto threshold** to set this limit by hand: to the left, only very dark tones count; to the right, the grays too. |
| **Invert** | Swaps light and dark: for a white drawing on a black background. |
| **Smoothing** | Softens the image before the computation: fewer small snags on the edges. 0: none. |
| **Simplify** | 0: the path follows the image as closely as possible. The higher the value, the fewer nodes and the smoother the curves, at the cost of small details. |
| **Minimum area** | Spots smaller than this area (in image pixels) are ignored: useful against the dust of a scan. |
| **Number of colors** | In **Color** mode only: the number of colors kept (from 2 to 32). |

**Output size**: **Width**, **Height** and **Unit** (mm, cm or inches) of the drawing produced. **Keep
aspect ratio** keeps the width / height ratio of the image.

## Getting the result

- **Send to vector editor**: the drawing arrives on the **Prepare** canvas, ready to be placed, edited,
  engraved or cut. Solid shapes go onto the layers as for an imported SVG file (black to engraving, red
  to cutting); outlines and centerlines go onto the cutting layer. Then change an object's layer if
  needed (see [How to engrave or cut with a vector image](../aide/graver-decouper-vectoriel.md)).
- **Export as SVG…**: saves the drawing to a file, to work on it again in Inkscape or another program.

## Example: cutting a logo out of plywood

1. **Tools › Image Vectorization**, then load the logo (black on a white background).
2. **Mode**: **Black & white**; **Render**: **Outline (cutting)**.
3. Look at the preview: holes or stray spots? Increase the **Smoothing** and the **Minimum area** a
   little. Jagged edges? Raise **Simplify** to 1 or 2.
4. **Width**: 100 mm, **Keep aspect ratio** ticked.
5. Click **Send to vector editor**.
6. In **Prepare**, place the logo; check the speed, power and passes of the cutting layer in
   **Configure**, then generate and engrave as usual.

## Pitfalls and tips

- **Start from a sharp image**, large enough (at least 1,000 pixels wide for a logo) and with good
  contrast. A blurry image or a heavily compressed JPEG gives nibbled edges.
- **A line drawing cut twice**: in **Outline (cutting)**, each stroke has two edges, so two paths side by
  side. Tick **Centerline** to keep only one.
- **Everything is black or everything has disappeared**: untick **Auto threshold** and set the
  **Threshold** by hand, or try **Invert**.
- **Too many nodes** (slow editor, jerky cutting): raise **Simplify**.
- **In color**, keep few colors: each one becomes a path to put on its layer.
- To **engrave** a photo, do not use this tool: import it directly into **Prepare**.
