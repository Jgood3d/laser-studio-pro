"""Rotation et miroir d'un ensemble d'objets (vector/group_transform.py) et poignées du cadre de transformation
(ui/vector_editor/tools/transform_frame.scale_factors)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from laser_studio.models.vector_objects import ShapeObject
    from laser_studio.ui.vector_editor.tools.transform_frame import scale_factors
    from laser_studio.vector import group_transform
except ImportError:  # PyQt6 manquant
    ShapeObject = None


def box(obj):
    r = obj.world_path().boundingRect()
    return round(r.left(), 6), round(r.top(), 6), round(r.width(), 6), round(r.height(), 6)


@unittest.skipIf(ShapeObject is None, "PyQt6 non importable ici")
class GroupTransformTests(unittest.TestCase):
    def test_rotate_around_a_pivot(self):
        a = ShapeObject("Rectangle", 10, 4, x_mm=10, y_mm=0)
        group_transform.rotate_group([a], 90.0, (0.0, 0.0))
        self.assertEqual(box(a), (-4.0, 10.0, 4.0, 10.0))     # le rectangle couché devient debout, au-dessus

    def test_mirror_keeps_the_place_and_flips(self):
        a = ShapeObject("Rectangle", 10, 4, x_mm=10, y_mm=0, rotation_deg=30.0)
        b = ShapeObject("Rectangle", 10, 4, x_mm=40, y_mm=0)
        objects = [a, b]
        before = group_transform.group_bounds(objects)
        group_transform.mirror_group(objects, "h", group_transform.group_center(objects))
        after = group_transform.group_bounds(objects)
        for x, y in zip(before, after):
            self.assertAlmostEqual(x, y, places=6)
        self.assertTrue(a.mirror_h)
        group_transform.mirror_group(objects, "h", group_transform.group_center(objects))
        self.assertEqual((a.mirror_h, round(a.rotation_deg, 6)), (False, 30.0))   # deux miroirs : retour

    def test_scale_factors_from_an_anchor_and_skew_angles(self):
        from laser_studio.ui.vector_editor.tools.transform_frame import skew_angles
        bounds = (0.0, 0.0, 40.0, 20.0)
        fx, fy, fixed = scale_factors((1, 0), bounds, (70.0, 0.0), from_center=True, anchor=(10.0, 10.0))
        self.assertEqual((fx, fixed), (2.0, (10.0, 10.0)))          # bord droit de 40 à 70, ancrage à 10
        sx, sy, fixed = skew_angles((0, 1), bounds, (40.0, 30.0))   # haut tiré de 20 mm à droite du centre
        self.assertAlmostEqual(sx, 45.0)
        self.assertEqual((sy, fixed), (0.0, (20.0, 0.0)))

    def test_scale_factors(self):
        bounds = (0.0, 0.0, 40.0, 20.0)
        self.assertEqual(scale_factors((1, 1), bounds, (60.0, 30.0)), (1.5, 1.5, (0.0, 0.0)))
        self.assertEqual(scale_factors((1, 0), bounds, (60.0, 99.0)), (1.5, 1.0, (0.0, 10.0)))
        fx, fy, fixed = scale_factors((1, 1), bounds, (60.0, 20.0), proportional=True)
        self.assertEqual((fx, fy), (1.5, 1.5))
        self.assertEqual(scale_factors((1, 0), bounds, (50.0, 0.0), from_center=True)[:2], (1.5, 1.0))
        fx, _fy, _fixed = scale_factors((-1, 0), bounds, (80.0, 0.0))        # passé au-delà : pas retourné
        self.assertAlmostEqual(fx * 40.0, 0.1)


if __name__ == "__main__":
    unittest.main()
