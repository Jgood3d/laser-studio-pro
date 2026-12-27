"""Photo choisie dans la fenêtre du puzzle : « Choisir une image… » active « Image dessous » et cale le puzzle,
« Retirer l'image » revient à l'image du canevas, « Importer » pose l'image et la découpe en une étape d'annulation,
fichier disparu à la réouverture, aides image_file_preview / image_file_filter / ToolContext.image_object de
plugin_api."""
import os
import tempfile
import time
import unittest
from types import SimpleNamespace

import support  # noqa: F401

try:
    from PIL import Image
    from PyQt6 import sip
    from PyQt6.QtCore import QEvent
    from PyQt6.QtWidgets import QApplication

    from job_fakes import FakeDialogs, memory_preferences
    from laser_studio import plugin_loader
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.controllers.vector_import import IMAGE_EXTENSIONS
    from laser_studio.i18n import get_current_language, set_language, tr
    from laser_studio.models.layer_modes import MODE_CUT
    from laser_studio.models.layers import LaserLayer, LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import RasterObject
    from laser_studio.plugin_api import ToolContext, image_file_filter, image_file_preview
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio_plugins.tools.puzzle import PLUGIN
    from laser_studio_plugins.tools.puzzle import geometry as pg
    HAS_QT = True
except ImportError:  # pragma: no cover - without Qt
    HAS_QT = False

MM_96DPI = 25.4 / 96         # an image without resolution: 96 DPI, like the image import


def write_photo(folder, name="photo.png", size=(200, 100)):
    """Photo grise unie : 200 × 100 px sans DPI, soit 52,92 × 26,46 mm à l'import."""
    path = os.path.join(folder, name)
    Image.new("L", size, 90).save(path)
    return path


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class PuzzleChosenImageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        plugin_loader.tool_plugins()                                  # puzzle translations

    def setUp(self):
        memory_preferences(self)
        self.addCleanup(set_language, get_current_language())
        set_language("fr")
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.photo = write_photo(self.folder)

    def open(self, saved=None, frame=None, picture=None):
        dialog = PLUGIN.dialog(None, [LaserLayer("Découpe", mode=MODE_CUT)], 400.0, 400.0,
                               {"seed": 7, **(saved or {})}, frame, picture)
        dialog.resize(900, 560)
        self.addCleanup(self.dispose, dialog)
        self.wait(dialog)
        return dialog

    def dispose(self, dialog):
        """Fenêtre vraiment détruite à la fin du test, fils de l'aperçu et de la lecture terminés : rien ne reste
        vivant pour les tests suivants (des fenêtres gardées alourdissent le ramasse-miettes, et un test qui
        chronomètre le fil de l'interface le paie)."""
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

    def choose(self, dialog, path):
        dialog._load_image(path, fit=True)          # what "Choose an image…" does once the file is chosen
        self.wait(dialog)

    def test_chosen_image_turns_on_image_below_and_fits_the_puzzle(self):
        dialog = self.open({"show_image": False})
        self.assertFalse(dialog.chk_image.isEnabled())
        self.assertTrue(dialog.btn_choose_image.isEnabled())                   # still active
        self.assertTrue(dialog.btn_remove_image.isHidden())
        self.choose(dialog, self.photo)
        self.assertTrue(dialog.chk_image.isEnabled())
        self.assertTrue(dialog.chk_image.isChecked())
        self.assertTrue(dialog.btn_fit_image.isEnabled())
        self.assertAlmostEqual(dialog.spin_w.value(), 200 * MM_96DPI, places=2)
        self.assertAlmostEqual(dialog.spin_h.value(), 100 * MM_96DPI, places=2)
        self.assertEqual((dialog.spin_x.value(), dialog.spin_y.value()), (0.0, 0.0))
        self.assertEqual(dialog.fitted_label.text(), tr("puzzle.fitted"))
        self.assertEqual(dialog.image_label.text(), "photo.png")
        self.assertFalse(dialog.btn_remove_image.isHidden())
        self.assertEqual(dialog.image_path(), self.photo)
        self.assertEqual(dialog.settings()["image_path"], self.photo)
        image = dialog.preview.image
        middle = image.pixelColor(image.width() // 3, image.height() // 3)
        self.assertEqual(middle.alpha(), 255)                                   # the photo under the cut
        self.assertLess(middle.red(), 120)

    def test_chosen_image_wins_over_the_canvas_one_and_can_be_removed(self):
        canvas_frame = (10.0, 20.0, 150.0, 100.0)
        dialog = self.open(frame=canvas_frame, picture=lambda max_px: None)
        self.choose(dialog, self.photo)
        self.assertAlmostEqual(dialog.spin_w.value(), 200 * MM_96DPI, places=2)     # the photo takes precedence
        dialog.remove_image()
        self.assertIsNone(dialog.image_path())
        self.assertIsNone(dialog.settings()["image_path"])
        self.assertTrue(dialog.btn_remove_image.isHidden())
        self.assertEqual(dialog.image_label.text(), "")
        self.assertTrue(dialog.btn_fit_image.isEnabled())                       # back to the canvas image
        dialog.btn_fit_image.click()
        self.assertEqual((dialog.spin_x.value(), dialog.spin_y.value(), dialog.spin_w.value()), (10.0, 20.0, 150.0))
        alone = self.open()
        self.choose(alone, self.photo)
        alone.remove_image()                                                    # back to no image
        self.assertFalse(alone.chk_image.isEnabled())
        self.assertFalse(alone.chk_image.isChecked())
        self.assertFalse(alone.btn_fit_image.isEnabled())

    def test_saved_image_is_read_again_without_moving_the_puzzle(self):
        dialog = self.open({"image_path": self.photo, "w": 80.0, "h": 40.0, "x": 5.0, "y": 6.0},
                           frame=(10.0, 20.0, 150.0, 100.0))
        self.assertEqual(dialog.image_path(), self.photo)
        self.assertEqual((dialog.spin_w.value(), dialog.spin_x.value()), (80.0, 5.0))   # previous settings kept
        self.assertTrue(dialog.chk_image.isChecked())
        self.assertEqual(dialog.fitted_label.text(), "")

    def test_missing_or_unreadable_image_falls_back_quietly(self):
        gone = os.path.join(self.folder, "partie.png")
        dialog = self.open({"image_path": gone})
        self.assertIsNone(dialog.image_path())
        self.assertIsNone(dialog.settings()["image_path"])
        self.assertEqual(dialog.image_error.toolTip(), gone)                    # discreet message, path as tooltip
        self.assertEqual(dialog.image_error.text(), tr("puzzle.image_missing").format(name="partie.png"))  # in full
        self.assertFalse(dialog.image_error.isHidden())
        self.assertFalse(dialog.chk_image.isEnabled())
        broken = os.path.join(self.folder, "abime.png")
        with open(broken, "wb") as f:
            f.write(b"pas une image")
        self.choose(dialog, broken)
        self.assertIsNone(dialog.image_path())
        self.assertTrue(dialog.image_error.toolTip().startswith(broken))
        self.assertFalse(dialog.chk_image.isEnabled())
        self.choose(dialog, self.photo)
        self.assertTrue(dialog.image_error.isHidden())                         # a photo that is read clears the message

    def test_choice_carries_the_image_only_when_read(self):
        dialog = self.open()
        self.assertIsNone(PLUGIN.choice(dialog).image_path)
        self.choose(dialog, self.photo)
        self.assertEqual(PLUGIN.choice(dialog).image_path, self.photo)


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class PuzzleImportWithImageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        plugin_loader.tool_plugins()

    def setUp(self):
        memory_preferences(self)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.photo = write_photo(folder.name)
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(QApplication.sendPostedEvents, None, QEvent.Type.DeferredDelete)
        self.addCleanup(self.canvas.deleteLater)          # called first, then destroyed right away
        self.dialogs = FakeDialogs()
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), self.dialogs)
        self.ctx = ToolContext(self.editor, None)
        self.cut = self.layers.layer_for_role("cut").id

    def choice(self, image_path=None, x=0.0, y=0.0):
        params = pg.PuzzleParams(width=200 * MM_96DPI, height=100 * MM_96DPI, nx=3, ny=2, x=x, y=y,
                                 cut_layer_id=self.cut, seed=7)
        return SimpleNamespace(params=params, cut_layer=self.cut, settings={}, result=None, image_path=image_path)

    def test_import_places_image_and_cut_together_in_one_undo_step(self):
        PLUGIN.build(self.ctx, self.choice(self.photo))
        objects = self.document.objects
        rasters = [obj for obj in objects if isinstance(obj, RasterObject)]
        self.assertEqual(len(rasters), 1)
        self.assertEqual(len(objects), 3)                                       # image, outline, edges
        raster = rasters[0]
        self.assertEqual(raster.layer_id, self.layers.layer_for_role("engrave").id)   # like an imported image
        self.assertEqual(raster.name, "photo.png")
        image_box = raster.world_path().boundingRect()
        outline = next(obj for obj in objects if obj is not raster and obj.world_path().boundingRect().width() > 1)
        cut_box = outline.world_path().boundingRect()
        # Aligned together: same centre, same size to within the cut line (the outline moves away by kerf / 2)
        for a, b in ((image_box.center().x(), cut_box.center().x()), (image_box.center().y(), cut_box.center().y())):
            self.assertAlmostEqual(a, b, places=6)
        for a, b in ((image_box.width(), cut_box.width()), (image_box.height(), cut_box.height())):
            self.assertAlmostEqual(a, b, delta=0.11)
        self.document.undo()
        self.assertEqual(self.document.objects, [])                             # a single undo

    def test_a_puzzle_with_its_photo_is_never_spread_over_plates(self):
        from laser_studio.controllers.plates import PlatesController
        self.editor.machine.update(bed_w=40.0, bed_h=40.0)                     # smaller than the puzzle
        self.editor.plates = PlatesController(self.editor, job_offset=lambda: (0.0, 0.0))
        PLUGIN.build(self.ctx, self.choice(self.photo))
        self.assertEqual(self.dialogs.kinds(), ["notify"])                      # neither spreading nor warning
        self.assertEqual((self.document.plate_count, len(self.document.objects)), (1, 3))

    def test_without_chosen_image_only_the_cut_is_imported_where_set(self):
        PLUGIN.build(self.ctx, self.choice(None, x=30.0, y=40.0))
        objects = self.document.objects
        self.assertFalse(any(isinstance(obj, RasterObject) for obj in objects))
        box = objects[0].world_path().boundingRect()
        self.assertAlmostEqual(box.left(), 30.0, delta=0.06)                    # window position kept

    def test_unreadable_image_imports_nothing(self):
        PLUGIN.build(self.ctx, self.choice(os.path.join(os.path.dirname(self.photo), "absente.png")))
        self.assertEqual(self.document.objects, [])
        self.assertEqual(self.dialogs.calls[-1][0], "error")


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class ImageFileHelpersTest(unittest.TestCase):
    """Aides de plugin_api : aperçu d'un fichier image (fil à part) à la taille de l'import, filtre des images."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def test_preview_has_the_size_of_the_imported_image(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "grande.png")
            Image.new("L", (3000, 1000), 128).save(path, dpi=(300, 300))
            image, (w, h) = image_file_preview(path, 400.0, 400.0, max_px=600)
            self.assertEqual((image.width(), image.height()), (600, 200))
            self.assertAlmostEqual(w, 254.0, places=2)                          # 3000 px at 300 DPI
            self.assertAlmostEqual(h, 254.0 / 3, places=2)
            _image, (w, h) = image_file_preview(path, 100.0, 400.0)
            self.assertAlmostEqual(w, 100.0, places=3)                          # reduced to the plate, like the import
            with self.assertRaises(FileNotFoundError):
                image_file_preview(os.path.join(folder, "absente.png"), 400.0, 400.0)

    def test_filter_lists_what_the_editor_import_opens(self):
        text = image_file_filter()
        for ext in IMAGE_EXTENSIONS:
            self.assertIn(f"*{ext}", text)


if __name__ == "__main__":
    unittest.main()
