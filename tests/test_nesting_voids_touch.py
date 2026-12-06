"""Imbrication : pièces rangées dans les vides des lettres, pièces jointives."""
import math
import os
import sys
import unittest

import numpy as np
from PIL import Image, ImageDraw

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
from laser_studio.vector import nesting as ng  # noqa: E402
from laser_studio.vector.merge_edges import merge_shared_edges  # noqa: E402

NONE = ng.ANGLE_SETS["none"]


def rect(w, h, x=0.0, y=0.0):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]


def circle(r, cx, cy, n=48):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def letter_o(outer=22.0, inner=15.0):
    return [circle(outer, outer, outer), circle(inner, outer, outer)]


def moved(pieces, result):
    return {pl.index: [[pl.apply(p) for p in poly] for poly in pieces[pl.index]] for pl in result.placements}


def filled(polys, scale, size):
    """Matière d'une pièce (règle pair-impair : un creux n'en est pas) en image, à `scale` pixels par mm."""
    from laser_studio.vector import order as vo
    depths = vo.nesting_depths(polys)
    img = Image.new("1", size, 0)
    draw = ImageDraw.Draw(img)
    for d in range(max(depths) + 1):
        for poly, depth in zip(polys, depths):
            if depth == d:
                draw.polygon([(x * scale, y * scale) for x, y in poly], fill=1 if d % 2 == 0 else 0)
    return np.array(img, dtype=bool)


def _eroded(mask):
    """Matière amputée d'un pixel de bord (les pièces jointives se touchent par leur trait de contour)."""
    out = mask.copy()
    out[1:-1, 1:-1] = (mask[1:-1, 1:-1] & mask[:-2, 1:-1] & mask[2:, 1:-1] & mask[1:-1, :-2] & mask[1:-1, 2:])
    out[0, :] = out[-1, :] = out[:, 0] = out[:, -1] = False
    return out


def assert_no_overlap(tc, pieces, result, sheet=(300, 200), touching=False):
    """Aucune matière en double. `touching` : des pièces jointives se touchent, leur trait de bord est commun ;
    seul un recouvrement plus épais (quelques dixièmes de mm) compte."""
    scale = 4
    size = (sheet[0] * scale, sheet[1] * scale)
    total = np.zeros(size[::-1], dtype=int)
    for polys in moved(pieces, result).values():
        mask = filled(polys, scale, size)
        total += _eroded(mask) if touching else mask
    tc.assertEqual(int((total > 1).sum()), 0, "des pièces se recouvrent")


def centre(poly):
    return sum(p[0] for p in poly) / len(poly), sum(p[1] for p in poly) / len(poly)


class VoidTests(unittest.TestCase):
    def setUp(self):
        self.pieces = [letter_o()] + [[rect(8, 8)] for _ in range(3)]

    def nest(self, **kw):
        return ng.nest(self.pieces, 150, 80, spacing=1.0, margin=2.0, angles=NONE, cell=0.5, **kw)

    def inside_the_o(self, result, index):
        shapes = moved(self.pieces, result)
        cx, cy = centre(shapes[0][0])
        x, y = centre(shapes[index][0])
        return math.hypot(x - cx, y - cy) < 15.0

    def test_small_parts_go_into_the_hollow(self):
        result = self.nest(fill_voids=True)
        self.assertEqual(result.unplaced, [])
        self.assertTrue(all(self.inside_the_o(result, i) for i in (1, 2, 3)))
        assert_no_overlap(self, self.pieces, result)

    def test_default_keeps_the_old_behaviour(self):
        result = self.nest()
        self.assertFalse(any(self.inside_the_o(result, i) for i in (1, 2, 3)))

    def test_voids_save_sheet_area(self):
        with_voids = self.nest(fill_voids=True)
        without = self.nest()
        self.assertLess(with_voids.extent[0], without.extent[0])

    def test_part_too_big_for_the_hollow_stays_outside(self):
        self.pieces = [letter_o(), [rect(30, 30)]]
        result = self.nest(fill_voids=True)
        self.assertFalse(self.inside_the_o(result, 1))
        assert_no_overlap(self, self.pieces, result)

    def test_narrow_hole_is_not_a_void(self):
        keyring = [rect(40, 20), circle(2.5, 20, 10)]
        self.pieces = [keyring, [rect(3, 3)]]
        result = self.nest(fill_voids=True)
        shapes = moved(self.pieces, result)
        cx, cy = centre(shapes[0][1])
        x, y = centre(shapes[1][0])
        self.assertGreater(math.hypot(x - cx, y - cy), 4.0)

    def test_engraving_is_not_a_void(self):
        """Un contour de gravure dans une pièce ne reçoit rien, même large."""
        plate = [rect(60, 40), rect(40, 20, 10, 10)]
        self.pieces = [plate, [rect(8, 8)]]
        flags = [[True, False], [True]]
        result = ng.nest(self.pieces, 150, 80, spacing=1.0, margin=2.0, angles=NONE, cell=0.5,
                         fill_voids=True, cut_flags=flags)
        assert_no_overlap(self, self.pieces, result)
        shapes = moved(self.pieces, result)
        x, y = centre(shapes[1][0])
        px0, py0 = min(p[0] for p in shapes[0][0]), min(p[1] for p in shapes[0][0])
        self.assertFalse(px0 < x < px0 + 60 and py0 < y < py0 + 40)

    def test_cut_hole_without_flags_is_a_void(self):
        plate = [rect(60, 40), rect(40, 20, 10, 10)]
        self.pieces = [plate, [rect(8, 8)]]
        result = self.nest(fill_voids=True)
        shapes = moved(self.pieces, result)
        x, y = centre(shapes[1][0])
        px0, py0 = min(p[0] for p in shapes[0][0]), min(p[1] for p in shapes[0][0])
        self.assertTrue(px0 < x < px0 + 60 and py0 < y < py0 + 40)

    def test_utilization_counts_the_material_only(self):
        result = self.nest(fill_voids=True)
        self.assertLessEqual(result.utilization, 1.0)

    def test_many_letters_no_overlap(self):
        pieces = [letter_o() for _ in range(4)] + [[rect(7, 7)] for _ in range(12)]
        result = ng.nest(pieces, 300, 200, spacing=1.0, margin=2.0, angles=ng.ANGLE_SETS["quarters"], cell=0.5,
                         fill_voids=True)
        self.assertEqual(result.unplaced, [])
        assert_no_overlap(self, pieces, result)


class TouchTests(unittest.TestCase):
    def setUp(self):
        self.pieces = [[rect(40, 20)] for _ in range(4)] + [[rect(20, 20)] for _ in range(4)]

    def nest(self, gap=0.0, **kw):
        return ng.nest(self.pieces, 200, 100, spacing=2.0, margin=3.0, angles=NONE, touch=True, touch_gap=gap, **kw)

    def test_parts_touch_edge_to_edge(self):
        result = self.nest()
        shapes = list(moved(self.pieces, result).values())
        _, removed, _ = merge_shared_edges([s[0] for s in shapes])
        self.assertGreater(removed, 100.0)

    def test_touching_is_tighter_than_spaced(self):
        spaced = ng.nest(self.pieces, 200, 100, spacing=2.0, margin=3.0, angles=NONE)
        self.assertLess(self.nest().extent[0] * self.nest().extent[1], spaced.extent[0] * spaced.extent[1])

    def test_no_overlap_and_inside_the_sheet(self):
        result = self.nest()
        assert_no_overlap(self, self.pieces, result, sheet=(200, 100), touching=True)
        for polys in moved(self.pieces, result).values():
            for x, y in polys[0]:
                self.assertGreaterEqual(x, 3.0 - 1e-6)
                self.assertGreaterEqual(y, 3.0 - 1e-6)

    def test_gap_is_kept(self):
        gap = 0.5
        result = self.nest(gap)
        boxes = []
        for polys in moved(self.pieces, result).values():
            xs = [p[0] for p in polys[0]]
            ys = [p[1] for p in polys[0]]
            boxes.append((min(xs), min(ys), max(xs), max(ys)))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a, b = boxes[i], boxes[j]
                sep_x = max(a[0] - b[2], b[0] - a[2])
                sep_y = max(a[1] - b[3], b[1] - a[3])
                self.assertGreaterEqual(max(sep_x, sep_y), gap - 1e-3)

    def test_placements_stay_consistent_with_the_extent(self):
        result = self.nest()
        xs = [max(p[0] for p in polys[0]) for polys in moved(self.pieces, result).values()]
        self.assertAlmostEqual(result.extent[0], max(xs) - 3.0, places=3)

    def test_option_off_changes_nothing(self):
        a = ng.nest(self.pieces, 200, 100, spacing=2.0, margin=3.0, angles=NONE)
        b = ng.nest(self.pieces, 200, 100, spacing=2.0, margin=3.0, angles=NONE, touch=False)
        self.assertEqual([(p.tx, p.ty) for p in a.placements], [(p.tx, p.ty) for p in b.placements])

    def test_host_and_guest_stay_put(self):
        pieces = [letter_o(), [rect(8, 8)], [rect(30, 20)]]
        result = ng.nest(pieces, 150, 80, spacing=1.0, margin=2.0, angles=NONE, cell=0.5, fill_voids=True,
                         touch=True)
        assert_no_overlap(self, pieces, result, sheet=(150, 80), touching=True)


if __name__ == "__main__":
    unittest.main()
