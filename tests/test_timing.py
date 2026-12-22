"""Durée d'un G-Code calculée comme GRBL planifie ses déplacements (gcode/timing.py) : accélération,
jonctions, tampon de planification, G0, pauses, limites par axe, réglages $$."""
import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.gcode.common import TIME_MARGIN, job_duration
from laser_common.gcode.timing import (
    MachineLimits, _segments, estimate_seconds, straight_lines_seconds,
)

LIMITS = MachineLimits(max_rate_x=6000, max_rate_y=6000, accel_x=500, accel_y=500, junction_deviation=0.01)


class EstimateTests(unittest.TestCase):
    def test_a_slow_line_is_almost_distance_over_speed(self):
        self.assertAlmostEqual(estimate_seconds("G1 X100 F600", LIMITS), 10.0, delta=0.05)

    def test_a_fast_line_pays_its_acceleration(self):
        # 100 mm/s, 500 mm/s² : 0,2 s pour accélérer, 0,2 s pour freiner, 10 mm de chaque côté.
        self.assertAlmostEqual(estimate_seconds("G1 X100 F6000", LIMITS), 1.2, places=3)

    def test_rapids_go_at_the_maximum_rate(self):
        self.assertAlmostEqual(estimate_seconds("G0 X100", LIMITS), estimate_seconds("G1 X100 F6000", LIMITS))
        self.assertGreater(estimate_seconds("G0 X100\nG0 X0", LIMITS), estimate_seconds("G0 X200", LIMITS))  # demi-tour

    def test_a_straight_line_cut_in_pieces_does_not_slow_down(self):
        pieces = "F1500\n" + "\n".join(f"G1 X{(i + 1) * 0.5:.1f} S{(i % 2) * 500}" for i in range(200))
        self.assertAlmostEqual(estimate_seconds(pieces, LIMITS), estimate_seconds("G1 X100 F1500", LIMITS), delta=0.01)

    def test_short_lookahead_limits_speed_on_fine_rasters(self):
        fine = "F6000\n" + "\n".join(f"G1 X{(i + 1) * 0.1:.1f} S{(i % 2) * 500}" for i in range(1000))
        self.assertGreater(estimate_seconds(fine, LIMITS), 2.0)                       # 1,2 s sans tampon limité
        wide = MachineLimits(**{**LIMITS.to_dict(), "planner_blocks": 10000})
        self.assertAlmostEqual(estimate_seconds(fine, wide), 1.2, delta=0.02)

    def test_corners_slow_down_with_the_junction_deviation(self):
        square = "F3000\nG1 X50\nG1 Y50\nG1 X0\nG1 Y0"
        tight = MachineLimits(**{**LIMITS.to_dict(), "junction_deviation": 0.001})
        loose = MachineLimits(**{**LIMITS.to_dict(), "junction_deviation": 0.5})
        self.assertGreater(estimate_seconds(square, tight), estimate_seconds(square, loose))

    def test_axis_limits_dwell_and_relative_moves(self):
        slow_y = MachineLimits(**{**LIMITS.to_dict(), "max_rate_y": 600})
        self.assertAlmostEqual(estimate_seconds("G0 Y10", slow_y), 1.0, delta=0.05)
        self.assertAlmostEqual(estimate_seconds("G4 P2\nG1 X10 F600", LIMITS), 3.0, delta=0.05)
        self.assertAlmostEqual(estimate_seconds("G91\nG1 X10 F600\nG1 X10", LIMITS), 2.0, delta=0.05)
        self.assertEqual(estimate_seconds("; rien\n$H\nM5", LIMITS), 0.0)


class SettingsAndFallbackTests(unittest.TestCase):
    def test_limits_come_from_grbl_settings_then_machine_page(self):
        limits = MachineLimits.from_grbl_settings({"$110": "8000", "$121": "250", "$11": "abc"}, 3000, 800)
        self.assertEqual((limits.max_rate_x, limits.max_rate_y, limits.accel_x, limits.accel_y),
                         (8000.0, 3000.0, 800.0, 250.0))
        self.assertEqual(limits.junction_deviation, 0.01)                             # illisible : défaut
        self.assertEqual(MachineLimits.from_grbl_settings(None).max_rate_x, 6000.0)

    def test_without_limits_the_old_margin_is_kept(self):
        self.assertAlmostEqual(job_duration("G1 X100 F600", None, 10.0), 10.0 * TIME_MARGIN)
        self.assertAlmostEqual(job_duration("G1 X100 F600", LIMITS.to_dict(), 0.0), 10.0,
                               delta=0.05)

    def test_quick_estimate_matches_the_planner_for_isolated_lines(self):
        lines = [50.0, 2.0, 120.0]
        gcode = "\n".join(f"G1 X{length} F3000\nG4 P0\nG1 X0" for length in lines)   # aller-retour, arrêt à chaque bout
        planner = estimate_seconds(gcode, LIMITS)
        self.assertAlmostEqual(straight_lines_seconds(lines * 2, 3000, 500), planner, delta=0.02)



def planner_by_loops(gcode, limits):
    """La planification de GRBL écrite déplacement par déplacement, comme avant le calcul d'un bloc avec NumPy :
    la référence de estimate_seconds."""
    *arrays, dwell = _segments(gcode, limits)
    length, speed, accel, ux, uy = (values.tolist() for values in arrays)
    n = len(length)
    junction = [0.0] * (n + 1)
    for j in range(1, n):
        cos = -(ux[j - 1] * ux[j] + uy[j - 1] * uy[j])
        if cos >= 0.999999:
            corner = 0.0
        elif cos <= -0.999999:
            corner = math.inf
        else:
            sin_half = math.sqrt(0.5 * (1.0 - cos))
            corner = math.sqrt(min(accel[j - 1], accel[j]) * limits.junction_deviation * sin_half / (1.0 - sin_half))
        junction[j] = min(corner, speed[j - 1], speed[j])
    for j in range(n):
        window = sum(length[j:j + max(1, int(limits.planner_blocks))])
        junction[j] = min(junction[j], math.sqrt(2 * accel[j] * window))
    for j in range(n - 1, -1, -1):
        junction[j] = min(junction[j], math.sqrt(junction[j + 1] ** 2 + 2 * accel[j] * length[j]))
    for j in range(n):
        junction[j + 1] = min(junction[j + 1], math.sqrt(junction[j] ** 2 + 2 * accel[j] * length[j]))
    total = dwell
    for j in range(n):
        v0, v1, v, a, d = junction[j], junction[j + 1], speed[j], accel[j], length[j]
        up, down = max(0.0, (v * v - v0 * v0) / (2 * a)), max(0.0, (v * v - v1 * v1) / (2 * a))
        if up + down <= d:
            total += ((v - v0) + (v - v1)) / a + (d - up - down) / v
        else:
            peak = math.sqrt(max((2 * a * d + v0 * v0 + v1 * v1) / 2.0, 0.0))
            total += (max(peak - v0, 0.0) + max(peak - v1, 0.0)) / a
    return total


class PlannerTests(unittest.TestCase):
    def test_same_duration_as_the_move_by_move_planner(self):
        rng = random.Random(7)
        for _ in range(150):
            lines = []
            for _ in range(rng.randint(1, 50)):
                pick = rng.random()
                if pick < 0.1:
                    lines.append(f"G0 X{rng.uniform(-5, 50):.3f} Y{rng.uniform(-5, 50):.3f}")
                elif pick < 0.5:
                    feed = rng.choice([300, 1500, 6000, 9000])
                    lines.append(f"G1 X{rng.uniform(0, 50):.3f} F{feed} S{rng.randint(0, 9)}")
                elif pick < 0.7:
                    lines.append(f"G1 X{rng.uniform(0, 50):.3f} Y{rng.uniform(0, 50):.3f}")
                elif pick < 0.75:
                    lines.append(f"G4 P{rng.uniform(0, 2):.2f}")
                elif pick < 0.85:
                    lines.append(rng.choice(["G91", "G90", "M5", "; rien", "(note) G1 X3", "$H", "g1 y4 (c) ;z"]))
                else:
                    lines.append(f"X{rng.uniform(0, 50):.1f}")
            gcode = "\n".join(lines)
            limits = MachineLimits(max_rate_y=rng.choice([3000, 6000]), accel_y=rng.choice([200, 500]),
                                   planner_blocks=rng.choice([1, 4, 15]))
            self.assertAlmostEqual(estimate_seconds(gcode, limits), planner_by_loops(gcode, limits),
                                   delta=1e-9 * max(1.0, planner_by_loops(gcode, limits)), msg=gcode)


if __name__ == "__main__":
    unittest.main()
