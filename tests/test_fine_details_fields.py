"""Texte variable (vector/text_fields.py), ponts de pochoir (vector/boolean_ops.stencil_bridges) et détails plus
fins que le faisceau (vector/geometry_check.py)."""
import datetime
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL  # noqa: E402
from laser_studio.vector import geometry_check, serial_duplicate, text_fields  # noqa: E402

try:
    from PyQt6.QtCore import QPointF
    from PyQt6.QtGui import QPainterPath
    from laser_studio.vector import boolean_ops
except ImportError:  # PyQt6 manquant
    boolean_ops = None


def square(x, y, size):
    return [(x, y), (x + size, y), (x + size, y + size), (x, y + size), (x, y)]


class TextFieldsTests(unittest.TestCase):
    NOW = datetime.datetime(2026, 12, 12, 18, 5)

    def test_fields_are_replaced_and_unknown_braces_kept(self):
        self.assertEqual(text_fields.expand("Lot {n:03} — {date} {heure} {annee} {x}", 7, self.NOW),
                         "Lot 007 — 12/12/2026 18:05 2026 {x}")
        self.assertTrue(text_fields.has_number("N° {n}"))
        self.assertFalse(text_fields.has_number("{date}"))

    def test_serial_duplicate_numbers_the_copies(self):
        class Text:
            def __init__(self, text):
                self.text, self.x_mm, self.y_mm = text, 0.0, 0.0

        copies = serial_duplicate.build_copies([Text("N° {n}")], 3, clone=lambda o: Text(o.text),
                                               bounds=lambda o: None, text_index=0)
        self.assertEqual([c[0].text for c in copies], ["N° 1", "N° 2", "N° 3"])


class FineDetailsTests(unittest.TestCase):
    def test_details_finer_than_the_beam_are_flagged(self):
        entries = [
            {"mode": MODE_FILL, "polylines": [[(0, 0), (20, 0), (20, 0.05), (0, 0.05), (0, 0)]],
             "box": (0, 0, 20, 0.05)},                                          # trait de 0,05 mm à remplir
            {"mode": MODE_CUT, "polylines": [square(30, 30, 0.1)], "box": (30, 30, 30.1, 30.1)},   # trou minuscule
            {"mode": MODE_FILL, "polylines": [square(50, 50, 5)], "box": (50, 50, 55, 55)},
        ]
        self.assertEqual(geometry_check.object_issues(entries, 300, 200, spot=0.1),
                         [(0, "too_fine"), (1, "too_fine")])
        self.assertEqual(geometry_check.object_issues(entries, 300, 200), [])          # spot inconnu


@unittest.skipIf(boolean_ops is None, "PyQt6 non importable ici")
class StencilBridgesTests(unittest.TestCase):
    def test_an_island_gets_a_bridge_and_a_plain_square_none(self):
        ring = QPainterPath()
        ring.addRect(0, 0, 20, 20)
        ring.addRect(5, 5, 10, 10)                       # l'intérieur d'un « O » : tomberait
        bridged = boolean_ops.stencil_bridges(ring, 2.0)
        self.assertEqual(len(boolean_ops.islands(bridged)), 2)        # deux demi-« O »
        self.assertTrue(ring.contains(QPointF(10, 2)))
        self.assertFalse(bridged.contains(QPointF(10, 2)))             # le pont : de la matière gardée
        plain = QPainterPath()
        plain.addRect(0, 0, 10, 10)
        self.assertIsNone(boolean_ops.stencil_bridges(plain, 2.0))


if __name__ == "__main__":
    unittest.main()
