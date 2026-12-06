"""Onglet « Gravure en relief » : image source, carte du relief et réglages des couches.

Utilisation :

    from laser_studio.ui.tabs.relief import build_relief_tab

    tab, relief = build_relief_tab(job, machine, dialogs, image_actions, parent)
"""

from laser_studio.ui.tabs.relief.builder import build_relief_tab
from laser_studio.ui.tabs.relief.tab import ReliefTab

__all__ = ["ReliefTab", "build_relief_tab"]
