"""Images liées à leurs pièces : rééchantillonnage, tramage, G-Code (module pur gcode/raster_objects)."""
import math
import unittest

import numpy as np

from laser_studio.gcode.raster_objects import (RasterItem, decode_image, encode_image, item_bounds, preview_bgra,
                                               render_item, resample)


class RasterObjectsTests(unittest.TestCase):
    def setUp(self):
        self.gray = np.full((40, 60), 255, np.uint8)
        self.gray[:20, :30] = 0
        self.alpha = np.full(self.gray.shape, 255, np.uint8)

    def test_image_round_trip(self):
        gray, alpha = decode_image(encode_image(self.gray, self.alpha))
        self.assertTrue((gray == self.gray).all() and (alpha == self.alpha).all())

    def test_identity_placement_is_exact(self):
        item = RasterItem(self.gray, self.alpha, 6.0, 4.0, (1, 0, 0, -1, 10, 20))
        self.assertEqual(item_bounds(item), (10, 20, 16, 24))
        out, _a, x0, y0, w, h = resample(item, 0.1)
        self.assertEqual((x0, y0), (10, 20))
        self.assertTrue((out == self.gray).all())

    def test_rotation_keeps_the_area(self):
        t = math.radians(30)
        c, s = math.cos(t), math.sin(t)
        item = RasterItem(self.gray, self.alpha, 6.0, 4.0, (c, s, s, -c, 10, 20))
        _g, alpha, _x, _y, w, h = resample(item, 0.1)
        self.assertAlmostEqual((alpha >= 128).sum() * 0.01, 24.0, delta=1.0)

    def test_render_stays_inside_the_mask(self):
        alpha = self.alpha.copy()
        alpha[:, 30:] = 0
        item = RasterItem(np.full((40, 60), 128, np.uint8), alpha, 6.0, 4.0, (1, 0, 0, -1, 0, 0))
        out, *_ = render_item(item, 10.0, "Floyd-Steinberg")
        self.assertTrue((out[:, 31:] == 255).all())
        self.assertTrue((out[:, :29] == 0).any())

    def test_preview_is_transparent_where_white(self):
        bgra = preview_bgra(self.gray, self.alpha)
        self.assertEqual(bgra[-1, -1, 3], 0)
        self.assertGreater(bgra[0, 0, 3], 0)

    def test_job_gcode_engraves_each_image_at_its_place(self):
        from laser_studio.core.constants import ORIGIN_BOTTOM_LEFT
        from laser_studio.gcode.job import build_job_gcode
        from laser_studio.gcode.params import JobParams
        params = JobParams(width_mm=10, height_mm=10, origin_pos=ORIGIN_BOTTOM_LEFT, offset_x=20, offset_y=30,
                           speed_engrave=2000, power_engrave=30, laser_cmd="M4", s_max=1000)
        gray = np.full((40, 60), 255, np.uint8)
        gray[:, :30] = 0
        item = RasterItem(gray, np.full(gray.shape, 255, np.uint8), 6, 4, (1, 0, 0, -1, 5, 5))
        text = build_job_gcode(None, params, None, raster_items=[item])[0]
        text = "\n".join(text) if isinstance(text, list) else text
        self.assertIn("G1 X28 S300", text)          # moitié gauche (3 mm) de l'image posée à X = 25
        self.assertNotIn("X31", text)


if __name__ == "__main__":
    unittest.main()
