# How to engrave or cut with a vector image

The **Prepare** tab is the vector editor. That is where you prepare any job that mixes **engraving,
marking and cutting**: a cut-out piece with an engraved decoration, text marked on a shape, several
objects on the same sheet…

If the idea of a vector is new to you, start with the page [Vector images](images-vectorielles.md).

## Where to start

New to this? Here is the shortest path, from the idea to the piece:

1. **Put a drawing on the canvas**: import a file (see
   [Importing a drawing](#importing-a-drawing)), start from a design of the
   [library](outil-bibliotheque.md) or from a [generator](outils.md), or draw
   with the tools of the left bar (see [Adding and drawing](#adding-and-drawing)).
2. **Tell the laser what to do with each element** by giving it a layer:
   engraving, marking or cutting (see [Assigning a layer](#assigning-a-layer)).
3. **Check** with the [Laser view](#laser-view): the cutting order and the
   problems (object off the bed, open path…) show on the drawing.
4. Go to the **Configure** step to set the speed and power of each layer (see
   [Layers and materials](calques-et-materiaux.md)), then to the **Engrave**
   step.

A few words come up often on this page (the others are in the
[glossary](../glossaire.md)):

- **object**: anything placed on the canvas (shape, text, imported path,
  image, group);
- **shape**: a rectangle, a circle, a polygon… which keeps its settings (size,
  number of sides, corner radius) as long as you don't touch its nodes;
- **path**: an outline made of **nodes** (the points) joined by **segments**,
  straight or curved. The curves are **Bézier curves**: each node has two
  **handles** that set the curvature;
- **closed outline**: a path whose end joins its start. Only a closed outline
  can be engraved filled.

Already know a vector drawing program? The shortcuts are close to those of
Inkscape, and those of the nodes follow Blender. Every command, with where to
find it and its shortcut, is gathered in the
[command reference](#command-reference), at the end of the page.

## The principle: one layer per element

Each element of the drawing sits on a **layer**, and it is the layer that decides what the laser does:
engrave, mark or cut. So you can apply a different layer:

- to **a single element** (a circle, a letter, a line);
- to **a group of elements** (a whole logo, all the inner cuts);
- to **the whole drawing**.

That is what lets you engrave, mark or cut **all or part** of a vector image. A shape shows in the color
of its layer: you see at a glance what will be engraved, marked or cut.

## Importing a drawing

**Import SVG / DXF / image** (or drag and drop the file onto the editor). An SVG arrives as your drawing
software (Inkscape, Illustrator…) shows it:

- **its layers and groups are kept**: each one becomes a group in the object list, with its name;
- **each object goes on a layer according to its color**: black or dark gray on **engraving**, red on
  **cut**, green on **marking** (close shades count too); any other color goes on the first cut layer;
- **white placed over an engraving digs into it**: white text on a black band stays unengraved, as on
  screen. The two objects form a **Difference** in the list: the text stays editable, and **Ungroup**
  gives back the solid shape. A white object that covers no engraving (the page background, for
  example) goes on the **Ignored** layer, and nothing is engraved;
- **text stays text**, editable with a double-click, with its lines and letter spacing;
- **what Laser Studio Pro cannot read** (images, gradients and patterns, arrowheads, text on a path) is
  not imported: a message tells you what and how much. Convert these elements to paths or to a plain
  color before exporting; an image is imported separately;
- **what is hidden in the file** (hidden layer, invisible or transparent object) goes on the **Ignored**
  layer: nothing is shown or engraved, but the laser head in the list makes it reappear. Handy for a
  model that contains several variants;
- **what is hidden by a clipping path** (clipPath) or a mask is not engraved: only the part visible on
  screen is kept;
- **a dotted line** gives dashes (folding or perforation lines), not a continuous line;
- at the bottom left of the bed, shifted to the right by the **overscan** distance when it is enabled,
  so that the head has room to go past on the left.

If the editor already contains objects (a first keychain, for example), Laser Studio Pro asks what to do
with the new drawing:

- **Add, keep the objects**: it arrives in the same place, on top;
- **Delete the existing objects**: it replaces them;
- **Add to the right**: it is placed to the right of the existing objects;
- **Add above**: it is placed above the existing objects.

The same goes for the library, the generators (box, Christmas ornament, keychain, puzzle), vectorization
and Stencil Studio. The puzzle keeps the position chosen in its window (fitted to the image), unless you
add it to the right or above. **Ctrl+Z** undoes the addition in one go, deleted objects included.

A DXF arrives grouped on the first cut layer. To give different layers to its parts, **ungroup it**:
right-click › **Ungroup**. Each path becomes a separate object.

The **File** menu is faster when you know what you want:

- **Open a file…** replaces the drawing of the displayed plate, after a confirmation;
- **Add a file…** always keeps the existing objects, and only asks where to place the new one (same with the
  button above the canvas);
- **Reload the last file** reads the last imported SVG, DXF or image again, for example after a change in
  Inkscape. The new version takes the place of the old one: position, rotation, size and layer chosen in LSP are
  kept. Other changes made in LSP to this drawing (nodes, text) are lost; **Ctrl+Z** brings them back. If the
  drawing was ungrouped or deleted, or if LSP was restarted, the file is imported again, with the usual question;
- **Recently imported files**: the last ten.

## Assigning a layer

1. Select one or more objects: click, then **Shift + click** to add more, or draw a box around them.
2. Choose the layer in the **Layer** list of the properties panel, or right-click › **Assign to layer**.

To handle several objects as one, group them (see below): each one keeps its layer.

## Importing an image to engrave

**Import SVG / DXF / image** also accepts a photo or a drawing in PNG, JPEG, BMP, WebP or TIFF (or drag
and drop the image onto the canvas when the editor is shown). The image arrives in black and white at
its original size (based on its resolution, 96 DPI by default), shrunk if it goes past the bed, on the
**engraving** layer. You move, rotate and resize it like any object.

If the image has blank edges (white or transparent) around the drawing, a question offers **The drawing only**
or **The whole page**, with the resulting size. The drawing only is easier to line up with a cut, and keeps its
true size when the page, larger than the bed, would have been shrunk. The whole image stays in the project:
**Crop** lets you change your mind, or **Remove margins** from an image already imported.

When it is the only one selected, the image shows the settings of an image in the properties panel:
**brightness**, **contrast**, **gamma**, **sharpness**, **apply a filter** (comic effect), **material**
(with **+** to save your settings as a material and **−** to delete yours), **negative**, dithering
**algorithm**, **already dithered image** and **resolution** (lines/mm, DPI or focal). They belong to
each image: two photos in the same project can have different settings, saved with the project.

The editing bar, at the top of the canvas, then shows the image's actions: **crop**, **rotate** left or
right, horizontal and vertical **mirrors**, **reset** the settings, **delete**, **compare the
algorithms** and **show the original**. The canvas shows the dithered image as it will be engraved;
**show the original** shows it without settings or dithering. Cropping keeps the whole image in the
project: you can widen the frame later.

## The object list

To the right of the canvas, the **Objects** list shows everything on the grid, from the top of the stack
to the bottom, with the layer of each one. Clicking a row selects the object on the canvas (**Shift +
click** or **Ctrl + click** to choose several); its properties show just below. Double-click a name to
rename it.

On each row:

- the **eye**, in the first column, hides the object on the canvas so you can see more clearly,
  including an object inside a group (the group is drawn without it). A hidden object **is still
  engraved**: its name turns italic.
- the **padlock**, in the second column, locks the object: it can no longer be clicked on the canvas and
  has no transform box (handy for a template or a background image). It is still engraved and can
  always be chosen in the list; right-click on the canvas › **Unlock all** frees them all.
- the **laser head**, in the third column (red beam: the object is engraved), puts the object on the
  **Ignored** layer when you click it: it is no longer shown, engraved or cut, and its name and the laser
  head are crossed out. The object remembers its layer: another click gives it back, with its engraving
  or cutting settings. On a group, it acts on all its objects, each one getting its own layer back; in a
  combined group, an ignored object no longer counts in the operation.
- the **bin**, at the far end, deletes the object. In a group, it removes it from the group (an emptied
  group disappears too). **Ctrl+Z** undoes it. **Del** does the same for all the rows chosen in the
  list.

A hidden or ignored object no longer reacts to the mouse on the canvas, but you can choose it in the
list: its outline appears in dotted gray and its properties open. Choosing a layer in the **Layer** list
makes an ignored object reappear on that layer (for a group, on all its objects).

Changing the layer of a group (**Layer** list of the properties, or right-click › **Assign to layer**)
changes it for all the objects of the group.

## Grouping and combining (Boolean operations)

The buttons under the list:

- **Move up** / **Move down**: changes the object's place in the stack.
- **Group** (Ctrl+G): the objects move as a block, and each keeps its layer and fill. A group unfolds in
  the list to show its objects.
- **Ungroup** (Ctrl+Shift+G): gives back the group's objects, in place. Text becomes editable text
  again.
- **Combine**: groups the objects keeping only one area, engraved on the layer of the bottom object:

| Operation | What is engraved |
|-----------|------------------|
| Union | Everything covered by at least one object |
| Difference | The inside of the bottom object, minus that of the objects above (to hollow out a shape) |
| Intersection | Only the part common to all the objects |
| Exclusion | What a single object covers; overlaps stay empty |

The objects' curves stay curves in the result: a union of a Bézier curve and a line, put into node
editing, keeps the nodes and handles of the curve.

For a difference, the order matters: unfold the group and use **Move up** / **Move down** on its
objects. Choosing another operation with the group selected changes it; **Group** goes back to a simple
group. The same choices are in **More › Combine** of the editing bar, and in the right-click on the list
when several objects are selected there (Group, Union, Difference, Intersection, Exclusion, Ungroup).

More direct: **Union**, **Difference**, **Intersection** and **Exclusion** of the **Combine** menu of the
editing bar, at the top of the canvas (it appears as soon as two objects are chosen), or with the
keyboard **Alt + +**, **Alt + -**, **Alt + \*** and **Alt + ^**. As in Inkscape, they merge the objects
directly into **a single path**, with a single set of nodes, on the layer of the bottom object. With
**Shift + click** on the entry, you get instead the combined group described above, whose objects stay
editable.

- **Divide** (same menu, or **Alt + /**): overlapping objects are replaced by all the areas they cut
  out, one per object; two crossing circles give three pieces. Handy for marquetry and stencils.
- **Flatten to path** (**More**, on a combined group): the group becomes a simple path, to edit node by
  node; its objects can no longer be found.
- **Preview**: leave the mouse a moment on an operation of the menu, and the result shows in blue on the
  canvas, before you click. With a very complex selection, there is no preview; a message says so at the
  bottom of the window, and the click works normally.
- **Punch with the top object** (**More › Combine**, two objects or more): the top object cuts its shape
  out of each of the others, which stay separate, then disappears.
- **Cut with the line** (**More**, on an open line and shapes): the line cuts the shapes it crosses
  right through; each piece becomes an object. The line stays, to cut again.
- **Editing the objects of a group**: double-clicking a group opens it; its objects are edited one by
  one, and the rest of the drawing, faded, can no longer be clicked. Whatever you draw or paste meanwhile
  goes into the group. A group inside the group opens the same way. **Esc** (with nothing selected)
  closes it, with the same operation. Saved or engraved while open, it is saved or engraved as if it were
  closed.
- **Editing the nodes of an object in a group**, without opening the group: **Nodes** tool (**N**), then
  a click on the object's line. **Enter** or **Esc** finishes: the group stays a group, and a union or a
  difference is recomputed. A modified shape becomes a path; text is not converted.
- **Weld overlapping parts** (**More › Path**, on a path): a star drawn in a single self-crossing line,
  or joined pieces that overlap, leave a hole where they overlap (the canvas shows it). Welding makes
  them a single area, engraved in full. Text is welded automatically: tight letters that touch no longer
  leave a hole, and the inside of an "o" stays empty.

## The editor's tools

### Right-click, editing bar and search

**Right-clicking a selection stays short**: Cut, Copy, Paste, Duplicate, **Layer**, **Order**, one line
specific to what is chosen (**Edit nodes** on a shape, **Group** on several objects, **Ungroup** on a
group, **Crop the image** on an image, **Edit the sketch** on a sketch), then **Delete**. All the other
actions (Path, Transform, Combine, Lock, Select…) are in the editing bar, at the top of the canvas, and
in its **More** menu; the **F3** search finds them too: type a few letters of their name. In empty
space, right-clicking offers to add a shape or a guide, select, the zooms and **Delete all**.

### The same keys for every tool

Under the canvas, a line says what the tool expects and which keys are
useful at that moment.

- **Esc** cancels what has been started (the tool stays selected); a second Esc goes back to selection;
  in selection, it deselects everything. In nodes, it first deselects the chosen nodes, then leaves.
- **Enter** confirms: finishes a line or a curve, applies the typed dimensions. Nothing in progress: back
  to selection.
- **Backspace** or **Ctrl+Z** while drawing removes the last point (or the last digit typed).
- **Right-click** during a line or a curve finishes it; during another shape, it cancels it; nothing in
  progress, it goes back to selection.
- **Double-click** finishes a line or a curve on the clicked point.
- **Space** held down: the view follows the mouse, without letting go of the drawing.
- One letter per tool: **V** select, **N** nodes, **R** rectangle, **P** polygon, **C** circle, **E**
  ellipse, **L** line, **B** curve, **M** measure, **K** modify, **S** scissors, **T** text. Each button's
  tooltip reminds you.

### Cut, copy, group with the keyboard

On the chosen objects:

| Key | Effect |
| --- | --- |
| **Ctrl+X**, **Ctrl+C** | cut, copy |
| **Ctrl+V**, **Ctrl+Shift+V** | paste next to it, paste in place |
| **Ctrl+D** | duplicate |
| **Ctrl+G**, **Ctrl+Shift+G** | group, ungroup |
| **Ctrl+Shift+C** | convert to path |
| **Del** | delete |
| **Ctrl+Z**, **Ctrl+Y** | undo, redo |
| **Ctrl+0** | see the whole bed (on an AZERTY keyboard, with or without **Shift**) |

These keys also work when you have just clicked in the object list. In nodes, **Ctrl+X** dissolves the
chosen nodes; it only cuts whole objects. In the list, **Del** on an object of a group only removes that
object; on the canvas, it deletes the group.

### Shift, Alt and Ctrl during a gesture

**Shift, Alt and Ctrl** mean the same thing everywhere, and are read during the gesture: pressing or
releasing them changes the preview.

| Gesture | Shift | Alt | Ctrl |
| --- | --- | --- | --- |
| Rectangle | base in 15° steps, then a square | — | no snapping |
| Ellipse | a circle | from the center | no snapping |
| Circle, polygon | vertex in 15° steps (polygon) | from an edge: the diameter | no snapping |
| Line, curve | segment in 15° steps (horizontal, vertical, 45°…) | — | no snapping |
| Moving with the mouse | on one axis only | leaves a copy at the starting place | without the grid |
| Click on an object | add to or remove from the selection | the object below | add or remove |
| Arrows | 10 mm | 0.1 mm | — |
| Wheel | horizontal scrolling | — | — |

### Snapping

While drawing or measuring, the cursor snaps to the points of objects, each with its symbol
and name next to it: end or corner (square), middle of a side or an arc (triangle), center (circle),
quadrant of a circle or an ellipse (diamond), intersection of two outlines (cross). Otherwise, it lines
up with the vertical or horizontal of one of these points (dotted pink line), then with a guide, then
with the **magnetic grid** (at the bottom of the **View › Snapping** menu, with its step). This
**Snapping** menu chooses the targets; holding **Ctrl** turns them all off. When moving objects, their
edges and center line up with those of other objects (untick "Alignment" to avoid it), and a piece is
placed at the **same gap** as two other neighboring pieces (the two equal gaps show in pink).

In the same menu: the **snapping radius** (small, medium, large: the on-screen distance at which the
cursor is attracted) and the shape of the **magnetic grid**: square, **isometric** (triangles, to draw in
perspective) or **polar** (circles and rays every 15° around the center of the bed). The nodes of the
isometric and polar grids show faintly when the magnetic grid is ticked.

### Sheet size

By default, the canvas has the size of the machine bed. To draw on the sheet you are going to engrave, click
the **sheet** icon next to the zoom, then choose:

- a common size: A5, A4, A3, 20 × 20, 30 × 20, 30 × 30 or 40 × 30 cm;
- **Landscape** or **Portrait**;
- **Custom**, for an offcut for example;
- **Bed**, to go back to the size of the machine.

Lay the sheet in the **bottom left corner** of the bed, the origin of the machine. Changing the sheet neither
moves nor resizes any object. The ⚠ sign marks a sheet larger than the bed: the machine only reaches part of
it. Before engraving, the software always checks the limits of the **machine**, not those of the sheet. The
chosen size is saved in the project.

### Rulers and guides

Rulers in mm border the canvas, with the cursor position marked in red. Dragging
from the top ruler places a horizontal guide, from the left one a vertical guide; a guide is moved with
the mouse and disappears if released outside the bed. **Double-clicking** a guide lets you type its
position and angle; right-click > **Add a guide…** places one at the clicked point, horizontal (0°),
vertical (90°) or **slanted** (any other angle), which snaps the drawing like the others. Guides are
saved with the project and are never engraved. On Linux, Alt + drag sometimes moves the whole window: the
desktop (KDE, GNOME) keeps this gesture; it can be changed in its settings.

### Transform box

The selection is surrounded by a blue box with eight square handles and a circle
above:

- a **corner** changes width and height together (**Shift**: keeping the proportions), a **middle** only
  one direction; the opposite side stays in place, or the anchor point with **Alt**;
- **Ctrl** + a **middle** skews the selection (the opposite side stays in place); skewed objects become
  paths;
- the **circle** rotates the selection around the anchor point (**Shift**: in 15° steps);
- the **anchor point** (the cross in the center, on a large enough box) can be dragged anywhere:
  rotation and Alt start from it. It goes back to the center when the selection changes;
- the size, angle or skew show near the cursor. During the gesture, **type the value** you want ("55",
  "5cm", "30°", Tab for the next dimension) then **Enter**; **Esc** puts everything back, and **Ctrl+Z**
  undoes it afterwards in one go.

**Transform…** (**Ctrl+Shift+M**, or **More › Transform**): move, scale in %, rotation and skew by
numbers. With **copies**, each copy gets the transformation of the previous one: a row of pieces getting
smaller, a spiral of rotating copies.

### Scaling from a measurement

A plan imported at the wrong scale: measure a known dimension with the
**Measure** tool, select the drawing, then **More › Transform** › *Scale from measurement…* and type the
real length.

With the keyboard: **Shift+H** left-right mirror, **Shift+V** top-bottom mirror (around the center of
the selection), **Shift+R** quarter turn, **[** and **]** rotate by 15° (also in **More › Transform**).

### Preview and typed dimensions

While drawing, the final shape shows dotted, filled with the layer's
color, and turns **red** if it goes past the bed. Next to the cursor, its dimensions follow the mouse.
Just type a number to set the dimension in brackets: the mouse then only sets the others. **Tab** (or
**x**) moves to the next dimension, **Shift+Tab** goes back to the previous one, **Enter** applies.

- Rectangle and ellipse: width then height ("30x20" then Enter makes a straight 30 × 20 mm rectangle). A
  width alone gives the base of a rectangle, in the direction of the cursor, then you type or drag its
  depth.
- Circle and polygon: the radius.
- Line, curve and measure: the length, then the angle (0° to the right). Enter places the point; with
  nothing typed, Enter finishes the path.
- Units are typed after the number (**mm** by default, **cm**, **m**, **in**, **°**), a comma counts as
  a decimal point, and calculations are allowed: "2.5cm", "1in+3", "120/4".

## Adding and drawing

- **+ Text** (or **T**): click on the canvas where you want to write and type directly; **Enter**,
  **Esc** or a click elsewhere finishes (**Shift + Enter**: new line). Double-clicking the text then opens
  its window: font, bold, italic, size, letter spacing, straight or curved on a circle. Right-click › Add
  shape › Text opens that window directly.
  **Variable text**: fields in braces are replaced on the drawing and when engraving: `{date}`
  (12/12/2026), `{heure}` (time), `{annee}` (year) and `{n}`, the copy number in **Duplicate in series**
  (`{n:03}` writes it with three digits: 001, 002…). "Batch {n} — {date}" updates by itself.
- The toolbar to the left of the canvas starts with the tools that act on the drawing: **Select**,
  **Nodes** and **Sketch**; after a separator come those that add: **Text**, then the shapes.
- Shapes, in the toolbar to the left of the canvas: **Rectangle**, **Polygon**, **Circle** and
  **Ellipse**, by click-and-drag on the canvas or in two clicks (Esc to cancel). The rectangle and the
  ellipse go from one corner of their box to the other (**Shift**: square, circle; **Alt**: from the
  center); the circle and the polygon are drawn from their center (towards a vertex for the polygon,
  six-sided to begin with, which follows the cursor).
- Buttons with a small arrow have other **modes** (click and hold, or type the tool's letter again to go
  to the next one):
  - Rectangle: **2 corners**, **3 points** (base then depth, for a tilted rectangle), **slot** (the two
    centers, then the width: an oblong for tenons and grooves);
  - Polygon: **regular polygon**, **star** (five points to begin with) or **spiral** (from the center to
    the outer radius, four turns to begin with, adjustable in the properties);
  - Circle: **center and radius**, **2 points** (the diameter), **3 points** (the circle through three
    points, to find a hole on the camera photo), **3-point arc** (start, end, then a point it goes
    through).
- The size and position of a shape are changed in the properties, under the object list, along with the
  **number of sides** of a polygon, the **points** and **inner radius** of a star, and the **corner
  radius** of a rectangle, a polygon or a star (rounded corners).
- **X** on a selection turns it into **construction lines**: dotted, they snap the drawing but are never
  engraved; **X** again makes them normal (also in **More**). For a line: the **Polyline**, below.
- **Polyline** and **Bézier curve**: a click places each point, **Enter**, a double-click or a right-click
  finishes the path (**Backspace** removes the last point, **Esc** gives up). Each placed point is marked
  with a yellow dot (with its handles for a curve). A click on the first point closes the shape and
  finishes the path: it turns blue when the cursor is over it. The polyline joins the points with
  straight lines; the curve goes through the points while staying smooth. With **Shift** held, the
  segment from the previous point follows an angle that is a multiple of 15° (horizontal, vertical,
  45°…). With the magnetic grid on, each point snaps to the grid (5 mm by default, adjustable in the
  editor's bar). The tool stays active for the next path. Afterwards, each **Enter** toggles: a first
  time, back to selection (the drawn object stays selected); then its nodes open, to drag the handles of
  a curve; then back to selection, and so on. This back and forth also works after a rectangle, a
  polygon, a circle or an ellipse.
- In the **Polyline**, the **A** key toggles between straight line and **tangent arc**: the next segment
  continues the previous one and curves to the clicked point (handy for the rounded edges of a piece).
  **A** again goes back to straight lines.
- Ready-made shapes, with **right-click › Add** on the canvas: a **point** (small 0.5 mm circle on the
  cut layer, to mark a drill hole) and a **screw hole** (M2 to M8, at the clearance diameter). On a
  selection, **More › Path** also offers **Concentric circles…** (around a circle: number and gap,
  negative towards the inside) and **Add notches…** on a rectangle (interlocking crenels: width of the
  crenels, depth equal to the material thickness).
- **Measure**: measure a distance on the canvas.
- **Modify** (**K**, under Measure) retouches paths with a click, like Fusion's Modify menu. On hover,
  what will change shows in red; the tool stays active, and each click can be undone with Ctrl+Z. Its
  modes (click and hold the button, or **K** again):
  - **Trim**: a click removes the piece of outline between the two crossings around it (an outline that
    crosses nothing goes entirely);
  - **Extend**: a click near the end of a line lengthens it up to the next outline;
  - **Fillet** and **Chamfer**: a click on a corner rounds it or cuts it; **Shift + click** handles all
    the corners of the outline. Type the radius (or the distance) then **Enter**: it stays for the next
    clicks (2 mm and 1 mm to begin with);
  - **Offset**: a click chooses the object, the mouse sets the distance (outward or inward), or type it;
    a second click or **Enter** adds the offset outline.
  - **Holding tab**: a click on a closed outline of an object being cut places a tab there (the piece
    stays held to the sheet); a click on a tab removes it, dragging it moves it along the outline. Tabs
    placed by hand replace, on that outline, those spread by the layer, and follow the object when it
    moves or changes size.
  - **Fill a region**: a click in an area enclosed by several crossing lines (even separate objects)
    creates the shape of that area, on the layer of drawn shapes.
  A retouched shape becomes a path.
- **Scissors** (**S**): a click cuts a path at the clicked point, with no
  crossing needed. The piece between two cuts is selected: **Del** removes
  it. **Shift + click** removes the segment up to the next node or crossing.
  **Esc** goes back to selection.
- **Library** (*Tools* menu) and **Generators** (at the start of the editing bar, at the top of the
  canvas: box, puzzle, Christmas ornament, keychain, coaster, garland): see [The tools](outils.md).
- **Vectorize an image**, next to *Import SVG / DXF / image*: opens the *Image Vectorization* tab, to
  turn a photo or a drawing into a path. These two big buttons are only there on an empty canvas;
  afterwards, **Add a file**, in the same place, adds an SVG, a DXF or an image to the current drawing.
  The **File** menu offers it too (see above).
- On an empty canvas, the welcome screen offers to start or pick up again:
  - **Import a file** (SVG, DXF or image);
  - **Draw**: the welcome screen fades away to let you draw text and shapes with the tools on the left;
    it comes back when the canvas is emptied;
  - **Start from a model**: a menu with the **Design library** and each of the generators (box, puzzle,
    Christmas ornament, keychain…);
  - **pick up a project**: the four latest projects, with their date ("yesterday", "4 days ago"), and
    **Open another project…**. All recent projects stay in **File › Recent Projects**.

  You can also drag a file anywhere into the window. To vectorize a photo, use **Vectorize an image**, at
  the top, or import the image.

## Retouching a path

These commands change a whole path, without going through its nodes. They
are in the **More › Path** menu of the editing bar, which only shows those
that apply to the selection, and in the **F3** search.

- **Simplify** (**Ctrl + L**, to repeat): fewer nodes, to within a tenth of a
  millimeter; useful after a vectorization or an import.
- **Smooth**: an angular path becomes a soft curve through the same nodes.
- **Reverse direction**: the laser follows the outline the other way round.
- **Close gaps…**: joins ends that almost meet (a DXF imported line by line
  becomes a closed outline, which can be fill engraved).
- **Close shape** (**More**, on an open line or curve): joins the last point
  to the first, with a straight line for a polyline, with a curve for a
  curve.
- **Stroke to path…**: a line becomes the area of its width, to engrave or
  cut.
- **Offset outline…** (also in the **Paths and text** menu) adds an outline at
  the chosen distance, outwards or inwards, and asks for a number of copies:
  3 copies at 2 mm give outlines at 2, 4 and 6 mm. The corners of the
  enlarged outline are rounded, whatever the shape (a rectangle too), shapes
  that touch make a single outline and holes shrink. On text, the enlarged
  outline surrounds all the letters, with holes filled, like the base of a
  keychain. To offset with the mouse, see the **Offset** mode of the
  **Modify** tool (**K**).
- **Grow the outline** (**Ctrl + )**) and **Shrink the outline**
  (**Ctrl + (**): the first press creates an outline 1 mm around the chosen
  object, the next ones grow or shrink that same outline by 1 mm, whether
  the object or its outline is chosen. Back at 0 mm, the outline disappears.
  Presses in quick succession are undone with a single **Ctrl+Z**.
- **Stencil bridges…** (on text or a shape): for a stencil, the inside of
  closed letters (O, A, B, D…) would fall out when cutting; a bar of
  material, of the chosen width, connects it to the rest. The text becomes a
  path.
- **Convert to path** (**Ctrl+Shift+C**, button of the editing bar, also in **More › Path** and in the
  action search **F3**): the text, the shape (rectangle, ellipse, polygon, star, spiral…) or the sketch
  becomes an ordinary path with editable nodes, in the same place, with the same size, rotation, mirrors
  and layer; the holes of the letters stay holes. It can no longer be retyped or set by its dimensions. On
  a group, its objects are converted, subgroups included: the group stays a group, with its operation (to
  make it a single path, use **Flatten to path**). Several objects are converted at once, in a single undo
  step; the paths and images of the selection are left as they are.

**Weld overlapping parts**, **Concentric circles…**, **Add notches…** and
**Make parametric (sketch)** are in the same menu: see
[Grouping and combining](#grouping-and-combining-boolean-operations),
[Adding and drawing](#adding-and-drawing) and
[The parametric sketch](#the-parametric-sketch).

## Editing

- An object in **fill engraving** has a grayed inside and is selected with a click anywhere inside it.
  An object in **cut**, **marking** or **perforation** is selected with a click on its line: a click
  inside a cut outline reaches what it surrounds (the text of a keychain, for example).

- Properties panel: **X / Y** position, **Width**, **Height**, **Rotation**, and **Anchor** (the corner
  that stays in place when the size changes, for a shape). Width and height apply to any object
  (imported path, text, image, group) and to several objects at once: the whole set changes size, and
  its bottom-left corner stays in place. The chain button to the right of the two values **keeps the
  aspect ratio**: the height follows the width, and the other way round.
- For text, the panel also shows its **text**, its **font**, **bold** and **italic**, its **size**, the
  **letter spacing** and its **stretch** (in %): editable directly, and the canvas follows with each
  keystroke. Changing its height also changes its font size; its width too if the ratio is kept,
  otherwise the text stretches (wider or narrower letters, same height). Text on a circle or along a path
  doesn't stretch: the ratio then stays kept. The arc, text on a path and the presets stay in the Text
  window (double-click).
- **The editing bar follows the chosen object.** At the top of the canvas, with written names: without a
  selection, **Generators**, **Undo** (Ctrl+Z), **Redo** (Ctrl+Y) and **Arrange**; a shape or text adds
  **Edit selection**, **Rotate 90°**, **Duplicate**, the **Convert to path** icon (when something can be converted), **Paths and text** and **Delete**; two objects or
  more, **Combine**; an image, its own actions (crop, rotate, mirrors, reset, dithering, original).
  **More** gathers all the other actions of the selection: Path, Transform, Order, Lock, Construction
  line, Select…
- **Delete all**: right-click in empty space (a question asks you to confirm).
- **Zoom in** (Ctrl++), **Zoom out** (Ctrl+-) and the whole bed (Ctrl+0): the **+** and **−** buttons,
  always visible at the top right of the canvas, right-click in empty space, or the mouse wheel, which
  zooms around the pointer: the point you aim at stays under the mouse, so you reframe while zooming.
- **Fit all pieces** (key **4**: on an AZERTY keyboard, the "' 4" key of the top row, with or without
  Shift, or the 4 of the numeric keypad), next to the **−** and **+** buttons: the zoom adjusts to show
  all the pieces of the scene, with a small margin, even if an object is chosen; on an empty canvas, the
  whole bed.

## Editing nodes (Bézier curves)

A path is made of **nodes** joined by **segments**. Editing its nodes
changes its shape point by point: move a corner, round a curve, add or
remove points.

### Entering and leaving

- **Enter**: a **double-click on a path**, or **Enter** on the selected
  object; or the **Nodes** button (**N**), under the **Select** arrow of the
  left bar, then a click on a path; or **Paths and text › Edit nodes** in the
  editing bar. Text only opens this way with right-click › **Edit nodes**: a
  double-click on text opens its Text window.
- **Leave**: **Enter** or **Esc**, the **Select** arrow (**V**), or choose
  another object (click on the canvas, object list, **Tab**): the changes are
  kept.
- A shape only becomes a path if you change its nodes: leaving without
  changing anything leaves it as it was. The path keeps its name, layer and
  place in the stack, and **Ctrl+Z** gives back the shape. The settings of a
  shape (size, sides, corners) are better changed in the properties, under
  the object list.
- Text whose nodes have been changed can no longer be retyped: the help line,
  under the drawing, warns you.
- In a group, click the object to edit. To melt a combined group into a
  single path: **More › Flatten to path**.
- **Explode into segments** (**Paths and text** menu) cuts a path into
  separate pieces, without going through the nodes.

### Choosing nodes and segments

- A curve shows its real nodes (four for an ellipse): dragging it by a node
  keeps the curve, and a **double-click** on it adds a node without
  distorting it.
- A **click on a node** chooses it (it turns blue) and shows its **curve
  handles**: dragging them changes the curve.
- **Shift + click** adds or removes a node from the choice, a **box** drawn
  in empty space chooses the nodes it contains, **Ctrl + A** chooses them all
  and **L** chooses the whole path under the mouse. Dragging one of them
  moves them together.
- A **click on a segment** (the line between two nodes) chooses it with its
  two nodes: it thickens in blue, and dragging it moves it. **Shift + click**
  chooses several segments.

### Removing, splitting, joining

The right-click offers the actions that apply to the choice; each also has
its key:

- **Del** (or **Ctrl + X**, "dissolve") removes the chosen nodes while
  keeping the shape as well as possible; **X** removes the node with the
  segments touching it: the path opens.
- **Del** on a segment (right-click › **Delete segment**) removes it: a
  closed outline opens at that place, an open path is cut in two there.
- **Dissolve segment** (**Ctrl + X**): its two nodes are removed, the outline
  stays closed and the curve passes as best it can where they were.
- **Split segment…** (**Ctrl + R**): white dots show the nodes to add, at
  regular intervals; the **wheel** adds or removes some, **Enter** adds them
  (without changing the shape), **Esc** cancels.
- Two nodes chosen: **Merge the two nodes** (**M**), in the middle, on the
  first or on the last chosen; **Join the two ends** (**F**) links them with
  a straight line (with a single node chosen, **F** closes its path).
- **Separate into a new object** (**P**): the chosen segments become an
  object of their own.

### Placing to the millimeter and snapping

- The **X** and **Y** fields of the properties show the position of the
  chosen nodes, on the bed: typing a value there places them there. With
  several nodes, a value in **red** is the first one's, the others differ;
  typing one puts them all on it, which lines them up in one go.
- A dragged node **snaps** as when drawing: to other nodes, to middles,
  centers and intersections, then to guides and the magnetic grid; a dotted
  pink line shows that it lines up with another node.
- While dragging, **Shift** keeps it on the horizontal or vertical of its
  start and **Ctrl** turns snapping off; **Alt** while dragging a curve
  handle moves it alone (the node becomes a cusp).
- The **arrows** move the chosen nodes by 1 mm (**Shift**: 10 mm, **Alt**:
  0.1 mm), like objects.

### The Blender keys

**Keys, the same as in Blender**, act on the chosen nodes or segments. The
mouse sets the gesture without a button held down; a click or **Enter**
confirms it, a right-click or **Esc** cancels it:

| Key | Effect |
| --- | --- |
| **G** | move with the mouse; **X** or **Y** then: on one axis only |
| **G** then **G** | slide along the path, straight or curved |
| **S** | bring the nodes closer to or further from their middle; **X** or **Y**: on one axis only |
| **B** | cut a corner between two straight segments; the **wheel** adds points to round it |
| **R** | rotate around the middle of the chosen nodes; **Shift**: in 15° steps |
| **O** | proportional editing: during **G**, **S** or **R**, the neighboring nodes follow smoothly, up to the radius set with the **wheel**; **O** again stops it |
| **E** | extend an open path: a new node starts from the chosen end |
| **F** | join two ends with a straight line; with a single node chosen, close its path |
| **L** | choose the whole path under the mouse |
| **P** | detach the chosen segments into a new object |
| **Ctrl + R** | divide the segment under the mouse (or the chosen segments) |
| **X** | delete: the node goes with the segments touching it, the path opens |
| **Ctrl + X** | dissolve: the node goes, its neighbors stay connected (like **Del** on a node) |
| **M** | merge two neighboring nodes, or two ends: in the middle, on the first or on the last chosen |

A **value typed** during the gesture replaces the mouse: **G X 10** then
**Enter** moves 10 mm to the right, **G Y -5** 5 mm down, **R 45** rotates by
45°, **S 2** doubles the gap and **S X 0** lines the nodes up on the same
vertical.

So the letters **R**, **P**, **E**, **L**, **B**, **M** and **S** don't
choose a tool during node editing: leave it first (**V** or **Enter**).

### Node and segment types

The bar that appears at the top of the canvas during node editing (and the
right-click on a node) changes the chosen nodes, as in Inkscape:

- **Cusp node**: its two handles move separately (an angle);
- **Smooth node**: its handles stay aligned (the curve passes without an
  angle); on a corner, handles appear and round it;
- **Symmetric node**: aligned and of the same length;
- **Auto-smooth**: handles placed according to the neighboring nodes, and
  placed again when they move (dragging a handle by hand makes it a smooth
  node);
- **Segments to lines** or **Segments to curves**: the segments between two
  chosen nodes, or failing that those touching the chosen node;
- **Start point**: the chosen node becomes the point where the laser enters
  the outline.

## Laser view

The **Laser view** switch, at the top right of the canvas (next to the **View** menu), shows over the
drawing what the machine will do, and updates while you draw:

- the line actually followed by the laser on outline layers, in dotted orange: offset by the kerf if
  compensation is on, open at the holding tabs;
- the **cutting order** (a number at the start of each path, inside before outside if the safe order is
  on) and the **direction** (an arrow);
- in red, **geometry problems**, with the reason next to them: object **outside the bed**, **open path**
  on a fill layer (it won't be filled), **detail finer than the laser spot** (a line to fill thinner than
  the spot, a hole to cut smaller than twice the spot: only a burnt dot would be left; spot size in the
  machine settings), **duplicate** object (cut twice), **crossing cut outlines**. Click the object to
  choose it and fix it.

## Organizing

- **Choosing with the mouse**: a **box dragged to the right** (blue) chooses the objects entirely inside
  it; **to the left** (green), those it touches. **Alt + drag** in empty space draws a freehand
  **lasso** (**Shift** adds to the selection). **Alt + click** on an object chooses the one **below** it
  (each click goes down one level, then back to the first). On hover, the object a click would choose
  lights up in blue. **Tab** / **Shift + Tab** go to the next or previous object (Esc empties the
  selection, and Tab then leaves the canvas).
- **More › Select** (or right-click in empty space): the objects of the **same layer**, **same type** or
  **same size** as the selection, **Invert selection** (Ctrl + I), and **open paths** (a line, a badly
  closed outline from a DXF: to check before cutting).
- **Right-click** adapts to what is clicked. On an object or the selection, it stays short (see above);
  the **More** menu of the editing bar only offers what applies to the selection, the less common entries
  tucked into submenus: **Path** (simplify, smooth, offset, stencil bridges, concentric circles, notches,
  make parametric…), **Transform** (size, Transform…, rotation, mirrors, circular array), **Order** and
  **Duplicate** (duplicate, in series, jig); **Combine** also groups Divide and Punch. In empty space,
  right-clicking offers **Add shape**, a guide, **Select**, the zooms and **Delete all**. In node editing,
  only the actions of the clicked node or segment.
- Right-click › **Order**: **Bring to front** (Home), **Bring forward** (Page Up), **Send backward** (Page
  Down), **Send to back** (End). The order matters for a difference.
- **Ctrl + Shift + V** pastes in the same place as the original (Ctrl + V shifts it by 5 mm).
- **Pasting an image copied elsewhere**: a screenshot, an image copied in the browser or in drawing
  software is pasted with **Ctrl + V**. It arrives in the center of the view, on the engraving layer, at
  its original size (shrunk if it goes past the bed). Ctrl + V always pastes what was copied last: a
  Ctrl + C in the editor takes over from the image.
- **Alignment / Distribution**: a row of buttons, under the properties of the selection, aligns objects
  to the left, center, top…, or spreads them at equal intervals (three objects at least). The **⋯** button
  chooses what to align to: **the whole selection** (default), **the first chosen object** (it doesn't
  move, the others come to it) or **the bed** (a single object is enough: on the right of the bed,
  centered…). It also offers to **distribute with a gap** typed in millimeters, horizontally or
  vertically (two objects at least, the leftmost or lowest stays in place).
  With the keyboard: **Ctrl + Alt + arrow** aligns to the matching edge, **Ctrl + Alt + C** centers (Alt +
  arrow alone stays the small move).
- **Snap to grid** (**View › Snapping** menu, with its step) to place objects to the millimeter.
- **Duplicate in series**, **Auto-nesting** and **Placement jig**: the **Arrange** menu of the editing
  bar. These tools and **text along an object** are described in [The tools](outils.md).
- **Circular array…** (**Arrange** menu, or **More › Transform**): copies
  the selection around a circle, like the hours of a clock. Set the
  **Copies (original included)**, the **Radius** (0: around the center of the
  selection), the **Arc covered** (360° for a full turn, less for a fan) and
  **Rotate the copies with the circle**. The original stays at the top, the
  center of the circle is below the selection.
- **Full Screen** to work more comfortably.

## The parametric sketch

For a technical piece (box, bracket, jig), a **sketch** keeps the links between lines: you change a
dimension, and the rest follows.

1. **Starting a sketch**, in two ways:
   - the **Sketch** button of the left bar (or right-click › Add shape › **+ Sketch**) opens an empty
     sketch, with the **Polyline** ready. This button is a toggle: it stays pressed as long as a sketch is
     open, and a second click leaves it. Draw inside with the Polyline (**L**), the Rectangle (**R**), the
     Polygon (**P**) or the Circle (**C**): each shape drawn joins the sketch instead of becoming a
     separate object. A line that starts from a point of the sketch hooks onto it (snapping shows it), and
     a line that is almost horizontal or vertical (within 3°) becomes so. **Esc** goes back to choosing,
     without leaving the sketch; a curve tool (Bézier, ellipse…) closes it. A sketch left empty
     disappears;
   - or draw the piece as usual (straight lines, rectangles, polygons, circles), choose it, then **More ›
     Path** › **Make parametric (sketch)**. Horizontal and vertical lines stay so, and ends that touch
     become a single point. A curved path stays separate.
2. The sketch opens (later: double-click it). A click chooses a point, a line or a circle, **Shift +
   click** adds more. Dragging a point or a line moves it: the sketch is recomputed while keeping its
   constraints.
3. Set the **constraints** on the choice, with right-click or with **Shift** and a letter (letters alone
   stay those of the drawing tools): **Shift + H** horizontal, **Shift + V** vertical, **Shift + P**
   parallel, **Shift + L** perpendicular, **Shift + E** same length (or same diameter), **Shift + M** at
   the middle of a line (a point, or the center of a circle, and a line), **Shift + F** fix a point.
   **Del** removes the constraints of the choice. A constraint that contradicts the others is refused.
4. **D** places a **dimension**: a line (length), two points (distance) or a circle (diameter). Type a
   number or an expression of the parameters, like `largeur` or `2 * epaisseur + 0,1`. Double-clicking a
   dimension changes it.
5. Right-click › **Parameters…**: one parameter per line, for example `epaisseur = 3`. Change to
   `epaisseur = 5`: all the sketches that use it are recomputed. Parameters are saved with the project.

**Colors**: what can still move is **blue**; what the constraints hold entirely takes the color of the
drawing. The bottom bar says how many **degrees of freedom** remain. Fix a point to anchor the sketch on
the bed. **Esc** or **Enter** leaves the sketch.

The sketch is engraved and cut like other objects, on its layer. The transform box moves, rotates and
scales it (dimensions follow the scale).

## The cutting order

The **Safe cutting order** box (*File › Settings › GRBL Configuration*) makes the software engrave before
cutting, and cut the inside of a piece before its outline. Otherwise, a piece already cut loose may move
or fall, and the rest of the job would be shifted. Leave it ticked.

By default, the whole sheet is engraved before the first cut: if the engraving stops, no piece is
finished. The **Engrave and cut piece by piece** box (same page, or the *Duplicate in series* window)
engraves then cuts each piece before moving on to the next, from bottom to top: an interruption only
loses the current piece. A piece is a cut outline, with everything it contains (holes, engravings,
text); whatever is in no piece goes at the end. This choice is saved in the project.

**Following the object list.** The **Engrave in list order** box, under the **Objects** list, makes the job
follow this list from top to bottom: each object is finished before the next one, whatever its layer. Change
the order with the arrows under the list, then generate the G-Code again. The laser view shows the order of the
outlines.

- A group counts as a single object: what it contains keeps the usual order (engraving, then cutting).
- Put the cuts at the bottom of the list. If a move puts a cut before an engraving, the software asks you to
  confirm; **No** puts the object back. A piece cut before what it contains is also reported at launch: it may
  have moved.
- Many objects engraved one by one take longer than the whole layer scanned in one go.

This choice is saved in the project. It replaces **piece by piece**: ticking one unticks the other. Common edges
are then not merged.

## A few use cases

**A wooden keychain with a name**
The outline and the ring hole on the **Cut** layer, the name on the **Engraving** layer. The engraving is
done first, then the piece is cut out.

**A coaster with a logo**
A circle on **Cut**. The imported logo, ungrouped: its solid areas on **Engraving**, its fine outline on
**Marking**, to underline the drawing without digging.

**A box to assemble**
The box generator places the faces on **Cut** and the assembly numbers on **Engraving**. Once you have
mastered the box, disable the engraving of the numbers.

**A series of names**
Prepare one copy (outline in **Cut**, name in **Engraving**), then **Duplicate in series** with the list
of names: one object per name, laid out on the sheet.

**Marking without cutting**
To check a position before cutting an expensive material, temporarily put the outline on **Marking**: the
laser draws a light line instead of going through.

## Command reference

Every command of the editor, with where to find it and its shortcut. A command greyed out in the **F3** search says why it is not possible at that moment (nothing chosen, two objects needed…).

**Tools of the left bar**

| Tool | Key |
| --- | --- |
| Select | **V** |
| Nodes | **N** |
| Polyline | **L** |
| Bézier curve | **B** |
| Rectangle | **R** |
| Polygon | **P** |
| Circle | **C** |
| Ellipse | **E** |
| Measure | **M** |
| Modify | **K** |
| Scissors | **S** |
| + Text | **T** |
| Sketch | |

| Command | Where to find it | Shortcut |
| --- | --- | --- |
| Crop the image | edit bar (image chosen) |  |
| Rotate Image 90° Left | edit bar (image chosen) |  |
| Rotate Image 90° Right | edit bar (image chosen) |  |
| Horizontal Mirror | edit bar (image chosen) |  |
| Vertical Mirror | edit bar (image chosen) |  |
| Reset image settings | edit bar (image chosen) |  |
| Dithering Algorithm | edit bar (image chosen) |  |
| Delete | edit bar | **Del** |
| Generators | edit bar |  |
| Undo | edit bar | **Ctrl+Z** |
| Redo | edit bar | **Ctrl+Y** |
| Edit selection | edit bar |  |
| Rotate 90° | edit bar | **Shift+R** |
| Duplicate | edit bar | **Ctrl+D** |
| Convert to path | edit bar | **Ctrl+Shift+C** |
| Duplicate in series… | edit bar › Arrange |  |
| Circular array… | edit bar › Arrange |  |
| Auto-nesting | edit bar › Arrange |  |
| Placement jig… | edit bar › Arrange |  |
| Union | edit bar › Combine | **Alt++** |
| Difference | edit bar › Combine | **Alt+-** |
| Intersection | edit bar › Combine | **Alt+\*** |
| Exclusion | edit bar › Combine | **Alt+^** |
| Divide | edit bar › Combine | **Alt+/** |
| Cut around… | edit bar › More |  |
| Cut with the line | edit bar › More |  |
| Flatten to path | edit bar › More |  |
| Close shape | edit bar › More |  |
| Lock | edit bar › More |  |
| Construction line (never engraved) | edit bar › More | **X** |
| Resync the text with its object | edit bar › More |  |
| Punch with the top object | edit bar › More › Combine |  |
| Weld overlapping parts | edit bar › More › Path |  |
| Stencil bridges… | edit bar › More › Path |  |
| Concentric circles… | edit bar › More › Path |  |
| Add notches… | edit bar › More › Path |  |
| Make parametric (sketch) | edit bar › More › Path |  |
| Simplify | edit bar › More › Path | **Ctrl+L** |
| Smooth | edit bar › More › Path |  |
| Reverse direction | edit bar › More › Path |  |
| Close gaps… | edit bar › More › Path |  |
| Stroke to path… | edit bar › More › Path |  |
| Grow the outline | edit bar › More › Path | **Ctrl+)** |
| Shrink the outline | edit bar › More › Path | **Ctrl+(** |
| Resize… | edit bar › More › Transform |  |
| Transform… | edit bar › More › Transform | **Ctrl+Shift+M** |
| Scale from measurement… | edit bar › More › Transform |  |
| Flip horizontally | edit bar › More › Transform | **Shift+H** |
| Flip vertically | edit bar › More › Transform | **Shift+V** |
| Explode into segments | edit bar › Paths and text |  |
| Offset outline… | edit bar › Paths and text |  |
| Edit nodes | edit bar › Paths and text | **N** |
| Bend text along the curve | edit bar › Paths and text |  |
| Medal text (top + bottom)… | edit bar › Paths and text |  |
| Union | edit bar › Shift + click (editable group) |  |
| Difference | edit bar › Shift + click (editable group) |  |
| Intersection | edit bar › Shift + click (editable group) |  |
| Exclusion | edit bar › Shift + click (editable group) |  |
| Zoom out | above the drawing | **Ctrl+-** |
| Zoom in | above the drawing | **Ctrl++** |
| Fit all pieces | above the drawing | **4** |
| Align left | Alignment / distribution | **Ctrl+Alt+←** |
| Center horizontally | Alignment / distribution |  |
| Align right | Alignment / distribution | **Ctrl+Alt+→** |
| Align top | Alignment / distribution | **Ctrl+Alt+↑** |
| Center vertically | Alignment / distribution |  |
| Align bottom | Alignment / distribution | **Ctrl+Alt+↓** |
| Distribute horizontally | Alignment / distribution |  |
| Distribute vertically | Alignment / distribution |  |
| Align to the whole selection | Alignment / distribution |  |
| Align to the first chosen object | Alignment / distribution |  |
| Align to the bed | Alignment / distribution |  |
| Distribute horizontally with a gap… | Alignment / distribution |  |
| Distribute vertically with a gap… | Alignment / distribution |  |
| Cusp node | node bar |  |
| Smooth node | node bar |  |
| Symmetric node | node bar |  |
| Auto-smooth | node bar |  |
| Segments to lines | node bar |  |
| Segments to curves | node bar |  |
| Start point | node bar |  |
| Group | right click | **Ctrl+G** |
| Ungroup | right click | **Ctrl+Shift+G** |
| Unlock all | right click |  |
| Edit the sketch | right click |  |
| Show the whole bed | right click | **Ctrl+0** |
| Delete all | right click |  |
| + Sketch | right click › Add shape |  |
| At the centre | right click › Merge the two nodes (in node editing) |  |
| At the first selected | right click › Merge the two nodes (in node editing) |  |
| At the last selected | right click › Merge the two nodes (in node editing) |  |
| Bring to front | right click › Order | **Home** |
| Bring forward | right click › Order | **Page Up** |
| Send backward | right click › Order | **Page Down** |
| Send to back | right click › Order | **End** |
| Same layer | right click › Select |  |
| Same type | right click › Select |  |
| Same size | right click › Select |  |
| Invert selection | right click › Select | **Ctrl+I** |
| Open paths | right click › Select |  |
| Exit node editing | right click (in node editing) |  |
| Delete segment (opens the path) | right click (in node editing) | **Del** |
| Dissolve segment (removes its two nodes) | right click (in node editing) | **Ctrl+X** |
| Split segment… (wheel: number of nodes, Enter: confirm) | right click (in node editing) | **Ctrl+R** |
| Delete node (opens the path) | right click (in node editing) | **X** |
| Dissolve node (keeps the shape) | right click (in node editing) | **Ctrl+X** |
| Join the two ends | right click (in node editing) | **F** |
| Separate into a new object | right click (in node editing) | **P** |
| Horizontal | right click (in a sketch) | **Shift+H** |
| Vertical | right click (in a sketch) | **Shift+V** |
| Parallel | right click (in a sketch) | **Shift+P** |
| Perpendicular | right click (in a sketch) | **Shift+L** |
| Equal length (or equal diameter) | right click (in a sketch) | **Shift+E** |
| At the middle of the line | right click (in a sketch) | **Shift+M** |
| Fix the point | right click (in a sketch) | **Shift+F** |
| Dimension… | right click (in a sketch) | **D** |
| Remove the constraints of the selection | right click (in a sketch) | **Del** |
| Parameters… | right click (in a sketch) |  |
| Leave the sketch | right click (in a sketch) |  |
| Copy | keyboard | **Ctrl+C** |
| Cut (to the clipboard) | keyboard | **Ctrl+X** |
| Paste | keyboard | **Ctrl+V** |
| Paste in place | keyboard | **Ctrl+Shift+V** |
| Select the next object | keyboard |  |
| Select the previous object | keyboard |  |
| Centre horizontally and vertically | keyboard | **Ctrl+Alt+C** |
| Rotate 15° to the left | keyboard | **[** |
| Rotate 15° to the right | keyboard | **]** |
