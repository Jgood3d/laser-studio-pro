"""Fenêtre de recadrage des images du canevas, CropDialog : cadre tracé, déplacé, proportions."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PIL import Image
    from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.vector_editor.image.crop_dialog import CropDialog
except ImportError:  # PyQt6 / Pillow manquants
    CropDialog = None


@unittest.skipIf(CropDialog is None, "PyQt6 / Pillow non importables ici")
class CropDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self, box=None):
        dialog = CropDialog(Image.new("L", (400, 200), 200), box, 0.25)
        dialog.resize(900, 600)
        dialog.show()
        self.app.processEvents()
        self.addCleanup(dialog.close)
        return dialog

    def at(self, dialog, x, y):
        p = dialog.view.mapFromScene(QPointF(x, y))
        return QPoint(p.x(), p.y())

    def drag(self, dialog, start, end):
        vp = dialog.view.viewport()
        QTest.mousePress(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, self.at(dialog, *start))
        QTest.mouseMove(vp, self.at(dialog, *end))
        QTest.mouseRelease(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, self.at(dialog, *end))

    def test_whole_image_by_default_and_existing_frame_shown(self):
        self.assertIsNone(self.make().box())
        self.assertEqual(self.make((10, 20, 110, 120)).box(), (10, 20, 110, 120))

    def test_draw_then_move_a_frame(self):
        dialog = self.make((0, 0, 50, 50))
        self.drag(dialog, (100, 50), (300, 150))                           # hors du cadre : nouveau cadre
        left, top, right, bottom = dialog.box()
        self.assertAlmostEqual(left, 100, delta=3)
        self.assertAlmostEqual(right, 300, delta=3)
        self.drag(dialog, (200, 100), (250, 120))                          # dans le cadre : déplacé
        moved = dialog.box()
        self.assertAlmostEqual(moved[0] - left, 50, delta=3)
        self.assertAlmostEqual(moved[2] - moved[0], right - left, delta=1)
        self.assertIn("mm", dialog.size_label.text())

    def test_keep_ratio_and_whole_image_button(self):
        dialog = self.make((100, 50, 300, 150))                            # 2 : 1
        dialog.keep_ratio.setChecked(True)
        self.drag(dialog, (300, 150), (340, 190))                          # coin bas-droit
        left, top, right, bottom = dialog.box()
        self.assertAlmostEqual((right - left) / (bottom - top), 2.0, delta=0.05)
        dialog.view.set_rect(QRectF(dialog.view.bounds))
        self.assertIsNone(dialog.box())


if __name__ == "__main__":
    unittest.main()
