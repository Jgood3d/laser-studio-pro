"""Camera assistants (lens calibration, alignment on the bed) and live view; the settings page is
ui/settings/camera_page.py.
"""
from laser_studio.ui.dialogs.camera.lens_wizard import LensCalibrationWizard
from laser_studio.ui.dialogs.camera.align_wizard import WorkspaceAlignmentWizard

__all__ = ["LensCalibrationWizard", "WorkspaceAlignmentWizard"]
