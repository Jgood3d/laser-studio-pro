"""Planche de porte-clés (plugin keychain, sheet.py) : imbrication de plusieurs modèles, image raster composite."""
import copy
import os
import sys
import tempfile
import unittest

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from laser_studio_plugins.tools.keychain import image as ki
from laser_studio_plugins.tools.keychain import sheet as ks
from laser_studio.vector import nesting as ng


def keychain_from_image(path, engrave, **kw):
    """KeychainResult-like d'une image, sans Qt (comme `build_image_keychain`)."""
    g = ki.image_keychain_geometry(ki.ImageKeychainParams(image_path=path, engrave=engrave, height_mm=30.0, **kw))
    res = ks.SheetKeychain(g.base_contours, g.art_contours, g.width, g.height)
    res.engrave, res.image_box, res.crop_px, res.image_path = g.engrave, g.image_box, g.crop_px, g.image_path
    return res


class SheetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def make(self, name, draw, size=(300, 200)):
        im = Image.new("RGBA", size, (255, 255, 255, 255))
        draw(ImageDraw.Draw(im))
        path = os.path.join(self.tmp, name)
        im.save(path)
        return path

    def raster_models(self):
        # Motif non symétrique : un rectangle noir dans le coin haut-gauche, un disque noir à droite
        a = self.make("a.png", lambda d: (d.rectangle((20, 20, 120, 110), fill=(0, 0, 0, 255)),
                                          d.ellipse((200, 80, 280, 160), fill=(0, 0, 0, 255))))
        b = self.make("b.png", lambda d: d.rectangle((40, 60, 260, 100), fill=(0, 0, 0, 255)))
        return keychain_from_image(a, "raster"), keychain_from_image(b, "raster")

    @staticmethod
    def mask_of(plan, polys):
        w, h = plan.image.size
        mask = np.zeros((h, w), np.uint8)
        for poly in polys:
            pts = np.array([[x * plan.ppm, (plan.height_img - y) * plan.ppm] for x, y in poly])
            layer = np.zeros_like(mask)
            cv2.fillPoly(layer, [np.round(pts).astype(np.int32)], 1)
            mask ^= layer
        return mask

    def test_pieces_do_not_overlap_and_all_fit(self):
        a, b = self.raster_models()
        plan = ks.build_sheet([ks.SheetEntry("A", a, 2), ks.SheetEntry("B", b, 3)], 250, 150, gap_mm=2.0)
        self.assertEqual(plan.placed, 5)
        self.assertEqual(plan.unplaced, [])
        self.assertEqual(len(plan.result.pieces), 5)
        # aucune plaque ne recouvre une autre (masques sur grille)
        masks = []
        for piece in plan.result.pieces:
            xs = [x for poly in piece.base_contours for x, _ in poly]
            ys = [y for poly in piece.base_contours for _, y in poly]
            self.assertGreaterEqual(min(xs), -1e-6)
            self.assertGreaterEqual(min(ys), -1e-6)
            m = np.zeros((int(plan.height) + 2, int(plan.width) + 2), np.uint8)
            for poly in piece.base_contours[:1]:               # contour extérieur
                cv2.fillPoly(m, [np.round(np.array(poly)).astype(np.int32)], 1)
            masks.append(m)
        for i in range(len(masks)):
            for j in range(i + 1, len(masks)):
                self.assertEqual(int((masks[i] & masks[j]).sum()), 0)

    def test_raster_image_follows_each_piece_with_rotation(self):
        models = self.raster_models()                          # vectorisation lente : une fois pour tous les angles
        for angles in ((0.0,), (90.0,), (180.0,), (270.0,), (37.0,), ng.ANGLE_SETS["quarters"]):
            with self.subTest(angles=angles):
                self.check_raster_follows(angles, *copy.deepcopy(models))

    def check_raster_follows(self, angles, a, b):
        plan = ks.build_sheet([ks.SheetEntry("A", a, 1), ks.SheetEntry("B", b, 1)], 160, 160, gap_mm=2.0,
                              angles=angles)
        self.assertIsNotNone(plan.image)
        res = plan.result
        self.assertEqual(res.engrave, "raster")
        self.assertEqual(res.image_box, (0.0, 0.0, plan.width, plan.height))
        plan.height_img = plan.image.height / plan.ppm        # hauteur réelle de l'image (arrondie au pixel)
        px = np.array(plan.image)
        dark = px < 128
        self.assertTrue(dark.any())
        # Rien ne brûle hors des découpes
        inside = self.mask_of(plan, [poly for piece in res.pieces for poly in piece.base_contours]) > 0
        self.assertEqual(int((dark & ~inside).sum()), 0)
        # Pour chaque pièce : le barycentre de ce qui brûle dedans = celui du motif d'origine, déplacé comme la pièce
        nested = ng.nest([ks._cut_polygons(a), ks._cut_polygons(b)], 160, 160, spacing=2.0, margin=0.0,
                         angles=angles, cell=1.0)
        origin_pieces = [a, b]
        all_xy = []
        for pl in nested.placements:
            for poly in ks._cut_polygons(origin_pieces[pl.index]):
                all_xy += [pl.apply(pt) for pt in poly]
        min_x, min_y = min(x for x, _ in all_xy), min(y for _, y in all_xy)
        for pl in nested.placements:
            src = origin_pieces[pl.index]
            # barycentre (mm, repère pièce) du noir de l'image d'origine
            img = np.array(Image.open(src.image_path).convert("L")) < 128
            ys, xs = np.nonzero(img)
            bx, by, bw, bh = src.image_box
            left, top, right, bottom = src.crop_px
            kx = (right - left) / bw
            cx_mm = bx + (xs.mean() - left) / kx
            cy_mm = by + bh - (ys.mean() - top) / kx
            ex, ey = pl.apply((cx_mm, cy_mm))
            ex -= min_x
            ey -= min_y
            piece = plan.result.pieces[pl.index]
            own = self.mask_of(plan, piece.base_contours) > 0
            oy, ox = np.nonzero(dark & own)
            self.assertGreater(len(ox), 50)
            mx = ox.mean() / plan.ppm
            my = plan.height_img - oy.mean() / plan.ppm
            self.assertAlmostEqual(mx, ex, delta=0.8)
            self.assertAlmostEqual(my, ey, delta=0.8)

    def test_vector_and_raster_models_mix(self):
        a, _ = self.raster_models()
        vec = keychain_from_image(self.make("v.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255))),
                                  "vector")
        plan = ks.build_sheet([ks.SheetEntry("raster", a, 1), ks.SheetEntry("vecteur", vec, 2)], 200, 120)
        self.assertEqual(plan.placed, 3)
        raster_pieces = [p for p in plan.result.pieces if not p.text_contours]
        vector_pieces = [p for p in plan.result.pieces if p.text_contours]
        self.assertEqual(len(raster_pieces), 1)
        self.assertEqual(len(vector_pieces), 2)
        # la gravure vectorielle reste dans la plaque de sa pièce
        for piece in vector_pieces:
            xs = [x for poly in piece.base_contours for x, _ in poly]
            ys = [y for poly in piece.base_contours for _, y in poly]
            for poly in piece.text_contours:
                for x, y in poly:
                    self.assertTrue(min(xs) - 1e-6 <= x <= max(xs) + 1e-6 and min(ys) - 1e-6 <= y <= max(ys) + 1e-6)

    def test_vector_only_has_no_image(self):
        vec = keychain_from_image(self.make("v.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255))),
                                  "vector")
        plan = ks.build_sheet([ks.SheetEntry("v", vec, 3)], 200, 120)
        self.assertIsNone(plan.image)
        self.assertEqual(plan.result.engrave, "")

    def test_unplaced_and_errors(self):
        a, _ = self.raster_models()
        plan = ks.build_sheet([ks.SheetEntry("A", a, 6)], 120, 60)
        self.assertGreater(len(plan.unplaced), 0)
        self.assertEqual(plan.placed + len(plan.unplaced), 6)
        with self.assertRaises(ks.SheetError) as ctx:
            ks.build_sheet([ks.SheetEntry("A", a, 1)], 5, 5)
        self.assertEqual(ctx.exception.code, "nothing_fits")
        with self.assertRaises(ks.SheetError) as ctx:
            ks.build_sheet([], 100, 100)
        self.assertEqual(ctx.exception.code, "empty")
        with self.assertRaises(ks.SheetError) as ctx:
            ks.build_sheet([ks.SheetEntry("A", a, 150), ks.SheetEntry("B", a, 100)], 100, 100)
        self.assertEqual(ctx.exception.code, "too_many")

    def test_save_image_sets_path(self):
        a, _ = self.raster_models()
        plan = ks.build_sheet([ks.SheetEntry("A", a, 1)], 120, 120)
        path = ks.save_image(plan, self.tmp)
        self.assertTrue(os.path.isfile(path))
        self.assertEqual(plan.result.image_path, path)
        with Image.open(path) as saved:
            self.assertEqual(saved.size, plan.image.size)


    def test_unreadable_image_names_only_the_file(self):
        """Message de la planche : le nom du fichier seulement, le détail technique va au journal."""
        path = os.path.join(self.tmp, "logo-chat.png")
        with open(path, "w", encoding="utf-8") as f:
            f.write("pas une image")
        with self.assertLogs(level="WARNING"), self.assertRaises(ks.SheetError) as caught:
            ks._flatten_gray(path)
        self.assertEqual(caught.exception.code, "image_unreadable")
        self.assertEqual(caught.exception.info, {"name": "logo-chat.png"})


if __name__ == "__main__":
    unittest.main()
