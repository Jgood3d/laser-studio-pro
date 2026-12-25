"""Page du générateur de boîte (vraie fenêtre Qt, hors écran) : réglages, préréglages, réglages du couvercle choisi,
erreur sous le champ, calcul en fond, décors modifiables sur place, mémoire en JSON, pose d'un objet par pièce."""
import json
import os
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:  # PyQt6 manquant
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class BoxPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.plugin_loader import tool_plugins
        tool_plugins()                                           # textes des outils
        from laser_studio.i18n import set_language
        set_language("fr")
        from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
        from laser_studio.models.layers import LaserLayer
        cls.layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

    def setUp(self):
        from job_fakes import memory_preferences
        memory_preferences(self)                                 # les listes de calques lisent le calque retenu
        folder = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(folder, ignore_errors=True))
        self.preset_file = os.path.join(folder, "box_presets.json")

    def make(self, saved=None, bed=(400.0, 400.0)):
        from laser_studio_plugins.tools.box.dialog import BoxGeneratorDialog
        dialog = BoxGeneratorDialog(None, self.layers, bed[0], bed[1], saved)
        dialog._preset_file = self.preset_file
        dialog._fill_presets()
        self.addCleanup(dialog.deleteLater)
        self.wait(dialog)
        return dialog

    def wait(self, dialog, run=False):
        """Laisse finir le calcul en fond (au plus 10 s)."""
        if run:
            dialog._worker.run_now()
        end = time.monotonic() + 10
        while dialog.preview_busy() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()

    # -- réglages ---------------------------------------------------------------------------------------------
    def test_defaults_are_those_of_a_new_box_and_reset_brings_them_back(self):
        from laser_studio_plugins.tools.box.dialog import DEFAULTS
        fresh = self.make().settings()
        self.assertEqual({key: fresh[key] for key in DEFAULTS}, DEFAULTS)
        dialog = self.make({"width": 150.0, "lid_type": "pinned", "feet": True, "material": "walnut",
                            "decors": [{"face": "front", "text": "Léa"}]})
        dialog.reset_settings()
        self.wait(dialog)
        settings = dialog.settings()
        self.assertEqual({key: settings[key] for key in DEFAULTS}, DEFAULTS)
        self.assertEqual((settings["material"], settings["decors"][0]["text"]), ("walnut", "Léa"))   # restent

    def test_settings_with_decors_survive_json_and_a_new_page(self):
        dialog = self.make()
        dialog.spin_x.setValue(123.0)
        dialog.add_decor("text")
        dialog._decor_rows[0][1].textEdited.emit("Bijoux")    # texte tapé sur place, sans « Ajouter »
        dialog.combo_lid.setCurrentIndex(dialog.combo_lid.findData("sliding"))
        saved = json.loads(json.dumps(dialog.settings()))      # comme les préférences de l'application
        again = self.make(saved)
        self.assertEqual(again.spin_x.value(), 123.0)
        self.assertEqual(again.params().lid_type, "sliding")
        self.assertEqual([(d.face, d.text) for d in again.decors()], [("front", "Bijoux")])

    def test_legacy_and_damaged_settings_still_load(self):
        self.assertFalse(self.make({"width": 90.0, "lid": False}).params().lid)          # avant les couvercles
        self.assertEqual(self.make({"width": 90.0}).params().lid_type, "finger")
        dialog = self.make({"width": "abc", "dividers_x": 2.0, "feet": "oui", "lid_type": "zzz",
                            "ratios_x": [1, "x", 2], "decors": [{"face": "dessous"}, 3, {"face": "top"}],
                            "folded_sections": "box"})
        self.assertEqual(dialog.spin_x.value(), 100.0)
        self.assertEqual(dialog.spin_div_x.value(), 2)
        self.assertEqual(dialog.params().lid_type, "finger")
        self.assertEqual([d.face for d in dialog.decors()], ["top"])
        json.dumps(dialog.settings())

    # -- préréglages -------------------------------------------------------------------------------------------
    def test_choosing_a_preset_applies_it_and_keeps_the_material_settings(self):
        dialog = self.make()
        self.assertEqual(dialog.combo_preset.currentIndex(), -1)       # rien d'affiché qui ne soit appliqué
        dialog.spin_kerf.setValue(0.15)
        dialog.chk_feet.setChecked(True)
        index = dialog.preset_index(("builtin", "jewelry"))
        dialog.combo_preset.setCurrentIndex(index)
        dialog.combo_preset.activated.emit(index)
        self.wait(dialog)
        params = dialog.params()
        self.assertEqual((params.width, params.lid_type, params.magnets), (120.0, "pinned", True))
        self.assertEqual(params.kerf, 0.15)                            # réglé pour la matière : gardé
        self.assertFalse(params.feet)                                  # le reste vient du préréglage

    def test_save_asks_before_replacing_and_only_user_presets_are_deleted(self):
        dialog = self.make()
        self.assertTrue(dialog.save_preset("Cartes"))
        dialog.spin_x.setValue(140.0)
        self.assertFalse(dialog.save_preset("Cartes", confirm=lambda name: False))
        from laser_studio_plugins.tools.box import presets
        self.assertEqual(presets.load_user(self.preset_file)["Cartes"]["width"], 100.0)
        self.assertTrue(dialog.save_preset("Cartes", confirm=lambda name: True))
        self.assertEqual(presets.load_user(self.preset_file)["Cartes"]["width"], 140.0)
        dialog._refresh_preset_menu()
        self.assertTrue(dialog.act_delete_preset.isEnabled())
        dialog.combo_preset.setCurrentIndex(dialog.preset_index(("builtin", "tea")))
        dialog._refresh_preset_menu()
        self.assertFalse(dialog.act_delete_preset.isEnabled())

    # -- page ---------------------------------------------------------------------------------------------------
    def test_only_the_settings_of_the_chosen_lid_are_shown(self):
        dialog = self.make()
        dialog.resize(1013, 600)
        dialog.show()
        self.addCleanup(dialog.hide)
        pinned = (dialog.spin_hinge_count, dialog.spin_pin, dialog.chk_through)
        for kind, hinge, pin, handle, magnets in (("finger", False, False, False, False),
                                                  ("hinged", True, False, True, True),
                                                  ("pinned", False, True, True, True),
                                                  ("lip", False, False, True, False)):
            dialog.combo_lid.setCurrentIndex(dialog.combo_lid.findData(kind))
            self.app.processEvents()
            self.assertEqual(dialog.spin_hinge.isVisible(), hinge, kind)
            self.assertEqual([w.isVisible() for w in pinned], [pin] * 3, kind)
            self.assertEqual(dialog.chk_handle.isVisible(), handle, kind)
            self.assertEqual(dialog.chk_magnets.isVisible(), magnets, kind)
            self.assertTrue(dialog.spin_hinge.isEnabled())               # masqués, jamais grisés

    def test_an_error_goes_under_its_field_with_a_one_click_fix(self):
        dialog = self.make()
        dialog.spin_thickness.setValue(6.0)
        dialog.spin_x.setValue(15.0)
        self.wait(dialog, run=True)
        self.assertEqual((dialog.page_state.ready, dialog.page_state.level), (False, "error"))
        self.assertTrue(dialog.spin_x.property("error"))
        self.assertTrue(dialog.error_box.isVisibleTo(dialog))
        self.assertIn(dialog.spin_x.textFromValue(18.0), dialog.btn_fix.text())    # format du champ (« , » ou « . »)
        dialog.btn_fix.click()
        self.wait(dialog)
        self.assertEqual(dialog.spin_x.value(), 18.0)
        self.assertTrue(dialog.page_state.ready)
        self.assertFalse(dialog.spin_x.property("error"))
        self.assertFalse(dialog.error_box.isVisibleTo(dialog))

    def test_status_line_numbers_use_the_language_and_too_big_stays_importable(self):
        dialog = self.make(bed=(200.0, 200.0))
        self.assertIn("100,0 × 70,0 × 50,0", dialog.pane.size_label.text())
        self.assertEqual(dialog.page_state.import_text, "Importer 6 pièces")
        self.assertTrue(dialog.page_state.ready)                       # la planche dépasse : import permis
        self.assertIn("Imbrication auto", dialog.lbl_warning.text())

    def test_3d_is_computed_only_when_its_tab_is_shown(self):
        from laser_studio_plugins.tools.box import model_3d
        calls = []
        original = model_3d.build_faces
        model_3d.build_faces = lambda *a, **k: calls.append(1) or original(*a, **k)
        self.addCleanup(setattr, model_3d, "build_faces", original)
        dialog = self.make({"lid_type": "pinned"})
        dialog.spin_x.setValue(130.0)
        self.wait(dialog, run=True)
        self.assertEqual(calls, [])
        dialog.tabs_preview.setCurrentIndex(1)
        self.wait(dialog)
        self.assertEqual(len(calls), 3)                                # étendue (fermée, ouverte) puis la vue
        self.assertTrue(dialog.view3d.faces)
        dialog.slider_open.setValue(60)
        self.wait(dialog)
        self.assertEqual(len(calls), 4)                                # étendue gardée pour la même boîte

    def test_folded_sections_show_a_summary_and_are_remembered(self):
        dialog = self.make({"dividers_x": 2})
        dialog.sections["dividers"].set_expanded(False)
        self.assertIn("2 cloison(s)", dialog.sections["dividers"].header.text())
        self.assertIn("dividers", dialog.settings()["folded_sections"])
        self.assertFalse(self.make(dialog.settings()).sections["dividers"].is_expanded())

    # -- décors -------------------------------------------------------------------------------------------------
    def test_a_face_clicked_in_the_preview_moves_the_chosen_decor(self):
        dialog = self.make()
        dialog.add_decor("text")
        dialog._decor_rows[0][1].textEdited.emit("Léa")
        dialog.preview.face_clicked.emit("top")
        self.assertEqual(dialog.decors()[0].face, "top")
        dialog.preview.decor_moved.emit(0, 4.0, -2.5)
        self.assertEqual((dialog.decors()[0].dx, dialog.decors()[0].dy), (4.0, -2.5))
        self.assertEqual((dialog.spin_decor_dx.value(), dialog.spin_decor_dy.value()), (4.0, -2.5))
        dialog.remove_decor(0)
        self.assertEqual(dialog.decors(), [])

    def test_a_decor_on_a_missing_face_is_signalled(self):
        dialog = self.make({"lid_type": "none", "decors": [{"face": "top", "text": "Bijoux"}]})
        self.assertIn("Dessus", dialog.lbl_warning.text())

    # -- import -------------------------------------------------------------------------------------------------
    def test_import_places_one_object_per_piece_and_notifies(self):
        from laser_studio_plugins.tools.box import PLUGIN, build
        from job_fakes import FakeDialogs
        dialog = self.make({"dividers_x": 1, "lid_type": "hinged", "decors": [{"face": "top", "text": "A"}]},
                           bed=(200.0, 200.0))
        choice = PLUGIN.choice(dialog)
        self.assertIsNotNone(choice.result)                            # l'aperçu à jour est repris
        placed, selected = [], []
        ctx = SimpleNamespace(bed_w=200.0, bed_h=200.0, dialogs=FakeDialogs(), select=selected.extend,
                              import_objects=lambda objects: placed.extend(objects) or objects)
        build.build(ctx, choice)
        cut = [o for o in placed if o.layer_id == choice.cut_layer]
        self.assertEqual(len(cut), len(choice.result.panels))          # trous et fentes avec leur pièce
        self.assertEqual(ctx.dialogs.kinds(), ["notify"])
        self.assertTrue(selected)                                      # planche trop grande : prête à imbriquer
        self.assertIn("Imbrication auto", ctx.dialogs.calls[0][2])


if __name__ == "__main__":
    unittest.main()
