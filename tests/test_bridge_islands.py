"""Aide commune des ponts (plugin_api.bridge_islands) : chaque morceau détaché d'une pièce est relié au reste par le
trait le plus court, de la largeur demandée."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import QPointF, QRectF, Qt
    from PyQt6.QtGui import QPainterPath, QTransform

    from laser_studio.plugin_api import bridge_islands
except ImportError:  # PyQt6 manquant
    bridge_islands = None


def rect(x0, y0, x1, y1):
    path = QPainterPath()
    path.addRect(QRectF(x0, y0, x1 - x0, y1 - y0))
    return path


def outer_count(path):
    """Nombre de morceaux : contours qui ne sont dans aucun autre (pair-impair)."""
    polys = path.toSubpathPolygons(QTransform())
    return sum(1 for i, p in enumerate(polys)
               if sum(q.containsPoint(p[0], Qt.FillRule.OddEvenFill) for j, q in enumerate(polys) if j != i) % 2 == 0)


@unittest.skipIf(bridge_islands is None, "PyQt6 non importable ici")
class BridgeIslandsTests(unittest.TestCase):
    def test_a_single_piece_is_left_alone(self):
        piece = rect(0, 0, 10, 10)
        self.assertIs(bridge_islands(piece, 1.5), piece)

    def test_hyphen_above_a_plinth_is_tied_by_the_shortest_bridge(self):
        # Embase de 40 × 5, trait d'union de 6 × 2 posé 4 au-dessus : le pont descend tout droit.
        piece = rect(0, 0, 40, 5).united(rect(17, 9, 23, 11))
        bridged = bridge_islands(piece, 1.5)
        self.assertEqual(outer_count(bridged), 1)
        added = bridged.subtracted(piece).boundingRect()
        self.assertLessEqual(added.width(), 1.5 + 1e-6)              # un seul trait, de la largeur demandée
        self.assertGreater(added.left(), 16.0)
        self.assertLess(added.right(), 24.0)                          # sous le trait d'union, pas vers un coin
        self.assertGreaterEqual(added.height(), 4.0)                  # il franchit les 4 de vide
        self.assertLessEqual(added.height(), 4.0 + 1.5)               # et pas plus (bouts ronds dans la matière)

    def test_every_island_is_tied_and_width_follows_the_argument(self):
        piece = rect(0, 0, 30, 30).united(rect(40, 10, 44, 14)).united(rect(10, 40, 14, 44))
        for width in (1.5, 3.0):
            bridged = bridge_islands(piece, width)
            self.assertEqual(outer_count(bridged), 1)
            near = bridged.subtracted(piece).boundingRect()
            self.assertTrue(near.width() >= width - 1e-6 or near.height() >= width - 1e-6)

    def test_island_inside_a_hole_is_tied_to_the_hole_edge(self):
        ring = rect(0, 0, 40, 40).subtracted(rect(5, 5, 35, 35))
        piece = ring.united(rect(18, 18, 22, 22))
        bridged = bridge_islands(piece, 1.5)
        self.assertEqual(outer_count(bridged), 1)
        self.assertTrue(QRectF(4.9, 4.9, 30.2, 30.2).contains(bridged.subtracted(piece).boundingRect()))
        self.assertFalse(bridged.contains(QPointF(8.0, 8.0)))       # le vide reste un vide


if __name__ == "__main__":
    unittest.main()
