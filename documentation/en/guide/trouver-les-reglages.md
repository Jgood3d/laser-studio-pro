# 5. How to find the right settings for a material

**Example: you want to engrave birch boards, and you don't know what power to choose.**

The safe method is the **test matrix**: the software engraves a grid of small squares, each with a
different power and speed. You look at the result and choose.

![The test matrix: power and speed ranges, size and spacing of the squares](images/07-matrice-de-test.png)

1. Open **Tools › Test matrix**.
2. Choose a **power range** (**Minimum power** and maximum power, for example from 10 to 60 %) and a
   **speed range** (for example from 1,000 to 4,000 mm/min). The squares are labeled with their values.
3. Click **GENERATE TEST MATRIX**: the **Engrave** step opens and shows the matrix.
4. Put a **scrap of the same material** on the bed, focus (§ 3.5) and frame (**Frame** in the
   **Launch** block, or F6).
5. Click **Start** and **stay next to the machine**.
6. Look at the result:
   - for **engraving**, pick the nicest square: dark without being burnt, with sharp edges;
   - for **cutting**, look for the fastest speed that cuts cleanly through (turn the scrap over to
     check);
   - for **marking**, the lowest power that leaves a clearly visible line.
7. Copy the power and speed of that square into the matching layer (**Configure** step), in your
   material.

> **Tip**: the matrix can also engrave a piece of your own image in each square. It is the best way to
> choose the settings for a photo.
