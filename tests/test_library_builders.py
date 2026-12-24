"""Générateurs de la bibliothèque (bloc-note, cadre 10x15 éclairé, lampe télé rétro, chevalet) : SVG fournis, textes
bien placés, réglages sans pièce invalide ni motifs superposés. Bibliothèque standard + svg.path uniquement."""
import os
import random
import re
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_library import LIBRARY   # noqa: E402

from laser_studio_plugins.tools.library import bloc_note, boite_led, builders, cadre_eclaire, lampe_tele   # noqa: E402
from laser_studio_plugins.tools.library.catalog import load_catalog, _unit   # noqa: E402

try:
    from svg.path import parse_path
except ImportError:  # svg.path manquant
    parse_path = None

_app = None


def setUpModule():
    """Application Qt gardée pour tout le fichier, polices du programme chargées avant tout texte (comme
    tools/run_tests.py) : le paquet RPM lance ce fichier seul."""
    global _app
    try:
        from PyQt6.QtWidgets import QApplication
        from laser_studio.ui.fonts import load_bundled_fonts
    except ImportError:   # PyQt6 manquant : les tests qui en ont besoin sont ignorés
        return
    _app = QApplication.instance() or QApplication([])
    load_bundled_fonts()


SVG = "{http://www.w3.org/2000/svg}"
LOCATION = {
    "support-bloc-note-stylo": "bureau",
    "cadre-photo-10x15-eclaire": "cadres",
    "lampe-tele-retro": "lampes",
    "chevalet-photo": "bureau",
    "boite-lumineuse-led": "lampes",
    "arbre-de-vie-prenoms": "maison",
}


def _frange(low, high, step):
    value = low
    while value <= high + 1e-9:
        yield round(value, 6)
        value += step


def _numbers(d):
    values = [float(v) for v in re.findall(r"-?\d+\.?\d*", d)]
    return values[0::2], values[1::2]


def _paths(svg):
    return {el.get("id"): el.get("d") for el in ET.fromstring(svg).iter(SVG + "path")}


def _text_position(svg):
    for el in ET.fromstring(svg).iter(SVG + "text"):
        return float(el.get("x")), float(el.get("y"))
    raise AssertionError("pas de texte")


class ShippedDrawingsTests(unittest.TestCase):
    def test_every_provided_svg_is_the_default_drawing_of_its_builder(self):
        for name, category in LOCATION.items():
            with self.subTest(name):
                path = os.path.join(LIBRARY, category, name, name + ".svg")
                with open(path, encoding="utf-8", newline="") as handle:
                    shipped = handle.read()
                self.assertEqual(shipped, builders.BUILDERS[name](builders.DEFAULTS[name]))

    def test_every_builder_has_a_model_in_the_catalog(self):
        keys = {item.key for category in load_catalog([LIBRARY]) for item in category.items}
        for name, category in LOCATION.items():
            self.assertIn(f"{category}/{name}", keys)

    def test_info_defaults_match_builder_defaults(self):
        for category in load_catalog([LIBRARY]):
            for item in category.items:
                if not item.builder:
                    continue
                for parameter in item.parameters:
                    with self.subTest(model=item.key, parameter=parameter.key):
                        self.assertEqual(parameter.default, builders.DEFAULTS[item.builder][parameter.key])


class LampTests(unittest.TestCase):
    def test_name_is_engraved_in_the_right_strip_between_the_knobs(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/lampe-tele-retro"))
        thickness = info.parameters[0]
        for value in _frange(thickness.minimum, thickness.maximum, thickness.step):
            with self.subTest(thickness=value):
                svg = lampe_tele.lampe_tele_retro({"thickness": value})
                paths = _paths(svg)
                window = None
                slots = []
                for pid, d in paths.items():
                    if not pid.startswith("facade_hole"):
                        continue
                    xs, ys = _numbers(d)
                    box = (min(xs), min(ys), max(xs), max(ys))
                    if box[2] - box[0] > 50 and box[3] - box[1] > 50:
                        window = box
                    else:
                        slots.append(box)
                outer_xs, _ = _numbers(paths["facade_outer"])
                x, y = _text_position(svg)
                right_slots = max(box[2] for box in slots if box[0] >= window[2])
                self.assertGreater(x - 6.0, right_slots, "le texte touche les fentes")
                self.assertLess(x + 6.0, max(outer_xs) - value, "le texte touche le bord")
                top = window[1] + lampe_tele._LAMPE_NAME_ZONE[0] * (window[3] - window[1])
                bottom = window[1] + lampe_tele._LAMPE_NAME_ZONE[1] * (window[3] - window[1])
                self.assertTrue(top < y < bottom + 3.0)
                self.assertFalse(window[0] <= x <= window[2], "le texte est dans la fenêtre de l'écran")


def _inside(x, y, polygon):
    inside = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside


def _to_piece(name, values, point):
    """(x, y, z) de la boîte montée -> (u, v, f) de la pièce `name` si le point est dans sa dalle, sinon None."""
    t = values["thickness"]
    length, width, height = values["length"], values["width"], values["height"]
    x, y, z = point
    slabs = {
        "Dessus": (height - t <= z <= height, (x, width - y, (z - (height - t)) / t)),
        "Dessous": (0 <= z <= t, (x, width - y, z / t)),
        "Face_avant": (0 <= y <= t, (x, height - z, y / t)),
        "Face_arriere": (width - t <= y <= width, (x, height - z, (y - (width - t)) / t)),
        "Cote_gauche": (0 <= x <= t, (y, height - z, x / t)),
        "Cote_droit": (length - t <= x <= length, (y, height - z, (x - (length - t)) / t)),
    }
    found, coords = slabs[name]
    return coords if found else None


class LightBoxTests(unittest.TestCase):
    SIZES = ((3.0, 150.0, 50.0, 30.0), (5.0, 60.0, 30.0, 24.0), (3.6, 87.0, 41.0, 33.0), (4.0, 120.0, 45.0, 40.0))

    def _values(self, thickness, length, width, height):
        return dict(boite_led.BOITE_LED_DEFAULTS, thickness=thickness, length=length, width=width, height=height)

    def test_the_six_pieces_fill_the_shell_without_overlap_or_gap(self):
        rng = random.Random(7)
        for size in self.SIZES:
            values = self._values(*size)
            t, length, width, height = size
            pieces = boite_led.boite_led_pieces(values)
            self.assertEqual(sorted(pieces),
                             ["Cote_droit", "Cote_gauche", "Dessous", "Dessus", "Face_arriere", "Face_avant"])
            for _ in range(6000):
                point = (rng.uniform(0, length), rng.uniform(0, width), rng.uniform(0, height))
                shell = min(point[0], length - point[0], point[1], width - point[1], point[2], height - point[2]) < t
                hits = 0
                for name, (outline, _, _) in pieces.items():
                    local = _to_piece(name, values, point)
                    if local and _inside(local[0], local[1], outline):
                        hits += 1
                with self.subTest(size=size, point=point):
                    self.assertEqual(hits, 1 if shell else 0)

    def test_placement_agrees_with_the_inverse_mapping(self):
        rng = random.Random(11)
        values = self._values(*self.SIZES[0])
        pieces = boite_led.boite_led_pieces(values)
        for name, (_, w, h) in pieces.items():
            place = boite_led.boite_led_placement(name, values)
            for _ in range(20):
                u, v, f = rng.uniform(0, w), rng.uniform(0, h), rng.random()
                back = _to_piece(name, values, place(u, v, f))
                self.assertIsNotNone(back)
                for got, want in zip(back, (u, v, f)):
                    self.assertAlmostEqual(got, want, places=9)

    def test_every_piece_is_one_solid_polygon_over_the_whole_range(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/boite-lumineuse-led"))
        ranges = {p.key: p for p in info.parameters}
        for t in _frange(ranges["thickness"].minimum, ranges["thickness"].maximum, 0.5):
            for length in (ranges["length"].minimum, 150.0, ranges["length"].maximum):
                for width in (ranges["width"].minimum, ranges["width"].maximum):
                    for height in (ranges["height"].minimum, ranges["height"].maximum):
                        values = self._values(t, length, width, height)
                        pieces = boite_led.boite_led_pieces(values)
                        volume = 0.0
                        for name, (outline, w, h) in pieces.items():
                            xs, ys = [p[0] for p in outline], [p[1] for p in outline]
                            with self.subTest(size=(t, length, width, height), piece=name):
                                self.assertAlmostEqual(min(xs), 0.0)
                                self.assertAlmostEqual(max(xs), w)
                                self.assertAlmostEqual(max(ys), h)
                                # Un coin relié au reste par un seul point ferait un contour qui se touche lui-même.
                                self.assertEqual(len(set(outline)), len(outline))
                            volume += abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1)
                                              in zip(outline, outline[1:] + outline[:1]))) / 2 * t
                        shell = length * width * height - (length - 2 * t) * (width - 2 * t) * (height - 2 * t)
                        self.assertAlmostEqual(volume, shell, places=6)

    def test_text_is_a_cut_text_in_the_top_plate_and_can_be_replaced(self):
        svg = boite_led.boite_led_svg(boite_led.BOITE_LED_DEFAULTS)
        root = ET.fromstring(svg)
        label = "{http://www.inkscape.org/namespaces/inkscape}label"
        cut = next(g for g in root.iter(SVG + "g") if g.get(label) == "Cut")
        texts = [el for el in cut if el.tag == SVG + "text"]
        self.assertEqual(len(texts), 1)
        self.assertIn("stroke:#ff0000", texts[0].get("style"))
        self.assertEqual("".join(texts[0].itertext()).strip(), "Emy")
        self.assertGreater(float(texts[0].get("data-stencil-bridge")), 0)
        self.assertGreaterEqual(float(texts[0].get("data-stencil-bridge-min")), 1.0)
        self.assertFalse(list(root.iter(SVG + "mask")))
        dessus = _paths(svg)["dessus_outer"]
        xs, ys = _numbers(dessus)
        x, y = _text_position(svg)
        self.assertTrue(min(xs) < x < max(xs) and min(ys) < y < max(ys))

    def test_cable_hole_follows_the_side_size(self):
        base = boite_led.BOITE_LED_DEFAULTS
        self.assertEqual(boite_led.boite_led_cable_diameter(base), 6.0)
        self.assertEqual(boite_led.boite_led_cable_diameter(dict(base, cable=0.0)), 0.0)
        small = dict(base, width=30.0, height=24.0, thickness=5.0, cable=12.0)
        room = 24.0 - 10.0 - 8.0
        self.assertEqual(boite_led.boite_led_cable_diameter(small), room)
        self.assertIn("face_arriere_cable", boite_led.boite_led_svg(base))
        self.assertNotIn("cote_droit_cable", boite_led.boite_led_svg(base))
        self.assertNotIn("face_arriere_cable", boite_led.boite_led_svg(dict(base, cable=0.0)))


class FrameTests(unittest.TestCase):
    def test_no_invalid_piece_over_the_whole_range(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/cadre-photo-10x15-eclaire"))
        params = {p.key: p for p in info.parameters}
        thickness, depth = params["thickness"], params["depth"]
        for t in _frange(thickness.minimum, thickness.maximum, thickness.step):
            for d in _frange(depth.minimum, depth.maximum, 1.0):
                with self.subTest(thickness=t, depth=d):
                    svg = cadre_eclaire.cadre_photo_10x15_eclaire({"thickness": t, "depth": d})
                    side = _paths(svg).get("cote_1_outer")
                    self.assertIsNotNone(side)
                    self.assertTrue(side.rstrip().endswith("Z"))

    def test_depth_is_raised_to_keep_a_bridge_beside_the_mortises(self):
        too_deep_for_wood = cadre_eclaire.cadre_photo_10x15_eclaire({"thickness": 5.0, "depth": 15.0})
        minimal = cadre_eclaire.cadre_photo_10x15_eclaire({"thickness": 5.0, "depth": 17.0})
        self.assertEqual(too_deep_for_wood, minimal)

    def test_minimum_depth_of_the_card_is_safe_for_the_thickest_wood(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/cadre-photo-10x15-eclaire"))
        params = {p.key: p for p in info.parameters}
        thickness, depth = params["thickness"], params["depth"]
        self.assertGreaterEqual(depth.minimum, 2 * thickness.maximum + 7.0)


@unittest.skipIf(parse_path is None, "svg.path manquant")
class NotepadMotifTests(unittest.TestCase):
    def _vertical_extents(self, kind, height):
        values = dict(bloc_note.NOTEPAD_DEFAULTS, motif=float(kind), bloc_h=float(height))
        extents = []
        for pid, d in _paths(bloc_note.notepad_holder_svg(values)).items():
            if not pid.startswith("motif"):
                continue
            ys = [seg.point(i / 20.0).imag for seg in parse_path(d) for i in range(21)]
            extents.append((min(ys), max(ys)))
        return sorted(extents)

    def test_motifs_never_overlap_nor_come_closer_than_the_minimum_gap(self):
        for kind in range(1, 9):
            for height in range(30, 221, 5):
                with self.subTest(kind=kind, bloc_h=height):
                    extents = self._vertical_extents(kind, height)
                    self.assertGreaterEqual(len(extents), 1)
                    for (_, bottom), (top, _) in zip(extents, extents[1:]):
                        self.assertGreaterEqual(top - bottom, bloc_note.NOTEPAD_MOTIF_MIN_GAP_MM - 0.01)

    def test_default_height_keeps_the_usual_number_of_motifs(self):
        expected = {1: 5, 2: 4, 3: 3, 4: 6, 5: 4, 6: 3, 7: 4, 8: 3}
        for kind, count in expected.items():
            with self.subTest(kind=kind):
                self.assertEqual(len(self._vertical_extents(kind, 78)), count)


@unittest.skipIf(parse_path is None, "svg.path manquant")
class LightBoxImportTests(unittest.TestCase):
    """Import réel : le texte devient un texte de découpe modifiable de la fiche."""

    def test_text_field_is_listed_and_imported_as_a_cut(self):
        try:
            from test_library import find_texts, read_model
        except ImportError:   # PyQt6 manquant
            self.skipTest("PyQt6 manquant")
        path = os.path.join(LIBRARY, "lampes", "boite-lumineuse-led", "boite-lumineuse-led.svg")
        self.assertEqual([(f.key, f.text, f.family) for f in find_texts(path)],
                         [("Texte lumineux", "Emy", "Rubik")])
        kinds = [(o.kind, o.layer_id) for o in read_model(path)]
        self.assertEqual(kinds.count(("text", "cut")), 1)       # « Emy » : aucune lettre fermée, texte conservé
        self.assertEqual(kinds.count(("svg_path", "cut")), 7)   # six pièces et le trou de câble

    def test_closed_letters_get_stencil_bridges(self):
        try:
            from laser_studio.vector.boolean_ops import stencil_bridges
            from test_library import read_model
        except ImportError:   # PyQt6 manquant
            self.skipTest("PyQt6 manquant")
        path = os.path.join(LIBRARY, "lampes", "boite-lumineuse-led", "boite-lumineuse-led.svg")
        objects = read_model(path, texts={"Texte lumineux": "Boa 806"})
        kinds = [(o.kind, o.layer_id) for o in objects]
        self.assertEqual(kinds.count(("text", "cut")), 0)       # devenu un tracé, avec ses ponts
        self.assertEqual(kinds.count(("svg_path", "cut")), 8)
        lettering = next(o for o in objects if o.name == "Texte lumineux")
        # Plus aucun îlot : les ponts relient le centre de chaque lettre fermée à la planche.
        self.assertIsNone(stencil_bridges(lettering.world_path(), 1.0))


class UnitAndCategoryTests(unittest.TestCase):
    def test_empty_unit_is_kept_and_missing_unit_defaults_to_mm(self):
        self.assertEqual(_unit(None), "mm")
        self.assertEqual(_unit(""), "")
        self.assertEqual(_unit("°"), "°")

    def test_notepad_motif_has_no_unit(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/support-bloc-note-stylo"))
        units = {p.key: p.unit for p in info.parameters}
        self.assertEqual(units["motif"], "")
        self.assertEqual(units["bloc_w"], "mm")

    def test_frames_category_title_is_translated(self):
        titles = {}
        for language in ("fr", "en", "de", "es"):
            titles[language] = next(c.title for c in load_catalog([LIBRARY], language) if c.key == "cadres")
        self.assertEqual(titles["fr"], "Cadres photo")
        self.assertEqual(len(set(titles.values())), 4)


if __name__ == "__main__":
    unittest.main()
