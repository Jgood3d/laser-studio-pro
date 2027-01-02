"""Qt helpers for the plugin windows: with plugin_api.py, the only modules of laser_studio a plugin imports
(tests/test_tool_plugins.py checks it). An application helper a plugin needs is added here rather than imported
directly: the list says what the application commits to keeping.

import_names(window): asks for a CSV and the column, returns the list of first names (or None); add_csv_button
makes it a button under a "one first name per line" field. Section (collapsible form, toggled signal, "•" after
the title through set_modified),
ChoiceButtons (exclusive choice as buttons, read like a QComboBox) and with_slider(field) (slider next to a numeric
field), Alert(form) (amber alert under a section, with the button that fixes it) and FontRow(settings) (font + Bold
+ Italic, "font", "bold", "italic" keys): the bricks of a settings column. PlanAnd3DTabs(plan, 3D view, build):
Plan / 3D tabs, the 3D built only when looked at. LayerPicker(layers, role, kept layer): list of the destination
layer ("cut" / "engrave"), which remembers the last layer chosen by hand, common to all tools. PageState(page,
reset_tip): optional contract of a page with the generators window ("Importer" (import) enabled, its text, state or
error in the common footer); with a reset_settings() method, "Réinitialiser" (reset) of the common footer. A page
following it has no buttons of its own (see ui/dialogs/generators/page_state.py). Plate3DView (3D view alone:
rotation, wheel, material, PNG export; drawing order and grain optional, for the box) and Plate3DPanel (the view
with material, thickness and export). warning_color(background): amber of the warnings, readable on this background
(preview: what will fall off when cutting). ZoomablePreview (zoomable preview: buttons, wheel, drag, double click)
and PreviewPane(preview) (legend in chips, zoom, dimensions line, deferred "Calcul…" (computing…)): the common
preview area. NoticeBar(button text) (message above a page, which never blocks) and QuietCall (question asked to the
network in a thread nobody waits for).
"""
from laser_studio.models.layers import ENGRAVE_MODE, layer_label
from laser_studio.ui.app.theme import theme_color, warning_color
from laser_studio.ui.dialogs.generators.page_state import PageState
from laser_studio.ui.fonts import TEXT_FONT
from laser_studio.ui.utils import palette_icon, zoom_shortcuts
from laser_studio.ui.widgets.csv_import import add_csv_button, import_names
from laser_studio.ui.widgets.font_combo import FontComboBox
from laser_studio.ui.widgets.form_controls import Alert, ChoiceButtons, FontRow, PlanAnd3DTabs, Section, with_slider
from laser_studio.ui.widgets.layer_picker import LayerPicker
from laser_studio.ui.widgets.notice_bar import NoticeBar
from laser_studio.ui.widgets.plate_3d_view import Plate3DPanel, Plate3DView, texture_from_pil
from laser_studio.ui.widgets.background_preview import BackgroundPreview
from laser_studio.ui.widgets.preview_pane import PreviewPane, ZoomablePreview
from laser_studio.ui.widgets.quiet_call import QuietCall
from laser_studio.ui.widgets.scroll_fit import fit_scroll_width
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin
from laser_studio.ui.widgets.zoomable_graphics_view import ZoomableGraphicsView

__all__ = ["ENGRAVE_MODE", "TEXT_FONT", "Alert", "ChoiceButtons", "FontComboBox", "FontRow", "LayerPicker",
           "NoticeBar", "PageState", "PlanAnd3DTabs", "Plate3DPanel", "Plate3DView", "BackgroundPreview", "PreviewPane",
           "QuietCall", "Section",
           "ZoomablePreview",
           "ZoomableGraphicsView",
           "add_csv_button", "double_spin",
           "fit_scroll_width", "import_names", "int_spin", "layer_label", "palette_icon", "texture_from_pil",
           "theme_color", "warning_color", "with_slider", "zoom_shortcuts"]
