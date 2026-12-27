# Color / glass separation

[‹ Back to the tools](outils.md)

**Tools › Color / glass separation** prepares a colour image for a **light box**: a glass plate painted
black, laser-engraved, with a colour-printed film glued to the back. The image is split into two layers of
the same size:

- the **black layer (engraving)**, the shadows and details: the laser removes the paint where the image is
  light;
- the **color layer (print)**, the colours, to print on transparent film or tracing paper.

The tool opens as one more step of the header, and closes with its cross. F1 opens this page.

## The screen { #lécran }

On the left, the settings, sorted into sections that fold with a click on their title. Values you adjust by
eye have a slider next to their field; choices (framing, medium) are made with buttons. On the right, four
previews, chosen with the buttons at the top of the area:

- **Original**: the loaded image, with a red frame around the kept area when it is cropped;
- **Engraving**: the black layer, as the laser will receive it;
- **Print**: the colour layer;
- **Simulation**: the expected result, in front of a light.

The preview zooms (buttons, mouse wheel, Ctrl++ / Ctrl+-, double-click to see everything). The line below
gives the size of the plate and of the two files. At the bottom, **Reset** puts all the settings back to
their default values, the status shows **Computing…** during a computation, and **Export the print files…**
always stays visible. The window doesn't freeze during computations.

The settings are kept from one time to the next (not in the project).

## Loading an image { #charger-une-image }

**Choose…**, or drag a photo onto the tab. The plate takes its proportions, and an image named
**Separation** appears on the **Prepare** canvas: it is the black layer, with the glass settings (black
background, negative, horizontal mirror, because you engrave the back of the glass).

Brightness, contrast, gamma, dithering and resolution are set on this image, in **Prepare**, as for any
photo (see [How to engrave an image](graver-une-image.md)). The previews follow. The engraving is started
from **Engrave**.

## The settings { #les-réglages }

**Glass plate**: **Keep the image proportions**, **Width (mm)**, **Height (mm)** and, when the proportions
are free, the **Framing**: **Crop to fit** cuts off what sticks out, **Stretch** distorts the image. If the
plate does not fit on an A4 sheet, an alert warns that the PDF will not be created, with the **Fit to A4**
button.

**Crop**: active when the proportions are free and the framing is on **Crop to fit**. **Zoom (%)** and the
position choose the kept part.

**Black layer (engraving)**: **Dot gain (%)** compensates for burned dots that spread and lighten the
midtones (0: no correction).

**Color layer (print)**: the **Medium** (**Transparent film**, **Tracing paper**) sets the saturation, the
lightness and the diffusion in one go; it switches to **Custom** as soon as you move one of these settings.
**Saturation (%)**, **Lightness (%)**, **Print resolution (DPI)** (300 suits most printers) and **Print
mirrored** (film glued with the ink facing outwards).

**Backlight simulation**: **Light diffusion (mm)** and **Intensity (%)** only change the **Simulation**
preview.

## Setting the dot gain { #régler-lengraissement-du-point }

1. **Test the dot gain…** prepares a test grid in **Engrave**. If a G-Code is already shown there, the tool
   asks before replacing it.
2. Engrave it on your glass with your usual settings. It has one row per value (0, 5, 10, 15 and 20,
   written on the left) and 11 cells, from 0 % to 100 %.
3. In front of a light, choose the row whose cells go evenly from black to light (the 50 % cell halfway).
4. Enter its value in **Dot gain (%)**.

## Exporting { #exporter }

**Export the print files…** asks for a folder and writes into it, named after the image: `…_gravure.png`
(the black layer), `…_couleur.png` (the colour layer at the print resolution) and `…_couleur.pdf` (the same
at exact scale, if the plate fits on an A4 sheet). If files from a previous export are already in the
folder, the tool asks before replacing them.

Print the PDF **at 100 %**, without scaling, then glue the film to the back of the glass, well aligned with
the engraving.

## Pitfalls { #pièges }

- **The engraving reads backwards**: the horizontal mirror of the "Separation" image has been unticked; it
  must stay ticked.
- **The film doesn't line up with the engraving**: the PDF was printed with scaling. Reprint at 100 %.
- **Dull colours** once lit: raise the **Saturation**, or try **Tracing paper**.
- **Midtones too light**: increase the **Dot gain (%)**.
