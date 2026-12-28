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
- **Focusing power** (3 % by default, 5 % at most): the still laser of **Tools › Turn on laser for focusing** (see
  [Tools](../aide/outils.md)).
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
and speed (or a number of passes), to find the settings for a material. The step-by-step method is in
[Find the settings for a material](../guide/trouver-les-reglages.md); here are the settings in detail.

![The Test matrix window](../images/screenshots/14-page-matrice-de-test.png)

- **Test mode**: **Engraving** (the squares are filled line by line), **Cutting** (one outline per
  square) or **Relief** (each square is a staircase of depths, for
  [relief engraving](gravure-en-relief.md#finding-the-speed-power-and-depth-per-pass)).
- **Matrix X offset** and **Matrix Y offset**: where the grid starts on the bed.
- **Minimum power**, **Maximum power** and **Power step**: the powers tried, one per column (engraving and
  relief). In cutting, a **Single power** for all the squares, and the passes vary instead: **Minimum
  passes**, **Maximum passes** and **Passes step**.
- **Minimum speed**, **Maximum speed** and **Speed step**: the speeds tried, one per row.
- **Square size** and **Spacing** between the squares.
- **Lines per mm (engraving)**: the gap between fill lines, taken from the laser's focus (with its DPI
  equivalent).
- **Laser command** (**M4 dynamic** or **M3 constant**) and **Include $H (homing at start)**.
- In **Relief**: **Staircase steps** (the number of steps of each square); **Fine relief (around a
  setting)** replaces the ranges with a starting setting (**Starting speed**, **Starting power**), plus or
  minus ranges (**Speed range**, **Power range**) and the **Width of one band**.
- **Test from an image** (engraving only): each square engraves a piece of your image, with its settings,
  instead of a solid fill. **Choose an image…** or **Loaded image** (the image selected on the canvas, or
  the only one on the canvas), **Real width of the image**, **Negative (invert colors)**, and the engraved
  area (**Area: width**, **Area: height**, to place on the preview): the size of the squares becomes that
  of this area.

**GENERATE TEST MATRIX** computes the grid, labeled with its values, and opens the **Engrave** step.
