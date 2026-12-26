# Vector images

## Two ways of describing an image

A **raster image** (JPEG, PNG photo…) is a grid of small colored squares, the *pixels*. It describes the
shades of a photo very well, but when you enlarge it, the pixels become visible and the edges get jagged.

A **vector image** (SVG, DXF…) contains no pixels: it describes **geometric shapes** by their
coordinates. Instead of saying "these 10,000 pixels are black", it says "a circle 20 mm across, centered
here". You can enlarge it as much as you like, and the line stays perfectly sharp.

## What is a vector?

A vector drawing is made of **paths**. A path is a series of points joined by straight segments or by
**Bézier curves**, whose shape is set by handles.

- A **closed** path comes back to its starting point: it encloses an area (a circle, a heart, a letter).
- An **open** path has two ends: it is a simple line.

Each path can have:

- a **stroke**: the line that follows the path, with a thickness and a color;
- a **fill**: the color of the area inside a closed path.

Text is a vector shape too: each letter is drawn with paths.

## Why it is ideal for the laser

The laser moves from one point to another: a vector path directly gives it the route to follow. That is
what makes it possible to **cut** and **mark** precisely, to the exact dimension.

In the vector editor, each element is assigned to a layer:

| Drawing element             | Suggested layer |
|-----------------------------|------------------|
| Outer outline of a piece, holes | Cut (the laser follows the path and goes through) |
| Decorative line, folding line | Marking (the laser follows the path on the surface) |
| Solid area, filled text | Fill engraving (the laser sweeps the inside) |

The same shape can be used twice: a circle can be engraved solid then cut out, by duplicating it on two
layers. How to do it is explained in
[How to engrave or cut with a vector image](graver-decouper-vectoriel.md).

## Where do vector drawings come from?

- **Drawing software**: Inkscape (free), Illustrator, or CAD software for DXF files. Import them with
  **Tools › Import SVG / DXF / image…**
- **Laser Studio Pro's editor**: text, simple shapes, and the generators of the Tools menu (see
  [The tools](outils.md)).
- **The design library**, ready to engrave.
- **The Image Vectorization tab**, which turns a raster image (a logo, a line drawing) into vector paths,
  in black and white or in color. See [Image vectorization](../reference/vectorisation.md).

> **Tip**: vectorization gives good results on sharp, high-contrast drawings. For a photo, import it as
> it is into the editor: it engraves the shades through dithering.
