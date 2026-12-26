"""Scan coordinates: filled engraving sweeps horizontal lines; for a scan inclined by `angle` degrees, the generator
works in coordinates rotated around a centre, and only the points written in the G-Code are brought back to machine
coordinates. Overscan, back and forth alternation and the shift of the return lines thus apply "along the line",
without any other change. Without Qt.
"""
import math
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class ScanFrame:
    """Rotation of `angle` degrees (counterclockwise) around (cx, cy): `to_machine` sends a point of the scan
    coordinates to the machine, `to_scan` does the opposite.
    """
    angle: float
    cx: float
    cy: float

    @property
    def active(self):
        """The scan is inclined: the rotation has an effect."""
        return self.angle % 180.0 != 0.0

    def _cs(self):
        a = math.radians(self.angle)
        return math.cos(a), math.sin(a)

    def to_machine(self, x, y):
        """Point of the scan coordinates brought back to machine coordinates.

        Args:
            x: X in scan coordinates (number or array).
            y: Y in scan coordinates.

        Returns:
            (x, y) in machine coordinates.
        """
        c, s = self._cs()
        dx, dy = x - self.cx, y - self.cy
        return self.cx + c * dx - s * dy, self.cy + s * dx + c * dy

    def to_scan(self, x, y):
        """Machine point expressed in the scan coordinates.

        Args:
            x: X in machine coordinates (number or array).
            y: Y in machine coordinates.

        Returns:
            (x, y) in scan coordinates.
        """
        c, s = self._cs()
        dx, dy = x - self.cx, y - self.cy
        return self.cx + c * dx + s * dy, self.cy - s * dx + c * dy

    def to_scan_polygons(self, polygons):
        """Polygons (lists of points) in the scan coordinates.

        Args:
            polygons: lists of (x, y) points.

        Returns:
            The converted lists.
        """
        return [[self.to_scan(x, y) for x, y in poly] for poly in polygons]


def scan_margin(distance, angle):
    """(mx, my): maximum overshoot (mm) in X and in Y of an overscan of `distance` mm on a line inclined by `angle`
    degrees. (distance, 0) at 0°, as before.

    Args:
        distance: overscan in mm.
        angle: inclination in degrees.

    Returns:
        (mx, my) in mm.
    """
    a = math.radians(angle)
    return round(abs(distance * math.cos(a)), 9), round(abs(distance * math.sin(a)), 9)


def rotate_to_scan(arr, angle, x0, y0, w_mm, h_mm, nearest, fill):
    """Image `arr` (row 0 at the top) covering the rectangle [x0, x0 + w_mm] x [y0, y0 + h_mm] of the machine,
    resampled on the canvas of the scan coordinates: the rectangle rotated by -`angle` around its centre, enlarged
    to its bounding box, with identical pixel pitch (hence unchanged line spacing).

    nearest: nearest neighbour (already dithered image: each point is kept as is), otherwise linear interpolation.
    fill: value outside the image (255: intact).

    Return (canvas, frame, u0, v0, canvas_w_mm, canvas_h_mm): (u0, v0) is the bottom left corner of the canvas in
    the scan coordinates, `frame` the ScanFrame that brings it back to the machine.

    Args:
        arr: 2D image, row 0 at the top.
        angle: scan angle in degrees.
        x0: left of the image in mm.
        y0: bottom of the image in mm.
        w_mm: width in mm.
        h_mm: height in mm.
        nearest: nearest neighbour instead of linear interpolation.
        fill: value outside the image.

    Returns:
        (canvas, frame, u0, v0, canvas_w_mm, canvas_h_mm).
    """
    h, w = arr.shape
    sx, sy = w_mm / w, h_mm / h
    cx, cy = x0 + w_mm / 2.0, y0 + h_mm / 2.0
    a = math.radians(angle)
    c, s = abs(math.cos(a)), abs(math.sin(a))
    out_w = max(1, int(math.ceil((w_mm * c + h_mm * s) / sx - 1e-9)))
    out_h = max(1, int(math.ceil((w_mm * s + h_mm * c) / sy - 1e-9)))
    frame = ScanFrame(angle, cx, cy)
    u0, v0 = cx - out_w * sx / 2.0, cy - out_h * sy / 2.0
    v_top = v0 + out_h * sy
    # pixel de sortie (i, j) -> (u, v) de balayage -> machine -> pixel de l'image d'origine (col, ligne).
    a1 = np.array([[sx, 0.0, u0 + 0.5 * sx], [0.0, -sy, v_top - 0.5 * sy], [0.0, 0.0, 1.0]])
    ca, sa = math.cos(a), math.sin(a)
    a2 = np.array([[ca, -sa, cx - ca * cx + sa * cy], [sa, ca, cy - sa * cx - ca * cy], [0.0, 0.0, 1.0]])
    a3 = np.array([[1.0 / sx, 0.0, -x0 / sx - 0.5], [0.0, -1.0 / sy, (y0 + h_mm) / sy - 0.5], [0.0, 0.0, 1.0]])
    m = (a3 @ a2 @ a1)[:2]
    interp = cv2.INTER_NEAREST if nearest else cv2.INTER_LINEAR
    canvas = cv2.warpAffine(np.ascontiguousarray(arr), m, (out_w, out_h), flags=interp | cv2.WARP_INVERSE_MAP,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=int(fill))
    return canvas, frame, u0, v0, out_w * sx, out_h * sy
