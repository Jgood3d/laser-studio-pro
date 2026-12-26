# 10. It doesn't work, what now?

**The engraver's port doesn't show up in the list.**
See § 3.2: USB driver on Windows, `dialout` group on Linux, USB data cable.

**The engraving stops right after it starts, with an error message.**
Look at the **Console / G-Code** tab of the bottom panel (**Engrave** step): the engraver's answer is
written there (`error:…` or `ALARM:…`). An alarm after a move often means the job goes outside the work
area: check the bed size in the Engraver Settings and the position of the job in the **Engrave** step.
The meaning of each code is explained on the page [GRBL errors and alarms](../materiel/erreurs-grbl.md).

**The engraver is in "Alarm".**
Home the machine, or click **Unlock** (in the **Launch** block of **Engrave**, or in the Engraver
panel). An alarm sometimes points to a real problem (limit switch hit, a knock): look at the machine
before unlocking.

**The Launch block's button doesn't offer Start.**
It says what is missing: engraver to connect, homing to do, framing to do, computation in progress… If
the computation stops (nothing to engrave, objects on a disabled layer), the reason shows in red in the
block, with a button to the page where you can fix it.

**The engraving is shifted on the material.**
Home the machine after each power-on, and frame (F6) before each engraving.

**The engraving is too light.**
Lower the speed or raise the power of the layer, in small steps. Also check the focus.

**The engraving is burnt, black, with blurry edges.**
Raise the speed or lower the power. A wide, blurry engraving often comes from the focus.

**The cut doesn't go through.**
Add a pass to the **Cut** layer, or lower its speed. Check the focus: for cutting, it matters even more.

**A message mentions "G-Code out of date", or the button says "Recalculate the G-code".**
You changed the drawing or a setting since the last computation. Open **Engrave**: the G-Code is
recomputed there by itself. Don't worry: a G-Code that no longer matches the drawing is never sent to
the engraver.

**I can't find a command.**
Press **F3** and type a few letters of its name: the list says where it is and gives its shortcut.

**I need more details.**
The full help opens in your browser with the **F1** key: every tab and every tool is described there.
