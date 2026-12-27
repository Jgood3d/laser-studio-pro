# Several engravers in parallel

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

When the queue comes from a drawing spread over several plates, it stops after each one: the tab shows
**Change the material**. Place the new sheet, then click **Material in place: continue**; nothing starts without
this click. If you stop the queue at that moment, only the plates left to engrave stay in it.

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
