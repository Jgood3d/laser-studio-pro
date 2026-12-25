"""Boule de Noël, solidité et série : rien ne tombe (ponts automatiques), paroi du trou de la ficelle, suspentes des
étoiles, col des flammes, alertes de lettres trop petites, rangement de la série sur la feuille, une boule = un
groupe sur le canevas."""
import math
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from laser_studio_plugins.tools.ornament import batch  # noqa: E402
from laser_studio_plugins.tools.ornament import geometry as og  # noqa: E402
from laser_studio_plugins.tools.ornament import motifs as om  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio_plugins.tools.ornament import build as ob
    from laser_studio_plugins.tools.ornament import region
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False

FONT = "DejaVu Sans"
# Prénoms courants en France (ceux de l'étude du 24 décembre 2026) : 19 sur 40 perdaient un morceau à la découpe.
COMMON = ("Aaron", "Adam", "Agathe", "Alba", "Alice", "Ambre", "Anna", "Arthur", "Chloé", "Ethan", "Gabin",
          "Gabriel", "Hugo", "Inès", "Iris", "Jade", "Jules", "Julia", "Juliette", "Léa", "Léna", "Léo", "Liam",
          "Lina", "Lou", "Louis", "Louise", "Lucas", "Maël", "Mia", "Mohamed", "Nathan", "Noah", "Paul",
          "Raphaël", "Romy", "Rose", "Sacha", "Tom", "Zoé")


class HoleWallTests(unittest.TestCase):
    """Paroi autour du trou de la ficelle : max(1,8 mm, 3 % du diamètre), au moins la moitié de l'anneau."""

    def loop_wall(self, **kw):
        g = og.build_ornament(og.OrnamentParams(motif="Aucun", **kw))
        hx, hy = g.hole_center
        loop = g.outer[-1]                                    # la petite boucle (pas de bois de renne ici)
        return max(math.hypot(x - hx, y - hy) for x, y in loop) - g.params.hole_diameter / 2

    def test_wall_grows_with_the_ball(self):
        for diameter, wanted in ((30.0, 2.0), (80.0, 2.4), (150.0, 4.5), (400.0, 12.0)):
            with self.subTest(diameter=diameter):
                self.assertAlmostEqual(self.loop_wall(diameter=diameter, ring_width=4.0), wanted, places=6)

    def test_wall_never_under_the_minimum(self):
        self.assertAlmostEqual(self.loop_wall(diameter=30.0, ring_width=1.5), og.HOLE_WALL_MIN_MM, places=6)
        self.assertAlmostEqual(self.loop_wall(diameter=80.0, ring_width=12.0), 6.0, places=6)   # anneau large

    def test_cap_keeps_room_for_the_wider_loop(self):
        for hanger in ("Bouchon", "Capuchon"):
            g = og.build_ornament(og.OrnamentParams(motif="Aucun", hanger=hanger, diameter=300.0))
            cap = g.outer[1]
            loop_r = g.params.hole_diameter / 2 + og.hole_wall(g.params)
            self.assertGreaterEqual(max(x for x, _y in cap) - min(x for x, _y in cap), 2 * loop_r)


class AttachTests(unittest.TestCase):
    """Attaches fines : suspente ancrée dans le corps des étoiles, col des flammes d'au moins 1,2 mm."""

    def stems(self, g):
        return [poly for poly in g.solids if poly not in (f.polygon for f in g.flakes)
                and max(y for _x, y in poly) > g.inner_radius - 0.01]

    def test_pointed_motifs_hang_from_their_body(self):
        for motif, style in (("Étoiles", "5 branches"), ("Étoiles", "4 branches"), ("Flocons", "Étoile")):
            with self.subTest(style=style):
                g = og.build_ornament(og.OrnamentParams(motif=motif, flake_style=style, flake_layout="Suspendus",
                                                        flake_count=1, flake_size=12.0))
                flake = g.flakes[0]
                stem = self.stems(g)[0]
                self.assertLessEqual(min(y for _x, y in stem), flake.cy + 1e-6)     # jusqu'au centre du motif

    def test_classic_flakes_keep_their_short_anchor(self):
        g = og.build_ornament(og.OrnamentParams(motif="Flocons", flake_layout="Suspendus", flake_count=1))
        flake = g.flakes[0]
        self.assertGreater(min(y for _x, y in self.stems(g)[0]), flake.cy + 1.0)

    def test_candle_flame_walls_are_wide_enough(self):
        for size in (8, 12, 16, 20, 22, 26, 30, 40, 60):
            shape = om.candle_shape(size)
            for hollow in shape.cuts:
                flame = shape.solids[2]
                self.assertGreaterEqual(om._min_gap(hollow, flame, above=0.68 * size), om.MIN_DETAIL_MM - 1e-9, size)
        self.assertTrue(om.candle_shape(40).cuts)              # une grande flamme reste évidée


class SeriesLayoutTests(unittest.TestCase):
    def test_names_are_one_per_line_and_at_most_a_hundred(self):
        self.assertEqual(batch.parse_names("  Emma \n\nLéo\n"), ["Emma", "Léo"])
        self.assertEqual(len(batch.parse_names("\n".join(f"N{i}" for i in range(150)))), batch.MAX_BALLS)

    def test_grid_is_bounded_by_the_sheet(self):
        self.assertEqual(batch.sheet_grid(12, 80, 85, 300, 200), (3, 2, 2))
        self.assertEqual(batch.sheet_grid(2, 80, 85, 300, 200), (2, 1, 1))
        self.assertEqual(batch.sheet_grid(3, 500, 500, 300, 200), (1, 1, 3))   # plus grande que la feuille
        self.assertFalse(batch.fits(500, 500, 300, 200))
        self.assertTrue(batch.fits(80, 85, 300, 200))

    def test_layout_keeps_each_ball_on_its_sheet_without_overlap(self):
        boxes = [(-40.0, -40.0, 40.0, 45.0)] * 7
        offsets, sheets = batch.layout(boxes, 300.0, 200.0)
        self.assertEqual(sheets, 2)
        placed = [(b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy) for b, (dx, dy) in zip(boxes, offsets)]
        for i, a in enumerate(placed):
            sheet = int(a[0] // (300.0 + batch.SHEET_GAP_MM))
            x0 = sheet * (300.0 + batch.SHEET_GAP_MM)
            self.assertLessEqual(a[2] - x0, 300.0 - 2 * batch.SHEET_MARGIN_MM + 1e-6)   # marges : posées à 10 mm
            self.assertLessEqual(a[3], 200.0 - 2 * batch.SHEET_MARGIN_MM + 1e-6)
            for b in placed[i + 1:]:
                self.assertTrue(a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])

    def test_empty_series(self):
        self.assertEqual(batch.layout([], 300, 200), ([], 0))


@unittest.skipUnless(HAS_QT, "PyQt6 réel requis")
class NothingFallsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def parts(self, **kw):
        return region.build_ornament_parts(og.OrnamentParams(**kw), FONT, True, False)

    def test_common_names_lose_nothing_by_default(self):
        lost = [name for name in COMMON if self.parts(name=name).islands]
        self.assertEqual(lost, [])
        bridged = [name for name in COMMON if self.parts(name=name).bridges]
        self.assertIn("Chloé", bridged)                       # l'accent a reçu son pont
        self.assertNotIn("Emma", bridged)

    def test_without_bridges_the_pieces_are_counted_and_shown(self):
        parts = self.parts(name="Éloïse", bridge=False)
        self.assertEqual(parts.islands, 3)                    # l'accent et les deux points du ï
        self.assertEqual(len(parts.island_contours), 3)
        self.assertIn(("islands", {"n": 3}), parts.warnings)
        bridged = self.parts(name="Éloïse")
        self.assertEqual((bridged.islands, bridged.bridges, len(bridged.bridge_contours)), (0, 3, 3))
        self.assertEqual(bridged.warnings, [])

    def test_a_name_held_by_the_ring_only_is_bridged_too(self):
        self.assertGreater(self.parts(name="Emma", support="Aucun", bridge=False).islands, 0)
        self.assertEqual(self.parts(name="Emma", support="Aucun").islands, 0)

    def test_bridged_ball_is_one_piece(self):
        parts = self.parts(name="Jean-Baptiste")
        outer = parts.cut[0]
        for contour in parts.cut[1:]:
            self.assertLess(abs(og.polygon_area(contour)), abs(og.polygon_area(outer)))

    def test_small_letters_are_reported_without_blocking(self):
        long_name = "Marie-Charlotte Dupont"
        cut = self.parts(name=long_name)
        codes = [code for code, _values in cut.warnings]
        self.assertIn("small_cut", codes)
        self.assertTrue(cut.cut)                              # la boule est tout de même faite
        engraved = self.parts(name="A" * 40, name_mode="Gravé")
        self.assertIn("small_engraved", [code for code, _values in engraved.warnings])
        self.assertEqual(self.parts(name="Emma").warnings, [])
        self.assertEqual(self.parts(name="Emma", name_mode="Gravé").warnings, [])

    def test_cache_gives_back_the_same_ball(self):
        params = og.OrnamentParams(name="Lou")
        first = region.cached_parts(params, FONT, True, False)
        self.assertIs(region.cached_parts(og.OrnamentParams(name="Lou"), FONT, True, False), first)
        self.assertIsNot(region.cached_parts(og.OrnamentParams(name="Lou", bridge=False), FONT, True, False), first)


class _Busy:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


@unittest.skipUnless(HAS_QT, "PyQt6 réel requis")
class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.plugin_loader import tool_plugins
        tool_plugins()                                           # textes des outils

    def run_build(self, names, sheet=(300.0, 200.0), **kw):
        imported, notes, selected = [], [], []
        ctx = SimpleNamespace(
            busy=_Busy, remember_sheet=lambda w, h: None, select=selected.extend,
            import_objects=lambda objs: imported.extend(objs) or list(objs),
            dialogs=SimpleNamespace(notify=notes.append, warning=lambda *a: notes.append(a[1])))
        choice = SimpleNamespace(balls=[(n, og.OrnamentParams(name=n, **kw)) for n in names],
                                 font=(FONT, True, False), sheet=sheet, cut_layer="cut", engrave_layer="engrave")
        ob.build(ctx, choice)
        return imported, notes, selected

    def test_one_ball_is_one_group(self):
        from laser_studio.models.vector_objects import GroupObject
        imported, notes, selected = self.run_build(["Emma"])
        self.assertEqual(len(imported), 1)
        self.assertIsInstance(imported[0], GroupObject)
        self.assertEqual(len(imported[0].children), 2)          # contour extérieur, intérieurs
        self.assertEqual(len(notes), 1)
        self.assertEqual(selected, [])

    def test_engraved_ball_groups_cut_and_engraving_and_says_where_they_went(self):
        from laser_studio.i18n import tr
        imported, notes, _selected = self.run_build(["Emma"], name_mode="Gravé")
        self.assertEqual({c.layer_id for c in imported[0].children}, {"cut", "engrave"})
        self.assertIn(tr("ornament.done_engraved")[-20:], notes[0])

    def test_series_larger_than_the_sheet_is_selected_and_nesting_offered(self):
        from laser_studio.i18n import tr
        names = [f"Lou{i}" for i in range(7)]
        imported, notes, selected = self.run_build(names)
        self.assertEqual(len(imported), 7)
        self.assertEqual(len(selected), 7)
        self.assertIn(tr("ornament.batch_nest")[:20], notes[0])

    def test_series_on_one_sheet_is_not_selected(self):
        imported, _notes, selected = self.run_build(["Lou", "Tom"])
        self.assertEqual((len(imported), selected), (2, []))

    def test_a_name_too_long_in_a_series_is_skipped_and_named(self):
        imported, notes, _selected = self.run_build(["Lou", "A" * 41])
        self.assertEqual(len(imported), 1)
        self.assertIn("A" * 41, notes[0])


if __name__ == "__main__":
    unittest.main()
