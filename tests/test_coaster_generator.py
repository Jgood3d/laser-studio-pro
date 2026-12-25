"""Tests géométrie pure du générateur de dessous de verre (sans UI)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from PyQt6.QtWidgets import QApplication

from laser_studio_plugins.tools.coaster.generator import (
    CoasterError,
    CoasterParams,
    _layout_pieces,
    build_coaster,
    collect_warnings,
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


    # --- bordures --------------------------------------------------------------------------------------------
    def test_square_border_motifs_cover_straight_sides(self):
        """Les motifs suivent le périmètre : les côtés droits en portent leur part, pas seulement les coins."""
        r = build_coaster(CoasterParams(shape="rounded_square", size_mm=90, corner_mm=8, border="gear",
                                        border_count=24, border_depth_mm=3))
        pts = r.base_contours[0]
        low = min(y for _, y in pts)
        cx = r.width / 2.0
        side = sorted((x, y) for x, y in pts if abs(x - cx) < 30.0 and y < low + 3.5)
        runs, prev = 0, False
        for _, y in side:
            tooth = y < low + 1.5
            if tooth and not prev:
                runs += 1
            prev = tooth
        # 60 mm de côté sur 322 mm de périmètre pour 24 dents : environ 4,5 dents (l'ancien code en donnait 1 ou 2)
        self.assertGreaterEqual(runs, 3)

    def test_square_border_stays_within_size(self):
        for border in ("lace", "gear", "wave", "beaded"):
            for corner in (0.0, 8.0, 30.0):
                r = build_coaster(CoasterParams(shape="rounded_square", size_mm=90, corner_mm=corner,
                                                border=border, border_count=24, border_depth_mm=3))
                self.assertLessEqual(r.width, 90.01, msg=(border, corner))
                self.assertLessEqual(r.height, 90.01, msg=(border, corner))
                self.assertGreater(r.width, 86.0, msg=(border, corner))

    def test_gear_teeth_are_half_and_half(self):
        """Dents d'engrenage : autant de points hauts que bas, quel que soit le nombre de dents."""
        for count in (10, 12, 24, 30, 36):
            r = build_coaster(CoasterParams(shape="circle", size_mm=90, border="gear", border_count=count,
                                            border_depth_mm=3))
            pts = r.base_contours[0]
            radii = [((x - r.width / 2) ** 2 + (y - r.height / 2) ** 2) ** 0.5 for x, y in pts]
            high = sum(1 for v in radii if v > min(radii) + 1.5)
            self.assertLessEqual(abs(high - len(pts) / 2), 1, msg=count)

    # --- trou ------------------------------------------------------------------------------------------------
    def test_hole_edge_ignores_border_depth_when_smooth(self):
        a = build_coaster(CoasterParams(size_mm=90, hole=True, hole_d=5, hole_position="edge",
                                        border="smooth", border_depth_mm=3.0))
        b = build_coaster(CoasterParams(size_mm=90, hole=True, hole_d=5, hole_position="edge",
                                        border="smooth", border_depth_mm=12.0))
        self.assertEqual(a.base_contours[1], b.base_contours[1])

    # --- texte ---------------------------------------------------------------------------------------------
    def test_no_warning_for_short_text(self):
        r = build_coaster(CoasterParams(shape="circle", size_mm=90, text="Emma", text_height_mm=20))
        self.assertEqual(collect_warnings(r), [])

    def test_text_overflow_warning(self):
        r = build_coaster(CoasterParams(shape="circle", size_mm=50, text="Un prénom vraiment très long",
                                        text_height_mm=20, shrink_text=False))
        self.assertTrue(any(w.startswith("text_overflow") for w in collect_warnings(r)))

    def test_text_over_center_hole_warning(self):
        r = build_coaster(CoasterParams(shape="circle", size_mm=90, hole=True, hole_d=6,
                                        hole_position="center", text="Emma", text_height_mm=20))
        self.assertTrue(any(w.startswith("text_hole_overlap") for w in collect_warnings(r)))

    def test_batch_pieces_in_reading_order_with_warnings(self):
        r = build_coaster(CoasterParams(shape="circle", size_mm=50, text="A\nB\nC\nD\nUn prénom vraiment très long",
                                        text_height_mm=20, text_batch=True, shrink_text=False))
        self.assertEqual(len(r.pieces), 5)
        ys = [min(y for poly in p.base_contours for _, y in poly) for p in r.pieces]
        self.assertGreater(ys[0], ys[4])             # 1re pièce en haut, la 5e sur la ligne du dessous
        self.assertTrue(any(w.startswith("text_overflow:Un prénom") for w in collect_warnings(r)))

    def test_layout_pieces_reading_order_without_text(self):
        pieces = [build_coaster(CoasterParams(shape="circle", size_mm=60)) for _ in range(5)]
        grid = _layout_pieces(pieces)
        ys = [min(y for poly in p.base_contours for _, y in poly) for p in grid.pieces]
        self.assertGreater(ys[0], ys[4])
        self.assertEqual(ys[0], ys[3])               # même ligne


if __name__ == "__main__":
    unittest.main()
