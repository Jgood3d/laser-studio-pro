"""QR code tool: content, matrix -> merged outlines, size, quiet zone, inversion, reading check (without Qt)."""
import sys
import unittest
from unittest import mock

import numpy as np

import support  # noqa: F401
from laser_studio.plugin_api import qr_code
from laser_studio_plugins.tools.qrcode import geometry

URL = "https://exemple.fr"


def bounds(polygons):
    """(min x, min y, max x, max y) of all the points."""
    xs = [x for poly in polygons for x, _y in poly]
    ys = [y for poly in polygons for _x, y in poly]
    return min(xs), min(ys), max(xs), max(ys)


class OutlineTests(unittest.TestCase):
    """Adjacent modules are merged; the area is kept."""

    def test_adjacent_cells_make_one_loop(self):
        grid = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], bool)
        loops = geometry.grid_outlines(grid)
        self.assertEqual(len(loops), 2)                          # the ring and its hole
        self.assertEqual(sorted(geometry.signed_area(loop) for loop in loops), [-1.0, 9.0])
        self.assertEqual(max(len(loop) for loop in loops), 4)    # corners only

    def test_diagonal_cells_stay_apart(self):
        loops = geometry.grid_outlines(np.array([[1, 0], [0, 1]], bool))
        self.assertEqual([geometry.signed_area(loop) for loop in loops], [1.0, 1.0])

    def test_area_is_modules_times_module_area(self):
        result = geometry.build_qr(URL, "Q", 30.0, 4, False)
        dark = int(qr_code.qr_matrix(URL, "Q").sum())
        self.assertEqual(result.engraved, dark)
        area = sum(geometry.signed_area([(x, -y) for x, y in poly]) for poly in result.polygons)
        self.assertAlmostEqual(area, dark * result.module_mm ** 2, places=6)
        self.assertLess(len(result.polygons), dark / 2)          # merged, not one square per module


class SizeTests(unittest.TestCase):
    """Size in mm, quiet zone and inversion."""

    def test_size_includes_the_quiet_zone(self):
        result = geometry.build_qr(URL, "Q", 30.0, 4, False)
        self.assertAlmostEqual(result.module_mm * (result.modules + 8), 30.0)
        x0, y0, x1, y1 = bounds(result.polygons)
        self.assertAlmostEqual(x0, 4 * result.module_mm)          # blank margin of 4 modules
        self.assertAlmostEqual(x1 - x0, result.modules * result.module_mm)
        self.assertAlmostEqual(y1 - y0, result.modules * result.module_mm)

    def test_inverted_code_engraves_the_background_and_the_quiet_zone(self):
        plain = geometry.build_qr(URL, "M", 40.0, 2, False)
        inverted = geometry.build_qr(URL, "M", 40.0, 2, True)
        self.assertEqual(plain.engraved + inverted.engraved, (plain.modules + 4) ** 2)
        self.assertEqual(bounds(inverted.polygons), (0.0, 0.0, 40.0, 40.0))
        # Engraving that darkens: an inverted code is negative; inverted is meant for engraving that lightens
        self.assertEqual(geometry.scan_check(inverted), "inverted")
        self.assertEqual(geometry.scan_check(inverted, invert=True), "ok")

    def test_correction_level_changes_the_code(self):
        self.assertLess(geometry.build_qr(URL, "L").modules, geometry.build_qr(URL * 4, "H").modules)

    def test_empty_text_is_refused(self):
        with self.assertRaises(ValueError):
            geometry.build_qr("")


class ContentTests(unittest.TestCase):
    """Text and Wi-Fi contents, read back."""

    def test_wifi_payload_is_well_formed(self):
        self.assertEqual(geometry.payload("wifi", ssid="Ma;Box", password='p"w', security="WPA"),
                         'WIFI:T:WPA;S:Ma\\;Box;P:p\\"w;;')
        self.assertEqual(geometry.payload("wifi", ssid="Café", password="x", security="nopass"),
                         "WIFI:T:nopass;S:Café;;")

    def test_wifi_payload_does_not_load_opencv(self):
        with mock.patch.dict(sys.modules, {"cv2": None, "stencil_studio.core.qr": None}):
            self.assertEqual(geometry.payload("wifi", ssid="a:b", password="c,d", security="WEP"),
                             "WIFI:T:WEP;S:a\\:b;P:c\\,d;;")

    def test_text_payload_and_reading(self):
        text = geometry.payload("text", text=URL)
        self.assertEqual(text, URL)
        self.assertEqual(geometry.scan_check(geometry.build_qr(text, "Q", 30.0, 4, False)), "ok")


if __name__ == "__main__":
    unittest.main()
