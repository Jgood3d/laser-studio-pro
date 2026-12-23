"""Beaucoup d'objets ou de nœuds : le travail est annoncé une fois par action, pas une fois par objet, et les
calculs groupés (NumPy) donnent le même résultat que la méthode simple, paire par paire. On compte des appels,
pas des millisecondes : le résultat ne dépend pas de la machine."""
import json
import os
import random
import sys
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from laser_common.files import background_json
from laser_studio.vector import bezier_nodes, path_edit
from laser_studio.vector.bezier_nodes import Node, Subpath

try:
    from PyQt6.QtCore import QPointF, Qt
    from PyQt6.QtGui import QMouseEvent, QPainterPath, QPixmapCache
    from PyQt6.QtWidgets import QApplication, QGraphicsItem
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import (GroupObject, RasterObject, ShapeObject, SketchObject,
                                                    SvgPathObject, TextObject)
    from laser_studio.ui.vector_editor import item as item_module
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.ui.vector_editor.objects_panel import ObjectsPanel
except ImportError:  # PyQt6 manquant
    QApplication = None


def simple_crossings(sub, polylines):
    """Les croisements cherchés paire par paire (référence)."""
    parts, end, found = path_edit.pieces(sub), sub.segment_count(), []
    for u0, a, u1, b in parts:
        for line in polylines:
            for c, d in zip(line, line[1:]):
                hit = path_edit._cross_params(a, b, c, d)
                if hit:
                    found.append(u0 + (u1 - u0) * hit[0])
    for i, (u0, a, u1, b) in enumerate(parts):
        for j in range(i + 2, len(parts)):
            hit = path_edit._cross_params(a, b, parts[j][1], parts[j][3])
            if hit and not (sub.closed and i == 0 and j == len(parts) - 1):
                found += [u0 + (u1 - u0) * hit[0], parts[j][0] + (parts[j][2] - parts[j][0]) * hit[1]]
    found = [u % end for u in found] if sub.closed else [u for u in found if 1e-6 < u < end - 1e-6]
    unique = []
    for u in sorted(found):
        if not unique or u - unique[-1] > 1e-6:
            unique.append(u)
    return unique


class GroupedCalculationTests(unittest.TestCase):
    def test_crossings_match_the_simple_method(self):
        rng = random.Random(4)
        for case in range(12):
            def point(size=100):
                return rng.uniform(0, size), rng.uniform(0, size)
            nodes = [Node(*point(), handle_out=point() if rng.random() < 0.4 else None) for _ in range(14)]
            sub = Subpath(nodes, closed=case % 2 == 0)
            lines = [[point() for _ in range(6)] for _ in range(3)]
            lines += [[(-500.0, 40.0), (900.0, 41.0)], [(30.0, 0.0), (30.0, 100.0)], [(1.0, 1.0)]]
            expected, got = simple_crossings(sub, lines), path_edit.crossings(sub, lines)
            self.assertEqual(len(got), len(expected), case)
            for a, b in zip(got, expected):
                self.assertAlmostEqual(a, b, places=9)

    def test_crossings_of_almost_nothing(self):
        self.assertEqual(path_edit.crossings(Subpath([Node(0, 0)]), [[(0, 0), (1, 1)]]), [])
        self.assertEqual(path_edit.crossings(Subpath([Node(0, 0), Node(9, 0)]), []), [])

    def test_curves_are_found_like_one_by_one(self):
        rng = random.Random(5)
        curves = [tuple((rng.uniform(0, 50), rng.uniform(0, 50)) for _ in range(4)) for _ in range(20)]
        points = [bezier_nodes.point_at(rng.choice(curves), rng.random()) for _ in range(60)] + [(500.0, 500.0)]
        for point, hits in zip(points, bezier_nodes._curves_through(points, curves, 0.02)):
            expected = {}
            for k, curve in enumerate(curves):
                t, distance2 = bezier_nodes.nearest_t(curve, *point)
                if distance2 <= 0.02 ** 2:
                    expected[k] = t
            self.assertEqual(set(hits), set(expected))
            for k, t in hits.items():
                self.assertAlmostEqual(t, expected[k], places=5)


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class OneAnnouncementTests(unittest.TestCase):
    COUNT = 40

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.layers, self.document = LayersModel(), VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.canvas.set_work_area(300.0, 200.0)
        self.objects = [self.document.add(ShapeObject("Rectangle", 5, 5, x_mm=i, y_mm=i,
                                                      layer_id=self.layers.layers[0].id))
                        for i in range(self.COUNT)]
        self.announced = []
        self.canvas.selection_changed.connect(self.announced.append)

    def selected(self):
        return len(self.canvas.selected_items_vector())

    def test_select_all(self):
        self.canvas.items.select_all_active()
        self.assertEqual((self.selected(), len(self.announced)), (self.COUNT, 1))
        self.canvas.items.select_all_active()                       # rien de nouveau : rien à annoncer
        self.assertEqual(len(self.announced), 1)

    def test_remove_and_replace_what_is_selected(self):
        self.canvas.items.select_all_active()
        self.announced.clear()
        self.document.replace(self.objects[:30], [ShapeObject("Rectangle", 5, 5)])
        self.assertEqual((self.selected(), len(self.announced)), (10, 1))
        self.document.remove_all(self.objects[30:])
        self.assertEqual((self.selected(), len(self.announced), len(self.document.objects)), (0, 2, 1))

    def test_new_objects_stay_on_top(self):
        self.document.move([self.objects[0]], 1)
        self.document.add(ShapeObject("Rectangle", 5, 5))
        heights = [self.canvas.item_for(obj).zValue() for obj in self.document.objects]
        self.assertEqual(heights, sorted(heights))

    def test_the_list_updates_its_buttons_once(self):
        panel = ObjectsPanel()
        self.addCleanup(panel.deleteLater)
        panel.show_objects(self.document.objects, self.layers.get)
        calls, update = [], panel._update_buttons
        panel._update_buttons = lambda: (calls.append(1), update())
        panel.show_selection(self.objects)
        self.assertEqual((len(calls), len(panel.selected_objects())), (1, self.COUNT))
        self.assertTrue(panel.group_button.isEnabled())
        some = [self.objects[i] for i in (0, 1, 7, 39)]
        panel.show_selection(some)
        self.assertEqual({id(obj) for obj in panel.selected_objects()}, {id(obj) for obj in some})
        panel.show_objects(self.document.objects, self.layers.get)       # la liste refaite garde le choix
        self.assertEqual(len(panel.selected_objects()), 4)
        panel.show_selection([])
        self.assertEqual(panel.selected_objects(), [])


def wavy_path(count):
    path = QPainterPath()
    path.moveTo(0, 0)
    for i in range(1, count):
        path.cubicTo(i, 5, i + 0.3, -5, i + 1, i % 7)
    return path


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class DeferredSaveTests(unittest.TestCase):
    """Sauvegarde automatique : mise en forme dans un autre thread, même fichier que l'enregistrement."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_same_file_whatever_changes_afterwards(self):
        document = VectorDocument()
        svg, inside = SvgPathObject(wavy_path(50), x_mm=3), SvgPathObject(wavy_path(9))
        raster = RasterObject(settings={"contrast": 3})
        for obj in (svg, GroupObject([ShapeObject("Rectangle", 5, 5), GroupObject([inside, TextObject(text="é")])]),
                    raster, SketchObject()):
            document.add(obj)
        expected = json.dumps(document.serialize())
        with mock.patch("laser_studio.models.vector_objects.bezier_path.path_to_subpaths") as convert:
            data = document.serialize(deferred=True)
            convert.assert_not_called()                                  # rien de long dans le fil de l'interface
        svg.x_mm = 50                                                    # l'utilisateur continue pendant l'écriture
        svg._local_path_data.lineTo(100, 100)
        inside._local_path_data = QPainterPath()
        document.remove_all(document.objects[:2])
        self.assertEqual(background_json(data), expected)


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class HeavyDrawingTests(unittest.TestCase):
    """Glisser un objet lourd : ni tracé recalculé ni dessin refait à chaque image."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(LayersModel(), document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.canvas.set_work_area(300.0, 200.0)
        self.canvas.resize(600, 400)
        self.heavy = self.document.add(SvgPathObject(wavy_path(150), x_mm=50, y_mm=80))
        self.light = self.document.add(ShapeObject("Rectangle", 5, 5, x_mm=10, y_mm=10))
        self.canvas.show()
        self.app.processEvents()

    def mouse(self, kind, dx=0):
        start = self.canvas.mapFromScene(self.canvas.mm_to_scene(50, 80))
        point = QPointF(start.x() + dx, start.y())
        button = Qt.MouseButton.LeftButton
        event = QMouseEvent(kind, point, QPointF(self.canvas.viewport().mapToGlobal(point.toPoint())), button,
                            Qt.MouseButton.NoButton if kind == QMouseEvent.Type.MouseButtonRelease else button,
                            Qt.KeyboardModifier.NoModifier)
        QApplication.sendEvent(self.canvas.viewport(), event)
        self.app.processEvents()

    def modes(self):
        return [self.canvas.item_for(obj).cacheMode() for obj in (self.heavy, self.light)]

    def drag(self):
        """(tracés refaits, dessins) pendant dix images d'un glisser."""
        refreshed, drawn = [], []
        paint, refresh = item_module.VectorGraphicsItem.paint, item_module.VectorGraphicsItem.refresh
        with mock.patch.object(item_module.VectorGraphicsItem, "paint",
                               lambda item, *args: (drawn.append(item.obj), paint(item, *args))[1]), \
                mock.patch.object(item_module.VectorGraphicsItem, "refresh",
                                  lambda item: (refreshed.append(item.obj), refresh(item))[1]):
            for i in range(1, 11):
                self.mouse(QMouseEvent.Type.MouseMove, 5 * i)
        return refreshed.count(self.heavy), drawn.count(self.heavy)

    def test_the_image_is_kept_during_the_drag_only(self):
        mode, limit = QGraphicsItem.CacheMode, QPixmapCache.cacheLimit()
        self.mouse(QMouseEvent.Type.MouseButtonPress)
        refreshed, drawn = self.drag()
        self.assertEqual(refreshed, 0)
        self.assertEqual(drawn, 1)                                       # l'image gardée, puis seulement reposée
        self.assertEqual(self.modes(), [mode.DeviceCoordinateCache, mode.NoCache])
        scene_x = self.canvas.item_for(self.heavy).sceneTransform().dx()
        self.mouse(QMouseEvent.Type.MouseButtonRelease, 50)
        self.assertEqual(self.modes(), [mode.NoCache] * 2)               # couleur, thème, sélection : jamais périmés
        self.assertEqual(QPixmapCache.cacheLimit(), limit)
        self.assertGreater(self.heavy.x_mm, 50)
        self.canvas.item_for(self.heavy).refresh()                       # la place posée est la bonne
        self.assertAlmostEqual(self.canvas.item_for(self.heavy).sceneTransform().dx(), scene_x)

    def render(self):
        from PyQt6.QtGui import QImage, QPainter
        image = QImage(self.canvas.viewport().size(), QImage.Format.Format_ARGB32)
        image.fill(0)
        painter = QPainter(image)
        self.canvas.render(painter)
        painter.end()
        return image

    def test_a_very_big_path_looks_the_same_drawn_as_lines(self):
        """Plus de POLYLINE_PATH_ELEMENTS éléments : le trait part en lignes brisées (15 fois plus vite sur 100 000
        nœuds), sélectionné ou non, pour la même image à l'anticrénelage près."""
        import numpy as np

        def pixels(image):
            bits = image.constBits()
            bits.setsize(image.sizeInBytes())
            return np.frombuffer(bits, np.uint8).reshape(image.height(), image.bytesPerLine() // 4, 4).astype(int)
        big = self.document.add(SvgPathObject(wavy_path(1200), x_mm=20, y_mm=150))
        item = self.canvas.item_for(big)
        self.assertGreater(item.path().elementCount(), item_module.POLYLINE_PATH_ELEMENTS)
        self.canvas.scale(8, 8)                                  # des courbes de quelques pixels, pas d'un seul
        self.canvas.centerOn(item.mapToScene(item.path().pointAtPercent(0.5)))
        big.hidden = True
        item.refresh()
        empty = pixels(self.render())
        big.hidden = False
        item.refresh()
        for selected in (False, True):
            self.canvas.scene_obj.clearSelection()
            self.canvas.item_for(big).setSelected(selected)
            self.app.processEvents()
            lines = pixels(self.render())
            with mock.patch.object(item_module, "POLYLINE_PATH_ELEMENTS", 10 ** 9):    # drawPath de Qt
                reference = pixels(self.render())
            drawn = (np.abs(reference - empty).max(axis=2) > 0).sum()
            different = (np.abs(lines - reference).max(axis=2) > 96).sum()
            self.assertGreater(drawn, 1000, selected)
            self.assertLess(different, 0.1 * drawn, selected)          # pointes des rebroussements

    def test_a_turned_object_is_drawn_again(self):
        self.canvas.item_for(self.heavy).keep_drawing(True)
        self.heavy.rotation_deg = 90
        self.canvas.item_for(self.heavy).keep_drawing(True)
        self.assertEqual(self.modes()[0], QGraphicsItem.CacheMode.DeviceCoordinateCache)
        self.heavy.rotation_deg = 30
        self.canvas.item_for(self.heavy).keep_drawing(True)
        self.assertEqual(self.modes()[0], QGraphicsItem.CacheMode.NoCache)


if __name__ == "__main__":
    unittest.main()
