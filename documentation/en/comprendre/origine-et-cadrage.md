# Origin, homing and framing

For a drawing to be engraved **in the right place** on the material, the engraver must know where its
head is, and you must know where it is going to engrave. Three ideas answer this.

## Homing: the head learns its position

**Homing** sends the head against its stops (the **limit switches**), in a corner of the bed. Once
there, it knows its exact position: that is the machine's 0, 0 point. A piece placed in the corner of
the bed will then be engraved in the corner of the bed, every time.

- Home the machine **every time you power on** the engraver, and after an alarm or an emergency stop:
  the position is then no longer reliable.
- It is started by the **Home** button of the **Launch** block (**Engrave** step), by the house icon of
  the **Engraver** panel, or in the **First steps** window. The **Include $H (homing at start)** box of
  the **GRBL Configuration** also does one at the start of each job.

**No limit switches?** Some engravers don't have any. Laser Studio Pro detects it on connection (GRBL's
`$22` setting) and then never sends the homing command. The origin is the position of the head **when
the engraver is powered on**: move the head by hand to the front left corner before switching it on.

## The job origin: where the drawing is placed

In the **Engrave** step, the **Job Position on the Bed** frame says where the job will be engraved:

- **Anchor point**: **Bottom-Left (0,0)** places the bottom left corner of the job at the origin,
  **Center** places its center there;
- **X Offset (mm)** and **Y Offset (mm)** move the job from that point.

The preview shows the job on the bed, in its real place. Laser Studio Pro warns you before sending if
the job goes past the edge of the bed.

**Set origin here.** In the **Jobs** frame of the **Engraver** panel, this button makes the current
position of the head the job's 0, 0 point (`G92 X0 Y0` command). Handy without limit switches, or to
engrave on an object already in place: bring the head above the corner you want with the jog arrows,
then click. With the **Center** anchor point, bring the head to the center of the piece.

**Skip homing.** At the **Home** step of the **Launch** block, this small button sends nothing to the
engraver and moves on to the next step: the job's zero is then the position of the head at power-on, or
the one set by **Set origin here**. This choice holds until you disconnect, an alarm or a loss of
position.

## Framing: check before engraving

Before each engraving, **frame**: the head goes around the job with the laser barely on (0.5 % power by
default), just enough to see the light point without marking the material.

| Command | What the head does |
|---|---|
| **Frame**, **F6** | goes around the rectangle that contains the whole job |
| **Frame the outline**, **Shift+F6** | goes as close as possible around what will be engraved or cut, useful for a round shape |
| **Centre of the job** | the laser stays on, still, at the center of the job (30 seconds at most, or until the second click): handy to place a round medal |

If the piece goes past the edge of the material, move the material (or the job) and frame again. The
**Launch** block asks for framing again as soon as the job position or the G-Code change; the small
**Start without framing** button is there to engrave again a piece that is already in place.

The light point doesn't show? Raise **Framing power** in **File › Settings… › GRBL Configuration**: 1 or
2 % is enough on some diodes. Put on your protective glasses, even to frame.

## See also

- [Set up your engraver, once and for all](../guide/regler-le-graveur.md)
- [During the engraving](../guide/pendant-la-gravure.md): resuming after a stop.
