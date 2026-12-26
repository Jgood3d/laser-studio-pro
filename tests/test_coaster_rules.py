"""Règles du dessous de verre : texte réduit, trou au bord, nombre de motifs, messages, pose (build.py), couleur
d'avertissement du thème."""
import os
import sys
import time
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from PyQt6.QtWidgets import QApplication

from laser_studio.plugin_api import generator_error_text, tr
from laser_studio.ui.app.theme import THEMES, contrast_ratio, warning_color
from laser_studio_plugins.tools.coaster import build as cb
from laser_studio_plugins.tools.coaster import generator as cg
from laser_studio_plugins.tools.coaster.generator import CoasterError, CoasterParams, build_coaster

_app = QApplication.instance() or QApplication([])


def setUpModule():
    # Textes des outils chargés comme au démarrage : les recopier à la main ferait écarter le dessous de verre
    # (« clés déjà définies ») par un test lancé ensuite dans le même processus.
    from laser_studio import plugin_loader
    plugin_loader.tool_plugins()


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
            dlg.combo_hole.setCurrentIndex(dlg.combo_hole.findData("none"))
            self.assertFalse(dlg._forms[0].isRowVisible(dlg.spin_hole_d))
            self.assertFalse(dlg.series.form.isRowVisible(dlg.chk_text_batch))
        finally:
            dlg.close()

def _wait(dlg):
    """Attend la fin du calcul de l'aperçu (fil à part)."""
    end = time.monotonic() + 15
    while dlg.preview_busy() and time.monotonic() < end:
        _app.processEvents()
        time.sleep(0.01)
    _app.processEvents()


def _alert_shown(alert):
    return alert._form.isRowVisible(alert)


class PageTest(unittest.TestCase):
    """Page refaite (maquette A) : boutons de choix, curseurs, aperçu zoomable, alertes avec leur correction."""

    def _page(self, saved=None):
        from laser_studio_plugins.tools.coaster.dialog import CoasterGeneratorDialog
        dlg = CoasterGeneratorDialog(saved_settings=dict(saved or {}, settings_version=cg.SETTINGS_VERSION))
        self.addCleanup(dlg.close)
        _wait(dlg)
        return dlg

    def test_new_page_has_the_default_settings(self):
        from laser_studio_plugins.tools.coaster.dialog import DEFAULT_SETTINGS
        dlg = self._page()
        saved = dlg.settings()
        self.assertEqual({k: saved[k] for k in DEFAULT_SETTINGS}, DEFAULT_SETTINGS)

    def test_choices_are_buttons_and_rows_follow_them(self):
        from laser_studio.plugin_ui import ChoiceButtons, PreviewPane
        dlg = self._page({"text": "Café"})
        for buttons in (dlg.combo_shape, dlg.combo_border, dlg.combo_hole, dlg.combo_source, dlg.combo_engrave):
            self.assertIsInstance(buttons, ChoiceButtons)
        self.assertIsInstance(dlg.pane, PreviewPane)
        shape_form = dlg._forms[0]
        self.assertFalse(shape_form.isRowVisible(dlg.spin_corner))
        dlg.combo_shape.setCurrentIndex(dlg.combo_shape.findData("rounded_square"))
        self.assertTrue(shape_form.isRowVisible(dlg.spin_corner))
        depth_row = dlg.spin_border_depth.parentWidget()
        self.assertFalse(shape_form.isRowVisible(depth_row))
        dlg.combo_border.setCurrentIndex(dlg.combo_border.findData("lace"))
        self.assertTrue(shape_form.isRowVisible(depth_row))
        dlg.combo_source.setCurrentIndex(dlg.combo_source.findData("image"))
        self.assertTrue(dlg.group_text.isHidden())
        dlg.combo_engrave.setCurrentIndex(dlg.combo_engrave.findData("vector"))
        image_form = dlg.group_image.form
        self.assertFalse(image_form.isRowVisible(dlg.combo_algo))
        # le champ du texte montre 3 lignes
        self.assertGreaterEqual(dlg.edit_text.height(), 3 * dlg.edit_text.fontMetrics().lineSpacing())

    def test_count_slider_stops_where_the_border_holds(self):
        from PyQt6.QtWidgets import QSlider
        dlg = self._page({"border": "lace", "size_mm": 50.0})
        dlg.spin_border_depth.setValue(8.0)
        slider = dlg.spin_border_count.parentWidget().findChild(QSlider)
        self.assertEqual(slider.maximum(), dlg.spin_border_count.maximum())
        self.assertLess(slider.maximum(), cg.BORDER_COUNT_MAX)

    def test_text_off_the_piece_is_red_and_the_alert_shrinks_it(self):
        dlg = self._page({"text": "Jean-Christophe", "size_mm": 50.0, "text_height_mm": 12.0,
                          "shrink_text": False})
        self.assertTrue(dlg.preview.outside, dlg._last_result and dlg._last_result.warnings)   # zone rouge
        self.assertTrue(_alert_shown(dlg.alert_text))
        self.assertFalse(dlg.alert_text.button.isHidden())
        self.assertIn(tr("coaster.line.outside"), dlg.pane.size_label.text())
        dlg.alert_text.button.click()
        self.assertTrue(dlg.chk_shrink.isChecked())
        _wait(dlg)
        self.assertFalse(dlg.preview.outside)
        self.assertNotIn("text_overflow", _codes(dlg._last_result))

    def test_text_on_a_centre_hole_proposes_the_edge(self):
        dlg = self._page({"text": "Bienvenue", "hole": True, "hole_position": "center", "hole_d": 10.0})
        self.assertTrue(_alert_shown(dlg.alert_text))
        dlg.alert_text.button.click()
        self.assertEqual(dlg.combo_hole.currentData(), "edge")
        self.assertEqual(dlg.settings()["hole_position"], "edge")

    def test_fragile_border_proposes_fewer_patterns(self):
        top = cg.max_border_count("rounded_square", 50.0, 8.0, "wave", 5.0)
        dlg = self._page({"shape": "rounded_square", "size_mm": 50.0, "border": "wave", "border_depth_mm": 5.0,
                          "border_count": top})
        self.assertTrue(_alert_shown(dlg.alert_shape))
        self.assertIsNotNone(dlg.preview.thin)
        dlg.alert_shape.button.click()
        self.assertLess(dlg.spin_border_count.value(), top)
        _wait(dlg)
        self.assertFalse(_alert_shown(dlg.alert_shape))

    def test_saved_settings_load_into_the_buttons(self):
        old = {"shape": "rounded_square", "border": "gear", "hole": True, "hole_position": "center",
               "source": "text", "image_engrave": "vector", "text": "Léa\nHugo", "text_offset_x_mm": 3.0}
        dlg = self._page(old)
        self.assertEqual(dlg.combo_shape.currentData(), "rounded_square")
        self.assertEqual(dlg.combo_border.currentData(), "gear")
        self.assertEqual(dlg.combo_hole.currentData(), "center")
        self.assertEqual(dlg.combo_engrave.currentData(), "vector")
        self.assertTrue(dlg.spin_text_ox.isVisibleTo(dlg.group_text))   # décalage en cours : « Plus » déplié
        dlg.combo_hole.setCurrentIndex(dlg.combo_hole.findData("none"))
        saved = dlg.settings()
        self.assertFalse(saved["hole"])
        self.assertEqual(saved["hole_position"], "center")              # gardée pour la prochaine fois
        self.assertIn("2", dlg.pane.size_label.text())                  # « 2 dessous »


class WarningColorTest(unittest.TestCase):
    def test_contrast_on_every_theme(self):
        for name, colors in THEMES.items():
            window = colors["window"]
            self.assertGreaterEqual(contrast_ratio(warning_color(window), window), 4.5, name)


if __name__ == "__main__":
    unittest.main()
