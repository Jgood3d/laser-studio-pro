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
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()  # polices embarquées d'abord : le Rubik du système peut être illisible (Fedora)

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
        dialog.rows.set_copies(0, 3)                           # planche : rangée dans l'aperçu, posée telle quelle
        self.wait(dialog)
        plan = dialog.preview_plan()
        self.assertIsNotNone(plan)
        count = len(self.threads)
        choice = PLUGIN.choice(dialog)
        self.assertIs(choice.plan, plan)
        self.assertIs(choice.sheet_entries, plan.entries)
        self.assertEqual(len(self.threads), count, "« Importer » ne recalcule pas la planche")

    def test_changed_settings_are_not_taken_from_an_old_preview(self):
        dialog = self.open()
        self.wait(dialog)
        dialog.rows.setData(dialog.rows.index(0, 0), "Léo")    # aperçu pas encore recalculé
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

    def test_several_names_show_the_whole_sheet_computed_in_the_background(self):
        dialog = self.open(text="Emma\nLéo")                   # préférences d'avant la liste : deux lignes
        dialog.rows.set_copies(1, 2)
        self.wait(dialog)
        pieces = dialog.preview.result.pieces
        self.assertEqual(len(pieces), 3)                        # Emma, Léo × 2 : rangés comme à la pose
        self.assertTrue(all(piece.text_contours for piece in pieces))
        self.assertNotIn(threading.get_ident(), self.threads)
        self.assertEqual(dialog.page_state.status, tr("keychain.list.status").format(n=3, w=400.0, h=300.0))
        count = len(self.threads)
        dialog.table.selectRow(1)                               # autre ligne choisie : la planche ne change pas
        self.wait(dialog)
        self.assertEqual(len(self.threads), count)
        self.assertIsNotNone(dialog.preview_plan())

    def test_one_line_one_copy_shows_one_keychain(self):
        dialog = self.open(text="Emma\nLéo")
        dialog.rows.remove([1])
        self.wait(dialog)
        self.assertFalse(getattr(dialog.preview.result, "pieces", None))
        self.assertIsNone(dialog.preview_plan())
        self.assertIsNone(PLUGIN.choice(dialog).sheet_entries)

    def test_sheet_with_a_raster_image_shows_the_composed_image(self):
        from PIL import Image
        path = os.path.join(self.tmp(), "carre.png")
        img = Image.new("RGBA", (60, 60), (0, 0, 0, 0))
        img.paste((20, 20, 20, 255), (10, 10, 50, 50))
        img.save(path)
        dialog = self.open(source="image", image_path=path, image_engrave="raster")
        dialog.rows.set_copies(0, 2)
        self.wait(dialog)
        result = dialog.preview.result
        self.assertEqual(len(result.pieces), 2)
        self.assertFalse(result.preview_image.isNull())         # affichée sans fichier temporaire

    def tmp(self):
        import tempfile
        folder = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, folder, True)
        return folder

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
