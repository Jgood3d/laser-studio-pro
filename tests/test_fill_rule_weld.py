"""Trou à la gravure quand les parties d'un MÊME objet se recouvrent (lot 0) : lettres serrées, étoile tracée
à la plume qui se recoupe, morceaux joints. Le remplissage suit la règle pair-impair dans chaque objet ; le texte
est soudé d'office, un tracé l'est par « Souder les parties qui se recouvrent »."""
import os
import sys
import unittest
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import QPointF  # noqa: E402
from PyQt6.QtGui import QPainterPath, QPolygonF  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
from laser_studio.controllers.grouping_actions import GroupingActions  # noqa: E402
from laser_studio.gcode.vector import _scanline_fill_union  # noqa: E402
from laser_studio.models.layers import LayersModel  # noqa: E402
from laser_studio.models.vector_objects import SvgPathObject, TextObject  # noqa: E402
from laser_studio.vector import fill_rule  # noqa: E402
from laser_studio.vector.layer_data import extract_vector_layer_data  # noqa: E402

APP = QApplication.instance() or QApplication([])


def polygon(points):
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
    path.closeSubpath()
    return path


def star():
    """Étoile à cinq branches tracée d'un seul trait qui se recoupe : son centre est couvert deux fois."""
    return polygon([(0, 30), (35, 30), (5, 5), (17.5, 45), (30, 5)])


def two_squares():
    """Deux carrés joints dans un seul tracé, dans le même sens, qui se recouvrent entre x = 10 et 15."""
    path = polygon([(0, 0), (15, 0), (15, 10), (0, 10)])
    path.addPath(polygon([(10, 0), (25, 0), (25, 10), (10, 10)]))
    return path


def filled_at(obj, x, y):
    """Vrai si la gravure remplie passe sur (x, y) du monde : même balayage que la génération du G-Code."""
    layers = LayersModel()
    obj.layer_id = layers.engrave_layer().id
    data = extract_vector_layer_data([obj], layers)[obj.layer_id]
    return any(a <= x <= b for a, b in _scanline_fill_union(data["polygon_groups"], y))


def weld(objects):
    """Commande « Souder » sur `objects` sélectionnés, sans fenêtre."""
    editor = SimpleNamespace(selected_objects=lambda: objects, canvas=mock.Mock(), document=mock.Mock())
    return GroupingActions(editor).weld_selection(), editor


class WeldPathTests(unittest.TestCase):
    def test_self_crossing_star_is_filled_in_its_centre_once_welded(self):
        obj = SvgPathObject(local_path_data=star(), x_mm=0, y_mm=100)
        centre = obj.world_path().boundingRect().center()
        self.assertFalse(filled_at(obj, centre.x(), centre.y()))           # le trou du diagnostic
        changed, editor = weld([obj])
        self.assertEqual(changed, [obj])
        editor.canvas.push_undo_snapshot.assert_called_once()              # une étape d'annulation
        self.assertTrue(filled_at(obj, centre.x(), centre.y()))

    def test_joined_overlapping_pieces_are_filled_once_welded(self):
        obj = SvgPathObject(local_path_data=two_squares(), x_mm=0, y_mm=100)
        self.assertFalse(filled_at(obj, 12.5, 95))
        weld([obj])
        self.assertTrue(filled_at(obj, 12.5, 95))
        self.assertTrue(filled_at(obj, 2, 95) and filled_at(obj, 23, 95))

    def test_a_ring_keeps_its_hole_and_nothing_is_welded(self):
        ring = QPainterPath()
        ring.addEllipse(QPointF(0, 0), 10, 10)
        ring.addPath(QPainterPath(polygon([(-3, -3), (-3, 3), (3, 3), (3, -3)])))   # trou en sens inverse
        obj = SvgPathObject(local_path_data=ring, x_mm=50, y_mm=50)
        self.assertFalse(filled_at(obj, 50, 50))
        changed, editor = weld([obj])
        self.assertEqual(changed, [])
        editor.canvas.push_undo_snapshot.assert_not_called()               # rien à annuler
        self.assertFalse(filled_at(obj, 50, 50))


class WeldedTextTests(unittest.TestCase):
    def test_tight_letters_are_welded(self):
        tight = TextObject(text="WAVE", size_mm=20, letter_spacing_mm=-4)
        self.assertTrue(fill_rule.rules_differ(tight._glyph_path()))       # lettres qui se recouvrent
        self.assertFalse(fill_rule.rules_differ(tight.local_path()))       # soudées : pas de trou

    def test_letter_holes_stay_empty(self):
        text = TextObject(text="O", size_mm=20, x_mm=0, y_mm=0)
        centre = text.world_path().boundingRect().center()
        self.assertFalse(filled_at(text, centre.x(), centre.y()))

    def test_moving_a_text_reuses_its_welded_outline(self):
        text = TextObject(text="WAVE", size_mm=20, letter_spacing_mm=-4)
        text.local_path()
        text.x_mm += 30
        with mock.patch.object(fill_rule, "welded") as welded:
            text.local_path()
        welded.assert_not_called()


if __name__ == "__main__":
    unittest.main()
