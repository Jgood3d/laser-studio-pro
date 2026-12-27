"""Générateurs de la bibliothèque (bloc-note, cadre 10x15 éclairé, lampe télé rétro, chevalet) : SVG fournis, textes
bien placés, réglages sans pièce invalide ni motifs superposés. Bibliothèque standard + svg.path uniquement."""
import os
import random
import re
import unittest
import xml.etree.ElementTree as ET

import support  # noqa: F401
from test_library import LIBRARY   # noqa: E402

from laser_studio_plugins.tools.library import (   # noqa: E402
    bac_rangement, bloc_note, boite_led, builders, cadre_eclaire, lampe_tele, marque_page)
from laser_studio_plugins.tools.library.catalog import load_catalog, _unit   # noqa: E402

try:
    from svg.path import parse_path
except ImportError:  # svg.path missing
    parse_path = None

_app = None


def setUpModule():
    """Application Qt gardée pour tout le fichier, polices du programme chargées avant tout texte (comme
    tools/run_tests.py) : le paquet RPM lance ce fichier seul."""
    global _app
    try:
        from PyQt6.QtWidgets import QApplication
        from laser_studio.ui.fonts import load_bundled_fonts
    except ImportError:   # PyQt6 missing: the tests that need it are skipped
        return
    _app = QApplication.instance() or QApplication([])
    load_bundled_fonts()


SVG = "{http://www.w3.org/2000/svg}"
LOCATION = {
    "support-bloc-note-stylo": "bureau",
    "cadre-photo-10x15-eclaire": "cadres",
    "lampe-tele-retro": "lampes",
    "chevalet-photo": "bureau",
    "bac-rangement": "bureau",
    "marque-page-personnalisable": "bureau",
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


class BookmarkTests(unittest.TestCase):
    """Marque-pages : chaque forme, disposition et liseré mesure ce qu'elle doit et garde tout dans la matière."""

    @staticmethod
    def _svg(**values):
        return marque_page.marque_page({**marque_page.MARQUE_PAGE_DEFAULTS, **values})

    @staticmethod
    def _outline(corners, inset=0.0, steps=24):
        path = parse_path(marque_page.contour(corners, inset))
        return [(p.real, p.imag) for segment in path for p in (segment.point(k / steps) for k in range(steps))]

    def test_the_sheet_offers_every_shape(self):
        item = next(i for c in load_catalog([LIBRARY]) for i in c.items
                    if i.key == "bureau/marque-page-personnalisable")
        shape = next(p for p in item.parameters if p.key == "shape")
        self.assertEqual([int(v) for v in shape.choices], list(marque_page.SHAPES))

    @unittest.skipIf(parse_path is None, "svg.path absent")
    def test_shapes_measure_140_by_50(self):
        for number in marque_page.SHAPES:
            points = self._outline(marque_page.shape_corners(number))
            xs, ys = zip(*points)
            with self.subTest(shape=number):
                # The rounded tip of the original drawing of shape 2 stops at 137.8 mm.
                height = 137.84 if number == 2 else 140.0
                self.assertAlmostEqual(max(xs) - min(xs), 50.0, delta=0.05)
                self.assertAlmostEqual(max(ys) - min(ys), height, delta=0.05)

    @unittest.skipIf(parse_path is None, "svg.path absent")
    def test_hole_area_and_borders_stay_in_the_material(self):
        for number, shape in marque_page.SHAPES.items():
            corners = marque_page.shape_corners(number)
            outline = self._outline(corners)
            borders = [self._outline(corners, inset) for inset in (1.6, 2.0, 3.0)]
            hole = 3.0
            with self.subTest(shape=number):
                self.assertGreater(min(abs(complex(x - 25, y - shape.hole_y)) for x, y in outline) - hole, 2.5)
                self.assertGreater(min(abs(complex(x - 25, y - shape.hole_y)) for x, y in borders[-1]) - hole, 0.2)
                self.assertGreater(shape.area[1] - shape.hole_y - hole, 2.0, "le trou touche l'image")
                x0, y0, x1, y1 = shape.area
                for k in range(11):
                    x, y = x0 + (x1 - x0) * k / 10, y0 + (y1 - y0) * k / 10
                    for point in ((x, y0), (x, y1), (x0, y), (x1, y)):
                        self.assertTrue(_inside(*point, borders[-1]), f"zone hors du liseré : {point}")
                for border, inset in zip(borders, (1.6, 2.0, 3.0)):
                    for x, y in border:
                        self.assertTrue(_inside(x, y, outline), "liseré hors du contour")
                        near = min(abs(complex(x - a, y - b)) for a, b in outline)
                        self.assertGreater(near, inset - 0.05)

    def test_layouts_give_the_expected_texts_and_image(self):
        for number in marque_page.SHAPES:
            for layout, texts, image in ((1, 2, 1), (2, 0, 1), (3, 2, 0)):
                with self.subTest(shape=number, layout=layout):
                    svg = self._svg(shape=number, layout=layout)
                    self.assertEqual(svg.count("<text "), texts)
                    self.assertEqual(svg.count('data-image="Image"'), image)

    def test_hole_and_border_choices(self):
        self.assertNotIn("trou_ruban", self._svg(hole=0))
        self.assertIn('r="3"', self._svg(hole=6))
        self.assertEqual([self._svg(border=b).count('id="filet_') for b in (0, 1, 2)], [0, 1, 2])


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


class TrayTests(unittest.TestCase):
    """Bac de rangement (bac_rangement.py), repris de cinq DXF."""

    @staticmethod
    def values(**kw):
        return dict(bac_rangement.BAC_DEFAULTS, clearance=0.0, **kw)

    @staticmethod
    def area(outline):
        return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(outline, outline[1:] + outline[:1]))) / 2

    def test_the_default_model_is_that_of_the_original_files(self):
        pieces = bac_rangement.bac_pieces(self.values())
        self.assertEqual({name: size for name, (_o, *size) in pieces.items()}, {
            "Cote_gauche": [200.0, 100.0], "Cote_droit": [200.0, 100.0], "Dessous": [200.0, 86.0],
            "Arriere": [86.0, 100.0], "Avant": [86.0, 70.0]})
        side = pieces["Cote_gauche"][0]
        self.assertEqual(side[:3], [(0.0, 30.0), (80.0, 0.0), (200.0, 0.0)])
        tenons = [a for a, _b in bac_rangement.bac_tenons(0.0, 200.0, 5.0)]
        self.assertEqual(tenons, [10.0, 31.875, 53.75, 75.625, 97.5, 119.375, 141.25, 163.125, 185.0])

    def test_the_parts_fill_the_walls_without_overlap_or_gap(self):
        rng = random.Random(5)
        for kw in ({}, {"thickness": 6.0, "length": 300.0, "width": 120.0, "finger": 8.0},
                   {"thickness": 2.5, "length": 80.0, "width": 50.0, "height_back": 40.0, "height_front": 30.0,
                    "slope": 580.0},
                   {"height_front": 400.0, "height_back": 60.0}):
            values = self.values(**kw)
            t, length, width, back, front, slope, _finger = bac_rangement.bac_sizes(values)
            pieces = bac_rangement.bac_pieces(values)
            inverse = {"Cote_gauche": lambda x, y, z: (y >= width - t, (x, back - z)),
                       "Cote_droit": lambda x, y, z: (y <= t, (length - x, back - z)),
                       "Dessous": lambda x, y, z: (z <= t, (x, y)),
                       "Arriere": lambda x, y, z: (x >= length - t, (y, back - z)),
                       "Avant": lambda x, y, z: (x <= t, (y, front - z))}
            for _ in range(6000):
                x, y, z = rng.uniform(0, length), rng.uniform(0, width), rng.uniform(0, back)
                hits = [name for name, local in inverse.items()
                        if local(x, y, z)[0] and _inside(*local(x, y, z)[1], pieces[name][0])]
                top = min(back, front + (back - front) * x / slope)
                in_side = y < t or y > width - t
                low_front = x < t and not in_side
                shell = z < (top if in_side else front if low_front else back) and (
                    in_side or z < t or x < t or x > length - t)
                with self.subTest(kw=kw, point=(x, y, z)):
                    self.assertEqual(len(hits), 1 if shell else 0, hits)
            for name, (outline, _w, _h) in pieces.items():            # the drawing goes where the picture shows it
                place = bac_rangement.bac_placement(name, values)
                for u, v in outline[::7]:
                    slab, local = inverse[name](*place(u, v, 0.5))
                    self.assertTrue(slab)
                    self.assertAlmostEqual(local[0], u)
                    self.assertAlmostEqual(local[1], v)

    def test_every_setting_gives_whole_parts(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/bac-rangement"))
        ranges = {p.key: p for p in info.parameters}
        ends = {key: (p.minimum, p.maximum) for key, p in ranges.items()}
        self.assertEqual(set(ends), set(bac_rangement.BAC_DEFAULTS))
        rng = random.Random(9)
        for _ in range(400):
            values = {key: rng.choice(bounds) for key, bounds in ends.items()}
            with self.subTest(values=values):
                t = values["thickness"]
                for name, (outline, w, h) in bac_rangement.bac_pieces(values).items():
                    xs, ys = [p[0] for p in outline], [p[1] for p in outline]
                    self.assertAlmostEqual(min(xs), 0.0)
                    self.assertAlmostEqual(max(xs), w)
                    self.assertAlmostEqual(max(ys), h)
                    for a, b in zip(outline, outline[1:] + outline[:1]):
                        self.assertGreater(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1.0, name)   # no crossed tenon
                    self.assertGreater(self.area(outline), (w - 2 * t) * (h - 2 * t) * 0.5)

    def test_the_clearance_widens_the_notches_only(self):
        tight, loose = (bac_rangement.bac_pieces(dict(self.values(), clearance=c)) for c in (0.0, 0.4))
        for name in ("Arriere", "Avant"):
            self.assertEqual(tight[name], loose[name])
        self.assertLess(self.area(loose["Cote_gauche"][0]), self.area(tight["Cote_gauche"][0]))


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
                                # A corner joined by a single point would make a self-touching outline.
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
        except ImportError:   # PyQt6 missing
            self.skipTest("PyQt6 manquant")
        path = os.path.join(LIBRARY, "lampes", "boite-lumineuse-led", "boite-lumineuse-led.svg")
        self.assertEqual([(f.key, f.text, f.family) for f in find_texts(path)],
                         [("Texte lumineux", "Emy", "Rubik")])
        kinds = [(o.kind, o.layer_id) for o in read_model(path)]
        self.assertEqual(kinds.count(("text", "cut")), 1)       # "Emy": no closed letter, text kept
        self.assertEqual(kinds.count(("svg_path", "cut")), 7)   # six pieces and the cable hole

    def test_closed_letters_get_stencil_bridges(self):
        try:
            from laser_studio.vector.boolean_ops import stencil_bridges
            from test_library import read_model
        except ImportError:   # PyQt6 missing
            self.skipTest("PyQt6 manquant")
        path = os.path.join(LIBRARY, "lampes", "boite-lumineuse-led", "boite-lumineuse-led.svg")
        objects = read_model(path, texts={"Texte lumineux": "Boa 806"})
        kinds = [(o.kind, o.layer_id) for o in objects]
        self.assertEqual(kinds.count(("text", "cut")), 0)       # turned into a path, with its tabs
        self.assertEqual(kinds.count(("svg_path", "cut")), 8)
        lettering = next(o for o in objects if o.name == "Texte lumineux")
        # No more islands: the tabs connect the centre of each closed letter to the board.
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
