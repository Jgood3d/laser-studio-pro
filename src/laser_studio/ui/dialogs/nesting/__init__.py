"""Settings window of automatic nesting.

Usage:

    from laser_studio.ui.dialogs.nesting import NestingDialog

    dialog = NestingDialog(self, bed_w_mm, bed_h_mm, n_selected, n_total)
"""

from laser_studio.ui.dialogs.nesting.dialog import NestingDialog

__all__ = ["NestingDialog"]
