"""Fenêtre du porte-clés : aperçu calculé en arrière-plan, ouverture sans attente, « Importer » qui reprend
l'aperçu, fermeture pendant un calcul sans erreur."""
import os
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6 import sip
    from PyQt6.QtWidgets import QApplication

    from laser_studio.i18n import tr
    from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
    from laser_studio.models.layers import LaserLayer
    from laser_studio_plugins.tools.keychain import PLUGIN
    from laser_studio_plugins.tools.keychain import generator as kg
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class KeychainDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.threads = []
        original = kg.build_keychain

        def build(*args, **kw):
            self.threads.append(threading.get_ident())
            return original(*args, **kw)
        kg.build_keychain = build
        self.addCleanup(setattr, kg, "build_keychain", original)
        self.layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]

    def open(self, **saved):
        dialog = PLUGIN.dialog(None, self.layers, {"text": "Emma", **saved}, (0.0, 0.0))
        self.addCleanup(lambda: sip.isdeleted(dialog) or dialog.deleteLater())
        return dialog

    def wait(self, dialog, timeout=10.0):
        end = time.monotonic() + timeout
        while dialog.preview_busy() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()
        self.assertFalse(dialog.preview_busy())

    def test_window_opens_before_the_preview_is_computed(self):
        dialog = self.open()
        self.assertIsNone(dialog.preview.result)              # rien calculé dans le constructeur
        self.assertTrue(dialog.preview_busy())
        self.wait(dialog)
        self.assertIsNotNone(dialog.preview.result)
        self.assertTrue(self.threads)
        self.assertNotIn(threading.get_ident(), self.threads)  # calculé hors du fil de l'interface

    def test_import_reuses_the_preview(self):
        dialog = self.open()
        self.wait(dialog)
        shown = dialog.preview.result
        count = len(self.threads)
        choice = PLUGIN.choice(dialog)
        self.assertIs(choice.result, shown)
        self.assertEqual(len(self.threads), count, "« Importer » ne recalcule pas")
        dialog.spin_copies.setValue(3)                         # planche : le modèle affiché, repris lui aussi
        self.assertIs(PLUGIN.choice(dialog).sheet_entries[0].result, shown)
        self.assertEqual(len(self.threads), count)

    def test_changed_settings_are_not_taken_from_an_old_preview(self):
        dialog = self.open()
        self.wait(dialog)
        dialog.edit_text.setPlainText("Léo")                  # aperçu pas encore recalculé
        self.assertIsNone(PLUGIN.choice(dialog).result)
        self.wait(dialog)
        self.assertIsNotNone(PLUGIN.choice(dialog).result)

    def test_error_disables_ok_and_keeps_no_result(self):
        dialog = self.open(text_height_mm=14.0)
        self.wait(dialog)
        dialog.spin_hole_d.setValue(dialog.spin_ring_d.value())    # trou trop grand pour l'anneau
        self.wait(dialog)
        self.assertIsNone(dialog.preview.result)
        self.assertTrue(dialog.preview.message)
        self.assertIsNone(PLUGIN.choice(dialog).result)

    def test_batch_shows_no_preview_and_drops_the_running_one(self):
        dialog = self.open()
        dialog.edit_text.setPlainText("Emma\nLéo")
        dialog._worker.run_now()
        self.wait(dialog)
        self.assertIsNone(dialog.preview.result)
        self.assertTrue(dialog.preview.message)

    def test_closing_the_window_frees_the_kept_images(self):
        from laser_studio_plugins.tools.keychain import image as ki
        dialog = self.open()
        dialog.show()
        ki._MASK_CACHE[("photo",)] = {"image": object()}
        self.wait(dialog)
        dialog.hide()                                          # fenêtre des générateurs fermée
        self.assertEqual(len(ki._MASK_CACHE), 0)

    def test_one_label_for_joining_detached_parts(self):
        dialog = self.open()
        self.assertEqual(dialog.chk_bridge.text(), tr("keychain.bridge_islands"))

    def test_closing_during_a_computation(self):
        errors = []
        old_hook = threading.excepthook
        threading.excepthook = errors.append
        try:
            dialog = self.open(text="Joyeux anniversaire Maman")
            self.assertTrue(dialog.preview_busy())
            sip.delete(dialog)                                 # fermée et détruite pendant le calcul
            end = time.monotonic() + 10.0
            while any(t.name == "preview" for t in threading.enumerate()) and time.monotonic() < end:
                self.app.processEvents()
                time.sleep(0.002)
            self.app.processEvents()
        finally:
            threading.excepthook = old_hook
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
