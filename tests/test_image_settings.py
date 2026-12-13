"""Réglages de tramage (models/image_settings.py), ceux des anciens projets, leur liaison
aux champs du panneau, et les calculs de résolution (image/resolution.py)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.image.resolution import (
    dpi_to_lmm, focal_to_lmm, lmm_to_dpi, resolution_quality,
)

try:
    from PyQt6.QtGui import QAction
    from PyQt6.QtWidgets import QApplication, QCheckBox, QComboBox, QSlider
    from laser_studio.models.image_settings import ImageSettings, project_values
    from laser_studio.ui.binding import bind
except ImportError:  # PyQt6 manquant
    ImageSettings = None


class ResolutionTests(unittest.TestCase):
    def test_conversions(self):
        self.assertAlmostEqual(dpi_to_lmm(254), 10.0)
        self.assertAlmostEqual(lmm_to_dpi(10), 254.0)
        self.assertAlmostEqual(focal_to_lmm(0.08), 12.5)
        self.assertAlmostEqual(focal_to_lmm(0), 10.0)            # spot non réglé : 0,1 mm

    def test_quality_levels(self):
        cases = {50: "image.quality_too_fine", 12: "image.quality_fine", 10: "image.quality_fine_ok",
                 5: "image.quality_recommended", 1 / 0.225: "image.quality_recommended",
                 2: "image.quality_coarse"}
        for lmm, key in cases.items():
            self.assertEqual(resolution_quality(0.1, lmm)[2], key, lmm)
        self.assertIsNone(resolution_quality(0, 10))


@unittest.skipIf(ImageSettings is None, "PyQt6 non importable ici")
class ImageSettingsTests(unittest.TestCase):
    def test_choosing_a_material_sets_the_negative(self):
        s = ImageSettings()
        s.choose_material("dark")
        self.assertEqual((s.material_bg, s.invert), ("dark", True))
        s.update(invert=False)                    # la case reste modifiable à part
        s.choose_material("light")
        self.assertEqual((s.material_bg, s.invert), ("light", False))
        s.update(material_bg="bois")              # valeur inconnue : ignorée
        self.assertEqual(s.material_bg, "light")

    def test_old_projects(self):
        values = project_values({"bright": 10, "gamma": 150, "algo": "Atkinson", "material_bg": "dark",
                                 "as_is": True})
        self.assertEqual((values["brightness"], values["gamma"], values["algorithm"], values["material_bg"],
                          values["as_is"]), (10, 150, "Atkinson", "dark", True))
        values = project_values({"invert": True})          # plus ancien : matière déduite du négatif
        self.assertEqual((values["material_bg"], values["brightness"], values["algorithm"], values["as_is"]),
                         ("dark", 0, "Floyd-Steinberg", False))

    def test_as_is_is_sent_to_the_processing(self):
        s = ImageSettings()
        self.assertFalse(s.as_is)                                  # décoché par défaut
        s.update(as_is=True)
        self.assertTrue(s.processing_params()["as_is"])


@unittest.skipIf(ImageSettings is None, "PyQt6 non importable ici")
class BindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_slider_checkbox_action_and_combo_follow_the_model(self):
        s = ImageSettings()
        slider = QSlider()
        slider.setRange(-100, 100)
        check, action, combo = QCheckBox(), QAction(None), QComboBox()
        action.setCheckable(True)
        combo.addItems(["Floyd-Steinberg", "Atkinson"])
        bind(slider, s, "brightness")
        bind(check, s, "invert")
        bind(action, s, "mirror_h")
        bind(combo, s, "algorithm", to_widget=combo.findText, from_widget=combo.itemText)
        s.update(brightness=-30, invert=True, mirror_h=True, algorithm="Atkinson")
        self.assertEqual((slider.value(), check.isChecked(), action.isChecked(), combo.currentText()),
                         (-30, True, True, "Atkinson"))
        slider.setValue(15)
        action.setChecked(False)
        combo.setCurrentIndex(0)
        self.assertEqual((s.brightness, s.mirror_h, s.algorithm), (15, False, "Floyd-Steinberg"))


if __name__ == "__main__":
    unittest.main()
