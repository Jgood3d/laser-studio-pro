"""Contrôle des tracés avant génération : doublons et tracés presque fermés (vector/path_checks.py, sans Qt)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.vector import path_checks as pc

SQUARE = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0)]


class DuplicateTests(unittest.TestCase):
    def test_identical_closed_squares(self):
        self.assertEqual(pc.find_duplicates([SQUARE, list(SQUARE)]), [(0, 1)])

    def test_other_start_point_and_direction(self):
        shifted = [(10, 10), (0, 10), (0, 0), (10, 0), (10, 10)]          # autre départ
        reversed_ = list(reversed(SQUARE))                                # autre sens
        self.assertEqual(pc.find_duplicates([SQUARE, shifted, reversed_]), [(0, 1), (0, 2)])

    def test_small_tolerance_and_real_difference(self):
        near = [(x + 0.005, y) for x, y in SQUARE]
        far = [(x + 0.2, y) for x, y in SQUARE]
        self.assertEqual(pc.find_duplicates([SQUARE, near, far]), [(0, 1)])

    def test_open_path_reversed_is_a_duplicate(self):
        line = [(0, 0), (5, 5), (9, 2)]
        self.assertEqual(pc.find_duplicates([line, list(reversed(line))]), [(0, 1)])

    def test_open_and_closed_are_not_duplicates(self):
        self.assertEqual(pc.find_duplicates([SQUARE, SQUARE[:-1] + [(0, 5)]]), [])

    def test_three_copies_all_point_to_the_first(self):
        self.assertEqual(pc.find_duplicates([SQUARE, SQUARE, SQUARE]), [(0, 1), (0, 2)])

    def test_unique_polygons_keeps_order(self):
        other = [(20, 0), (30, 0), (30, 10), (20, 0)]
        self.assertEqual(pc.unique_polygons([SQUARE, other, SQUARE]), [SQUARE, other])


class NearlyClosedTests(unittest.TestCase):
    def test_gap_ranges(self):
        near = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0.3)]
        closed = SQUARE
        open_far = [(0, 0), (10, 0), (10, 10), (0, 10)]
        found = pc.find_nearly_closed([closed, near, open_far])
        self.assertEqual([i for i, _gap in found], [1])
        self.assertAlmostEqual(found[0][1], 0.3)

    def test_two_points_are_a_line_not_a_shape(self):
        self.assertEqual(pc.find_nearly_closed([[(0, 0), (0.1, 0)]]), [])


class LayersTests(unittest.TestCase):
    def _data(self):
        # Comme extract_vector_layer_data : les groupes réutilisent les mêmes listes de points que `polygons`.
        near = [(0, 0), (10, 0), (10, 10), (0, 10), (0, 0.3)]
        first, copy, clean = list(SQUARE), list(SQUARE), list(SQUARE)
        return {1: {"layer": {"name": "Découpe"}, "polygons": [first, copy, near],
                    "polygon_groups": [[first], [copy], [near]]},
                2: {"layer": {"name": "Propre"}, "polygons": [clean], "polygon_groups": [[clean]]}}

    def test_issues_only_for_layers_with_a_problem(self):
        self.assertEqual(pc.path_issues(self._data()),
                         [{"id": 1, "name": "Découpe", "duplicates": 1, "nearly_closed": 1}])

    def test_remove_duplicates_in_place(self):
        data = self._data()
        self.assertEqual(pc.remove_duplicates(data), 1)
        self.assertEqual(len(data[1]["polygons"]), 2)
        self.assertEqual(len(data[1]["polygon_groups"]), 2)
        self.assertEqual(len(data[2]["polygons"]), 1)
        self.assertEqual(pc.remove_duplicates(data), 0)


if __name__ == "__main__":
    unittest.main()
