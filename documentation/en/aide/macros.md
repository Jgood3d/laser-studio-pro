# Macros

A macro sends a few lines of G-code with one click: move the head by 20 mm, go back to the machine
origin, turn on a low-power pointer… Its buttons appear under the job actions (framing, origin, repeat),
in the **Jobs** frame of the **Engraver** panel, next to the jog. They can also be prepared with the
engraver unplugged.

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
    confirm: true
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

Each macro has a `name` (required) and a `gcode` (at least one line). The other fields are optional:

| Field | Role |
|-------|------|
| `tooltip` | the tooltip text of the button |
| `confirm` | `true`: ask for confirmation before sending |
| `machines` | the machine profiles where the macro appears (all if absent) |

The `gcode` is written as a block (`|`, one command per line) or as a list. The data folder is shown on
the "Données" line of the [diagnostic log](journal-de-diagnostic.md).

If the file is badly written (invalid YAML, macro without a name or without G-code), the editor says so
when it opens, with the number of the macro or line at fault. The file is only replaced if you save new
macros: fix it by hand first if you want to keep it.

> **Caution**: in G91 (relative moves), remember to go back to G90 at the end of the macro, otherwise the
> next job would start off in the wrong place.

With an engraver connected to a **Laser Studio Compagnon**, macros go through the Compagnon and require a
computer paired as administrator: see [The tools](outils.md#console-grbl-settings-and-macros).
