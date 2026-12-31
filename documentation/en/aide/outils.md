# The tools

Laser Studio Pro brings together tools to let your creativity run free: you choose a few settings, the
tool draws the piece and sends it to the vector editor, with the cutting and engraving already sorted
onto their layers. You can then retouch it like any drawing.

Most tools are in the **Tools** menu. The layout tools open from the vector editor.

## Creating a piece

The design library and the generators each have their own page:

- [Design library](outil-bibliotheque.md): ready-to-engrave models;
- [Box](outil-boite.md): custom finger-joint box;
- [Puzzle](outil-puzzle.md): to cut out, over a photo;
- [Christmas ornament](outil-boule-de-noel.md): bauble with a name and patterns;
- [Keychain](outil-porte-cles.md): name or image, in series;
- [Coaster](outil-dessous-de-verre.md): round or square, text or image;
- [Garland / Name](outil-guirlande.md): letters to hang or stand;
- [Stencil Studio](outil-stencil.md): a photo or a drawing becomes a plate to cut out;
- [QR code](outil-code-qr.md): link, text or Wi-Fi to engrave.

### The generators window

They share one window. On the left, the list of tools in two groups: **Templates** (the library) and
**Create** (the generators), each with a line describing it. When the window is narrow (less than 1400
pixels wide, on a laptop screen for example), the list keeps only the icons, to leave room for the
settings: hover over an icon to read the tool's name.

The small arrow **«** at the top of the list, or **Ctrl+B**, folds it to give the full width to the tool; the
arrow **»** (or Ctrl+B) opens it again. This choice is kept for the next openings. With the list folded,
**Ctrl+Page Down** and **Ctrl+Page Up** go from one tool to another.

At the top, the name and description of the tool shown; on the right, the **?** button (or F1) opens its
help page in the browser, and the full screen button (or F11) enlarges the window. In the middle, the
tool's settings and preview. At the bottom, the same buttons for every tool:

- **Reset**, on the left, puts the settings of the tool shown back to their starting values (its tooltip
  says what stays); it is grayed out for the library, which has no settings;
- in the middle, the state of the preview ("Preview up to date", "Computing the preview…") or, in red,
  what prevents the piece from being made: **Import** then stays grayed out until it is fixed;
- **Cancel** and **Import**, on the right. **Import** adds the piece (or the model) shown; it sometimes
  says what it will do ("Place 10 keychains").

The **Tools** menu opens the window on the chosen tool; the **Generators** button, at the start of the
vector editor's editing bar, on the last one used. With the keyboard, the arrows change tool in the
list, **Ctrl+Page Down** and **Ctrl+Page Up** go to the next or previous tool wherever you are, and Tab
goes from the list to the settings, then to the buttons at the bottom.

Nothing you set is lost: each tool's settings are kept even if you close the window with **Cancel**,
Esc or the cross, and from one launch of Laser Studio Pro to the next. The window reopens on the last
tool shown, at the size and place where you left it (on a connected screen if its own is no longer
connected). The cut layer and the engraving layer chosen in one tool are used by the others; failing
that, each tool suggests the first layer of the right mode.

## Layout

These tools act on the objects of the vector editor: editing bar at the top of the canvas (and its
**More** menu), or the **F3** search.

### Duplicate in series

Reproduces the selection in several copies, in a grid or nested automatically, each with its own text
(list of names, CSV file, number): see [Engraving a series](serie-et-csv.md).

### Auto-nesting

**Auto-nesting** (**Arrange** menu of the editing bar, at the top of the vector editor canvas) places
the pieces as tightly as possible on the sheet, to save material. It takes the real shape of the pieces
into account: a small piece can fit in the hollow of a large one. The outlines inside a piece (holes,
engraved details) stay with it and rotate with it. The pieces are placed from the largest to the
smallest, bottom left first; **Ctrl+Z** undoes the operation.

The settings of the window:

- **Parts to place**: **The selection** or **All objects** (of the active layers);
- **Sheet width**, **Sheet height** and its **bottom-left corner** (X, Y): the sheet to fill, which can be
  only part of the bed;
- **Spacing between parts** (2 mm at first) and **Margin at the sheet edge** (3 mm);
- **Allowed rotations**: none, 0° and 90°, quarter turns, or every 45° (more chances of fitting the
  pieces, but slower);
- **Grid precision**: fast (2 mm), normal (1 mm) or precise (0.5 mm, slower); finer, it packs the pieces
  more tightly;
- **Fit small parts into the voids of letters (O, D, A…)**: the hollow of a cut piece receives the
  smaller pieces that fit in it, before the sheet. Only cutting outlines count; **Minimum void** leaves a
  hollow that is too narrow free (the hanging hole of a keychain);
- **Touching parts: place them edge to edge (shared edges)**: after packing, each piece is pushed against
  its neighbors; two pieces with straight edges then share an edge, cut only once if **Cut shared edges
  only once** is ticked (*File › Settings › GRBL Configuration*). **Gap between touching parts**: 0 mm
  without kerf compensation, otherwise the kerf width, so that each piece keeps its dimensions.

### Placement jig

Cuts a plate with one pocket per object, to engrave ready-made objects always in the same place: see
[Placement jig](gabarit.md).

### Text along an object

Choose a text and a shape, then **Paths and text › Bend text along the curve** (or F3): the text follows
the outline of the shape. Text on a circle and medal text: see
[Text along an outline](texte-sur-un-contour.md).

## Preparing images

### Image vectorization

The **Image Vectorization** tab turns an image (logo, line drawing) into a vector drawing, in black and
white or in color, then sends it to the editor. See [Vector images](images-vectorielles.md) and
[Image vectorization](../reference/vectorisation.md).

### Comparing dithering algorithms

In the bar of a canvas image, this button shows a thumbnail of your image for each dithering algorithm,
with your current settings. Click the thumbnail you like to choose that algorithm.

### Color / glass separation

The **Color / glass separation** tab prepares a color image on glass: the dark part is engraved on the
glass, the color is printed on a transparent film stuck on the back. The part to engrave arrives on the
*Prepare* canvas as an image, with the glass settings (black background, negative, mirror), which can be
changed like those of any image. A simulation shows the backlit result, and a test grid helps to set the
dot gain. See [Color / glass separation](outil-separation.md).

## Setting up the machine

### Focusing laser

**Tools › Turn on laser for focusing** turns on the laser at low power (3 % by default), where the head is, so
that you can adjust its height until the dot is as small as possible. A second click turns it off. It also turns
off by itself after 30 seconds, before any move requested in the application, and when you disconnect or close the
application.

The power is set in **File › Settings… › GRBL Configuration**, **Focusing power**, and cannot exceed 5 %.

!!! danger "A laser is still dangerous at a few %"
    It can permanently injure the eyes, directly or by reflection, and a still dot can burn or ignite the
    material. Wear goggles suited to your laser, stay near the machine and choose the lowest power that is enough.
    If the computer freezes or the cable comes unplugged, the application can no longer turn off the laser: cut
    the power of the engraver.

### Test matrix

**Tools › Test matrix** engraves a grid of squares, each with a different power and speed. On a scrap of
your material, it shows the right setting at a glance, which you then copy into your material profile.
The test can also be made from an image: a chosen file, or the image selected on the canvas (or the only
one on the canvas), with its settings.

**More tests online (MGL)…** opens the [Kpc29Laser multi-generator](https://kpc29laser.fr/MGL/MGL.html) in the
browser, an independent website: cutting, kerf, depth, placement grid. Choose **LaserGRBL**, download the `.nc`
file, then open it with **File › Import Existing G-Code**. Its powers go from 0 to 1000: they are only right if
the S-Max of your machine (`$30`) is 1000. Check the preview before starting.

**More tests online (MGL) – beta version…** opens the [next version of the same website](https://kpc29laser.fr/beta/mgl/index.html), still being
tested: errors are possible. Choose **Laser Studio Pro** as the software there; the `.nc` file opens the same way,
with the same precaution for the S-Max.

### Camera

A webcam above the bed shows the sheet under the drawing of the vector editor, to place the work exactly
on the piece: see [The camera](camera.md).

### Engraving history

**File › Engraving history…** lists each job sent to the engraver, from the most recent to the oldest:
date, outcome (finished, stopped, GRBL error), **real duration**, **estimated duration** and the
**difference** between them, engraved distance, number of lines and machine. The bottom of the window
gives the total engraving time.

**Export (CSV)…** opens the history in a spreadsheet, with also the maximum speed and power, the overall
size and the machine settings. The history stays on the computer (`historique-gravures.jsonl` file in
the data folder); **Clear history** deletes it.

### Macros

A macro sends a few lines of G-code with one click, from the **Jobs** frame of the engraver panel:
see [Macros](macros.md).

## Laser Studio Compagnon { #laser-studio-compagnon }

The Compagnon is a small computer (a Raspberry Pi, for example) connected to the engraver over USB: it
receives engravings over the network and runs them itself, even when this computer is off. It is
installed separately (`laser-studio-compagnon` package).

The **Laser Studio Compagnon** page of **File › Settings** pairs it with Laser Studio, once and for all:

1. The Compagnons found on the local network are listed; click yours, or enter its address (for example
   `192.168.1.20`, or `atelier.local:8443`) then **Check the certificate**.
2. On the Compagnon, run `sudo laser-compagnon pair`. It shows a 6-digit code and the **fingerprint** of
   its certificate: check that it is the same as in Laser Studio. If it differs, don't pair: another
   device may be answering in its place.
3. Enter the code (valid for 5 minutes), then **Pair**.

The Compagnon joins the list of paired Compagnons; **Forget** removes it. **Restart…** and **Shut down…**
restart or shut down the computer of the Compagnon chosen in the list, after confirmation: for that, it
must have been paired with an administrator code (`sudo laser-compagnon pair --admin`), and no engraving
must be running. A Compagnon that has been shut down is switched back on where it stands. Laser Studio
checks its certificate at each connection: if it changes, the connection is refused. If it changes
address on the network, it is found again without new pairing.

### Engraving with the Compagnon

Once paired, each engraver connected to the Compagnon appears in the port list of the **Engraver**
panel, as "Compagnon Workshop / Phecda". A Compagnon switched on after Laser Studio, or an engraver just
plugged into it, appears there within 30 seconds, or right away with the refresh button next to the
list. **Connect** links to it like a USB engraver: live position, moves, homing, unlocking, work
origin, framing, pause, resume and emergency stop work as usual.

**Send to laser** sends the G-code to the Compagnon (with the thumbnail of the 2D preview and the
estimated duration), which engraves it itself: the progress shows in Laser Studio, but you can close the
application or switch this computer off, and the engraving carries on. When you reconnect to the
engraver while it is engraving (from this computer or another), Laser Studio finds the engraving again:
its G-code shows in the 2D preview, with what is already engraved, then the progress continues as if it
had been started from here (pause, stop, end of engraving).

### Several engravers in parallel

Each engraving has its own tab, and the **Engraver** panel is freed at once to start the next one on
another engraver: see [Several engravers in parallel](graveuses-en-parallele.md).

### The Compagnon tab

The **Compagnon** tab of the bottom panel shows what is on a Compagnon (chosen at the top; **Refresh**
reads its list again):

- the **files** it keeps, with their preview (the thumbnail of the 2D preview, sent with the file),
  their date, their dimensions (read from the G-code), their number of lines and their estimated
  duration. Choose a file and a machine, then **Engrave**: after confirmation (piece in place, nobody
  near the laser), the Compagnon engraves it directly, without going through the preparation again.
  **Rename…** (or a double-click on the file) changes its name, **Delete** removes it from the
  Compagnon;
- **Send the current G-code** drops the console's G-code there **without engraving it**: it joins the
  list, with the estimated duration and a thumbnail of the 2D preview, to be engraved later (from this
  tab, or another computer). Laser Studio asks for its name, and first warns you if the G-code dates from
  before a settings change;
- the **history** of its engravings: date, machine and outcome (finished, cancelled, interrupted). For an
  interrupted engraving (emergency stop, power cut), **Resume the engraving** restarts where it stopped;
  if the position was lost, home the machine first (otherwise the Compagnon refuses). An engraving can
  only be resumed once.

### Console, GRBL settings and macros

The **console** of the **Engraver** panel and the **macros** also go through the Compagnon: each line is
sent to the engraver, and its answer shows in the console. `$H` starts homing like the button. Reading
the settings (`$$`) shows the engraver's GRBL settings, and a line such as `$110=3000` changes them (they
are read again at once).

The console, macros and writing settings require a computer paired as **administrator** (code given by
`sudo laser-compagnon pair --admin`); otherwise, the console says so. Moves, framing (rectangle or close
around the pieces), homing and engravings stay allowed for all paired computers. During an engraving,
the console is refused: stopping goes through **Pause** or **Emergency stop**.

If the engraver is **paused** on connection ("Hold" state), the console says so: click **Resume** (green
button, F8). Its settings are read afterwards (while paused, GRBL refuses to give them).
