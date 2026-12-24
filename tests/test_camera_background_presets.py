"""Réglages du fond caméra : préréglages de correction par épaisseur de pièce (1 à 20 mm), mémorisés et modifiables."""
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6.QtWidgets import QApplication, QWidget
    from job_fakes import memory_preferences
    from laser_studio.controllers.camera import CameraController
    from laser_studio.ui.dialogs.camera.background_settings import PRESET_MM, CameraBackgroundDialog
except ImportError:  # PyQt6 ou OpenCV absent
    CameraController = None


@unittest.skipIf(CameraController is None, "environnement : PyQt6 ou OpenCV absent")
class PresetStorageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        memory_preferences(self)
        self.controller = CameraController(QWidget(), bed_size=lambda: (400, 300), dialogs=mock.Mock())

    def test_presets_are_remembered(self):
        self.assertEqual(self.controller.overlay_offset_presets(), {})
        self.controller.set_overlay_offset_presets({5: (2.25, 1.7), 10: (-0.5, 0.0)})
        self.assertEqual(self.controller.overlay_offset_presets(), {5: (2.25, 1.7), 10: (-0.5, 0.0)})

    def test_summary_tells_the_applied_settings(self):
        from laser_studio.i18n import tr
        self.controller.set_overlay_thickness_mm(5.0)
        self.assertEqual(self.controller.overlay_summary(), tr("camera.summary_none").format(t="5"))
        self.controller.set_overlay_offset_mm(2.25, -1.7)
        summary = self.controller.overlay_summary()
        for part in ("5", "+2.25", "-1.7"):
            self.assertIn(part, summary)

    def test_unreadable_presets_give_an_empty_list(self):
        from laser_studio.core.preferences import app_preferences
        app_preferences().set(CameraController.PRESETS_KEY, "pas du JSON")
        self.assertEqual(self.controller.overlay_offset_presets(), {})


@unittest.skipIf(CameraController is None, "environnement : PyQt6 ou OpenCV absent")
class PresetDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, thickness=5.0, offset=(0.0, 0.0), presets=None):
        return CameraBackgroundDialog(3.0, thickness, offset, presets or {})

    def test_list_covers_1_to_20_mm_and_shows_the_corrections(self):
        dialog = self.dialog(thickness=5.0, presets={5: (2.25, -1.7)})
        self.assertEqual(PRESET_MM, tuple(range(1, 21)))
        self.assertEqual(dialog.combo.count(), 20)
        self.assertEqual(dialog.combo.itemText(0), "1 mm")                     # sans correction : l'épaisseur seule
        self.assertIn("+2,25", dialog.combo.itemText(4))
        self.assertIn("-1,70", dialog.combo.itemText(4))
        self.assertEqual(dialog.combo.currentIndex(), 4)                       # l'épaisseur affichée est sélectionnée

    def test_choosing_a_thickness_loads_its_correction(self):
        dialog = self.dialog(thickness=3.0, presets={4: (1.0, 2.0), 5: (2.25, 1.7)})
        dialog.spin_thickness.setValue(5.0)
        self.assertEqual((dialog.spin_x.value(), dialog.spin_y.value()), (2.25, 1.7))
        dialog.spin_thickness.setValue(4.0)
        self.assertEqual((dialog.spin_x.value(), dialog.spin_y.value()), (1.0, 2.0))

    def test_changing_x_or_y_updates_the_preset_of_the_thickness(self):
        dialog = self.dialog(thickness=5.0)
        dialog.spin_x.setValue(2.25)
        dialog.spin_y.setValue(1.7)
        self.assertEqual(dialog.presets(), {5: (2.25, 1.7)})

    def test_saved_correction_without_a_preset_fills_the_preset_of_the_thickness(self):
        """Avant les préréglages, le décalage mémorisé était unique : il devient celui de l'épaisseur affichée."""
        dialog = self.dialog(thickness=5.0, offset=(2.25, 1.7))
        self.assertEqual(dialog.presets(), {5: (2.25, 1.7)})

    def test_a_value_between_millimetres_keeps_its_offset_and_touches_no_preset(self):
        dialog = self.dialog(thickness=5.0, presets={5: (2.25, 1.7)})
        dialog.spin_thickness.setValue(5.5)
        dialog.spin_x.setValue(3.0)
        self.assertEqual(dialog.presets(), {5: (2.25, 1.7)})
        self.assertEqual(dialog.current_preset(), None)
        self.assertEqual(dialog.combo.currentIndex(), -1)

    def test_picking_an_entry_of_the_list_selects_that_thickness(self):
        dialog = self.dialog(thickness=1.0, presets={8: (0.5, 0.5)})
        dialog.combo.activated.emit(7)
        self.assertEqual(dialog.spin_thickness.value(), 8.0)
        self.assertEqual((dialog.spin_x.value(), dialog.spin_y.value()), (0.5, 0.5))
        self.assertEqual(dialog.combo.currentIndex(), 7)

    def test_the_list_text_follows_the_edited_correction(self):
        dialog = self.dialog(thickness=6.0)
        dialog.spin_x.setValue(1.5)
        self.assertIn("+1,50", dialog.combo.itemText(5))
        dialog.clear_current()
        self.assertEqual(dialog.combo.itemText(5), "6 mm")

    def test_estimate_is_proportional_and_keeps_rows_already_set(self):
        dialog = self.dialog(thickness=5.0, presets={10: (9.0, 9.0)})
        dialog.spin_x.setValue(2.25)
        dialog.spin_y.setValue(1.7)
        dialog.estimate_missing()
        presets = dialog.presets()
        self.assertEqual(presets[5], (2.25, 1.7))
        self.assertEqual(presets[10], (9.0, 9.0))                         # déjà réglée : intacte
        self.assertEqual(presets[1], (0.45, 0.34))
        self.assertEqual(presets[20], (9.0, 6.8))
        self.assertEqual(len(presets), 20)

    def test_estimate_needs_a_thickness(self):
        dialog = self.dialog(thickness=0.0)
        self.assertFalse(dialog.btn_estimate.isEnabled())
        dialog.estimate_missing()
        self.assertEqual(dialog.presets(), {})

    def test_clear_resets_the_preset_and_the_offset(self):
        dialog = self.dialog(thickness=5.0, presets={5: (2.25, 1.7)})
        dialog.spin_thickness.setValue(5.0)
        dialog.clear_current()
        self.assertEqual(dialog.presets(), {})
        self.assertEqual((dialog.spin_x.value(), dialog.spin_y.value()), (0.0, 0.0))

    def test_answer_gives_thickness_offset_and_presets(self):
        dialog = self.dialog(thickness=5.0)
        dialog.spin_x.setValue(2.25)
        dialog.spin_y.setValue(1.7)
        with mock.patch.object(CameraBackgroundDialog, "exec", return_value=1):
            self.assertEqual(dialog.answer(), (5.0, 2.25, 1.7, {5: (2.25, 1.7)}))
        with mock.patch.object(CameraBackgroundDialog, "exec", return_value=0):
            self.assertIsNone(dialog.answer())


if __name__ == "__main__":
    unittest.main()
