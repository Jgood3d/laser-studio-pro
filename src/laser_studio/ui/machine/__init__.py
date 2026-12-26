"""Panels of the machine, under the tabs: control, job actions…

Usage:

    from laser_studio.ui.machine import MachinePanel

    panel = MachinePanel(ports_model, max_speed=6000)
    panel.jog_panel.jog_requested.connect(engraver.jog)
"""

from laser_studio.ui.machine.panel import MachinePanel

__all__ = ["MachinePanel"]
