# 9. During the engraving (pause, stop, resume)

Each engraving you start has its own tab, next to **Engrave**: the preview, the progress, and the
**Pause**, **Stop** and **Emergency stop** buttons. During an engraving, a **Pause** button also appears
at the top of the window, left of the emergency stop, whatever page is shown.

When an engraving ends without error, its tab shows **The engraving finished successfully.** Click
**OK**: the tab closes and the engraver is free for the next engraving.

| I want to… | I do… |
|---|---|
| Pause (put the material back in place, check something) | The **Pause** button at the top of the window: it pauses all running engravings and becomes **Resume**; a second click resumes them. Or **Pause** in the engraving's tab. |
| Stop right now (flame, mistake, wrong position) | **F9**, or the red **Emergency stop** button at the top of the window: it stops all engravings |
| Resume an interrupted job (emergency stop, power cut, error) | In the engraving's tab, **Resume from Engrave**, then follow the **Launch** block up to **Resume the job** (or **F8**) |

**Resuming after a stop.** After an emergency stop, the engraver goes into **alarm**: for safety, it no
longer knows its position. In the tab of the stopped engraving, click **Resume from Engrave**: the tab
closes and the **Engrave** step opens. The **Launch** block guides you in order: **Unlock**, **Home**
(homing, if your engraver has limit switches), then **Resume the job**. The head comes back, laser off,
to the exact point where it stopped, and the job continues without going over anything twice. Don't
move the piece in the meantime.

![After an emergency stop: the Launch block offers Unlock, and reminds you that an interrupted job is waiting](images/13b-reprise-dans-graver.png)

Did you change a setting after the stop (the brightness of the photo, the power of a layer…)? The big
button then starts a **new engraving**, from the beginning, with the new settings. **Resume the job** is
still offered just below: it restarts from the stopping point, with the previous settings.

Several engravings at the same time (several engravers)? Their tabs are grouped behind a single
**Engravings (N)** button: its menu gives the progress of each one and opens its tab.
