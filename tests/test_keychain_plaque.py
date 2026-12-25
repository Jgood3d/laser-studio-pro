"""Porte-clés : plaque calculée sur une image (transformée de distance), anneau soudé à la pièce elle-même, pas de
contour parasite ni de miette. Les tests du prénom demandent Qt (tracé du texte) ; ceux du masque, non."""
import math
import os
import sys
import time
import unittest

import cv2
import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from laser_studio_plugins.tools.keychain import image as ki  # noqa: E402

try:
    from PyQt6.QtGui import QGuiApplication
    from laser_studio_plugins.tools.keychain import generator as kg
    HAS_QT = True
except Exception:  # pragma: no cover - sans Qt
    HAS_QT = False


def area(poly):
    return ki._area(poly)


def distances_to_outline(points, polys):
    """Distance de chaque point au plus proche segment des contours `polys`."""
    a = np.array([p for poly in polys for p in poly])
    b = np.array([p for poly in polys for p in poly[1:] + poly[:1]])
    pts = np.array(points)[:, None, :]
    ab = b - a
    t = np.clip(((pts - a) * ab).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12), 0.0, 1.0)
    return np.linalg.norm(pts - (a + t[..., None] * ab), axis=-1).min(axis=1)


class MaskTest(unittest.TestCase):
    def test_grow_is_the_old_disc_dilation(self):
        obj = np.zeros((400, 600), np.uint8)
        cv2.putText(obj, "Leo", (60, 280), cv2.FONT_HERSHEY_SIMPLEX, 7, 255, 25)
        obj = np.where(obj > 127, 255, 0).astype(np.uint8)   # OpenCV 5 lisse le texte : un masque est noir et blanc
        r = 60
        disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        old = cv2.dilate(obj, disc)
        new = ki.grow(obj, r)
        self.assertLess(np.count_nonzero(old != new) / np.count_nonzero(old), 0.01)

    def test_ring_touches_the_piece_not_its_frame(self):
        # Un trait vertical à droite et un petit bloc en haut à gauche : le cadre commence au bloc, mais à mi-hauteur
        # il n'y a que le trait. Contre le cadre, l'anneau flottait dans le vide.
        for position in ("Gauche", "Droite", "Haut"):
            base = np.zeros((600, 800), np.uint8)
            base[150:450, 500:560] = 255                     # trait vertical
            base[150:200, 200:250] = 255                     # petit bloc, en haut à gauche
            if position != "Gauche":
                base = np.ascontiguousarray(base[:, ::-1] if position == "Droite" else base.T)
            ki.weld_ring(base, position, 90.0, 40.0, 40.0)
            n, _ = cv2.connectedComponents(base, connectivity=8)
            with self.subTest(position=position):
                self.assertEqual(n - 1, 2, "l'anneau rejoint le trait (le bloc, lui, n'est pas relié ici)")
                holes = [c for c in ki.contours_mm(base, base.shape[0] / ki.PX_PER_MM) if area(c) < 0]
                self.assertEqual(len(holes), 1)

    def test_bridge_is_the_shortest_path_to_the_main_piece(self):
        # Un îlot loin à droite, au niveau du haut de la pièce : le pont part de son bord gauche vers le bord droit
        # de la pièce, à l'horizontale (avant : un trait vers le centre de la pièce, en travers).
        mask = np.zeros((300, 800), np.uint8)
        mask[50:250, 50:350] = 255                          # pièce principale
        mask[60:100, 600:640] = 255                         # îlot
        out = ki.bridge_islands(mask, 20)
        n, _ = cv2.connectedComponents(out, connectivity=8)
        self.assertEqual(n - 1, 1)
        added = (out > 0) & (mask == 0)
        ys, xs = np.nonzero(added)
        self.assertGreaterEqual(xs.min(), 340)              # rien de plus à gauche que le bord de la pièce
        self.assertLessEqual(xs.max(), 610)
        self.assertTrue(ys.min() >= 45 and ys.max() <= 115, "pont horizontal, à hauteur de l'îlot")

    def test_every_island_is_bridged(self):
        mask = np.zeros((300, 900), np.uint8)
        mask[100:200, 350:550] = 255                        # la plus grosse
        for x in (50, 700, 820):
            mask[120:170, x:x + 50] = 255
        n, _ = cv2.connectedComponents(ki.bridge_islands(mask, 10), connectivity=8)
        self.assertEqual(n - 1, 1)

    def test_ring_bites_the_piece_by_the_overlap(self):
        base = np.zeros((400, 600), np.uint8)
        base[100:300, 300:500] = 255
        ki.weld_ring(base, "Gauche", 80.0, 30.0, 40.0)
        row = base[200]
        self.assertEqual(int(np.flatnonzero(row)[0]), round(300 + 40 - 2 * 80))   # bord gauche de l'anneau


@unittest.skipUnless(HAS_QT, "Qt requis")
class NameKeychainPlateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1] + ["-platform", "offscreen"])
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()  # polices embarquées d'abord : le Rubik du système peut être illisible (Fedora)

    def build(self, text="Emma", family="Rubik", **kw):
        return kg.build_keychain(kg.KeychainParams(text=text, **kw), family, True, False)

    def test_border_is_at_the_margin_from_the_letters(self):
        for margin in (1.0, 3.0, 6.0):
            # sans ponts : à 1 mm, les lettres d'« Emma » sont reliées par des ponts, plus loin que la bordure
            res = self.build("Emma", ring_position="Aucun", margin_mm=margin, bridge_isolated=False)
            self.assertTrue(all(area(c) > 0 for c in res.base_contours), "aucun trou dans la plaque")
            d = distances_to_outline([p for c in res.base_contours for p in c], res.text_contours)
            with self.subTest(margin=margin):
                self.assertLess(abs(d.mean() - margin), 0.02)
                self.assertLess(np.abs(d - margin).max(), 0.1)
                ys = [y for c in res.text_contours for _, y in c]
                self.assertAlmostEqual(res.height, max(ys) - min(ys) + 2 * margin, delta=0.1)

    def test_ring_hole_is_the_only_inner_contour(self):
        # « Léo » à 40 mm laissait un contour en trop dans le « o », qui aurait été découpé
        res = self.build("Léo", ring_position="Droite", text_height_mm=40.0)
        self.assertEqual(len(res.base_contours), 2)
        hole = res.base_contours[1]
        self.assertAlmostEqual(abs(area(hole)), math.pi * 2.0 ** 2, delta=0.6)
        self.assertGreater(abs(area(res.base_contours[0])), 1000.0)

    def test_no_crumbs_with_the_script_font(self):
        # L'union de tracés laissait 146 miettes d'aire nulle avec Dancing Script
        res = self.build("Marie-Christine", "Dancing Script")
        self.assertEqual(len(res.base_contours), 2)                  # la plaque et le trou d'anneau
        self.assertTrue(all(abs(area(c)) > 1.0 for c in res.base_contours))

    def test_ring_is_welded_to_the_piece_in_every_position(self):
        for family in ("Rubik", "Dancing Script"):
            for position in ("Gauche", "Droite", "Haut"):
                res = self.build("Marie-Christine", family, ring_position=position)
                outer = [c for c in res.base_contours if area(c) > 0]
                with self.subTest(family=family, position=position):
                    self.assertEqual(len(outer), 1, "anneau détaché de la pièce")
                    self.assertEqual(len(res.base_contours), 2)

    def test_text_sits_inside_the_plate(self):
        res = self.build("Emma")
        d = distances_to_outline([p for c in res.text_contours for p in c], res.base_contours[:1])
        self.assertGreater(d.min(), 2.5)

    def test_spread_letters_and_words_make_one_piece(self):
        # Lettres ou mots trop écartés pour la bordure : sans pont, chacun tombait à la découpe
        cases = (("Emma", "Rubik", {"margin_mm": 1.0}), ("Jiji ïj", "Rubik", {"margin_mm": 1.0}),
                 ("Joyeux     anniversaire     Maman", "Rubik", {}),
                 ("Emma", "Rubik", {"margin_mm": 1.0, "ring_position": "Haut"}),
                 ("Léa Zoé", "Dancing Script", {"margin_mm": 1.0}))
        for text, family, kw in cases:
            res = self.build(text, family, **kw)
            outer = [c for c in res.base_contours if area(c) > 0]
            with self.subTest(text=text, **kw):
                self.assertEqual(len(outer), 1, "îlot non relié")
                self.assertEqual(len(res.base_contours), 2 if kw.get("ring_position") != "Aucun" else 1)

    def test_islands_stay_apart_without_bridges(self):
        res = self.build("Emma", margin_mm=1.0, ring_position="Aucun", bridge_isolated=False)
        self.assertGreater(len([c for c in res.base_contours if area(c) > 0]), 1)

    def test_long_script_sentence_is_quick(self):
        # Avant : 10 s (union de tracés). Le moteur sur image prend quelques dizaines de ms ; large marge.
        t = time.perf_counter()
        self.build("Joyeux anniversaire Maman", "Dancing Script")
        self.assertLess(time.perf_counter() - t, 3.0)

    def test_huge_piece_lowers_the_resolution_instead_of_the_memory(self):
        # 2,3 m sur 16 cm : 150 millions de pixels à 20 px/mm ; la résolution baisse pour tenir dans MAX_PIXELS
        res = self.build("Joyeux anniversaire Maman", text_height_mm=150.0)      # majuscules de 150 mm
        ys = [y for c in res.text_contours for _, y in c]
        self.assertAlmostEqual(res.height, max(ys) - min(ys) + 6.0, delta=0.5)
        self.assertTrue(all(abs(area(c)) > 1.0 for c in res.base_contours))


if __name__ == "__main__":
    unittest.main()
