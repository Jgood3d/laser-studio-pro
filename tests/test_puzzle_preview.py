"""Fenêtre du puzzle : l'aperçu montre le vrai puzzle (calculé et dessiné hors du fil de l'interface), les erreurs
s'affichent dans la fenêtre, l'état dit le nombre et la taille des pièces, le zoom refait l'image, et « Importer »
reprend le puzzle de l'aperçu."""
import os
import sys
import threading
import time
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent
    from PyQt6.QtWidgets import QApplication

    from job_fakes import memory_preferences
    from laser_studio import plugin_loader
    from laser_studio.i18n import get_current_language, set_language, tr
    from laser_studio.models.layer_modes import MODE_CUT
    from laser_studio.models.layers import LaserLayer
    from laser_studio.ui.widgets.preview_pane import ZOOM_STEP
    from laser_studio_plugins.tools.puzzle import PLUGIN
    from laser_studio_plugins.tools.puzzle import build as pb
    from laser_studio_plugins.tools.puzzle import dialog as pd
    from laser_studio_plugins.tools.puzzle import geometry as pg
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class PuzzlePreviewTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        plugin_loader.tool_plugins()                                  # traductions du puzzle

    def setUp(self):
        memory_preferences(self)
        self.addCleanup(set_language, get_current_language())
        set_language("fr")
        self.layers = [LaserLayer("Découpe", mode=MODE_CUT)]
        # Fils où tournent le calcul et le dessin de l'aperçu
        self.threads = []
        for module, name in ((pd, "build_puzzle"), (pd, "render_puzzle")):
            original = getattr(module, name)

            def spy(*args, _original=original, **kw):
                self.threads.append(threading.get_ident())
                return _original(*args, **kw)
            setattr(module, name, spy)
            self.addCleanup(setattr, module, name, original)

    def open(self, **saved):
        dialog = PLUGIN.dialog(None, self.layers, 400.0, 400.0, {"seed": 7, **saved}, None)
        dialog.resize(900, 560)
        self.addCleanup(self.dispose, dialog)
        self.wait(dialog)
        return dialog

    def dispose(self, dialog):
        """Fenêtre vraiment détruite à la fin du test (aucune boucle d'événements ne tourne : deleteLater seul
        n'agit pas). Des fenêtres gardées alourdissent le premier dessin des tests suivants, dont celui qui
        chronomètre le fil de l'interface."""
        if sip.isdeleted(dialog):
            return
        self.wait(dialog)
        dialog.close()
        dialog.deleteLater()
        QApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def wait(self, dialog, timeout=10.0):
        end = time.monotonic() + timeout
        self.app.processEvents()
        while dialog.preview_busy() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()
        self.assertFalse(dialog.preview_busy())

    def shown(self, dialog):
        return dialog.preview_result()

    def ready(self, dialog):
        """« Importer » actif : dit par la page à la fenêtre des générateurs (contrat de page)."""
        return dialog.page_state.ready

    def test_preview_is_the_real_puzzle_computed_off_the_interface_thread(self):
        dialog = self.open()
        result = self.shown(dialog)
        self.assertIsNotNone(dialog.preview.image)
        self.assertEqual(result.edges, pg.build_puzzle(dialog.params(), with_pieces=False).edges)
        self.assertTrue(self.threads)
        self.assertNotIn(threading.get_ident(), self.threads)        # ni calcul ni dessin dans le fil de l'interface
        dialog.spin_cols.setValue(8)                                  # autre grille : autre aperçu
        self.wait(dialog)
        self.assertEqual(len(self.shown(dialog).edges), 8 * 3 + 7 * 4)
        before = self.shown(dialog).edges
        dialog.new_draw()                                             # autre tirage : autre aperçu
        self.wait(dialog)
        self.assertNotEqual(self.shown(dialog).edges, before)

    def test_error_marks_the_field_greys_import_and_keeps_the_last_valid_puzzle(self):
        dialog = self.open(w=100.0, h=100.0)
        image = dialog.preview.image
        dialog.spin_cols.setValue(50)                                 # 2 mm par pièce, trop petit
        dialog._worker.run_now()                                      # vérifié tout de suite, avant tout calcul
        self.assertTrue(dialog.spin_cols.property("error"))
        self.assertFalse(dialog.spin_rows.property("error"))          # les lignes, elles, vont bien
        self.assertFalse(self.ready(dialog))
        self.assertIn("2,0 mm", dialog.preview.message)               # virgule décimale en français
        self.assertEqual((dialog.page_state.status, dialog.page_state.level), (dialog.preview.message, "error"))
        self.assertIs(dialog.preview.image, image)                    # dernier puzzle valide, estompé
        self.assertIsNone(dialog.preview_result())
        self.assertEqual(dialog.pane.size_label.text(), "")
        self.wait(dialog)
        dialog.spin_cols.setValue(5)
        self.wait(dialog)
        self.assertFalse(dialog.spin_cols.property("error"))
        self.assertTrue(self.ready(dialog))
        self.assertEqual(dialog.preview.message, "")
        self.assertEqual((dialog.page_state.status, dialog.page_state.level), (tr("puzzle.status_ok"), ""))

    def test_status_gives_the_number_and_size_of_pieces(self):
        dialog = self.open(w=119.21, h=65.02, cols=5, rows=4)
        self.assertEqual(dialog.page_state.status, tr("puzzle.status_ok"))
        self.assertEqual(dialog.pane.size_label.text(), "20 pièces de 23,8 × 16,3 mm · 119,2 × 65,0 mm")
        set_language("en")
        dialog._refresh_status()
        self.assertEqual(dialog.pane.size_label.text(), "20 pieces of 23.8 × 16.3 mm · 119.2 × 65.0 mm")

    def test_zoom_redraws_the_image_at_the_new_scale(self):
        dialog = self.open()
        fit = dialog.preview._image_view[1]
        dialog.preview.zoom_in()
        self.wait(dialog)
        self.assertAlmostEqual(dialog.preview._image_view[1], fit * ZOOM_STEP)
        calls = len(self.threads)
        dialog.preview.zoom_in()
        self.wait(dialog)
        self.assertEqual(len(self.threads), calls + 1)                # le puzzle est gardé : seule l'image est refaite
        dialog.preview.pan = dialog.preview.pan + type(dialog.preview.pan)(30, 0)
        dialog.preview.mouseDoubleClickEvent(None)                    # double-clic : cadrer
        self.wait(dialog)
        self.assertEqual(dialog.preview.zoom, 1.0)
        self.assertTrue(dialog.preview.pan.isNull())
        self.assertAlmostEqual(dialog.preview._image_view[1], fit)
        for _ in range(3):
            dialog.preview.zoom_out()                                 # jamais plus petit que le puzzle cadré
        self.assertEqual(dialog.preview.zoom, 1.0)

    def test_import_takes_the_puzzle_of_the_preview(self):
        dialog = self.open()
        shown = self.shown(dialog)
        choice = PLUGIN.choice(dialog)
        self.assertIs(choice.result, shown)
        imported = []
        ctx = SimpleNamespace(import_objects=lambda objs, keep_position: imported.append(objs) or True,
                              dialogs=SimpleNamespace(notify=lambda *_: None, warning=self.fail))
        original = pg.build_puzzle
        pg.build_puzzle = lambda *_a, **_k: self.fail("puzzle recalculé")
        try:
            pb.build(ctx, choice)
        finally:
            pg.build_puzzle = original
        expected = pb.to_objects(original(dialog.params(), with_pieces=False), dialog.cut_layer_id(),
                                 pb.GENERATOR_OFFSET_MM, pb.GENERATOR_OFFSET_MM)
        got, want = imported[0][-1].world_path(), expected[-1].world_path()
        self.assertEqual([(got.elementAt(i).x, got.elementAt(i).y) for i in range(got.elementCount())],
                         [(want.elementAt(i).x, want.elementAt(i).y) for i in range(want.elementCount())])
        dialog.spin_rows.setValue(6)                                  # réglage changé, aperçu pas encore à jour
        self.assertIsNone(PLUGIN.choice(dialog).result)               # « Importer » refait le même calcul

    def test_interface_thread_work_stays_short_on_a_big_puzzle(self):
        dialog = self.open(w=600.0, h=600.0, cols=50, rows=50)
        dialog.preview.grab()                                         # mise en page (taille → nouvelle image)
        self.wait(dialog)
        start = time.perf_counter()
        job = dialog._prepare_preview()                               # lecture et vérification des réglages
        dialog.preview.grab()                                         # pose et dessin de l'image
        elapsed = (time.perf_counter() - start) * 1000
        self.assertIsNotNone(job)
        self.assertLess(elapsed, 250)          # mesuré : 1 à 2 ms ; large pour une machine chargée (CI)


if __name__ == "__main__":
    unittest.main()
