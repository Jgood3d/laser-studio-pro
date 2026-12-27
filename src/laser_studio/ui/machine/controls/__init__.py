"""Control panel: moves (jog), homing, real time commands.

Usage:

    from laser_studio.ui.machine.controls import JogControlPanel

    panel = JogControlPanel(max_speed=6000)
    panel.jog_requested.connect(engraver.jog)
"""

from laser_studio.ui.machine.controls.panel import JogControlPanel

__all__ = ["JogControlPanel"]
