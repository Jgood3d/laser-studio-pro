"""Fenêtre du puzzle rangée en sections (lots 3 et 4 de l'étude du puzzle) : anciens réglages relus et convertis,
« Irrégularité » qui règle les deux tirages des ergots, « Autre tirage », « Caler sur l'image », choix par nombre de
pièces, image du canevas sous la découpe (aide image_picture de plugin_api), virgule des messages d'erreur, largeur
de la fenêtre sur un écran de 1366 × 768 dans les quatre langues."""
import json
import os
import subprocess
import sys
import time
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from laser_studio_plugins.tools.puzzle import geometry as pg  # noqa: E402

try:
    import numpy as np
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent
    from PyQt6.QtGui import QColor, QImage
    from PyQt6.QtWidgets import QApplication, QSlider

    from job_fakes import memory_preferences
    from laser_studio import plugin_loader
    from laser_studio.controllers.image_object_actions import ImageObjectActions
    from laser_studio.gcode.raster_objects import encode_image
    from laser_studio.i18n import get_current_language, set_language, tr
    from laser_studio.models.layer_modes import MODE_CUT
    from laser_studio.models.layers import LaserLayer
    from laser_studio.models.vector_objects import RasterObject
    from laser_studio.plugin_api import ToolContext, generator_error_text
    from laser_studio_plugins.tools.puzzle import PLUGIN
    from laser_studio_plugins.tools.puzzle import build as pb
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False


class PuzzleGridAndIrregularityTest(unittest.TestCase):
    """Calculs sans Qt : grille d'un nombre de pièces, irrégularité <-> anciens réglages."""

    def test_grid_for_a_number_of_pieces_has_nearly_square_pieces(self):
        self.assertEqual(pg.grid_for_count(100, 119.21, 65.02), (13, 7))      # 91 pièces de 9,2 × 9,3 mm
        self.assertEqual(pg.grid_for_count(100, 100, 100), (10, 10))
        self.assertEqual(pg.grid_for_count(24, 100, 100), (5, 5))             # 4 × 4 aussi carré, mais 16 pièces
        self.assertEqual(pg.grid_for_count(300, 300, 200), (21, 14))
        for count in (1, 4, 2500, 100000):
            nx, ny = pg.grid_for_count(count, 600, 100)
            self.assertTrue(pg.GRID_MIN <= nx <= pg.GRID_MAX and pg.GRID_MIN <= ny <= pg.GRID_MAX, (count, nx, ny))

    def test_irregularity_drives_both_draws_and_reads_old_settings(self):
        self.assertEqual(pg.irregularity_params(0.6), (0.6, 0.1))            # les anciennes valeurs par défaut
        self.assertAlmostEqual(pg.irregularity_from(0.60, 0.10), 0.6)
        self.assertEqual(pg.irregularity_params(0), (0.0, 0.0))
        self.assertEqual(pg.irregularity_params(2)[0], 1.0)                   # borné
        self.assertAlmostEqual(pg.irregularity_params(2)[1], 1 / 6)
        self.assertAlmostEqual(pg.irregularity_from(0.2, 0.0), 0.1)          # moyenne des deux
        self.assertEqual(pg.irregularity_from(1.0, 0.30), 1.0)
        for value in (0.0, 0.35, 1.0):
            self.assertAlmostEqual(pg.irregularity_from(*pg.irregularity_params(value)), value)


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class PuzzleInterfaceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        plugin_loader.tool_plugins()                                  # traductions du puzzle

    def setUp(self):
        memory_preferences(self)
        self.addCleanup(set_language, get_current_language())
        set_language("fr")

    def open(self, saved=None, frame=None, picture=None):
        dialog = PLUGIN.dialog(None, [LaserLayer("Découpe", mode=MODE_CUT)], 400.0, 400.0,
                               {"seed": 7, **(saved or {})}, frame, picture)
        dialog.resize(900, 560)
        self.addCleanup(self.dispose, dialog)
        self.wait(dialog)
        return dialog

    def dispose(self, dialog):
        """Fenêtre vraiment détruite à la fin du test (aucune boucle d'événements ne tourne : deleteLater seul
        n'agit pas). Des fenêtres gardées alourdissent le premier dessin des tests suivants, dont celui qui
        chronomètre le fil de l'interface."""
        if sip.isdeleted(dialog):
            return
        self.wait(dialog)
        dialog.close()
        dialog.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def wait(self, dialog, timeout=10.0):
        end = time.monotonic() + timeout
        self.app.processEvents()
        while dialog.preview_busy() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()

    def test_old_settings_are_read_and_converted(self):
        old = {"style": "Classique", "w": 150.0, "h": 100.0, "cols": 6, "rows": 4, "tab_depth": 0.25,
               "tab_span": 0.30, "neck_width": 0.50, "pos_random": 0.20, "jitter": 0.0}
        dialog = self.open(old)
        self.assertEqual([spin.value() for spin in dialog.tab_spins.values()], [25, 30, 50])     # rapports -> %
        self.assertEqual(dialog.spin_irregularity.value(), 10)
        self.assertEqual(dialog.combo_pieces_mode.currentData(), "grid")        # colonnes et lignes gardées
        self.assertEqual((dialog.spin_cols.value(), dialog.spin_rows.value()), (6, 4))
        params = dialog.params()
        self.assertEqual((params.tab_depth, params.tab_span, params.neck_width), (0.25, 0.30, 0.50))
        self.assertEqual(params.kerf, 0.1)                                      # l'ancien trait fixe
        # Réglages enregistrés : relus à l'identique, et toujours lisibles sous les anciens noms
        settings = dialog.settings()
        self.assertEqual((settings["pos_random"], settings["jitter"]), pg.irregularity_params(0.10))
        again = vars(self.open(settings).params())
        self.assertEqual({**again, "cut_layer_id": None}, {**vars(params), "cut_layer_id": None})

    def test_new_user_chooses_by_number_old_settings_keep_the_grid(self):
        new = PLUGIN.dialog(None, [], 400.0, 400.0, None, None)                # aucun réglage enregistré
        self.addCleanup(self.dispose, new)
        self.wait(new)
        self.assertEqual(new.combo_pieces_mode.currentData(), "count")
        self.assertEqual(new.spin_count.value(), 24)
        old = self.open({"cols": 5, "rows": 4})                                # réglages d'avant ce choix
        self.assertEqual(old.combo_pieces_mode.currentData(), "grid")
        self.assertEqual((old.params().nx, old.params().ny), (5, 4))           # son puzzle ne change pas

    def test_reset_restores_defaults_but_keeps_size_seed_and_layer(self):
        dialog = self.open({"style": "Organique", "w": 150.0, "h": 90.0, "tab_depth": 0.28, "pos_random": 0.0,
                            "jitter": 0.0, "kerf": 0.3, "cols": 9, "rows": 3})
        layer = dialog.cut_layer_id()
        self.assertEqual(dialog.page_state.reset_tip, tr("puzzle.reset_tip"))   # infobulle du bouton du pied
        dialog.reset_settings()                                                  # « Réinitialiser » du pied commun
        params = dialog.params()
        self.assertEqual(dialog.combo_pieces_mode.currentData(), "count")
        self.assertEqual((params.nx, params.ny), pg.grid_for_count(24, 150.0, 90.0))
        self.assertEqual((params.style, params.tab_depth, params.kerf), ("Classique", 0.22, 0.1))
        self.assertEqual(dialog.spin_irregularity.value(), 60)
        self.assertEqual((params.width, params.height, params.seed, params.cut_layer_id), (150.0, 90.0, 7, layer))

    def test_irregularity_slider_drives_both_settings(self):
        dialog = self.open()
        self.assertEqual(dialog.spin_irregularity.value(), 60)                  # 0,60 et 0,10 par défaut
        self.assertEqual((dialog.params().pos_random, dialog.params().jitter), (0.6, 0.1))
        dialog.spin_irregularity.setValue(0)
        self.assertEqual((dialog.params().pos_random, dialog.params().jitter), (0.0, 0.0))
        slider = dialog.spin_irregularity.parentWidget().findChild(QSlider)    # curseur d'un champ entier
        self.assertEqual(slider.value(), 0)
        slider.setValue(35)
        self.assertEqual(dialog.spin_irregularity.value(), 35)

    def test_new_draw_changes_the_puzzle(self):
        dialog = self.open()
        before = pg.build_puzzle(dialog.params(), with_pieces=False).edges
        dialog.btn_new_seed.click()
        self.assertNotEqual(dialog.spin_seed.value(), 7)
        self.assertEqual(dialog.settings()["seed"], dialog.spin_seed.value())
        self.assertNotEqual(pg.build_puzzle(dialog.params(), with_pieces=False).edges, before)

    def test_wavy_style_greys_the_tab_sliders(self):
        dialog = self.open({"style": "Organique"})
        self.assertFalse(dialog.tab_spins["tab_depth"].isEnabled())
        self.assertFalse(dialog.spin_irregularity.isEnabled())
        self.assertTrue(dialog.spin_seed.isEnabled())
        dialog.combo_style.setCurrentIndex(0)
        self.assertTrue(dialog.tab_spins["tab_depth"].isEnabled())

    def test_cut_section_starts_folded_and_the_fold_is_remembered(self):
        dialog = self.open()
        self.assertEqual(dialog.folded_sections(), ["cut"])
        dialog.sections["shape"].set_expanded(False)
        dialog.sections["cut"].set_expanded(True)
        self.assertEqual(self.open(dialog.settings()).folded_sections(), ["shape"])

    def test_kerf_error_frames_the_field_and_unfolds_its_section(self):
        dialog = self.open({"w": 20.0, "h": 20.0, "cols": 5, "rows": 5})      # pièces de 4 mm
        dialog.spin_kerf.setValue(1.0)                                         # trop large pour elles
        dialog._worker.run_now()
        self.assertTrue(dialog.spin_kerf.property("error"))
        self.assertTrue(dialog.sections["cut"].is_expanded())
        self.assertIn("1,00 mm", dialog.preview.message)

    def test_error_messages_use_the_decimal_comma_of_the_language(self):
        error = pg.PuzzleError("piece_too_small", side=2.0, minimum=3.0)
        self.assertIn("(2,0 mm)", generator_error_text("puzzle", error))
        set_language("en")
        self.assertIn("(2.0 mm)", generator_error_text("puzzle", error))

    def test_fit_to_the_image(self):
        frame = (10.0, 20.0, 150.0, 100.0)
        dialog = self.open({"w": 50.0}, frame=frame)
        self.assertEqual((dialog.spin_w.value(), dialog.spin_h.value()), (150.0, 100.0))   # calé à l'ouverture
        self.assertEqual(dialog.fitted_label.text(), tr("puzzle.fitted"))
        dialog.spin_w.setValue(120.0)
        self.assertEqual(dialog.fitted_label.text(), "")
        dialog.btn_fit_image.click()
        self.assertEqual((dialog.spin_x.value(), dialog.spin_y.value(), dialog.spin_w.value()), (10.0, 20.0, 150.0))
        self.assertEqual(dialog.fitted_label.text(), tr("puzzle.fitted"))
        alone = self.open()                                                    # pas d'image sur le canevas
        self.assertFalse(alone.btn_fit_image.isEnabled())
        self.assertEqual(alone.fitted_label.text(), "")

    def test_number_of_pieces_computes_the_grid(self):
        dialog = self.open({"pieces_mode": "count", "count": 100, "w": 119.21, "h": 65.02})
        self.assertEqual((dialog.spin_cols.value(), dialog.spin_rows.value()), (13, 7))
        self.assertIn("13 × 7 = 91 pièces de 9,2 × 9,3 mm", dialog.grid_label.text())
        form = dialog.sections["pieces"].form
        self.assertFalse(form.isRowVisible(dialog.spin_cols))
        self.assertFalse(form.isRowVisible(dialog.spin_count))                 # « Autre… » seulement
        self.assertEqual((dialog.params().nx, dialog.params().ny), (13, 7))
        dialog.combo_count.setCurrentIndex(dialog.combo_count.findData(24))
        self.assertEqual((dialog.spin_cols.value(), dialog.spin_rows.value()), pg.grid_for_count(24, 119.21, 65.02))
        dialog.combo_count.setCurrentIndex(dialog.combo_count.findData(None))  # « Autre… » : le champ
        self.assertTrue(form.isRowVisible(dialog.spin_count))
        dialog.spin_count.setValue(2500)                                       # 50 × 28 : pièces trop petites
        dialog._worker.run_now()
        self.assertTrue(dialog.spin_count.property("error"))
        dialog.spin_count.setValue(48)
        dialog.spin_w.setValue(65.02)                                          # la taille change : la grille aussi
        self.assertEqual((dialog.spin_cols.value(), dialog.spin_rows.value()), pg.grid_for_count(48, 65.02, 65.02))
        settings = dialog.settings()
        self.assertEqual((settings["pieces_mode"], settings["count"]), ("count", 48))
        dialog.combo_pieces_mode.setCurrentIndex(dialog.combo_pieces_mode.findData("grid"))   # grille gardée
        self.assertTrue(form.isRowVisible(dialog.spin_cols))
        self.assertEqual(dialog.spin_cols.value(), settings["cols"])

    def test_image_checkbox_is_greyed_without_an_image(self):
        dialog = self.open({"show_image": False})
        self.assertFalse(dialog.chk_image.isEnabled())
        self.assertFalse(dialog.chk_image.isChecked())
        self.assertFalse(dialog.settings()["show_image"])                      # choix d'avant gardé
        self.assertTrue(self.open().settings()["show_image"])
        self.assertTrue(dialog.chk_numbers.isEnabled())                        # numéros : aussi sans image

    def test_image_is_copied_once_and_drawn_under_the_cut(self):
        calls = []
        source = QImage(60, 40, QImage.Format.Format_ARGB32_Premultiplied)
        source.fill(QColor("#00ff00"))

        def picture(max_px):
            calls.append(max_px)
            return source
        frame = (0.0, 0.0, 120.0, 80.0)
        dialog = self.open({"cols": 3, "rows": 2}, frame=frame, picture=picture)
        self.assertTrue(dialog.chk_image.isChecked())
        image = dialog.preview.image
        middle = image.pixelColor(image.width() // 3, image.height() // 3)
        self.assertGreater(middle.green(), 200)                                # l'image sous la découpe
        dialog.chk_numbers.setChecked(True)
        self.wait(dialog)
        dialog.chk_image.setChecked(False)
        self.wait(dialog)
        dialog.chk_image.setChecked(True)
        self.wait(dialog)
        self.assertEqual(len(calls), 1)                                        # copiée une seule fois
        self.assertIs(dialog.preview_result(), dialog._shown[1])               # même puzzle, pas recalculé
        dialog.chk_image.setChecked(False)
        self.wait(dialog)
        image = dialog.preview.image
        self.assertEqual(image.pixelColor(image.width() // 3, image.height() // 3).alpha(), 0)

    def test_request_passes_the_picture_only_with_an_image(self):
        ctx = SimpleNamespace(layers=[], bed_w=400.0, bed_h=400.0, image_frame=lambda: None,
                              image_picture=lambda max_px=1024: self.fail("image copiée sans cadre"))
        self.assertIsNone(pb.request(ctx, None)[-1])
        ctx.image_frame = lambda: (0.0, 0.0, 10.0, 10.0)
        self.assertIs(pb.request(ctx, None)[-1], ctx.image_picture)            # la fonction, pas l'image


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class ImagePictureTest(unittest.TestCase):
    """ToolContext.image_picture : l'image du canevas en lecture seule, posée dans son cadre."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def context(self, *objects):
        editor = SimpleNamespace(selected_objects=list, document=SimpleNamespace(objects=list(objects)),
                                 layers=SimpleNamespace(layers=[]), machine=SimpleNamespace(bed_w=400, bed_h=400),
                                 dialogs=None)
        editor.images = ImageObjectActions(editor)
        return ToolContext(editor, None, image_frame=editor.images.frame)

    def raster(self, **kw):
        gray = np.full((20, 40), 255, np.uint8)
        gray[:10] = 0                                       # moitié haute noire
        return RasterObject(image_b64=encode_image(gray), width_mm=40.0, height_mm=20.0, x_mm=10.0, y_mm=5.0, **kw)

    def test_picture_of_the_image_in_its_frame(self):
        obj = self.raster()
        before = obj.image_b64
        ctx = self.context(obj)
        self.assertEqual(ctx.image_picture(400).width(), 40)                    # jamais plus fin que l'image
        picture = ctx.image_picture(20)
        self.assertEqual((picture.width(), picture.height()), (20, 10))       # proportions du cadre
        self.assertLess(picture.pixelColor(10, 2).red(), 50)                    # le haut de l'image en haut
        self.assertGreater(picture.pixelColor(10, 8).red(), 200)
        self.assertEqual(obj.image_b64, before)                                 # lecture seule
        x, y, w, h = ctx.image_frame()
        self.assertAlmostEqual(w / h, picture.width() / picture.height())

    def test_turned_image_follows_its_frame(self):
        ctx = self.context(self.raster(rotation_deg=90.0))
        _x, _y, w, h = ctx.image_frame()
        picture = ctx.image_picture(20)
        self.assertEqual((picture.width(), picture.height()), (10, 20))
        self.assertAlmostEqual(w / h, 0.5)

    def test_no_image_no_picture(self):
        self.assertIsNone(self.context().image_picture())
        broken = self.context()
        broken.editor.images = None                                             # erreur : notée, pas d'arrêt
        self.assertIsNone(broken.image_picture())


# Mesure dans un processus à part : le thème de l'application (polices, marges) change tout le processus.
WIDTH_SCRIPT = r"""
import json, sys
sys.path.insert(0, {src!r})
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from laser_studio.ui.fonts import load_bundled_fonts
load_bundled_fonts()
from laser_studio import plugin_loader
from laser_studio.i18n import language
from laser_studio.ui.app.theme import apply_app_theme
from laser_studio.ui.dialogs.generators.dialog import GeneratorsDialog
puzzle = plugin_loader.tool_plugin("puzzle")
widths = {{}}
for theme in ("new_dusk", "new_dawn"):
    apply_app_theme(app, theme)
    for lang in ("fr", "en", "de", "es"):
        language._current_lang = lang          # sans l'écrire dans les préférences
        for mode in ("grid", "count"):
            # Photo disparue au nom très long : son message, raccourci, ne doit pas élargir la fenêtre
            saved = {{"pieces_mode": mode, "count": 300, "folded_sections": [],
                     "image_path": "/absente/" + "photo-de-vacances-" * 8 + ".jpg"}}
            page = ("puzzle", "", QIcon(),
                    lambda parent: puzzle.dialog(parent, [], 400.0, 400.0, saved, (0.0, 0.0, 100.0, 80.0), None))
            window = GeneratorsDialog(None, [page], "puzzle")
            window.show()
            app.processEvents()
            widths[f"{{theme}} {{lang}} {{mode}}"] = window.minimumSizeHint().width()
            window.close()
            window.deleteLater()
print(json.dumps(widths))
"""


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class PuzzleWidthTest(unittest.TestCase):
    def test_fits_a_1366_screen_in_four_languages(self):
        src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
        result = subprocess.run([sys.executable, "-c", WIDTH_SCRIPT.format(src=src)], capture_output=True, text=True,
                                timeout=300, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        widths = json.loads(result.stdout.strip().splitlines()[-1])
        # 90 % de la largeur utile d'un écran de 1366 px : la taille d'ouverture de la fenêtre des générateurs
        too_wide = {case: width for case, width in widths.items() if width > int(1366 * 0.9)}
        self.assertEqual(too_wide, {})


if __name__ == "__main__":
    unittest.main()
