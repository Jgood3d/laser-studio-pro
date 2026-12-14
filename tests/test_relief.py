"""Gravure en relief : carte des couches, G-Code par passes, réglages, matrice de test et aperçu 2D."""
import unittest

import numpy as np
from PIL import Image

from laser_studio.gcode import JobParams, MATRIX_RELIEF, relief_gcode
from laser_studio.gcode.relief import (
    CUT_ELLIPSE, CUT_RECT, CUT_SILHOUETTE, HATCH_CROSS, HATCH_REVERSE, HATCH_ROTATE, HATCH_SAME, relief_cut_polygon,
    relief_estimate, relief_pass_count,
)
from laser_studio.gcode.test_matrix import LABELS_OFFSET_X, build_test_matrix_gcode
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


class ProjectTests(unittest.TestCase):
    def test_settings_round_trip_through_a_project(self):
        s = ReliefSettings()
        s.update(width_mm=42, levels=12, power=55, invert=True, cut=True, cut_shape=CUT_ELLIPSE,
                 measured_depths="0.1, 0.25, 0.4")
        data = s.to_project()
        self.assertEqual(list(data), ["relief"])
        self.assertNotIn("lines_mm", data["relief"])          # suit le placement du job, pas le projet
        other = ReliefSettings()
        other.update(lines_mm=20)
        other.load_project(data)
        for name in data["relief"]:
            self.assertEqual(other.get(name), s.get(name), name)
        self.assertEqual(other.lines_mm, 20)

    def test_old_project_without_relief_gives_defaults(self):
        s = ReliefSettings()
        s.update(width_mm=42, power=10, cut=True)
        s.load_project({"w_mm": 100})                          # projet d'avant : aucune clé « relief »
        self.assertEqual((s.width_mm, s.power, s.cut), (100.0, 80.0, False))

    def test_unreadable_values_are_ignored(self):
        s = ReliefSettings()
        s.load_project({"relief": {"power": "beaucoup", "cut_shape": "triangle", "levels": 20}})
        self.assertEqual((s.power, s.cut_shape, s.levels), (80.0, CUT_RECT, 20))
        s.load_project(None)
        s.load_project({"relief": "x"})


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


class MeasuredCurveTests(unittest.TestCase):
    def test_parse_depths(self):
        self.assertEqual(engine.parse_depths("0,05 0,11; 0.16\n0,20"), [0.05, 0.11, 0.16, 0.20])
        for bad in ("", "abc", "0,1", "0,1 0,05", "0 0,1", "0,1 x"):
            self.assertIsNone(engine.parse_depths(bad), bad)

    def test_levels_follow_the_measured_depths(self):
        # 1 passe : 0,10 mm ; 2 : 0,15 mm ; 3 : 0,30 mm (le laser enlève moins à la 2e passe qu'à la 1re)
        depths = [0.10, 0.15, 0.30]
        gray = np.array([[255, 191, 128, 64, 0]], np.uint8)          # profondeur voulue : 0, 25 %, 50 %, 75 %, 100 %
        levels = engine.to_levels_measured(gray, depths).tolist()[0]
        self.assertEqual(levels[0], 0)
        self.assertEqual(levels[-1], 3)
        self.assertEqual(levels, sorted(levels))
        self.assertEqual(engine.to_levels_measured(gray, depths, invert=True).tolist()[0], levels[::-1])

    def test_linear_depths_match_the_plain_levels(self):
        gray = np.arange(0, 256, 5, dtype=np.uint8).reshape(1, -1)
        self.assertEqual(engine.to_levels_measured(gray, [1.0, 2.0, 3.0, 4.0]).tolist(),
                         engine.to_levels(gray, 4).tolist())

    def test_settings_take_levels_and_passes_from_the_curve(self):
        s = ReliefSettings()
        s.update(levels=20, passes_per_level=3, measured_depths="0,05 0,11 0,16 0,20")
        self.assertEqual((s.levels, s.passes_per_level), (4, 1))
        self.assertAlmostEqual(s.max_depth_mm, 0.20)
        s.update(measured_depths="")
        self.assertIsNone(s.depth_values)


class SilhouetteTests(unittest.TestCase):
    @staticmethod
    def disc():
        yy, xx = np.mgrid[0:200, 0:300]
        gray = np.zeros((200, 300), np.uint8)                      # fond noir
        gray[(xx - 150) ** 2 + (yy - 100) ** 2 < 80 ** 2] = 140     # sujet gris, plus sombre au centre
        gray[(xx - 150) ** 2 + (yy - 100) ** 2 < 20 ** 2] = 0       # trou noir au milieu : rempli
        return Image.fromarray(gray, "L")

    def test_outline_surrounds_the_subject_in_mm(self):
        outline = engine.silhouette_outline(self.disc(), 60.0, 40.0)
        xs, ys = [p[0] for p in outline], [p[1] for p in outline]
        self.assertEqual(outline[0], outline[-1])
        self.assertAlmostEqual(min(xs), 14.0, delta=0.4)          # 150 - 80 = 70 px sur 300 = 14 mm
        self.assertAlmostEqual(max(xs), 46.0, delta=0.4)
        self.assertAlmostEqual(min(ys), 4.0, delta=0.4)           # Y vers le haut : 20 / 200 x 40
        self.assertAlmostEqual(max(ys), 36.0, delta=0.4)

    def test_margin_grows_the_outline(self):
        plain = engine.silhouette_outline(self.disc(), 60.0, 40.0)
        wide = engine.silhouette_outline(self.disc(), 60.0, 40.0, margin_mm=3.0)
        self.assertAlmostEqual(min(p[0] for p in plain) - min(p[0] for p in wide), 3.0, delta=0.5)

    def test_uniform_image_has_no_silhouette(self):
        self.assertIsNone(engine.silhouette_outline(Image.new("L", (50, 50), 255), 10.0, 10.0))


class HatchAndEstimateTests(unittest.TestCase):
    @staticmethod
    def levels():
        levels = np.zeros((8, 8), np.uint8)
        levels[:, :4] = 2
        levels[:2, :] = 3
        return levels

    def test_hatching_changes_the_scan_direction_pass_after_pass(self):
        same = relief_gcode(self.levels(), _params(), hatch=HATCH_SAME).gcode
        reverse = relief_gcode(self.levels(), _params(), hatch=HATCH_REVERSE).gcode
        cross = relief_gcode(self.levels(), _params(), hatch=HATCH_CROSS).gcode
        rotate = relief_gcode(self.levels(), _params(), hatch=HATCH_ROTATE).gcode
        self.assertEqual(len({same, reverse, cross, rotate}), 4)
        self.assertEqual(relief_gcode(self.levels(), _params()).gcode, reverse)           # par défaut : sens inversé
        self.assertEqual(relief_gcode(self.levels(), _params(), hatch="inconnu").gcode, reverse)

    @staticmethod
    def first_burn_x(gcode_text, pass_number):
        """X du premier trait gravé (S > 0) de la passe `pass_number` : le bord d'où part la 1re ligne."""
        part = gcode_text.split("; --- GRAVURE EN RELIEF : PASSE")[pass_number]
        for line in part.split("\n"):
            if line.startswith("G1") and " X" in line and " S" in line and not line.endswith("S0"):
                return float(line.split(" X")[1].split()[0])
        raise AssertionError("aucun trait gravé")

    def test_same_always_starts_each_pass_on_the_same_side(self):
        text = relief_gcode(self.levels(), _params(), hatch=HATCH_SAME).gcode
        self.assertEqual(self.first_burn_x(text, 1), self.first_burn_x(text, 2))

    def test_reverse_starts_each_pass_on_the_other_side(self):
        text = relief_gcode(self.levels(), _params(), hatch=HATCH_REVERSE).gcode
        first, second, third = (self.first_burn_x(text, n) for n in (1, 2, 3))
        self.assertNotEqual(first, second)
        self.assertEqual(first, third)

    def test_estimate_counts_passes_and_grows_with_repeats_and_slowness(self):
        passes, seconds = relief_estimate(self.levels(), _params())
        self.assertEqual(passes, 3)
        self.assertGreater(seconds, 0)
        self.assertEqual(relief_estimate(self.levels(), _params(), 2)[0], 6)
        self.assertAlmostEqual(relief_estimate(self.levels(), _params(), 2)[1], 2 * seconds)
        self.assertAlmostEqual(relief_estimate(self.levels(), _params(speed_engrave=500))[1], 2 * seconds)

    def test_estimate_does_not_depend_on_the_resolution_of_the_map(self):
        small = relief_estimate(np.kron(self.levels(), np.ones((2, 2), np.uint8)), _params())[1]
        self.assertAlmostEqual(small, relief_estimate(self.levels(), _params())[1], places=6)

    def test_empty_relief_costs_nothing(self):
        self.assertEqual(relief_estimate(np.zeros((4, 4), np.uint8), _params()), (0, 0.0))


class SilhouetteCutTests(unittest.TestCase):
    def test_silhouette_outline_is_cut_at_the_relief_position(self):
        levels = np.full((8, 8), 1, np.uint8)
        outline = [(0.0, 0.0), (3.0, 0.0), (3.0, 3.0), (0.0, 0.0)]
        cut = {"layer": {"name": "Découpe", "mode": MODE_CUT, "speed": 300, "power": 90.0, "passes": 1},
               "shape": CUT_SILHOUETTE, "margin": 0.0, "outline": outline}
        text = relief_gcode(levels, _params(offset_x=10, offset_y=20), cut=cut).gcode
        cut_part = text[text.index("DÉCOUPE AUTOUR DU RELIEF"):]
        self.assertIn("X10", cut_part)
        self.assertIn("Y20", cut_part)
        self.assertIn("X13", cut_part)
        self.assertIn("Y23", cut_part)


class FineMatrixTests(unittest.TestCase):
    @staticmethod
    def params(**kw):
        base = dict(mode=MATRIX_RELIEF, min_speed=2500, max_speed=3500, steps_speed=2, min_power=40, max_power=60,
                    steps_power=2, size_square=10, gap=3, lines_mm=5, matrix_offset_x=0, matrix_offset_y=0,
                    laser_cmd="M4", homing=False, s_max=1000, relief_steps=8, single_power=40, min_passes=1,
                    max_passes=2, steps_passes=2)
        base.update(kw)
        return base

    @staticmethod
    def cells_max_x(text):
        """X le plus loin gravé par les cases (après le premier « Carré » : les étiquettes sont avant)."""
        cells = text[text.index("; --- Carré"):]
        return max(float(part[1:]) for line in cells.split("\n") if line.startswith(("G0", "G1"))
                   for part in line.split() if part[0] == "X")

    def test_wide_cells_are_steps_times_band_wide(self):
        text = build_test_matrix_gcode(self.params(cell_w=8 * 4.0, cell_h=10.0)).gcode
        self.assertAlmostEqual(self.cells_max_x(text), LABELS_OFFSET_X + 32.0 + 3.0 + 32.0, delta=0.5)
        self.assertIn("8 paliers", text)

    def test_square_cells_by_default(self):
        text = build_test_matrix_gcode(self.params()).gcode
        self.assertAlmostEqual(self.cells_max_x(text), LABELS_OFFSET_X + 10.0 + 3.0 + 10.0, delta=0.5)


class BackgroundAndContrastTests(unittest.TestCase):
    @staticmethod
    def textured_disc_on_gradient():
        """Disque détaillé (grain) sur un fond qui n'est pas uni : noir en haut, gris dégradé en bas."""
        rng = np.random.default_rng(3)
        yy, xx = np.mgrid[0:300, 0:400]
        gray = (yy / 300.0 * 120.0).astype(np.float64)                         # fond : dégradé 0 -> 120
        disc = (xx - 200) ** 2 + (yy - 150) ** 2 < 120 ** 2
        gray[disc] = 140 + rng.normal(0, 18, disc.sum())                          # sujet : gris détaillé
        return Image.fromarray(np.clip(gray, 0, 255).astype(np.uint8), "L"), disc

    def test_subject_is_found_on_a_gradient_background(self):
        image, disc = self.textured_disc_on_gradient()
        mask = engine.subject_mask(image)
        self.assertEqual(mask.shape, disc.shape)
        self.assertGreater((mask & disc).sum() / disc.sum(), 0.97)               # le disque est bien retenu
        self.assertLess((mask & ~disc).sum() / (~disc).sum(), 0.08)              # le fond ne l'est presque pas

    def test_uniform_image_has_no_subject(self):
        self.assertFalse(engine.subject_mask(Image.new("L", (80, 60), 200)).any())

    def test_fit_mask_resizes_and_grows_by_the_margin(self):
        mask = np.zeros((10, 10), bool)
        mask[4:6, 4:6] = True
        fitted = engine.fit_mask(mask, (20, 20))
        self.assertEqual(fitted.shape, (20, 20))
        self.assertEqual(int(fitted.sum()), 16)
        self.assertGreater(engine.fit_mask(mask, (20, 20), 2).sum(), fitted.sum())
        block = np.zeros((10, 10), bool)
        block[2:8, 2:8] = True
        shrunk = engine.fit_mask(block, (20, 20), -3)
        self.assertTrue(shrunk[10, 10])
        self.assertFalse(shrunk[4, 4])                                           # le bord est rogné de 3 points

    def test_auto_points_and_stretch(self):
        gray = np.linspace(30, 220, 1000).astype(np.uint8).reshape(10, 100)
        black, white = engine.auto_points(gray)
        self.assertTrue(30 <= black <= 40 and 210 <= white <= 220)
        stretched = np.asarray(engine.stretch_levels(Image.fromarray(gray, "L"), black, white))
        self.assertEqual(int(stretched.min()), 0)
        self.assertEqual(int(stretched.max()), 255)
        self.assertEqual(np.asarray(engine.stretch_levels(Image.fromarray(gray, "L"), 0, 255)).tolist(),
                         gray.tolist())

    def test_a_depth_map_without_white_engraves_everything_until_stretched(self):
        gray = np.linspace(20, 224, 1000).astype(np.uint8).reshape(10, 100)       # aucun point blanc
        plain = engine.to_levels(gray, 8)
        self.assertEqual(float((plain >= 1).mean()), 1.0)                         # 1re couche : toute la surface
        stretched = engine.to_levels(engine.stretch_levels(Image.fromarray(gray, "L"), *engine.auto_points(gray)), 8)
        self.assertLess(float((stretched >= 1).mean()), 0.97)

    def test_auto_points_use_only_the_subject_when_a_mask_is_given(self):
        gray = np.zeros((10, 100), np.uint8)
        gray[:, 50:] = np.linspace(100, 200, 50).astype(np.uint8)
        mask = np.zeros(gray.shape, bool)
        mask[:, 50:] = True
        self.assertGreaterEqual(engine.auto_points(gray, mask)[0], 98)
        self.assertEqual(engine.auto_points(gray)[0], 0)


class ContrastSettingsTests(unittest.TestCase):
    def test_white_point_stays_above_the_black_point(self):
        s = ReliefSettings()
        s.update(black_point=200, white_point=100)
        self.assertGreater(s.white_point, s.black_point)
        s.update(white_point=50)
        self.assertLess(s.black_point, s.white_point)
        s.update(black_point=999, white_point=5000)
        self.assertEqual((s.black_point, s.white_point), (254, 255))


if __name__ == "__main__":
    unittest.main()
