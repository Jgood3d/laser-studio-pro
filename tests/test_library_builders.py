"""Générateurs de la bibliothèque (bloc-note, cadre 10x15 éclairé, lampe télé rétro, chevalet) : SVG fournis, textes
bien placés, réglages sans pièce invalide ni motifs superposés. Bibliothèque standard + svg.path uniquement."""
import os
import re
import sys
import unittest
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_library import LIBRARY   # noqa: E402

from laser_studio_plugins.tools.library import builders   # noqa: E402
from laser_studio_plugins.tools.library.catalog import load_catalog, _unit   # noqa: E402

try:
    from svg.path import parse_path
except ImportError:  # svg.path manquant
    parse_path = None

SVG = "{http://www.w3.org/2000/svg}"
LOCATION = {
    "support-bloc-note-stylo": "bureau",
    "cadre-photo-10x15-eclaire": "cadres",
    "lampe-tele-retro": "lampes",
    "chevalet-photo": "supports",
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
                svg = builders.lampe_tele_retro({"thickness": value})
                paths = _paths(svg)
                wx0, wx1 = None, None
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
                top = window[1] + builders._LAMPE_NAME_ZONE[0] * (window[3] - window[1])
                bottom = window[1] + builders._LAMPE_NAME_ZONE[1] * (window[3] - window[1])
                self.assertTrue(top < y < bottom + 3.0)
                self.assertFalse(window[0] <= x <= window[2], "le texte est dans la fenêtre de l'écran")


class FrameTests(unittest.TestCase):
    def test_no_invalid_piece_over_the_whole_range(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/cadre-photo-10x15-eclaire"))
        thickness, depth = info.parameters
        for t in _frange(thickness.minimum, thickness.maximum, thickness.step):
            for d in _frange(depth.minimum, depth.maximum, 1.0):
                with self.subTest(thickness=t, depth=d):
                    svg = builders.cadre_photo_10x15_eclaire({"thickness": t, "depth": d})
                    side = _paths(svg)["cote_1_outer"] if "cote_1_outer" in _paths(svg) else None
                    self.assertIsNotNone(side)
                    self.assertTrue(side.rstrip().endswith("Z"))

    def test_depth_is_raised_to_keep_a_bridge_beside_the_mortises(self):
        too_deep_for_wood = builders.cadre_photo_10x15_eclaire({"thickness": 5.0, "depth": 15.0})
        minimal = builders.cadre_photo_10x15_eclaire({"thickness": 5.0, "depth": 17.0})
        self.assertEqual(too_deep_for_wood, minimal)

    def test_minimum_depth_of_the_card_is_safe_for_the_thickest_wood(self):
        info = next(i for c in load_catalog([LIBRARY]) for i in c.items if i.key.endswith("/cadre-photo-10x15-eclaire"))
        thickness, depth = info.parameters
        self.assertGreaterEqual(depth.minimum, 2 * thickness.maximum + 7.0)


@unittest.skipIf(parse_path is None, "svg.path manquant")
class NotepadMotifTests(unittest.TestCase):
    def _vertical_extents(self, kind, height):
        values = dict(builders.NOTEPAD_DEFAULTS, motif=float(kind), bloc_h=float(height))
        extents = []
        for pid, d in _paths(builders.notepad_holder_svg(values)).items():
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
                        self.assertGreaterEqual(top - bottom, builders.NOTEPAD_MOTIF_MIN_GAP_MM - 0.01)

    def test_default_height_keeps_the_usual_number_of_motifs(self):
        expected = {1: 5, 2: 4, 3: 3, 4: 6, 5: 4, 6: 3, 7: 4, 8: 3}
        for kind, count in expected.items():
            with self.subTest(kind=kind):
                self.assertEqual(len(self._vertical_extents(kind, 78)), count)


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
