"""Gravure remplie objet par objet : même gravé qu'un balayage de tout le calque, mais la tête ne traverse plus le
plateau entre des objets éloignés ; les objets qui se chevauchent restent balayés ensemble."""
import math
import os
import re
import sys
import unittest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)

from laser_studio.gcode.vector import build_vector_layers_gcode  # noqa: E402
from laser_studio.models.layer_modes import MODE_FILL  # noqa: E402
from laser_studio.vector.order import object_batches  # noqa: E402

_WORD = re.compile(r"([A-Z])\s*(-?\d*\.?\d+)")


def square(x, y, size=40.0):
    return [(x, y), (x + size, y), (x + size, y + size), (x, y + size)]


def generate(polygons, by_object, overscan=True, groups=None):
    layer = {"name": "g", "mode": MODE_FILL, "power": 40.0, "speed": 3000, "line_interval": 0.5,
             "overscan": overscan, "passes": 1, "color": "#fff", "id": "a", "by_object": by_object}
    groups = groups if groups is not None else [[p] for p in polygons]
    data = {"a": {"layer": layer, "polygons": polygons, "polygon_groups": groups, "tab_points": []}}
    gcode, _time, _samples = build_vector_layers_gcode(data, 0.0, 0.0, 400.0, "M4", 1000, overscan_dist=2.0)
    return "\n".join(gcode)


def moves(gcode):
    """[(longueur mm, gravé ?)] de chaque déplacement : G1 avec S > 0 = gravé."""
    x = y = 0.0
    power, motion = 0.0, None
    out = []
    for raw in gcode.splitlines():
        line = raw.split(";")[0].strip().upper()
        if not line:
            continue
        nx, ny = x, y
        for letter, value in _WORD.findall(line):
            n = float(value)
            if letter == "G" and n in (0, 1):
                motion = int(n)
            elif letter == "S":
                power = n
            elif letter == "X":
                nx = n
            elif letter == "Y":
                ny = n
        if (nx, ny) != (x, y):
            out.append((math.hypot(nx - x, ny - y), motion == 1 and power > 0, (x, y, nx, ny)))
        x, y = nx, ny
    return out


def engraved_length(gcode):
    return sum(length for length, burning, _seg in moves(gcode) if burning)


def total_length(gcode):
    return sum(length for length, _burning, _seg in moves(gcode))


class ObjectByObjectTests(unittest.TestCase):
    CORNERS = [square(20, 20), square(340, 20), square(20, 340), square(340, 340)]

    def test_same_engraving_far_less_travel(self):
        plain, by_object = generate(self.CORNERS, False), generate(self.CORNERS, True)
        self.assertAlmostEqual(engraved_length(by_object), engraved_length(plain), delta=1.0)
        self.assertLess(total_length(by_object), total_length(plain) / 3)         # plus de traversées du plateau

    def test_engraved_segments_are_the_same_set(self):
        def burned(gcode):
            return sorted((round(a, 3), round(b, 3), round(c, 3), round(d, 3))
                          for _l, burning, (a, b, c, d) in moves(gcode) if burning
                          for a, b, c, d in [tuple(sorted(((a, b), (c, d))))[0] + tuple(sorted(((a, b), (c, d))))[1]])

        self.assertEqual(burned(generate(self.CORNERS, True)), burned(generate(self.CORNERS, False)))

    def test_option_is_off_by_default_and_marks_the_gcode_when_on(self):
        self.assertNotIn("objet par objet", generate(self.CORNERS, False))
        self.assertIn("objet par objet : 4 lots", generate(self.CORNERS, True))

    def test_overlapping_objects_are_swept_together(self):
        a, b = square(10, 10), square(30, 30)                       # leurs boîtes se chevauchent
        far = square(300, 300)
        batches = object_batches([[a], [b], [far]])
        self.assertEqual(sorted(len(batch) for batch in batches), [1, 2])
        # Recouvrement toujours une union : même gravé qu'en balayage de tout le calque.
        plain, by_object = generate([a, b], False, overscan=False), generate([a, b], True, overscan=False)
        self.assertAlmostEqual(engraved_length(by_object), engraved_length(plain), delta=1.0)

    def ring(self):
        """Anneau carré (80 mm, trou de 60 mm) : sa boîte englobante contient tout ce qu'il entoure."""
        return [square(0, 0, 80), square(10, 10, 60)]

    def test_an_object_in_the_hole_of_a_ring_is_not_merged_with_it(self):
        inner, dot = [square(30, 30, 20)], [square(-20, 40, 5)]
        batches = object_batches([self.ring(), inner, dot])
        self.assertEqual(sorted(len(batch) for batch in batches), [1, 1, 1])

    def test_an_object_that_really_overlaps_the_ring_is_merged_with_it(self):
        crossing = [square(60, 30, 30)]                              # traverse la matière de l'anneau
        inner = [square(30, 30, 10)]
        batches = object_batches([self.ring(), crossing, inner])
        self.assertEqual(sorted(len(batch) for batch in batches), [1, 2])

    def test_an_object_wholly_inside_another_one_is_merged(self):
        batches = object_batches([[square(0, 0, 80)], [square(30, 30, 10)]])      # plein dans plein
        self.assertEqual([len(batch) for batch in batches], [2])

    def test_ring_with_dots_and_letters_gives_one_batch_per_object(self):
        """Comme un décor de médaille : anneau central, petits points sur un cercle, lettres : tous séparés."""
        groups = [self.ring()]
        for k in range(12):
            groups.append([square(-40 + 12 * k, -30, 4)])                        # points hors de l'anneau
        groups.append([square(20, 20, 8)])                                     # lettres dans le trou
        groups.append([square(40, 20, 8)])
        self.assertEqual(len(object_batches(groups)), len(groups))
        by_object = generate([p for group in groups for p in group], True, overscan=False, groups=groups)
        plain = generate([p for group in groups for p in group], False, overscan=False, groups=groups)
        self.assertIn(f"objet par objet : {len(groups)} lots", by_object)
        self.assertAlmostEqual(engraved_length(by_object), engraved_length(plain), delta=2.0)
        self.assertLess(total_length(by_object), total_length(plain))

    def test_batches_follow_the_nearest_object(self):
        near, mid, far = square(10, 10), square(80, 10), square(300, 10)
        order = object_batches([[far], [near], [mid]])
        self.assertEqual([batch[0][0][0][0] for batch in order], [10, 80, 300])

    def test_nothing_to_batch(self):
        self.assertEqual(object_batches([]), [])
        self.assertEqual(object_batches([[]]), [])


class LayerSettingTests(unittest.TestCase):
    def test_layer_keeps_the_setting_and_old_layers_get_it_off(self):
        try:
            from laser_studio.models.layers import LaserLayer, validated_settings
        except ImportError:
            self.skipTest("environnement : PyQt6 non importable")
        layer = LaserLayer()
        self.assertFalse(layer.by_object)
        self.assertTrue(layer.to_dict()["by_object"] is False)
        self.assertEqual(validated_settings({"by_object": 1})["by_object"], True)
        self.assertTrue(LaserLayer(by_object=True).by_object)


if __name__ == "__main__":
    unittest.main()
