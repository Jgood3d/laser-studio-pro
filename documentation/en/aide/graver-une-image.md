# How to engrave an image

A photo, a drawing or a logo is engraved from the **Prepare** tab, the editor: you import the image
into the canvas, adjust it, and Laser Studio Pro turns it into engraved dots, line after line. It can sit
next to text, shapes and a cut on the same piece (see
[How to engrave or cut with a vector image](graver-decouper-vectoriel.md)).

## In short

1. Click **Import** in the *Prepare* tab, or drag and drop the file onto the window (PNG, JPEG, BMP,
   WebP or TIFF). The image becomes a canvas object; when selected, it shows its **settings** in the
   properties panel and its **buttons** at the top of the canvas.
2. Give it the **size** you want, like any object (handles, or width and height in the properties).
3. Choose the **image preset** (light background or black background) and the image's **layer**.
4. Adjust **brightness, contrast, gamma and sharpness** while watching the preview.
5. Choose the **dithering algorithm**.
6. **Generate the G-code** and check it in *Engrave*.

## Size and position

The image is moved, rotated and resized on the canvas like any object in the editor; its size and
position can be read in the properties panel.

The **job position on the bed** (origin anchor, X offset and Y offset) is set in the *Engrave* tab, where
you see the job on the bed drawn in dotted lines. The **Optimize Path** box is next to it, in the
**Generation** frame: it changes the order of the paths in the generated G-Code, not the display.

On import, the image is inserted at its original size, or shrunk if it goes past the work area. The
editing bar, at the top of the canvas, also lets you **rotate** it by 90°, **flip** it (horizontal or
vertical mirror) and **delete** it.

**Crop the image** (same bar) opens the whole image: draw the frame to keep, move it by dragging inside
it, resize it by its corners and edges. The frame size is shown in pixels and millimeters while you
adjust it. The image keeps its place and scale: only what is outside the frame disappears. The frame can
still be changed: reopen the crop to widen it, or click **Whole image** to go back to the full image
(and to the **Free** format).

The **Format** list locks the proportions of the frame:

| Format | Frame |
|---|---|
| **Free** | No constraint (default). |
| **Image proportions** | The width / height ratio of the image. |
| **Square 1:1**, **5:4**, **4:3**, **3:2** (4 × 6 in photo), **16:9** | The ratio shown. |
| **Custom…** | Two numbers to type, for example 7 and 5 for 7:5. |

Choosing a format places the largest possible frame at once, centered on the image. The format stays
locked when you draw, move or resize the frame: it never goes outside the image and never gets
distorted. When you drag a corner or an edge, the opposite corner or edge stays in place; the frame
stops at the edge of the image and keeps its format. **Rotate the format** switches between landscape
and portrait (4:3 becomes 3:4, 16:9 becomes 9:16).

## The image preset

The laser doesn't engrave the same way on every surface. The **Image preset** list of the image panel
sets the background, negative, tones, sharpness and dithering in one go; **+** saves your settings as
your own preset, **−** deletes one. An image you have never touched gets the preset suggested by the
project's **material** (**Material** list of *Prepare*); an image you have adjusted keeps its settings.

- **Light background** (wood, cardboard, leather): the laser **darkens** what it burns. The dark areas
  of the image are engraved.
- **Black background** (anodized aluminium, painted glass, slate, black acrylic): the laser
  **lightens** what it burns. The image is inverted automatically so that the result looks like the
  photo.

Choosing the preset ticks or unticks the **Invert colors (negative)** box for you, which you can also set
by hand.

## The engraving layer

The image is engraved with the **power** and **speed** of a layer in *Fill engraving* mode: the image's
layer, chosen in the properties panel as for any object. If several images overlap, the common area is
engraved twice. The layer's settings are changed in the *Configure* tab. See
[Understanding layers and materials](calques-et-materiaux.md).

## The image settings

| Setting    | Effect |
|------------|--------|
| Brightness | Lightens or darkens the whole image |
| Contrast   | Pushes lights and darks apart: the image becomes crisper |
| Gamma      | Lightens or darkens the mid-tones, without touching black and white |
| Sharpness  | Enhances outlines: faces, small details and text stand out better. Above 60, halos may appear |
| Apply a filter | **Comic effect**: darkens the edges of lines for a comic book look. A window opens with two sliders, and the preview follows them live: **Mask radius** (in mm on the piece: small radius, thin lines; large radius, thick lines and black areas) and **Percent black** (higher means more black around the lines). **OK** keeps the effect, **Cancel** brings back the previous image. Choosing "Comic effect" again lets you adjust it, "None" removes it |

Each setting can be undone with **Ctrl+Z** and redone with **Ctrl+Y**. **Reset** (canvas bar) puts the
settings back to zero, keeping the crop and the resolution. The **Show Original** button shows the
canvas images without settings or dithering; a second click goes back to the dithered rendering. It is
only a preview: the engraving does not depend on it.

## Engraving an image that is already dithered (Image-R, GIMP…)

If your image has already been dithered by another program (in black and white), open it then tick
**Already dithered image (engrave as is)**, under the list of algorithms. Each dot is then engraved
exactly as in your file: no tone adjustment, sharpness or new dithering (those fields are grayed out).

- **Resolution**: when turned on, it matches the image's pixels (1 pixel = 1 engraving line). A PNG that
  contains its DPI (254 DPI give 10 lines/mm) arrives at the right size. When turned off, the previous
  resolution mode comes back.
- **Resizing**: without smoothing (nearest neighbor), so as not to blur the dots; the size in mm can
  still be changed.
- **Negative and mirrors**: always available.
- If the image is not black and white (a gray photo, for example), the status bar warns you: it would
  simply be thresholded, without dithering.

## Dithering

A laser cannot do gray: at each point, it either engraves or doesn't. **Dithering** imitates shades by
varying the density of the engraved dots, like in a printed newspaper.

| Algorithm | Result |
|------------|-------|
| Floyd-Steinberg | The most common, good for photos |
| Jarvis, Judice & Ninke, Stucki | Finer, softer grain, very good for portraits |
| Atkinson | Strong contrast, crisp lights and darks |
| Sierra, Sierra Lite, Burkes | Variants close to Floyd-Steinberg; Sierra Lite is the fastest |
| Bayer 2x2, 4x4, 8x8 | Regular patterned screen, graphic or retro effect |
| Simple threshold (binary) | Black or white, no shades: ideal for a logo or text |
| Grayscale | No dots: the laser power varies with the gray (see [the engraving modes](modes-de-gravure.md)) |

Not sure? The **Dithering Algorithm** button (bar at the top of the canvas) shows a thumbnail of your
image for each algorithm, with your current settings. Click the one you like.

## Resolution

The resolution is the number of **lines per millimeter** engraved. Two ways to set it:

- **Lines / mm**: you enter the value.
- **Laser Focal (spot)**: the value is computed from the size of your laser's point (**Configure laser
  focal >** button).

An indicator says whether the gap between lines is right: *too fine* (the lines overlap and the
material burns), *recommended range*, or *coarse* (you see stripes). In general, 5 to 10 lines/mm suit a
diode laser.

> **Tip**: before an important engraving, make a test on a scrap of the same material with **Tools ›
> Test matrix**, which can engrave an area of your image with several powers and speeds.
