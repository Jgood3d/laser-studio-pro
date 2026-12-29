"""Surbalayage en pourcentage : distance = vitesse (mm/s) x pourcentage, dans le G-Code des images,
des calques remplis et de la matrice de test, et pour la marge laissée devant un dessin importé."""
import re
import unittest

import support  # noqa: F401

try:
    import numpy as np
    from job_fakes import make_job
    from laser_studio.gcode.common import OVERSCAN_FIXED, OVERSCAN_PERCENT
    from laser_studio.gcode.job import build_job_gcode
    from laser_studio.gcode.params import JobParams
    from laser_studio.gcode.raster_objects import RasterItem
    from laser_studio.gcode.test_matrix import build_test_matrix_gcode
except ImportError:  # PyQt6 or numpy missing
    build_job_gcode = None


def params(**values):
    return JobParams(**{**dict(width_mm=100.0, height_mm=100.0, origin_pos="bottom_left", offset_x=0.0, offset_y=0.0,
                               speed_engrave=6000, power_engrave=50.0, laser_cmd="M4", s_max=1000, lines_mm=2.0,
                               enable_overscan=True, overscan_mode=OVERSCAN_PERCENT, overscan_pct=5.0), **values})


def fill(name, x, width, y, speed):
    square = [(x, y), (x + width, y), (x + width, y + 5), (x, y + 5), (x, y)]
    layer = {"name": name, "mode": "engrave_fill", "power": 50.0, "speed": speed, "passes": 1, "line_interval": 0.5}
    return {"layer": layer, "polygons": [square], "polygon_groups": [[square]]}


def read_moves(gcode):
    """[(x, y)] : points d'arrivée des déplacements G0 / G1, X et Y modaux ; l'origine et les calques vides exclus."""
    x = y = 0.0
    points = []
    for line in gcode.splitlines():
        words = dict(re.findall(r"([XY])(-?[0-9.]+)", line.split(";")[0]))
        if words:
            x, y = float(words.get("X", x)), float(words.get("Y", y))
            points.append((x, y))
    return points


def extent(gcode, low=None, high=None):
    """(X min, X max) of the moves whose Y is between `low` and `high`."""
    xs = [x for x, y in read_moves(gcode) if (low is None or y > low) and (high is None or y < high)]
    return round(min(xs), 2), round(max(xs), 2)


@unittest.skipIf(build_job_gcode is None, "environnement : PyQt6 ou numpy absent")
class OverscanSpeedTests(unittest.TestCase):
    def test_fill_depends_on_the_speed_not_on_the_width(self):
        for width in (20, 200):
            gcode = build_job_gcode(None, params(), {1: fill("a", 100, width, 50, 6000)}).gcode
            self.assertEqual(extent(gcode, 49), (95.0, 105.0 + width))            # 100 mm/s at 5 %: 5 mm

    def test_each_layer_follows_its_own_speed(self):
        layers = {1: fill("a", 100, 20, 50, 6000), 2: fill("b", 100, 20, 80, 1200)}
        gcode = build_job_gcode(None, params(), layers).gcode
        self.assertEqual(extent(gcode, 49, 56), (95.0, 125.0))
        self.assertEqual(extent(gcode, 79, 86), (99.0, 121.0))

    def test_image_depends_on_the_speed_not_on_the_width(self):
        for width in (20, 200):
            item = RasterItem(gray=np.zeros((10, width), np.uint8), alpha=np.full((10, width), 255, np.uint8),
                              w_mm=width, h_mm=5, affine=(1, 0, 0, 1, 100, 50), algo="Seuil")
            gcode = build_job_gcode(None, params(), {}, raster_items=[item]).gcode
            self.assertEqual(extent(gcode, 40), (95.0, 105.0 + width))

    def test_fixed_distance_is_unchanged(self):
        job = params(overscan_mode=OVERSCAN_FIXED, overscan_dist=2.5)
        gcode = build_job_gcode(None, job, {1: fill("a", 100, 20, 50, 1200)}).gcode
        self.assertEqual(extent(gcode, 49), (97.5, 122.5))

    def test_each_row_of_the_test_matrix_follows_its_speed(self):
        matrix = dict(mode="engrave", min_speed=1200, max_speed=6000, steps_speed=2, min_power=20, max_power=20,
                      steps_power=1, size_square=10.0, gap=20.0, lines_mm=2.0, laser_cmd="M4", s_max=1000,
                      enable_overscan=True, overscan_mode=OVERSCAN_PERCENT, overscan_pct=5.0)
        text = build_test_matrix_gcode(matrix)[0]
        cells = text.split("; --- Carré ")[1:]
        widths = [extent(cell, 1) for cell in cells]            # without the return to the origin
        self.assertEqual([round(x1 - x0, 2) for x0, x1 in widths], [12.0, 20.0])

    def test_import_margin_follows_the_fastest_engraving_layer(self):
        job, _dialogs = make_job()
        job.grbl.update(overscan_enabled=True, overscan_mode=1, overscan_pct=5.0)
        for layer in job.layers.layers:
            job.layers.update(layer.id, speed=6000 if layer.mode == "engrave_fill" else 12000)
        self.assertEqual(job.overscan_margin(), 5.0)
        job.grbl.update(overscan_mode=0, overscan_dist_mm=3.0)
        self.assertEqual(job.overscan_margin(), 3.0)
        job.grbl.update(overscan_enabled=False)
        self.assertEqual(job.overscan_margin(), 0.0)


if __name__ == "__main__":
    unittest.main()
