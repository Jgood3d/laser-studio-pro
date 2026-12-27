# The Configure step

**Configure** tells the laser **what to do** with each element (the layers) and **how hard** (the
material). You come here after preparing your drawing, before engraving.

![The Configure step: the list of layers on the left, the settings of the chosen layer on the right](../images/screenshots/05-onglet-configurer.png)

## At the top: the material

- **Material profile**: the material you are engraving (plywood 3 mm, MDF 4 mm, acrylic 3 mm, slate /
  tile, leather 2 mm…, or your own profiles). It is the same choice as the **Material** list of
  **Prepare**: changing one changes the other. Choosing a material applies its power, speed, passes and
  line spacing to all the layers at once; the drawing doesn't change.
- **Colors**: the color of the material and that of the engraving, so that the **Engrave** preview looks
  like the result.
- The icons on the right: **New Profile...**, **Delete Profile**, **Export Profiles (.json)...** and
  **Import Profiles (.json)...**, to back up or share your settings.

Your settings are saved automatically in the chosen profile, machine by machine.

## On the left: the list of layers

One row per layer, run **from top to bottom**:

| Column | Role |
|---|---|
| **Color** | the color of the elements of this layer on the canvas |
| **Name** | "Engraving", "Cut", "Marking", or the name you give it |
| **Mode** | **Fill engraving** (line by line sweep), **Cut**, **Marking (outline)** or **Perforate** (dashes and gaps, to fold or tear off) |
| **Power (%)**, **Speed (mm/min)**, **Passes** | the strength of the laser, see [Speed, power and passes](../comprendre/vitesse-puissance-passes.md) |
| **Active** | a disabled layer is not sent to the engraver |

The buttons to the right of the list add a layer, delete the chosen one (the three base layers cannot
be deleted, they are disabled) and move it up or down. Put the cut last: the piece must not move during
the engraving.

## On the right: the settings of the chosen layer

Click a row: the right-hand pane shows the other settings of that layer, **only those used in its
mode**. Changing the mode loses no setting.

- Fill engraving: **Line spacing (mm)**, **Line direction**, **Overscan**, **Engrave object by object**;
- Cut: **Holding tabs**, **Kerf compensation (mm)**, **Lead-in and lead-out arc** (see
  [The kerf](../comprendre/kerf.md));
- Perforate: **Dash length (mm)** and **Gap length (mm)**;
- Cut, marking and perforate: **Ramp: last pass power (%)**;
- for all: **Laser command** (**Auto (global)**, **M4 dynamic** or **M3 constant**, see
  [Engraving modes](../aide/modes-de-gravure.md)) and **Air assist**, which turns the air blower on during
  the layer.

## To go further

- [Understanding layers and materials](../aide/calques-et-materiaux.md): the detail of each setting, and
  what belongs to each material.
- [Find the settings for a material](../guide/trouver-les-reglages.md): the test matrix.
