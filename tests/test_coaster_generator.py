"""Tests géométrie pure du générateur de dessous de verre (sans UI)."""
import unittest

from PyQt6.QtWidgets import QApplication

from laser_studio.vector.coaster_generator import (
    CoasterError,
    CoasterParams,
    build_coaster,
)


# QFont a besoin d'une QApplication
_app = QApplication.instance() or QApplication([])


class CoasterGeneratorTest(unittest.TestCase):
    def test_circle_smooth(self):
        r = build_coaster(CoasterParams(shape="circle", size_mm=90, border="smooth", text="Test"))
        self.assertGreater(r.width, 80)
        self.assertGreater(r.height, 80)
        self.assertTrue(r.base_contours)
        self.assertTrue(r.text_contours)

    def test_rounded_square(self):
        r = build_coaster(CoasterParams(shape="rounded_square", size_mm=100, corner_mm=10, border="smooth"))
        self.assertAlmostEqual(r.width, 100, delta=2)
        self.assertEqual(len(r.base_contours), 1)

    def test_borders(self):
        for border in ("lace", "gear", "wave", "beaded"):
            r = build_coaster(
                CoasterParams(shape="circle", size_mm=90, border=border, border_count=20, border_depth_mm=3)
            )
            self.assertGreater(len(r.base_contours[0]), 40, msg=border)

    def test_hole_edge(self):
        r = build_coaster(CoasterParams(size_mm=90, hole=True, hole_d=5, hole_position="edge"))
        self.assertEqual(len(r.base_contours), 2)

    def test_hole_center(self):
        r = build_coaster(CoasterParams(size_mm=90, hole=True, hole_d=6, hole_position="center"))
        self.assertEqual(len(r.base_contours), 2)

    def test_size_validation(self):
        with self.assertRaises(CoasterError) as ctx:
            build_coaster(CoasterParams(size_mm=10))
        self.assertEqual(ctx.exception.code, "size")

    def test_plain_plate(self):
        r = build_coaster(CoasterParams(size_mm=80, text=""))
        self.assertTrue(r.base_contours)
        self.assertEqual(r.text_contours, [])


if __name__ == "__main__":
    unittest.main()
