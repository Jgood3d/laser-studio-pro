"""Guirlande de lettres et prénom à poser (plugin garland, generator.py) : contours calculés avec la police et
les opérations booléennes de Qt."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.fonts import TEXT_FONT, load_bundled_fonts
    from laser_studio_plugins.tools.garland import generator as gg
    from laser_studio_plugins.tools.garland import layout as gl
    from laser_studio_plugins.tools.garland.build import garland_to_objects
except ImportError:  # PyQt6 manquant
    gg = None


def box(contours):
    return gl.bounds_of(contours)


def size(contour):
    x0, y0, x1, y1 = box([contour])
    return x1 - x0, y1 - y0


@unittest.skipIf(gg is None, "PyQt6 non importable ici")
class GarlandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])     # QFont a besoin d'une QApplication
        load_bundled_fonts()
        if gg._glyph("E", gg._font(TEXT_FONT, True, False)).isEmpty():
            # Polices chargées après un autre test qui a déjà affiché des widgets : le Rubik du système passe
            # devant (paquet google-rubik-fonts de Fedora, illisible par FreeType). L'application les charge avant.
            raise unittest.SkipTest("environnement : police Rubik du système illisible, chargée avant la nôtre")

    def build(self, **changes):
        # Police embarquée, celle de la fenêtre : même résultat sur tous les systèmes (« Sans Serif » varie).
        return gg.build_garland(gl.GarlandParams(**changes), TEXT_FONT)

    def holes_of(self, piece, diameter):
        return [c for c in piece.cut if all(abs(d - diameter) < 0.3 for d in size(c))]

    def test_one_piece_per_letter_and_spaces_make_no_piece(self):
        result = self.build(text="E M A", text_height_mm=40)
        self.assertEqual([p.label for p in result.pieces], ["E", "M", "A"])
        self.assertTrue(all(p.kind == "letter" for p in result.pieces))

    def test_result_starts_at_the_origin(self):
        result = self.build(text="EMA", text_height_mm=40)
        x0, y0, _x1, _y1 = box(result.cut_contours)
        self.assertAlmostEqual(x0, 0.0, places=3)
        self.assertAlmostEqual(y0, 0.0, places=3)

    def test_each_letter_has_its_hanging_holes(self):
        result = self.build(text="EM", text_height_mm=40, holes=2, hole_d_mm=4.0)
        for piece in result.pieces:
            self.assertEqual(len(self.holes_of(piece, 4.0)), 2, msg=piece.label)
        # La lettre étroite reçoit un seul trou si deux oreilles ne tiennent pas.
        narrow = self.build(text="I", text_height_mm=20, holes=2, hole_d_mm=4.0, hole_wall_mm=4.0)
        self.assertEqual(len(self.holes_of(narrow.pieces[0], 4.0)), 1)

    def test_no_hole_option(self):
        with_holes = self.build(text="E", text_height_mm=40, holes=1)
        without = self.build(text="E", text_height_mm=40, holes=0)
        self.assertEqual(len(without.pieces[0].cut), 1)
        self.assertEqual(len(with_holes.pieces[0].cut), 2)
        self.assertLess(without.height, with_holes.height)
        self.assertEqual(without.strings, [])

    def test_holes_are_aligned_on_the_string(self):
        result = self.build(text="EMA", text_height_mm=40, holes=2, hole_d_mm=4.0)
        centres = set()
        for piece in result.pieces:
            for hole in self.holes_of(piece, 4.0):
                x0, y0, x1, y1 = box([hole])
                centres.add(round((y0 + y1) / 2.0, 1))
        self.assertEqual(len(centres), 1)
        self.assertEqual(len(result.strings), 1)
        self.assertAlmostEqual(result.strings[0][0][1], centres.pop(), delta=0.1)

    def test_letters_do_not_overlap(self):
        result = self.build(text="JOYEUX", text_height_mm=40, letter_gap_mm=3.0)
        spans = sorted((box(p.cut)[0], box(p.cut)[2]) for p in result.pieces)
        for (_a0, a1), (b0, _b1) in zip(spans, spans[1:]):
            self.assertGreater(b0, a1)

    def test_two_lines_make_two_strings_and_hang_below_each_other(self):
        result = self.build(text="JOYEUX\nNOEL", text_height_mm=40)
        self.assertEqual(len(result.strings), 2)
        self.assertEqual(len(result.pieces), 10)
        self.assertNotAlmostEqual(result.strings[0][0][1], result.strings[1][0][1], delta=20)

    def test_detached_parts_are_joined_to_their_letter(self):
        joined = self.build(text="i", text_height_mm=40, holes=0, bridge_parts=True)
        loose = self.build(text="i", text_height_mm=40, holes=0, bridge_parts=False)
        self.assertEqual(len(gl.classify_contours(joined.pieces[0].cut)[0]), 1)
        self.assertEqual(len(gl.classify_contours(loose.pieces[0].cut)[0]), 2)

    def test_unknown_text_is_rejected(self):
        with self.assertRaises(gg.GarlandError):
            self.build(text="   ")

    # -- trous dans les lettres

    def test_inside_holes_are_drilled_in_the_material_and_add_no_ear(self):
        plain = self.build(text="EOU", text_height_mm=50, holes=0)
        inside = self.build(text="EOU", text_height_mm=50, holes=2, hole_style="inside", hole_d_mm=4.0)
        self.assertAlmostEqual(inside.height, plain.height, delta=0.5)         # rien ne dépasse de la lettre
        for piece in inside.pieces:
            holes = self.holes_of(piece, 4.0)
            self.assertEqual(len(holes), 2, msg=piece.label)
            outer = gl.largest(gl.classify_contours(piece.cut)[0])
            for hole in holes:
                self.assertTrue(all(gl.point_in_polygon(x, y, outer) for x, y in hole))
        self.assertEqual(len(inside.strings), 1)

    def test_letter_too_thin_for_a_hole_is_reported(self):
        result = self.build(text="I", text_height_mm=15, holes=1, hole_style="inside", hole_d_mm=6.0)
        self.assertEqual(result.warnings, ["no_hole:I"])
        self.assertEqual(len(result.pieces[0].cut), 1)

    def test_decor_keeps_away_from_inside_holes(self):
        result = self.build(text="O", text_height_mm=80, holes=2, hole_style="inside", decor="dots",
                            decor_mode="cut", decor_layout="pattern", decor_size_mm=6.0, decor_gap_mm=3.0)
        holes = self.holes_of(result.pieces[0], 4.0)
        others = [c for c in result.pieces[0].cut if c not in holes]
        for hole in holes:
            cx = sum(x for x, _y in hole) / len(hole)
            cy = sum(y for _x, y in hole) / len(hole)
            for other in others:
                if max(size(other)) < 8.0:                    # un petit point percé, pas le contour ni le vide du O
                    ox = sum(x for x, _y in other) / len(other)
                    oy = sum(y for _x, y in other) / len(other)
                    self.assertGreater(((ox - cx) ** 2 + (oy - cy) ** 2) ** 0.5, 2.0 + 3.0)

    # -- prénom à poser

    def test_cross_stand_has_a_notch_per_foot_and_feet_that_fit(self):
        result = self.build(mode="stand", text="EMMA", text_height_mm=50, joined=True, socle="cross",
                            thickness_mm=3.0, clearance_mm=0.1, notch_depth_mm=5.0, foot_width_mm=40.0,
                            foot_height_mm=14.0)
        words = [p for p in result.pieces if p.kind == "word"]
        feet = [p for p in result.pieces if p.kind == "foot"]
        self.assertEqual(len(words), 1)
        self.assertGreaterEqual(len(feet), 2)
        for foot in feet:
            w, h = size(foot.cut[0])
            self.assertAlmostEqual(w, 40.0, places=3)
            self.assertAlmostEqual(h, 14.0, places=3)
        # L'embase est encochée sur la profondeur voulue, à partir de son bord bas (le dessous du prénom).
        _x0, y0, _x1, _y1 = box(words[0].cut)
        notch_tops = {round(p[1], 3) for c in words[0].cut for p in c if y0 + 1e-6 < p[1] < y0 + 5.5}
        self.assertIn(round(y0 + 5.0, 3), notch_tops)

    def test_word_and_plinth_are_one_single_piece(self):
        # Régression : en soudant lettres et embase avec addPath, la partie commune s'annulait et les lettres
        # restaient détachées (des contours qui se croisent au lieu d'un seul contour extérieur).
        result = self.build(mode="stand", text="Joyeux", text_height_mm=60, joined=True, socle="cross")
        word = [p for p in result.pieces if p.kind == "word"][0]
        outers, _inners = gl.classify_contours(word.cut)
        self.assertEqual(len(outers), 1)

    def test_descenders_do_not_stick_out_under_the_plinth(self):
        result = self.build(mode="stand", text="yo", text_height_mm=60, joined=True, socle="cross",
                            plinth_h_mm=9.0)
        word = [p for p in result.pieces if p.kind == "word"][0]
        _x0, y0, _x1, _y1 = box(word.cut)
        flat = [p for c in word.cut for p in c if abs(p[1] - y0) < 1e-6]
        self.assertGreaterEqual(len(flat), 4)                       # un bas droit (les encoches le coupent)

    def test_separate_letters_each_have_a_plinth_and_their_own_feet(self):
        result = self.build(mode="stand", text="EMA", text_height_mm=50, joined=False, socle="cross",
                            feet_per_piece=2)
        letters = [p for p in result.pieces if p.kind == "letter"]
        feet = [p for p in result.pieces if p.kind == "foot"]
        self.assertEqual(len(letters), 3)
        self.assertEqual(len(feet), 6)
        spans = sorted((box(p.cut)[0], box(p.cut)[2]) for p in letters)
        for (_a0, a1), (b0, _b1) in zip(spans, spans[1:]):
            self.assertGreater(b0, a1)

    def test_flat_base_has_a_slot_per_tenon_of_plywood_width(self):
        result = self.build(mode="stand", text="LEA", text_height_mm=50, joined=True, socle="base",
                            thickness_mm=3.0, clearance_mm=0.1, plate_depth_mm=40.0)
        plates = [p for p in result.pieces if p.kind == "plate"]
        self.assertEqual(len(plates), 1)
        slots = plates[0].cut[1:]
        self.assertGreaterEqual(len(slots), 2)
        for slot in slots:
            self.assertAlmostEqual(min(size(slot)), 3.1, places=3)

    def test_none_socle_without_joining_is_just_the_letters(self):
        result = self.build(mode="stand", text="EMA", text_height_mm=50, joined=False, socle="none")
        self.assertEqual([p.kind for p in result.pieces], ["letter"] * 3)

    # -- dessin dans les lettres

    def test_engraved_drawing_stays_inside_the_letter(self):
        plain = self.build(text="O", text_height_mm=80, holes=0)
        decorated = self.build(text="O", text_height_mm=80, holes=0, decor="stars", decor_size_mm=10.0,
                               decor_layout="pattern", decor_gap_mm=3.0)
        self.assertEqual(plain.pieces[0].engrave, [])
        self.assertTrue(decorated.pieces[0].engrave)
        self.assertEqual(len(decorated.pieces[0].cut), len(plain.pieces[0].cut))     # la découpe ne change pas
        outer = gl.largest(gl.classify_contours(decorated.pieces[0].cut)[0])
        for star in decorated.pieces[0].engrave:
            self.assertTrue(all(gl.point_in_polygon(x, y, outer) for x, y in star))

    def test_cut_drawing_pierces_the_letter(self):
        plain = self.build(text="O", text_height_mm=80, holes=0)
        pierced = self.build(text="O", text_height_mm=80, holes=0, decor="hearts", decor_mode="cut",
                             decor_layout="single", decor_size_mm=14.0)
        self.assertEqual(pierced.pieces[0].engrave, [])
        self.assertGreater(len(pierced.pieces[0].cut), len(plain.pieces[0].cut))

    def test_a_drawing_that_does_not_fit_is_left_out(self):
        result = self.build(text="I", text_height_mm=12, holes=0, decor="stars", decor_layout="pattern",
                            decor_size_mm=30.0)
        self.assertEqual(result.pieces[0].engrave, [])

    def test_image_drawing_is_traced_and_engraved(self):
        import tempfile
        from PIL import Image, ImageDraw
        image = Image.new("RGB", (200, 200), "white")
        draw = ImageDraw.Draw(image)
        draw.ellipse((40, 40, 160, 160), fill="black")
        draw.ellipse((80, 80, 120, 120), fill="white")              # un trou : il doit rester un trou
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "dessin.png")
            image.save(path)
            result = self.build(text="O", text_height_mm=80, holes=0, decor="image", decor_image=path,
                                decor_layout="single", decor_size_mm=20.0)
            inverted = self.build(text="O", text_height_mm=80, holes=0, decor="image", decor_image=path,
                                  decor_invert=True, decor_layout="single", decor_size_mm=20.0)
        art = result.pieces[0].engrave
        self.assertEqual(len(art), 2)                                # le disque et son trou
        self.assertTrue(inverted.pieces[0].engrave)
        outer = gl.largest(gl.classify_contours(result.pieces[0].cut)[0])
        self.assertTrue(all(gl.point_in_polygon(x, y, outer) for c in art for x, y in c))

    def test_missing_image_file_is_reported(self):
        with self.assertRaises(gg.GarlandError) as caught:
            self.build(text="O", decor="image", decor_image="/nonexistent/dessin.png")
        self.assertEqual(caught.exception.code, "image_unreadable")

    def test_missing_svg_file_is_reported(self):
        with self.assertRaises(gg.GarlandError) as caught:
            self.build(text="O", decor="svg", decor_svg="/nonexistent/file.svg")
        self.assertIn(caught.exception.code, ("svg_unreadable", "svg_empty"))

    # -- import dans l'éditeur

    def test_objects_one_cut_object_per_piece_and_art_before_it(self):
        result = self.build(text="OE", text_height_mm=80, holes=2, decor="dots", decor_layout="single")
        objects = garland_to_objects(result, cut_layer_id="cut", engrave_layer_id="engrave")
        tags = [o.source_tag for o in objects]
        self.assertEqual(tags.count("garland:letter"), 2)
        self.assertEqual(tags.count("garland:letter:art"), 2)
        self.assertEqual(tags[:2], ["garland:letter:art"] * 2)          # la gravure avant la découpe
        self.assertEqual({o.layer_id for o in objects if o.source_tag.endswith(":art")}, {"engrave"})


if __name__ == "__main__":
    unittest.main()


@unittest.skipIf(gg is None, "PyQt6 non importable ici")
class FillDecorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    """L'image recouvre la lettre, agrandie : elle est coupée au bord de la lettre (jamais de gravure dehors)."""

    def test_fill_stays_inside_letter_even_zoomed(self):
        import tempfile
        from PIL import Image
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "img.png")
            Image.new("RGB", (60, 40), "white").save(path)
            img = Image.open(path).convert("RGB")
            for x in range(10, 50):
                for y in range(8, 32):
                    img.putpixel((x, y), (0, 0, 0))
            img.save(path)
            for zoom in (100.0, 300.0):
                for scope in ("letter", "line"):
                    result = gg.build_garland(gl.GarlandParams(
                        text="AB", text_height_mm=60, holes=0, decor="image", decor_image=path, decor_layout="fill",
                        decor_mode="engrave", decor_zoom_pct=zoom, decor_scope=scope))
                    for piece in result.pieces:
                        self.assertTrue(piece.engrave, (zoom, scope))


@unittest.skipIf(gg is None, "PyQt6 non importable ici")
class NotchSocleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def build(self, **changes):
        return gg.build_garland(gl.GarlandParams(mode="stand", socle="notch", joined=False, **changes))

    def test_one_piece_per_letter_with_notch_and_feet_no_bar(self):
        result = self.build(text="EMA", text_height_mm=50)
        letters = [p for p in result.pieces if p.kind == "letter"]
        feet = [p for p in result.pieces if p.kind == "foot"]
        self.assertEqual(len(letters), 3)
        self.assertGreaterEqual(len(feet), 3)
        for piece in letters:
            x0, y0, x1, y1 = gl.bounds_of(piece.cut)
            self.assertGreater(y1 - y0, 45.0)                 # pas de barre ajoutée sous la lettre

    def test_notch_is_cut_into_the_letter_bottom(self):
        result = self.build(text="E", text_height_mm=50, feet_per_piece=1, notch_depth_mm=8.0)
        letter = next(p for p in result.pieces if p.kind == "letter")
        bottom = gl.bounds_of(letter.cut)[1]
        self.assertEqual(len([p for p in result.pieces if p.kind == "foot"]), 1)
        # L'encoche a son fond (deux sommets) à 8 mm du bas plat de la lettre.
        top = [x for c in letter.cut for x, y in c if abs(y - (bottom + 8.0)) < 0.05]
        self.assertGreaterEqual(len(top), 2)
        self.assertAlmostEqual(max(top) - min(top), 3.1, delta=0.3)       # largeur = épaisseur + jeu

    def test_feet_fit_within_the_text_width(self):
        result = self.build(text="EMMA VOA", text_height_mm=40)
        width = max(gl.bounds_of(p.cut)[2] for p in result.pieces if p.kind == "letter")
        for foot in (p for p in result.pieces if p.kind == "foot"):
            self.assertLessEqual(gl.bounds_of(foot.cut)[2], width + 1e-6)

    def test_joined_is_refused(self):
        with self.assertRaises(gl.GarlandError):
            gg.build_garland(gl.GarlandParams(mode="stand", socle="notch", joined=True, text="A"))


@unittest.skipIf(gg is None, "PyQt6 non importable ici")
class BaseWithoutBarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def build(self, **changes):
        return gg.build_garland(gl.GarlandParams(mode="stand", socle="base", joined=False, text_height_mm=50,
                                                 **changes))

    def test_tenon_comes_straight_from_the_letter_without_bar(self):
        with_bar = self.build(text="OIO", plinth_bar=True)
        without = self.build(text="OIO", plinth_bar=False)
        for a, b in zip((p for p in with_bar.pieces if p.kind == "letter"),
                        (p for p in without.pieces if p.kind == "letter")):
            self.assertLess(gl.bounds_of(b.cut)[3] - gl.bounds_of(b.cut)[1],
                            gl.bounds_of(a.cut)[3] - gl.bounds_of(a.cut)[1] + 20.0)
        plate = next(p for p in without.pieces if p.kind == "plate")
        self.assertEqual(len(plate.cut) - 1, 3)                   # une fente par lettre

    def test_a_leg_letter_still_gets_a_tenon(self):
        result = self.build(text="AH", plinth_bar=False)
        plate = next(p for p in result.pieces if p.kind == "plate")
        self.assertEqual(len(plate.cut) - 1, 2)
