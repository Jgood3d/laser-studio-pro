"""Fenêtre de recadrage des images du canevas, CropDialog : cadre tracé, déplacé, proportions."""
import unittest

import support  # noqa: F401

try:
    from PIL import Image
    from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt
    from PyQt6.QtTest import QTest
    from laser_studio.i18n import tr
    from laser_studio.ui.vector_editor.image.crop_dialog import CropDialog
except ImportError:  # PyQt6 / Pillow missing
    CropDialog = None


@unittest.skipIf(CropDialog is None, "PyQt6 / Pillow non importables ici")
class CropDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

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
        self.drag(dialog, (100, 50), (300, 150))                           # outside the frame: new frame
        left, top, right, bottom = dialog.box()
        self.assertAlmostEqual(left, 100, delta=3)
        self.assertAlmostEqual(right, 300, delta=3)
        self.drag(dialog, (200, 100), (250, 120))                          # inside the frame: moved
        moved = dialog.box()
        self.assertAlmostEqual(moved[0] - left, 50, delta=3)
        self.assertAlmostEqual(moved[2] - moved[0], right - left, delta=1)
        self.assertIn("mm", dialog.size_label.text())

    def test_whole_image_button(self):
        dialog = self.make((100, 50, 300, 150))
        dialog.view.set_rect(QRectF(dialog.view.bounds))
        self.assertIsNone(dialog.box())


@unittest.skipIf(CropDialog is None, "PyQt6 / Pillow non importables ici")
class CropFormatTests(unittest.TestCase):
    """Liste « Format », « Pivoter le format » et cadre qui garde son format (image de 1000 × 600 px)."""

    W, H = 1000, 600
    FORMATS = (("image", 1000 / 600), ("1:1", 1.0), ("5:4", 5 / 4), ("4:3", 4 / 3), ("3:2", 3 / 2), ("16:9", 16 / 9))

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def make(self, frame=None, ratio=None, box=None):
        dialog = CropDialog(Image.new("L", (self.W, self.H), 200), box, 0.1)
        dialog.resize(1000, 700)
        dialog.show()
        self.app.processEvents()
        self.addCleanup(dialog.close)
        if ratio is not None:                       # a format applied without going through the list, on a given frame
            dialog.view.ratio = ratio
        if frame is not None:
            dialog.view.set_rect(QRectF(*frame))
        return dialog

    def choose(self, dialog, key):
        dialog.format_combo.setCurrentIndex(dialog.format_combo.findData(key))

    def drag(self, dialog, start, end):
        view = dialog.view
        vp = view.viewport()

        def at(x, y):
            p = view.mapFromScene(QPointF(x, y))
            return QPoint(p.x(), p.y())
        QTest.mousePress(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at(*start))
        QTest.mouseMove(vp, at(*end))
        QTest.mouseRelease(vp, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, at(*end))

    def assert_ratio(self, dialog, ratio, msg=None):
        left, top, right, bottom = dialog.box() or (0, 0, self.W, self.H)
        self.assertLessEqual(abs((right - left) / ratio - (bottom - top)), 1.0, msg)       # to within 1 px
        self.assertGreaterEqual(left, 0)
        self.assertGreaterEqual(top, 0)
        self.assertLessEqual(right, self.W)
        self.assertLessEqual(bottom, self.H)

    def test_list_offers_free_by_default_then_the_formats(self):
        dialog = self.make()
        keys = [dialog.format_combo.itemData(i) for i in range(dialog.format_combo.count())]
        self.assertEqual(keys, ["free", "image", "1:1", "5:4", "4:3", "3:2", "16:9", "custom"])
        self.assertEqual(dialog.format_key(), "free")
        self.assertIsNone(dialog.view.ratio)
        self.assertFalse(dialog.rotate_button.isEnabled())

    def test_every_format_places_the_largest_centered_frame(self):
        for key, ratio in self.FORMATS:
            dialog = self.make(box=(10, 10, 60, 40))
            self.choose(dialog, key)
            self.assert_ratio(dialog, ratio, key)
            left, top, right, bottom = dialog.view.pixel_box()
            self.assertTrue(right - left >= self.W - 1 or bottom - top >= self.H - 1, key)       # the largest
            self.assertAlmostEqual((left + right) / 2, self.W / 2, delta=1, msg=key)              # centred
            self.assertAlmostEqual((top + bottom) / 2, self.H / 2, delta=1, msg=key)

    def test_custom_format_uses_the_two_numbers(self):
        dialog = self.make()
        self.choose(dialog, "custom")
        self.assertTrue(dialog.custom_w.isVisibleTo(dialog))
        self.assert_ratio(dialog, 7 / 5)                                  # 7:5 by default
        dialog.custom_w.setValue(2)
        dialog.custom_h.setValue(1)
        self.assert_ratio(dialog, 2.0)
        self.choose(dialog, "16:9")
        self.assertFalse(dialog.custom_w.isVisibleTo(dialog))

    def test_rotate_switches_between_landscape_and_portrait_for_every_format(self):
        for key, ratio in self.FORMATS[:1] + self.FORMATS[2:]:
            dialog = self.make()
            self.choose(dialog, key)
            dialog.rotate_button.click()
            self.assert_ratio(dialog, 1 / ratio, key)
            self.assertAlmostEqual(dialog.view.ratio, 1 / ratio, places=6)
            dialog.rotate_button.click()
            self.assert_ratio(dialog, ratio, key)
        dialog = self.make()
        self.choose(dialog, "custom")
        dialog.rotate_button.click()                                      # 7:5 -> 5:7
        self.assertEqual((dialog.custom_w.value(), dialog.custom_h.value()), (5, 7))
        self.assert_ratio(dialog, 5 / 7)
        self.choose(dialog, "4:3")                                        # the orientation of the list stays landscape
        self.assert_ratio(dialog, 4 / 3)

    def test_orientation_is_kept_when_another_format_is_chosen(self):
        dialog = self.make()
        self.choose(dialog, "4:3")
        dialog.rotate_button.click()
        self.choose(dialog, "16:9")
        self.assert_ratio(dialog, 9 / 16)

    def test_square_grown_to_the_edge_stays_square(self):
        """Bug : un carré tiré jusqu'au bord devenait 700 × 500 px."""
        dialog = self.make((100, 50, 200, 200), ratio=1.0)
        self.drag(dialog, (300, 250), (1200, 900))                        # bottom-right corner, well beyond the image
        left, top, right, bottom = dialog.box()
        self.assertEqual((left, top), (100, 50))
        self.assertAlmostEqual(right - left, bottom - top, delta=1)
        self.assertEqual(bottom, self.H)                                  # stopped by the nearest edge

    def test_opposite_corner_stays_fixed(self):
        """Bug : en tirant le coin haut-gauche, le bas du cadre se décalait."""
        dialog = self.make((400, 300, 400, 200), ratio=2.0)               # 400 × 200, from (400, 300) to (800, 500)
        self.drag(dialog, (400, 300), (300, 250))
        left, top, right, bottom = dialog.box()
        self.assertEqual((right, bottom), (800, 500))
        self.assertAlmostEqual((right - left) / (bottom - top), 2.0, delta=0.02)
        self.assertLess(left, 400)

    def test_format_is_kept_from_the_four_corners_even_at_the_image_edge(self):
        for ratio in (2.0, 1.0, 0.5):
            frame = (400, 200, 200, 200 / ratio * 1.0) if ratio >= 1 else (400, 200, 200 * ratio * 2, 200)
            right0, bottom0 = frame[0] + frame[2], frame[1] + frame[3]
            for corner, target in (("tl", (-500, -500)), ("tr", (1500, -500)), ("bl", (-500, 1500)),
                                   ("br", (1500, 1500)), ("tl", (330, 150)), ("br", (800, 420))):
                dialog = self.make(frame, ratio=ratio)
                x = frame[0] if "l" in corner else right0
                y = frame[1] if corner[0] == "t" else bottom0
                before = dialog.view.rect
                fixed = (before.right() if "l" in corner else before.left(),
                         before.bottom() if corner[0] == "t" else before.top())
                self.drag(dialog, (x, y), target)
                rect = dialog.view.rect
                self.assertLessEqual(abs(rect.width() / ratio - rect.height()), 0.01, (ratio, corner, target))
                self.assertTrue(dialog.view.bounds.adjusted(-1e-6, -1e-6, 1e-6, 1e-6).contains(rect), (corner, target))
                opposite = (rect.right() if "l" in corner else rect.left(),
                            rect.bottom() if corner[0] == "t" else rect.top())
                self.assertAlmostEqual(opposite[0], fixed[0], delta=1e-6, msg=(ratio, corner, target))
                self.assertAlmostEqual(opposite[1], fixed[1], delta=1e-6, msg=(ratio, corner, target))
                self.assert_ratio(dialog, ratio, (ratio, corner, target))

    def test_format_is_kept_from_the_four_edges_with_the_opposite_edge_fixed(self):
        frame = (400, 250, 200, 100)                                      # 2:1, from (400, 250) to (600, 350)
        for edge, mid, target in (("r", (600, 300), (1500, 300)), ("l", (400, 300), (-500, 300)),
                                  ("b", (500, 350), (500, 1500)), ("t", (500, 250), (500, -500)),
                                  ("r", (600, 300), (700, 300)), ("t", (500, 250), (500, 200))):
            dialog = self.make(frame, ratio=2.0)
            self.drag(dialog, mid, target)
            rect = dialog.view.rect
            self.assertLessEqual(abs(rect.width() / 2.0 - rect.height()), 0.01, (edge, target))
            self.assertTrue(dialog.view.bounds.adjusted(-1e-6, -1e-6, 1e-6, 1e-6).contains(rect), (edge, target))
            fixed = {"r": rect.left() - 400, "l": rect.right() - 600, "b": rect.top() - 250,
                     "t": rect.bottom() - 350}[edge]
            self.assertAlmostEqual(fixed, 0, delta=1e-6, msg=(edge, target))                # the opposite edge
            self.assert_ratio(dialog, 2.0, (edge, target))
        dialog = self.make(frame, ratio=2.0)
        self.drag(dialog, (600, 300), (1500, 300))                         # right edge pulled all the way
        self.assertGreater(dialog.view.rect.width(), 500)                  # it really grows, without being blocked

    def test_new_frame_keeps_the_format(self):
        dialog = self.make((0, 0, 160, 90), ratio=16 / 9)
        self.drag(dialog, (400, 300), (700, 330))                          # outside the frame: new frame, in width
        left, top, right, bottom = dialog.box()
        self.assertAlmostEqual(left, 400, delta=3)
        self.assertAlmostEqual(top, 300, delta=3)
        self.assert_ratio(dialog, 16 / 9)
        self.assertAlmostEqual(right - left, 300, delta=4)

    def test_moving_keeps_the_size_and_the_format(self):
        dialog = self.make()
        self.choose(dialog, "4:3")
        before = dialog.view.pixel_box()
        self.drag(dialog, (500, 300), (560, 330))
        after = dialog.view.pixel_box()
        self.assertEqual((after[2] - after[0], after[3] - after[1]), (before[2] - before[0], before[3] - before[1]))
        self.assert_ratio(dialog, 4 / 3)

    def test_set_rect_shrinks_at_the_edge_instead_of_cutting(self):
        dialog = self.make(ratio=1.0)
        dialog.view.set_rect(QRectF(900, 500, 300, 300))
        rect = dialog.view.rect
        self.assertAlmostEqual(rect.width(), rect.height(), places=6)
        self.assertTrue(dialog.view.bounds.contains(rect))
        free = self.make()
        free.view.set_rect(QRectF(900, 500, 300, 300))                     # free: cut, as before
        self.assertEqual((free.view.rect.width(), free.view.rect.height()), (100, 100))

    def test_free_mode_works_as_before(self):
        dialog = self.make((0, 0, 50, 50))
        self.drag(dialog, (100, 50), (1200, 900))
        left, top, right, bottom = dialog.box()
        self.assertEqual((right, bottom), (self.W, self.H))                # cut at the edge, no format
        self.assertAlmostEqual(left, 100, delta=3)
        self.assertNotAlmostEqual((right - left) / (bottom - top), 1.0, delta=0.1)

    def test_whole_image_goes_back_to_free(self):
        dialog = self.make()
        self.choose(dialog, "1:1")
        self.assertIsNotNone(dialog.box())
        whole = [b for b in dialog.findChildren(type(dialog.rotate_button)) if b.text() == tr("img.crop_whole")][0]
        whole.click()
        self.assertEqual(dialog.format_key(), "free")
        self.assertIsNone(dialog.view.ratio)
        self.assertIsNone(dialog.box())

    def test_size_in_px_and_mm_follows_the_format(self):
        dialog = self.make()
        self.choose(dialog, "1:1")
        self.assertIn("600 × 600 px", dialog.size_label.text())
        self.assertIn("60.0 × 60.0 mm", dialog.size_label.text())
        dialog.rotate_button.click()
        self.assertIn("600 × 600 px", dialog.size_label.text())
        dialog = self.make()
        self.choose(dialog, "16:9")
        self.assertIn("1000 × 562 px", dialog.size_label.text())         # 562.5 rounded: ratio right to within 1 px
        dialog.rotate_button.click()
        self.assertIn("338 × 600 px", dialog.size_label.text())

    def test_crop_box_goes_to_the_image_without_stretching(self):
        """Le cadre rendu est un rectangle en pixels de l'image : elle n'est que recadrée, jamais étirée."""
        dialog = self.make()
        self.choose(dialog, "3:2")
        left, top, right, bottom = dialog.box()
        self.assertEqual((right - left, bottom - top), (900, 600))
        self.assertTrue(all(isinstance(v, int) for v in (left, top, right, bottom)))

    def test_remove_the_blank_margins(self):
        image = Image.new("L", (400, 200), 255)
        image.paste(0, (100, 50, 180, 120))
        dialog = CropDialog(image, None, 0.25)
        dialog.trim_button.click()
        self.assertEqual(dialog.box(), (100, 50, 180, 120))
        photo = CropDialog(Image.new("L", (400, 200), 90))
        self.assertFalse(photo.trim_button.isEnabled())


if __name__ == "__main__":
    unittest.main()
