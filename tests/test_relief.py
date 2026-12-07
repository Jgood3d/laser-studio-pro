"""Gravure en relief : carte des couches, G-Code par passes, réglages, matrice de test et aperçu 2D."""
import unittest

import numpy as np
from PIL import Image

from laser_studio.gcode import JobParams, MATRIX_RELIEF, relief_gcode
from laser_studio.gcode.relief import CUT_ELLIPSE, CUT_RECT, relief_cut_polygon, relief_pass_count
from laser_studio.models.layer_modes import MODE_CUT
from laser_studio.image import relief as engine
from laser_studio.models.relief import ReliefSettings


def _params(**kw):
    base = dict(width_mm=4, height_mm=4, origin_pos="bottom_left", offset_x=0, offset_y=0,
                speed_engrave=1000, power_engrave=50, laser_cmd="M4", s_max=1000, lines_mm=2)
    base.update(kw)
    return JobParams(**base)


class LevelsTests(unittest.TestCase):
    def test_black_is_deepest_white_is_surface(self):
        gray = np.array([[0, 255]], np.uint8)
        self.assertEqual(engine.to_levels(gray, 8).tolist(), [[8, 0]])
        self.assertEqual(engine.to_levels(gray, 8, invert=True).tolist(), [[0, 8]])

    def test_grid_size_and_errors(self):
        self.assertEqual(engine.grid_size(10, 5, 2), (20, 10))
        with self.assertRaises(ValueError):
            engine.grid_size(0, 5, 2)
        with self.assertRaises(ValueError):
            engine.grid_size(10000, 10000, 10)

    def test_pass_mask_and_staircase(self):
        levels = np.array([[0, 1, 2, 3]], np.uint8)
        self.assertEqual(engine.pass_mask(levels, 2).tolist(), [[255, 255, 0, 0]])
        stairs = engine.staircase_levels(8, 2, 4)
        self.assertEqual(stairs[0].tolist(), [1, 1, 2, 2, 3, 3, 4, 4])
        self.assertEqual(engine.max_level(stairs), 4)

    def test_resample(self):
        self.assertEqual(engine.resample(Image.new("L", (50, 50)), 10, 5, 2).size, (20, 10))


class GcodeTests(unittest.TestCase):
    def test_one_pass_per_present_level(self):
        levels = np.zeros((8, 8), np.uint8)
        levels[:, :4] = 2
        levels[:, :2] = 3
        text = relief_gcode(levels, _params()).gcode
        self.assertEqual(text.count("; --- GRAVURE EN RELIEF : PASSE"), 3)
        self.assertEqual(relief_pass_count(levels, 2), 6)
        self.assertEqual(relief_gcode(levels, _params(), passes_per_level=2).gcode.count("PASSE"), 6)

    def test_empty_layers_skipped_and_flat_map_has_no_pass(self):
        flat = np.zeros((8, 8), np.uint8)
        text = relief_gcode(flat, _params()).gcode
        self.assertNotIn("PASSE", text)
        self.assertIn("GRAVURE EN RELIEF (G-CODE GRBL)", text)
        self.assertTrue(text.rstrip().endswith("FIN DU RELIEF"))

    def test_progress_ends_at_100_and_empty_map_refused(self):
        seen = []
        relief_gcode(np.ones((8, 8), np.uint8), _params(), progress=seen.append)
        self.assertEqual(seen[-1], 100)
        with self.assertRaises(ValueError):
            relief_gcode(np.zeros((0, 0), np.uint8), _params())

    def test_air_assist(self):
        text = relief_gcode(np.ones((8, 8), np.uint8), _params(image_air=True)).gcode
        self.assertIn("M8 ; air assist", text)
        self.assertIn("M9", text)


class SettingsTests(unittest.TestCase):
    def test_clamping_and_totals(self):
        s = ReliefSettings()
        s.update(levels=500, passes_per_level=0, power=250, gamma=0)
        self.assertEqual((s.levels, s.passes_per_level, s.power), (64, 1, 100))
        self.assertEqual(s.gamma, 0.2)
        s.update(levels=4, passes_per_level=3, pass_depth_mm=0.1)
        self.assertEqual(s.total_passes, 12)
        self.assertAlmostEqual(s.max_depth_mm, 1.2)


class MatrixTests(unittest.TestCase):
    def test_relief_matrix_header_and_steps(self):
        from laser_studio.gcode import test_matrix as tm
        self.assertEqual(tm.relief_steps({"relief_steps": 99}), tm.RELIEF_STEPS_RANGE[1])
        self.assertEqual(tm.MATRIX_RELIEF, MATRIX_RELIEF)


def _cut(shape=CUT_RECT, margin=1.0, **layer):
    base = {"name": "Découpe", "mode": MODE_CUT, "speed": 300, "power": 90.0, "passes": 2}
    base.update(layer)
    return {"layer": base, "shape": shape, "margin": margin}


class CutAroundTests(unittest.TestCase):
    def levels(self):
        levels = np.zeros((8, 8), np.uint8)
        levels[:, :4] = 2
        return levels

    def test_rectangle_polygon_with_margin(self):
        poly = relief_cut_polygon(CUT_RECT, 10, 20, 4, 6, 1.0)
        self.assertEqual(poly, [(9, 19), (15, 19), (15, 27), (9, 27), (9, 19)])

    def test_ellipse_polygon_is_closed_and_centered(self):
        poly = relief_cut_polygon(CUT_ELLIPSE, 10, 20, 4, 6, 1.0)
        self.assertEqual(poly[0], poly[-1])
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        self.assertAlmostEqual(min(xs), 9.0, places=2)
        self.assertAlmostEqual(max(xs), 15.0, places=2)
        self.assertAlmostEqual(min(ys), 19.0, places=2)
        self.assertAlmostEqual(max(ys), 27.0, places=2)
        with self.assertRaises(ValueError):
            relief_cut_polygon("triangle", 0, 0, 4, 4)

    def test_no_cut_by_default(self):
        self.assertNotIn("DÉCOUPE", relief_gcode(self.levels(), _params()).gcode)

    def test_cut_comes_after_the_engraving_passes(self):
        text = relief_gcode(self.levels(), _params(offset_x=5, offset_y=5), cut=_cut()).gcode
        self.assertLess(text.rindex("GRAVURE EN RELIEF : PASSE"), text.index("DÉCOUPE AUTOUR DU RELIEF"))
        self.assertIn("[cut]", text)
        self.assertEqual(text.count("Passe 1/2") + text.count("Passe 2/2"), 2)    # passes du calque de découpe
        self.assertTrue(text.rstrip().endswith("FIN DU RELIEF"))
        self.assertIn("F300", text)

    def test_rectangle_cut_stays_on_the_margin_box(self):
        text = relief_gcode(self.levels(), _params(offset_x=5, offset_y=5), cut=_cut(margin=1.0)).gcode
        cut_part = text[text.index("DÉCOUPE AUTOUR DU RELIEF"):]
        self.assertIn("X4 Y4", cut_part.replace("G0 ", "").replace("G1 ", ""))
        self.assertIn("X10", cut_part)

    def test_ellipse_cut_has_many_segments(self):
        text = relief_gcode(self.levels(), _params(offset_x=5, offset_y=5), cut=_cut(CUT_ELLIPSE, passes=1)).gcode
        cut_part = text[text.index("DÉCOUPE AUTOUR DU RELIEF"):]
        self.assertGreater(cut_part.count("\n"), 300)


if __name__ == "__main__":
    unittest.main()
