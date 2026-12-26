"""Measure of the opening time of the Studio window.

"+1.23 s message" lines in `stencil_studio_timing.log` (temporary folder) and on the standard output, counted
from the click on the menu.
"""
import os
import tempfile
import time

_T0 = [None]


def restart():
    """Reset the counter (click on the menu)."""
    _T0[0] = None


def log(msg):
    """Record a timing message.

    Args:
        msg: Text of the step.
    """
    now = time.perf_counter()
    if _T0[0] is None:
        _T0[0] = now
    line = f"+{now - _T0[0]:6.2f} s  {msg}"
    try:
        print("[stencil] " + line, flush=True)
    except Exception:
        pass
    try:
        with open(os.path.join(tempfile.gettempdir(), "stencil_studio_timing.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
