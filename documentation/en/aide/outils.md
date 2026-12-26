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
- [Stencil Studio](outil-stencil.md): a photo or a drawing becomes a plate to cut out.

### The generators window

They share one window. On the left, the list of tools in two groups: **Templates** (the library) and
**Create** (the generators), each with a line describing it. When the window is narrow (less than 1400
pixels wide, on a laptop screen for example), the list keeps only the icons, to leave room for the
settings: hover over an icon to read the tool's name.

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

Reproduces the selection in several copies, laid out in a grid or nested automatically. Each copy can
get its own text: enter a list of names, one per line, and you get one keychain per name. Without a
list, a text that contains `{n}` is numbered: "No. {n}" gives "No. 1", "No. 2"… (`{n:03}`: 001, 002…).

The **Engrave and cut piece by piece** box makes each copy engraved then cut before moving on to the
next (see *The cutting order* in [How to engrave or cut with a vector image](graver-decouper-vectoriel.md)).

### Auto-nesting

**Auto-nesting** (**Arrange** menu of the editing bar, at the top of the vector editor canvas) places
the pieces as tightly as possible on the sheet, to save material. It takes the real shape of the pieces
into account: a small piece can fit in the hollow of a large one. Set the size of the sheet, the gap
between pieces and the allowed rotations.

### Placement jig

Cuts a sheet with one pocket per object, in its shape and size, with a little play. Put your keychains,
pens or bottle openers in it: they will always be engraved in the same place. The pockets are laid out
like the copies of *Duplicate in series*, so that each engraving lands right on its pocket.

### Text along an object

Choose a text and a shape, then **More › Bend text along the curve** (or F3) makes the text follow the
outline of the shape, a circle for example.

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

### Test matrix

**Tools › Test matrix** engraves a grid of squares, each with a different power and speed. On a scrap of
your material, it shows the right setting at a glance, which you then copy into your material profile.
The test can also be made from an image: a chosen file, or the image selected on the canvas (or the only
one on the canvas), with its settings.

### Camera

**File › Settings › Camera**: a camera above the bed shows the sheet in the vector editor, to place the
drawing exactly on the piece. Two wizards guide the settings: lens calibration (with a printed
chessboard), then alignment with the bed (with engraved markers).

The camera can also be connected to a **Laser Studio Compagnon**: its cameras appear in the list
("Compagnon Workshop / Webcam") and are used like a webcam of the computer, wizards included. Each image
is a photo taken by the Compagnon at the moment of the request.

**Tools › Live camera view…** opens the image of the camera chosen in **File › Settings › Camera**, in a
separate window: you can keep it open during the engraving, put it on a second screen and enlarge it.
**Correct distortion** applies the lens calibration (grayed out as long as the lens is not calibrated).
At the bottom, the image size and the number of frames per second (only a few with a Compagnon camera).
The camera is only on while the window is open.

**Alignment** uses 4 markers (40 mm AprilTags) at the corners of the bed, printed on a sheet or
engraved. Their orientation doesn't matter. The gantry may hide some of them: take 2 or 3 captures,
moving it in between, and the wizard keeps all the markers it has seen. It gives the size of a cell in
pixels (6 px or more for reliable detection). Also enter the **height of the markers**: 0 if they are
printed on a sheet lying flat on the bed, the thickness of the material if they are engraved on it.
Printed markers stay in place: you don't redo the alignment for every piece.

**Camera background**: in the vector editor, the **View** menu, at the top right of the canvas: "Camera
background" shows the camera image under the grid, and "Refresh camera image" captures it again (after
putting down or moving the material). Each time, the software asks for the **thickness of the
material**, measured from the bed: the top of a thick piece is seen higher than the markers and looks
shifted towards the edges of the image, and this correction puts it back in its real place. Enter 0 if
the piece lies flat on the bed.

These two heights can also be set in **File › Settings › Camera**: "Tag height" (shared with the
alignment wizard) and "Material thickness" (remembered, and used when refreshing the camera image).

### Engraving history

**File › Engraving history…** lists each job sent to the engraver, from the most recent to the oldest:
date, outcome (finished, stopped, GRBL error), **real duration**, **estimated duration** and the
**difference** between them, engraved distance, number of lines and machine. The bottom of the window
gives the total engraving time.

**Export (CSV)…** opens the history in a spreadsheet, with also the maximum speed and power, the overall
size and the machine settings. The history stays on the computer (`historique-gravures.jsonl` file in
the data folder); **Clear history** deletes it.

### Macros

A macro sends a few lines of G-code with one click: move the head by 20 mm, go back to the machine
origin, turn on a low-power pointer… Its buttons appear under the job actions (framing, origin, repeat),
next to the jog.

**File › Settings…**, *Macros* page, or the button to the right of the job actions, opens the editor
(**Save** applies the list, **Discard changes** goes back to the saved list):

- **Add**, **Duplicate**, **Delete**, **Up**, **Down**: the list of macros, in the order of the buttons;
- **Name** (the button text) and **Tooltip**;
- **Ask for confirmation before sending**;
- **Machine profiles**: the machines where the macro appears. No box ticked: all machines;
- **G-code**: one command per line. Comments after ";" are removed.

A macro is only sent if the engraver is connected, and never while a job is being sent. If it **turns
the laser on** (M3 or M4 with an S power above 0), it is marked with a ⚠ and a confirmation is always
asked, with **No** as the default.

Macros are saved in the `macros.yaml` file, in Laser Studio Pro's data folder. **Export…** and
**Import…** let you share them. The file can also be read and edited by hand:

```yaml
macros:
  - name: Move +20 X +10 Y
    tooltip: Moves the head, laser off
    gcode: |
      G91
      G0 X20 Y10
      G90
  - name: Pointer 1 %
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

> **Caution**: in G91 (relative moves), remember to go back to G90 at the end of the macro, otherwise the
> next job would start off in the wrong place.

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

On a Compagnon engraver, **Send to laser** opens a follow-up tab for this engraving, named after the
engraver: 2D preview of its G-code with the head and the lines already engraved, progress, and its
**Pause** / **Resume**, **Stop** and **Emergency stop** buttons. The **Engraver** panel is freed at once:
prepare the next job, choose another engraver (from the same Compagnon or another one) and start it;
each engraving has its tab.

An engraver whose tab is open is grayed out in the port list: close its tab (the cross) to choose it
again. Closing the tab of an unfinished engraving asks for confirmation and does not stop it: it carries
on on the Compagnon. The header's **Emergency stop** (F9) stops all running engravings; a tab's one only
stops its own. Likewise, the header's **Pause** / **Resume** applies to all of them, a tab's one to its
own only. An engraver busy with its tab cannot be reconnected to the panel.

**Run queue** (*Job Queue* tab of the bottom panel) sends the whole queue into **a single** engraving
tab, on the panel's engraver (USB or Compagnon): it shows the current job and its place in the queue
("Job 2/5"), its state and its progress. Each job that ends well starts the next one; the first one that
fails (stop, alarm, power cut) stops the queue, and the tab shows where. The engraver stays busy, grayed
out in the port list, until the end of the queue. Once finished, the queue empties; if stopped, it stays
in the *Job Queue* tab.

A USB engraving stopped before the end (stop, alarm, power cut) is resumed from its tab: **Resume from
Engrave** closes the tab, gives the engraver back to the bottom panel with its stopping point, and opens
**Engrave**, where the *Launch* block leads to **Unlock**, **Home**, then **Resume the job** (F8). The
resume then starts in a new engraving tab: its preview shows the whole job with the lines already
engraved, and the engraving history notes "resumed at line N". A resume can only be started once. The
bottom panel must be free (disconnect another engraver first), and after a power cut you must wait for
the port to be reopened.

An **interrupted** Compagnon engraving (emergency stop, power cut, engraver error) is resumed the same
way: **Resume from Engrave** closes the tab, connects the bottom panel to that machine and opens
**Engrave**. A cancelled engraving cannot be resumed. More generally, connecting the panel to a
Compagnon machine whose last engraving was interrupted offers to resume it: same *Launch* block, same
confirmation, same F8. It is the Compagnon that resumes the engraving, and it refuses:

- a resume without new homing if the position was lost: do **Home**, then resume. Only a machine whose
  settings say it has no homing ($22=0) resumes without it, with the usual warning; when in doubt
  (unreadable settings), homing is required;
- a second resume of the same engraving, even if two computers click at the same time.

Only the machine's last engraving is offered: if another one followed, the piece has probably changed;
older ones stay in the history of the **Compagnon** tab. A Compagnon too old to make these checks is
flagged: Laser Studio then requires homing itself, and invites you to update the Compagnon package.

Engravings already running on the Compagnons when Laser Studio starts (started before closing it, or from
another computer) each reopen their tab, with their G-code downloaded from the Compagnon and what is
already engraved. Likewise, connecting the **Engraver** panel to an engraver that is engraving opens the
tab of its engraving and frees the panel.

A USB engraver also has its follow-up tab: the **Engraver** panel hands it the serial link that is
already open (without reopening it, so homing is kept) and is freed for another engraver. This computer
sends the lines itself: the tab doesn't close until the engraving is finished or stopped, and quitting
Laser Studio stops it. When you close the tab, the engraver comes back to the panel, still connected;
after a stop, the panel's **Resume** restarts from where the engraving stopped.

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

---

*The previous version of Stencil Studio (menu **Tools › Stencil Studio**), the workshop for stencils and light effects, has its own separate documentation.*
