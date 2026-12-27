"""Stencil Studio: the engraving of the front plate of a multi-layer stencil stays in place when the eyelet tab
enlarges the plate on one side only (core/pipeline._place_engraving)."""
import unittest

import support  # noqa: F401

try:
    import numpy as np
    from stencil_studio.core.pipeline import _place_engraving
except ImportError:          # numpy or OpenCV missing
    np = None


@unittest.skipIf(np is None, "numpy / OpenCV missing")
class PlaceEngravingTests(unittest.TestCase):
    def setUp(self):
        self.engraving = np.zeros((10, 20), np.uint8)
        self.engraving[0, 0] = 1          # top left corner of the image
        self.engraving[9, 19] = 1         # bottom right corner

    def test_without_tab_the_engraving_is_unchanged(self):
        placed = _place_engraving(self.engraving, (10, 20), (0, 0, 0, 0))
        np.testing.assert_array_equal(placed, self.engraving)

    def test_tab_on_the_right_and_bottom_does_not_move_the_image(self):
        placed = _place_engraving(self.engraving, (14, 26), (0, 0, 6, 4))
        self.assertEqual(placed.shape, (14, 26))
        self.assertEqual(placed[0, 0], 1)
        self.assertEqual(placed[9, 19], 1)
        self.assertEqual(int(placed.sum()), 2)

    def test_tab_on_the_left_and_top_moves_the_image_by_that_margin(self):
        placed = _place_engraving(self.engraving, (14, 26), (6, 4, 0, 0))
        self.assertEqual(placed[4, 6], 1)
        self.assertEqual(placed[13, 25], 1)
        self.assertEqual(int(placed.sum()), 2)

    def test_tab_on_every_side_moves_the_image_by_the_left_and_top_margins(self):
        placed = _place_engraving(self.engraving, (18, 30), (3, 5, 7, 3))
        self.assertEqual(placed[5, 3], 1)
        self.assertEqual(placed[14, 22], 1)

    def test_engraving_larger_than_the_plate_is_cut_off(self):
        placed = _place_engraving(np.ones((12, 24), np.uint8), (10, 20), (0, 0, 0, 0))
        self.assertEqual(placed.shape, (10, 20))
        self.assertTrue(placed.all())


if __name__ == "__main__":
    unittest.main()
