"""Direct console: sending of a GRBL command typed by hand.

Usage:

    from laser_studio.ui.machine.console import DirectConsolePanel

    panel = DirectConsolePanel()
    panel.command_submitted.connect(engraver.send_console_command)
"""

from laser_studio.ui.machine.console.panel import DirectConsolePanel

__all__ = ["DirectConsolePanel"]
