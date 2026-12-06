"""Images raster de l'aperçu 3D (vector/plate_texture.py), sans Qt."""
import os
import sys
import tempfile
import unittest
from types import SimpleNamespace

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from PIL import Image  # noqa: E402

from laser_studio.vector import plate_texture  # noqa: E402


class KeychainTextureTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "i.png")
        Image.new("RGB", (100, 50), (0, 0, 0)).save(self.path)

    def result(self, **changes):
        base = dict(engrave="raster", image_box=(2.0, 3.0, 40.0, 20.0), image_path=self.path,
                    crop_px=(-10, -5, 110, 55))
        base.update(changes)
        return SimpleNamespace(**base)

    def test_cropped_with_white_border_in_the_box(self):
        image, x, y, w, h = plate_texture.keychain_texture(self.result())
        self.assertEqual((x, y, w, h), (2.0, 3.0, 40.0, 20.0))
        self.assertEqual(image.size, (120, 60))
        self.assertEqual(image.getpixel((0, 0)), 255)             # bordure complétée de blanc
        self.assertEqual(image.getpixel((60, 30)), 0)             # l'image

    def test_not_raster_gives_nothing(self):
        self.assertIsNone(plate_texture.keychain_texture(self.result(engrave="vector")))
        self.assertIsNone(plate_texture.keychain_texture(self.result(image_box=None)))

    def test_unreadable_image_gives_nothing(self):
        self.assertIsNone(plate_texture.keychain_texture(self.result(image_path=os.path.join(self.folder, "no.png"))))

    def test_large_image_is_limited(self):
        big = os.path.join(self.folder, "big.png")
        Image.new("L", (4000, 2000), 0).save(big)
        image, *_ = plate_texture.keychain_texture(self.result(image_path=big, crop_px=(0, 0, 4000, 2000)))
        self.assertLessEqual(max(image.size), plate_texture.MAX_SIDE_PX)

    def test_coaster_not_raster_gives_nothing(self):
        from laser_studio_plugins.tools.coaster.image import coaster_texture
        self.assertIsNone(coaster_texture(SimpleNamespace(engrave="vector")))


if __name__ == "__main__":
    unittest.main()
