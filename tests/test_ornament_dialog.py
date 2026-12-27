"""Page de la boule de Noël dans la fenêtre des générateurs : contrat de page (état, erreur, « Réinitialiser »),
aperçu en fond, réglages cachés, modèles en bandeau, liste de la série, anciens réglages."""
import os
import sys
import time
import unittest

import support  # noqa: F401

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:  # PyQt6 missing
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class OrnamentPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        from laser_studio.plugin_loader import tool_plugins
        tool_plugins()                                           # tool texts
        from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
        from laser_studio.models.layers import LaserLayer
        cls.layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()      # embedded fonts first: the system Rubik can be unreadable (Fedora)

    def setUp(self):
        from job_fakes import memory_preferences
        memory_preferences(self)                                 # the layer lists read the retained layer

    def make(self, saved=None):
        from laser_studio_plugins.tools.ornament.dialog import OrnamentGeneratorDialog
        dialog = OrnamentGeneratorDialog(None, self.layers, saved, (300.0, 200.0))
        self.addCleanup(dialog.deleteLater)
        return dialog

    def wait(self, dialog, timeout=20.0):
        end = time.monotonic() + timeout
        while (dialog.preview_busy() or dialog._thumbs_worker.busy()) and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()
        self.assertFalse(dialog.preview_busy())

    def test_an_error_greys_import_and_goes_to_the_footer(self):
        dialog = self.make()
        self.wait(dialog)
        self.assertTrue(dialog.page_state.ready)
        dialog.edit_name.setPlainText("A" * 41)                  # 40 characters at most
        self.wait(dialog)
        self.assertEqual((dialog.page_state.ready, dialog.page_state.level), (False, "error"))
        self.assertTrue(dialog.page_state.status)
        dialog.edit_name.setPlainText("Emma")
        self.wait(dialog)
        self.assertEqual((dialog.page_state.ready, dialog.page_state.status), (True, ""))

    def test_fields_stop_where_the_ball_allows(self):
        dialog = self.make()
        dialog.spin_d.setValue(30)
        dialog.spin_ring.setValue(20)                            # more than a quarter of the diameter: bounded
        self.assertEqual(dialog.spin_ring.value(), 7.5)
        self.wait(dialog)
        self.assertTrue(dialog.page_state.ready)

    def test_page_opens_before_the_preview_is_computed(self):
        dialog = self.make()
        self.assertIsNone(dialog._parts)
        self.assertTrue(dialog.preview_busy())
        self.wait(dialog)
        self.assertIsNotNone(dialog.preview.shapes)

    def visible(self, dialog, widget):
        while not any(f.getWidgetPosition(widget)[0] >= 0 for f in dialog._forms):
            widget = widget.parentWidget()
        form = next(f for f in dialog._forms if f.getWidgetPosition(widget)[0] >= 0)
        return form.isRowVisible(widget)

    def test_settings_without_effect_are_hidden(self):
        dialog = self.make({"motif": "Aucun", "name_mode": "Gravé"})
        self.assertFalse(self.visible(dialog, dialog.combo_support))
        self.assertFalse(self.visible(dialog, dialog.chk_bridge))
        self.assertTrue(self.visible(dialog, dialog.spin_band))
        self.assertFalse(self.visible(dialog, dialog.spin_count))
        self.assertFalse(self.visible(dialog, dialog.combo_fill_zone))
        dialog.combo_name_mode.setCurrentIndex(dialog.combo_name_mode.findData("Découpé"))
        dialog._select(dialog.combo_motif, "Flocons")
        self.assertTrue(self.visible(dialog, dialog.chk_bridge))
        self.assertFalse(self.visible(dialog, dialog.spin_band))
        self.assertTrue(self.visible(dialog, dialog.spin_count))

    def test_loose_pieces_are_bridged_or_reported(self):
        dialog = self.make({"name": "Éloïse"})
        self.wait(dialog)
        self.assertEqual((dialog._parts.bridges, dialog._parts.islands), (3, 0))
        self.assertEqual(dialog.lbl_name_warning.text(), "")
        dialog.chk_bridge.setChecked(False)
        self.wait(dialog)
        self.assertEqual(dialog._parts.islands, 3)
        self.assertTrue(dialog.lbl_name_warning.text())
        self.assertTrue(self.visible(dialog, dialog.lbl_name_warning))
        self.assertTrue(dialog.page_state.ready)                 # a warning does not block the import

    def test_a_model_click_applies_it_and_stays_selected(self):
        from laser_studio_plugins.tools.ornament import presets
        dialog = self.make()
        row = [p.key for p in presets.PRESETS].index("knit_band")
        item = dialog.list_presets.item(row)
        dialog.list_presets.itemClicked.emit(item)
        self.assertEqual((dialog.combo_fill.currentData(), dialog.combo_hanger.currentData()), ("Tricot", "Capuchon"))
        self.assertTrue(item.isSelected())
        dialog.spin_fill_pitch.setValue(9.0)                     # edited: it is no longer the model
        self.assertFalse(item.isSelected())
        self.wait(dialog)
        self.assertFalse(dialog.list_presets.item(0).icon().isNull())   # thumbnails made in the background

    def test_series_lists_each_name_with_its_state(self):
        dialog = self.make({"name": "Emma\nChloé\nMarie-Charlotte Dupont-Lefebvre"})
        self.wait(dialog)
        table = dialog.table_names
        self.assertTrue(self.visible(dialog, table))
        self.assertEqual(table.rowCount(), 3)
        states = [table.item(row, 1).text() for row in range(3)]
        self.assertEqual(states[0], "✓")
        self.assertTrue(states[1].startswith("✓ "))             # a tab for the accent
        self.assertTrue(states[2].startswith("⚠"))              # letters too small
        self.assertIn("3", dialog.page_state.import_text)
        table.selectRow(2)
        self.wait(dialog)
        self.assertEqual(dialog._parts.geometry.params.name, "Marie-Charlotte Dupont-Lefebvre")
        self.assertIn("Marie-Charlotte Dupont-Lefebvre", dialog.pane.size_label.text())

    def test_old_settings_still_load(self):
        old = {"name": "Léonie\nHugo", "name_size": 20.0, "font": "DejaVu Sans", "diameter": 100.0,
               "support": "Bandeau", "motif": "Étoiles", "flake_style": "4 branches"}       # before settings_version
        dialog = self.make(old)
        settings = dialog.settings()
        self.assertEqual(settings["settings_version"], 2)
        self.assertTrue(settings["bridge"])                      # new box: ticked by default
        self.assertEqual((settings["support"], settings["flake_style"], settings["diameter"]),
                         ("Bandeau", "4 branches", 100.0))
        self.assertNotEqual(settings["name_size"], 20.0)         # converted to capital height
        again = self.make(settings).settings()
        self.assertEqual(again, settings)
        self.make({"motif": "Inconnu", "hanger": 3, "bridge": False})      # damaged values: no error

    def test_defaults_are_those_of_a_new_bauble_and_reset_brings_them_back(self):
        from laser_studio_plugins.tools.ornament.dialog import DEFAULTS
        fresh = self.make().settings()
        self.assertEqual({key: fresh[key] for key in DEFAULTS}, DEFAULTS)
        dialog = self.make({"name": "Lou\nMax", "diameter": 120.0, "motif": "Sapins", "hanger": "Capuchon",
                            "fill": "Rayures", "name_mode": "Gravé", "name_size": 18.0, "bold": False})
        dialog.reset_settings()
        settings = dialog.settings()
        self.assertEqual({key: settings[key] for key in DEFAULTS}, DEFAULTS)
        self.assertEqual((settings["name"], settings["bold"]), ("Lou\nMax", False))     # first names and font remain


if __name__ == "__main__":
    unittest.main()
