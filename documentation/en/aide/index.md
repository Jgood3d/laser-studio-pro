# Laser Studio Pro

Laser Studio Pro is more than engraving software: it is a real **creative studio**. You prepare your
images, draw or import your shapes, create objects ready to cut (boxes, puzzles, Christmas ornaments,
keychains…), then drive your laser engraver all the way to the finished piece.

From the application, this help opens in your browser with the **F1** key or from the
**Help › Documentation** menu.

At first start, the **First steps** window offers four steps: choose your machine from the catalog,
connect, home the machine and try a framing. Each step gets a tick when it is done. The window comes
back as long as "Show at startup" stays ticked, and also opens from **Help › First steps**.

To ask a question, share your engravings or support the project, **Help › About and support** gathers
the support e-mail address, the QR code of the WhatsApp community (to scan with your phone, or its link
to click from the computer) and the ko-fi page.

## ⚠ Safety warning

> **A laser engraver is a dangerous machine that must never run unattended.**
>
> - Stay next to the machine for the whole job: a flame can appear within seconds. Keep a fire
>   extinguisher at hand.
> - Wear protective glasses suited to your laser's wavelength, and make the people around you wear
>   them too.
> - Ventilate or extract the fumes. Never engrave PVC or vinyl: they give off toxic, corrosive gases.
> - Check the path in the *Engrave* tab before starting a job.
>
> The user alone is responsible for the files sent to their machine.

## Contents

**Getting started**

- [Interface tour](../interface.md): what you see on the screen
- [Getting started](../guide/index.md): safety, first start, setting up the engraver, first projects step
  by step
- [Glossary](../glossaire.md): the words of the laser and of the software

**Preparing a job**

- [How to engrave an image](graver-une-image.md): photo, drawing
- [How to engrave or cut with a vector image](graver-decouper-vectoriel.md): the vector editor and all
  its commands
- [Vector images](images-vectorielles.md): what is a vector?
- [The tools](outils.md): library, generators, series, nesting…

**Setting up and engraving**

- [Understanding layers and materials](calques-et-materiaux.md)
- [Understanding the different engraving modes](modes-de-gravure.md): constant or variable power, overscan
- [The Configure step](../reference/configurer.md), [The Engrave step](../reference/graver.md) and
  [Settings](../reference/parametres.md)
- [The camera](camera.md), [Macros](macros.md) and [Engravers in parallel](graveuses-en-parallele.md)

**When something goes wrong**

- [Diagnostic log](journal-de-diagnostic.md), [GRBL errors and alarms](../materiel/erreurs-grbl.md) and
  [Frequently asked questions](../faq.md)

## First steps

1. **Connect the engraver**: plug in the USB cable, switch the engraver on, then click **Connect** in
   the *Engrave* step; then do the **Home** (homing, the return of the head to its starting point) if
   your machine has limit switches.
2. **Put your work on the bed**, in the *Prepare* step: import a photo, an SVG or DXF drawing, start from
   a design, or draw directly.
3. **Tell the laser what to do**: each element is on a layer (engraving, marking, cutting), whose speed
   and power the *Configure* step sets according to your material.
4. **Check the preview** in the *Engrave* step: the G-code (the instructions sent to the engraver) is
   computed automatically.
5. **Frame** (**F6**) to see where the laser will go, then **start** the job, and stay close by.

If the USB cable is unplugged, the badge changes to "Engraver disconnected": plug it back in, reconnect
and home again. If the engraver is switched off while the cable stays plugged in, it shows "Not
responding" and the commands are grayed out; everything comes back as soon as the engraver is switched
on again, but homing must be done again, since the position is no longer reliable.

Next to the port, choose the **speed** of the link, in baud: 115,200 suits most engravers, others ask
for 250,000 or an older value (9,600 to 57,600). Pick it from the list or type another one; the last one
that worked is remembered.

On connection, the software waits up to 10 seconds for the engraver to answer, without restarting it. If
it doesn't answer, check the port, the speed, and that no other software (LightBurn, LaserGRBL…) is using
that port.

If something goes wrong, **Help › Diagnostic log…** shows your installation, the software's startup and
the connection attempts to the engraver: click **Copy** and paste the text into your message to the
support. It contains neither your drawings nor your files.

The following sections explain the ideas used by the application.

## The three ways of working with a laser

Every laser job relies on three operations.

**Engraving**: the laser sweeps an area, line after line, and darkens or digs into the material. That is
how you reproduce a photo, a solid logo or a filled text.

**Cutting**: the laser follows an outline, slowly and with a lot of power, in one or more passes, until it
goes through the material. That is what separates the piece from the sheet.

**Marking**: the laser also follows an outline, but with little power. It leaves a fine line on the
surface, without going through: decorative outline, assembly mark, folding line…

## Layers

In Laser Studio Pro, these three operations are done by **layers**. Each element of your job sits on a
layer, and it is the layer that tells the laser how to handle it.

Three base layers always exist: **Engraving**, **Cut** and **Marking**. They cannot be deleted (you
disable them if they are not needed). You can add others, for example two engravings, one darker than
the other.

Each layer has its settings, in the *Configure* tab. The list shows the essentials; the right-hand pane
shows the other settings of the selected layer, only those used in its mode (click a row to select it):

![The Configure tab](images/onglet-calques.jpg)

| Setting           | Role |
|-------------------|------|
| Mode              | *Fill engraving*, *Cut* or *Marking (outline)* |
| Power (%)         | Strength of the laser. The higher it is, the deeper the mark |
| Speed (mm/min)    | Speed of the head. The slower it is, the more the laser heats the material |
| Passes            | Number of times the job is repeated, useful to cut thick material |
| Active            | An unticked layer is not sent to the engraver |
| Line spacing      | Pane, fill engraving: distance between two engraving lines (see below) |
| Overscan          | Pane, fill engraving: the head goes a little past the drawing to engrave at constant speed |
| Laser command     | Pane: *M3 constant*, *M4 dynamic* or *Auto* (see below) |

**The fill.** In fill engraving, the area is covered with parallel lines. The *fill step* is the gap
between these lines: too large, you see stripes; too small, you burn the material and the job takes
longer. It can be linked to the size of the laser's point: it then updates by itself when you change
lens or focus.

**Constant or adaptive power.** In *M3 constant* mode, the laser keeps the same power all the time. In
*M4 dynamic* mode, it adapts its power to the actual speed of the head: in corners, where the head slows
down, it heats less, which avoids burnt spots. *Auto* uses the choice made in **File › Settings › GRBL
Configuration**.

**The order of the layers** matters: they run from top to bottom. Put the cut last, so that the piece
doesn't move during the engraving.

To go further: [Understanding layers and materials](calques-et-materiaux.md) and
[Understanding the engraving modes](modes-de-gravure.md).

## The three main tabs { #les-trois-onglets-principaux }

The three tabs are buttons in the header, at the top of the window. On the same row, on the right, a
small toolbar: **Open Project**, **Estimate** the engraving time, then **full screen** (F11). The
G-Code is computed by itself when you open **Engrave**; to start it by hand: *Job* › *Generate G-Code*
menu (F5). The rest is in the menus (**Estimate** and the **job queue** are also in the *Job* menu) and
in the search (F3). Right-click the bar: **Customize toolbar…** to put the icons of your choice there.
Beyond five, the next ones go into the **…** menu at the end of the bar. A bar you have already
customized keeps its icons.

**Prepare**: the editor. Import an SVG or DXF file or an image (photo, drawing, logo), add text and
shapes, arrange everything on the bed, then assign each element to an engraving, cutting or marking
layer. See [How to engrave or cut with a vector image](graver-decouper-vectoriel.md) and
[How to engrave an image](graver-une-image.md); to understand what a vector drawing is, read the page
[Vector images](images-vectorielles.md). Above the drawing, the editing bar follows the selected object;
on the right, the zoom (**−** and **+**), the **Laser view** switch, the **Material** list and the
**View** menu (camera background, snapping) always stay visible.

The **Material** list of **Prepare** is the same as the **Material profile** list of **Configure**:
choosing a material in one place also chooses it in the other and applies its settings to the layers.
The **Prepare** canvas stays neutral; the **Engrave** preview shows the engraving in the colors of the
material (it says so in its **Display** frame), and the images you have never touched get the **image
preset** it suggests, like those imported afterwards. The material is saved in the project and found
again at the next start.

**Configure**: managing layers and **material profiles**. A material profile (wood, bamboo, leather,
glass, slate…) groups the settings of all layers for that material. Create one profile per material,
adjust each layer, then all you need to do is choose the material to get the right settings back.
Profiles can be exported and imported to share them. See
[Understanding layers and materials](calques-et-materiaux.md).

**Engrave**: the preview of the generated G-Code, the job position on the bed and the estimated
duration, before starting the engraving. The preview legend (moves, engraved lines, segments of each
layer) is in the **Display** frame of the right column.

At the top of its right column, the **Launch** block has a single button whose text tells you what is
left to do: **Connect**, **Home** (only if the machine supports homing and it hasn't been done),
**Calculate the G-code**, **Frame**, then **Start**; during an engraving, **Pause** or **Resume**, and
**Unlock** in case of alarm. It does exactly what the buttons of the bottom panel do, with the same
safety confirmation before starting. At the **Frame** step, the small **Start without framing** button
is there to engrave again a piece already in place. At the **Home** step, the small **Skip homing**
button sends nothing to the engraver and moves on to the next step: without homing, the job's zero is
the position of the head when the engraver was powered on, or the one set by **Set origin here**
(*Jobs* frame). This choice holds until you disconnect, an alarm or a loss of position; homing is then
asked for again. Framing is asked for again as soon as the job position or the G-Code changes. When it
changes role (except for **Pause**), the button stays inactive for a short moment, so that a double
click does nothing more; and a click only ever does what the button said at the moment of the click.

The G-Code is computed by itself when the **Engrave** page is shown and it is missing or no longer
matches the drawing, then a short moment after each change (drawing, layers, settings, position). This
computation only fills the preview: it never frames, sends or moves anything. Going back to **Engrave**
without having changed anything recomputes nothing, and a G-Code that was imported or edited by hand is
never replaced. During the computation, **Cancel** stops it at once and keeps the previous G-Code; it
then only restarts at the next change. The computation starts whatever its duration, even for a large
photo: the progress bar follows it. Nothing is computed by itself during an engraving. An interrupted
job waiting to be resumed does not prevent the computation: resuming keeps the G-Code as it was sent. A
question from the computation (speed above the limit, duplicate paths) shows in the block instead of
opening a window: the computation button asks it; your answer then holds for the same situation until
you close the software. An empty drawing shows **Nothing to engrave**.

An out-of-date G-Code (the drawing or the settings have changed since it was computed), or one being
computed, is never sent to the engraver, neither by the button, nor by the menu, the job queue,
**Repeat last job** or the Compagnon. Only resuming an interrupted job (**F8**, **Resume the job**) sends
the G-Code again as it was sent: a recomputed G-Code would no longer have the stopping point on the same
line.

After an alarm, an emergency stop or a power cut in the middle of an engraving, the block leads to the
resume in the order safety requires: **Unlock** if there is an alarm, **Home** if the position is lost
(mandatory here: without it, the end of the job would be engraved out of place; homing skipped before
the incident is asked for again), then **Resume the job**, which does exactly the same as **F8**
(resume at the stopping point, with the confirmation and the countdown). As long as resuming is not
possible, a note reminds you that a job is waiting. The small **Give up resuming** button brings the
block back to the normal sequence without sending anything, with **Skip homing** again; resuming stays
possible with **F8** until the next job is sent.

If you change a setting after the stop (brightness of an image, power of a layer, position…), the G-Code
is recomputed as usual and the big button goes back to the normal sequence (**Frame**, **Start**): a new
engraving, from the beginning, with your new settings. **Resume the job** is still offered just below,
with a sentence that reminds you of it: it restarts at the stopping point with the previous settings.
Starting the new engraving gives up resuming the old one.

When nothing can be sent, the block says why: engraver not connected, in alarm or busy, or G-Code to
**Recalculate** because the drawing or the settings changed since the computation. If the computation
stops (nothing to engrave, objects on a disabled layer, overscan that would go past the bed), the reason
shows in red in the block (the **Engrave** page opens if you started the computation from another
page), with a button to the page where you can fix it (*Prepare*, *Configure* or *GRBL Configuration*);
it also stays in the status bar and the log, and clears at the next computation or as soon as the
drawing or the settings change. Safety questions (speed above the machine's limit, confirmation and
countdown before sending) remain windows.

Other tabs open from the *Tools* menu and close with their cross: *Image Vectorization* (an image becomes
a vector drawing), *Color / glass separation* and *Relief engraving*. See also
[Image vectorization](../reference/vectorisation.md),
[Color / glass separation](../reference/separation-couleur-verre.md) and
[Relief engraving](../reference/gravure-en-relief.md).

**The bottom panel**, like the one in VS Code, only appears under the **Engrave** step: **Engraver**
(connection, head moves, starting and following the job), **Console / G-Code** and **Job Queue**. When
folded, it only shows its tabs; a click on one of them, **Ctrl+J**, or a click on the engraver badge, at
the bottom right (its state is written there: "Idle", "Running", "Alarm"…; during engravings started in
their own tabs, "1 engraving in progress" or "N engravings in progress", added to the state of the
panel's engraver if it holds another one), unfolds it, switching to the **Engrave** step if needed. It
is unfolded the first time you go to **Engrave**, and unfolds by itself when an engraving starts and in
case of alarm.

## The G-code

Once everything is set, all that is left is to **generate the G-code**: Laser Studio Pro turns the image
and the vector elements into GRBL commands, the language your laser engraver understands (moves, speed,
power). Before starting the job, check the path in the *Engrave* tab: you see the laser's path and the
estimated duration there.

The **Simulate** button (▶, to the right of the preview) replays the laser's path in about fifteen
seconds, in the order it will be engraved.

**Frame** makes the head go around the job, laser on at 0.5 % to see the path without marking the
material: the rectangle that contains the whole job (**F6**), or the closest outline around what will be
engraved or cut, holes included (**Shift+F6**, after generating the G-code). If the point doesn't light
up, raise the **Framing power** in *GRBL Configuration* (1 or 2 %).

**Centre of the job** (the white dot in a circle) switches the laser on at the same power, still, at the
center of what will be engraved or cut, in X and in Y: handy to find the middle of a round medal and
place the piece there. The laser switches off by itself after 30 seconds, or with a second click on the
button.

Hover over a button: its tooltip also gives its keyboard shortcut.

Can't find an action? Press **F3** or **Ctrl+Shift+P** (or *Help › Find an action…*), then type a few
letters of its name, without worrying about accents. The list says where each action is and gives its
shortcut; choose with the arrows, **Enter** runs it, **Esc** closes. A grayed-out action is not possible
right now: the reason is written next to it. Anything that moves the engraver or switches the laser on
is never started from here: Enter shows you the button, and you click it.

The **Job** menu gathers the shortcuts: **F5** generate, **F6** and **Shift+F6** frame, **Ctrl+Enter**
send to the laser, **F7** pause, **F8** resume (after a pause or a stop), **F9** emergency stop.

As soon as an engraver is connected (USB or Compagnon), the red **Emergency stop** button appears at the
top right of the window, on all three pages. A click does exactly the same as **F9**: the engraver stops
at once, and so do the engravings in the follow-up tabs. It always keeps its size, whatever the width of
the window.

Each engraving you start has its tab, at the top next to the steps. As soon as there is more than one,
they are grouped behind a single **Engravings (N) ▾** button: its menu lists each engraving with its
progress, and a click opens its tab; the cross next to the button closes the engraving shown.

During an engraving, a **Pause** button appears just to the left, also on every page. Like the emergency
stop, it applies to ALL running engravings, including those in the follow-up tabs: a click pauses them
all, and the button becomes **Resume**; a second click resumes them all. If some are still running and
others are already paused, it shows **Pause**: pausing comes first. It does nothing else (no framing, no
starting, no resuming of an interrupted job: that stays with the *Launch* block and **F8**). An
engraving that has not started yet on a Compagnon cannot be paused yet.

To its left, a badge gives the engraver's state in one word: **Connected**, **Engraving** (with the
percentage), **Paused**, **Alarm**, **Not responding**, **Reconnecting…**, **Homing** or **Busy**. It
also shows an engraving started in a follow-up tab (USB or Compagnon); if there are several, the first
one, and its tooltip counts the others. The tooltip gives the machine and the port; a click opens
**Engrave**, or the tab of the engraving being followed. It disappears when no engraver is connected.

After the confirmation, a 5-second **countdown** gives you time to put on your protective glasses, with a
soft beep each second: **Cancel** (or Esc) stops everything. Its duration is set in *GRBL Configuration*
(0 to turn it off, on an enclosed machine for example).

During an engraving, a homing or a framing, a red **Emergency stop** button stays in the toolbar, even
with the engraver panel folded.

If you change a setting after generating the G-code, the status bar shows **⚠ G-Code out of date**
(click it to regenerate), and the old G-code is no longer sent until it is recomputed.

In the settings panels, the mouse wheel scrolls the panel: it only changes a field after you click in
it.

With the keyboard, **Tab** moves from one field or button to the next: the one that has focus is
outlined (or underlined for a tab), and **Space** activates it.

If a job stops before the end (alarm, stop, power cut), the green resume button (**F8**) or **Resume the
job** (Jobs frame of the engraver panel) restarts it where it stopped, in a new engraving tab: the head
comes back, laser off, to the exact stopping point, then carries on. After a power cut, that point could
not be read back: the last lines before the stop are then engraved again. After an alarm (emergency stop
included), first home the machine or unlock the engraver (`$X`): the resume reminds you as long as it
hasn't been done.

Before sending, a single window gathers the safety warning, the points to check (risky lines, engraver
without homing, going past the bed) and the question. Successes (project saved, G-code exported, file
imported…) simply show in the status bar.

Projects are saved with the **.lsp** extension (File › Save Project). **Ctrl + S** (or the Save button)
saves without asking, over the project file; the save dialog only opens for a project that has never
been saved. To **rename** a project, change its name at the top of the window: Ctrl + S saves it under
that new name, in the same folder (the old file stays), and **Enter** in the name opens the save dialog,
with that name suggested, to choose another folder. Old .json projects still open; their next save
writes a .lsp with the same name, next to it, without touching the old file. A .lsp project dropped on
the window opens directly, and double-clicking a .lsp in the file manager opens Laser Studio Pro with
that project.

**Ctrl + Shift + S** (File › Save Project As…) chooses another name or folder; cancelling changes nothing
in the project. **Ctrl + N** (File › New Project) starts again from an empty bed: the drawing, the
guides, the sketch parameters, the project name, the undo steps and the generated G-code are cleared,
the job offsets go back to zero and the anchor point goes back to the machine profile's; the machine,
the layers, the materials and the relief settings stay. A running engraving carries on.

If the project has changed since it was last saved, Laser Studio Pro offers to save it before a new
project, opening another one or closing: **Yes** saves it, **No** drops the changes, **Cancel** touches
nothing. An unchanged project, or an empty one that was never saved, asks no question. Opening a project
clears the undo steps and the G-code of the previous one; an unreadable project leaves yours as it was.

A G-code from another program that would change the engraver's configuration (`$130=…`, `$RST=*`) or go
above the maximum power is only sent after your confirmation, with the lines in question shown.

After a few engravings on the same machine, the estimated duration is adjusted to the real durations
("adjusted on N jobs").

In the G-code, the power and speed of a layer are written for example `S1000 F3000`: `S` is the laser
power, `F` the travel speed in mm/min.

> ⚠ **Before each start**: the machine is watched, the glasses are on, the extraction is running.
