# 3. Set up your engraver, once and for all

These settings are made **only once** per machine. After that, you leave them alone.

## 3.1 Choose your machine from the catalog

In **First steps**, click **Open the catalog** (or **File › Settings… › Engraver Settings › From the
catalog…**).

![The machine catalog: brand, model, and what the manufacturer publishes](images/02-catalogue-des-machines.png)

1. Find your brand and model (the search box at the top helps).
2. Check the work area shown on the right.
3. Click **Create the profile**.

Your engraver isn't in the list? No problem: in **Engraver Settings**, click **+ New machine** and enter
the **width** and **depth** of the work area yourself (from the manufacturer's documentation) and the
**spot size**.

![Engraver Settings: profile, work area dimensions, spot size](images/03-parametres-du-graveur.png)

> **The spot size** is the diameter of the laser's point of light once properly focused (often 0.08 to
> 0.1 mm for a diode). Laser Studio Pro uses it to suggest the right number of lines per millimeter
> when engraving.

## 3.2 Connect to the engraver

1. **Switch the engraver on** and plug it into the computer over **USB**.
2. In **First steps**, click **Connect**. The **Engrave** step opens, with the **Engraver** panel at the
   bottom of the window; you can also choose the port there and click **Connect**. This panel only
   appears under **Engrave**: **Ctrl+J** unfolds or folds it. On a small screen (window less than 850
   pixels high, for example a laptop set to 125 or 150 %), it stays folded when you open **Engrave**
   to leave room for the preview; it unfolds by itself on connection, during an engraving, on an alarm
   or when you click the status badge.
3. When the connection succeeds, the engraver's state shows in the panel: **Idle**. At the top of the
   window, a badge says **Connected**, and the red **Emergency stop** button appears next to it.

![Engraver connected: the Engrave step, with the bottom panel (connection, manual moves, "Idle" state)](images/05-graveur-connecte.png)

**The port doesn't show up?**

- On **Windows**, the USB driver for the engraver's board may be missing (often a "CH340" or "CP210x"
  driver, supplied by the manufacturer). The **Port not showing up?** button (next to the port list)
  explains what to install.
- On **Linux**, your user must belong to the `dialout` group: `sudo usermod -aG dialout $USER`, then log
  out and back in.
- Try another USB cable: some cables only charge and do not carry data.

On connection, Laser Studio Pro reads the engraver's configuration and warns you if an important
setting is a problem (laser mode disabled, no homing…).

## 3.3 Home the machine (or do without)

**Homing** sends the head against its stops (the "limit switches") so that it knows its exact position.
That is what guarantees that a piece placed in the corner of the bed will be engraved in the corner of
the bed.

- Your engraver has limit switches: click **Home** (in First steps, on the house icon of the Engraver
  panel, or on **Home** in the **Launch** block of the **Engrave** step). The head moves to its origin,
  then stops. Do it **every time you power on**.
- Your engraver **has no limit switches**: the software detects it on connection and tells you
  ("homing not supported"). It then never sends the homing command. Simply move the head by hand to
  the front left corner before switching the engraver on: that will be the origin.

## 3.4 The GRBL configuration

Your engraver runs **GRBL**, a small program that receives the movement orders. Its settings are in
**File › Settings… › GRBL Configuration**.

![GRBL Configuration: laser command, maximum power, overscan, start and end G-Code](images/04-configuration-grbl.png)

To begin, with the engraver connected, click **Read from machine** (**Full GRBL settings ($$)** frame):
the software fetches the machine's real settings. Then check that **Maximum S value ($30)** matches the
`$30` setting that was read (often 1000): it is used to compute power percentages.

Leave the other settings at their defaults as long as everything works:

- **M4 laser command** (dynamic power): the power follows the actual speed, so corners are not burnt.
  It is the right choice for a diode.
- **Safe cutting order**: ticked. The software engraves before cutting, and cuts the inside of a piece
  before its outline, so that nothing moves along the way.

## 3.5 Focusing

The laser must be at the **right height** above the material: that is what gives a fine point and a
sharp engraving. Each engraver has its own method (supplied spacer, knob, distance given in the manual):
follow the manufacturer's, and **do it again every time the material thickness changes**. A blurry or
wide engraving almost always comes from forgotten focusing.

## 3.6 Framing: check the position before engraving

Before each engraving, **frame**: the head goes around the job with the laser barely on (0.5 % power),
just enough to see the light point without marking the material.

- **F6**, or the **Frame** button of the **Launch** block (**Engrave** step): the rectangle that
  contains the whole job.
- **Shift+F6**: the closest outline around each piece, useful for a round or cut-out shape.

If the piece goes past the edge of the material, move the material (or the job) and frame again. The
light point doesn't show? Raise **Framing power** in the GRBL Configuration (1 or 2 % is enough on some
diodes).
