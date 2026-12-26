# The Engrave step

**Engrave** shows what the laser will do, places the job on the bed and drives the engraver. The G-Code
is computed there by itself, with no button to click.

![The Engrave step: the preview of the laser path, the right column and the engraver panel at the bottom](../images/screenshots/en/06-engrave.png)

## The preview

In the middle, the **2D preview of the laser path**: the job on the bed, in its real place, in the
colors of the chosen material. It is recomputed a short moment after each change (drawing, layers,
settings, position); during the computation, **Cancel** stops it and keeps the previous G-Code.

To the right of the preview, the **+** and **−** magnifier zooms, and the **Simulate** button (▶) replays
the laser's path in about fifteen seconds, in the order it will be engraved.

## The right column

**Launch.** A single big button, whose text says what is left to do: **Connect**, **Home** (homing),
**Frame**, then **Start**; during an engraving, **Pause** or **Resume**; **Unlock** in case of alarm;
**Resume the job** after a stop. When nothing can be sent, a sentence says why, with a button to the
page where you can fix it. Two small buttons are sometimes useful: **Start without framing** (engrave
again a piece already in place) and **Skip homing** (engraver without homing, see
[Origin and framing](../comprendre/origine-et-cadrage.md)).

**Display.** The material of the preview, and switches: **Flip Preview**, **Negative Preview**, **Hide
Rapid Moves**. Below, the legend: moves, overscan, what is already engraved while sending, segments of
each layer.

**Job Position on the Bed.** **Anchor point** (**Bottom-Left (0,0)** or **Center**) and **X / Y Offset
(mm)**: where the job will be engraved (see [Origin and framing](../comprendre/origine-et-cadrage.md)).

**Generation.** **Optimize Path**: the order of the paths is chosen to limit empty moves.

Below, the job's **statistics**: number of lines, dimensions, **estimated time**. After a few engravings
on the same machine, the estimate is adjusted to the real durations.

The small arrow **»** at the top of the column, or **Ctrl+B**, folds it to give the full width to the
preview.

## The bottom panel

It only appears under **Engrave**. **Ctrl+J**, or a click on one of its tabs, unfolds or folds it; it
unfolds by itself when an engraving starts and in case of alarm.

**Engraver**

- **Sent G-Code**: the lines show there as they are sent.
- **Connection**: the port, the link speed (115,200 baud for most engravers), the button to refresh the
  port list, **Port not showing up?** (ⓘ), and **Connect GRBL**. The field below sends a GRBL command
  typed by hand (`$$`, `$H`, `$X`…).
- **Commands and Manual Moves**: the arrows move the head by the chosen **Step (mm)**, at the chosen
  **Speed**; the house starts homing. Below, the head position in X, Y and Z.
- **Jobs**: frame, frame the outline, **Centre of the job**, **Set origin here**, go to the origin, repeat
  the last job, resume an interrupted job, then one button per **macro** (and the one that opens their
  settings). Each button's tooltip gives its name.

**Console / G-Code**: all the engraver's answers, including error messages (`error:N`, `ALARM:N`: see
[GRBL errors and alarms](../materiel/erreurs-grbl.md)).

**Job Queue**: several jobs to engrave one after the other.

**Compagnon**: the jobs sent to a [Compagnon](../compagnon.md), to engrave remotely.

## Starting an engraving

1. Put down the material, and **focus** ([Focus](../comprendre/focale.md)).
2. **Frame** (F6): the head goes around the job, laser barely on. Adjust, frame again.
3. Glasses, extraction, then **Start** (or **Ctrl+Enter**). A single window sums up safety and anything
   that may be wrong (going past the bed, engraver without homing…); confirm.
4. A 5-second **countdown**, with a beep each second, gives you time to put on your glasses; **Cancel**
   (or Esc) stops everything. Its duration is set in the **GRBL Configuration**.
5. The engraving opens in **its own tab**, next to **Engrave**, with its progress and the **Pause**,
   **Stop** and **Emergency stop** buttons. **Engrave** stays free to prepare what comes next.

A G-Code that no longer matches the drawing is **never** sent to the engraver. The red **Emergency
stop** button (or **F9**), at the top of the window as soon as an engraver is connected, stops all
engravings. What comes next is in [During the engraving](../guide/pendant-la-gravure.md).

## To go further

The detailed help describes each case of the **Launch** block (resuming after an alarm, computation
questions, imported G-Code…): see [The three main tabs](../aide/index.md#les-trois-onglets-principaux).
