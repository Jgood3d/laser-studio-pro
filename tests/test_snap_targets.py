"""Cibles de l'accroche (vector/snap_targets.py) et graduations des règles (ui/vector_editor/rulers.py)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from laser_studio.models.vector_objects import ShapeObject
    from laser_studio.ui.vector_editor.rulers import major_step
    from laser_studio.vector import snap_targets as st
except ImportError:  # PyQt6 manquant
    st = None


@unittest.skipIf(st is None, "PyQt6 non importable ici")
class SnapTargetsTests(unittest.TestCase):
    def test_corners_and_midpoints(self):
        square = [(0, 0), (10, 0), (10, 10), (0, 10)]
        corners = st.corner_indices(square, closed=True)
        self.assertEqual(corners, [0, 1, 2, 3])
        self.assertEqual(sorted(st.run_midpoints(square, corners, closed=True)),
                         [(0.0, 5.0), (5.0, 0.0), (5.0, 10.0), (10.0, 5.0)])
        arc = [(10 * x / 20, (x / 20) ** 2) for x in range(21)]          # une courbe aplatie : pas de coin
        self.assertEqual(st.corner_indices(arc, closed=False), [0, 20])

    def test_intersections_quadrants_and_center(self):
        a = ShapeObject("Rectangle", 20, 10, x_mm=0, y_mm=0)
        b = ShapeObject("Rectangle", 20, 10, x_mm=5, y_mm=3)
        targets = st.SnapTargets.build([a, b])
        point, kind = targets.nearest((5.3, 9.7), 1.0, set(st.KINDS))
        self.assertEqual((kind, round(point[0], 6), round(point[1], 6)), (st.INTERSECTION, 5.0, 10.0))
        self.assertEqual(targets.nearest((10.2, 0.1), 1.0, {st.MID})[0], (10.0, 0.0))
        self.assertEqual(targets.nearest((10.2, 5.1), 1.0, {st.CENTER})[0], (10.0, 5.0))   # centre de a
        circle = ShapeObject("Ellipse", 10, 10, x_mm=50, y_mm=50)
        quadrants = [p for p in st.SnapTargets.build([circle]).points if p[2] == st.QUADRANT]
        self.assertEqual(sorted((round(x, 6), round(y, 6)) for x, y, _k in quadrants),
                         [(50.0, 55.0), (55.0, 50.0), (55.0, 60.0), (60.0, 55.0)])

    def test_alignment(self):
        targets = st.SnapTargets([(10.0, 0.0, st.END), (0.0, 30.0, st.END)])
        (x, y), refs = targets.align((10.4, 29.8), 1.0)
        self.assertEqual((x, y), (10.0, 30.0))
        self.assertEqual(len(refs), 2)
        self.assertIsNone(targets.align((15.0, 15.0), 1.0))
        dx, dy, at_x, at_y = st.align_box((10.4, 50.0, 10.0, 10.0), [(0.0, 0.0, 10.0, 10.0)], 1.0)
        self.assertEqual((round(dx, 6), dy, at_x, at_y), (-0.4, 0.0, 10.0, None))    # bord gauche sur bord droit

    def test_shape_geometry(self):
        from laser_studio.models.vector_objects import rounded_polygon_path
        from laser_studio.ui.vector_editor.tools.drawing import arc_points, circle_through
        self.assertEqual(tuple(round(v, 6) for v in circle_through((0, 0), (2, 0), (1, 1))), (1.0, 0.0, 1.0))
        self.assertIsNone(circle_through((0, 0), (1, 1), (2, 2)))
        curves = arc_points((0, 0), (2, 0), (1, -1))                 # demi-cercle par le bas
        self.assertEqual(len(curves), 2)
        self.assertEqual(tuple(round(v, 6) for v in curves[0][3]), (1.0, -1.0))
        square = rounded_polygon_path([(0, 0), (10, 0), (10, 10), (0, 10)], 2.0).boundingRect()
        self.assertEqual((square.width(), square.height()), (10.0, 10.0))
        star = ShapeObject(ShapeObject.STAR, 20, 20, sides=5)
        self.assertEqual(len(star.vertices()), 10)
        rounded = ShapeObject("Rectangle", 20, 10, corner_radius_mm=5)
        self.assertLess(rounded.local_path().length(), ShapeObject("Rectangle", 20, 10).local_path().length())

    def test_ruler_steps(self):
        self.assertEqual(major_step(10.0), 10)                   # 10 px / mm : une graduation tous les 10 mm
        self.assertEqual(major_step(0.5), 200)


if __name__ == "__main__":
    unittest.main()
