"""Réglages des images du canevas (ImageSettingsPanel et ses pièces) et cadre
« Position du job » (JobPositionBox) : signaux et état."""

import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))

try:
    from PyQt6.QtGui import QShortcut
    from PyQt6.QtWidgets import QAbstractButton, QApplication, QLabel, QPushButton
    from laser_studio.i18n import tr
    from laser_studio.ui.machine.job_position import JobPositionBox
    from laser_studio.ui.vector_editor.image import ImageSettingsPanel
    from laser_studio.ui.vector_editor.image.material_combo import MaterialComboBox
    from laser_studio.ui.vector_editor.image.resolution_box import ResolutionBox
    from laser_studio.ui.widgets import SliderWithButtons
except ImportError:  # PyQt6 manquant
    ImageSettingsPanel = None


def i18n_keys():
    from laser_studio.i18n import TRANSLATIONS
    return TRANSLATIONS


def record(signal):
    received = []
    signal.connect(lambda *args: received.append(args))
    return received


class _QtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self, cls):
        widget = cls()
        self.addCleanup(widget.deleteLater)
        return widget


@unittest.skipIf(ImageSettingsPanel is None, "PyQt6 non importable ici")
class ImageSettingsPanelTests(_QtTest):
    def button(self, panel, key):
        return next(
            b for b in panel.findChildren(QAbstractButton) if b.text() == tr(key)
        )

    def test_processing_settings_ask_for_a_new_rendering(self):
        panel = self.make(ImageSettingsPanel)
        received = record(panel.processing_changed)
        for slider in (
            panel.brightness_slider,
            panel.contrast_slider,
            panel.gamma_slider,
            panel.sharpness_slider,
        ):
            slider.setValue(slider.value() + 10)
        panel.invert_check.toggle()
        panel.algorithm_combo.setCurrentIndex(3)
        self.assertEqual(len(received), 6)
        # La résolution a son propre signal (ImageController la suit aussi).
        resolution = record(panel.resolution_changed)
        panel.lines_per_mm_spin.setValue(12.0)
        self.assertEqual((len(received), resolution), (6, [(12.0,)]))

    def test_algorithm_names_are_translated_but_the_saved_name_stays(self):
        """Interface en anglais : la liste montre « Simple threshold (binary) », mais un ancien projet qui
        enregistre « Seuil Simple (Binaire) » choisit toujours ce tramage, et un choix enregistre le nom d'origine."""
        from laser_studio.i18n import language
        from laser_studio.models.image_settings import ImageSettings
        previous = language._current_lang
        language._current_lang = "en"
        self.addCleanup(setattr, language, "_current_lang", previous)
        panel = self.make(ImageSettingsPanel)
        settings = ImageSettings()
        settings.update(algorithm="Seuil Simple (Binaire)")      # valeur d'un ancien projet
        panel.bind_settings(settings)
        combo = panel.algorithm_combo
        self.assertEqual(combo.currentText(), "Simple threshold (binary)")
        self.assertEqual(combo.itemText(combo.findData("Niveaux de Gris")), "Grayscale")
        self.assertEqual(combo.itemText(combo.findData("Floyd-Steinberg")), "Floyd-Steinberg")
        combo.setCurrentIndex(combo.findData("Niveaux de Gris"))
        self.assertEqual(settings.algorithm, "Niveaux de Gris")

    def test_business_values(self):
        panel = self.make(ImageSettingsPanel)
        material = record(panel.material_changed)
        resolution = record(panel.resolution_changed)
        panel.material_combo.setCurrentIndex(panel.material_combo.findData("slate"))
        panel.lines_per_mm_spin.setValue(12.0)
        panel.dpi_spin.setValue(300.0)                       # 300 DPI = 11,81 lignes/mm
        self.assertEqual(material, [("slate",)])
        self.assertEqual(resolution, [(12.0,), (11.81,)])

    def test_resolution_starts_on_the_laser_focal(self):
        panel = self.make(ImageSettingsPanel)
        self.assertEqual(panel.resolution_mode_combo.currentIndex(), 2)
        self.assertEqual(panel.resolution_stack.currentIndex(), 2)
        received = record(panel.resolution_changed)
        panel.resolution_mode_combo.setCurrentIndex(1)       # DPI : 254 DPI affichés = 10 lignes/mm
        self.assertEqual(panel.resolution_stack.currentIndex(), 1)
        self.assertEqual(received, [(10.0,)])

    def test_buttons_and_shortcuts_emit_their_signal(self):
        panel = self.make(ImageSettingsPanel)
        for key, signal in (
            ("img.configure_focal", panel.configure_focal_requested),
        ):
            received = record(signal)
            self.button(panel, key).click()
            self.assertEqual(received, [()], key)
        # Plus de bouton « Enregistrer comme focale machine ».
        self.assertFalse(hasattr(panel, "save_as_focal_requested"))
        self.assertNotIn("img.save_as_focal", i18n_keys())
        undo, redo = record(panel.undo_requested), record(panel.redo_requested)
        for shortcut in panel.findChildren(QShortcut):
            shortcut.activated.emit()
        self.assertEqual((undo, redo), ([()], [()]))

    def test_as_is_greys_out_the_settings_it_ignores(self):
        panel = self.make(ImageSettingsPanel)
        self.assertFalse(panel.as_is_check.isChecked())
        self.assertTrue(panel.brightness_slider.isEnabled())
        panel.as_is_check.setChecked(True)
        for widget in (panel.brightness_slider, panel.contrast_slider, panel.gamma_slider, panel.sharpness_slider,
                       panel.algorithm_combo, panel.filter_combo):
            self.assertFalse(widget.isEnabled())
        self.assertTrue(panel.as_is_check.isChecked())
        panel.as_is_check.setChecked(False)
        self.assertTrue(panel.algorithm_combo.isEnabled())


@unittest.skipIf(ImageSettingsPanel is None, "PyQt6 non importable ici")
class JobPositionBoxTests(_QtTest):
    def test_origin_choices(self):
        box = self.make(JobPositionBox)
        self.assertEqual(box.title(), tr("ui.job_position_box"))
        self.assertEqual(
            [box.origin_combo.itemText(i) for i in range(2)],
            [tr("ui.origin_bottom_left"), tr("ui.origin_center")],
        )


@unittest.skipIf(ImageSettingsPanel is None, "PyQt6 non importable ici")
class ImagePanelPartsTests(_QtTest):
    def test_slider_buttons_move_by_their_step_and_show_the_value(self):
        row = SliderWithButtons(
            0, 300, 100, step=10, formatter=lambda v: f"{v / 100:.2f}"
        )
        self.addCleanup(row.deleteLater)
        received = record(row.value_changed)
        minus, plus = row.findChildren(QPushButton)
        plus.click()
        minus.click()
        minus.click()
        self.assertEqual(received, [(110,), (100,), (90,)])
        labels = [item.text() for item in row.findChildren(QLabel)]
        self.assertIn("0.90", labels)

    def test_material_combo_emits_the_material(self):
        combo = self.make(MaterialComboBox)
        self.assertEqual((combo.material(), combo.currentIndex()), ("", -1))     # rien choisi : texte d'invite
        self.assertEqual(combo.placeholderText(), tr("img.material_placeholder"))
        received = record(combo.material_changed)
        combo.setCurrentIndex(combo.findData("slate"))
        self.assertEqual((received, combo.material()), ([("slate",)], "slate"))

    def test_material_combo_lists_builtin_and_user_materials(self):
        combo = self.make(MaterialComboBox)
        combo.set_materials(["Mon bois"])
        keys = [combo.itemData(i) for i in range(combo.count())]
        self.assertNotIn("dark", keys)                # plus d'entrées « Fond noir » / « Fond clair »
        self.assertNotIn("light", keys)
        self.assertIn("slate", keys)
        self.assertEqual(keys[-1], "user:Mon bois")
        combo.setCurrentIndex(combo.findData("user:Mon bois"))
        self.assertEqual(combo.material(), "user:Mon bois")
        combo.set_materials([])                       # matière supprimée : le texte d'invite revient
        self.assertEqual((combo.material(), combo.currentIndex()), ("", -1))

    def test_resolution_box_signals_and_pages(self):
        box = self.make(ResolutionBox)
        self.assertEqual(box.stack.currentIndex(), 2)  # focale au départ
        received = record(box.resolution_changed)
        box.mode_combo.setCurrentIndex(1)
        box.dpi_spin.setValue(300.0)
        self.assertEqual(box.stack.currentIndex(), 1)
        self.assertEqual(received, [(10.0,), (11.81,)])
        self.assertFalse(box.quality_label.isVisibleTo(box))  # vide : masqué


if __name__ == "__main__":
    unittest.main()
