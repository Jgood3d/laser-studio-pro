# The kerf

## What it is

When cutting, the laser does not cut along an infinitely thin line: it burns a small strip of material,
centered on the path. The width of this strip is called the **kerf**. On a diode engraver, it is often
0.1 to 0.2 mm; it depends on the spot size, the focus, the material and its thickness.

As a result, a cut piece is slightly **smaller** than the drawing (by half the kerf on each side), and a
hole slightly **bigger**. For a medal, you can't see it. For a finger-joint box or a lid that must fit,
it makes the difference between an assembly that holds and one that wobbles.

## Measuring it

1. Draw a 20 mm square and cut it out of your material, without compensation.
2. Measure the resulting square with a caliper, for example 19.85 mm.
3. The kerf is the difference: 20 − 19.85 = **0.15 mm**.

For more precision, cut a row of 5 or 10 squares side by side, and divide the total difference by the
number of squares.

For a finger-joint box, the [Box tool](../aide/outil-boite.md#la-matière-et-le-kerf) page offers another
method: a small test comb, adjusted until it holds tight by hand.

## Compensating for it

**In the cutting layer.** In the **Configure** step, click the **Cut** layer: its right-hand pane offers
**Kerf compensation (mm)**. Enter your kerf and tick the box: outer outlines are shifted outward and
holes inward by half the kerf, so that the piece and its holes keep the dimensions of the drawing. Open
paths do not change. Unticking turns the compensation off without losing the value.

**In the tools.** The [finger-joint box](../aide/outil-boite.md) has its own kerf setting, which widens
each piece so that the fingers fit without play. Don't compensate twice: if the tool already
compensates, leave the layer compensation unticked (or the other way round).

**To check**, the **Laser view** switch of the **Prepare** step shows the laser's real line on the
drawing, offset by the kerf when compensation is on, with the holding tabs and the cutting order.

## Related settings

The cutting layer's pane also holds:

- **Holding tabs (count)** and **Tab width (mm)**: small sections left uncut on each outer outline, so
  that the piece stays attached to the sheet until the end of the job;
- **Lead-in and lead-out arc (radius, mm)**: the laser switches on in the scrap, next to the outline,
  and joins it with a quarter circle, so that the piercing mark does not land on the edge of the piece.

In **File › Settings… › GRBL Configuration**, **Cut shared edges only once** avoids cutting twice the
edge shared by two pieces placed edge to edge; it applies after kerf compensation.
