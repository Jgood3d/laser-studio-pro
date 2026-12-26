# Settings

**File › Settings…** opens a window that gathers the software's settings: the list of categories on the
left, the chosen page on the right. The window doesn't stop you from working: you can leave it open next
to you. It also opens with **F3**: type the name of a page ("macros", "camera"…).

## Engraver Settings

![The Engraver Settings page: machine profiles, dimensions, laser, limits](../images/screenshots/10-page-parametres-du-graveur.png)

- **Machine profiles**: one profile per engraver, with **+ New machine**, **From the catalog…** (the
  [known engravers](../materiel/graveurs-compatibles.md)), **Update** and **Delete**. Choosing a profile
  loads its dimensions.
- **Engraver dimensions**: **Bed Width (X)** and **Bed Depth (Y)**, the real work area. They draw the bed
  in **Prepare** and **Engrave**.
- **Laser characteristics**: **Spot Size (focal)**, used to suggest the line spacing (see
  [Focus and spot size](../comprendre/focale.md)).
- **Machine limits (for information)**: **Maximum speed** and **Acceleration**. They are used to warn you
  if a layer goes too fast and to estimate the duration; they don't change the GRBL settings.

## GRBL Configuration

![The GRBL Configuration page](../images/screenshots/11-page-configuration-grbl.png)

- **Laser command**: **M4 dynamic** (recommended for a diode) or **M3 constant**, the default value for
  layers set to **Auto** (see [Engraving modes](../aide/modes-de-gravure.md)).
- **Maximum S value ($30)**: must be the same as the engraver's `$30` setting (often 1000), otherwise the
  power percentages are wrong.
- **Framing power** (0.5 % by default) and **Countdown before engraving** (5 s; 0 turns it off).
- The switches: **Include $H (homing at start)**, **Enable Overscan**, **Safe cutting order** (engrave
  before cutting, inside before outside), **Engrave and cut piece by piece**, **Cut shared edges only
  once**.
- **Overscan** (mode, value) and **Return-line offset**, with **Generate forward/return test** to set it
  if the lines engraved in one direction and the other don't line up exactly.
- **Rotary axis (cylindrical object)**: to engrave a glass or a bottle, with the axis that replaces it,
  the drive (chuck or rollers), the diameters and the travel for one turn.
- **Start G-Code** and **End G-Code**: added at the beginning and end of each job.
- **Full GRBL settings ($$)**: **Read from machine** fetches all the engraver's `$0` to `$132` settings;
  **Send to machine** writes them (with care); **Export…** and **Import…** back them up; **Link to active
  machine profile** attaches them to the chosen profile.

## Macros

![The Macros page](../images/screenshots/12-page-macros.png)

A **macro** sends a few lines of G-Code with one click, from the **Jobs** frame of the engraver panel
(engraver connected, never during an engraving). For each one: a **Name**, a **Tooltip**, **Ask for
confirmation before sending**, the **Machine profiles** where it appears (no box ticked: all machines)
and the **G-code**. **Save** confirms the list; **Import…** and **Export…** share it (`macros.yaml`
file).

## Camera

For a webcam placed above the bed: choice of the **Device**, **Calibrate lens…** and **Align to
workspace…** (two wizards, with sheets to print), then **Show camera in the editor**, which places the
image of the bed under the **Prepare** drawing to position the job on the piece.

## Laser Studio Compagnon

The paired [Compagnons](../compagnon.md) (**Forget**, **Restart…**, **Shut down…**), and pairing a new
Compagnon: choose it from the list found on the network or enter its address, check the fingerprint of
its certificate, then enter the 6-digit code it shows.

## Language and theme

![The Language and theme page](../images/screenshots/13-page-langue-et-theme.png)

- **Language**: French, English, German or Spanish, applied at the next start.
- **Interface theme**: **Dark**, **Dark petrol blue** or **Light**.

## Power

**Prevent sleep** of the computer, so as not to cut the USB link during a long engraving: **During a job**
(default, job queue included), **While the engraver is connected** or **Never**. **Also keep the display
on** also stops the screen from turning off.

## Toolbar

The buttons of the small bar in the header, at the top of the window: on the left all the commands,
grouped by menu, with a search; on the right the buttons of the bar, in order. **Add**, **Remove**,
**Move up**, **Move down**, a **Separator**, or **Reset to default**. Right-clicking the bar, **Customize
toolbar…**, also opens this page.

## The test matrix

**Tools › Test matrix** has its own window: it engraves a grid of squares, each with a different power
and speed (or a number of passes), to find the settings for a material. See
[Find the settings for a material](../guide/trouver-les-reglages.md). Its **Relief** mode is used for
[relief engraving](gravure-en-relief.md#finding-the-speed-power-and-depth-per-pass).

![The Test matrix window](../images/screenshots/14-page-matrice-de-test.png)
