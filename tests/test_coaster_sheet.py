"""Planche de dessous de verre (vector/coaster_sheet.py) : copies, transparence, fichiers temporaires."""
import os
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw
from PyQt6.QtWidgets import QApplication

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from laser_studio.vector import coaster_image as ci  # noqa: E402
from laser_studio.vector import coaster_sheet as cs  # noqa: E402
from laser_studio.vector.coaster_generator import CoasterParams  # noqa: E402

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
        folder = cs.register_temp(tempfile.mkdtemp(prefix="lsp_test_"))
        open(os.path.join(folder, "a.png"), "wb").close()
        cs._cleanup_temp()
        self.assertFalse(os.path.exists(folder))


if __name__ == "__main__":
    unittest.main()
