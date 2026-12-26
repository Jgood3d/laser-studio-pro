""""Layers" tab: list of the layers and of their laser settings.

Usage:

    from laser_studio.ui.tabs.layers import LayersTab

    tab = LayersTab(layer_manager, focal_getter=lambda: 0.1)
    tab.layers_changed.connect(canvas.items.refresh)
"""

from laser_studio.ui.tabs.layers.tab import LayersTab

__all__ = ["LayersTab"]
