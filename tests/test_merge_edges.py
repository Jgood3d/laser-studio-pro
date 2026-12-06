"""Arêtes communes : une arête que deux contours de découpe partagent n'est coupée qu'une fois."""
import math
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
from laser_studio.vector.merge_edges import merge_shared_edges  # noqa: E402
from laser_studio.vector.kerf import compensate_kerf  # noqa: E402

try:
    from laser_studio.gcode.vector import build_vector_layers_gcode
    HAS_GCODE = True
except ImportError:
    HAS_GCODE = False


def sq(x, y, w=10.0, h=10.0):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]


def length(poly):
    return sum(math.hypot(poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1]) for i in range(len(poly) - 1))


class MergeSharedEdgesTests(unittest.TestCase):
    def test_two_squares_cut_their_common_edge_once(self):
        result, removed, runs = merge_shared_edges([sq(0, 0), sq(10, 0)])
        self.assertEqual(len(result), 2)
        self.assertAlmostEqual(removed, 10.0)
        self.assertEqual(runs, 1)
        self.assertAlmostEqual(length(result[0]) + length(result[1]), 70.0)

    def test_first_contour_keeps_its_closed_outline(self):
        first = sq(0, 0)
        result, _, _ = merge_shared_edges([first, sq(10, 0)])
        self.assertIs(result[0], first)
        self.assertEqual(result[1][0] != result[1][-1], True)              # l'autre devient un tracé ouvert

    def test_open_remainder_closes_back_into_the_original_square(self):
        result, _, _ = merge_shared_edges([sq(0, 0), sq(10, 0)])
        chain = result[1]
        self.assertEqual({(round(x), round(y)) for x, y in chain}, {(10, 0), (20, 0), (20, 10), (10, 10)})

    def test_separate_contours_are_returned_untouched(self):
        a, b = sq(0, 0), sq(20, 0)
        result, removed, runs = merge_shared_edges([a, b])
        self.assertEqual((removed, runs), (0.0, 0))
        self.assertIs(result[0], a)
        self.assertIs(result[1], b)

    def test_corner_contact_is_not_a_shared_edge(self):
        _, removed, _ = merge_shared_edges([sq(0, 0), sq(10, 10)])
        self.assertEqual(removed, 0.0)

    def test_partial_overlap_removes_only_the_common_part(self):
        result, removed, _ = merge_shared_edges([sq(0, 0), sq(10, 5)])
        self.assertAlmostEqual(removed, 5.0)
        self.assertEqual(len(result), 2)

    def test_identical_contours_are_cut_once(self):
        result, removed, _ = merge_shared_edges([sq(0, 0), sq(0, 0)])
        self.assertEqual(len(result), 1)
        self.assertAlmostEqual(removed, 40.0)

    def test_gap_within_tolerance_still_merges_and_beyond_does_not(self):
        self.assertGreater(merge_shared_edges([sq(0, 0), sq(10.03, 0)])[1], 9.0)
        self.assertEqual(merge_shared_edges([sq(0, 0), sq(10.2, 0)])[1], 0.0)

    def test_grid_of_squares(self):
        grid = [sq(10 * i, 10 * j) for i in range(3) for j in range(3)]
        _, removed, _ = merge_shared_edges(grid)
        self.assertAlmostEqual(removed, 120.0)                              # 12 arêtes internes de 10 mm

    def test_three_contours_on_the_same_edge_keep_only_the_first(self):
        result, removed, _ = merge_shared_edges([sq(0, 0), sq(10, 0), sq(0, 0)])
        self.assertAlmostEqual(removed, 50.0)
        self.assertEqual(len(result), 2)

    def test_hole_stays_inside_the_open_contour(self):
        hole = [(14, 3), (16, 3), (16, 7), (14, 7), (14, 3)]
        result, _, _ = merge_shared_edges([sq(0, 0), sq(10, 0), hole])
        self.assertIs(result[2], hole)

    def test_kerf_apart_parts_share_the_edge_after_compensation(self):
        kerf = 0.2
        parts = [sq(0, 0), sq(10 + kerf, 0)]
        shifted, _, _ = compensate_kerf(parts, kerf)
        _, removed, _ = merge_shared_edges(shifted)
        self.assertGreater(removed, 10.0)

    def test_open_paths_are_supported(self):
        line = [(0, 0), (10, 0)]
        result, removed, _ = merge_shared_edges([line, [(0, 0), (10, 0)]])
        self.assertEqual(len(result), 1)
        self.assertAlmostEqual(removed, 10.0)

    def test_empty_and_single(self):
        self.assertEqual(merge_shared_edges([])[0], [])
        a = sq(0, 0)
        self.assertEqual(merge_shared_edges([a])[0], [a])


@unittest.skipUnless(HAS_GCODE, "génération du G-Code non importable ici")
class MergeInGcodeTests(unittest.TestCase):
    def _data(self, mode="cut", **extra):
        layer = dict(name="Découpe", mode=mode, power=80, speed=300, passes=1, line_interval=0.1, **extra)
        return {"a": {"layer": layer, "polygons": [sq(0, 0), sq(10, 0)], "polygon_groups": None}}

    def _build(self, data, **kw):
        return build_vector_layers_gcode(data, 0, 0, 100, "M4", 1000, safe_cut_order=True, **kw)

    def test_shorter_cut_and_a_note_when_merging(self):
        _, plain, _ = self._build(self._data())
        gcode, merged, _ = self._build(self._data(), merge_edges=True)
        self.assertAlmostEqual(plain - merged, 10.0 / 300 * 60, places=3)
        self.assertTrue(any("Arêtes communes" in line for line in gcode))

    def test_off_by_default(self):
        gcode, _, _ = self._build(self._data())
        self.assertFalse(any("Arêtes communes" in line for line in gcode))

    def test_marking_layer_is_left_alone(self):
        _, plain, _ = self._build(self._data("mark"))
        _, merged, _ = self._build(self._data("mark"), merge_edges=True)
        self.assertEqual(plain, merged)


if __name__ == "__main__":
    unittest.main()
