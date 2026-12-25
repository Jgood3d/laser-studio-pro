"""Planche de dessous de verre (plugin coaster, sheet.py) : copies, transparence, fichiers temporaires."""
import os
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw
from PyQt6.QtWidgets import QApplication

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from laser_studio_plugins.tools.coaster import image as ci
from laser_studio_plugins.tools.coaster import sheet as cs
from laser_studio_plugins.tools.coaster.generator import CoasterParams, build_coaster

_app = QApplication.instance() or QApplication([])


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def raster_coaster(self, name="logo.png"):
        img = Image.new("RGB", (200, 200), (255, 255, 255))
        ImageDraw.Draw(img).rectangle((50, 50, 150, 150), fill=(0, 0, 0))
        path = os.path.join(self.tmp, name)
        img.save(path)
        return ci.build_image_coaster(CoasterParams(shape="circle", size_mm=60, image=ci.ImageCoasterParams(
            image_path=path, engrave="raster", height_mm=30.0)))

    def test_too_many_copies_fails_before_building(self):
        res = self.raster_coaster()
        with self.assertRaises(cs.SheetError) as ctx:
            cs._units([cs.SheetEntry("x", res, 10 ** 9)])
        self.assertEqual(ctx.exception.code, "too_many")

    def test_sheet_result_is_flagged_and_pieces_are_not(self):
        res = self.raster_coaster()
        plan = cs.build_sheet([cs.SheetEntry("x", res, 3)], 300.0, 200.0)
        self.assertTrue(plan.result.is_sheet)
        self.assertEqual(len(plan.result.pieces), 3)
        self.assertFalse(any(p.is_sheet for p in plan.result.pieces))
        self.assertIsNotNone(plan.image)

    def test_flatten_gray_puts_transparent_on_white(self):
        img = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
        path = os.path.join(self.tmp, "t.png")
        img.save(path)
        self.assertEqual(cs.flatten_gray(path).getpixel((5, 5)), 255)

    def test_temp_paths_are_removed(self):
        from laser_studio.plugin_api import sheet_raster
        folder = sheet_raster.register_temp(tempfile.mkdtemp(prefix="lsp_test_"))
        open(os.path.join(folder, "a.png"), "wb").close()
        sheet_raster._cleanup_temp()
        self.assertFalse(os.path.exists(folder))

    def test_grid_beats_nesting_for_round_coasters(self):
        """6 ronds de 90 mm sur 300 × 200 (l'imbrication seule en posait 5), 56 de 50 mm sur 400 × 400 (49)."""
        for size, sheet, n, want in ((90.0, (300.0, 200.0), 6, 6), (50.0, (400.0, 400.0), 56, 56)):
            res = build_coaster(CoasterParams(size_mm=size))
            plan = cs.build_sheet([cs.SheetEntry("x", res, n)], *sheet, compose=False)
            self.assertEqual(plan.sheets, [want], size)
            self.assertEqual(plan.unplaced, [])
            for a in range(len(plan.result.pieces)):          # aucun recouvrement : centres à plus d'un diamètre
                pa = plan.result.pieces[a].base_contours[0]
                ca = (sum(x for x, _ in pa) / len(pa), sum(y for _, y in pa) / len(pa))
                for b in range(a):
                    pb = plan.result.pieces[b].base_contours[0]
                    cb = (sum(x for x, _ in pb) / len(pb), sum(y for _, y in pb) / len(pb))
                    self.assertGreater(((ca[0] - cb[0]) ** 2 + (ca[1] - cb[1]) ** 2) ** 0.5, size + 1.9)

    def test_copies_without_room_go_on_a_second_sheet(self):
        res = build_coaster(CoasterParams(size_mm=90.0))
        plan = cs.build_sheet([cs.SheetEntry("x", res, 8)], 300.0, 200.0, compose=False)
        self.assertEqual(plan.sheets, [6, 2])
        self.assertEqual(plan.unplaced, [])
        self.assertGreater(plan.width, 300.0 + cs.SHEET_SPACING_MM)

    def test_full_sheets_of_one_model_repeat_the_same_layout(self):
        res = build_coaster(CoasterParams(size_mm=90.0))
        plan = cs.build_sheet([cs.SheetEntry("x", res, 20)], 300.0, 200.0, compose=False)
        self.assertEqual(plan.sheets, [6, 6, 6, 2])
        ox, oy = plan.origin
        start = 0
        for k, count in enumerate(plan.sheets):                 # chaque pièce dans sa feuille
            left = ox + k * (300.0 + cs.SHEET_SPACING_MM)
            for piece in plan.result.pieces[start:start + count]:
                xs = [x for x, _ in piece.base_contours[0]]
                ys = [y for _, y in piece.base_contours[0]]
                self.assertGreaterEqual(min(xs), left - 0.01)
                self.assertLessEqual(max(xs), left + 300.01)
                self.assertGreaterEqual(min(ys), oy - 0.01)
                self.assertLessEqual(max(ys), oy + 200.01)
            start += count

    def test_piece_bigger_than_the_sheet_is_unplaced(self):
        big = build_coaster(CoasterParams(size_mm=150.0))
        small = build_coaster(CoasterParams(size_mm=50.0))
        plan = cs.build_sheet([cs.SheetEntry("big", big, 1), cs.SheetEntry("small", small, 1)], 100.0, 100.0,
                              compose=False)
        self.assertEqual(plan.unplaced, ["big"])
        self.assertEqual(plan.placed, 1)


if __name__ == "__main__":
    unittest.main()
