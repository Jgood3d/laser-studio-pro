"""Modèles à dimensions réglables décrits par un fichier (drawing.json) : formules, format, bornes, modèle en erreur ou
trop récent, et bac de rangement identique à celui de l'ancien générateur Python."""
import itertools
import json
import os
import random
import shutil
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
from types import SimpleNamespace
from unittest import mock

import support
from test_library import LIBRARY, import_svg   # noqa: E402

from laser_studio_plugins.tools.library import builders, catalog, drawing, formula, parametric   # noqa: E402
from laser_studio_plugins.tools.library.drawing import Drawing, DrawingError, NewerToolError   # noqa: E402

SVG = "{http://www.w3.org/2000/svg}"
LABEL = "{http://www.inkscape.org/namespaces/inkscape}label"
TRAY = "bureau/bac-rangement"
VALUES = {"width": 100.0, "thickness": 3.0, "clearance": 0.2}
SQUARE = [[0, 0], ["width", 0], ["width", 50], [0, 50]]


def describe(pieces=None, rows=None, **more):
    pieces = pieces or {"Plaque": {"outline": SQUARE}}
    layout = {"rows": rows or [list(pieces)], "gap": 5, "margin": 5}
    return {"title": "Essai", "pieces": pieces, "layout": layout, **more}


def plate(*shapes, **more):
    return describe({"Plaque": {"outline": SQUARE, "shapes": list(shapes)}}, **more)


def draw(data, **values):
    values = {**VALUES, **values}
    return Drawing(json.dumps(data).encode(), values).svg(values)


def elements(svg, tag):
    return list(ET.fromstring(svg).iter(SVG + tag))


def points(element):
    numbers = [float(part) for part in element.get("d").replace("M", "").replace("L", "").replace("Z", "").split()]
    return list(zip(numbers[::2], numbers[1::2]))


def shipped(key):
    return next(i for c in catalog.load_catalog([LIBRARY]) for i in c.items if i.key == key)


class FormulaTests(unittest.TestCase):
    NAMES = {"a": 7.0, "b": 2.0, "huge": 1e200}

    def compute(self, text):
        return formula.Formula(text, self.NAMES, "ici").compute(self.NAMES)

    def refused(self, text):
        with self.assertRaises(DrawingError) as caught:
            self.compute(text)
        return caught.exception

    def test_results(self):
        for text, expected in (("1 + 2 * 3", 7), ("(1+2)*3", 9), ("a - b - 1", 4), ("a / b / 2", 1.75),
                               ("-a + -(-b)", -5),
                               ("min(a, b, 1)", 1), ("max(a, b)", 7), ("round(2.6)", 3), ("floor(a / b)", 3),
                               ("ceil(a / b)", 4), ("abs(b - a)", 5), ("sqrt(a + b)", 3), ("sin(30)", 0.5),
                               ("cos(60)", 0.5), ("a > b", 1), ("a <= b", 0), ("(a == 7) * 5", 5), ("a != 7", 0),
                               (" 1.5 ", 1.5), (4, 4), (0.25, 0.25)):
            with self.subTest(text):
                self.assertAlmostEqual(self.compute(text), expected)

    def test_nothing_but_the_formulas_is_read(self):
        for text in ("__import__('os')", "a.real", "a.__class__", "a[0]", "'x'", '"x"', "lambda: 1", "a if b else 1",
                     "a, b", "[1]", "{1}", "a; b", "a = 1", "a := 1", "2 ** 9", "a^2", "a % 2", "a // 2", "1e9", "0x10",
                     "1_000", ".5",
                     "5.", "²", "π", "٣", "a and b", "not a", "a < b < 3", "", "  ", "(", ")", "a b", "2a",
                     "min", "min()", "min(1)", "sqrt(1, 2)", "min(1,)", "+a", "`a`",
                     "a\x00", "f'{a}'", "__builtins__", "@a", "a\\"):
            with self.subTest(text):
                self.assertIn(self.refused(text).code, ("formula", "name"))

    def test_an_unknown_function_belongs_to_a_later_version(self):
        for text in ("eval(1)", "exec(a)", "tan(a)", "open(1)", "getattr(a, b)", "a(1)"):
            with self.subTest(text):
                self.assertIsInstance(self.refused(text), NewerToolError)

    def test_impossible_calculations(self):
        for text in ("1 / 0", "a / (b - 2)", "sqrt(0 - 1)", "huge * huge", "huge * huge - huge * huge"):
            with self.subTest(text[:20]):
                self.assertEqual(self.refused(text).code, "number")
        for number in (float("nan"), float("inf"), 10 ** 400):
            self.assertEqual(self.refused(number).code, "number")
        for other in (True, None, [], {}):
            self.assertEqual(self.refused(other).code, "formula")

    def test_long_and_deep_formulas_are_refused(self):
        self.assertEqual(self.refused("+".join(["1"] * 200)).code, "limit")
        self.assertEqual(self.refused("(" * 100 + "1" + ")" * 100).code, "limit")
        self.assertEqual(self.refused("-" * 200 + "1").code, "limit")
        self.assertEqual(self.refused("abs(" * 50 + "1" + ")" * 50).code, "limit")
        self.assertEqual(self.compute("+".join(["1"] * 150)), 150)


class DrawingTests(unittest.TestCase):
    def refused(self, data, code, **values):
        with self.assertRaises(DrawingError) as caught:
            if isinstance(data, bytes):
                Drawing(data, VALUES)
            else:
                draw(data, **values)
        self.assertEqual(caught.exception.code, code, caught.exception)
        return caught.exception

    def test_tenons_go_out_and_notches_go_in_with_the_clearance(self):
        row = {"r": {"from": 0, "to": "width", "size": 10, "margin": 20, "spacing": 50}}
        for outline in (SQUARE, SQUARE[:1] + SQUARE[:0:-1]):                 # both directions of drawing
            clockwise = outline is SQUARE
            for kind, depth, play in (("tenons", -3, 0), ("notches", 3, 0.1)):
                sides = [*outline[:1], *([{kind: "r"}] if clockwise else []), *outline[1:],
                         *([] if clockwise else [{kind: "r"}])]
                svg = draw(describe({"P": {"outline": sides}}, tenons=row))
                found = points(elements(svg, "path")[0])
                corner = (5, 8) if kind == "tenons" else (5, 5)
                moved = {(round(x - corner[0], 3), round(y - corner[1], 3)) for x, y in found}
                expected = {(x, y) for a, b in ((20, 30), (70, 80)) for x in (a - play, b + play) for y in (0, depth)}
                with self.subTest(kind=kind, clockwise=clockwise):
                    self.assertEqual(moved, expected | {(0, 0), (100, 0), (100, 50), (0, 50)})

    def test_rows_of_tenons(self):
        def count(length, **more):
            row = {"from": 0, "to": length, "size": 5, "margin": 10, "spacing": 21, "at_least": 4, **more}
            outline = [[0, 0], {"tenons": "r"}, [length, 0], [length, 50], [0, 50]]
            svg = draw(describe({"P": {"outline": outline}}, tenons={"r": row}))
            return (len(points(elements(svg, "path")[0])) - 4) / 4
        self.assertEqual([count(length) for length in (30, 45, 60, 200)], [1, 3, 4, 9])
        self.assertEqual(count(200, at_least=1, spacing=600), 1)

    def test_every_tool(self):
        svg = draw(plate(
            {"circle": {"x": 10, "y": 10, "diameter": 6}},
            {"repeat": 3, "circle": {"x": "20 + i * 10", "y": 10, "diameter": "4 + i"}},
            {"when": "width > 500", "circle": {"x": 1, "y": 1, "diameter": 1}},
            {"rect": {"x": 10, "y": 20, "width": 20, "height": 10, "radius": 2}},
            {"layer": "engrave", "polygon": [[60, 20], [70, 20], [65, 30]]},
            {"slots": {"tenons": "r", "x": 90}},
            {"text": {"content": "Emma & <Léo>", "label": "Prénom \"1\"", "x": 50, "y": 40, "size": 8, "bold": True}},
            tenons={"r": {"from": 0, "to": 50, "size": 5, "margin": 5, "spacing": 20}}))
        self.assertEqual([float(c.get("r")) for c in elements(svg, "circle")], [3, 2, 2.5, 3])
        self.assertEqual([c.get("cx") for c in elements(svg, "circle")], ["15.000", "25.000", "35.000", "45.000"])
        rects = elements(svg, "rect")
        self.assertEqual((rects[0].get("rx"), len(rects)), ("2.000", 4))
        self.assertEqual([(r.get("width"), r.get("height")) for r in rects[1:]], [("3.200", "5.200")] * 3)
        layers = {g.get(LABEL): g for g in elements(svg, "g")}
        self.assertEqual([e.tag for e in layers["Engrave"]], [SVG + "path", SVG + "text"])
        text = elements(svg, "text")[0]
        self.assertEqual((text.text, text.get(LABEL)), ("Emma & <Léo>", "Prénom \"1\""))

    def test_mirror_copies_and_layout(self):
        pieces = {"A": {"outline": [[0, 0], [30, 0], [0, 20]], "shapes": [
                      {"circle": {"x": 5, "y": 5, "diameter": 2}},
                      {"text": {"content": "x", "x": 4, "y": 9, "size": 3}}]},
                  "B": {"mirror": "A"}, "Rond": {"outline": {"circle": {"x": 0, "y": 0, "diameter": 10}}}}
        svg = draw(describe(pieces, [["A", "B"], ["Rond", "Rond"]]))
        paths = {p.get("id"): p for p in elements(svg, "path")}
        self.assertEqual(points(paths["a"]), [(5, 5), (35, 5), (5, 25)])
        self.assertEqual(points(paths["b"]), [(70, 5), (40, 5), (70, 25)])
        circles = {c.get("id"): (float(c.get("cx")), float(c.get("cy"))) for c in elements(svg, "circle")}
        self.assertEqual(circles, {"a_1": (10, 10), "b_1": (65, 10), "rond": (10, 35), "rond_2": (25, 35)})
        self.assertEqual([t.get(LABEL) for t in elements(svg, "text")], ["x", "x 2"])      # two fields in the sheet
        root = ET.fromstring(svg)
        self.assertEqual((root.get("width"), root.get("height")), ("75.00mm", "45.00mm"))

    def test_texts_of_the_model_cannot_add_anything_to_the_svg(self):
        evil = '"/><script>x</script><g id="'
        svg = draw(describe({evil: {"outline": SQUARE, "shapes": [
            {"text": {"content": evil, "label": evil, "x": 1, "y": 1, "size": 5}}]}}, title="Essai") | {"title": evil})
        self.assertEqual(elements(svg, "script"), [])
        self.assertEqual(ET.fromstring(svg).find(SVG + "title").text, evil)
        for font in ("Rubik';fill:url(x)", "a\"b", 3):
            self.refused(plate({"text": {"content": "a", "x": 1, "y": 1, "size": 5, "font": font}}), "structure")
        self.refused(plate({"text": {"content": "a\x01", "x": 1, "y": 1, "size": 5}}), "structure")
        self.refused(plate({"text": {"content": "\ud800", "x": 1, "y": 1, "size": 5}}), "structure")

    def test_an_unknown_tool_belongs_to_a_later_version(self):
        for data in (describe(hinges={}), plate({"star": {"x": 1}}), plate({"layer": "mark", "polygon": SQUARE}),
                     plate({"circle": {"x": 1, "y": 1, "diameter": 2, "angle": 3}}), describe(values={"v": "tan(3)"}),
                     describe({"P": {"outline": [[0, 0], {"waves": "r"}, [9, 0], [9, 9]]}}),
                     describe({"P": {"outline": {"ellipse": {}}}}), describe({"P": {"outline": SQUARE, "bend": 1}})):
            with self.subTest(data):
                with self.assertRaises(NewerToolError):
                    draw(data)

    def test_wrong_descriptions(self):
        row = {"from": 0, "to": "width", "size": 10, "margin": 20, "spacing": 50}
        slanted = {"P": {"outline": [[0, 0], {"tenons": "r"}, [50, 10], [0, 50]]}}
        for code, data in (
                ("json", b"{"), ("json", b"\xff\xfe"), ("json", b"[" * 100_000), ("structure", b"[]"),
                ("structure", b"3"),
                ("twice", b'{"title": "a", "title": "b"}'), ("number", b'{"title": NaN}'),
                ("limit", b" " * (drawing.MAX_BYTES + 1)), ("json", b'{"title": ' + b"9" * 10_000 + b"}"),
                ("missing", {"title": "x"}), ("missing", describe(rows=[["Plaque"]], pieces={
                    "Plaque": {"outline": SQUARE}, "Oubli": {"outline": SQUARE}})),
                ("name", describe(rows=[["Autre"]])), ("name", describe(values={"v": "inconnu"})),
                ("name", describe(values={"v": "w", "w": "v"})), ("name", describe(values={"v": "v + 1"})),
                ("name", plate({"circle": {"x": "i", "y": 1, "diameter": 1}})),
                ("name", describe({"P": {"mirror": "P"}})),
                ("name", describe({"P": {"outline": [[0, 0], {"tenons": "r"}, [9, 0], [9, 9]]}})),
                ("reserved", describe(values={"width": 3})), ("reserved", describe(values={"min": 3})),
                ("reserved", describe(values={"é": 3})), ("reserved", describe(values={"i": 3})),
                ("structure", describe({"P": {"outline": SQUARE[:2]}})),
                ("structure", describe({"P": {"outline": [[0]] * 3}})),
                ("structure", describe({"P": {"outline": [{"tenons": "r"}, *SQUARE]}}, tenons={"r": row})),
                ("structure", plate({})), ("structure", plate([])), ("structure", describe(values=[])),
                ("size", describe({"P": {"outline": [[0, 0], [9, 9], [18, 18]]}})),
                ("size", describe({"P": {"outline": [[0, 0], [1e7, 0], [0, 9]]}})),
                ("size", plate({"circle": {"x": 1, "y": 1, "diameter": "0 - width"}})),
                ("number", describe(values={"v": "1 / (width - 100)"})),
                ("slanted", describe(slanted, tenons={"r": row})),
                ("fit", describe({"P": {"outline": [[0, 0], {"tenons": "r"}, [50, 0], [0, 50]]}}, tenons={"r": row})),
                ("fit", describe(tenons={"r": {**row, "to": 5}}))):
            with self.subTest(code=code, data=str(data)[:90]):
                self.refused(data, code)

    def test_the_work_is_bounded(self):
        """Petits fichiers qui demanderaient des millions de points : refusés vite."""
        long = "+".join(["width * 0"] * 30)
        row = {"from": 0, "to": 9000, "size": 1, "margin": 0, "spacing": 9.1}
        dot = {"repeat": 1000, "circle": {"x": "i", "y": 1, "diameter": 1}}
        start = time.perf_counter()
        for data in (
                plate({"repeat": 1e12, "circle": {"x": 1, "y": 1, "diameter": 1}}),
                plate({"repeat": 1000, "polygon": [[long, long]] * 50}), plate(*[dot] * 300),
                describe({"P": {"outline": SQUARE, "shapes": [dot] * 6}}, [["P"] * 100]),
                describe({"P": {"outline": SQUARE}}, [["P"] * 101]),
                describe(tenons={"r": {**row, "size": 0.01, "spacing": 0.01, "at_least": 1e9}}),
                describe(tenons={f"r{n}": row for n in range(900)}),
                plate(*[{"repeat": 1000, "slots": {"tenons": "r", "x": 1}}] * 50, tenons={"r": row}),
                plate(*[dot] * (drawing.MAX_ITEMS + 1))):
            with self.subTest(str(data)[:90]):
                self.refused(data, "limit")
        text = {"text": {"content": "&" * 200, "x": "i", "y": 1, "size": 5}, "repeat": 1000}
        self.refused(plate(*[text] * 5), "limit")                       # size of the SVG
        squares = {f"v{n}": f"v{n - 1} * v{n - 1}" for n in range(1, 12)}
        self.refused(describe(values={"v0": "width", **squares}), "number")
        self.assertLess(time.perf_counter() - start, 10)

    def test_every_error_has_its_text(self):
        from laser_studio_plugins.tools.library.texts import TEXTS
        import re
        codes = {"newer"}
        for module in (drawing, formula, catalog):
            with open(module.__file__, encoding="utf-8") as f:
                codes.update(re.findall(r'(?:DrawingError|_error)\(\s*"(\w+)"', f.read()))
        self.assertGreater(len(codes), 10)
        for code in codes:
            self.assertIn("{detail}", TEXTS[f"library.drawing.err.{code}"]["fr"], code)


class TrayIdentityTests(unittest.TestCase):
    """Le bac de rangement décrit par drawing.json donne, au caractère près, le SVG du générateur Python."""

    @classmethod
    def setUpClass(cls):
        cls.item = shipped(TRAY)
        cls.build = staticmethod(builders.BUILDERS["bac-rangement"])

    def same(self, values):
        values = parametric.resolve_values(self.item, values)
        if self.item.drawing.svg(values) != self.build(values):
            self.fail(f"dessin différent pour {values}")

    def test_it_is_described_and_still_works_in_the_older_versions(self):
        """`builder` reste, sans `format` : une version sans drawing.json dessine le même bac par son générateur."""
        self.assertIsNotNone(self.item.drawing)
        self.assertFalse(self.item.blocked)
        with open(os.path.join(os.path.dirname(self.item.svg_path), "info.json"), encoding="utf-8") as f:
            info = json.load(f)
        self.assertEqual((info["parametric"]["builder"], info.get("format", 1)), ("bac-rangement", 1))

    def test_ends_and_middles_of_every_setting(self):
        ends = [(p.minimum, p.default, p.maximum) for p in self.item.parameters]
        sets = list(itertools.product(*ends))
        if not support.EXHAUSTIVE:
            sets = random.Random(3).sample(sets, 600) + [[e[k] for e in ends] for k in range(3)]
        for values in sets:
            self.same(dict(zip((p.key for p in self.item.parameters), values)))

    def test_any_setting(self):
        rng = random.Random(4)
        for _ in range(10_000 if support.EXHAUSTIVE else 500):
            self.same({p.key: rng.uniform(p.minimum, p.maximum) for p in self.item.parameters})

    def test_special_cases(self):
        for values in ({"width": 50, "thickness": 6, "finger": 15}, {"slope": 580}, {"length": 80, "slope": 580},
                       {"height_back": 40, "height_front": 400}, {"height_back": 70, "height_front": 70},
                       {"height_back": 40, "height_front": 30, "finger": 15}, {"clearance": 0}):
            with self.subTest(values):
                self.same(values)


class LibraryCase(unittest.TestCase):
    """Une petite bibliothèque dans un dossier temporaire."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def model(self, name, data, info=None, svg=True):
        folder = os.path.join(self.tmp, "essais", name)
        os.makedirs(folder)
        info = {"format": 2, "parametric": {"parameters": [
            {"key": "width", "default": 100, "min": 50, "max": 200, "step": 1}]}, **(info or {})}
        for file, content in (("info.json", json.dumps(info)),
                              ("drawing.json", data if isinstance(data, str) else json.dumps(data))):
            with open(os.path.join(folder, file), "w", encoding="utf-8") as f:
                f.write(content)
        if svg:
            with open(os.path.join(folder, name + ".svg"), "w", encoding="utf-8", newline="\n") as f:
                f.write(Drawing(json.dumps(describe()).encode(), VALUES).svg(VALUES))
        return folder

    def items(self):
        return {i.key.split("/")[1]: i for c in catalog.load_catalog([self.tmp]) for i in c.items}

    @staticmethod
    def read(path):
        with open(path, encoding="utf-8") as f:
            return f.read()


class DescribedModelsTests(LibraryCase):
    """Modèles fournis, modèle en erreur ou trop récent à côté des autres."""

    def test_provided_models_are_right_and_their_svg_is_up_to_date(self):
        described = [i for c in catalog.load_catalog([LIBRARY]) for i in c.items if i.drawing or i.problem]
        self.assertIn(TRAY, [i.key for i in described])
        for item in described:
            self.assertEqual(parametric.check_described(item), [])
            with open(os.path.join(os.path.dirname(item.svg_path), "info.json"), encoding="utf-8") as f:
                info = json.load(f)
            # Without a generator for the older versions, they must know that they cannot make it.
            self.assertTrue(item.builder or info.get("format", 1) >= 2, item.key)

    def test_wrong_and_newer_models_do_not_disturb_the_others(self):
        self.model("bon", describe())
        self.model("faux", describe(values={"v": "width +"}))
        self.model("illisible", "{")
        self.model("recent", describe(hinges={}))
        self.model("format", "{ autre format", {"format": catalog.MODEL_FORMAT + 1})
        self.model("sans-reglage", describe(), {"parametric": {"parameters": 3}})
        for name, setting in (("infini", {"max": float("inf")}), ("nan", {"default": float("nan")}),
                              ("pas-minuscule", {"step": 1e-300}), ("immense", {"max": 1e300})):
            self.model(name, describe(), {"parametric": {"parameters": [
                {"key": "width", "default": 1, "min": 0, "max": 2, **setting}]}})
        # A wrong description is not replaced by the generator in silence.
        self.model("faux-avec-generateur", "{", {"format": 1, "parametric": {
            "parameters": [{"key": "width", "default": 100, "min": 50, "max": 200}], "builder": "bac-rangement"}})
        items = self.items()
        self.assertEqual({name: item.blocked for name, item in items.items()}, {
            "bon": "", "faux": "invalid", "illisible": "invalid", "recent": "needs_update", "format": "needs_update",
            "sans-reglage": "invalid", "infini": "invalid", "nan": "invalid",
            "pas-minuscule": "invalid", "immense": "invalid", "faux-avec-generateur": "invalid"})
        self.assertIn('width="130.00mm"', self.read(parametric.svg_path(items["bon"], {"width": 120})))
        for name, item in items.items():
            if item.blocked:
                self.assertEqual(item.parameters, [], name)
                self.assertEqual(parametric.svg_path(item, {"width": 120}), item.svg_path)
                self.assertNotEqual(parametric.check_described(item), [])

    def test_a_changed_description_is_computed_again(self):
        folder = self.model("m", describe())
        first = parametric.svg_path(self.items()["m"], {"width": 120})
        with open(os.path.join(folder, "drawing.json"), "w", encoding="utf-8") as f:
            json.dump(plate({"circle": {"x": 9, "y": 9, "diameter": 3}}), f)
        second = parametric.svg_path(self.items()["m"], {"width": 120})
        self.assertIn("<circle", self.read(second))
        self.assertNotIn("<circle", self.read(first))
        self.assertIn("not up to date", parametric.check_described(self.items()["m"])[0])

    def test_the_command_writes_the_svg_of_a_new_model(self):
        folder = self.model("nouveau", describe(), svg=False)
        wrong = self.model("faux", "{", svg=False)
        written, problems = builders.regenerate_described_svgs(self.tmp)
        self.assertEqual(written, [os.path.join(folder, "nouveau.svg")])
        self.assertEqual(list(problems), [wrong])
        self.assertEqual(sorted(os.listdir(wrong)), ["drawing.json", "info.json"])
        self.assertEqual(parametric.check_described(self.items()["nouveau"]), [])

    def test_the_publication_refuses_a_wrong_model(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(support.TESTS), "tools"))
        import library_release
        out = os.path.join(self.tmp, "sortie")
        root = os.path.join(self.tmp, "bibliotheque")
        shutil.copytree(os.path.dirname(os.path.dirname(self.model("bon", describe()))), root,
                        ignore=shutil.ignore_patterns("bibliotheque"))
        self.assertEqual(library_release.build("dev", out, root).models, 1)
        path = os.path.join(root, "essais", "bon", "drawing.json")
        for data in ({"title": "x"}, describe(hinges={}), describe(values={"v": "1 / (width - 200)"}),
                     describe({"Autre": {"outline": SQUARE}})):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f)
            with self.subTest(data), self.assertRaises(SystemExit) as caught:
                library_release.build("dev", out, root)
            self.assertIn("essais/bon", str(caught.exception))

    def test_the_guide_example_works(self):
        """L'exemple du guide (resources/library/README.md) est un modèle juste."""
        text = self.read(os.path.join(LIBRARY, "README.md")).split("<!-- exemple drawing.json -->")[1]
        example = json.loads(text.split("```json")[1].split("```")[0])
        values = {"thickness": 3.0, "clearance": 0.1, "width": 120.0, "count": 4.0}
        for changes in ({}, {"width": 60.0, "count": 1.0}, {"width": 300.0, "count": 8.0, "thickness": 6.0}):
            svg = Drawing(json.dumps(example).encode(), values).svg({**values, **changes})
            self.assertGreater(len(elements(svg, "path")), 1)


@unittest.skipIf(import_svg is None, "PyQt6 manquant")
class DescribedModelWindowTests(LibraryCase):
    """La fiche et l'import."""

    def setUp(self):
        super().setUp()
        self.app = support.qapp()
        from laser_studio.plugin_loader import tool_plugins
        tool_plugins()
        from laser_studio_plugins.tools.library import build, dialog, thumbnails
        self.build, self.dialogs = build, dialog
        patch = mock.patch.object(thumbnails, "_cache_dir", return_value=None)
        patch.start()
        self.addCleanup(patch.stop)

    def details(self, item):
        details = self.dialogs.LibraryDetails(None, item)
        self.addCleanup(details.deleteLater)
        details.finish_preview()
        return details

    def test_a_wrong_model_is_shown_but_not_imported(self):
        self.model("faux", describe(values={"<b>": 1}))
        item = self.items()["faux"]
        page = self.dialogs.LibraryDialog(None, catalog.load_catalog([self.tmp]))
        self.addCleanup(page.deleteLater)
        page.finish_thumbnails()
        self.assertFalse(page.page_state.ready)
        self.assertIn("contient une erreur", page.page_state.status)
        self.assertIn("Modèle en erreur", page.grid.item(0).text())
        page.accept()
        self.assertIsNone(page.chosen())
        self.assertEqual((self.details(item).state()[0], self.details(item).state()[2]), (False, "error"))
        self.assertNotIn("<", self.build.drawing_message(item.problem))
        ctx = mock.Mock()
        self.assertEqual(self.build.build(ctx, SimpleNamespace(item=item, params=None)), [])
        ctx.import_objects.assert_not_called()

    def test_settings_without_drawing_are_said_and_can_be_changed(self):
        """Une description juste peut ne rien donner pour certains réglages : message, puis tout repart."""
        self.model("m", describe(values={"v": "1 / (width - 120)"}))
        item = self.items()["m"]
        details = self.details(item)
        self.assertTrue(details.state()[0])
        spin = details._param_spins["width"]
        spin.setValue(120)
        details.finish_preview()
        self.assertFalse(details.state()[0])
        self.assertIn("Calcul impossible", details.state()[1])
        self.assertTrue(details._render_svg().isNull())
        self.assertEqual(details.images(), {})
        ctx = mock.Mock()
        self.assertEqual(self.build.build(ctx, SimpleNamespace(item=item, params={"width": 120})), [])
        self.assertIn("Calcul impossible", ctx.dialogs.error.call_args[0][1])
        spin.setValue(130)
        details.finish_preview()
        self.assertTrue(details.state()[0])
        self.assertAlmostEqual(details.size[0], 130, delta=0.5)

    def test_the_tray_is_imported_by_the_editor_without_python(self):
        """Import réel, dimensions modifiées ; le générateur Python n'est jamais appelé."""
        from laser_studio.models.layers import LayersModel
        layers = LayersModel()
        layers.load_list([])
        added = []
        ctx = SimpleNamespace(layer_for_role=lambda role: layers.layer_for_role(role).id, bed_h=400.0,
                              import_objects=added.extend, dialogs=mock.Mock())
        with mock.patch.dict(builders.BUILDERS, {"bac-rangement": mock.Mock(side_effect=AssertionError)}):
            self.build.build(ctx, SimpleNamespace(item=shipped(TRAY), variants={}, texts={}, params={
                "length": 250, "width": 120, "thickness": 5, "height_back": 140}))
        ctx.dialogs.error.assert_not_called()
        outlines = [polygon.boundingRect() for o in added for polygon in o.world_path().toSubpathPolygons()]
        boxes = sorted((round(r.width()), round(r.height())) for r in outlines)
        self.assertEqual(boxes, [(120, 70), (120, 140), (250, 120), (250, 140), (250, 140)])


if __name__ == "__main__":
    unittest.main()
