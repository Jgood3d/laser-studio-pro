"""Guirlande, lots 0 et 1 de la refonte : rien ne tombe (ponts sur la pièce entière), rien ne se touche (oreilles
voisines), parois des trous dans la lettre, semis ajouré, et messages justes (police illisible, émoji, lettres
fines). Les cas sont ceux de l'étude du 24 décembre 2026."""
import os
import sys
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QPainterPath, QPolygonF
    from PyQt6.QtWidgets import QApplication

    from laser_studio import plugin_loader
    from laser_studio.i18n import tr
    from laser_studio.plugin_api import generator_error_text
    from laser_studio.ui.fonts import TEXT_FONT, load_bundled_fonts
    from laser_studio_plugins.tools.garland import generator as gg
    from laser_studio_plugins.tools.garland import layout as gl
except ImportError:  # PyQt6 manquant
    gg = None

# Les 40 prénoms courants de l'étude.
COMMON_NAMES = ("Aaron", "Adam", "Agathe", "Alba", "Alice", "Ambre", "Anna", "Arthur", "Chloé", "Ethan", "Gabin",
                "Gabriel", "Hugo", "Inès", "Iris", "Jade", "Jules", "Julia", "Juliette", "Léa", "Léna", "Léo", "Liam",
                "Lina", "Lou", "Louis", "Louise", "Lucas", "Maël", "Mia", "Mohamed", "Nathan", "Noah", "Paul",
                "Raphaël", "Romy", "Rose", "Sacha", "Tom", "Zoé")
# Les 8 réglages de socle du prénom à poser : (socle, un mot = une pièce, barre).
STAND_SETTINGS = (("none", True, True), ("none", False, True), ("cross", True, True), ("cross", False, True),
                  ("base", True, True), ("base", False, True), ("base", False, False), ("notch", False, True))


def pieces_count(piece):
    """Morceaux d'une pièce : ses contours extérieurs (le point d'un i non relié en est un second)."""
    return len(gl.classify_contours(piece.cut)[0])


def piece_path(piece):
    path = QPainterPath()
    path.setFillRule(Qt.FillRule.OddEvenFill)
    for contour in piece.cut:
        path.addPolygon(QPolygonF([QPointF(x, y) for x, y in contour]))
        path.closeSubpath()
    return path


@unittest.skipIf(gg is None, "PyQt6 non importable ici")
class GarlandFabricationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        load_bundled_fonts()
        plugin_loader.tool_plugins()                                  # textes des outils
        if gg._glyph("E", gg._font(TEXT_FONT, True, False)).isEmpty():
            raise unittest.SkipTest("environnement : police Rubik du système illisible, chargée avant la nôtre")

    def build(self, bold=True, **changes):
        return gg.build_garland(gl.GarlandParams(**changes), TEXT_FONT, bold)

    def assert_nothing_falls(self, result, case):
        for piece in result.pieces:
            self.assertEqual(pieces_count(piece), 1, f"{case} : un morceau de « {piece.label} » tombe")

    def assert_no_overlap(self, result, case):
        paths = [piece_path(p) for p in result.pieces]
        for i in range(len(paths)):
            for j in range(i + 1, len(paths)):
                self.assertFalse(paths[i].intersects(paths[j]),
                                 f"{case} : « {result.pieces[i].label} » touche « {result.pieces[j].label} »")

    # -- lot 0 : rien ne tombe

    def test_the_40_common_names_lose_nothing(self):
        for name in COMMON_NAMES:
            self.assert_nothing_falls(self.build(text=name), name)

    def test_stand_keeps_its_hyphen_and_apostrophe_whatever_the_socle(self):
        for socle, joined, bar in STAND_SETTINGS:
            for text in ("Jean-Baptiste", "l'Été"):
                result = self.build(mode="stand", text=text, socle=socle, joined=joined, plinth_bar=bar)
                self.assert_nothing_falls(result, f"{text} · {socle} · {joined} · {bar}")
        for text in ("=", "÷", "O'Neil"):
            self.assert_nothing_falls(self.build(mode="stand", text=text), text)

    def test_unticking_link_removes_the_bridges(self):
        word = next(p for p in self.build(mode="stand", text="Jean-Baptiste", bridge_parts=False).pieces
                    if p.kind == "word")
        self.assertGreater(pieces_count(word), 1)                     # le tiret flotte : la case « Relier » décide

    # -- lot 0 : rien ne se touche

    def test_neighbour_ears_never_overlap(self):
        cases = ((dict(text="Maximilien", text_height_mm=20.0), False), (dict(text="jij", text_height_mm=20.0), False),
                 (dict(text="Joyeux Noël", text_height_mm=10.0), True),
                 (dict(text="Noël", text_height_mm=20.0, hole_d_mm=15.0, hole_wall_mm=10.0), True),
                 (dict(text="Joyeux\nNoël", text_height_mm=20.0, hole_d_mm=15.0, hole_wall_mm=10.0), True),
                 (dict(text="Joyeux\nNoël", text_height_mm=50.0, hole_d_mm=15.0, hole_wall_mm=10.0, holes=1), True),
                 (dict(outline_mm=3.0, letter_gap_mm=1.0), True))
        for changes, bold in cases:
            self.assert_no_overlap(self.build(bold=bold, **changes), str(changes))

    def test_narrow_letter_gets_one_centred_ear(self):
        letter = self.build(text="l", text_height_mm=20.0, bold=False).pieces[0]
        holes = [c for c in letter.cut if gl.bounds_of([c])[2] - gl.bounds_of([c])[0] < 4.5]
        self.assertEqual(len(holes), 1)

    def test_wide_letters_keep_their_spacing(self):
        # Oreilles dans la largeur de la lettre : l'écart ne change pas.
        result = self.build(text="MW", text_height_mm=50.0)
        (_a0, _b0, a1, _c0), (b0, _b1, _b2, _b3) = (gl.bounds_of(p.cut) for p in result.pieces)
        self.assertAlmostEqual(b0 - a1, 4.0, delta=0.05)

    # -- lot 0 : parois

    def test_inside_holes_keep_at_least_min_wall(self):
        for d, wall, height in ((2.0, 1.5, 20.0), (2.0, 1.5, 50.0), (4.0, 2.5, 50.0), (8.0, 2.5, 50.0)):
            result = self.build(holes=2, hole_style="inside", hole_d_mm=d, hole_wall_mm=wall, text_height_mm=height)
            for piece in result.pieces:
                for hole in [c for c in piece.cut if abs(gl.bounds_of([c])[2] - gl.bounds_of([c])[0] - d) < 0.2]:
                    others = [c for c in piece.cut if c is not hole]
                    cx, cy = np.mean(np.array(hole), axis=0)
                    depth = gl.depth_at(gl._segments(others), np.array([cx]), np.array([cy]))[0]
                    self.assertGreaterEqual(depth - d / 2.0, gl.MIN_WALL_MM - 0.05,
                                            f"Ø {d} paroi {wall} {height} mm : « {piece.label} »")

    def test_no_room_for_an_inside_hole_warns_and_proposes_ears(self):
        result = self.build(holes=1, hole_style="inside", hole_d_mm=4.0, hole_wall_mm=2.5, text_height_mm=20.0)
        self.assertTrue(any(w.startswith("no_hole:") for w in result.warnings))
        self.assertIn(tr("garland.hole_style.ears").split(" (")[0], gg.warning_text(result.warnings[0]))

    def test_cut_pattern_keeps_min_wall_between_drawings(self):
        def drawings(gap, mode):
            piece = self.build(text="H", holes=0, decor="dots", decor_layout="pattern", decor_mode=mode,
                               decor_size_mm=5.0, decor_gap_mm=gap).pieces[0]
            return len(piece.cut) if mode == "cut" else len(piece.engrave)
        self.assertEqual(drawings(0.5, "cut"), drawings(gl.MIN_WALL_MM, "cut"))      # 0,5 relevé à 1,6
        self.assertGreater(drawings(0.5, "engrave"), drawings(gl.MIN_WALL_MM, "engrave"))   # gravé : permis

    # -- lot 1 : messages

    def test_missing_characters_are_reported(self):
        result = self.build(text="Léo 🎄")
        self.assertEqual([p.label for p in result.pieces], ["L", "é", "o"])
        self.assertIn("missing:🎄", result.warnings)
        self.assertIn("🎄", gg.warning_text("missing:🎄"))
        with self.assertRaises(gl.GarlandError) as caught:
            self.build(text="🎄")
        self.assertEqual(caught.exception.code, "missing_only")
        self.assertIn("🎄", generator_error_text("garland", caught.exception))

    def test_unreadable_font_says_so(self):
        for cached in (gg._letter_body, gg._cap_height):         # lettres en cache : la police illisible est simulée
            cached.cache_clear()
            self.addCleanup(cached.cache_clear)
        with mock.patch.object(gg, "_glyph", return_value=QPainterPath()), \
                self.assertRaises(gl.GarlandError) as caught:
            self.build(text="Noël")
        self.assertEqual(caught.exception.code, "font_unreadable")
        self.assertNotEqual(generator_error_text("garland", caught.exception), tr("garland.err.empty_text"))

    def test_thin_letters_warn(self):
        thin = gg.build_garland(gl.GarlandParams(text="Noël", text_height_mm=20.0), "Dancing Script", False)
        if not any(w.startswith("thin:") for w in thin.warnings) and gg._glyph("N", gg._font(
                "Dancing Script", False, False)).isEmpty():
            self.skipTest("environnement : Dancing Script absente")
        self.assertTrue(any(w.startswith("thin:") for w in thin.warnings))
        self.assertFalse(any(w.startswith("thin:") for w in self.build(text="Noël").warnings))

    def test_unknown_warning_is_shown_as_is(self):
        self.assertEqual(gg.warning_text("inconnu:x"), "inconnu:x")
        self.assertNotIn("{letter}", gg.warning_text("no_hole:"))         # lettre vide : le texte, rempli

    def test_every_error_code_has_a_text(self):
        for code in ("font_unreadable", "missing_only", "brightness", "contrast"):
            error = gl.GarlandError(code, value=150, chars="🎄")
            self.assertNotIn(f"({code})", generator_error_text("garland", error))
        for code in ("missing", "thin", "no_hole"):
            self.assertNotEqual(gg.warning_text(f"{code}:x"), f"{code}:x")


if __name__ == "__main__":
    unittest.main()
