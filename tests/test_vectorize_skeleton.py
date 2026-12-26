"""Ligne centrale de la vectorisation (image/vectorize.py) : amincissement OpenCV sans marches d'escalier."""
import unittest

import cv2
import numpy as np

from laser_studio.image.vectorize import _skeleton_to_polylines, _skeletonize


def stroke(points, width):
    mask = np.zeros((200, 200), np.uint8)
    cv2.polylines(mask, [np.array(points, np.int32)], False, 255, width)
    return mask


class SkeletonizeTests(unittest.TestCase):
    def test_a_thick_diagonal_stroke_becomes_one_polyline(self):
        mask = stroke([(20, 30), (180, 150)], 9)
        skel = _skeletonize(mask)
        self.assertFalse((skel & (mask == 0)).any())          # stays in the line
        self.assertEqual(len(_skeleton_to_polylines(skel, 3)), 1)

    def test_a_bent_stroke_stays_in_one_piece(self):
        mask = stroke([(20, 20), (100, 170), (180, 40)], 7)
        skel = _skeletonize(mask)
        self.assertEqual(cv2.connectedComponents(skel.astype(np.uint8), connectivity=8)[0], 2)  # background + line
        self.assertEqual(len(_skeleton_to_polylines(skel, 3)), 1)

    def test_no_pixel_has_two_four_connected_neighbours_forming_a_step(self):
        skel = _skeletonize(stroke([(10, 10), (190, 120)], 11))
        p = np.pad(skel, 1)
        north, east = p[:-2, 1:-1], p[1:-1, 2:]
        south, west = p[2:, 1:-1], p[1:-1, :-2]
        step = skel & ((north & east) | (north & west) | (south & east) | (south & west))
        self.assertFalse(step.any())


if __name__ == "__main__":
    unittest.main()
