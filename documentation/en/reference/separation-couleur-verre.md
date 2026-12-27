# Color / glass separation

This tool prepares a color image for a **light box**: a glass plate painted black, engraved with the
laser, with a color-printed film stuck on the back. Lit from behind, the whole gives a bright, colorful
image.

<div class="grid" markdown>

![The black layer engraved on painted glass](../images/result-black-layer.jpg)

![The color layer printed on transparent film](../images/result-color-layer.jpg)

![Both assembled, backlit](../images/result-backlit.jpg)

![The same light box, in daylight](../images/result-ambient.jpg)

</div>

## The principle

The image is split into two **layers** of the same size:

- the **black layer (engraving)** carries the shadows and the details. The laser removes the black paint
  from the glass where the image is light: the light shines through these places;
- the **color layer (print)** carries the colors. It is printed on a transparent film (or tracing
  paper), stuck on the back of the glass, carefully aligned with the engraving.

The black layer is an ordinary image of the **Prepare** canvas: it is set and engraved like any image.
The color layer is exported as a file to print.

## Where to find it

**Tools › Color / glass separation** menu. The tool opens as one more step, in the window header, and
closes with its cross.

The screen has two parts: the column of settings on the left, and four previews on the right:

- **Original**: the loaded image, with a red frame showing the area kept when it is cropped;
- **Engraving file**: the black layer, as the laser will receive it;
- **Print file**: the color layer;
- **Simulation**: the expected result, the engraving and the color stacked in front of a light.

To load the image: the **Load an image (or drag and drop)** button, or drag the file onto the window.

## The "Separation" image on the canvas

As soon as an image is loaded, an image named **Separation** appears on the **Prepare** canvas. It is
the black layer. It automatically receives the glass settings:

- **black background** and **negative** (**Invert colors (negative)** box): on painted glass, the laser
  lightens what it burns;
- **horizontal mirror**: you engrave the back of the glass, so the image must be flipped to read the
  right way round from the front.

Brightness, contrast, gamma, dithering, negative, mirror and resolution are set on this image, in
**Prepare**, as for any photo (see [How to engrave an image](../aide/graver-une-image.md)). The engraving
is then started normally, from the **Engrave** step. The previews of the separation follow these
settings.

## The settings

### Glass plate

| Setting | What it does |
|---|---|
| **Keep the image proportions** | When ticked, the plate keeps the width / height ratio of the image. |
| **Width (mm)** and **Height (mm)** | The size of the plate, and so of the engraved image and the printed image. |
| **Print resolution (DPI)** | The fineness of the color file to print. 300 DPI suits most printers. |
| **Framing** | When the proportions are free: **Crop to fit** cuts off what sticks out, **Stretch** distorts the image to fill the plate. |

Below, the **Engraving resolution** line recalls that of the "Separation" image on the canvas. The plate
dimensions are those of this image: the two layers thus have exactly the same size.

### Image crop

Active when **Keep the image proportions** is unticked and **Framing** is **Crop to fit**. **Crop
zoom**, **Horizontal position** and **Vertical position** choose the part of the image kept (the red
frame of the **Original** preview). **Reset crop** goes back to the whole image.

### Black layer (engraving)

| Setting | What it does |
|---|---|
| **Dot gain (%)** | The burnt dots spread a little on the glass, which lightens the mid tones. Increase this value if the mid tones come out too light after engraving. 0: no correction. |
| **Test the dot gain…** | Prepares a test grid to engrave on your glass to find the right value (see below). |

### Color layer (print)

| Setting | What it does |
|---|---|
| **Medium** | **Transparent film** or **Tracing paper** set in one go the saturation, the lightness and the light diffusion for this medium; **Custom** keeps your values. |
| **Saturation** | The vividness of the printed colors. The glass and the film dull them: they are boosted a little. |
| **Lightness (%)** | Lightens or darkens the color layer. |
| **Print mirrored** | Tick it if the film is stuck with the ink facing outwards (the image is then seen through the film). |

### Backlight simulation

**Light diffusion (mm)** and **Intensity (%)** (**Backlight simulation** frame) only change the **Simulation** preview: they imitate
the light of your light box, so you can judge the result before engraving.

### Export

**Export the print files…** asks for a folder and writes three files into it, named after the image:

- `…_gravure.png`: the black layer, as the laser receives it (for the record);
- `…_couleur.png`: the color layer, at the print resolution;
- `…_couleur.pdf`: the same, at the exact scale, ready to print. It is only created if the plate fits
  on an A4 sheet.

## Setting the dot gain

1. Click **Test the dot gain…**: a test grid appears in the **Engrave** step.
2. Engrave it on your glass, with the usual resolution, speed and power. It has one row per value (0, 5,
   10, 15 and 20, written on the left) and 11 squares, from 0 % (paint intact) to 100 % (glass cleared).
3. Hold the glass in front of a light. Choose the row whose squares go evenly from black to light: the
   middle square (50 %) must look halfway.
4. Enter the value of this row in **Dot gain (%)**.

## Example: a 150 × 100 mm light box

1. Materials: a glass plate painted black on one side, a transparent film for printers (inkjet or laser
   depending on your printer), a frame with LED lighting.
2. **Tools › Color / glass separation**, then load a colorful, high-contrast image.
3. **Width (mm)**: 150. With the proportions kept, the height follows; for a 100 mm plate, untick **Keep
   the image proportions**, choose **Crop to fit** and place the frame.
4. If not done yet, set the **Dot gain (%)** with the test grid.
5. Go to **Prepare**: set the "Separation" image (brightness, contrast, dithering) while watching the
   **Simulation** preview of the separation.
6. Go back to the separation, **Medium**: **Transparent film**, then **Export the print files…**.
7. Print the PDF **at 100 %**, without scaling (the printer's "Fit to page" option must be turned off).
8. Lay the glass paint side up, run a framing, then engrave from **Engrave**.
9. Clean the glass, stick the film on the back, carefully aligned with the engraving, and put everything
   in the light box.

## Pitfalls and tips

- **The engraving reads backwards**: the horizontal mirror of the "Separation" image has been unticked.
  You engrave the back of the glass: it must stay ticked.
- **The film does not line up with the engraving**: the PDF was printed with scaling. Print it again at
  100 % and measure the print with a ruler.
- **The colors are dull** once lit: raise the **Saturation**, or try **Tracing paper**, which diffuses
  the light better.
- **The mid tones are too light**: increase the **Dot gain (%)**.
- **The message "The black layer is still being computed"**: wait a moment before exporting.
- **No PDF**: the plate is larger than an A4 sheet. Print the `…_couleur.png` file at its resolution, at
  100 %, with a program that respects the DPI.
