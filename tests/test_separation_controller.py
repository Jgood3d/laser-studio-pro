"""Séparation couleur / verre (controllers/separation.py) : image source, tonalité, aperçus, export, réglages liés
et gardés, calculs dans un fil, questions avant de remplacer ou d'écraser. Les miroirs et l'algorithme de l'image
gravée sont lus sur un ImageSettings (comme ceux de SeparationImage)."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PIL import Image
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.separation import (
        PREVIEW_ENGRAVE, PREVIEW_ORIGINAL, PREVIEW_PRINT, PREVIEW_SIMULATION, SETTINGS_KEY, SeparationController,
    )
    from laser_studio.core.preferences import ui_preferences
    from laser_studio.models.image_settings import ImageSettings
    from laser_studio.models.separation import SUPPORT_CUSTOM, SUPPORT_TRACING, SeparationSettings
    from job_fakes import FakeDialogs, memory_preferences
except ImportError:  # PyQt6, Pillow manquants
    SeparationController = None


def wait(app, controller, timeout=20.0):
    """Laisse finir les calculs en fond du contrôleur."""
    end = time.monotonic() + timeout
    while controller.busy() and time.monotonic() < end:
        app.processEvents()
        time.sleep(0.002)
    app.processEvents()


@unittest.skipIf(SeparationController is None, "PyQt6 / Pillow non importables ici")
class SeparationControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "vitrail.png")
        image = Image.new("RGBA", (300, 200), (200, 40, 40, 255))
        image.paste((40, 40, 200, 0), (150, 0, 300, 200))      # moitié transparente
        image.save(self.path)
        self.image_settings = ImageSettings()
        self.settings = SeparationSettings()
        self.c = SeparationController(self.settings, self.image_settings, engrave_lmm=lambda: 10.0,
                                      dialogs=FakeDialogs())
        self.sources = []
        self.c.source_changed.connect(lambda ratio, name, size: self.sources.append((ratio, name, size)))

    def test_load_reports_the_image(self):
        self.c.load(self.path)
        self.assertEqual(self.sources, [(1.5, "vitrail.png", (300, 200))])

    def test_transparency_is_flattened_on_white(self):
        self.c.load(self.path)
        self.assertEqual(self.c.source.getpixel((250, 100)), (255, 255, 255))

    def test_unreadable_file_changes_nothing(self):
        bad = os.path.join(self.dir.name, "pas_une_image.png")
        with open(bad, "w") as f:
            f.write("texte")
        with self.assertRaises(OSError):                      # Pillow : UnidentifiedImageError
            self.c.load(bad)
        self.assertFalse(self.c.has_image())
        self.assertFalse(self.image_settings.invert)

    def test_rotate_and_clear(self):
        self.assertFalse(self.c.rotate(90))
        self.c.load(self.path)
        self.assertTrue(self.c.rotate(90))
        self.assertEqual(self.c.source.size, (200, 300))
        self.c.clear()
        self.assertFalse(self.c.has_image())
        self.assertEqual(self.sources[-1], (None, "", None))

    def test_tone_has_the_plate_size_and_is_computed_in_a_thread(self):
        tones = []
        self.c.tone_ready.connect(
            lambda image, w, h, encoded: tones.append((image.mode, w, h, image.size, bool(encoded))))
        self.c.push_tone()                        # pas d'image : rien
        self.c.load(self.path)
        self.settings.update(keep_ratio=False, plate_w=120.0, plate_h=80.0)
        self.c.push_tone()
        self.assertEqual(tones, [])               # pas encore : le calcul tourne dans un fil
        self.assertTrue(self.c.busy())
        wait(self.app, self.c)
        mode, w, h, size, encoded = tones[-1]
        self.assertEqual((mode, w, h, encoded), ("L", 120.0, 80.0, True))   # PNG du canevas fait dans le fil
        self.assertAlmostEqual(size[0] / size[1], 1.5, places=2)

    def test_previews_and_export(self):
        self.c.load(self.path)
        engraved = np.full((80, 120), 255, dtype=np.uint8)
        engraved[:, :60] = 0
        for index in (PREVIEW_ORIGINAL, PREVIEW_ENGRAVE, PREVIEW_PRINT, PREVIEW_SIMULATION):
            self.assertIsNotNone(self.c.render_preview(index, engraved))
        files, pdf_ok = self.c.export(self.dir.name, engraved)
        names = sorted(os.path.basename(p) for p in files)
        self.assertIn("vitrail_gravure.png", names)
        self.assertIn("vitrail_couleur.png", names)
        self.assertEqual(pdf_ok, "vitrail_couleur.pdf" in names)
        for path in files:
            self.assertTrue(os.path.getsize(path) > 0)

    # -- réglages liés

    def test_plate_follows_the_image_proportions_and_rotation(self):
        self.c.load(self.path)                    # 1,5
        self.settings.update(plate_w=150.0)
        self.c._fit_plate()
        self.assertEqual(self.settings.plate_h, 100.0)
        self.settings.update(plate_h=50.0)
        self.assertEqual(self.settings.plate_w, 75.0)
        self.settings.update(plate_w=120.0)
        self.assertEqual(self.settings.plate_h, 80.0)
        self.c.rotate_image(90)
        self.assertEqual((self.settings.plate_w, self.settings.plate_h), (80.0, 120.0))
        self.settings.update(keep_ratio=False, plate_w=200.0)
        self.assertEqual(self.settings.plate_h, 120.0)                 # proportions libres
        wait(self.app, self.c)

    def test_support_presets_and_custom_when_a_slider_moves(self):
        self.settings.update(support=SUPPORT_TRACING)
        self.assertEqual((self.settings.saturation, self.settings.lightness, self.settings.diffusion), (170, 90, 60))
        self.settings.update(saturation=180)
        self.assertEqual(self.settings.support, SUPPORT_CUSTOM)
        self.settings.update(saturation=170)                           # mêmes valeurs qu'un préréglage : reste
        self.assertEqual(self.settings.support, SUPPORT_CUSTOM)

    def test_frame_args_come_from_the_model(self):
        self.assertEqual(self.settings.frame_args(), (0, 1.0, 0.5, 0.5))
        self.settings.update(keep_ratio=False, crop_zoom=150)
        self.assertTrue(self.settings.crop_active())
        self.assertEqual(self.settings.frame_args(), (0, 1.5, 0.5, 0.5))
        self.settings.update(framing=1)
        self.assertFalse(self.settings.crop_active())
        self.assertEqual(self.settings.frame_args(), (1, 1.0, 0.5, 0.5))

    def test_fit_a4(self):
        self.settings.update(keep_ratio=False, plate_w=320.0, plate_h=150.0)
        self.assertFalse(self.settings.fits_a4())
        self.c.fit_a4()
        self.assertTrue(self.settings.fits_a4())
        self.assertAlmostEqual(self.settings.plate_w / self.settings.plate_h, 320 / 150, places=2)
        self.assertLessEqual(self.settings.plate_w, 297.0)


@unittest.skipIf(SeparationController is None, "PyQt6 / Pillow non importables ici")
class SeparationSettingsKeptTests(unittest.TestCase):
    """Réglages gardés dans les préférences, « Réinitialiser »."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.stores = memory_preferences(self)

    def make(self):
        settings = SeparationSettings()
        c = SeparationController(settings, ImageSettings(), engrave_lmm=lambda: 10.0, dialogs=FakeDialogs())
        c.keep_settings(ui_preferences())
        return settings, c

    def test_defaults_are_those_of_new_settings(self):
        fresh = SeparationSettings().to_dict()
        fresh.pop("collapsed")
        self.assertEqual(SeparationSettings.defaults(), fresh)

    def test_settings_are_kept_from_one_launch_to_the_next(self):
        settings, c = self.make()
        settings.update(gain=7, saturation=210, keep_ratio=False, crop_zoom=180, collapsed="black")
        c.save_settings()
        saved = json.loads(self.stores["UIConfig"].values[SETTINGS_KEY])
        self.assertEqual((saved["gain"], saved["crop_zoom"]), (7, 180))
        again, _c = self.make()
        self.assertEqual((again.gain, again.saturation, again.keep_ratio, again.crop_zoom, again.collapsed),
                         (7, 210, False, 180, "black"))

    def test_unreadable_saved_settings_give_the_defaults(self):
        ui_preferences().set(SETTINGS_KEY, "{pas du json")
        settings, _c = self.make()
        self.assertEqual(settings.gain, 0)

    def test_reset_brings_back_the_defaults_but_not_the_sections(self):
        settings, c = self.make()
        settings.update(gain=7, support=SUPPORT_TRACING, print_dpi=600, collapsed="black")
        c.reset_settings()
        self.assertEqual({k: settings.get(k) for k in SeparationSettings.defaults()}, SeparationSettings.defaults())
        self.assertEqual(settings.collapsed, "black")


@unittest.skipIf(SeparationController is None, "PyQt6 / Pillow non importables ici")
class SeparationActionsTests(unittest.TestCase):
    """Actions de l'onglet passées au contrôleur : chargement, rotation, aperçus, export, grille de test."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = os.path.join(self.dir.name, "vitrail.png")
        Image.new("RGB", (300, 200), (200, 40, 40)).save(self.path)
        self.engraved = None
        self.task_threads = []
        self.visible = True
        self.current = PREVIEW_ENGRAVE
        self.image_busy = False
        self.gcode = ""
        self.dialogs = FakeDialogs(path=self.dir.name)
        self.c = SeparationController(
            SeparationSettings(), ImageSettings(), engrave_lmm=lambda: 10.0, dialogs=self.dialogs,
            engraved_task=self.engraved_task, image_busy=lambda: self.image_busy,
            current_preview=lambda: self.current, is_visible=lambda: self.visible,
            current_gcode=lambda: self.gcode)
        self.events = []
        self.c.tone_ready.connect(lambda *_a: self.events.append("tone"))
        self.c.preview_ready.connect(lambda index, image: self.events.append(("preview", index, image.size)))
        self.c.engrave_dpi_changed.connect(lambda dpi: self.events.append(("dpi", dpi)))

    def engraved_task(self):
        if self.engraved is None:
            return None
        engraved = self.engraved

        def task():
            self.task_threads.append(threading.current_thread() is threading.main_thread())
            return engraved
        return task

    def load(self):
        self.c.load_path(self.path)
        wait(self.app, self.c)

    def test_open_image_loads_in_a_thread_then_fits_the_plate_then_sends_the_tone(self):
        self.dialogs.path = self.path
        self.c.open_image()
        self.assertFalse(self.c.has_image())                         # lue dans un fil
        wait(self.app, self.c)
        self.assertTrue(self.c.has_image())
        self.assertEqual(self.c.settings.plate_h, 100.0)             # 150 / 1,5 : plaque ajustée avant l'envoi
        self.assertEqual(self.events, ["tone"])
        self.assertEqual(self.dialogs.kinds(), ["open_file"])

    def test_cancelled_or_unreadable_image(self):
        self.dialogs.path = ""
        self.c.open_image()                                          # annulé
        self.c.load_path(os.path.join(self.dir.name, "absent.png"))
        wait(self.app, self.c)
        self.assertFalse(self.c.has_image())
        self.assertEqual(self.events, [])
        self.assertEqual(self.dialogs.kinds(), ["open_file", "error"])

    def test_rotate_image_swaps_the_plate_then_sends_the_tone(self):
        self.c.rotate_image(90)                                      # sans image : rien
        self.load()
        self.events.clear()
        self.c.rotate_image(90)
        wait(self.app, self.c)
        self.assertEqual((self.c.settings.plate_w, self.c.settings.plate_h), (100.0, 150.0))
        self.assertEqual(self.events, ["tone"])

    def test_resolution_changed_shows_the_dpi(self):
        self.c.resolution_changed()
        self.assertEqual(self.events, [("dpi", 254)])

    def test_preview_waits_until_the_tab_is_shown_and_is_computed_in_a_thread(self):
        self.load()
        self.engraved = np.full((50, 80), 255, np.uint8)
        self.visible = False
        self.events.clear()
        self.c.engraved_changed()
        wait(self.app, self.c)
        self.assertEqual(self.events, [("dpi", 254)])               # onglet masqué : rien de calculé
        self.visible = True
        self.c.refresh_if_dirty()
        wait(self.app, self.c)
        self.assertEqual(self.events[-1], ("preview", PREVIEW_ENGRAVE, (80, 50)))
        self.assertEqual(self.task_threads, [False])                 # calque noir lu hors du fil de l'interface
        self.c.refresh_if_dirty()                                    # déjà à jour
        self.c.render_current()
        wait(self.app, self.c)
        self.assertEqual(len(self.events), 2)

    def test_export_files_in_a_thread(self):
        self.c.export_files()                                        # pas d'image
        self.load()
        self.engraved = np.full((50, 80), 255, np.uint8)
        self.image_busy = True
        self.c.export_files()                                        # calque noir pas encore à jour
        self.image_busy = False
        self.c.export_files()
        self.assertEqual(self.dialogs.kinds(), ["info", "info", "open_folder"])     # message à la fin du fil
        wait(self.app, self.c)
        self.assertEqual(self.dialogs.kinds()[-1], "info")
        self.assertTrue(os.path.isfile(os.path.join(self.dir.name, "vitrail_gravure.png")))
        self.assertIn("vitrail_couleur.png", self.dialogs.last_text("info"))

    def test_export_asks_before_overwriting_the_files_of_a_previous_export(self):
        self.load()
        self.engraved = np.full((50, 80), 255, np.uint8)
        old = os.path.join(self.dir.name, "vitrail_gravure.png")
        with open(old, "w") as f:
            f.write("ancien")
        self.dialogs.answer = False
        self.c.export_files()
        wait(self.app, self.c)
        self.assertEqual(self.dialogs.kinds(), ["open_folder", "confirm"])
        self.assertIn("vitrail_gravure.png", self.dialogs.last_text("confirm"))
        with open(old) as f:
            self.assertEqual(f.read(), "ancien")                     # refusé : rien d'écrasé
        self.dialogs.answer = True
        self.c.export_files()
        wait(self.app, self.c)
        self.assertGreater(os.path.getsize(old), len("ancien"))

    def test_export_cancelled(self):
        self.load()
        self.engraved = np.full((50, 80), 255, np.uint8)
        self.dialogs.path = ""
        self.c.export_files()
        self.assertEqual(self.dialogs.kinds(), ["open_folder"])

    def test_gain_test_asks_before_replacing_the_gcode_shown(self):
        started = []
        start = lambda: started.append(1) or True  # noqa: E731
        self.assertTrue(self.c.request_gain_test(start))             # rien d'affiché : pas de question
        self.assertEqual(self.dialogs.kinds(), [])
        self.gcode = "G1 X10\n"
        self.dialogs.answer = False
        self.assertFalse(self.c.request_gain_test(start))
        self.assertEqual((len(started), self.dialogs.kinds()), (1, ["confirm"]))
        self.dialogs.answer = True
        self.c.request_gain_test(start)
        self.assertEqual(len(started), 2)


if __name__ == "__main__":
    unittest.main()
