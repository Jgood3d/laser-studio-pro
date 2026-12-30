# Understanding the engraving modes

Two settings have a big influence on the quality of an engraving: the way the laser **doses its power**
(constant or variable) and **overscan**.

## Constant or variable power

### The problem

The laser head doesn't always move at the same speed: it **slows down** to start, brake and turn in
corners. Yet the slower the head, the longer the laser stays in the same place, and the more it heats
the material.

### M3: constant power

In **M3** mode, the laser keeps **exactly the same power**, whatever the speed. Where the head slows down
(corners, starts and ends of lines), the engraving is darker, and sometimes burnt.

This mode is still useful for **cutting**: a constant power helps to go through the material evenly,
corners included.

### M4: variable (dynamic) power

In **M4** mode, the engraver **adapts the power to the actual speed**: if the head slows down by half,
the power drops by half. The amount of energy received by the material stays the same everywhere.

It is the recommended mode for **engraving** and **marking**: sharp corners, no burnt spots, an even
shade.

### Where to set it

- For the whole machine: **File › Settings › GRBL Configuration**, *Laser command* setting.
- For a layer: the **Laser command** setting of the right-hand pane, in the *Configure* tab:
  - **Auto (global)** uses the choice of the GRBL Configuration;
  - **M4 dynamic** or **M3 constant** forces it for this layer only.

You can for example engrave in M4 and cut in M3 in the same job.

> ⚠ **GRBL's laser mode ($32) must be enabled.** Without it, in M4, the laser may stay on during rapid
> moves and leave burn marks. Laser Studio Pro checks this setting on connection and warns you if it is
> disabled. To enable it, send `$32=1` in the console, then `$$` to check.

### Grayscale

Dithering imitates shades with all-or-nothing dots. The **Grayscale** algorithm (in the
settings of a canvas image) works differently: each dot is engraved with a **power proportional to
its gray**. The result is softer, but depends a lot on the material: make a test. M4 mode is
recommended.

## Overscan

### The problem

In fill engraving, the head goes back and forth. At each end of a line, it has to **brake, stop and set
off again**. Meanwhile, its speed is not the one requested: the left and right edges of the engraving
come out darker, or form bands.

### The solution

With **overscan**, the head **goes a little past the drawing** on each side, laser off. It then has room
to accelerate before entering the drawing and to brake after leaving it: the whole engraved area is
engraved at constant speed.

```
   laser off      laser on        laser off
  |<---------->|=================|<---------->|
   accelerates    steady speed       brakes
```

### Where to set it

- **File › Settings › GRBL Configuration**: *Enable Overscan*, then the mode (**Fixed distance (mm)**, or
  **Percentage of speed (%)**) and the value.
- *Configure* tab: the **Overscan** box of the right-hand pane, for each fill engraving layer. It only
  applies if overscan is enabled in the GRBL Configuration.

As a percentage, the distance follows the speed of each layer: **distance in mm = speed in mm/min ÷
60 × percentage**. With 2.5%, the default value, 3000 mm/min gives 1.25 mm on each side and 6000 mm/min gives
2.5 mm. Changing the speed of a layer therefore also changes the room taken around the drawing. If the edges stay
dark, increase the percentage.

Overscan has no effect on cutting and marking, which follow outlines.

When it is enabled, the image to engrave is shifted to the right by the overscan distance (the job
offset is added to it), and drawings imported into the vector editor arrive with the same margin on the
left: with an offset of 0, the head starts from the edge of the bed. Without overscan, no margin is
added.

> **Caution**: the head goes outside the drawing. If the engraving starts too close to the left edge of
> the bed, the start would fall outside the machine: Laser Studio Pro then refuses to generate the
> G-code. Move the drawing or reduce the overscan.

## Return-line offset

When the head engraves in both directions, mechanical play and the laser's switch-on delay can shift the
return lines: vertical edges look like saw teeth. The **Return-line offset** setting (GRBL
Configuration) fixes this. The **Generate forward/return test** button engraves a pattern of columns:
choose the column with the straightest edge and enter the matching value.
