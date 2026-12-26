""""GRBL configuration" page: laser command, overscan, start and end G-Code, full GRBL settings.

Usage:

    from laser_studio.ui.settings.grbl_config import GrblConfigPage

    page = GrblConfigPage()
    page.read_settings_requested.connect(self.read_grbl_settings)
"""

from laser_studio.ui.settings.grbl_config.page import GrblConfigPage

__all__ = ["GrblConfigPage"]
