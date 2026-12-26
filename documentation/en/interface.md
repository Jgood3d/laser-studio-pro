# Interface tour

Laser Studio Pro fits in a single window. All the work follows three steps, from left to right:
**Prepare** the drawing, **Configure** the layers and the material, **Engrave**. This page goes around
what you see on screen.

![The Laser Studio Pro window, Prepare step: a dithered photo on the bed](images/screenshots/en/04-prepare.png)

## The header

The band at the top stays the same on every step.

- **The menus** **File**, **Job**, **Tools** and **Help** (**Alt+F**, **Alt+J**, **Alt+T**, **Alt+H**).
  On a small screen, they move behind the **☰** button.
- **The LSP badge and the project name**. Below it, its state ("Not saved yet") and the bed size of the
  selected machine. To rename the project, simply change its name here.
- **The steps** **Prepare**, **Configure** and **Engrave**. The tools opened from the **Tools** menu
  (relief engraving, image vectorization, color / glass separation) add their button on the right;
  from two onwards, they are grouped under a single **Tools (N)** button.
- **A small toolbar**: **Open Project** and **Estimate** the engraving time, without computing
  everything. Right-click it to customize it.
- **On the right**: **full screen** (F11) and the cup that opens the project's support page.

As soon as an engraver is connected, the header also shows a **status badge** (Connected, Engraving,
Alarm…) and the red **Emergency stop** button (**F9**), always visible. During an engraving, a **Pause**
button appears next to it; each engraving you start has its own tab, next to the steps.

## Prepare: the drawing

This is the editor, shown above.

- **Above the canvas**: **Generators** (the [tools](aide/outils.md) that make boxes, puzzles,
  keychains…), undo and redo, **Arrange** (duplicate in series, auto-nesting…). When an object is
  selected, the bar shows its own buttons. On the right are the **zoom**, the **Laser view** switch
  (the laser's real path on the drawing), the **Material** list and the **View** menu (camera
  background, snapping).
- **On the left**, the drawing tools: selection, nodes, line, text, path, shapes, measure, scissors…
  Hover over a button: its tooltip gives its name and shortcut.
- **In the middle**, the **canvas**: your machine's bed, to scale, with rulers in millimeters. Drop a
  photo, an SVG or a DXF on it, or start from a model.
- **On the right**, the list of **Objects** (visibility, lock, layer of each one) and, when an object is
  selected, its properties: size, position, image settings… **Ctrl+B** folds this column.
- **At the bottom**, the status bar: the help of the active tool, the **estimated time** and the state
  of the engraver.

See [Engrave or cut with a vector image](aide/graver-decouper-vectoriel.md) and
[Engrave an image](aide/graver-une-image.md).

## Configure: layers and material

![The Configure step](images/screenshots/05-onglet-configurer.png)

The **material profile** at the top, the list of **layers** (Engraving, Cut, Marking…) with their mode,
power, speed and passes, and on the right the other settings of the selected layer. See
[The Configure step](reference/configurer.md).

## Engrave: the preview and the engraver

![The Engrave step](images/screenshots/en/06-engrave.png)

In the middle, the **preview** of the laser's path. On the right, the **Launch** block (a single button
that tells you what comes next: Connect, Home, Frame, Start), the display, the position of the job on
the bed and the estimated time. At the bottom, the **engraver panel**: connection, manual moves, job
actions, console, job queue. See [The Engrave step](reference/graver.md).

## Windows worth knowing

- **First steps** (at first start, and **Help › First steps…**): choose your machine, connect, home,
  try a framing.

    ![The First steps window](images/screenshots/23-boite-premiers-pas.png)

- **File › Settings…**: the machine, GRBL, macros, camera, Compagnon, language and theme, power, toolbar.
  See [Settings](reference/parametres.md).
- **Help › About and support…**: support e-mail, WhatsApp community, support page. See
  [Getting help](obtenir-de-l-aide.md).
- **Help › Diagnostic log…**: what to attach to a help request.

## Finding a command

Can't remember where a command is? Press **F3** (or **Ctrl+Shift+P**) and type a few letters of its
name, without worrying about accents: the list says where it is and gives its shortcut. The main
shortcuts are in [Keyboard shortcuts](guide/raccourcis.md).

## On a small screen

On a screen less than 900 pixels high (a 15-inch laptop set to 125 or 150 %, for example), the interface
tightens up by itself: menus behind **☰**, more compact fields, icon-only buttons in the editing bar,
engraver panel folded while it isn't needed. **Ctrl+B** (right column) and **Ctrl+J** (bottom panel)
give the drawing even more room.
