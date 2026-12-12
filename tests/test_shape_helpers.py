"""Formes toutes prêtes (vector/shape_helpers.py, controllers/shape_actions.py), arc tangent du Trait
(vector/bezier_nodes.py) et spirale (ui/vector_editor/tools/drawing.py)."""
import math
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from laser_studio.vector import bezier_nodes, shape_helpers  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import SPIRAL_POINTS_PER_TURN, ShapeObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.ui.vector_editor.tools import drawing
    from job_fakes import FakeDialogs
except ImportError:  # PyQt6 manquant
    VectorEditorController = None


class PureShapeTests(unittest.TestCase):
    def test_notched_rectangle_stays_in_its_box(self):
        points = shape_helpers.notched_rectangle(50.0, 30.0, 10.0, 3.0)
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (0.0, 50.0, 0.0, 30.0))
        self.assertGreater(len(points), 8)

    def test_concentric_sizes_grow_or_shrink_and_stop_at_zero(self):
        self.assertEqual(shape_helpers.concentric_sizes(10, 10, 2, 1.0), [(12, 12), (14, 14)])
        self.assertEqual(shape_helpers.concentric_sizes(10, 10, 10, -2.0), [(6, 6), (2, 2)])

    def test_tangent_arc_ends_on_the_target_with_a_reversed_tangent_for_a_half_turn(self):
        pieces, direction = bezier_nodes.tangent_arc((0, 0), (1, 0), (0, 10))
        self.assertEqual(len(pieces), 2)                                    # demi-tour : deux quarts
        self.assertAlmostEqual(pieces[-1][2][0], 0.0)
        self.assertAlmostEqual(pieces[-1][2][1], 10.0)
        self.assertLess(direction[0], 0)                                    # revient vers la gauche

    def test_aligned_target_gives_a_straight_line(self):
        self.assertEqual(bezier_nodes.tangent_arc((0, 0), (1, 0), (10, 0))[0], [])

    def test_polyline_with_arcs_curves_only_the_marked_segments(self):
        sub = bezier_nodes.polyline_with_arcs([(0, 0), (10, 0), (10, 10)], {2})
        self.assertGreater(len(sub.nodes), 3)
        self.assertEqual(len(bezier_nodes.polyline_with_arcs([(0, 0), (10, 0)], {1}).nodes), 2)


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class ShapeActionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.dialogs = FakeDialogs()
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), self.dialogs)
        self.cut = self.layers.layer_for_role("cut").id

    def center(self, obj):
        c = obj.world_path().boundingRect().center()
        return round(c.x(), 6), round(c.y(), 6)

    def test_point_and_screw_hole_land_on_the_cut_layer(self):
        point = self.editor.add_basic_shape("Point", 10.0, 20.0)
        self.assertEqual((point.width_mm, point.layer_id), (shape_helpers.POINT_DIAMETER_MM, self.cut))
        self.dialogs.choice = "M4"
        hole = self.editor.add_basic_shape("Vis", 30.0, 40.0)
        self.assertEqual((hole.width_mm, self.center(hole)), (4.5, (30.0, 40.0)))
        self.dialogs.choice = None
        self.assertIsNone(self.editor.add_basic_shape("Vis", 0.0, 0.0))
        self.assertEqual(len(self.document.objects), 2)

    def test_concentric_circles_share_the_center_in_one_undo_step(self):
        circle = self.canvas.add_object(ShapeObject("Ellipse", 10.0, 10.0, layer_id=self.cut, x_mm=5,
                                                    y_mm=5)).obj
        self.canvas.select_objects([circle])
        self.dialogs.values = [3, 2.0]
        rings = self.editor.commands()["concentric"]()
        self.assertEqual([r.width_mm for r in rings], [14.0, 18.0, 22.0])
        self.assertTrue(all(self.center(r) == (10.0, 10.0) for r in rings))
        self.document.undo()
        self.assertEqual(len(self.document.objects), 1)

    def test_notches_replace_the_rectangle_in_place(self):
        box = self.canvas.add_object(ShapeObject("Rectangle", 50.0, 30.0, layer_id=self.cut, x_mm=10,
                                                 y_mm=20)).obj
        before = box.world_path().boundingRect()
        self.canvas.select_objects([box])
        self.dialogs.values = [10.0, 3.0]
        notched, = self.editor.commands()["notches"]()
        after = notched.world_path().boundingRect()
        self.assertEqual(self.document.objects, [notched])
        for a, b in ((after.left(), before.left()), (after.top(), before.top()), (after.width(), before.width()),
                     (after.height(), before.height())):
            self.assertAlmostEqual(a, b, places=4)
        self.document.undo()
        self.assertEqual(self.document.objects[0].shape_type, "Rectangle")

    def test_stencil_bridges_keep_the_island_and_leave_plain_shapes(self):
        from PyQt6.QtGui import QPainterPath
        from laser_studio.models.vector_objects import SvgPathObject
        ring = QPainterPath()
        ring.addRect(0, 0, 20, 20)
        ring.addRect(5, 5, 10, 10)
        letter = self.canvas.add_object(SvgPathObject(local_path_data=ring, source_tag="path", layer_id=self.cut,
                                                      x_mm=10, y_mm=40)).obj
        plain = self.canvas.add_object(ShapeObject("Rectangle", 10.0, 10.0, layer_id=self.cut, x_mm=50)).obj
        self.canvas.select_objects([letter, plain])
        self.dialogs.number = 2.0
        bridged, = self.editor.commands()["stencil_bridges"]()
        self.assertEqual(len(self.document.objects), 2)
        self.assertIn(plain, self.document.objects)
        self.assertEqual(bridged.world_path().boundingRect().width(), 20.0)

    def test_spiral_has_its_turns_and_is_open(self):
        shape = drawing.spiral(0.0, 0.0, 20.0, self.cut, turns=3)
        self.assertEqual(len(shape.vertices()), 3 * SPIRAL_POINTS_PER_TURN + 1)
        path = shape.local_path()
        start, end = path.pointAtPercent(0), path.pointAtPercent(1)
        self.assertGreater(math.hypot(start.x() - end.x(), start.y() - end.y()), 10)


if __name__ == "__main__":
    unittest.main()
