# Speed, power and passes

Three settings decide what the laser does to the material. They are set for each layer, in the
**Configure** step, and remembered for each material.

## The idea: an amount of energy

What matters is **the energy received by each millimeter** of material. It goes up when:

- the **power** goes up: the beam is stronger;
- the **speed** goes down: the beam stays longer in the same place;
- the number of **passes** goes up: the laser goes over the same place again.

Doubling the power or halving the speed gives roughly the same energy. But not quite the same result:
high power and fast speed mark more crisply, low power and slow speed heat deeper and brown the area
around the line more.

## The three settings

**Power (%)**: the strength of the laser, as a percentage of its maximum power. 100 % matches your
engraver's `$30` value (often 1000), set in **File › Settings… › GRBL Configuration**, **Maximum S value
($30)** field: check that it matches the machine's, otherwise the percentages are wrong. In the G-Code,
power is written `S` (for example `S350` for 35 % with `$30=1000`).

**Speed (mm/min)**: the speed of the head while it engraves or cuts. In the G-Code, it is written `F`. If
it is above the machine's maximum speed (**Engraver Settings**), Laser Studio Pro warns you before
sending.

**Passes**: the number of times the laser goes over the layer. Useful to cut thick material: two or
three medium passes are often better than a single very slow one, which burns the edges and may catch
fire. For cutting (and for marking or perforation paths), the **Ramp: last pass power (%)** setting
allows a gentler last pass.

## Ballpark figures

There is no universal value: two engravers with the same advertised power don't engrave the same way,
and neither do two boards of the same wood. The **built-in materials** (plywood 3 mm, MDF 4 mm, acrylic
3 mm, slate, leather 2 mm…) give **starting points**. To find yours:

1. choose the closest material in the **Material** list;
2. engrave a **test matrix** (**Tools › Test matrix**) on a scrap of the same material: a grid of
   squares, each with a different power and speed;
3. copy the values of the best square into the layer, then save them in your own material profile
   (**New Profile**).

The full walkthrough is in [Find the settings for a material](../guide/trouver-les-reglages.md).

## Settings by type of job

| Job | Power | Speed | Passes | What to look for |
|---|---|---|---|---|
| **Engraving** (photo, solid area) | low to medium | fast | 1 | dark without being burnt, sharp edges |
| **Marking** (fine line) | low | medium to fast | 1 | visible line without digging |
| **Cutting** | high | slow | 1 to several | the piece falls out by itself, edges barely burnt |

When engraving, the **line spacing** (right-hand pane of the layer) matters as much as the power: the
smaller it is, the more energy the surface receives. It can follow the laser's spot size automatically:
see [Focus and spot size](focale.md).

## If the result isn't right

- **Too light**: lower the speed or raise the power, in small steps. Check the focus.
- **Burnt, blurry edges**: raise the speed or lower the power. Check the focus.
- **Darker corners**: use the **M4 dynamic** laser command, which lowers the power when the head slows
  down (see [Engraving modes](../aide/modes-de-gravure.md)).
- **The cut doesn't go through**: add a pass, or lower the speed.
