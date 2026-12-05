"""Sens de balayage de la gravure remplie : angle des lignes (0° = horizontal, 90° = vertical, 45° = diagonale,
angle libre) pour les calques vectoriels, l'image et les images liées. À 0° le G-Code est celui d'avant."""
import math
import os
import re
import sys
import unittest

import numpy as np

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
sys.path.insert(0, SRC)

from laser_studio.core.constants import ORIGIN_BOTTOM_LEFT  # noqa: E402
from laser_studio.gcode import JobParams, build_job_gcode, image_origin  # noqa: E402
from laser_studio.gcode.raster import image_overscan_margin  # noqa: E402
from laser_studio.gcode.raster_objects import RasterItem  # noqa: E402
from laser_studio.gcode.scan_frame import ScanFrame, rotate_to_scan, scan_margin  # noqa: E402
from laser_studio.models.layer_modes import layer_scan_angle, normalize_scan_angle  # noqa: E402

try:
    from laser_studio.models.layers import LaserLayer, validated_settings
    HAS_MODEL = True
except ImportError:                       # PyQt6 non importable
    HAS_MODEL = False
try:
    from laser_studio.gcode.preview import raster_image
except ImportError:
    raster_image = None

_WORD = re.compile(r"([A-Z])\s*(-?\d*\.?\d+)")


def strokes(gcode):
    """Traits réellement gravés (G1, S > 0) : [(x1, y1, x2, y2, S)] ; suit les mots modaux comme GRBL."""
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
        if motion == 1 and power > 0 and (nx, ny) != (x, y):
            out.append((x, y, nx, ny, power))
        x, y = nx, ny
    return out


def moves_g1(gcode):
    """Tous les G1 (laser éteint compris) : [(x1, y1, x2, y2, S)]."""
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
        if motion == 1 and (nx, ny) != (x, y):
            out.append((x, y, nx, ny, power))
        x, y = nx, ny
    return out


def params(**kw):
    p = dict(width_mm=10.0, height_mm=10.0, origin_pos=ORIGIN_BOTTOM_LEFT, offset_x=20.0, offset_y=30.0,
             speed_engrave=1000, power_engrave=40.0, laser_cmd="M4", s_max=1000, algo="Floyd-Steinberg")
    p.update(kw)
    return JobParams(**p)


def square_layer(angle, overscan=True, interval=0.2):
    layer = {"name": "g", "mode": "engrave_fill", "power": 40.0, "speed": 1500, "line_interval": interval,
             "overscan": overscan, "passes": 1, "color": "#fff", "id": "a", "scan_angle": angle}
    poly = [(0, 0), (10, 0), (10, 10), (0, 10)]
    return {"a": {"layer": layer, "polygons": [poly], "polygon_groups": [[poly]]}}


def direction_deg(stroke):
    x1, y1, x2, y2, _s = stroke
    return math.degrees(math.atan2(y2 - y1, x2 - x1)) % 180.0


def on_angle(stroke, angle):
    """Le trait suit `angle` (degrés) à l'arrondi du G-Code près (coordonnées au millième de mm)."""
    length = math.hypot(stroke[2] - stroke[0], stroke[3] - stroke[1])
    tolerance = math.degrees(math.atan2(0.0015, length)) + 0.01
    gap = abs(direction_deg(stroke) - angle) % 180.0
    return min(gap, 180.0 - gap) <= tolerance


class AngleTests(unittest.TestCase):
    def test_angle_is_brought_into_0_180(self):
        self.assertEqual(normalize_scan_angle(0), 0.0)
        self.assertEqual(normalize_scan_angle(180), 0.0)
        self.assertEqual(normalize_scan_angle(225), 45.0)
        self.assertEqual(normalize_scan_angle(-45), 135.0)
        self.assertEqual(normalize_scan_angle("22.5"), 22.5)
        for bad in (float("nan"), float("inf"), "abc"):
            with self.assertRaises(ValueError):
                normalize_scan_angle(bad)

    def test_layer_without_angle_is_horizontal(self):
        self.assertEqual(layer_scan_angle({}), 0.0)
        self.assertEqual(layer_scan_angle({"scan_angle": "n'importe quoi"}), 0.0)
        self.assertEqual(layer_scan_angle({"scan_angle": 45}), 45.0)

    def test_frame_round_trip(self):
        frame = ScanFrame(37.0, 12.0, -3.0)
        x, y = frame.to_scan(*frame.to_machine(4.0, 9.0))
        self.assertAlmostEqual(x, 4.0)
        self.assertAlmostEqual(y, 9.0)

    def test_overscan_margin_follows_the_angle(self):
        self.assertEqual(scan_margin(2.5, 0), (2.5, 0.0))
        mx, my = scan_margin(2.0, 90)
        self.assertAlmostEqual(mx, 0.0)
        self.assertAlmostEqual(my, 2.0)
        mx, my = scan_margin(2.0, 45)
        self.assertAlmostEqual(mx, 2.0 * math.cos(math.radians(45)))
        self.assertAlmostEqual(mx, my)

    @unittest.skipUnless(HAS_MODEL, "modèle des calques non importable ici")
    def test_model_keeps_and_validates_the_angle(self):
        self.assertEqual(LaserLayer().scan_angle, 0.0)
        self.assertEqual(LaserLayer(scan_angle=45).scan_angle, 45.0)
        self.assertEqual(LaserLayer(scan_angle=200).scan_angle, 20.0)
        self.assertEqual(LaserLayer(scan_angle="nan").scan_angle, 0.0)
        self.assertEqual(validated_settings({"scan_angle": "30,0".replace(",", ".")}), {"scan_angle": 30.0})
        self.assertEqual(validated_settings({"scan_angle": "x"}), {})
        self.assertEqual(validated_settings({"scan_angle": float("nan")}), {})
        old = {k: v for k, v in LaserLayer().to_dict().items() if k != "scan_angle"}
        self.assertEqual(LaserLayer.from_dict(old).scan_angle, 0.0)


class VectorScanTests(unittest.TestCase):
    def gcode(self, angle, **kw):
        p = params(width_mm=10, height_mm=10, enable_overscan=kw.get("overscan", True), offset_x=40, offset_y=40)
        return build_job_gcode(None, p, square_layer(angle, kw.get("overscan", True))).gcode

    def test_horizontal_lines_by_default(self):
        s = strokes(self.gcode(0))
        self.assertTrue(all(abs(t[3] - t[1]) < 1e-6 for t in s))

    def test_diagonal_lines_at_45_degrees(self):
        s = strokes(self.gcode(45))
        self.assertGreater(len(s), 50)
        self.assertTrue(all(on_angle(t, 45.0) for t in s))

    def test_vertical_lines_at_90_degrees(self):
        s = strokes(self.gcode(90))
        self.assertTrue(all(abs(t[2] - t[0]) < 1e-6 for t in s))

    def test_free_angle(self):
        s = strokes(self.gcode(22.5))
        self.assertTrue(all(on_angle(t, 22.5) for t in s))

    def test_same_burned_area_at_every_angle(self):
        # carré 10 x 10, lignes espacées de 0,2 mm : ~ 100 / 0,2 = 500 mm de trait gravé, quel que soit le sens.
        for angle in (0, 45, 90, 135, 30):
            total = sum(math.hypot(t[2] - t[0], t[3] - t[1]) for t in strokes(self.gcode(angle)))
            self.assertAlmostEqual(total, 500.0, delta=15.0, msg=f"angle {angle}")

    def test_burn_stays_inside_the_shape(self):
        for angle in (45, 135, 30):
            for x1, y1, x2, y2, _s in strokes(self.gcode(angle)):
                for x, y in ((x1, y1), (x2, y2)):
                    self.assertTrue(40 - 1e-6 <= x <= 50 + 1e-6 and 40 - 1e-6 <= y <= 50 + 1e-6,
                                    f"angle {angle}: ({x}, {y}) hors du carré")

    def test_lines_alternate_direction(self):
        s = strokes(self.gcode(45, overscan=False))
        heading = [math.copysign(1, t[2] - t[0]) for t in s]
        self.assertIn(1.0, heading)
        self.assertIn(-1.0, heading)

    def test_overscan_runs_beyond_the_shape_with_laser_off(self):
        moves = moves_g1(self.gcode(45))
        off = [m for m in moves if m[4] == 0]
        self.assertTrue(off)
        outside = [m for m in off if not (40 <= m[2] <= 50 and 40 <= m[3] <= 50)]
        self.assertTrue(outside)                                   # le surbalayage dépasse de la forme
        self.assertTrue(all(on_angle(m, 45.0) for m in off if m[:2] != m[2:4]))


class ImageScanTests(unittest.TestCase):
    def solid(self, angle, **kw):
        arr = np.zeros((100, 100), np.uint8)                       # 10 x 10 mm à 10 lignes/mm, tout brûlé
        p = params(image_scan_angle=angle, algo="Floyd-Steinberg", **kw)
        return build_job_gcode(arr, p).gcode

    def test_origin_margin_is_split_between_the_axes(self):
        p = params(image_overscan=True, enable_overscan=True, overscan_dist=2.0, image_scan_angle=45.0)
        mx, my = image_overscan_margin(p)
        pitch = 1.0 / p.lines_mm
        self.assertAlmostEqual(mx, 2.0 * math.cos(math.radians(45)) + pitch, places=6)
        self.assertAlmostEqual(my, mx, places=6)
        x, y = image_origin(p)
        self.assertAlmostEqual(x, 20.0 + mx, places=6)
        self.assertAlmostEqual(y, 30.0 + my, places=6)
        self.assertEqual(image_origin(params(image_overscan=True, enable_overscan=True, overscan_dist=2.0)),
                         (22.0, 30.0))

    def test_diagonal_image_is_engraved_along_45_degrees_inside_its_rectangle(self):
        s = strokes(self.solid(45.0))
        self.assertGreater(len(s), 100)
        self.assertTrue(all(on_angle(t, 45.0) for t in s))
        xs = [v for t in s for v in (t[0], t[2])]
        ys = [v for t in s for v in (t[1], t[3])]
        self.assertAlmostEqual(min(xs), 20.0, delta=0.25)
        self.assertAlmostEqual(max(xs), 30.0, delta=0.25)
        self.assertAlmostEqual(min(ys), 30.0, delta=0.25)
        self.assertAlmostEqual(max(ys), 40.0, delta=0.25)

    def test_diagonal_image_burns_the_same_area(self):
        # 10 x 10 mm, lignes espacées de 0,1 mm : 1000 mm de trait gravé à 0° comme à 45°.
        for angle in (0.0, 45.0, 90.0, 30.0):
            total = sum(math.hypot(t[2] - t[0], t[3] - t[1]) for t in strokes(self.solid(angle)))
            self.assertAlmostEqual(total, 1000.0, delta=40.0, msg=f"angle {angle}")

    def test_vertical_image_scan(self):
        s = strokes(self.solid(90.0))
        self.assertTrue(all(abs(t[2] - t[0]) < 1e-6 for t in s))

    def test_overscan_diagonal_stays_in_the_bed(self):
        text = self.solid(45.0, image_overscan=True, enable_overscan=True, overscan_dist=2.0, offset_x=0.0,
                          offset_y=0.0)
        for x1, y1, x2, y2, _s in moves_g1(text):
            self.assertGreaterEqual(min(x1, x2), -1e-6)
            self.assertGreaterEqual(min(y1, y2), -1e-6)

    def test_shape_is_kept_after_rotation(self):
        # moitié gauche brûlée : les traits gravés restent dans la moitié gauche du rectangle (x < 25 + 1 pixel)
        arr = np.full((100, 100), 255, np.uint8)
        arr[:, :50] = 0
        p = params(image_scan_angle=45.0, algo="Floyd-Steinberg")
        s = strokes(build_job_gcode(arr, p).gcode)
        xs = [v for t in s for v in (t[0], t[2])]
        self.assertLess(max(xs), 25.3)
        self.assertGreater(min(xs), 19.7)
        total = sum(math.hypot(t[2] - t[0], t[3] - t[1]) for t in s)
        self.assertAlmostEqual(total, 500.0, delta=30.0)

    def test_rotate_to_scan_canvas_covers_the_image(self):
        arr = np.zeros((40, 60), np.uint8)
        canvas, frame, u0, v0, w, h = rotate_to_scan(arr, 45.0, 0.0, 0.0, 6.0, 4.0, nearest=True, fill=255)
        self.assertGreater(canvas.shape[1], 60)
        self.assertGreater(canvas.shape[0], 40)
        # tout l'intérieur de l'image est repris, hors de l'image : blanc ; l'aire noire reste celle de l'image
        self.assertAlmostEqual((canvas == 0).sum() * 0.01, 24.0, delta=1.0)

    def test_linked_image_is_rotated_before_dithering(self):
        gray = np.full((40, 60), 255, np.uint8)
        gray[:, :30] = 0
        item = RasterItem(gray, np.full(gray.shape, 255, np.uint8), 6, 4, (1, 0, 0, -1, 5, 5))
        p = params(image_scan_angle=45.0)
        s = strokes(build_job_gcode(None, p, None, raster_items=[item]).gcode)
        self.assertTrue(s)
        self.assertTrue(all(on_angle(t, 45.0) for t in s))
        xs = [v for t in s for v in (t[0], t[2])]
        ys = [v for t in s for v in (t[1], t[3])]
        # image posée en (25, 35), 6 x 4 mm : moitié gauche brûlée
        self.assertGreater(min(xs), 25 - 0.3)
        self.assertLess(max(xs), 28 + 0.3)
        self.assertGreater(min(ys), 35 - 0.3)
        self.assertLess(max(ys), 39 + 0.3)


@unittest.skipUnless(raster_image is not None, "aperçu du G-Code non importable ici")
class PreviewTests(unittest.TestCase):
    def preview(self, angle, shape="square"):
        s = strokes(build_job_gcode(None, params(), square_layer(angle, overscan=False)).gcode)
        return raster_image(s, (200, 200, 200), (20, 20, 20), transparent_unburned=True)

    def test_diagonal_scan_is_reconstructed_in_the_machine_frame(self):
        pixels, (x, y, w, h) = self.preview(45.0)
        # carré 10 x 10 posé en (20, 30)... le calque est posé à l'origine du job (offset 20, 30)
        self.assertAlmostEqual(x, 20.0, delta=0.3)
        self.assertAlmostEqual(y, 30.0, delta=0.3)
        self.assertAlmostEqual(w, 10.0, delta=0.4)
        self.assertAlmostEqual(h, 10.0, delta=0.4)
        alpha = pixels[..., 3].T                                     # [ligne (Y croissant), colonne]
        rows, cols = alpha.shape
        # le centre est gravé, les quatre coins (hors de la forme tournée ? non : un carré) restent pleins,
        # et le contenu occupe tout le rectangle : pas de zone vide au centre.
        self.assertGreater(alpha[rows // 2, cols // 2], 200)
        self.assertGreater((alpha > 128).mean(), 0.9)

    def test_diagonal_image_is_not_skewed(self):
        # triangle : moitié inférieure gauche gravée ; la reconstitution doit garder cette moitié
        arr = np.full((100, 100), 255, np.uint8)
        for r in range(100):
            arr[r, : r + 1] = 0                                      # triangle en bas à gauche (ligne 0 en haut)
        p = params(image_scan_angle=45.0)
        s = strokes(build_job_gcode(arr, p).gcode)
        pixels, (x, y, w, h) = raster_image(s, (200, 200, 200), (20, 20, 20), transparent_unburned=True)
        alpha = pixels[..., 3].T
        rows, cols = alpha.shape
        lower_left = alpha[int(rows * 0.2), int(cols * 0.2)]
        upper_right = alpha[int(rows * 0.8), int(cols * 0.8)]
        self.assertGreater(lower_left, 200)
        self.assertLess(upper_right, 30)

    def test_horizontal_scan_still_reconstructed(self):
        self.assertIsNotNone(self.preview(0.0))


if __name__ == "__main__":
    unittest.main()
