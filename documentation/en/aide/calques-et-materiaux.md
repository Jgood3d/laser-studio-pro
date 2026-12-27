# Understanding layers and materials

In Laser Studio Pro, two ideas work together:

- the **layers** say **what to do**: engrave, cut or mark;
- the **materials** say **how hard**: the same cut doesn't need the same power in 3 mm plywood and in
  leather.

Both are set in the **Configure** tab.

## Layers

A layer groups the elements handled the same way. Three base layers are always there: **Engraving**,
**Cut** and **Marking**. They cannot be deleted; untick *Active* if one of them isn't needed.

You can add your own layers with **+ Layer**, for example:

- a "Light engraving" for shading, next to the normal engraving;
- an "Inner cut" to do before the outline;
- a "Fine marking" for folding lines.

The **Move up** and **Move down** buttons, just to the right of the list, change the order of the
layers: they run from top to bottom.

The layer list shows the essentials: color, name, mode, power, speed, passes and *Active*. Click a row
(simply hovering doesn't select it): the right-hand pane shows the other settings of that layer, only
those used in its mode. For example, holding tabs and kerf compensation only appear for a cut, line
spacing only for a fill engraving. Changing the mode changes the settings shown; no setting is lost.

The pane's **Air assist** setting turns on the air blower (air assist, M8 command) during the layer and
turns it off (M9) afterwards: useful for cutting, for fewer flames and a cleaner cut.

A layer has two kinds of settings:

- **the same for all materials**: name, color, mode (fill engraving, cut, marking), overscan, laser
  command (M3 / M4), air assist, active;
- **specific to each material**: power, speed, number of passes, fill step.

## Materials

A **material profile** stores, for each layer, its **power**, **speed**, **number of passes** and
**fill step**.

**Each layer exists in each material, with possibly different settings.** The *Cut* layer is the same
everywhere, but it can be set to 95 % and 2 passes for plywood, and to 70 % and 1 pass for leather.

When you change material in the **Material profile** list (or in the **Material** list of *Prepare*,
which is the same), all the layers take that material's settings. The drawing doesn't change: the same
file can be cut in wood or acrylic just by changing the material.

A few profiles are supplied to begin with: *Custom* (the default profile), *Plywood 3mm*, *MDF 4mm*,
*Acrylic 3mm*, *Slate / Tile* and *Leather 2mm*. They are starting points: every laser is different,
check them with a test matrix.

The chosen material is saved in the project: when you reopen the project, you get its material back. It
also gives its colors to the *Engrave* preview, and suggests an **image preset** (background, negative,
tones, dithering) for the images you have never touched.

> ⚠ The supplied values don't replace a test. Too much power can set the material on fire: always watch
> the machine.

## Creating a material

1. Choose the material closest to yours.
2. Click **New Profile...**, give it a name ("Bamboo 4mm", "Vegetable-tanned leather"…) and choose its
   two colors for the *Engrave* preview: the **Material color** (the background) and the **Engraving
   color** (what the burnt material becomes). It starts with the current settings.
3. Set the power, speed, passes and step of each layer.

Changes are saved **automatically** in the chosen material: no need for a "Save" button.

**Delete Profile** removes the chosen material (except *Custom*, the default profile).

## Changing a material's colors

**Colors…**, next to the profile list, changes the two colors of the *Engrave* preview for the chosen
material, including a supplied one (for example an acrylic of another shade than black): the **Material
color** and the **Engraving color**. The preview follows at once, and the colors go with the profile
when you export it.

**Reset** brings back the original colors: those of the supplied material, or the light background for
a material you created.

The colors only change the preview: neither the G-Code nor the image preset suggested by a supplied
material. If you choose a dark material that the laser lightens, check that the image has the negative
turned on (**Invert colors (negative)**, or an image preset with a black background): otherwise the
preview rightly shows a negative engraving.

## Sharing your materials

**Export Profiles (.json)...** saves all your materials into a file, to keep as a backup or share with
other users. **Import Profiles (.json)...** adds them; a material with the same name is updated.

Materials belong to each **machine profile** (*File › Settings › Engraver Settings* menu): two engravers
of different power each keep their own settings.

To create the profile of a commercial engraver (Elegoo Phecda, Ortur Laser Master 3, Sculpfun, Creality
Falcon, Longer Ray5, xTool D1 Pro…), click **From the catalog…**: choose the brand and model, then
**Create the profile**. The work area, spot size and maximum speed published by the manufacturer are
copied, with links to its documents. Acceleration is not published: once connected, **Read from
machine** (*File › Settings › GRBL Configuration*) reads the machine's real settings, which the
estimated engraving duration uses. The catalog sends nothing to the engraver.

## Finding the right settings

**Tools › Test matrix** engraves a grid of squares, each with a different power and speed. Engrave it on
a scrap of your material, find the best square, and copy its values into the matching layer.

For cutting: look for the fastest speed that cuts cleanly through the material, in one pass or more. For
marking: the lowest power that leaves a clearly visible line.

See also [Understanding the engraving modes](modes-de-gravure.md).
