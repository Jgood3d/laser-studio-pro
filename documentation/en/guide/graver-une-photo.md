# 6. How to engrave a photo

**Example: "I've never engraved anything, and I want to engrave a photo of my dog on a 10 × 10 cm
wooden board."**

## Step 1 — Choose a good photo

A **high-contrast** photo, with a sharp subject and a simple background, gives the best results. Avoid
dark or blurry photos: engraving cannot rescue a bad photo.

## Step 2 — Load the photo

1. Open the **Prepare** step (at the top of the window). First choose your material in the **Material**
   list, at the top right of the canvas: the photo will get the matching image preset right away
   (step 4).
2. On the empty canvas, click **Import a file** (or the big **Import SVG / DXF / image** button, above
   the canvas), or simply drag the file into the window. PNG, JPEG, BMP, WebP and TIFF are accepted.

![The empty Prepare canvas: import a file, draw, or start from a model](images/17-accueil-du-canevas.png)

The photo becomes a canvas object. When selected, it shows its settings in the properties panel, on
the right, and its buttons in the bar above the canvas (crop, rotate, flip, delete…).

![The photo on the canvas: the dithered preview, its settings on the right](images/14-photo-reglages.png)

## Step 3 — Set the size

In the **properties panel**, on the right, under the image settings, enter the **Width** you want in
millimeters (here 100), or drag the photo's handles. Keep the small chain to the right of the **Width**
and **Height** fields closed (**Keep aspect ratio**): the height follows, and the photo is not
distorted.

> **Start small.** A 30 cm photo takes several hours; a 10 cm one, about half an hour. The estimated
> time shows at the bottom right of the window as soon as the G-Code is computed; the **Estimate**
> button (the stopwatch, at the top of the window) also gives it, without computing everything.

## Step 4 — Choose the image preset

In the photo's settings, the **Image preset** list offers starting settings for each material. If you
chose the material before importing the photo, it already has its preset; otherwise, choose:

- **Light wood**, **Leather** or **Cork**: the laser darkens what it burns;
- **Slate**, **Anodized aluminium**, **Glass painted black**…: the laser lightens, and the software
  inverts the photo (**Invert colors (negative)**) so that the result looks like it.

## Step 5 — Adjust the image

Adjust **Brightness**, **Contrast** and **Gamma** while watching the photo on the canvas; a little
**Sharpness** (20 to 40) brings out details, the eyes of a portrait for example. Each change can be
undone with **Ctrl+Z**.

On wood, a preview slightly **lighter** than what you want is often right: wood darkens when engraved.

## Step 6 — Choose the dithering

A laser cannot do gray: at each point, it either engraves or not. **Dithering** imitates shades through
the density of the dots, like a photo in a newspaper.

- **Floyd-Steinberg**: the right choice for a first photo.
- **Jarvis, Judice & Ninke** or **Stucki**: a finer grain, very good for portraits.
- **Seuil Simple (Binaire)** (simple threshold): black or white, no shades, for a logo or text.

The dithering is chosen in the **Algorithm** list, in the photo's settings. Not sure? The **Dithering
Algorithm** button, in the bar above the canvas when the photo is selected, shows your photo with each
dithering: click the one you like.

## Step 7 — Check the layer

The photo is engraved with the settings of its layer (in *Fill engraving* mode, **Engraving** by
default), chosen in the properties panel. In the **Configure** step, check that the right **material**
is selected, with the power found in chapter 5.

## Step 8 — Check in Engrave

Open the **Engrave** step: the G-Code is computed by itself, with no button to click, and recomputed
after each change. You see what the laser will do, in the colors of the chosen material, the position
on the bed, the number of lines and the **estimated time**. A large photo takes longer to compute: the
computation still starts by itself, and **Cancel** stops it if needed.

![The Engrave step: the job on the bed, its position and its statistics](images/15-photo-apercu-2d.png)

The **Simulate** button (▶, to the right of the preview) replays the laser's path in about fifteen
seconds.

## Step 9 — Place, frame, engrave

At the top right of **Engrave**, the **Launch** block has a single big button whose text tells you what
is left to do: **Connect**, **Home** (homing), **Frame**, then **Start**. Follow it:

1. Put the board on the bed and **focus** (§ 3.5).
2. Click **Frame** (or F6): the head goes around the photo. Adjust the board if needed, and frame again.
3. Put on your **glasses** and start the extraction.
4. Click **Start** (or **Ctrl+Enter**). A single window sums up safety and anything that may be wrong;
   read it, then confirm.

![Before each engraving, a single confirmation window](images/12-confirmation-avant-gravure.png)

5. A 5-second **countdown**, with a soft beep each second, gives you time to put on your glasses.
   **Cancel** (or Esc) stops everything.

![The countdown: time to put on your protective glasses](images/12b-compte-a-rebours.png)

6. The engraving opens in its own tab, next to **Engrave**. **Stay next to the machine** for the whole
   engraving: in the tab, the red trace shows what is already engraved, with the progress in percent.

Once the engraving is finished, wait a few seconds for the smoke to settle before opening the lid; clean
the surface with a slightly damp cloth to remove the soot.
