"""Croquis paramétrique : calcul (vector/sketch.py), objet SketchObject, actions (controllers/sketch_actions.py) et
édition à la souris (ui/vector_editor/tools/sketch_edit.py)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from laser_studio.vector import sketch as sk  # noqa: E402

try:
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtGui import QPainterPath
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument, clone_object
    from laser_studio.models.vector_objects import ShapeObject, SketchObject, SvgPathObject, VectorObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.i18n import tr
    from laser_studio.vector import group_transform
    from job_fakes import FakeDialogs
except ImportError:  # PyQt6 manquant
    VectorEditorController = None


def rectangle(w=80.0, h=40.0):
    return sk.from_geometry([[(0, 0), (w, 0), (w, h), (0, h)]], [True], [])


class SolverTests(unittest.TestCase):
    def test_rectangle_gets_axis_constraints_and_four_degrees_of_freedom(self):
        sketch = rectangle()
        self.assertEqual(len(sketch["points"]), 4)
        self.assertEqual(sorted(c["type"] for c in sketch["constraints"]), ["horizontal"] * 2 + ["vertical"] * 2)
        self.assertEqual(sk.analyse(sketch, {}).dof, 4)                 # place (2) et taille (2)

    def test_driving_dimensions_with_parameters_fix_everything(self):
        params = {"epaisseur": "3", "largeur": "2 * epaisseur + 94"}
        sketch = sk.add_constraint(rectangle(), "fix", [["p", 0]])
        sketch = sk.add_constraint(sketch, "length", [["l", 0]], "largeur", params)
        sketch = sk.add_constraint(sketch, "length", [["l", 1]], "epaisseur * 10", params)
        self.assertAlmostEqual(sketch["points"][2][0], 100.0, places=6)
        self.assertAlmostEqual(sketch["points"][2][1], 30.0, places=6)
        state = sk.analyse(sketch, params)
        self.assertEqual((state.dof, state.fixed_points), (0, {0, 1, 2, 3}))
        params["epaisseur"] = "5"                                       # un seul chiffre change, tout suit
        result = sk.solve(sketch, params)
        self.assertTrue(result.ok)
        self.assertAlmostEqual(result.sketch["points"][2][0], 104.0, places=6)
        self.assertAlmostEqual(result.sketch["points"][2][1], 50.0, places=6)

    def test_a_contradiction_is_refused(self):
        sketch = sk.add_constraint(rectangle(), "length", [["l", 0]], "80")
        self.assertIsNone(sk.add_constraint(sketch, "length", [["l", 2]], "50"))     # côté opposé, même longueur

    def test_hole_in_the_middle_and_equal_circles(self):
        sketch = sk.from_geometry([[(0, 0), (60, 0), (60, 20), (0, 20)]], [True], [(10, 5, 3), (40, 12, 4)])
        sketch = sk.add_constraint(sketch, "midpoint", [["p", sketch["circles"][0][0]], ["l", 0]])
        sketch = sk.add_constraint(sketch, "equal", [["c", 0], ["c", 1]])
        center = sketch["points"][sketch["circles"][0][0]]
        (ax, ay), (bx, by) = (sketch["points"][i] for i in sketch["lines"][0])
        self.assertAlmostEqual(center[0], (ax + bx) / 2, places=6)          # le centre et le trait se rejoignent
        self.assertAlmostEqual(center[1], (ay + by) / 2, places=6)
        self.assertAlmostEqual(sketch["circles"][0][1], sketch["circles"][1][1], places=6)

    def test_parallel_and_perpendicular_on_a_tilted_shape(self):
        sketch = sk.from_geometry([[(0, 0), (40, 10), (35, 30)]], [False], [])
        sketch = sk.add_constraint(sketch, "perpendicular", [["l", 0], ["l", 1]])
        (ax, ay), (bx, by), (cx, cy) = sketch["points"]
        self.assertAlmostEqual((bx - ax) * (cx - bx) + (by - ay) * (cy - by), 0.0, places=5)

    def test_expressions_and_parameter_text(self):
        self.assertEqual(sk.evaluate("2 * (a + 0,5)", {"a": "1"}), 3.0)
        for bad in ("__import__('os')", "a", "1 +", "b"):
            with self.assertRaises(sk.ExpressionError):
                sk.evaluate(bad, {"b": "b"})
        params, bad = sk.parse_parameters("e = 3\nl = 2 * e\n# note\nboucle = boucle\nmauvais")
        self.assertEqual(params, {"e": "3", "l": "2 * e"})
        self.assertEqual(len(bad), 2)

    def test_chains_join_lines_into_closed_outlines(self):
        self.assertEqual(sk.chains(rectangle()), [([0, 1, 2, 3], True)])
        open_l = sk.from_geometry([[(0, 0), (10, 0), (10, 10)]], [False], [])
        self.assertEqual(sk.chains(open_l), [([0, 1, 2], False)])

    def test_scaling_keeps_dimensions_true(self):
        sketch = sk.add_constraint(rectangle(), "length", [["l", 0]], "80")
        bigger = sk.scaled(sketch, 2.0, 2.0)
        self.assertEqual(bigger["constraints"][-1]["value"], "160")
        self.assertTrue(sk.solve(bigger, {}).ok)


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class SketchEditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.canvas.resize(900, 700)
        self.addCleanup(self.canvas.deleteLater)
        self.dialogs = FakeDialogs()
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), self.dialogs)
        self.commands = self.editor.commands()
        self.canvas.command_requested.connect(lambda name: self.commands[name]())          # comme builder.py
        layer = self.layers.layers[0].id
        self.box = self.canvas.add_object(ShapeObject("Rectangle", 80, 40, layer_id=layer, x_mm=20, y_mm=30)).obj
        self.hole = self.canvas.add_object(ShapeObject("Ellipse", 10, 10, layer_id=layer, x_mm=35, y_mm=45)).obj

    def make(self):
        self.canvas.select_objects([self.box, self.hole])
        self.commands["sketch_make"]()
        return self.canvas.sketch.obj

    def view_point(self, obj, i):
        return self.canvas.mapFromScene(self.canvas.sketch.scene_point(i))

    def test_selection_becomes_a_sketch_in_place(self):
        before = self.box.world_path().boundingRect()
        obj = self.make()
        self.assertIsInstance(obj, SketchObject)
        self.assertEqual(self.document.objects, [obj])
        self.assertTrue(self.canvas.sketch.active)
        after = obj.world_path().boundingRect()
        for a, b in ((after.left(), before.left()), (after.top(), before.top()), (after.width(), before.width())):
            self.assertAlmostEqual(a, b, places=6)
        self.assertEqual(len(obj.sketch["circles"]), 1)
        self.document.undo()
        self.assertEqual(len(self.document.objects), 2)
        self.assertFalse(self.canvas.sketch.active)                 # croquis annulé : l'édition s'arrête

    def test_dimension_parameters_and_save(self):
        obj = self.make()
        self.canvas.sketch.chosen = {("p", 0)}
        self.commands["sketch_fix"]()
        self.canvas.sketch.chosen = {("l", 0)}
        self.dialogs.text = "largeur"
        self.commands["sketch_dimension"]()                         # paramètre inconnu : refusé
        self.assertEqual(self.dialogs.kinds()[-1], "warning")
        self.dialogs.lines = "largeur = 100"
        self.commands["sketch_parameters"]()
        self.commands["sketch_dimension"]()
        obj = self.canvas.sketch.obj
        width = obj.world_path().boundingRect().width()
        self.assertAlmostEqual(width, 100.0, places=4)
        self.dialogs.lines = "largeur = 120"
        self.commands["sketch_parameters"]()
        self.assertAlmostEqual(self.canvas.sketch.obj.world_path().boundingRect().width(), 120.0, places=4)
        copy = VectorObject.from_dict(clone_object(self.canvas.sketch.obj, 0).to_dict())     # projet enregistré
        self.assertEqual(copy.sketch, self.canvas.sketch.obj.sketch)

    def test_keys_and_drag_keep_the_constraints(self):
        obj = self.make()
        self.canvas.setFocus()
        self.canvas.sketch.chosen = {("l", 0), ("l", 2)}
        QTest.keyClick(self.canvas, Qt.Key.Key_E, Qt.KeyboardModifier.ShiftModifier)    # côtés opposés : égaux
        self.assertIn("equal", [c["type"] for c in self.canvas.sketch.obj.sketch["constraints"]])
        start = self.view_point(obj, 2)
        QTest.mousePress(self.canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
        QTest.mouseMove(self.canvas.viewport(), start + QPoint(40, -30))
        QTest.mouseRelease(self.canvas.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                           start + QPoint(40, -30))
        moved = self.canvas.sketch.obj.sketch
        self.assertGreater(moved["points"][2][0], 81.0)               # le coin a suivi la souris
        self.assertTrue(sk.solve(moved, {}).ok)                       # rectangle resté rectangle
        self.assertAlmostEqual(moved["points"][1][1], moved["points"][0][1], places=6)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        self.assertFalse(self.canvas.sketch.active)

    def test_sketch_shows_in_the_properties_and_the_object_list(self):
        from laser_studio.ui.vector_editor.objects_panel import object_label
        from laser_studio.ui.vector_editor.properties_panel import VectorPropertiesPanel
        from laser_studio.ui.vector_editor.tab import VectorEditorTab
        tab = VectorEditorTab(self.canvas)
        self.addCleanup(tab.deleteLater)
        VectorPropertiesPanel(tab.properties_widgets, self.layers, self.canvas, self.editor)
        obj = self.make()
        self.canvas.sketch.exit()
        self.canvas.select_objects([obj])
        self.assertIn("4", tab.properties_widgets.label.text())
        self.assertEqual(object_label(obj), tr("sketch.title"))

    def view_mm(self, x, y):
        return self.canvas.mapFromScene(self.canvas.mm_to_scene(x, y))

    def drag(self, a, b):
        vp = self.canvas.viewport()
        QTest.mousePress(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, self.view_mm(*a))
        QTest.mouseMove(vp, self.view_mm(*b))
        QTest.mouseRelease(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, self.view_mm(*b))

    def test_drawing_in_a_new_sketch_joins_the_shapes(self):
        before = list(self.document.objects)
        obj = self.commands["sketch_new"]()
        self.assertEqual(self.canvas.draw_tool, "polyline")              # le Trait est prêt
        self.editor.choose_draw_tool("rect")
        self.assertTrue(self.canvas.sketch.active)                        # le rectangle dessine dans le croquis
        self.drag((150, 20), (190, 50))
        self.assertEqual(self.document.objects, before + [obj])           # pas d'objet en plus
        self.assertEqual(len(obj.sketch["lines"]), 4)
        self.assertEqual(sorted(c["type"] for c in obj.sketch["constraints"]), ["horizontal"] * 2 + ["vertical"] * 2)
        # Un trait dessiné presque à plat depuis un coin : raccroché au coin, rendu horizontal.
        corner = obj.sketch_to_world(*obj.sketch["points"][2])
        stroke = QPainterPath()                                            # ce que le Trait passe à add_drawn
        stroke.moveTo(0, 0)
        stroke.lineTo(30, -1)                                              # 2° de pente
        self.canvas.add_drawn(SvgPathObject(local_path_data=stroke, layer_id=obj.layer_id, x_mm=corner[0],
                                            y_mm=corner[1]))
        self.assertEqual(len(obj.sketch["points"]), 5)                     # le coin est partagé
        self.assertEqual(obj.sketch["constraints"][-1]["type"], "horizontal")
        self.assertAlmostEqual(obj.sketch["points"][4][1], obj.sketch["points"][2][1], places=6)
        self.document.undo()
        self.assertEqual(len(self.canvas.sketch.obj.sketch["points"]), 4)

    def test_sketch_button_toggles_the_sketch_mode(self):
        from laser_studio.ui.vector_editor.tab import VectorEditorTab
        tab = VectorEditorTab(self.canvas)
        self.addCleanup(tab.deleteLater)
        tab.command.connect(lambda name: self.commands[name]())                # comme builder.py
        self.canvas.sketch_mode_changed.connect(tab.show_sketch_mode)
        tab.sketch_button.trigger()                                            # 1er clic : croquis vide ouvert
        self.assertTrue(self.canvas.sketch.active)
        self.assertTrue(tab.sketch_button.isChecked())
        tab.sketch_button.trigger()                                            # 2e clic : on en sort
        self.assertFalse(self.canvas.sketch.active)
        self.assertFalse(tab.sketch_button.isChecked())
        self.make()                                                            # ouvert autrement : le bouton suit
        self.assertTrue(tab.sketch_button.isChecked())
        self.canvas.sketch.exit()                                              # Échap, Entrée…
        self.assertFalse(tab.sketch_button.isChecked())

    def test_curves_are_refused_and_other_tools_leave_the_sketch(self):
        obj = self.commands["sketch_new"]()
        self.canvas.add_drawn(ShapeObject("Ellipse", 30, 10, layer_id=obj.layer_id, x_mm=150, y_mm=20))
        self.assertEqual(obj.sketch["points"], [])
        self.editor.choose_draw_tool("bezier")                             # courbes : on sort du croquis
        self.assertFalse(self.canvas.sketch.active)
        self.assertNotIn(obj, self.document.objects)                       # resté vide : retiré

    def test_frame_scaling_keeps_dimensions(self):
        obj = self.make()
        self.canvas.sketch.chosen = {("l", 0)}
        self.dialogs.text = "80"
        self.commands["sketch_dimension"]()
        obj = self.canvas.sketch.obj
        group_transform.scale_group([obj], 0.5, 0.5, (0.0, 0.0))
        self.assertTrue(sk.solve(obj.sketch, {}).ok)
        self.assertAlmostEqual(obj.world_path().boundingRect().width(), 40.0, places=4)


if __name__ == "__main__":
    unittest.main()
