"""Aides Qt pour les fenêtres des plugins : avec plugin_api.py, les seuls modules de laser_studio qu'un plugin
importe (tests/test_tool_plugins.py le vérifie). Une aide de l'application dont un plugin a besoin est ajoutée
ici plutôt qu'importée directement : la liste dit ce que l'application s'engage à garder.

import_names(fenêtre) : demande un CSV et la colonne, renvoie la liste de prénoms (ou None) ; add_csv_button en fait
un bouton sous un champ « un prénom par ligne ».
Section (formulaire repliable, signal toggled), ChoiceButtons (choix exclusif en boutons, lu comme une QComboBox) et
with_slider(champ) (curseur à côté d'un champ numérique), Alert(formulaire) (alerte ambre sous une rubrique, avec
le bouton qui corrige) et FontRow(réglages) (police + Gras + Italique, clés « font », « bold », « italic ») : les
briques d'une colonne de réglages.
PlanAnd3DTabs(plan, vue 3D, construire) : onglets Plan / 3D, la 3D construite seulement quand on la regarde.
LayerPicker(calques, rôle, calque gardé) : liste du calque de destination (« cut » / « engrave »), qui retient le
dernier calque choisi à la main, commun à tous les outils.
PageState(page, reset_tip) : contrat facultatif d'une page avec la fenêtre des générateurs (« Importer » actif, son
texte, état ou erreur dans le pied commun) ; avec une méthode reset_settings(), « Réinitialiser » du pied commun.
Une page qui le suit n'a pas de boutons à elle (voir ui/dialogs/generators/page_state.py).
Plate3DView (vue 3D seule : rotation, molette, matière, export PNG ; ordre de dessin et veinage au choix, pour la
boîte) et Plate3DPanel (la vue avec matière, épaisseur et export).
warning_color(fond) : ambre des avertissements, lisible sur ce fond (aperçu : ce qui tombera à la découpe).
ZoomablePreview (aperçu qui se zoome : boutons, molette, glisser, double-clic) et PreviewPane(aperçu) (légende en
pastilles, zoom, ligne des dimensions, « Calcul… » différé) : la zone d'aperçu commune.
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
from laser_studio.ui.widgets.plate_3d_view import Plate3DPanel, Plate3DView, texture_from_pil
from laser_studio.ui.widgets.background_preview import BackgroundPreview
from laser_studio.ui.widgets.preview_pane import PreviewPane, ZoomablePreview
from laser_studio.ui.widgets.scroll_fit import fit_scroll_width
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin
from laser_studio.ui.widgets.zoomable_graphics_view import ZoomableGraphicsView

__all__ = ["ENGRAVE_MODE", "TEXT_FONT", "Alert", "ChoiceButtons", "FontComboBox", "FontRow", "LayerPicker",
           "PageState", "PlanAnd3DTabs", "Plate3DPanel", "Plate3DView", "BackgroundPreview", "PreviewPane", "Section",
           "ZoomablePreview",
           "ZoomableGraphicsView",
           "add_csv_button", "double_spin",
           "fit_scroll_width", "import_names", "int_spin", "layer_label", "palette_icon", "texture_from_pil",
           "theme_color", "warning_color", "with_slider", "zoom_shortcuts"]
