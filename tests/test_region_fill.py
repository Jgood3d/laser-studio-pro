"""Remplissage par région (vector/region_fill.py) et découpe par un trait (boolean_ops.cut_with_lines)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from laser_studio.vector.region_fill import RegionMap  # noqa: E402


def area(poly):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))) / 2


class RegionFillTests(unittest.TestCase):
    def setUp(self):
        # Un « # » : deux traits horizontaux et deux verticaux qui se croisent ; la case du milieu est fermée.
        self.lines = [[(0, 10), (30, 10)], [(0, 20), (30, 20)], [(10, 0), (10, 30)], [(20, 0), (20, 30)]]

    def test_the_middle_cell_of_crossing_lines_becomes_a_square(self):
        contours = RegionMap(self.lines).region_at(15, 15)
        self.assertEqual(len(contours), 1)
        self.assertAlmostEqual(area(contours[0]), 100.0, delta=2.0)
        xs = [x for x, _y in contours[0]]
        self.assertAlmostEqual(min(xs), 10.0, delta=0.15)

    def test_an_open_area_gives_nothing(self):
        self.assertIsNone(RegionMap(self.lines).region_at(5, 15))       # la case du bord est ouverte
        self.assertIsNone(RegionMap(self.lines).region_at(100, 100))    # hors du dessin
        self.assertIsNone(RegionMap([]).region_at(0, 0))

    def test_an_island_inside_the_region_stays_a_hole(self):
        square = [(0, 0), (40, 0), (40, 40), (0, 40), (0, 0)]
        island = [(15, 15), (25, 15), (25, 25), (15, 25), (15, 15)]
        contours = RegionMap([square, island]).region_at(5, 5)
        self.assertEqual(len(contours), 2)
        self.assertAlmostEqual(area(contours[0]) - area(contours[1]), 1600 - 100, delta=15)


class CutWithLinesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PyQt6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])

    def test_a_line_across_a_plate_cuts_it_in_two_and_keeps_its_hole(self):
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QPainterPath
        from laser_studio.vector import boolean_ops
        plate = QPainterPath()
        plate.addRect(0, 0, 20, 10)
        plate.addRect(2, 2, 3, 3)
        line = QPainterPath()
        line.moveTo(10, -5)
        line.lineTo(10, 15)
        left, right = sorted(boolean_ops.cut_with_lines(plate, [line]), key=lambda p: p.boundingRect().left())
        self.assertAlmostEqual(left.boundingRect().right(), 10.0, delta=0.05)
        self.assertFalse(left.contains(QPointF(3.5, 3.5)))              # le trou reste un trou
        self.assertTrue(left.contains(QPointF(1, 1)))
        short = QPainterPath()
        short.moveTo(10, -5)
        short.lineTo(10, 5)                                              # ne traverse pas
        self.assertEqual(boolean_ops.cut_with_lines(plate, [short]), [])


if __name__ == "__main__":
    unittest.main()
