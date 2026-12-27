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

    def test_preview_on_a_material_is_dark_on_light_wood_and_light_on_slate(self):
        from laser_studio.gcode.preview import PREVIEW_MATERIALS
        gray = np.array([[0, 255]], np.uint8)          # one pixel fully burnt, one pixel intact
        alpha = np.full(gray.shape, 255, np.uint8)
        for key, lighter_burn in (("wood", False), ("slate", True)):
            preset = PREVIEW_MATERIALS[key]
            bgra = preview_bgra(gray, alpha, material=preset)
            burnt, intact = bgra[0, 0], bgra[0, 1]
            self.assertEqual(tuple(intact[2::-1]), preset["material_rgb"])      # the material background
            self.assertEqual(tuple(burnt[2::-1]), preset["burn_rgb"])           # the burn
            self.assertEqual(burnt[3], 255)
            self.assertEqual(int(burnt[:3].sum()) > int(intact[:3].sum()), lighter_burn, key)

    def test_preview_on_a_material_keeps_the_image_transparency(self):
        from laser_studio.gcode.preview import PREVIEW_MATERIALS
        alpha = np.array([[255, 0]], np.uint8)
        bgra = preview_bgra(np.zeros((1, 2), np.uint8), alpha, material=PREVIEW_MATERIALS["wood"])
        self.assertEqual((bgra[0, 0, 3], bgra[0, 1, 3]), (255, 0))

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
        self.assertIn("G1 X28 S300", text)          # left half (3 mm) of the image placed at X = 25
        self.assertNotIn("X31", text)


if __name__ == "__main__":
    unittest.main()
