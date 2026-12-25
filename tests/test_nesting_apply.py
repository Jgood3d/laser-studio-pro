"""Imbrication dans l'éditeur : groupes rigides (trous qui suivent leur pièce), rotation, fenêtre de réglage.
Les objets et le canevas Qt sont remplacés par de petites classes factices."""
import importlib
import math
import os
import sys
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_source import ui_source  # noqa: E402
sys.path.insert(0, HERE)

from laser_studio.vector import nesting as ng
from laser_studio.vector import order as vo

try:
    from laser_studio.vector import nesting_apply as na
except ImportError:
    na = None


class Pt:
    def __init__(self, x, y):
        self._x, self._y = x, y

    def x(self): return self._x
    def y(self): return self._y


class FakePath:
    def __init__(self, polygons):
        self.polygons = polygons

    def toSubpathPolygons(self, transform):
        return [[Pt(x, y) for x, y in poly] for poly in self.polygons]


class FakeObj:
    """Comme VectorObject : monde = translation(x, y) puis rotation appliquées au contour local."""
    def __init__(self, local_polygons, x, y, rotation=0.0, name=""):
        self.local, self.x_mm, self.y_mm, self.rotation_deg, self.name = local_polygons, x, y, rotation, name

    def world_polygons(self):
        a = math.radians(self.rotation_deg)
        c, s = math.cos(a), math.sin(a)
        return [[(self.x_mm + px * c - py * s, self.y_mm + px * s + py * c) for px, py in poly] for poly in self.local]

    def world_path(self):
        return FakePath(self.world_polygons())


class FakeImage(FakeObj):
    """Image liée (RasterObject) : un cadre qui suit sa pièce sans compter dans son contour."""
    is_attachment = True


def rect(w, h):
    return [(0, 0), (w, 0), (w, h), (0, h), (0, 0)]


def circle(r, cx, cy, n=36):
    return [(cx + r * math.cos(2 * math.pi * i / n),
             cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)] + [(cx + r, cy)]


def distance(poly_a, poly_b):
    def seg(p, a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = dx * dx + dy * dy
        t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
        return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)
    if (any(vo.point_in_polygon(x, y, poly_b) for x, y in poly_a[:3])
            or any(vo.point_in_polygon(x, y, poly_a) for x, y in poly_b[:3])):
        return 0.0
    return min([seg(p, poly_b[i], poly_b[i + 1]) for p in poly_a for i in range(len(poly_b) - 1)] +
               [seg(p, poly_a[i], poly_a[i + 1]) for p in poly_b for i in range(len(poly_a) - 1)])


@unittest.skipIf(na is None, "nesting_apply non importable ici")
class RigidGroupTests(unittest.TestCase):
    def setUp(self):
        patcher = mock.patch.object(na, "QTransform", lambda: object())
        patcher.start()
        self.addCleanup(patcher.stop)

    def plates(self):
        """4 plaques 40 x 25 avec trou rond et trait gravé, empilées hors de la feuille, + 2 pièces simples."""
        objs = []
        for i in range(4):
            x0 = 300 + i * 7.0
            objs.append(FakeObj([rect(40, 25)], x0, 10.0 * i, name=f"plaque{i}"))
            objs.append(FakeObj([circle(5, 12, 12)], x0, 10.0 * i, name=f"trou{i}"))
            objs.append(FakeObj([[(5, 20), (30, 20)]], x0, 10.0 * i, name=f"gravure{i}"))
        objs.append(FakeObj([rect(60, 15)], 500, 0, name="longue"))
        objs.append(FakeObj([circle(9, 9, 9)], 600, 0, name="disque"))
        return objs

    def test_holes_and_engravings_are_grouped_with_their_plate(self):
        pieces, members = na.build_pieces(self.plates())
        self.assertEqual(len(pieces), 6)
        by_root = {m[0].name: sorted(o.name for o in m) for m in members}
        for i in range(4):
            self.assertEqual(by_root[f"plaque{i}"], sorted([f"plaque{i}", f"trou{i}", f"gravure{i}"]))

    def test_every_group_moves_rigidly_to_the_computed_place_without_collision(self):
        objs = self.plates()
        before = {o.name: o.world_polygons() for o in objs}
        pieces, members = na.build_pieces(objs)
        result = ng.nest(pieces, 220, 160, spacing=3, margin=2, angles=ng.ANGLE_SETS["quarters"])
        self.assertEqual(result.unplaced, [])
        self.assertEqual(len(na.apply_result(members, result)), len(objs))
        outlines = {}
        for pl in result.placements:
            for obj in members[pl.index]:
                for exp_poly, got_poly in zip([[pl.apply(p) for p in poly] for poly in before[obj.name]],
                                              obj.world_polygons()):
                    for (ex, ey), (gx, gy) in zip(exp_poly, got_poly):
                        self.assertAlmostEqual(gx, ex, places=6, msg=obj.name)
                        self.assertAlmostEqual(gy, ey, places=6, msg=obj.name)
            outer = max((p for o in members[pl.index] for p in o.world_polygons()), key=vo.polygon_area)
            outlines[members[pl.index][0].name] = outer
            for x, y in outer:
                self.assertTrue(2 - 1e-6 <= x <= 218 + 1e-6 and 2 - 1e-6 <= y <= 158 + 1e-6)
        names = sorted(outlines)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                self.assertGreaterEqual(distance(outlines[a], outlines[b]), 3 - 1e-6, (a, b))

    def test_rotation_is_added_to_the_objects_own_rotation(self):
        obj = FakeObj([rect(50, 5)], 100, 100, rotation=30.0)
        pieces, members = na.build_pieces([obj])
        result = ng.nest(pieces, 40, 80, spacing=1, angles=ng.ANGLE_SETS["quarters"])    # ne tient qu'à 120° ou 300°
        self.assertEqual(result.unplaced, [])
        na.apply_result(members, result)
        rot = obj.rotation_deg
        self.assertIn(result.placements[0].angle, (90.0, 270.0))          # relatif : 30 + 90 = 120
        self.assertIn(rot, (120.0, 300.0))

    def test_image_wider_than_its_plate_stays_with_the_plate(self):
        """Une photo plus large que le dossier dépasse du contour : elle reste quand même avec sa pièce."""
        plate = FakeObj([rect(80, 150)], 0, 0, name="decoupe")
        slot = FakeObj([[(10, 20), (30, 20), (30, 23), (10, 23), (10, 20)]], 0, 0, name="fente")
        text = FakeObj([rect(30, 10)], 25, 5, name="prenom")
        image = FakeImage([rect(92, 66)], -6, 70, name="photo")             # 6 mm de chaque côté hors du dossier
        is_cut = lambda o: o in (plate, slot)  # noqa: E731
        pieces, members, _flags = na.build_pieces_with_flags([image, plate, slot, text], is_cut)
        self.assertEqual(len(pieces), 1)
        self.assertEqual(sorted(o.name for o in members[0]), ["decoupe", "fente", "photo", "prenom"])
        xs = [x for poly in pieces[0] for x, _ in poly]
        self.assertEqual((min(xs), max(xs)), (0, 80))                      # l'image ne change pas l'emprise

    def test_image_is_moved_and_turned_with_its_plate(self):
        plate = FakeObj([rect(80, 150)], 300, 10, name="decoupe")
        image = FakeImage([rect(92, 66)], 294, 80, name="photo")
        pieces, members, _flags = na.build_pieces_with_flags([plate, image], lambda o: o is plate)
        result = ng.nest(pieces, 160, 100, spacing=1, angles=ng.ANGLE_SETS["quarters"])     # ne tient qu'à 90° / 270°
        self.assertEqual(result.unplaced, [])
        before = image.world_polygons()
        na.apply_result(members, result)
        placement = result.placements[0]
        self.assertIn(placement.angle, (90.0, 270.0))
        self.assertEqual(image.rotation_deg, placement.angle)
        for (ex, ey), (gx, gy) in zip([placement.apply(p) for p in before[0]], image.world_polygons()[0]):
            self.assertAlmostEqual(gx, ex, places=6)
            self.assertAlmostEqual(gy, ey, places=6)

    def test_image_without_cut_outline_still_hosts_the_objects_it_covers(self):
        image = FakeImage([rect(60, 40)], 200, 200, name="photo")
        text = FakeObj([rect(20, 5)], 210, 210, name="legende")
        other = FakeObj([rect(30, 30)], 0, 0, name="autre")
        pieces, members, _flags = na.build_pieces_with_flags([image, text, other], lambda o: o is other)
        self.assertEqual(sorted(sorted(o.name for o in m) for m in members), [["autre"], ["legende", "photo"]])

    def test_image_on_no_plate_stays_a_piece_of_its_own(self):
        image = FakeImage([rect(60, 40)], 200, 200, name="photo")
        pieces, members, _flags = na.build_pieces_with_flags([image, FakeObj([rect(30, 30)], 0, 0, name="autre")],
                                                             lambda o: True)
        self.assertEqual(len(pieces), 2)

    def test_unplaced_groups_do_not_move(self):
        big, small = FakeObj([rect(500, 500)], 7, 8), FakeObj([rect(10, 10)], 600, 600)
        pieces, members = na.build_pieces([big, small])
        moved = na.apply_result(members, ng.nest(pieces, 100, 100))
        self.assertEqual(moved, [small])
        self.assertEqual((big.x_mm, big.y_mm), (7, 8))


from fake_qt_widgets import fake_widgets_module  # noqa: E402


def load_dialog():
    importlib.import_module("laser_studio.ui.widgets")    # son __init__ veut le vrai Qt (QSplitter…) : chargé avant
    with mock.patch.dict(sys.modules, {"PyQt6.QtWidgets": fake_widgets_module()}):
        # patch.dict remet sys.modules en l'état à la sortie : le module
        # « factice » (et son paquet) ne reste pas en cache.
        for name in ("laser_studio.ui.dialogs.nesting", "laser_studio.ui.dialogs.nesting.dialog",
                     "laser_studio.ui.widgets.spin_boxes"):
            sys.modules.pop(name, None)
        return importlib.import_module("laser_studio.ui.dialogs.nesting.dialog")


try:
    nd = load_dialog()
except ImportError:
    nd = None


@unittest.skipIf(nd is None, "ui.dialogs.nesting non importable ici")
class DialogTests(unittest.TestCase):
    def test_defaults_scope_and_round_trip(self):
        d = nd.NestingDialog(None, 400.0, 300.0, 3, 10)
        o = d.options()
        self.assertEqual((d.scope(), o["sheet_w"], o["sheet_h"], o["origin"], o["angles"], o["cell"], o["spacing"],
                          o["margin"]),
                         ("selection", 400.0, 300.0, (0.0, 0.0), ng.ANGLE_SETS["quarters"], 1.0, 2.0, 3.0))
        self.assertEqual(nd.NestingDialog(None, 400.0, 300.0, 0, 10).scope(), "all")
        d.spin_sheet_w.setValue(250)
        d.spin_spacing.setValue(4.5)
        d.combo_rotations.setCurrentIndex(d.combo_rotations.findData("none"))
        d.combo_precision.setCurrentIndex(d.combo_precision.findData(0.5))
        o2 = nd.NestingDialog(None, 400.0, 300.0, 0, 5, d.settings()).options()
        self.assertEqual((o2["sheet_w"], o2["spacing"], o2["angles"], o2["cell"]),
                         (250.0, 4.5, ng.ANGLE_SETS["none"], 0.5))

    def test_every_rotation_choice_maps_to_an_angle_set(self):
        d = nd.NestingDialog(None, 400.0, 300.0, 0, 5)
        for key in ng.ANGLE_SETS:
            d.combo_rotations.setCurrentIndex(d.combo_rotations.findData(key))
            self.assertEqual(d.options()["angles"], ng.ANGLE_SETS[key])


class WiringTests(unittest.TestCase):
    def src(self, name):
        with open(os.path.join(ROOT, name), encoding="utf-8") as f:
            return f.read().replace("\r\n", "\n")

    def test_button_method_undo_and_active_layers(self):
        ui = ui_source()
        self.assertIn('("nesting", "ui.vector_nesting", "object-group")', ui)
        self.assertIn('"nesting": self.open_nesting', self.src(os.path.join("controllers", "layout.py")))
        src = self.src(os.path.join("controllers", "layout.py"))
        body = src[src.index("def open_nesting"):src.index("def open_serial_duplicate")]
        self.assertLess(body.index("canvas.push_undo_snapshot()"), body.index("apply_result(members, result)"))
        self.assertIn("layer.enabled", body)
        self.assertIn("with self._busy():", body)              # curseur d'attente pendant le calcul


if __name__ == "__main__":
    unittest.main()
