""""Job position on the bed" frame: origin of the reference and offset, bound to the JobPlacement model.

Usage:

    from laser_studio.ui.machine.job_position import JobPositionBox

    box = JobPositionBox()
    box.bind_placement(placement)
"""

from laser_studio.ui.machine.job_position.box import JobPositionBox

__all__ = ["JobPositionBox"]
