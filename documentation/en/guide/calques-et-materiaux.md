# 4. Understanding layers and materials

Two ideas work together, in the **Configure** step:

- the **layers** say **what to do**: engrave, cut or mark;
- the **material** says **how hard**: you don't cut 3 mm plywood like leather.

![The Configure step: one layer per action, with its power, speed and passes for the chosen material](images/06-calques-et-materiaux.png)

**The three base layers**

| Layer | Color | What the laser does |
|---|---|---|
| **Engraving** | blue | Fills areas, line by line (photos, solid text, logos) |
| **Cut** | red | Follows outlines at high power and low speed, to go through the material |
| **Marking** | green | Follows outlines at low power: a fine line, without digging |

Each element of your job sits on a layer, and its color on screen tells you what the laser will do with
it. Layers run from top to bottom: engraving first, cutting last.

**A layer's settings**

- **Power (%)**: the strength of the laser. The higher it is, the darker and deeper the mark.
- **Speed (mm/min)**: the speed of the head. The slower it is, the longer the laser stays in one place,
  so the more it burns.
- **Passes**: how many times the laser goes over it. To cut thick material, two medium passes are often
  better than a single very slow one.

These settings, with the **mode** and the **Active** box, are in the layer list. Click a layer: the
right-hand pane shows its other settings, only those used in its mode (line spacing for engraving,
tabs for cutting…). As a beginner, you don't need to touch them.

**The material**

At the top of the tab, the **Material profile** list offers starting materials. It is the same choice as
the **Material** list of the **Prepare** step: changing one changes the other, and the material is saved
with the project. The materials offered: plywood 3 mm, MDF 4 mm, acrylic 3 mm, slate, leather 2 mm…
Choosing a material changes the power, speed and passes of all layers at once; your drawing does not
change. These values are **starting points**: every laser is different, and the next chapter explains
how to find yours.

On the **Prepare** canvas, drawings keep the color of their layer (a photo shows in the colors of its
image preset, see chapter 6); it is the **Engrave** preview that shows the whole engraving in the
colors of the material.

Create your own materials with the **New Profile** button (the first icon to the right of the list):
"Bamboo 4 mm", "Leather from my supplier"… Give it a name, the color of the material and the color of
the engraving, so that the **Engrave** preview looks like it. Your settings are saved there
automatically, machine by machine.
