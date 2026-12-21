"""Nœuds de Bézier d'un tracé (vector/bezier_nodes.py, vector/bezier_path.py) : une courbe garde ses vrais nœuds
et ses poignées, à l'édition comme à l'enregistrement du projet. Un nœud ajouté sur une courbe ne la déforme
pas ; un projet d'avant (polygones seulement) se relit encore."""
import math
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.vector import bezier_nodes
from laser_studio.vector.bezier_nodes import Node, Subpath

try:
    from PyQt6.QtGui import QPainterPath
    from PyQt6.QtWidgets import QApplication
    from laser_studio.models.vector_objects import SvgPathObject, VectorObject
    from laser_studio.vector.bezier_path import path_to_subpaths, subpaths_to_path
except ImportError:  # PyQt6 absent
    QPainterPath = None


def curve():
    """Un segment courbe de (0, 0) à (30, 0), bombé vers le haut."""
    return Subpath([Node(0.0, 0.0, handle_out=(10.0, 20.0)), Node(30.0, 0.0, handle_in=(20.0, 20.0))])


class BezierNodesTests(unittest.TestCase):
    def assertPointEqual(self, p, q, places=6):
        self.assertAlmostEqual(p[0], q[0], places=places)
        self.assertAlmostEqual(p[1], q[1], places=places)

    def test_sub_curve_and_restore_curves(self):
        """Une courbe aplatie en petites droites (résultat d'une opération booléenne) retrouve ses poignées."""
        seg = curve().segment(0)
        part = bezier_nodes.sub_curve(seg, 0.25, 0.75)
        for u in (0.0, 0.3, 1.0):
            self.assertPointEqual(bezier_nodes.point_at(part, u), bezier_nodes.point_at(seg, 0.25 + 0.5 * u))
        back = bezier_nodes.sub_curve(seg, 0.75, 0.25)          # à l'envers
        self.assertPointEqual(bezier_nodes.point_at(back, 0.0), bezier_nodes.point_at(seg, 0.75))
        # La courbe en 20 droites, refermée par une base droite qui descend sous elle.
        flat = [bezier_nodes.point_at(seg, k / 20) for k in range(21)] + [(30.0, -10.0), (0.0, -10.0)]
        sub = Subpath([Node(x, y) for x, y in flat], closed=True)
        bezier_nodes.restore_curves([sub], [seg])
        self.assertEqual(len(sub.nodes), 4)                     # 2 bouts de la courbe + 2 coins
        start, end = sub.nodes[0], sub.nodes[1]
        self.assertPointEqual(start.handle_out, (10.0, 20.0))
        self.assertPointEqual(end.handle_in, (20.0, 20.0))
        self.assertIsNone(sub.nodes[2].handle_out)              # la base reste droite

    def test_delete_segments_opens_a_closed_outline_and_cuts_an_open_path(self):
        square = Subpath([Node(0, 0), Node(10, 0, handle_out=(12, 2)), Node(10, 10, handle_in=(12, 8)), Node(0, 10)],
                         closed=True)
        (opened,) = bezier_nodes.delete_segments(square, {1})          # le côté droit, une courbe
        self.assertFalse(opened.closed)
        self.assertEqual([(n.x, n.y) for n in opened.nodes], [(10, 10), (0, 10), (0, 0), (10, 0)])
        self.assertIsNone(opened.nodes[0].handle_in)                  # poignées du segment retiré : effacées
        self.assertIsNone(opened.nodes[-1].handle_out)
        self.assertIsNotNone(square.nodes[1].handle_out)               # l'original n'est pas touché
        line = Subpath([Node(0, 0), Node(1, 0), Node(2, 0), Node(3, 0)])
        left, right = bezier_nodes.delete_segments(line, {1})
        self.assertEqual(([n.x for n in left.nodes], [n.x for n in right.nodes]), ([0, 1], [2, 3]))
        self.assertEqual([[n.x for n in p.nodes] for p in bezier_nodes.delete_segments(line, {0})], [[1, 2, 3]])
        self.assertEqual(bezier_nodes.delete_segments(line, {0, 1, 2}), [])          # plus rien
        self.assertEqual(len(bezier_nodes.delete_segments(square, {0, 2})), 2)     # deux côtés opposés
        self.assertEqual(bezier_nodes.delete_segments(line, set()), [line])

    def test_close_subpaths(self):
        """« Fermer la forme » : un trait se ferme par une droite, une courbe en courbe (bouts lissés)."""
        straight = bezier_nodes.drawn_subpath([(0, 0), (10, 0), (10, 10)], smooth=False)
        smooth = bezier_nodes.drawn_subpath([(0, 0), (10, 0), (10, 10)], smooth=True)
        single = bezier_nodes.drawn_subpath([(0, 0), (10, 0)], smooth=False)
        self.assertFalse(bezier_nodes.can_close(single))        # 2 points en droite : rien à fermer
        self.assertTrue(bezier_nodes.close_subpaths([straight, smooth, single]))
        self.assertTrue(straight.closed and smooth.closed)
        self.assertFalse(single.closed)
        self.assertIsNone(straight.segment(2)[1])               # droite du dernier point au premier
        self.assertIsNotNone(smooth.segment(2)[1])              # courbe
        self.assertFalse(bezier_nodes.close_subpaths([straight]))

    def test_split_keeps_the_curve(self):
        sub = curve()
        before = [bezier_nodes.point_at(sub.segment(0), t / 10) for t in range(11)]
        self.assertEqual(bezier_nodes.split_segment(sub, 0, 0.5), 1)
        self.assertEqual(len(sub.nodes), 3)
        self.assertPointEqual((sub.nodes[1].x, sub.nodes[1].y), before[5])
        # Chaque moitié reprend exactement l'ancienne courbe.
        for t in range(6):
            self.assertPointEqual(bezier_nodes.point_at(sub.segment(0), t / 5), before[t])
            self.assertPointEqual(bezier_nodes.point_at(sub.segment(1), t / 5), before[5 + t])

    def test_split_a_line_stays_a_line(self):
        sub = Subpath([Node(0.0, 0.0), Node(10.0, 0.0)])
        bezier_nodes.split_segment(sub, 0, 0.25)
        self.assertEqual((sub.nodes[1].x, sub.nodes[1].handle_in, sub.segment(1)[1]), (2.5, None, None))

    def test_nearest_t(self):
        t, d = bezier_nodes.nearest_t(curve().segment(0), 15.0, 16.0)
        self.assertAlmostEqual(t, 0.5, places=3)                 # sommet de la bosse : (15, 15)
        self.assertAlmostEqual(d, 1.0, places=3)
        t, d = bezier_nodes.nearest_t(Subpath([Node(0, 0), Node(10, 0)]).segment(0), 4.0, 3.0)
        self.assertEqual((t, d), (0.4, 9.0))

    def test_move_and_delete(self):
        sub = curve()
        bezier_nodes.move_node(sub, 0, 5.0, 1.0)
        self.assertEqual(sub.nodes[0].handle_out, (15.0, 21.0))         # la poignée suit son nœud
        closed = Subpath([Node(0, 0), Node(1, 0), Node(1, 1)], closed=True)
        self.assertTrue(bezier_nodes.delete_node(closed, 2))
        self.assertFalse(closed.closed)                                  # deux nœuds : plus de forme fermée
        self.assertFalse(bezier_nodes.delete_node(closed, 0))            # un nœud : plus de tracé

    def test_delete_keeps_the_shape(self):
        sub = curve()
        before = [bezier_nodes.point_at(sub.segment(0), t / 20) for t in range(21)]
        bezier_nodes.split_segment(sub, 0, 0.3)
        self.assertTrue(bezier_nodes.delete_node(sub, 1))           # comme dans Inkscape : la forme reste
        self.assertEqual(len(sub.nodes), 2)
        self.assertLess(max(bezier_nodes.nearest_t(sub.segment(0), *p)[1] for p in before), 0.01 ** 2)
        straight = Subpath([Node(0, 0), Node(5, 5), Node(10, 0)])
        bezier_nodes.delete_node(straight, 1)
        self.assertIsNone(straight.segment(0)[1])                    # entre deux droites : une droite

    def test_kinds(self):
        smooth = Subpath([Node(0, 0), Node(10, 0, handle_in=(5, 0), handle_out=(20, 0)), Node(30, 5)])
        bezier_nodes.infer_kinds(smooth)
        self.assertEqual([n.kind for n in smooth.nodes], ["cusp", "smooth", "cusp"])
        bezier_nodes.move_handle(smooth, 1, "out", 10, 4)            # doux : l'autre poignée s'aligne
        self.assertPointEqual(smooth.nodes[1].handle_in, (10, -5))  # sa longueur (5) gardée
        bezier_nodes.set_kind(smooth, 1, "symmetric")
        self.assertPointEqual(smooth.nodes[1].handle_in, (10, -4.5))
        self.assertPointEqual(smooth.nodes[1].handle_out, (10, 4.5))
        bezier_nodes.move_handle(smooth, 1, "out", 12, 0)            # symétrique : reflet
        self.assertPointEqual(smooth.nodes[1].handle_in, (8, 0))
        bezier_nodes.set_kind(smooth, 1, "cusp")
        bezier_nodes.move_handle(smooth, 1, "out", 10, 9)            # dur : l'autre ne bouge pas
        self.assertPointEqual(smooth.nodes[1].handle_in, (8, 0))

    def test_smooth_corner_gets_handles(self):
        corner = Subpath([Node(0, 0), Node(10, 0), Node(10, 10)])
        bezier_nodes.set_kind(corner, 1, "smooth")
        node = corner.nodes[1]
        step = 10 / 3 / 2 ** 0.5                     # au tiers de chaque segment, sur la bissectrice du coin
        self.assertPointEqual(node.handle_in, (10 - step, -step))
        self.assertPointEqual(node.handle_out, (10 + step, step))       # alignées de part et d'autre
        self.assertIsNotNone(corner.segment(0)[1])                          # les droites deviennent des courbes

    def test_auto_smooth(self):
        sub = Subpath([Node(0, 0), Node(10, 0), Node(20, 10)])
        bezier_nodes.set_kind(sub, 1, "auto")
        node = sub.nodes[1]
        self.assertAlmostEqual(math.hypot(node.handle_in[0] - 10, node.handle_in[1]), 10 / 3)   # au tiers
        self.assertAlmostEqual(math.hypot(node.handle_out[0] - 10, node.handle_out[1] - 0), 200 ** 0.5 / 3)
        bezier_nodes.move_node(sub, 2, 20, -10)                       # un voisin bouge : les poignées suivent
        self.assertLess(node.handle_out[1], 0)
        self.assertEqual(node.kind, "auto")
        bezier_nodes.move_handle(sub, 1, "out", 15, 0)                # tirée à la main : nœud doux
        self.assertEqual(node.kind, "smooth")

    def test_segments(self):
        sub = Subpath([Node(0, 0), Node(9, 0)])
        bezier_nodes.set_segment(sub, 0, True)
        self.assertEqual(sub.segment(0), ((0, 0), (3, 0), (6, 0), (9, 0)))
        bezier_nodes.set_segment(sub, 0, False)
        self.assertIsNone(sub.segment(0)[1])

    def test_data_round_trip(self):
        subs = [curve(), Subpath([Node(0, 0), Node(1, 0), Node(1, 1)], closed=True)]
        self.assertEqual(bezier_nodes.from_data(bezier_nodes.to_data(subs)), subs)


@unittest.skipIf(QPainterPath is None, "PyQt6 non importable ici")
class BezierPathTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def ellipse(self):
        path = QPainterPath()
        path.addEllipse(0.0, 0.0, 40.0, 20.0)
        return path

    def assertSamePath(self, a, b):
        for i in range(21):
            p, q = a.pointAtPercent(i / 20), b.pointAtPercent(i / 20)
            self.assertAlmostEqual(p.x(), q.x(), places=6)
            self.assertAlmostEqual(p.y(), q.y(), places=6)

    def test_an_ellipse_has_four_smooth_nodes(self):
        subs = path_to_subpaths(self.ellipse())
        self.assertEqual(len(subs), 1)
        self.assertTrue(subs[0].closed)
        self.assertEqual(len(subs[0].nodes), 4)                          # pas des dizaines de petites droites
        self.assertTrue(all(n.handle_in and n.handle_out for n in subs[0].nodes))
        self.assertEqual({n.kind for n in subs[0].nodes}, {"symmetric"})
        self.assertSamePath(subpaths_to_path(subs), self.ellipse())

    def test_lines_and_open_paths(self):
        path = QPainterPath()
        path.moveTo(0, 0)
        path.lineTo(10, 0)
        path.lineTo(10, 5)
        subs = path_to_subpaths(path)
        self.assertEqual([(n.x, n.y) for n in subs[0].nodes], [(0, 0), (10, 0), (10, 5)])
        self.assertFalse(subs[0].closed)
        self.assertSamePath(subpaths_to_path(subs), path)

    def test_project_keeps_the_curves(self):
        obj = SvgPathObject(local_path_data=self.ellipse(), layer_id="L1")
        data = obj.to_dict()
        self.assertIn("_local_polys", data)                            # encore lisible par la 3.0.3
        loaded = VectorObject.from_dict(data)
        path = loaded.local_path()
        self.assertTrue(any(path.elementAt(i).type == QPainterPath.ElementType.CurveToElement
                            for i in range(path.elementCount())))
        self.assertSamePath(path, self.ellipse())
        self.assertNotIn("_local_nodes", loaded.__dict__)

    def test_old_project_without_nodes(self):
        data = SvgPathObject(local_path_data=self.ellipse(), layer_id="L1").to_dict()
        del data["_local_nodes"]
        path = VectorObject.from_dict(data).local_path()
        self.assertGreater(path.elementCount(), 10)                      # courbes aplaties, comme avant
        self.assertAlmostEqual(path.boundingRect().width(), 40.0, places=1)


class SlideNodeTests(unittest.TestCase):
    def test_corner_slides_on_its_sides_and_keeps_its_index(self):
        for i, side, expected in ((1, "next", (10, 5)), (1, "prev", (5, 0)), (0, "prev", (0, 5)), (3, "next", (0, 5))):
            sub = Subpath([Node(0, 0), Node(10, 0), Node(10, 10), Node(0, 10)], True)
            bezier_nodes.slide_node(sub, i, side, 0.5)
            self.assertEqual(len(sub.nodes), 4)
            self.assertEqual((sub.nodes[i].x, sub.nodes[i].y), expected)
            self.assertTrue(sub.closed)

    def test_smooth_node_slides_on_the_curve_and_keeps_its_shape(self):
        k = 0.5522847498 * 10
        circle = Subpath([Node(10, 0, (10, -k), (10, k), "smooth"), Node(0, 10, (k, 10), (-k, 10), "smooth"),
                          Node(-10, 0, (-10, k), (-10, -k), "smooth"), Node(0, -10, (-k, -10), (k, -10), "smooth")],
                         True)
        bezier_nodes.slide_node(circle, 0, "next", 0.4)
        self.assertGreater(circle.nodes[0].y, 3.0)
        for i in range(4):
            for t in (0.0, 0.3, 0.5, 0.8):
                self.assertAlmostEqual(math.hypot(*bezier_nodes.point_at(circle.segment(i), t)), 10.0, delta=0.1)

    def test_a_chosen_segment_slides_outwards(self):
        sub = Subpath([Node(0, 0), Node(10, 0), Node(10, 10), Node(0, 10)], True)
        self.assertEqual(bezier_nodes.slide_sides(sub, {1, 2}), {1: ("prev",), 2: ("next",)})
        self.assertEqual(bezier_nodes.slide_sides(sub, {1}), {1: ("prev", "next")})
        self.assertEqual(bezier_nodes.slide_sides(Subpath(sub.nodes), {0, 2}), {0: ("next",), 2: ("prev", "next")})


if __name__ == "__main__":
    unittest.main()
