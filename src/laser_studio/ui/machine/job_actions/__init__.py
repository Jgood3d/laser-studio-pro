"""Panel of the job actions: framing, zero, go to zero, repeat.

Usage:

    from laser_studio.ui.machine.job_actions import JobActionsPanel

    panel = JobActionsPanel()
    panel.frame_requested.connect(engraver.frame)
"""

from laser_studio.ui.machine.job_actions.panel import JobActionsPanel

__all__ = ["JobActionsPanel"]
