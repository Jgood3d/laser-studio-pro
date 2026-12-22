"""Moteur du puzzle : graine gardée avec les réglages (mêmes réglages = même puzzle), arêtes posées en un seul
tracé (découpe et export inchangés), Bézier précalculé et import sans les pièces fermées, à géométrie identique."""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from laser_studio_plugins.tools.puzzle import geometry as pg  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:
    QApplication = None


def params(**kw):
    base = dict(width=119.21, height=65.02, nx=5, ny=4, seed=7)
    base.update(kw)
    return pg.PuzzleParams(**base)


class EngineTests(unittest.TestCase):
    def test_bezier_gives_the_same_floats_as_the_formula(self):
        p0, p1, p2, p3 = (0.3, -1.2), (4.7, 2.2), (-3.1, 9.9), (12.0, 0.4)
        expected = []
        for i in range(1, pg.CURVE_STEPS + 1):
            t = i / pg.CURVE_STEPS
            u = 1.0 - t
            a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
            expected.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                             a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
        self.assertEqual(pg._bezier(p0, p1, p2, p3, pg.CURVE_STEPS), expected)
        self.assertEqual(len(pg._bezier(p0, p1, p2, p3, 5)), 5)        # autre nombre de pas : sa propre table

    def test_import_without_pieces_has_the_same_cuts(self):
        for style in ("Classique", "Organique"):
            full = pg.build_puzzle(params(style=style, kerf=0.2))
            cut = pg.build_puzzle(params(style=style, kerf=0.2), with_pieces=False)
            self.assertEqual(cut.pieces, [])
            self.assertEqual(cut.edges, full.edges)
            self.assertEqual(cut.outline, full.outline)
            self.assertEqual(len(full.pieces), 20)

    def test_new_seed_is_a_short_integer(self):
        seeds = {pg.new_seed() for _ in range(50)}
        self.assertTrue(all(isinstance(s, int) and 0 <= s <= pg.SEED_MAX for s in seeds))
        self.assertGreater(len(seeds), 1)


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class QtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.models.layer_modes import MODE_CUT
        from laser_studio.models.layers import LaserLayer
        cls.layers = [LaserLayer("Découpe", mode=MODE_CUT)]

    def dialog(self, saved):
        from laser_studio_plugins.tools.puzzle.dialog import PuzzleGeneratorDialog
        d = PuzzleGeneratorDialog(layers=self.layers, saved_settings=saved)
        self.addCleanup(d.deleteLater)
        return d

    def test_same_settings_same_puzzle(self):
        first = self.dialog(None)
        settings = first.settings()
        self.assertIsInstance(settings["seed"], int)
        again = self.dialog(settings)                      # fenêtre rouverte avec les réglages gardés
        self.assertEqual(again.settings(), settings)
        self.assertEqual(pg.build_puzzle(again.params()).edges, pg.build_puzzle(first.params()).edges)

    def test_old_settings_without_seed_get_one(self):
        old = {"style": "Classique", "w": 100.0, "h": 80.0, "cols": 6, "rows": 4}
        for saved in (old, {**old, "seed": "abc"}, {**old, "seed": None}, {**old, "seed": True}):
            with self.subTest(seed=saved.get("seed")):
                d = self.dialog(saved)
                seed = d.settings()["seed"]
                self.assertIs(type(seed), int)
                self.assertEqual(d.params().seed, seed)
                self.assertEqual(self.dialog(d.settings()).params().seed, seed)   # enregistrée, puis reprise

    def test_edges_are_one_object_cut_once_and_exported_as_before(self):
        from laser_studio.models.layers import LayersModel
        from laser_studio.vector.layer_data import extract_vector_layer_data
        from laser_studio_plugins.tools.puzzle import build as pb
        model = LayersModel()
        layer_id = model.layers[0].id
        result = pg.build_puzzle(params(kerf=0.1), with_pieces=False)
        objects = pb.to_objects(result, layer_id, 10.0, 10.0)
        self.assertEqual([o.source_tag for o in objects], ["puzzle:outline", "puzzle:edges"])
        polygons = extract_vector_layer_data(objects, model, optimize_path=False)[layer_id]["polygons"]
        expected = [result.outline] + result.edges
        self.assertEqual(len(polygons), len(expected))
        for got, want in zip(polygons, expected):
            self.assertEqual(len(got), len(want))
            # Le G-Code a l'Y vers le haut comme le puzzle ; l'objet est simplement décalé de (10, 10).
            self.assertLess(max(max(abs(gx - wx - 10.0), abs(gy - wy - 10.0))
                                for (gx, gy), (wx, wy) in zip(got, want)), 1e-9)
        for poly in polygons[1:]:
            self.assertNotEqual(poly[0], poly[-1])           # arêtes ouvertes : un seul passage, pas d'aller-retour

    def test_build_imports_the_puzzle_with_its_seed(self):
        from laser_studio_plugins.tools.puzzle import build as pb
        imported = []
        ctx = SimpleNamespace(import_objects=lambda objs, keep_position: imported.append(objs) or True,
                              dialogs=SimpleNamespace(notify=lambda *_: None, warning=self.fail))
        for _ in range(2):
            pb.build(ctx, SimpleNamespace(params=params(seed=1234), cut_layer="c"))
        a, b = (objs[-1].world_path() for objs in imported)
        self.assertEqual([(a.elementAt(i).x, a.elementAt(i).y) for i in range(a.elementCount())],
                         [(b.elementAt(i).x, b.elementAt(i).y) for i in range(b.elementCount())])


if __name__ == "__main__":
    unittest.main()
