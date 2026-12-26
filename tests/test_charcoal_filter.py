"""Effet fusain (image/filters.charcoal_filter), dans le traitement de l'image, ses réglages et sa fenêtre."""
import os
import sys
import unittest

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PIL import Image
    from laser_studio.image.dithering import apply_settings, comparison_thumbnails, process_image
    from laser_studio.image.filters import charcoal_filter
except ImportError:  # numpy, scipy ou Pillow manquant
    charcoal_filter = None


def disc_image():
    """Un disque sombre sur fond clair, avec un dégradé : des contours et des tons."""
    y, x = np.mgrid[0:120, 0:120]
    arr = 230.0 - 0.4 * x
    arr[(x - 60) ** 2 + (y - 60) ** 2 < 30 ** 2] = 60.0
    return arr.astype(np.float32)


@unittest.skipIf(charcoal_filter is None, "scipy / Pillow non importables ici")
class CharcoalFilterTests(unittest.TestCase):
    def test_no_effect_without_radius(self):
        arr = disc_image()
        np.testing.assert_array_equal(charcoal_filter(arr, 0, 60, 30), arr)

    def test_input_is_not_modified_and_output_stays_in_range(self):
        arr = disc_image()
        before = arr.copy()
        out = charcoal_filter(arr, 6, 80, 40)
        np.testing.assert_array_equal(arr, before)
        self.assertEqual(out.shape, arr.shape)
        self.assertGreaterEqual(float(out.min()), 0.0)
        self.assertLessEqual(float(out.max()), 255.0)

    def test_flat_areas_turn_white_and_the_outline_is_drawn(self):
        out = charcoal_filter(disc_image(), 6, 60, 0)
        self.assertGreater(out[60, 60], 240)                    # l'intérieur plat du disque : blanc, sans estompage
        self.assertGreater(out[5, 100], 240)                    # le fond aussi
        self.assertLess(float(out[60, 28:34].min()), 120)       # le bord du disque : trait foncé

    def test_blackness_darkens_the_strokes(self):
        photo = np.random.default_rng(3).uniform(0, 255, (120, 120)).astype(np.float32)
        means = [float(charcoal_filter(photo, 5, k, 0).mean()) for k in (0, 40, 100)]
        self.assertEqual(means, sorted(means, reverse=True))
        self.assertLess(means[2], means[0])

    def test_smudging_brings_back_the_tones_of_the_photo(self):
        arr = disc_image()
        strokes_only = charcoal_filter(arr, 6, 60, 0)
        smudged = charcoal_filter(arr, 6, 60, 100)
        self.assertLess(float(smudged[60, 60]), float(strokes_only[60, 60]))     # l'ombre du disque se remplit
        self.assertLessEqual(float(smudged.mean()), float(strokes_only.mean()))


@unittest.skipIf(charcoal_filter is None, "scipy / Pillow non importables ici")
class CharcoalInProcessingTests(unittest.TestCase):
    PARAMS = dict(w_mm=20, h_mm=20, lmm=6, mirror_h=False, mirror_v=False, bright=0, contrast=0, gamma=100,
                  sharp=0, invert=False, algo="Niveaux de Gris")

    def image(self):
        return Image.fromarray(np.clip(disc_image(), 0, 255).astype(np.uint8))

    def test_off_by_default_and_applied_when_set(self):
        plain, _ = process_image(self.image(), self.PARAMS)
        same, _ = process_image(self.image(), dict(self.PARAMS, charcoal_r=0, charcoal_k=90, charcoal_s=90))
        np.testing.assert_array_equal(plain, same)
        drawn, _ = process_image(self.image(), dict(self.PARAMS, charcoal_r=10, charcoal_k=60, charcoal_s=0))
        self.assertTrue((plain != drawn).any())

    def test_canvas_image_settings_and_thumbnails_apply_it_too(self):
        gray = np.clip(disc_image(), 0, 255).astype(np.uint8)
        self.assertIs(apply_settings(gray, {}, 6.0), gray)                       # sans réglage : l'image elle-même
        out = apply_settings(gray, {"charcoal_radius": 10, "charcoal_black": 60, "charcoal_smudge": 0}, 6.0)
        self.assertFalse(np.array_equal(out, gray))
        plain = dict(comparison_thumbnails(self.image(), 0, 0, 100, 0, False))
        drawn = dict(comparison_thumbnails(self.image(), 0, 0, 100, 0, False, charcoal=(10, 60, 0, 20.0)))
        self.assertTrue(any((plain[k] != drawn[k]).any() for k in plain))


class CharcoalSettingsTests(unittest.TestCase):
    def test_saved_in_projects_and_old_projects_get_the_defaults(self):
        try:
            from laser_studio.models.image_settings import ImageSettings, project_values
        except ImportError:
            self.skipTest("PyQt6 non importable ici")
        settings = ImageSettings()
        settings.update(charcoal_radius=12, charcoal_black=70, charcoal_smudge=45)
        params = settings.processing_params()
        self.assertEqual((params["charcoal_r"], params["charcoal_k"], params["charcoal_s"]), (12, 70, 45))
        values = project_values({"charcoal_r": 12, "charcoal_k": 70, "charcoal_s": 45})
        self.assertEqual((values["charcoal_radius"], values["charcoal_black"], values["charcoal_smudge"]),
                         (12, 70, 45))
        values = project_values({"bright": 0})                        # ancien projet sans fusain
        self.assertEqual((values["charcoal_radius"], values["charcoal_black"], values["charcoal_smudge"]),
                         (0, 60, 30))


class CharcoalDialogTests(unittest.TestCase):
    """Liste « Appliquer un filtre » et fenêtre « Fusain » : aperçu en direct, Annuler remet l'image, un seul
    filtre à la fois."""

    @classmethod
    def setUpClass(cls):
        try:
            from PyQt6.QtWidgets import QApplication
        except ImportError:
            raise unittest.SkipTest("PyQt6 non importable ici") from None
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from laser_studio.models.image_settings import ImageSettings
        self.settings = ImageSettings()

    def dialog(self, **kwargs):
        from laser_studio.ui.vector_editor.image.charcoal_dialog import DEFAULT_RADIUS, CharcoalFilterDialog
        from PyQt6 import sip
        dialog = CharcoalFilterDialog(self.settings, **kwargs)
        self.addCleanup(lambda: None if sip.isdeleted(dialog) else dialog.deleteLater())
        return dialog, DEFAULT_RADIUS

    def test_opening_applies_the_effect_and_sliders_follow_live(self):
        dialog, default = self.dialog()
        self.assertFalse(dialog.isModal())
        self.assertEqual(self.settings.charcoal_radius, default)           # aperçu dès l'ouverture
        dialog.radius.slider.setValue(30)
        dialog.black.slider.setValue(75)
        dialog.smudge.slider.setValue(10)
        dialog.accept()
        self.assertEqual((self.settings.charcoal_radius, self.settings.charcoal_black,
                          self.settings.charcoal_smudge), (30, 75, 10))

    def test_cancel_restores_the_previous_settings(self):
        self.settings.update(charcoal_radius=12, charcoal_black=25, charcoal_smudge=5)
        dialog, _default = self.dialog()
        dialog.radius.slider.setValue(40)
        dialog.reject()
        self.assertEqual((self.settings.charcoal_radius, self.settings.charcoal_black,
                          self.settings.charcoal_smudge), (12, 25, 5))

    def test_the_comic_effect_is_switched_off_while_charcoal_is_on_and_comes_back_on_cancel(self):
        self.settings.update(cartoon_radius=20)
        dialog, _default = self.dialog()
        self.assertEqual(self.settings.cartoon_radius, 0)
        dialog.reject()
        self.assertEqual((self.settings.cartoon_radius, self.settings.charcoal_radius), (20, 0))
        dialog, _default = self.dialog()
        dialog.accept()
        self.assertEqual(self.settings.cartoon_radius, 0)

    def test_the_comic_dialog_switches_charcoal_off_the_same_way(self):
        from laser_studio.ui.vector_editor.image.cartoon_dialog import CartoonFilterDialog
        from PyQt6 import sip
        self.settings.update(charcoal_radius=15)
        dialog = CartoonFilterDialog(self.settings)
        self.addCleanup(lambda: None if sip.isdeleted(dialog) else dialog.deleteLater())
        self.assertEqual(self.settings.charcoal_radius, 0)
        self.assertGreater(self.settings.cartoon_radius, 0)
        dialog.reject()
        self.assertEqual((self.settings.cartoon_radius, self.settings.charcoal_radius), (0, 15))

    def test_filter_list_offers_charcoal_and_follows_the_model(self):
        from laser_studio.ui.vector_editor.image.settings_panel import (FILTER_CARTOON, FILTER_CHARCOAL,
                                                                        FILTER_NONE, ImageSettingsPanel)
        panel = ImageSettingsPanel()
        self.addCleanup(panel.deleteLater)
        panel.bind_settings(self.settings)
        asked = []
        panel.filter_requested.connect(asked.append)
        self.assertEqual([panel.filter_combo.itemData(i) for i in range(panel.filter_combo.count())],
                         [FILTER_NONE, FILTER_CARTOON, FILTER_CHARCOAL])
        self.assertEqual(panel.filter_combo.currentData(), FILTER_NONE)
        self.settings.update(charcoal_radius=10)                           # projet ouvert, Ctrl+Z…
        self.assertEqual(panel.filter_combo.currentData(), FILTER_CHARCOAL)
        self.assertEqual(asked, [])                                        # pas une demande de l'utilisateur
        self.settings.update(charcoal_radius=0, cartoon_radius=10)
        self.assertEqual(panel.filter_combo.currentData(), FILTER_CARTOON)
        panel.filter_combo.activated.emit(panel.filter_combo.findData(FILTER_CHARCOAL))
        self.assertEqual(asked, [FILTER_CHARCOAL])

    def test_choosing_filters_in_the_list_opens_one_window_at_a_time(self):
        from unittest import mock
        from laser_studio.ui.vector_editor.image.settings_actions import connect_settings_actions
        from laser_studio.ui.vector_editor.image.settings_panel import (FILTER_CARTOON, FILTER_CHARCOAL,
                                                                        FILTER_NONE, ImageSettingsPanel)
        panel = ImageSettingsPanel()
        self.addCleanup(panel.deleteLater)
        library = mock.Mock()
        library.user_names.return_value = []
        connect_settings_actions(panel, self.settings, library, mock.Mock(), None)
        panel.filter_requested.emit(FILTER_CHARCOAL)
        self.assertGreater(self.settings.charcoal_radius, 0)
        panel.filter_requested.emit(FILTER_CARTOON)                        # l'autre filtre : le fusain s'arrête
        self.assertEqual(self.settings.charcoal_radius, 0)
        self.assertGreater(self.settings.cartoon_radius, 0)
        panel.filter_requested.emit(FILTER_NONE)
        self.assertEqual((self.settings.cartoon_radius, self.settings.charcoal_radius), (0, 0))


if __name__ == "__main__":
    unittest.main()
