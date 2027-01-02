"""Onglet de l'éditeur vectoriel (ui/vector_editor/tab.py) : l'interrupteur « Fond caméra » et son bouton
« Actualiser » émettent leurs demandes ; show_camera_background coche sans en émettre."""
import os
import unittest

import support  # noqa: F401

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.i18n import tr
    from laser_studio.models.layers import LayersModel
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.ui.vector_editor.tab import VectorEditorTab
except ImportError:  # PyQt6 missing
    VectorEditorTab = None


@unittest.skipIf(VectorEditorTab is None, "PyQt6 non importable ici")
class CameraBackgroundButtonsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.tab = VectorEditorTab(VectorCanvasView(LayersModel()))
        self.addCleanup(self.tab.deleteLater)
        self.toggled, self.refreshed = [], []
        self.tab.camera_background_toggled.connect(self.toggled.append)
        self.tab.camera_refresh_requested.connect(lambda: self.refreshed.append(True))
        self.settings = []
        self.tab.camera_settings_requested.connect(lambda: self.settings.append(True))

    def test_toggle_and_refresh_emit(self):
        self.tab.camera_toggle.trigger()
        self.assertEqual(self.toggled, [True])
        self.tab.camera_refresh.trigger()
        self.assertEqual(self.refreshed, [True])

    def test_refresh_has_a_toolbar_button_and_the_f4_key(self):
        self.assertIn(self.tab.camera_refresh, self.tab.zoom_toolbar.actions())
        self.assertEqual(self.tab.camera_refresh.shortcut().toString(), "F4")
        self.assertIn("F4", self.tab.camera_refresh.toolTip())
        self.assertIn(self.tab.camera_refresh, self.tab.actions())
        self.tab.camera_settings.trigger()
        self.assertEqual(self.settings, [True])

    def test_applied_correction_is_shown_in_the_menu_and_the_tooltips(self):
        self.tab.set_camera_correction("5 mm · X +2.25 · Y +1.7")
        self.assertIn("X +2.25", self.tab.camera_settings.text())
        self.assertIn(tr("ui.vector_camera_settings"), self.tab.camera_settings.text())
        self.assertIn("X +2.25", self.tab.camera_refresh.toolTip())
        self.assertIn("F4", self.tab.camera_refresh.toolTip())
        self.assertIn("X +2.25", self.tab.camera_toggle.toolTip())
        self.tab.set_camera_correction("5 mm · sans correction")            # replaces, does not stack
        self.assertNotIn("X +2.25", self.tab.camera_settings.text())

    def test_show_camera_background_does_not_emit(self):
        self.tab.show_camera_background(True)
        self.assertTrue(self.tab.camera_toggle.isChecked())
        self.assertEqual(self.toggled, [])


@unittest.skipIf(VectorEditorTab is None, "PyQt6 non importable ici")
class EmptyCanvasAndToolbarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.canvas = VectorCanvasView(LayersModel())
        self.tab = VectorEditorTab(self.canvas)
        self.addCleanup(self.tab.deleteLater)

    def test_generators_tip_names_every_tool(self):
        """L'infobulle du bouton « Générateurs » se fait depuis les plugins : aucun outil oublié."""
        from laser_studio.plugin_loader import tool_plugins
        tip = self.tab.edit_actions["generators"].toolTip()
        self.assertTrue(tip.startswith(tr("ui.vector_generators_tip")))
        self.assertEqual(tip.count("\n• "), len(tool_plugins()))
        for tool in tool_plugins():
            self.assertIn(tr(tool.title).split(" ", 1)[-1], tip)

    def test_edit_bar_follows_the_selection(self):
        """Canevas vide : Importer et Vectoriser ; un objet les efface. Une forme choisie : ses actions ; deux :
        « Combiner » en plus ; « Plus » donne les actions qui ont quitté le clic droit."""
        from laser_studio.models.vector_objects import ShapeObject
        tab, layer = self.tab, self.canvas.layer_manager.layers[0].id
        visible = lambda action: action.isVisible()                                 # noqa: E731
        self.assertTrue(all(not b.isHidden() for b in tab.top_buttons.values()))
        self.assertFalse(visible(tab.edit_actions["delete"]))
        self.assertFalse(visible(tab.add_file_action))
        self.assertTrue(visible(tab.edit_actions["generators"]) and visible(tab.group_actions["arrange"]))
        first = self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=layer))
        self.assertTrue(all(b.isHidden() for b in tab.top_buttons.values()))
        self.assertTrue(visible(tab.add_file_action))                  # a second file is always one click away
        got = []
        tab.command.connect(got.append)
        tab.add_file_action.trigger()
        self.assertEqual(got, ["import"])
        first.setSelected(True)
        self.assertTrue(visible(tab.edit_actions["delete"]) and visible(tab.group_actions["paths"]))
        self.assertFalse(visible(tab.group_actions["combine"]))
        second = self.canvas.add_object(ShapeObject("Ellipse", 10, 10, layer_id=layer))
        second.setSelected(True)
        self.assertTrue(visible(tab.group_actions["combine"]))
        menu = tab.more_action.menu()
        menu.aboutToShow.emit()
        self.assertIn(tr("vector.transform_menu"), [a.text() for a in menu.actions()])
        self.canvas.scene().clearSelection()
        self.assertFalse(visible(tab.more_action))

    def test_empty_canvas_offers_ways_to_start(self):
        from laser_studio.models.vector_objects import ShapeObject
        from laser_studio.plugin_loader import tool_plugins
        got = []
        self.tab.command.connect(got.append)
        hint = self.tab.empty_hint
        self.assertFalse(hint.isHidden())
        hint.buttons["import"].click()
        # "Start from a template": one menu, the library then one generator per tool in the registry.
        for action in hint.buttons["model"].menu().actions():
            action.trigger()
        tools = tool_plugins()
        self.assertEqual(got, ["import", *(t.key for t in tools if t.start), *(t.key for t in tools if not t.start)])
        hint.buttons["draw"].click()                                           # "Draw": make way for drawing
        self.assertTrue(hint.isHidden())
        hint.dismissed = False
        hint.refresh()
        self.canvas.add_object(ShapeObject("Rectangle", 10, 10))
        self.assertTrue(hint.isHidden())                                       # an object: the welcome panel fades away
        self.canvas.document.load([])                                          # "Delete all"
        self.assertFalse(hint.isHidden())                                      # the welcome panel comes back

    def test_recent_projects_in_the_empty_canvas(self):
        import tempfile
        from laser_studio.ui.vector_editor.empty_hint import RECENT_SHOWN
        hint = self.tab.empty_hint
        opened, other = [], []
        hint.recent_requested.connect(opened.append)
        hint.open_requested.connect(lambda: other.append(True))
        folder = tempfile.mkdtemp()
        paths = []
        for i in range(RECENT_SHOWN + 2):
            paths.append(os.path.join(folder, f"projet{i}.lsp"))
            open(paths[-1], "w").close()
        hint.set_recent_projects(paths)
        shown = [hint.buttons[f"recent{i}"] for i in range(RECENT_SHOWN)]
        self.assertTrue(all(not button.isHidden() for button in shown))
        self.assertEqual(shown[1].text(), "projet1\n" + tr("vector.empty_recent_today"))
        shown[2].click()
        hint.buttons["open_project"].click()
        self.assertEqual((opened, other), ([paths[2]], [True]))
        hint.set_recent_projects(paths[:1])                                    # a single one: the others are hidden
        self.assertEqual([button.isHidden() for button in shown], [False] + [True] * (RECENT_SHOWN - 1))

    def test_relative_date(self):
        import time
        from laser_studio.ui.vector_editor.empty_hint import relative_date
        now = time.mktime((2026, 12, 21, 10, 0, 0, 0, 0, -1))
        day = 86400
        self.assertEqual(relative_date(now - 3600, now), tr("vector.empty_recent_today"))
        self.assertEqual(relative_date(now - 11 * 3600, now), tr("vector.empty_recent_yesterday"))   # yesterday, 11 pm
        self.assertEqual(relative_date(now - 5 * day, now), tr("vector.empty_recent_days").format(n=5))
        self.assertEqual(relative_date(now - 45 * day, now), tr("vector.empty_recent_days").format(n=45))
        self.assertEqual(relative_date(now - 95 * day, now), tr("vector.empty_recent_months").format(n=3))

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
                if button.isHidden():
                    continue                                          # recent project missing
                with self.subTest(width=width, button=name):
                    corner = button.mapTo(self.canvas, button.rect().topLeft())
                    self.assertTrue(area.contains(button.rect().translated(corner)))
                    self.assertGreaterEqual(button.width(), button.sizeHint().width())   # full label
            lines = {button.geometry().center().y() for button in hint.buttons.values() if not button.isHidden()}
            self.assertEqual(len(lines) == 2, one_line, lines)        # two rows (start, resume)

    def test_grid_snap_is_in_the_snapping_menu(self):
        """« Accroche à la grille » et son pas : en bas du menu « Accroche », lui-même dans « Affichage »."""
        from PyQt6.QtWidgets import QWidgetAction
        menu = self.tab.snap_menu
        self.assertIn(menu.menuAction(), self.tab.view_button.menu().actions())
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
        # Neither "+ Shape" nor the library (Tools menu, welcome panel of the empty canvas); the camera in the
        # "View" menu, on the right; the laser view, a toggle next to it, the laser view's only setting.
        self.assertNotIn(self.tab.camera_toggle, self.tab.create_toolbar.actions())
        view = self.tab.view_button.menu().actions()
        for action in (self.tab.camera_toggle, self.tab.camera_refresh, self.tab.camera_settings):
            self.assertIn(action, view)
        self.assertNotIn(tr("ui.vector_laser_view"), [a.text() for a in view])
        self.assertIs(self.tab.laser_view_check.parentWidget(), self.tab.view_button.parentWidget())

    def test_zoom_buttons_stay_visible_and_zoom(self):
        got = []
        self.tab.command.connect(got.append)
        actions = [a for a in self.tab.zoom_toolbar.actions()
                   if not a.isSeparator() and a is not self.tab.camera_refresh]
        self.canvas.scene().clearSelection()
        self.assertTrue(all(a.isVisible() for a in actions))
        for action in actions:
            action.trigger()
        self.assertEqual(got, ["zoom_out", "zoom_in", "zoom_fit"])

    def test_tool_menus_have_texts_and_leave_out_tools_with_their_own_button(self):
        buttons = self.tab.draw_buttons
        for action in buttons.values():
            for entry in action.menu().actions() if action.menu() else ():
                self.assertFalse(entry.text().startswith("ui."), entry.text())      # key without translation
        self.tab.show_draw_tool("scissors")
        self.assertTrue(buttons["scissors"].isChecked())
        self.assertFalse(buttons["trim"].isChecked())

    def test_polygon_sides_field(self):
        widgets = self.tab.properties_widgets
        self.assertEqual((widgets.sides.minimum(), widgets.sides.maximum()), (3, 24))
        self.assertFalse(widgets.sides_row.isVisibleTo(self.tab))


if __name__ == "__main__":
    unittest.main()
