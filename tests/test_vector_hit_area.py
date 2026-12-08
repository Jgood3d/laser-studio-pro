"""Zone cliquable des objets de l'éditeur vectoriel : une gravure remplie répond (et se voit en gris) sur tout son
intérieur, un contour de découpe seulement près de son trait ; un objet entouré par une découpe se sélectionne
donc d'un clic dessus (porte-clés : le texte dans son contour)."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    import time

    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QPainterPath
    from PyQt6.QtWidgets import QApplication
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.vector_objects import ShapeObject, SvgPathObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.ui.vector_editor.item import ENGRAVE_FILL
except ImportError:  # PyQt6 absent
    VectorCanvasView = None


@unittest.skipIf(VectorCanvasView is None, "PyQt6 non importable ici")
class HitAreaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.layers = LayersModel()
        self.canvas = VectorCanvasView(self.layers)
        self.addCleanup(self.canvas.deleteLater)
        self.canvas.set_work_area(300.0, 200.0)
        roles = {layer.role: layer.id for layer in self.layers.layers}
        self.contour = self.canvas.add_object(ShapeObject("Rectangle", 100.0, 40.0, layer_id=roles["cut"],
                                                          x_mm=0.0, y_mm=0.0))
        self.engraved = self.canvas.add_object(ShapeObject("Rectangle", 20.0, 10.0, layer_id=roles["engrave"],
                                                           x_mm=40.0, y_mm=15.0))
        self.contour.setZValue(1)                      # le contour au-dessus, comme celui du porte-clés

    def local(self, item, x_mm, y_mm):
        s = self.canvas.px_per_mm
        return QPointF(x_mm * s, -y_mm * s)               # repère local de l'élément : Y vers le haut

    def test_cut_contour_answers_only_near_its_line(self):
        self.assertFalse(self.contour.contains(self.local(self.contour, 50.0, 20.0)))     # milieu : traversé
        self.assertTrue(self.contour.contains(self.local(self.contour, 0.0, 20.0)))      # sur le trait
        self.assertEqual(self.contour.brush().style(), Qt.BrushStyle.NoBrush)

    def test_filled_engraving_answers_inside_and_is_grey(self):
        self.assertTrue(self.engraved.contains(self.local(self.engraved, 10.0, 5.0)))    # intérieur
        self.assertEqual(self.engraved.brush().color(), ENGRAVE_FILL)

    def test_the_object_inside_the_contour_is_picked(self):
        center = self.engraved.mapToScene(self.local(self.engraved, 10.0, 5.0))
        picked = [item for item in self.canvas.scene_obj.items(center) if item in (self.contour, self.engraved)]
        self.assertEqual(picked, [self.engraved])

    def test_a_letter_hole_stays_empty(self):
        ring = QPainterPath()
        ring.addRect(0, 0, 30, 30)
        ring.addRect(10, 10, 10, 10)                     # règle pair / impair : un trou
        item = self.canvas.add_object(SvgPathObject(local_path_data=ring, layer_id=self.engraved.obj.layer_id,
                                                    x_mm=150.0, y_mm=50.0))
        rect = item.path().boundingRect()
        self.assertFalse(item.contains(rect.center()))
        self.assertTrue(item.contains(rect.topLeft() + (rect.center() - rect.topLeft()) / 3))

    def test_a_huge_path_does_not_freeze(self):
        # Un tracé importé de dizaines de milliers de nœuds : l'union de Qt (QPathClipper) y tournait des minutes.
        path = QPainterPath()
        path.moveTo(0, 0)
        for i in range(1, 40000):
            path.lineTo(i % 200 * 0.5, (i * 7919) % 150 * 0.5)
        path.closeSubpath()
        item = self.canvas.add_object(SvgPathObject(local_path_data=path, layer_id=self.engraved.obj.layer_id,
                                                    x_mm=0.0, y_mm=0.0))
        start = time.monotonic()
        item.shape()
        item.contains(QPointF(1.0, -1.0))
        self.assertLess(time.monotonic() - start, 2.0)


if __name__ == "__main__":
    unittest.main()
