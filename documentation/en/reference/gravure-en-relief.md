# Relief engraving

Relief engraving digs into the material more or less deeply depending on the image: a face, a coat of
arms or a landscape stands out of the wood in volume, instead of simply being drawn on the surface.

## The principle

A diode laser has no adjustable depth: at the same speed and power, it removes roughly the same
thickness on each pass. Laser Studio Pro therefore engraves the relief **in layers**, like a 3D
printer in reverse:

- the image, in grayscale, is used as a **depth map**: by default, black is the deepest and white
  stays at the surface;
- these grays are sorted into a number of **layers** that you choose;
- pass 1 engraves everything that must go down by at least one layer, pass 2 everything that must go
  down by at least two layers, and so on. A point in layer 5 is engraved 5 times.

The best starting point is a **depth map**: a gray image made for this purpose, found on model
websites or produced by some 3D programs. An ordinary photo works too, but its shadows and
reflections become hollows and bumps.

## Where to find it

**Tools › Relief engraving** menu. The tool opens as one more step, to the right of **Prepare**,
**Configure** and **Engrave**, in the window header. Its cross closes it; the **Tools** menu opens it
again.

The screen has three parts:

- on the left, the **Source image**;
- in the middle, the **Computed relief**: light = surface, dark = deep. Drag to pan, wheel to zoom;
- on the right, the column of settings, from top to bottom.

To load the image: the **Load an image (or drag and drop)** button, the **Open an image** button in the
middle of the empty preview, or drag the file onto the window. The bar above the preview lets you
rotate the image or remove it.

## The settings

Each setting shows an explanation when you leave the mouse over it. The preview updates on every
change.

### Size

| Setting | What it does |
|---|---|
| **Width (mm)** and **Height (mm)** | The size of the relief on the piece. |
| **Keep aspect ratio** | When ticked, changing one dimension changes the other to keep the image proportions. |
| **Lines per mm (engraving)** | The gap between two engraving lines. Grayed out: it comes from the laser spot size (see [Focus and spot size](../comprendre/focale.md)). |

Just below, the **Job Position on the Bed** frame (**Anchor point**, **X Offset (mm)**, **Y Offset
(mm)**) places the relief on the bed. These are the same settings as for an ordinary job: see
[Origin, homing and framing](../comprendre/origine-et-cadrage.md).

### Image

| Setting | What it does |
|---|---|
| **Stretch contrast automatically** | The darkest points become the deepest, the lightest the surface, and the rest is spread between the two. Useful for a depth map in which no point is really white: without it, the first layer engraves the whole surface. |
| **Black point** and **White point** | Manual setting of the same principle, from 0 (black) to 255 (white): up to the black point, it is the deepest; from the white point on, it is the surface, not engraved. |
| **Ignore the background (leave it untouched)** | Only the subject is engraved; what surrounds it stays at the surface, even if it is dark. The subject is found by its detail: this works even if the background is not plain. |
| **Margin around the subject (mm)** | With the previous box: the distance engraved beyond the edge of the subject. A negative value trims the edge, useful if a dark halo surrounds the subject. |

### Depth

| Setting | What it does |
|---|---|
| **Layers** | The number of depth layers (from 2 to 64). More layers: a finer relief, but a longer job. |
| **Passes per layer** | Each layer is engraved this many times in a row: you dig deeper without adding layers. Beyond a few passes, the material blackens and the laser digs less and less. |
| **Depth per pass (mm)** | The thickness removed by one pass, measured on your material (see below). It is only used to show the **estimated maximum depth**; 0 means "unknown". |
| **Depth curve** | 1: the depth follows the gray of the image. Above 1, only the darkest tones dig; below 1, the mid tones already dig a lot. |
| **Smoothing (mm)** | A slight blur that softens the steps between two layers. 0: none. |
| **Invert (light is deepest)** | For a height map made the other way round, for example that of a mold or a hollow. |
| **Measured depths (mm)** | Optional. The depths measured on the relief test matrix for 1 pass, 2 passes, 3 passes…, separated by spaces (for example `0.05 0.11 0.16 0.20`). With these measurements, layers, passes per layer and curve are derived from the measurements: the relief really follows the millimeters, even if the laser digs less and less. |

Below this frame, a line shows the estimated maximum depth, then the state of the measurements
entered (none, taken into account, or unreadable: at least two increasing numbers are needed).

### Laser

| Setting | What it does |
|---|---|
| **Speed (mm/min)** and **Power (%)** | The same on each pass. Find them with the relief test matrix: the depth of one pass depends on the material. |
| **Line direction** | The engraving direction from one pass to the next. **Direction reversed on each pass** (the suggested choice) spreads the heat and avoids marks. **Always the same direction**, **Alternating 0° / 90° (cross-hatch)** and **Rotating 0° / 45° / 90° / 135°** are also available; the last two take longer to engrave. |

### Cutting

| Setting | What it does |
|---|---|
| **Cut around the relief** | Once all the layers are engraved, cuts an outline around the relief. |
| **Shape** | **Rectangle**, **Circle / ellipse** or **Image silhouette** (the outline of the subject). |
| **Margin (mm)** | The distance between the edge of the relief and the cut. |

The speed, power, passes, kerf compensation, bridges and lead-in arcs of this cut are those of the
**cutting layer**, set in the **Configure** step (see [The Configure step](configurer.md) and
[The kerf](../comprendre/kerf.md)). Without a layer in Cut mode, a message asks you to add one.

### The bottom of the column

A line sums up the job: number of layers used, number of passes and **estimated time** (without
accelerations or the cut). The **Generate the relief G-Code** button computes the passes and shows
them in the **Engrave** step. Sending to the laser then works as for any engraving: see
[The Engrave step](graver.md).

## Finding the speed, power and depth per pass

The test matrix has a mode made for relief: **Tools › Test matrix**, **Relief** mode.

1. Each square of the matrix is a small **staircase**: its first band is engraved once, the second
   twice, and so on up to the number of **Staircase steps**.
2. Engrave the matrix on an offcut of your material.
3. Choose the square whose bottom is clean and whose steps are sharp. In the preview of the
   **Engrave** step, a click on this square copies its speed and power into the relief engraving.
4. Measure the depth of each step (depth gauge or caliper): the first one gives the **Depth per
   pass**, all of them together make the **Measured depths**.

The second stage, **Fine relief (around a setting)**, engraves a tighter grid around the setting
found, with bands wide enough to be measured easily. See also
[The test matrix](parametres.md#the-test-matrix).

## Example: a coat of arms in relief in plywood

1. **Tools › Relief engraving**, then load the depth map of the coat of arms.
2. **Width (mm)**: 80. The height follows.
3. Is the background of the image dark gray? Tick **Stretch contrast automatically**, or **Ignore the
   background (leave it untouched)**.
4. **Layers**: 10; **Passes per layer**: 1.
5. With the relief test matrix, you found 2,000 mm/min at 80 % and 0.08 mm per pass: enter these
   values. The estimated maximum depth is shown: 0.80 mm.
6. Look at the preview: the coat of arms must stand out in light, the hollows in dark. Otherwise, try
   **Invert**.
7. Tick **Cut around the relief**, shape **Image silhouette**, margin 2 mm.
8. Click **Generate the relief G-Code**, check the path in **Engrave**, run a framing, then start.

## Pitfalls and tips

- **Nothing is engraved**: with your settings, no point reaches the first layer. Check **Invert**,
  the **Depth curve** and the **White point**.
- **The whole surface is dug**: your image has no real white. Tick **Stretch contrast
  automatically** or lower the **White point**.
- **The relief is much shallower than expected**: the blackened material stops the laser. Add passes
  carefully, or enter the **Measured depths**, which take this into account.
- **The job is long**: that is normal, each layer is a complete engraving. The estimated time is
  shown before starting; fewer layers or a smaller relief reduce it.
- **Smoke and heat**: many passes in the same place heat up the piece. Air assist helps, and watching
  the machine remains essential (see the [safety rules](../guide/securite.md)).
- **Light, even wood** (lime, maple, birch plywood) gives more regular reliefs than a wood with
  strong grain.
