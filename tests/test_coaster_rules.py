"""Règles du dessous de verre : texte réduit, trou au bord, nombre de motifs, messages, pose (build.py), couleur
d'avertissement du thème."""
import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from PyQt6.QtWidgets import QApplication

from laser_studio.plugin_api import generator_error_text
from laser_studio.ui.app.theme import THEMES, contrast_ratio, warning_color
from laser_studio_plugins.tools.coaster import build as cb
from laser_studio_plugins.tools.coaster import generator as cg
from laser_studio_plugins.tools.coaster.generator import CoasterError, CoasterParams, build_coaster

_app = QApplication.instance() or QApplication([])


def setUpModule():
    from laser_studio.i18n.translations import TRANSLATIONS
    from laser_studio_plugins.tools.coaster.texts import TEXTS
    TRANSLATIONS.update(TEXTS)


def _codes(result):
    return [w.split(":", 1)[0] for w in cg.collect_warnings(result)]


class ShrinkTextTest(unittest.TestCase):
    def test_long_text_shrinks_with_wood_around(self):
        p = CoasterParams(size_mm=90, text="Marie-Charlotte", text_height_mm=12)
        r = build_coaster(p)
        self.assertNotIn("text_overflow", _codes(r))
        outer = cg._outer_polygon(p)
        pts = [pt for poly in r.text_contours for pt in poly]
        self.assertGreaterEqual(float(cg._edge_distance(pts, outer).min()), cg.TEXT_WOOD_MM - 0.2)

    def test_no_shrink_keeps_overflow_warning(self):
        r = build_coaster(CoasterParams(size_mm=90, text="Marie-Charlotte", text_height_mm=12, shrink_text=False))
        self.assertIn("text_overflow", _codes(r))

    def test_very_long_text_on_small_piece_is_signalled(self):
        r = build_coaster(CoasterParams(size_mm=50, text="Jean-Christophe Alexandre", text_height_mm=12))
        self.assertIn("text_small", _codes(r))

    def test_text_near_hole(self):
        p = CoasterParams(size_mm=90, text="H", hole=True, hole_d=6, hole_position="center")
        outer, hole = cg._outer_polygon(p), cg._hole_polygon(p)
        near = [[(44, 37.5), (46, 37.5), (46, 41.5), (44, 41.5)]]       # à 0,5 mm du trou (centre 45, 45 ; r 3)
        far = [[(44, 30), (46, 30), (46, 35), (44, 35)]]
        self.assertEqual(cg._layout_warnings(p, outer, hole, near), ["text_near_hole:H"])
        self.assertEqual(cg._layout_warnings(p, outer, hole, far), [])

    def test_missing_glyph_is_signalled(self):
        self.assertIn("missing_glyphs", _codes(build_coaster(CoasterParams(text="Léa 🎄"))))


class HoleAndBorderTest(unittest.TestCase):
    def test_edge_hole_keeps_two_mm_of_wood_below_the_deepest_hollow(self):
        for border, depth in (("smooth", 3.0), ("lace", 4.0), ("gear", 2.0)):
            p = CoasterParams(size_mm=90, border=border, border_depth_mm=depth, border_count=20, hole=True,
                              hole_d=5, hole_position="edge")
            hole = cg._hole_polygon(p)
            top = max(y for _, y in hole)
            hollow = p.size_mm - (depth if border != "smooth" else 0.0)
            self.assertAlmostEqual(hollow - top, cg.HOLE_WALL_MM, delta=0.05, msg=border)

    def test_border_count_stops_at_what_holds(self):
        top = cg.max_border_count("circle", 50, 8, "lace", 12)
        self.assertLess(top, 120)
        with self.assertRaises(CoasterError) as ctx:
            build_coaster(CoasterParams(size_mm=50, border="lace", border_depth_mm=12, border_count=top + 1))
        self.assertEqual(ctx.exception.info["max"], top)
        # le réglage par défaut tient
        d = CoasterParams()
        self.assertLessEqual(24, cg.max_border_count(d.shape, d.size_mm, d.corner_mm, "lace", d.border_depth_mm))

    def test_error_texts_give_the_limit(self):
        with self.assertRaises(CoasterError) as ctx:
            build_coaster(CoasterParams(size_mm=40))
        text = generator_error_text("coaster", ctx.exception)
        self.assertIn("50", text)
        self.assertIn("150", text)


class _Dialogs:
    def __init__(self):
        self.warnings, self.notes = [], []

    def warning(self, title, text):
        self.warnings.append(text)

    def notify(self, text):
        self.notes.append(text)


class _Busy:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _ctx():
    imported, remembered = [], []
    return SimpleNamespace(
        dialogs=_Dialogs(), layers=[], imported=imported, remembered=remembered,
        job_offset=lambda: None, set_job_offset=lambda *a: None, sheet_default=lambda: (300.0, 200.0),
        busy=_Busy, import_objects=lambda objs: imported.extend(objs) or True,
        remember_sheet=lambda w, h: remembered.append((w, h)),
    )


def _choice(params, **extra):
    return SimpleNamespace(params=params, font=("Sans Serif", True, False), cut_layer="cut",
                           engrave_layer="engrave", job_offset=None, raster_algo="", **extra)


class BuildTest(unittest.TestCase):
    def test_single_piece_is_placed_and_notified(self):
        ctx = _ctx()
        cb.build(ctx, _choice(CoasterParams(text="Léa", text_batch=False)))
        self.assertTrue(ctx.imported)
        self.assertEqual(len(ctx.dialogs.notes), 1)
        self.assertIn("90", ctx.dialogs.notes[0])
        self.assertFalse(ctx.dialogs.warnings)

    def test_batch_goes_through_the_sheet_and_remembers_it(self):
        ctx = _ctx()
        cb.build(ctx, _choice(CoasterParams(text="Léa\nHugo\nEmma"), sheet=(300.0, 200.0)))
        self.assertEqual(ctx.remembered, [(300.0, 200.0)])
        self.assertIn("3", ctx.dialogs.notes[0])

    def test_unplaced_copies_are_reported(self):
        text = cb.unplaced_text(["Café", "Café"], 300.0, 200.0)
        self.assertIn("Café", text)
        self.assertIn("300", text)

    def test_error_is_shown_without_import(self):
        ctx = _ctx()
        cb.build(ctx, _choice(CoasterParams(size_mm=10)))
        self.assertFalse(ctx.imported)
        self.assertEqual(len(ctx.dialogs.warnings), 1)


class DialogTest(unittest.TestCase):
    def test_old_settings_are_converted_on_open_and_bounds_follow_size(self):
        from laser_studio_plugins.tools.coaster.dialog import DEFAULT_SETTINGS, CoasterGeneratorDialog
        old = {"text_height_mm": 12.0, "size_mm": 90.0, "text": "Léa"}
        dlg = CoasterGeneratorDialog(saved_settings=old)
        try:
            self.assertLess(dlg.spin_text_h.value(), 12.0)
            saved = dlg.settings()
            self.assertEqual(saved["settings_version"], cg.SETTINGS_VERSION)
            self.assertTrue(set(DEFAULT_SETTINGS) <= set(saved))
            dlg.spin_size.setValue(50.0)
            self.assertAlmostEqual(dlg.spin_text_h.maximum(), cg.text_height_max(50.0), places=1)
            # rouvert avec ses propres réglages : pas de 2e conversion
            again = CoasterGeneratorDialog(saved_settings=saved)
            self.assertAlmostEqual(again.spin_text_h.value(), saved["text_height_mm"], places=1)
            again.close()
        finally:
            dlg.close()


    def test_options_without_effect_are_hidden(self):
        from laser_studio_plugins.tools.coaster.dialog import CoasterGeneratorDialog
        dlg = CoasterGeneratorDialog(saved_settings={"source": "text"})
        try:
            dlg.combo_source.setCurrentIndex(dlg.combo_source.findData("text"))
            self.assertTrue(dlg.group_image.isHidden())
            self.assertFalse(dlg.group_text.isHidden())
            dlg.combo_source.setCurrentIndex(dlg.combo_source.findData("image"))
            self.assertFalse(dlg.group_image.isHidden())
            self.assertTrue(dlg.group_text.isHidden())
            dlg.chk_hole.setChecked(False)
            self.assertFalse(dlg._forms[1].isRowVisible(dlg.spin_hole_d))
            self.assertFalse(dlg.series.form.isRowVisible(dlg.chk_text_batch))
        finally:
            dlg.close()

class WarningColorTest(unittest.TestCase):
    def test_contrast_on_every_theme(self):
        for name, colors in THEMES.items():
            window = colors["window"]
            self.assertGreaterEqual(contrast_ratio(warning_color(window), window), 4.5, name)


if __name__ == "__main__":
    unittest.main()
