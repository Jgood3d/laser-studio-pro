# GRBL errors and alarms

The engraver answers each line Laser Studio Pro sends it. When something goes wrong, it answers with a
code: `error:N` (a refused line) or `ALARM:N` (the machine puts itself in a safe state). This page says
what each code means and what to do.

The codes below are those of **GRBL 1.1**, the version of most diode engravers. Variants (grblHAL, ESP32
boards, some manufacturers' own firmware) usually keep the same numbers, but may add more: when in doubt,
the manufacturer's manual is the reference.

## Where to see the message?

- In the **Engrave** step, bottom panel, **Console / G-Code** tab: each answer from the engraver is
  written there. An error during an engraving appears as `!!! ERREUR GRBL : error:N` (this console line
  is in French in every language).
- The status badge, at the top of the window, and the **Engraver** panel show **Alarm** when the engraver
  is in alarm.
- **Help › Diagnostic log…** keeps track of connections and errors, to attach to a
  [help request](../obtenir-de-l-aide.md).

## What Laser Studio Pro does

**An error (`error:N`) during an engraving** stops the job: Laser Studio Pro pauses the engraver then
resets it, so that it doesn't run the lines already sent (the engraver keeps a small buffer of lines in
advance). The message `>>> GRBL error: machine stopped` says so in the console. The head position may
then be lost: a new homing is offered before the next engraving, and **Resume the job** (or **F8**) lets
you restart from the stopping point ([During the engraving](../guide/pendant-la-gravure.md)).

**An alarm (`ALARM:N`)** locks the engraver: it refuses any move and any G-Code until it is unlocked.
Laser Studio Pro also refuses to send a job or move the head, and the **Launch** block of **Engrave**
offers **Unlock** (the `$X` command), then **Home** (homing). Unlocking always stays a deliberate action:
an alarm may point to a real mechanical problem. **Look at the machine before unlocking.**

Laser Studio Pro also avoids some errors before they happen: for example, if your engraver has no
homing (`$22=0`), the **Include $H (homing at start)** box is unticked and grayed out, so that GRBL
doesn't refuse the job with `error:5`.

## Alarms

| Code | What it means | What to do |
|---|---|---|
| `ALARM:1` | **Limit switch hit** during a move (hard limits). The position is probably lost. | Check that nothing is blocking the head and that the job fits on the bed, then **Unlock** and home again. |
| `ALARM:2` | **Soft limits**: the requested move goes outside the work area known to the engraver. The position is kept. | The job goes past the bed: check its position in **Engrave** and the bed size in the **Engraver Settings**. Then **Unlock**. |
| `ALARM:3` | **Reset during a move** (emergency stop, reset). The position is probably lost. | This is normal after an **emergency stop (F9)**. **Unlock**, then homing, then **Resume the job** if needed. |
| `ALARM:4` | Probe: it was not in the expected state at the start. | Concerns machines with a probe (rare on a laser engraver). Check the probe and its wiring. |
| `ALARM:5` | Probe: it touched nothing within the planned travel. | As above. |
| `ALARM:6` | Homing interrupted by a reset. | Start homing again without interrupting it. |
| `ALARM:7` | Homing interrupted: safety door open. | Close the lid or the door, then start homing again. |
| `ALARM:8` | Homing: the head failed to pull off the limit switch. | Check the switch and its cable. The `$27` setting (pull-off distance) may be too low. |
| `ALARM:9` | Homing: **limit switch not found** within the search distance. | Check the switches and their cables. An engraver **without limit switches** cannot home: disable it (see [Set up your engraver](../guide/regler-le-graveur.md), § 3.3). |

## The most common errors

| Code | What it means | What to do |
|---|---|---|
| `error:1` | A line doesn't start with a command letter. | Often a G-Code from another program, or text typed in the console. Check the file; with a Laser Studio Pro G-Code, recompute it. |
| `error:2` | Badly written or missing number. | As above. |
| `error:3` | `$` command unknown to this engraver. | The command typed in the console doesn't exist on this firmware. |
| `error:5` | **Homing disabled** on this engraver (`$22=0`), but a homing (`$H`) was requested. | Untick **Include $H** in **File › Settings… › GRBL Configuration**, or enable homing (`$22=1`) if the machine has limit switches. |
| `error:8` | `$` command refused: the engraver is not idle (engraving in progress, pause). | Wait for the end of the job, or stop it, before reading or writing the settings. |
| `error:9` | **G-Code refused: the engraver is in alarm** (or jogging). | **Unlock** or home the machine, then start again. |
| `error:15` | Jog move beyond the limits of the bed. | Move the head less far, or home so that the engraver knows its position. |
| `error:20` | G-Code command not supported. | Often a G-Code meant for another machine (milling machine, 3D printer). |
| `error:22` | Feed rate (`F`) not set. | Incomplete G-Code file: recompute it, or add a speed. |
| `error:33` | Invalid move target (often a badly defined arc). | Recompute the G-Code; if the file comes from elsewhere, make it again in its original software. |

## Other error codes

These rarely appear with a G-Code produced by Laser Studio Pro. They most often point to a file from
another program, a command typed by hand, or a board setting.

| Code | What it means |
|---|---|
| `error:4` | Negative value where only a positive value is allowed. |
| `error:6` | Motor step pulse too short (`$0` below 3 µs). |
| `error:7` | The board's memory (EEPROM) could not be read: settings reset to defaults. Read and check the configuration again (**Read from machine**). |
| `error:10` | Soft limits impossible without homing enabled. |
| `error:11` | Line too long. |
| `error:12` | Step rate too high (above 30 kHz): speed too high for this setting. |
| `error:13` | Safety door open. |
| `error:14` | Startup or build info line too long for the memory. |
| `error:16` | Badly formed jog command. |
| `error:17` | Laser mode impossible: the power output (PWM) is not available. |
| `error:21` | Two incompatible commands on the same line. |
| `error:23` | Integer value expected. |
| `error:24` | Two commands that both require axes on the same line. |
| `error:25` | Same word repeated on a line. |
| `error:26` | Axes expected but missing. |
| `error:27` | Invalid line number. |
| `error:28` | A value required by the command is missing. |
| `error:29` | G59.x work coordinate system not supported. |
| `error:30` | G53 is only allowed with G0 and G1. |
| `error:31` | Axes present without a command that uses them. |
| `error:32` | Arc without an axis in the chosen plane. |
| `error:34` | Invalid arc radius. |
| `error:35` | Arc without offset in the chosen plane. |
| `error:36` | Values present but unused on the line. |
| `error:37` | Tool length offset not assigned to the right axis. |
| `error:38` | Tool number too large. |

## The engraver doesn't answer at all?

This is not a GRBL code: the badge shows **Not responding**, or the connection fails. See
[Compatible engravers](graveurs-compatibles.md#tester-son-graveur) (port, link speed, another program
using the port) and [It doesn't work, what now?](../guide/depannage.md).

*Source of the codes: the public GRBL 1.1 documentation (gnea/grbl project, files
`error_codes_en_US.csv` and `alarm_codes_en_US.csv`), reworded.*
