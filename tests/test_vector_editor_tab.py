"""Onglet de l'éditeur vectoriel (ui/vector_editor/tab.py) : l'interrupteur « Fond caméra » et son bouton
« Actualiser » émettent leurs demandes ; show_camera_background coche sans en émettre."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.i18n import tr
    from laser_studio.models.layers import LayersModel
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.ui.vector_editor.tab import VectorEditorTab
except ImportError:  # PyQt6 manquant
    VectorEditorTab = None


@unittest.skipIf(VectorEditorTab is None, "PyQt6 non importable ici")
class CameraBackgroundButtonsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.tab = VectorEditorTab(VectorCanvasView(LayersModel()))
        self.addCleanup(self.tab.deleteLater)
        self.toggled, self.refreshed = [], []
        self.tab.camera_background_toggled.connect(self.toggled.append)
        self.tab.camera_refresh_requested.connect(lambda: self.refreshed.append(True))

    def test_toggle_and_refresh_emit(self):
        self.tab.camera_toggle.trigger()
        self.assertEqual(self.toggled, [True])
        refresh = next(a for a in self.tab.edit_toolbar.actions() if a.text() == tr("ui.vector_camera_refresh"))
        refresh.trigger()
        self.assertEqual(self.refreshed, [True])

    def test_show_camera_background_does_not_emit(self):
        self.tab.show_camera_background(True)
        self.assertTrue(self.tab.camera_toggle.isChecked())
        self.assertEqual(self.toggled, [])


@unittest.skipIf(VectorEditorTab is None, "PyQt6 non importable ici")
class EmptyCanvasAndToolbarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = VectorCanvasView(LayersModel())
        self.tab = VectorEditorTab(self.canvas)
        self.addCleanup(self.tab.deleteLater)

    def test_empty_canvas_offers_ways_to_start(self):
        from laser_studio.models.vector_objects import ShapeObject
        got, vectorize = [], []
        self.tab.command.connect(got.append)
        self.tab.vectorize_requested.connect(lambda: vectorize.append(True))
        tools = []
        self.tab.draw_tool_requested.connect(tools.append)
        hint = self.tab.empty_hint
        self.assertFalse(hint.isHidden())
        hint.buttons["blank"].click()                                          # « Canevas vide » : place au dessin
        self.assertTrue(hint.isHidden())
        hint.dismissed = False
        hint.refresh()
        for button in hint.buttons.values():
            button.click()
        # Pour commencer, puis un bouton par outil du registre (sa page de la fenêtre des générateurs).
        from laser_studio.plugin_loader import tool_plugins
        self.assertEqual(got, ["import", "library", *(tool.key for tool in tool_plugins() if not tool.start)])
        self.assertEqual(vectorize, [True])                                    # l'onglet Vectorisation
        self.assertEqual(tools, ["rect"])                                      # « Dessiner une forme » : rectangle
        self.canvas.add_object(ShapeObject("Rectangle", 10, 10))
        self.assertTrue(hint.isHidden())                                       # un objet : l'accueil s'efface
        self.canvas.document.load([])                                          # « Tout supprimer »
        self.assertFalse(hint.isHidden())                                      # l'accueil revient

    def test_empty_canvas_cards_wrap_instead_of_being_cut(self):
        """Canevas étroit : les gros boutons passent sur plusieurs lignes, chacun entier dans le canevas ; large :
        une seule ligne par rangée."""
        hint = self.tab.empty_hint
        self.tab.show()
        for width, one_line in ((1000, False), (3000, True)):
            self.tab.resize(width, 800)
            QApplication.processEvents()
            hint.refresh()
            area = self.canvas.rect()
            for name, button in hint.buttons.items():
                with self.subTest(width=width, button=name):
                    corner = button.mapTo(self.canvas, button.rect().topLeft())
                    self.assertTrue(area.contains(button.rect().translated(corner)))
                    self.assertGreaterEqual(button.width(), button.sizeHint().width())   # libellé entier
            lines = {button.y() for button in hint.buttons.values()}
            self.assertEqual(len(lines) == 2, one_line, lines)        # deux rangées (commencer, pièces toutes faites)

    def test_grid_snap_is_in_the_snapping_menu(self):
        """« Accroche à la grille » et son pas : en bas du menu « Accroche », plus séparés de lui par « Vue laser »."""
        from PyQt6.QtWidgets import QWidgetAction
        menu = self.tab.snap_button.menu()
        holder = menu.actions()[-1]
        self.assertIsInstance(holder, QWidgetAction)
        for widget in (self.tab.snap_check, self.tab.snap_step_spin):
            self.assertTrue(holder.defaultWidget().isAncestorOf(widget))
        self.tab.snap_check.setChecked(True)
        self.tab.snap_step_spin.setValue(2.5)
        self.assertEqual((self.canvas.snap_enabled, self.canvas.snap_step_mm), (True, 2.5))

    def test_vectorize_button_asks_for_the_vectorization_tab(self):
        asked = []
        self.tab.vectorize_requested.connect(lambda: asked.append(True))
        self.tab.top_buttons["vectorize"].click()
        self.assertEqual(asked, [True])

    def test_selection_tool_comes_first(self):
        self.assertIs(self.tab.create_toolbar.actions()[0], self.tab.draw_buttons[None])

    def test_left_bar_groups_the_editing_tools_before_the_adding_ones(self):
        actions = self.tab.create_toolbar.actions()
        separator = next(i for i, a in enumerate(actions) if a.isSeparator())
        self.assertEqual(actions[:separator], [self.tab.draw_buttons[None], self.tab.draw_buttons["nodes"],
                                               self.tab.sketch_button])

    def test_left_bar_draws_the_shapes_and_the_camera_is_on_the_right(self):
        left = [a.text() for a in self.tab.create_toolbar.actions() if not a.isSeparator()]
        self.assertEqual(left, [tr(key) for key in ("ui.vector_tool_select", "ui.vector_tool_nodes",
                                                    "ui.vector_sketch_toggle", "ui.vector_add_text",
                                                    "ui.vector_tool_polyline",
                                                    "ui.vector_tool_bezier", "ui.vector_tool_rect",
                                                    "ui.vector_tool_polygon", "ui.vector_tool_circle",
                                                    "ui.vector_tool_ellipse", "ui.vector_tool_measure",
                                                    "ui.vector_tool_modify", "ui.vector_tool_scissors")])
        # Ni « + Forme » ni la bibliothèque (menu Outils, accueil du canevas vide) ; la caméra au bout de la
        # barre d'édition, à droite.
        self.assertNotIn(self.tab.camera_toggle, self.tab.create_toolbar.actions())
        self.assertIs(self.tab.edit_toolbar.actions()[-2], self.tab.camera_toggle)

    def test_tool_menus_have_texts_and_leave_out_tools_with_their_own_button(self):
        buttons = self.tab.draw_buttons
        for action in buttons.values():
            for entry in action.menu().actions() if action.menu() else ():
                self.assertFalse(entry.text().startswith("ui."), entry.text())      # clé sans traduction
        self.tab.show_draw_tool("scissors")
        self.assertTrue(buttons["scissors"].isChecked())
        self.assertFalse(buttons["trim"].isChecked())

    def test_polygon_sides_field(self):
        widgets = self.tab.properties_widgets
        self.assertEqual((widgets.sides.minimum(), widgets.sides.maximum()), (3, 24))
        self.assertFalse(widgets.sides_row.isVisibleTo(self.tab))


if __name__ == "__main__":
    unittest.main()
