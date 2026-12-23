"""Liste des porte-clés (tableau) : lignes et exemplaires, reprise des anciennes préférences, « Coller une liste »,
import CSV, ligne choisie, préférences enregistrées."""
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6 import sip
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QApplication

    from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
    from laser_studio.models.layers import LaserLayer
    from laser_studio_plugins.tools.keychain import PLUGIN
    from laser_studio_plugins.tools.keychain import dialog as keychain_dialog
    from laser_studio_plugins.tools.keychain.rows import MAX_COPIES, KeychainRows, rows_from_settings
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class KeychainRowsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_old_settings_become_rows(self):
        # Préférences d'avant la liste : un prénom par ligne dans « text », une seule image dans « image_path »
        old = {"text": "Emma\n\n  Léo \nNoah", "image_path": "/images/chat.png"}
        self.assertEqual(rows_from_settings(old, "text"), [["Emma", 1], ["Léo", 1], ["Noah", 1]])
        self.assertEqual(rows_from_settings(old, "image"), [["/images/chat.png", 1]])
        self.assertEqual(rows_from_settings({"text": ""}, "image"), [])

    def test_saved_rows_win_and_bad_ones_are_dropped(self):
        saved = {"text": "Ancien", "names": [["Emma", 3], ["", 2], ["Léo", "x"], "abîmé", ["Noah", 999]]}
        self.assertEqual(rows_from_settings(saved, "text"), [["Emma", 3], ["Léo", 1], ["Noah", MAX_COPIES]])

    def test_rows_copies_and_total(self):
        rows = KeychainRows("text", [["Emma", 2]])
        rows.add(["Léo", ""], 3)
        self.assertEqual(rows.total(), 5)                          # la ligne vide ne compte pas
        self.assertEqual(rows.entries(), [("Emma", 2), ("Léo", 3)])
        rows.set_copies(0, 0)
        self.assertEqual(rows.entries()[0], ("Emma", 1))           # au moins un exemplaire
        rows.remove([1, 2])
        self.assertEqual(rows.rows(), [["Emma", 1]])

    def test_image_rows_show_the_file_name_and_are_not_typed(self):
        rows = KeychainRows("image", [["/images/chat.png", 1]])
        name = rows.index(0, 0)
        self.assertEqual(rows.data(name), "chat.png")
        self.assertEqual(rows.data(name, Qt.ItemDataRole.ToolTipRole), "/images/chat.png")
        self.assertFalse(rows.flags(name) & Qt.ItemFlag.ItemIsEditable)
        self.assertTrue(rows.flags(rows.index(0, 1)) & Qt.ItemFlag.ItemIsEditable)
        self.assertTrue(KeychainRows("text", [["Emma", 1]]).flags(name) & Qt.ItemFlag.ItemIsEditable)


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class KeychainListDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio import plugin_loader
        plugin_loader.tool_plugins()

    def open(self, **saved):
        layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        dialog = PLUGIN.dialog(None, layers, saved, (0.0, 0.0))
        self.addCleanup(lambda: sip.isdeleted(dialog) or dialog.deleteLater())
        dialog._worker.cancel()                                    # pas d'aperçu : ces tests lisent la liste
        return dialog

    def names(self, dialog):
        return [value for value, _copies in dialog.rows.rows()]

    def test_old_batch_is_kept_in_the_table(self):
        dialog = self.open(text="Emma\nLéo\nMarie-Christine")
        self.assertEqual(self.names(dialog), ["Emma", "Léo", "Marie-Christine"])
        self.assertEqual(dialog.table.model().rowCount(), 3)

    def test_paste_a_list_adds_one_row_per_name(self):
        dialog = self.open(text="Emma")
        QApplication.clipboard().setText("Léo\n\nNoah\n")
        dialog.btn_paste.click()
        self.assertEqual(self.names(dialog), ["Emma", "Léo", "Noah"])
        self.assertEqual(dialog.table.currentIndex().row(), 1)    # les lignes ajoutées sont montrées

    def test_csv_import_fills_the_table(self):
        dialog = self.open(text="Emma")
        with mock.patch.object(keychain_dialog, "import_names", return_value=["Jade", "Louis"]):
            dialog.btn_csv.click()
        self.assertEqual(self.names(dialog), ["Emma", "Jade", "Louis"])
        with mock.patch.object(keychain_dialog, "import_names", return_value=None):   # annulé
            dialog.btn_csv.click()
        self.assertEqual(len(self.names(dialog)), 3)

    def test_add_and_remove_rows(self):
        dialog = self.open(text="Emma\nLéo")
        dialog.btn_add.click()                                     # une ligne à remplir, tout de suite en saisie
        self.assertEqual(self.names(dialog), ["Emma", "Léo", ""])
        self.assertEqual(dialog.rows.total(), 2)
        dialog.table.selectRow(0)
        dialog.btn_remove.click()
        self.assertEqual(self.names(dialog), ["Léo", ""])

    def test_add_images_one_row_each(self):
        dialog = self.open(source="image")
        files = (["/images/a.png", "/images/b.png"], "")
        with mock.patch.object(keychain_dialog.QFileDialog, "getOpenFileNames", return_value=files):
            dialog.btn_add.click()
        self.assertEqual(self.names(dialog), ["/images/a.png", "/images/b.png"])
        self.assertTrue(dialog.btn_paste.isHidden())               # coller des prénoms : mode prénom seulement

    def test_selected_row_is_the_one_computed(self):
        dialog = self.open(text="Emma\nLéo")
        self.assertEqual(dialog.params().text, "Emma")
        dialog.table.selectRow(1)
        self.assertEqual(dialog.params().text, "Léo")

    def test_each_source_keeps_its_list(self):
        dialog = self.open(text="Emma\nLéo", image_path="/images/chat.png")
        dialog.combo_source.setCurrentIndex(dialog.combo_source.findData("image"))
        self.assertEqual(self.names(dialog), ["/images/chat.png"])
        dialog.combo_source.setCurrentIndex(dialog.combo_source.findData("text"))
        self.assertEqual(self.names(dialog), ["Emma", "Léo"])

    def test_settings_keep_the_list_and_the_old_keys(self):
        dialog = self.open(text="Emma\nLéo", image_path="/images/chat.png")
        dialog.rows.set_copies(1, 4)
        saved = dialog.settings()
        self.assertEqual(saved["names"], [["Emma", 1], ["Léo", 4]])
        self.assertEqual(saved["images"], [["/images/chat.png", 1]])
        self.assertEqual((saved["text"], saved["image_path"]), ("Emma\nLéo", "/images/chat.png"))
        again = self.open(**saved)
        self.assertEqual(again.rows.rows(), [["Emma", 1], ["Léo", 4]])



@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class KeychainSheetPlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        from laser_studio_plugins.tools.keychain import build as kb
        from laser_studio_plugins.tools.keychain import generator as kg
        self.kb, self.kg = kb, kg
        kb.clear_cache()
        self.addCleanup(kb.clear_cache)
        self.params, self.font = kg.KeychainParams(text=""), ("Sans Serif", True, False)

    def test_names_are_never_upside_down(self):
        from laser_studio_plugins.tools.keychain import sheet as ks
        with mock.patch.object(ks.ng, "nest", wraps=ks.ng.nest) as nest:
            self.kb.plan_sheet(self.params, self.font, [("Emma", 3), ("Léo", 3)], 120, 200, 2.0)
        self.assertEqual(tuple(nest.call_args.kwargs["angles"]), (0.0, 90.0))      # ni 180° ni 270°

    def test_only_the_changed_name_is_computed_again(self):
        with mock.patch.object(self.kg, "build_keychain", wraps=self.kg.build_keychain) as build:
            self.kb.sheet_entries(self.params, self.font, [("Emma", 1), ("Léo", 2), ("Noah", 1)])
            self.assertEqual(build.call_count, 3)
            entries = self.kb.sheet_entries(self.params, self.font, [("Emma", 1), ("Jade", 2), ("Noah", 1)])
            self.assertEqual(build.call_count, 4)                                   # Jade seulement
            self.assertEqual([e.label for e in entries], ["Emma", "Jade", "Noah"])
            self.params.margin_mm = 4.0                                             # réglage commun changé : tout
            self.kb.sheet_entries(self.params, self.font, [("Emma", 1)])
            self.assertEqual(build.call_count, 5)

    def test_cache_is_bounded_and_emptied_when_the_window_closes(self):
        with mock.patch.object(self.kb, "_NAME_CACHE_MAX", 2):
            self.kb.sheet_entries(self.params, self.font, [("A", 1), ("B", 1), ("C", 1)])
            self.assertEqual(len(self.kb._NAME_CACHE), 2)
        dialog = PLUGIN.dialog(None, [], {"text": "Emma"}, (0.0, 0.0))
        self.addCleanup(lambda: sip.isdeleted(dialog) or dialog.deleteLater())
        dialog._worker.cancel()
        dialog.show()
        dialog.hide()
        self.assertEqual(len(self.kb._NAME_CACHE), 0)


if __name__ == "__main__":
    unittest.main()
