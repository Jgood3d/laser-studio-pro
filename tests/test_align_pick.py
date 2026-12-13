"""Alignement sur le premier objet choisi ou sur le plateau, répartition avec un écart tapé
(controllers/vector_editor.py, vector/arrange.py), ordre de la sélection (canvas.first_selected)."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import ShapeObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from job_fakes import FakeDialogs
except ImportError:  # PyQt6 manquant
    VectorEditorController = None


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class AlignPickTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.canvas.resize(800, 600)
        self.addCleanup(self.canvas.deleteLater)
        self.dialogs = FakeDialogs()
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), self.dialogs)
        self.layer = self.layers.layers[0].id

    def square(self, x, y, size=10.0):
        return self.canvas.add_object(ShapeObject("Rectangle", size, size, layer_id=self.layer, x_mm=x,
                                                  y_mm=y)).obj

    def box(self, obj):
        b = obj.world_path().boundingRect()
        return round(b.left(), 6), round(b.top(), 6), round(b.right(), 6), round(b.bottom(), 6)

    def pick(self, *objects):
        """Sélectionne les objets un par un, dans cet ordre."""
        self.canvas.scene_obj.clearSelection()
        for obj in objects:
            self.canvas.item_for(obj).setSelected(True)

    def test_first_chosen_object_is_the_reference(self):
        a, b = self.square(50, 50), self.square(0, 0, 20)
        self.pick(a, b)
        self.assertIs(self.canvas.first_selected(), a)
        self.editor.set_align_reference("first")
        self.editor.align("left")
        self.assertEqual(self.box(b)[0], self.box(a)[0])
        self.assertEqual(self.box(a)[0], 50.0)                     # la référence ne bouge pas

    def test_bed_alignment_works_with_a_single_object(self):
        a = self.square(10, 10)
        self.pick(a)
        self.editor.set_align_reference("bed")
        self.editor.align("right")
        self.assertAlmostEqual(self.box(a)[2], self.canvas.work_w_mm)

    def test_distribute_with_a_typed_gap(self):
        a, b, c = self.square(0, 0), self.square(40, 0), self.square(100, 0)
        self.pick(a, b, c)
        self.dialogs.values = [2.0]
        self.editor.commands()["distribute_gap_h"]()
        self.assertEqual([self.box(o)[0] for o in (a, b, c)], [0.0, 12.0, 24.0])


if __name__ == "__main__":
    unittest.main()
