# Box

[‹ Back to the tools](outils.md)

**Tools › Box Generator…** A finger-joint box, whose faces interlock like fingers. The settings are
sorted into sections, from top to bottom in the order you decide: the box, the material, the lid, the
compartments, the engraving and decoration, the feet, the layers. Click a section's title to fold it: its
summary shows next to the title ("Compartments · 2 divider(s)"). The page remembers the folded sections.

## Starting from a model { #partir-dun-modèle }

**Start from** offers ready-made boxes (simple box, jewellery box, tea box) and your own presets. The
chosen model applies right away; the laser line (kerf), the clearance, the finger width and the space
between pieces, set for your material, don't change. The **⋯** button saves the settings shown under a
name (the tool asks before replacing a preset with the same name) or deletes yours. **Reset**, at the
bottom of the window, goes back to the simple box; the decorations, layers and material of the 3D
preview are kept.

## Outer or inner dimensions { #cotes-extérieures-ou-intérieures }

- **Outer**: the size of the closed box, seen from outside.
- **Inner (usable)**: the room you will really be able to fill. The height goes from the bottom to just
  under the lid: under the plate and its rim for a lay-on lid, under the sliding plate, or up to the edge
  for an open box. Handy to store cards or spice jars.

A box measures at most 1,000 mm per side.

## The six lids { #les-six-couvercles }

![The six lids](images/boite-couvercles.jpg)

- **Open**: no top (tray, catch-all).
- **Finger joints**: the top is assembled like the other faces, glued or fixed.
- **Lay-on**: a plate the size of the box and a rim to glue underneath, which centers it.
- **Sliding**: the plate slides in from the front in a groove of the walls; the front is lower.
- **Living hinge**: the back wall continues with a slotted area that bends, then with the lid, in a
  single piece.
- **Pinned hinge**: drilled plates stack around a rod (not included); every other one is glued into the
  back wall, the others into the lid.

Only the settings of the chosen lid are shown: length of the slotted area, number and shape of the
hinges, rod diameter, closing magnets, finger notch. What you need to buy separately (rod, magnets) is
listed under the preview, on the **You will need** line.

## The material and the kerf { #la-matière-et-le-kerf }

The **kerf** is the width of material burnt by the laser, often 0.1 to 0.2 mm: the tool widens each piece
by half that value, so that the fingers fit without play. To measure it, cut a small test comb (a 50 mm
strip with a few fingers, and the strip that receives its slots) with a kerf of 0: if the assembly is
loose, increase the kerf by 0.02 mm and start again until it holds tight by hand.

In **Fine settings**: the finger width (automatic: three times the thickness), the **fit clearance** of
the pieces that must slide (lay-on lid, sliding plate, dividers) and the space between pieces on the
sheet.

## Compartments { #compartiments }

Dividers split the inside across the width and the depth. The compartments are equal, or follow
proportions: "1:2:1" makes a central compartment twice as wide as the other two.

## Engraving and decoration { #gravure-et-décor }

- **+ Text** adds a text on the chosen face: type it directly in the list. **+ SVG image…** adds a
  drawing.
- The face is chosen in the **Face** list, or with a click on the face in the cutting plan.
- Under the list, the editor sets the chosen decoration: font, height, bold, italic, offset. You can also
  drag the decoration with the mouse in the preview.
- A decoration placed on a face the box doesn't have (the top of an open box) is flagged under the
  preview and is not engraved.
- The tool can also engrave a pattern on the top (butterfly, leaf, star, mandala) and the number of each
  piece, for the assembly.

Decorations are kept with the other settings from one opening to the next.

## The preview { #laperçu }

The **cutting plan** shows the pieces as they will be placed. It zooms with the wheel or with the
buttons, moves by dragging, and goes back to the full view with a double-click. The line under the
preview gives the dimensions, the number of pieces, the size of the sheet and whether it fits on the bed.
The **Assembled box (3D)** tab shows the assembled box: drag to rotate it, open the lid, spread the
pieces apart to see the assembly, choose the material or save the image as PNG.

The box is computed in the background: the window doesn't freeze, even for a large box or many
dividers.

## Errors { #erreurs }

An impossible box (height too small for the thickness…) is reported in red at the bottom of the window,
and under the field in question, outlined in red. When the fix is certain, a button does it in one click
("Set 18.0 mm"). **Import** stays grayed out until it is fixed.

## Importing { #importer }

**Import** places one piece per object on the cut layer: holes and slots stay with their piece, which
moves in a single click. Engravings go on the engraving layer. If the sheet is larger than the bed,
importing is still possible: the pieces stay selected and **Auto-nesting** lays them out on the bed.
