"""Image du canevas qui reçoit la tonalité de la Séparation (controllers/separation_image.py)."""
import unittest

try:
    from PIL import Image
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.separation_image import SeparationImage
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from job_fakes import FakeDialogs, memory_preferences
except ImportError:  # PyQt6 manquant
    SeparationImage = None


@unittest.skipIf(SeparationImage is None, "PyQt6 non importable ici")
class SeparationImageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        memory_preferences(self)
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), FakeDialogs())
        self.image = SeparationImage(editor, overscan_margin=lambda width_mm: 5.0)

    @staticmethod
    def tone(value=60):
        return Image.new("L", (100, 50), value)

    def test_first_tone_is_a_glass_image_on_the_engrave_layer(self):
        self.assertIsNone(self.image.engraved())
        obj = self.image.show(self.tone(), 40.0, 20.0)
        self.assertEqual(self.document.objects, [obj])
        self.assertEqual((obj.settings["material_bg"], obj.settings["invert"], obj.mirror_h), ("dark", True, True))
        self.assertEqual(obj.layer_id, self.layers.layer_for_role("engrave").id)
        box = obj.world_path().boundingRect()
        self.assertEqual((round(box.x(), 6), round(box.y(), 6), box.width()), (5.0, 0.0, 40.0))
        self.assertTrue(self.image.mirror_h)
        self.assertEqual(self.image.lines_mm(), 10.0)                   # focale 0,1 mm

    def test_next_tone_updates_the_same_image_in_place(self):
        obj = self.image.show(self.tone(), 40.0, 20.0)
        obj.x_mm += 30.0
        obj.settings = {**obj.settings, "contrast": 25}
        box = obj.world_path().boundingRect()
        again = self.image.show(self.tone(200), 40.0, 30.0)
        self.assertIs(again, obj)
        self.assertEqual(len(self.document.objects), 1)
        after = obj.world_path().boundingRect()
        self.assertEqual((round(after.x(), 6), after.height()), (round(box.x(), 6), 30.0))
        self.assertEqual(obj.settings["contrast"], 25)

    def test_black_layer_follows_the_image_settings(self):
        obj = self.image.show(self.tone(0), 10.0, 5.0)
        engraved = self.image.engraved()
        self.assertEqual(engraved.shape, (50, 100))                    # 10 lignes/mm
        self.assertTrue((engraved == 255).all())                       # noir en négatif : rien n'est gravé
        obj.settings = {k: v for k, v in obj.settings.items() if k != "invert"}
        self.assertTrue((self.image.engraved() == 0).all())

    def test_canvas_changes_are_signalled_once_the_resolution_changes_too(self):
        engraved, resolution = [], []
        self.image.engraved_changed.connect(lambda: engraved.append(1))
        self.image.resolution_changed.connect(lambda: resolution.append(1))
        obj = self.image.show(self.tone(), 40.0, 20.0)
        self.assertEqual((len(engraved), resolution), (1, []))          # ajoutée : calque noir à refaire
        self.document.notify_changed([obj])
        self.assertEqual((len(engraved), resolution), (2, []))
        obj.settings = {**obj.settings, "lines_mm": 5.0}
        self.document.notify_changed([obj])
        self.assertEqual((len(engraved), len(resolution)), (3, 1))

    def test_close_tone_updates_are_one_undo_step(self):
        self.image.show(self.tone(), 40.0, 20.0)
        for value in (100, 150, 200):                                   # curseur glissé dans la Séparation
            self.image.show(self.tone(value), 40.0, 20.0)
        self.document.undo()
        restored = self.document.objects[0]                             # l'annulation recrée les objets
        self.assertEqual(restored.image_arrays()[0][0, 0], 60)          # première tonalité retrouvée
        self.assertIs(self.image.current(), restored)                   # et reconnue : pas de seconde image
        self.image.show(self.tone(90), 40.0, 20.0)
        self.assertEqual(len(self.document.objects), 1)

    def test_deleted_image_is_created_again(self):
        obj = self.image.show(self.tone(), 40.0, 20.0)
        self.document.remove(obj)
        self.assertIsNone(self.image.current())
        self.assertIsNot(self.image.show(self.tone(), 40.0, 20.0), obj)


if __name__ == "__main__":
    unittest.main()
