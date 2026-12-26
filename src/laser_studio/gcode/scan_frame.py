"""Repère de balayage : la gravure remplie balaye des lignes horizontales ; pour un balayage incliné de
`angle` degrés, le générateur travaille dans un repère tourné autour d'un centre, et seuls les points écrits
dans le G-Code sont ramenés dans le repère de la machine. Le surbalayage, l'alternance aller / retour et le
décalage des lignes retour s'appliquent ainsi « le long de la ligne », sans autre changement. Sans Qt."""
import math
from dataclasses import dataclass

import cv2
import numpy as np


@dataclass(frozen=True)
class ScanFrame:
    """Rotation de `angle` degrés (sens trigonométrique) autour de (cx, cy) : `to_machine` envoie un point du
    repère de balayage vers la machine, `to_scan` fait l'inverse."""
    angle: float
    cx: float
    cy: float

    @property
    def active(self):
        """Le balayage est incliné : la rotation a un effet."""
        return self.angle % 180.0 != 0.0

    def _cs(self):
        a = math.radians(self.angle)
        return math.cos(a), math.sin(a)

    def to_machine(self, x, y):
        """Point du repère de balayage ramené dans le repère de la machine."""
        c, s = self._cs()
        dx, dy = x - self.cx, y - self.cy
        return self.cx + c * dx - s * dy, self.cy + s * dx + c * dy

    def to_scan(self, x, y):
        """Point de la machine exprimé dans le repère de balayage."""
        c, s = self._cs()
        dx, dy = x - self.cx, y - self.cy
        return self.cx + c * dx + s * dy, self.cy - s * dx + c * dy

    def to_scan_polygons(self, polygons):
        """Polygones (listes de points) dans le repère de balayage."""
        return [[self.to_scan(x, y) for x, y in poly] for poly in polygons]


def scan_margin(distance, angle):
    """(mx, my) : dépassement maximal (mm) en X et en Y d'un surbalayage de `distance` mm sur une ligne inclinée
    de `angle` degrés. (distance, 0) à 0°, comme avant."""
    a = math.radians(angle)
    return round(abs(distance * math.cos(a)), 9), round(abs(distance * math.sin(a)), 9)


def rotate_to_scan(arr, angle, x0, y0, w_mm, h_mm, nearest, fill):
    """Image `arr` (ligne 0 en haut) couvrant le rectangle [x0, x0 + w_mm] x [y0, y0 + h_mm] de la machine,
    rééchantillonnée sur la toile du repère de balayage : le rectangle tourné de -`angle` autour de son centre,
    agrandi à sa boîte englobante, à pas de pixel identique (donc espacement des lignes inchangé).

    nearest : plus proche voisin (image déjà tramée : chaque point est gardé tel quel), sinon interpolation
    linéaire. fill : valeur hors de l'image (255 : intact).

    Renvoie (toile, frame, u0, v0, w_toile_mm, h_toile_mm) : (u0, v0) est le coin bas-gauche de la toile dans
    le repère de balayage, `frame` le ScanFrame qui la ramène à la machine."""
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
