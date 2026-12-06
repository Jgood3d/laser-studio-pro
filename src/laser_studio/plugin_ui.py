"""Aides Qt pour les fenêtres des plugins : avec plugin_api.py, les seuls modules de laser_studio qu'un plugin
importe (tests/test_tool_plugins.py le vérifie). Une aide de l'application dont un plugin a besoin est ajoutée
ici plutôt qu'importée directement : la liste dit ce que l'application s'engage à garder.
"""
from laser_studio.models.layers import layer_label
from laser_studio.ui.app.theme import theme_color
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin

__all__ = ["double_spin", "int_spin", "layer_label", "theme_color"]
