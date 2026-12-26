"""Page de la guirlande : contrat de page (valeurs par défaut, « Réinitialiser », erreur), rubriques et réglages
cachés selon le type et le socle, bornes justes des champs, « Italique » grisé, anciens réglages toujours chargés,
alertes avec leur correction (plus grand que le plateau, lettres sans trou), et pose : imbrication proposée quand
l'ensemble dépasse la feuille."""
import os
import sys
import time
import unittest
from contextlib import nullcontext
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:  # PyQt6 manquant
    QApplication = None


def _qt_setup(cls):
    cls.app = QApplication.instance() or QApplication([])
    from laser_studio.ui.fonts import load_bundled_fonts
    load_bundled_fonts()
    from laser_studio.plugin_loader import tool_plugins
    tool_plugins()                                           # textes des outils
    from laser_studio.i18n import language
    language._current_lang = "fr"  # les tests lisent les textes français, quelle que soit la langue du poste


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class GarlandPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _qt_setup(cls)
        from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
        from laser_studio.models.layers import LaserLayer
        cls.layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    def setUp(self):
        from job_fakes import memory_preferences
        memory_preferences(self)

    def make(self, saved=None, bed=None):
        from laser_studio_plugins.tools.garland.dialog import GarlandGeneratorDialog
        dialog = GarlandGeneratorDialog(None, self.layers, saved, bed)
        self.addCleanup(dialog.deleteLater)
        self.wait(dialog)
        return dialog

    def wait(self, dialog, timeout=20.0):
        end = time.monotonic() + timeout
        while dialog.preview_busy() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()
        self.assertFalse(dialog.preview_busy())

    def test_defaults_are_those_of_a_new_page(self):
        from laser_studio_plugins.tools.garland.dialog import DEFAULT_SETTINGS
        settings = self.make().settings()
        self.assertEqual({key: settings[key] for key in DEFAULT_SETTINGS}, DEFAULT_SETTINGS)

    def test_reset_restores_defaults_and_keeps_the_text(self):
        from laser_studio_plugins.tools.garland.dialog import DEFAULT_SETTINGS
        dialog = self.make({"text": "Léa", "text_height_mm": 80.0, "holes": 0, "mode": "stand", "socle": "base",
                            "decor": "stars"})
        dialog.reset_settings()
        self.wait(dialog)
        settings = dialog.settings()
        self.assertEqual(settings["text"], "Léa")
        for key in ("text_height_mm", "holes", "hole_style", "mode", "socle", "decor"):
            self.assertEqual(settings[key], DEFAULT_SETTINGS[key], key)

    def test_an_error_greys_import_and_goes_to_the_footer(self):
        dialog = self.make()
        self.assertTrue(dialog.page_state.ready)
        self.assertEqual(dialog.page_state.import_text, "Importer 10 pièces")
        dialog.edit_text.setPlainText("")
        self.wait(dialog)
        self.assertEqual((dialog.page_state.ready, dialog.page_state.level), (False, "error"))
        self.assertTrue(dialog.page_state.status)

    def test_sections_follow_the_type_and_the_socle(self):
        dialog = self.make()
        self.assertTrue(dialog._sections["hook"].isVisibleTo(dialog))
        self.assertFalse(dialog._sections["stand"].isVisibleTo(dialog))
        dialog.combo_mode.setCurrentIndex(dialog.combo_mode.findData("stand"))
        self.assertFalse(dialog._sections["hook"].isVisibleTo(dialog))
        self.assertTrue(dialog._sections["stand"].isVisibleTo(dialog))
        dialog.combo_socle.setCurrentIndex(dialog.combo_socle.findData("notch"))
        self.assertFalse(dialog.combo_joined.isEnabled())                # encoche : une lettre = une pièce
        self.assertFalse(dialog.combo_joined.currentData())
        dialog.combo_socle.setCurrentIndex(dialog.combo_socle.findData("none"))
        self.assertFalse(dialog.spin_thickness.isVisibleTo(dialog))
        self.assertTrue(dialog.combo_joined.isEnabled())

    def test_no_hole_hides_the_hole_settings_and_keeps_the_last_style(self):
        dialog = self.make({"holes": 0, "hole_style": "inside"})
        self.assertEqual(dialog.combo_hook.currentData(), "none")
        self.assertFalse(dialog.spin_hole_d.isVisibleTo(dialog))
        settings = dialog.settings()
        self.assertEqual((settings["holes"], settings["hole_style"]), (0, "inside"))
        dialog.combo_hook.setCurrentIndex(dialog.combo_hook.findData("ears"))
        self.assertTrue(dialog.spin_hole_d.isVisibleTo(dialog))
        self.assertEqual(dialog.params().holes, 2)

    def test_collapsed_sections_are_remembered_and_summarised(self):
        dialog = self.make()
        letters = dialog._sections["letters"]
        self.assertFalse(letters.is_expanded())
        self.assertIn("4 mm", letters.header.text())                     # résumé : écart entre les lettres
        letters.set_expanded(True)
        self.assertTrue(dialog.settings()["sections"]["letters"])
        self.assertTrue(self.make({"sections": {"letters": True}})._sections["letters"].is_expanded())

    def test_old_settings_still_load_within_the_new_limits(self):
        # Réglages enregistrés avant : écart 0 en guirlande, semis ajouré à 0,5 mm.
        dialog = self.make({"letter_gap_mm": 0.0, "decor": "dots", "decor_layout": "pattern", "decor_mode": "cut",
                            "decor_gap_mm": 0.5, "italic": True, "font": "Dancing Script"})
        self.assertEqual(dialog.spin_letter_gap.value(), 1.0)
        self.assertEqual(dialog.spin_decor_gap.value(), 1.6)
        self.assertTrue(dialog.page_state.ready, dialog.page_state.status)

    def test_unknown_saved_choice_keeps_the_default(self):
        self.assertEqual(self.make({"socle": "inconnu"}).combo_socle.currentData(), "cross")

    def test_letter_gap_minimum_follows_the_type(self):
        dialog = self.make()
        self.assertEqual(dialog.spin_letter_gap.minimum(), 1.0)
        dialog.combo_mode.setCurrentIndex(dialog.combo_mode.findData("stand"))
        self.assertEqual(dialog.spin_letter_gap.minimum(), 0.0)          # prénom : lettres jointives permises

    def test_decor_gap_minimum_follows_engrave_or_cut(self):
        dialog = self.make({"decor": "dots", "decor_layout": "pattern"})
        dialog.combo_decor_mode.setCurrentIndex(dialog.combo_decor_mode.findData("engrave"))
        self.assertEqual(dialog.spin_decor_gap.minimum(), 0.5)
        dialog.combo_decor_mode.setCurrentIndex(dialog.combo_decor_mode.findData("cut"))
        self.assertEqual(dialog.spin_decor_gap.minimum(), 1.6)

    def test_font_settings_reload_as_saved(self):
        dialog = self.make({"italic": True, "font": "Dancing Script", "bold": False})
        self.assertEqual({k: dialog.settings()[k] for k in ("italic", "bold")}, {"italic": True, "bold": False})
        if dialog.font_row.combo.currentFont().family() == "Dancing Script":
            self.assertFalse(dialog.font_options()[2])                   # pas de faux italique (FontRow)

    # -- lot 4 : plateau

    def test_too_wide_for_the_bed_warns_and_proposes_to_split(self):
        dialog = self.make({"text": "Joyeux Noël"}, bed=(400.0, 400.0))
        self.assertTrue(dialog.page_state.ready)                         # l'import reste permis
        self.assertEqual(dialog.page_state.status, "Plus grand que le plateau")
        self.assertIn("plus grand que le plateau", dialog.pane.size_label.text())
        self.assertTrue(dialog.alert_text.isVisibleTo(dialog))
        self.assertIsNotNone(dialog.preview.bed)                         # le plateau en pointillé dans l'aperçu
        self.assertEqual(dialog.alert_text.button.text(), "Couper après « Joyeux »")
        dialog.alert_text.button.click()
        self.assertEqual(dialog.edit_text.toPlainText(), "Joyeux\nNoël")
        self.wait(dialog)
        self.assertEqual(dialog.page_state.status, "")
        self.assertIn("tient sur le plateau (400 × 400 mm)", dialog.pane.size_label.text())
        self.assertFalse(dialog.alert_text.isVisibleTo(dialog))
        self.assertIsNone(dialog.preview.bed)

    def test_letters_without_hole_propose_ears(self):
        dialog = self.make({"text_height_mm": 20.0, "hole_style": "inside", "text": "uu"})
        self.assertTrue(dialog.alert_hook.isVisibleTo(dialog))
        dialog.alert_hook.button.click()
        self.assertEqual(dialog.combo_hook.currentData(), "ears")
        self.wait(dialog)
        self.assertFalse(dialog.alert_hook.isVisibleTo(dialog))

    def test_name_to_stand_shows_its_bridge(self):
        dialog = self.make({"mode": "stand", "text": "Jean-Baptiste"})
        self.assertFalse(dialog.preview.shapes["bridges"].isEmpty())     # le tiret relié, en vert
        self.assertIn("Pont ajouté", dialog.pane.legend.text())


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class GarlandBuildTests(unittest.TestCase):
    """Pose : la notification dit la taille et les avertissements ; plus grand que la feuille, les pièces sont
    sélectionnées et l'imbrication proposée (sans fenêtre à fermer)."""

    @classmethod
    def setUpClass(cls):
        _qt_setup(cls)

    def place(self, text, sheet):
        from laser_studio_plugins.tools.garland import build
        from laser_studio_plugins.tools.garland import layout as gl
        notes, selected = [], []
        ctx = SimpleNamespace(
            busy=nullcontext, sheet_default=lambda: sheet, select=selected.extend,
            import_objects=lambda objects: list(objects),
            dialogs=SimpleNamespace(notify=notes.append, warning=lambda *a: notes.append(("warning",) + a)))
        choice = SimpleNamespace(params=gl.GarlandParams(text=text), font=("Rubik", True, False), cut_layer="c",
                                 engrave_layer="g", settings={})
        build.build(ctx, choice)
        return notes, selected

    def test_larger_than_the_sheet_selects_and_proposes_nesting(self):
        notes, selected = self.place("Joyeux Noël", (300.0, 200.0))
        self.assertEqual(len(notes), 1)
        self.assertIn("Imbrication auto", notes[0])
        self.assertEqual(len(selected), 10)

    def test_invalid_settings_warn_and_place_nothing(self):
        notes, selected = self.place("   ", (300.0, 200.0))            # texte vide : code d'erreur empty_text
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0][0], "warning")
        self.assertNotIn("(empty_text)", notes[0][2])                    # un vrai texte, pas le code
        self.assertEqual(selected, [])

    def test_fitting_set_is_only_notified(self):
        notes, selected = self.place("Léa", (300.0, 200.0))
        self.assertEqual(len(notes), 1)
        self.assertNotIn("Imbrication auto", notes[0])
        self.assertEqual(selected, [])


if __name__ == "__main__":
    unittest.main()
