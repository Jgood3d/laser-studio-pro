"""Dessous de verre d'après une image (vector/coaster_image.py) : vectorisation, zone utile, raster d'une pièce."""
import math
import os
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw
from PyQt6.QtWidgets import QApplication

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from laser_studio.vector import coaster_image as ci  # noqa: E402
from laser_studio.vector import coaster_sheet as cs  # noqa: E402
from laser_studio.vector.coaster_generator import (  # noqa: E402
    CoasterParams,
    _layout_pieces,
    _points_in_polygon,
    build_coaster,
    collect_warnings,
)

_app = QApplication.instance() or QApplication([])      # QFont (texte) a besoin d'une QApplication


class ImageCoasterBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def png(self, name, draw, size=(200, 200), mode="RGB", bg=(255, 255, 255)):
        img = Image.new(mode, size, bg)
        draw(ImageDraw.Draw(img))
        path = os.path.join(self.tmp, name)
        img.save(path)
        return path

    def coaster(self, path, engrave="vector", height=40.0, **kw):
        shape = kw.pop("shape", "circle")
        size = kw.pop("size_mm", 90.0)
        img_kw = {k: kw.pop(k) for k in ("offset_x_mm", "offset_y_mm", "fit_inside", "vectorize") if k in kw}
        params = CoasterParams(shape=shape, size_mm=size, image=ci.ImageCoasterParams(
            image_path=path, engrave=engrave, height_mm=height, **img_kw), **kw)
        return ci.build_image_coaster(params)


class VectorEngravingTests(ImageCoasterBase):
    def test_vector_engraving_produces_art(self):
        path = self.png("disc.png", lambda d: d.ellipse((40, 40, 160, 160), fill=(0, 0, 0)))
        r = self.coaster(path)
        self.assertTrue(r.art_contours, "la gravure vectorielle ne doit pas être vide")
        self.assertEqual(r.warnings, [])
        x0, y0, w, h = r.image_box
        xs = [x for poly in r.art_contours for x, _ in poly]
        ys = [y for poly in r.art_contours for _, y in poly]
        # le disque occupe 60 % de l'image : 24 mm sur une boîte de 40 mm, centré
        self.assertAlmostEqual(max(xs) - min(xs), 0.6 * w, delta=1.0)
        self.assertAlmostEqual(max(ys) - min(ys), 0.6 * h, delta=1.0)
        self.assertAlmostEqual((max(xs) + min(xs)) / 2, x0 + w / 2, delta=0.5)

    def test_vector_keeps_image_proportions(self):
        """Un trait étroit reste étroit : l'échelle suit l'image, pas l'emprise du dessin (ni de déformation)."""
        path = self.png("bar.png", lambda d: d.rectangle((90, 20, 110, 180), fill=(0, 0, 0)))
        r = self.coaster(path, height=40.0)
        xs = [x for poly in r.art_contours for x, _ in poly]
        ys = [y for poly in r.art_contours for _, y in poly]
        self.assertAlmostEqual(max(xs) - min(xs), 4.0, delta=0.8)       # 20 px sur 200 = 4 mm
        self.assertAlmostEqual(max(ys) - min(ys), 32.0, delta=1.0)      # 160 px sur 200 = 32 mm

    def test_vector_art_follows_the_offset(self):
        path = self.png("disc2.png", lambda d: d.ellipse((40, 40, 160, 160), fill=(0, 0, 0)))
        a = self.coaster(path)
        b = self.coaster(path, offset_x_mm=5.0, offset_y_mm=-3.0)
        ax = [x for poly in a.art_contours for x, _ in poly]
        bx = [x for poly in b.art_contours for x, _ in poly]
        ay = [y for poly in a.art_contours for _, y in poly]
        by = [y for poly in b.art_contours for _, y in poly]
        self.assertAlmostEqual(min(bx) - min(ax), 5.0, delta=0.1)
        self.assertAlmostEqual(min(by) - min(ay), -3.0, delta=0.1)

    def test_vectorization_is_cached_when_zooming(self):
        path = self.png("disc3.png", lambda d: d.ellipse((40, 40, 160, 160), fill=(0, 0, 0)))
        self.coaster(path, height=30.0)
        size = len(ci._VECTOR_CACHE)
        self.coaster(path, height=50.0, offset_x_mm=2.0)
        self.assertEqual(len(ci._VECTOR_CACHE), size)

    def test_transparent_background_is_not_engraved(self):
        """PNG détouré : le transparent est du blanc (il ne brûle pas), pas un fond noir."""
        def draw(d):
            d.rectangle((70, 70, 130, 130), fill=(0, 0, 0, 255))
        path = self.png("alpha.png", draw, mode="RGBA", bg=(0, 0, 0, 0))
        r = self.coaster(path)
        xs = [x for poly in r.art_contours for x, _ in poly]
        self.assertAlmostEqual(max(xs) - min(xs), 12.0, delta=1.0)      # 60 px sur 200 = 12 mm, pas les 40 mm

    def test_centerline_is_really_disabled(self):
        from laser_studio.image.vectorize import ConversionSettings
        path = self.png("disc4.png", lambda d: d.ellipse((40, 40, 160, 160), fill=(0, 0, 0)))
        r = self.coaster(path, vectorize=ConversionSettings(centerline=True))
        self.assertIn("centerline_ignored", r.warnings)
        self.assertTrue(r.art_contours)

    def test_vector_art_is_clipped_to_the_outline(self):
        """Image plus grande que la pièce : rien n'est gravé hors de la découpe."""
        path = self.png("full.png", lambda d: d.rectangle((0, 0, 199, 199), fill=(0, 0, 0)))
        r = self.coaster(path, height=140.0, size_mm=50.0)
        outer = r.base_contours[0]
        pts = [p for poly in r.art_contours for p in poly]
        self.assertTrue(pts)
        c = r.width / 2.0
        self.assertLessEqual(max(math.hypot(x - c, y - c) for x, y in pts), 25.05)
        self.assertTrue(_points_in_polygon([(c, c)], outer).all())

    def test_vector_art_avoids_the_hole(self):
        path = self.png("full2.png", lambda d: d.rectangle((0, 0, 199, 199), fill=(0, 0, 0)))
        r = self.coaster(path, height=100.0, size_mm=90.0, hole=True, hole_d=10.0, hole_position="center")
        c = r.width / 2.0
        pts = [p for poly in r.art_contours for p in poly]
        near = [p for p in pts if math.hypot(p[0] - c, p[1] - c) < 4.9]
        self.assertEqual(near, [])


class FitInsideTests(ImageCoasterBase):
    def corners_radius(self, r):
        x, y, w, h = r.image_box
        c = r.width / 2.0
        return max(math.hypot(px - c, py - c) for px in (x, x + w) for py in (y, y + h))

    def test_fit_inside_keeps_all_corners_in_a_circle(self):
        path = self.png("sq.png", lambda d: d.rectangle((10, 10, 190, 190), fill=(0, 0, 0)))
        r = self.coaster(path, engrave="none", height=80.0, fit_inside=True, border="smooth")
        self.assertLessEqual(self.corners_radius(r), 45.0 - ci.IMAGE_MARGIN_MM + 1e-6)

    def test_fit_inside_with_offset(self):
        path = self.png("sq2.png", lambda d: d.rectangle((10, 10, 190, 190), fill=(0, 0, 0)))
        r = self.coaster(path, engrave="none", height=60.0, fit_inside=True, offset_x_mm=8.0)
        x, y, w, h = r.image_box
        c = r.width / 2.0
        far = max(math.hypot(px - c, py - c) for px in (x, x + w) for py in (y, y + h))
        self.assertLessEqual(far, 45.0 - ci.IMAGE_MARGIN_MM + 1e-6)

    def test_fit_inside_rounded_square(self):
        path = self.png("sq3.png", lambda d: d.rectangle((10, 10, 190, 190), fill=(0, 0, 0)))
        r = self.coaster(path, engrave="none", height=120.0, fit_inside=True, shape="rounded_square",
                         corner_mm=20.0, border="smooth")
        x, y, w, h = r.image_box
        c = r.width / 2.0
        # coin le plus proche du coin arrondi : doit rester dans l'arrondi (rayon 20 - marge)
        corner_dist = math.hypot(abs(x + w - c) - (45.0 - 20.0), abs(y + h - c) - (45.0 - 20.0))
        self.assertLessEqual(corner_dist, 20.0 - ci.IMAGE_MARGIN_MM + 1e-6)

    def test_free_size_is_unchanged_without_fit(self):
        path = self.png("sq4.png", lambda d: d.rectangle((10, 10, 190, 190), fill=(0, 0, 0)))
        r = self.coaster(path, engrave="none", height=80.0, fit_inside=False)
        self.assertAlmostEqual(r.image_box[3], 80.0, places=6)


class RasterPieceTests(ImageCoasterBase):
    def test_transparent_png_composes_on_white(self):
        def draw(d):
            d.rectangle((70, 70, 130, 130), fill=(0, 0, 0, 255))
        path = self.png("alpha2.png", draw, mode="RGBA", bg=(0, 0, 0, 0))
        r = self.coaster(path, engrave="raster")
        img, w_mm, h_mm = ci.compose_piece_raster(r)
        ppm = img.width / w_mm
        c = (img.width // 2, img.height // 2)
        self.assertLess(img.getpixel(c), 40)                                    # le carré noir est gravé
        off = int(16 * ppm)                                                     # dans la boîte, sur du transparent
        self.assertEqual(img.getpixel((c[0] - off, c[1] - off)), 255)

    def test_resolution_is_capped(self):
        big = Image.new("RGB", (3000, 3000), (0, 0, 0))
        path = os.path.join(self.tmp, "big.png")
        big.save(path)
        r = self.coaster(path, engrave="raster", height=10.0)
        img, w_mm, _ = ci.compose_piece_raster(r)
        self.assertLessEqual(img.width, int(round(w_mm * cs.MAX_PPM)) + 1)
        self.assertLessEqual(img.width * img.height, cs.MAX_PIXELS)

    def test_batch_piece_far_from_origin(self):
        """Pièce d'un lot (décalée dans la grille) : l'image et le masque suivent la pièce."""
        path = self.png("sq5.png", lambda d: d.rectangle((50, 50, 150, 150), fill=(0, 0, 0)))
        pieces = [self.coaster(path, engrave="raster") for _ in range(2)]
        grid = _layout_pieces(pieces)
        second = grid.pieces[1]
        self.assertGreater(ci.piece_origin(second)[0], 50.0)
        img, w_mm, h_mm = ci.compose_piece_raster(second)
        self.assertAlmostEqual(w_mm, pieces[1].width, places=6)
        c = (img.width // 2, img.height // 2)
        self.assertLess(img.getpixel(c), 40)
        self.assertEqual(img.getpixel((0, 0)), 255)                             # hors découpe : blanc

    def test_text_warning_in_image_coaster(self):
        path = self.png("sq6.png", lambda d: d.rectangle((50, 50, 150, 150), fill=(0, 0, 0)))
        r = self.coaster(path, engrave="none", size_mm=50.0, text="Un prénom vraiment très long",
                         text_height_mm=20.0)
        self.assertTrue(any(w.startswith("text_overflow") for w in collect_warnings(r)))


if __name__ == "__main__":
    unittest.main()
