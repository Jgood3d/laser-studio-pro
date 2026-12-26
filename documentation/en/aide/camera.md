# The camera

A webcam fixed above the bed takes a photo of the sheet lying in the engraver. In the vector editor, this
photo is shown under the drawing, straightened and at the scale of the bed: you place the work exactly on
the piece, even on an offcut of any shape.

Everything is set up once and for all in **File › Settings…**, **Camera** page: choose the webcam,
calibrate its lens, then align it to the bed. Calibration and alignment only need to be redone if the
camera moves or the lens changes.

## Choosing the webcam

The **Device** frame lists the computer's webcams (**Webcam**, with their resolution); **Refresh list**
looks for them again after you plug one in. A webcam connected to a paired **Laser Studio Compagnon**
also appears, as "Compagnon Workshop / Webcam", and is used the same way, wizards included: each image is
a photo taken by the Compagnon at the moment of the request.

The **Status** frame tells where the chosen webcam stands: lens calibrated or not, alignment done or not.
The settings are kept for each webcam.

## Preparing the calibration

The **Prepare the calibration** frame provides what you need to print:

- **Chessboard (lens calibration)**: **Print…** or **PDF…**. Print it at 100% (actual size), without
  "Fit to page", and stick it on a very flat surface (stiff cardboard, board).
- **AprilTags (bed alignment)**: the square markers placed at the corners of the bed. Their number and
  position are set above: **Gap between frame and bed edge**, **Tag size** (40 mm by default),
  **Columns** and **Rows** (2 × 2: one tag per corner), and **Tag height**. The line below confirms how
  many tags fit on your bed.
- **Add the tag template to the vector editor (frames + numbers)**: puts in the editor a numbered frame at
  the exact place of each tag. Mark it with the laser, at low power, on a sheet that will not move any
  more, then stick each printed tag in the frame with the same number.

The **Tag height** is the height of the markers above the bed: 0 if they are printed on a sheet lying flat
on the bed, the thickness of the material if they are engraved or stuck on it. It is used to correct the
parallax of the camera background (see below).

## Calibrating the lens

**Calibrate lens…** opens the **Lens calibration** wizard. It measures the distortion of the lens (the
edges of a webcam image are often bulging), to correct it afterwards.

1. Show the chessboard (9 × 6 inner corners) to the camera, under even lighting, without glare. When green
   corners appear on the image, click **Capture this view**.
2. Do it again, varying the angle and distance: at least 8 views. **Clear views** starts over.
3. **Compute calibration** saves the result and shows the reprojection error, in pixels: the smaller, the
   better.

If the chessboard is not detected, improve the contrast (light, very white paper) or change the angle.
The wizard also offers **Save chessboard image…** if you are missing it.

## Aligning to the bed

**Align to workspace…** (after the lens calibration) opens the **Workspace alignment** wizard. It links
each point of the image to its position in millimetres on the bed, thanks to the tags.

1. The first page takes the tag settings of the Camera page and offers the **Camera resolution** ("Auto":
   the webcam's own). If your tags are not in place yet, **Add AprilTags to the vector editor (to
   engrave)** puts them in the editor, to be engraved directly: either the black cells of the tag
   (**Engrave the tag**, on a light or painted material), or its background and a ring around it
   (**Engrave the tag outline**, the tag then reads as a negative). Engrave them without moving the piece,
   then reopen the wizard: the settings are kept.
2. **Next** goes on to the captures. The gantry may hide tags: take 2 to 3 captures (**Capture for
   alignment**), moving it in between, for example fully left then fully right. Detected tags are outlined
   in green, already collected ones in blue, and the status line says which are missing. **Start the
   captures over** starts again from zero.
3. Under the image, the size of a tag cell in pixels: aim for 6 px or more. Below that, enlarge the tags,
   pick a higher resolution or move the camera closer.
4. **Compute alignment** (at least 3 tags seen) saves the result, with the reprojection error in
   millimetres.

The orientation of the tags does not matter. Printed and stuck tags stay in place: the alignment is not
redone for every piece.

## The camera background in the editor

In the vector editor, the **View** menu, at the top right of the canvas, holds:

- **Camera background**: shows (or removes) the photo of the bed under the grid. The photo is taken when
  you turn it on;
- **Refresh camera image** (**F4**, or the button next to the zoom): takes a new photo, after putting down
  or moving the material, with the thickness and correction already set (no question asked);
- **Camera background settings…**: the thickness of the piece and the offset correction (see below), then
  the background is refreshed. The menu recalls the current settings, for example
  "3 mm · X +0.2 · Y -0.1".

The lens must be calibrated and the camera aligned: otherwise a message reminds you.

On the **Camera** settings page, **Show camera in the editor** does the same as **Refresh camera image**;
**Image opacity** makes the photo more or less transparent, and **Remove image** takes it out of the
editor.

### Material thickness and offset correction

The camera sees the top of a thick piece higher than the tags: the piece looks shifted towards the edges of
the image. **Camera background settings…** asks for the **material thickness**, measured from the bed (0 if
the piece lies flat), and the photo is put back in its real place. The thickness is kept for the next
refreshes; it can also be set on the **Camera** page (**Material thickness**).

If a small offset remains, the same window offers an **offset correction X** and **Y**, in millimetres
(positive: image to the right or upwards). It is remembered for each whole thickness from 1 to 20 mm: the
**Preset** list jumps from one thickness to another and shows those already set. **Estimate the other
thicknesses** fills those still at zero by extending the displayed correction (a first approximation, to
check); **Reset this thickness to zero** clears the displayed one.

To find the correction: mark a small cross with the laser on an offcut, refresh the camera background, and
shift the image until the photographed cross lands on the drawn cross.

## Live camera view

**Job › Live camera view…** opens the image of the chosen camera in a separate window: keep it open during
the engraving, on a second screen if you like, and enlarge it. **Correct distortion** applies the lens
calibration (greyed out as long as the lens is not calibrated). At the bottom, the image size and the
number of frames per second (only a few with a Compagnon camera). The camera is only on while the window
is open; if it stops answering, **Retry** opens it again.

> **Safety**: the live view does not replace supervision. Stay near the machine during the whole
> engraving.
