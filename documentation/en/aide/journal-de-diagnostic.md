# The diagnostic log

When something does not work (the engraver does not connect, an engraving stops, the software starts
badly), the **diagnostic log** shows what happened. Attached to a request for help, it saves a lot of time.

## Opening and sending it

1. Open **Help › Diagnostic log…**, if possible right after the problem, without closing Laser Studio Pro
   in between.
2. Click **Copy**: "Log copied: paste it into your message." appears at the bottom.
3. Paste the text into your message to the support (see [Getting help](../obtenir-de-l-aide.md)).

**Refresh** reads the log again (after a new connection attempt, for example), **Close** closes the window.
The log opens on its last lines.

## What it contains

At the top, your installation:

- the version of Laser Studio Pro;
- the system, the version of Python, Qt and PyQt;
- the type of installation (standalone executable, or sources and Python package);
- the program folder ("Programme" line) and the **data folder** ("Données" line): this is where the
  automatic backup, the queue, the engraving history and the [macros](macros.md) are kept;
- the system language and the active launch options.

The log itself is partly written in French, whatever the language of the interface: the support reads it.

Then the last messages of the session (the last 3,000 lines at most): the start of the software, the
attempts to connect to the engraver and its answers, the queue, the sending of the G-Code, the cuts of the
serial port.

It contains neither your drawings nor your files. The personal data that some engravers send when
connecting (Wi-Fi password and name, IP and MAC addresses) and your user name in file paths are replaced by
stars.

The log stays in memory: it starts from zero each time Laser Studio Pro is launched. So copy it **before**
quitting the software.

## After an error or a crash

If an unexpected error occurs, Laser Studio Pro keeps running and shows an **Unexpected error** window,
without blocking your work: save your project to be safe, then click **Copy report** and paste it into your
message to the support. The **Diagnostic log…** button opens the full log. If several errors follow one
another, only one window is shown.

If Laser Studio Pro closed abruptly, a window says so at the next launch, with the same **Copy report**
button.

Even without the detailed log, two files stay in the **data folder** ("Données" line of the log), from one
launch to the next:

- `errors.log`: the warnings and errors, without personal data; it never exceeds 1 MB and the three
  previous ones are kept (`errors.log.1` to `errors.log.3`);
- `crash_trace.previous.log`: what was recorded at the last crash, your user name hidden
  (`crash_trace.log` for the current session).

If the support asks for them, attach them to your message.

## The detailed log

For a difficult problem, the support may ask you for the detailed log. Start Laser Studio Pro with the
environment variable `LASER_STUDIO_DEBUG=1`, for example from a terminal on Linux:

```bash
LASER_STUDIO_DEBUG=1 laser-studio-pro
```

The messages are then also shown in the terminal, and a `gravure_debug.log` file, in the data folder, also
keeps each line sent to the engraver and each of its answers. This file is rewritten at each launch. The
"Options" line of the diagnostic log shows `LASER_STUDIO_DEBUG` when this mode is on.

This file can be long: send it as an attachment rather than pasting it into the message, and read it over
before sharing it.
