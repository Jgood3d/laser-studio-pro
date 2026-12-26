"""Onglet « Séparation couleur / verre » (SeparationTab) : champs liés aux réglages, briques communes (rubriques,
curseurs avec champ, boutons de choix, alerte, zone d'aperçu, pied), signaux, et un seul nom pour
l'engraissement du point."""

import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from PIL import Image
    from PyQt6.QtCore import QMimeData, QPointF, Qt, QUrl
    from PyQt6.QtGui import QDropEvent
    from PyQt6.QtWidgets import QApplication, QScrollArea, QSlider, QTabWidget
    from laser_studio.i18n.texts.image import TEXTS
    from laser_studio.models.separation import FRAMING_STRETCH, SeparationSettings
    from laser_studio.ui.tabs.separation import SeparationTab
except ImportError:  # PyQt6 manquant
    SeparationTab = None


def record(signal):
    received = []
    signal.connect(lambda *args: received.append(args))
    return received


@unittest.skipIf(SeparationTab is None, "PyQt6 non importable ici")
class SeparationTabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        tab = SeparationTab()
        self.addCleanup(tab.deleteLater)
        self.settings = SeparationSettings()
        tab.bind_settings(self.settings)
        return tab

    def test_fields_follow_the_settings_both_ways(self):
        tab = self.make()
        tab.plate_width_spin.setValue(120.0)
        self.assertEqual(self.settings.plate_w, 120.0)
        self.settings.update(saturation=210, diffusion=40)
        self.assertEqual(tab.saturation_spin.value(), 210)
        self.assertAlmostEqual(tab.diffusion_spin.value(), 0.40)       # mm, deux décimales
        tab.framing_choice.setCurrentIndex(FRAMING_STRETCH)
        self.assertEqual(self.settings.framing, FRAMING_STRETCH)
        tab.gain_spin.setValue(5)
        self.assertEqual(self.settings.gain, 5)

    def test_sliders_have_a_field_and_choices_are_buttons(self):
        tab = self.make()
        sliders = tab.findChildren(QSlider)
        self.assertEqual(len(sliders), 8)                               # zoom, x, y, gain, saturation, clarté…
        self.assertFalse(tab.findChildren(QTabWidget))                  # aperçus dans un PreviewPane
        self.assertEqual(tab.preview_choice.count(), 4)
        self.assertEqual(tab.support_choice.count(), 3)

    def test_crop_is_only_active_with_free_proportions_and_crop_framing(self):
        tab = self.make()
        self.assertFalse(tab.crop_zoom_spin.isEnabled())
        self.assertFalse(tab.framing_choice.isEnabled())
        self.settings.update(keep_ratio=False)
        self.assertTrue(tab.crop_zoom_spin.isEnabled())
        self.settings.update(framing=FRAMING_STRETCH)
        self.assertFalse(tab.crop_zoom_spin.isEnabled())
        self.settings.update(framing=0, crop_zoom=150)
        tab.reset_crop()
        self.assertEqual(self.settings.crop_zoom, 100)

    def test_alert_before_export_when_the_pdf_does_not_fit_a4(self):
        tab = self.make()
        tab.show()
        self.assertFalse(tab.a4_alert.isVisible())
        self.settings.update(keep_ratio=False, plate_w=320.0, plate_h=150.0)
        self.assertTrue(tab.a4_alert.isVisible())
        self.assertIn("320", tab.a4_alert.label.text())
        fix = record(tab.fit_a4_requested)
        tab.a4_alert.button.click()
        self.assertEqual(len(fix), 1)
        self.settings.update(plate_w=200.0)
        self.assertFalse(tab.a4_alert.isVisible())

    def test_sections_fold_and_their_state_is_a_setting(self):
        tab = self.make()
        self.assertFalse(tab.sections["crop"].is_expanded())            # repliée d'office
        tab.sections["black"].header.click()
        self.assertEqual(self.settings.collapsed_sections(), {"crop", "black"})

    def test_footer_and_no_horizontal_scrollbar(self):
        tab = self.make()
        self.assertFalse(tab.export_button.isEnabled())                 # pas d'image
        tab.set_source(1.5, "photo.jpg", (300, 200))
        self.assertTrue(tab.export_button.isEnabled())
        self.assertEqual(tab.file_label.text(), "photo.jpg")
        resets, exports = record(tab.reset_requested), record(tab.export_requested)
        tab.reset_button.click()
        tab.export_button.click()
        self.assertEqual((len(resets), len(exports)), (1, 1))
        scroll = tab.findChild(QScrollArea)
        self.assertEqual(scroll.horizontalScrollBarPolicy(), Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def test_previews_are_kept_and_shown_by_their_button(self):
        tab = self.make()
        changed = record(tab.preview_tab_changed)
        tab.show_preview(0, Image.new("RGB", (40, 20), "red"))
        self.assertIsNone(tab.preview.image)                            # Simulation affichée
        tab.preview_choice.setCurrentIndex(0)
        self.assertEqual(changed, [(0,)])
        self.assertEqual(tab.preview.image.width(), 40)
        tab.set_source(None, "")
        self.assertIsNone(tab.preview.image)

    def test_help_page(self):
        self.assertEqual(SeparationTab.HELP_PAGE, "aide/outil-separation/")
        self.assertTrue(os.path.isfile(os.path.join(REPO, "documentation", "aide", "outil-separation.md")))

    def test_dropping_an_image_emits_its_path(self):
        tab = self.make()
        dropped = record(tab.image_dropped)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile("/tmp/photo.JPG"), QUrl.fromLocalFile("/tmp/notes.txt")])
        event = QDropEvent(QPointF(1, 1), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton,
                           Qt.KeyboardModifier.NoModifier)
        tab.dropEvent(event)
        self.assertEqual(dropped, [("/tmp/photo.JPG",)])


@unittest.skipIf(SeparationTab is None, "PyQt6 non importable ici")
class SeparationTextsTests(unittest.TestCase):
    """Un seul nom pour l'engraissement du point dans l'interface, une seule orthographe de « rétroéclairage »."""

    def test_one_name_for_the_dot_gain(self):
        for key, texts in TEXTS.items():
            if not key.startswith("sep."):
                continue
            self.assertNotIn("gain de point", texts["fr"].lower(), key)
            self.assertNotIn("rétro-éclairage", texts["fr"], key)
        for key in ("sep.gain", "sep.gain_test_btn", "sep.gain_test_title"):
            self.assertIn("engraissement", TEXTS[key]["fr"].lower(), key)
        self.assertIn("Engraissement du point (%)", TEXTS["sep.gain_test_done"]["fr"])

    def test_gcode_header_uses_the_same_name(self):
        with open(os.path.join(REPO, "src", "laser_studio", "controllers", "job.py"), encoding="utf-8") as f:
            source = f.read()
        self.assertIn("TEST DE L'ENGRAISSEMENT DU POINT", source)
        self.assertNotIn("GAIN DE POINT", source)


if __name__ == "__main__":
    unittest.main()
