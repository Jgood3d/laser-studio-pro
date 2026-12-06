"""Assistants de la caméra (calibration optique, alignement sur le plateau) et vue en direct ; la page de réglages
est ui/settings/camera_page.py."""
from laser_studio.ui.dialogs.camera.lens_wizard import LensCalibrationWizard
from laser_studio.ui.dialogs.camera.align_wizard import WorkspaceAlignmentWizard

__all__ = ["LensCalibrationWizard", "WorkspaceAlignmentWizard"]
