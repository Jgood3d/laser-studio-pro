"""State and position of the machine, received from the engraver.

Usage:

    from laser_studio.ui.machine.status import AxisPositionRow, MachineStateView

    state = MachineStateView()          # in the Connection panel
    state.unlock_requested.connect(engraver.unlock)
    state.set_state("Idle")
    position = AxisPositionRow()        # at the bottom of the control panel
    position.set_position(12.5, 30.0, 0.0)
"""

from laser_studio.ui.machine.status.position import AxisPositionRow
from laser_studio.ui.machine.status.state import MachineStateView

__all__ = ["AxisPositionRow", "MachineStateView"]
