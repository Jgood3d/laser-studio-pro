# Placement jig

[‹ Back to the tools](outils.md)

To engrave objects that are already made (keychains, pens, bottle openers, ready-made blanks), they must
always be placed in the same spot. The **placement jig** is a plate with one pocket per object, in its shape
and size, with a little clearance: you cut it once, fix it on the bed, and each object laid in its pocket
lands right under its engraving.

## Opening the tool

Select the object to hold (its outline, or the drawing to engrave on it), then **Arrange** menu of the
editing bar › **Placement jig…** (also in **More › Duplicate**, or through the **F3** search). The object's
dimensions are taken from the selection; without a selection, type the object's width and height.

## The settings

- **Object width** and **Object height**: adjust them if needed, for example from a caliper measurement.
- **Clearance around the object**: the space left on each side, so that the object can be placed and
  removed easily (usually 0.2 to 0.5 mm, depending on the laser and the material).
- **Pocket shape**: **Rectangle** (with **Pocket corner radius**) or **Ellipse / circle**.
- **Pockets across** and **Pockets down**: the number of pockets (400 at most).
- **Horizontal spacing between objects** and **Vertical spacing between objects**: the edge-to-edge
  distance between two neighbouring objects, the same notion as in *Duplicate in series*. It must be more
  than twice the clearance, otherwise the pockets overlap.
- **Following rows**: **Upwards** (first pocket at the bottom left) or **Downwards**.
- **Plate border** and **Plate corner radius**.
- **Add a solid base plate (same outline)**: a second plate, without pockets, to glue underneath to close
  the bottom.
- **Plate position**: **Beside the selection**, **Around the selection (the 1st pocket surrounds the
  object)** or **X / Y position**.
- **Cut layer**: the layer of the plate and pocket outlines.

Under the settings, the window gives the size of a pocket and of the plate, the pitch between pockets and
the thickness of the wall between two pockets. It warns if the wall is fragile (less than 2 mm: increase
the spacing or reduce the clearance) and if the plate exceeds the work area. The jig is undone with a
single **Ctrl + Z**.

## Engraving a series in the jig

The pockets are laid out like the copies of [Duplicate in series](serie-et-csv.md): with the same columns,
the same spacings and the same row direction, each copy lands in its pocket.

1. Draw the engraving of one object, in its place on the object.
2. **Placement jig…**, position **Around the selection**, then cut the plate (and the base plate) from an
   offcut. Do not move the plate any more, or mark its place on the bed.
3. Delete the jig outlines from the canvas (or turn their layer off), select the engraving, then
   **Duplicate in series…** with the same columns, spacings and row direction.
4. Put the objects in their pockets and start the engraving.

> **Tip**: to check the placement before engraving real objects, move the engraving to the **Marking**
> layer, at low power, and run it on a piece of paper laid on the jig.
