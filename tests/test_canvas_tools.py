"""Outils de la souris du canevas vectoriel (ui/vector_editor/tools/), pilotés par de vrais événements
souris et clavier sur un VectorCanvasView hors écran : dessin, dimensions au clavier, accroche,
mesure, déplacement avec grille, panoramique, édition des nœuds."""
import os
import sys
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from PyQt6.QtCore import QEvent, QPoint, QPointF, Qt
    from PyQt6.QtGui import QColor, QMouseEvent, QPainterPath
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QGraphicsSimpleTextItem
    from laser_studio.i18n import tr
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.vector_objects import ShapeObject, SvgPathObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
except ImportError:  # PyQt6 manquant
    VectorCanvasView = None

L = None if VectorCanvasView is None else Qt.MouseButton.LeftButton


@unittest.skipIf(VectorCanvasView is None, "PyQt6 non importable ici")
class CanvasToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.layers = LayersModel()
        self.canvas = VectorCanvasView(self.layers)
        self.addCleanup(self.canvas.deleteLater)
        self.canvas.resize(900, 700)
        self.canvas.show()
        self.canvas.set_work_area(300.0, 200.0)
        self.canvas.resetTransform()
        self.canvas.scale(2.0, 2.0)
        self.app.processEvents()
        self.layer = self.layers.layers[0].id
        self.vp = self.canvas.viewport()

    def at(self, x_mm, y_mm):
        p = self.canvas.mapFromScene(self.canvas.mm_to_scene(x_mm, y_mm))
        return QPoint(p.x(), p.y())

    def click(self, x, y, modifiers=Qt.KeyboardModifier.NoModifier):
        QTest.mousePress(self.vp, L, modifiers, self.at(x, y))
        QTest.mouseRelease(self.vp, L, modifiers, self.at(x, y))

    def move(self, x, y, buttons=Qt.MouseButton.NoButton):
        p = self.at(x, y)
        QApplication.sendEvent(self.vp, QMouseEvent(QEvent.Type.MouseMove, QPointF(p), QPointF(self.vp.mapToGlobal(p)),
                                                    Qt.MouseButton.NoButton, buttons, Qt.KeyboardModifier.NoModifier))

    def drag(self, x1, y1, x2, y2, button=None):
        button = button or L
        QTest.mousePress(self.vp, button, Qt.KeyboardModifier.NoModifier, self.at(x1, y1))
        for i in range(1, 5):
            self.move(x1 + (x2 - x1) * i / 4, y1 + (y2 - y1) * i / 4, button)
        QTest.mouseRelease(self.vp, button, Qt.KeyboardModifier.NoModifier, self.at(x2, y2))

    def type(self, text):
        for ch in text:
            QTest.keyClick(self.canvas, ch)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)

    def last(self):
        return self.canvas.objects[-1]

    def test_rectangle_in_three_points_and_by_dimensions(self):
        self.canvas.set_draw_tool("rect3", self.layer)
        self.click(60, 120)
        self.click(90, 120)                                     # base de 30 mm
        self.drag(80, 120, 80, 135)                             # profondeur tirée : 15 mm
        rect = self.last()
        self.assertAlmostEqual(rect.width_mm, 30.0, delta=0.6)
        self.assertAlmostEqual(rect.height_mm, 15.0, delta=0.6)
        self.click(150, 150)
        self.type("30x20")
        self.assertEqual((self.last().width_mm, self.last().height_mm), (30.0, 20.0))

    def test_typed_dimensions_lock_what_is_typed(self):
        """Lot 3 : une cote tapée est verrouillée, la souris donne les autres ; Tab passe à la suivante."""
        self.canvas.set_draw_tool("rect3", self.layer)
        self.click(60, 60)
        self.move(100, 60)
        for ch in "4cm":
            QTest.keyClick(self.canvas, ch)
        QTest.keyClick(self.canvas, Qt.Key.Key_Tab)             # la hauteur devient la cote active
        self.assertTrue(self.canvas.drawing.label.item.text().splitlines()[0].split("   ")[-1].startswith("["))
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # largeur seule : la base, vers le curseur
        self.move(80, 90)
        self.click(80, 90)                                      # profondeur : celle de la souris
        self.assertAlmostEqual(self.last().width_mm, 40.0, delta=0.01)
        self.assertAlmostEqual(self.last().height_mm, 30.0, delta=0.6)
        self.click(150, 150)
        for ch in "40\t25":
            QTest.keyClick(self.canvas, Qt.Key.Key_Tab if ch == "\t" else ch)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # les deux : le rectangle droit
        self.assertEqual((self.last().width_mm, self.last().height_mm), (40.0, 25.0))

    def test_polyline_and_measure_take_a_typed_length_and_angle(self):
        from laser_studio.vector.bezier_path import path_to_subpaths
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(40, 40)
        self.type("50")                                         # longueur seule : l'angle du curseur (0°)
        self.move(90, 80)
        for ch in "30x90":
            QTest.keyClick(self.canvas, ch)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # Entrée sans cote : le tracé est terminé
        sub, = path_to_subpaths(self.last().world_path())
        xy = [(round(n.x, 1), round(n.y, 1)) for n in sub.nodes]
        self.assertEqual(xy[:2], [(40.0, 40.0), (90.0, 40.0)])
        self.assertEqual(xy[2][0], 90.0)
        self.assertAlmostEqual(abs(xy[2][1] - 40.0), 30.0, delta=0.01)

        self.canvas.set_draw_tool("measure", self.layer)
        self.click(10, 10)
        self.type("1in+25.4")
        texts = [it.text() for it in self.canvas.measure.labels if isinstance(it, QGraphicsSimpleTextItem)]
        self.assertTrue(texts and texts[0].startswith("50.80"))

    def test_preview_turns_red_outside_the_plate(self):
        from laser_studio.ui.vector_editor.tools.drawing import OUTSIDE_COLOR
        self.canvas.set_draw_tool("rect", self.layer)
        self.click(20, 20)
        self.move(60, 50)
        self.assertNotEqual(self.canvas.drawing.preview_item.pen().color(), QColor(OUTSIDE_COLOR))
        self.move(320, 50)                                      # le plateau fait 300 mm
        self.assertEqual(self.canvas.drawing.preview_item.pen().color(), QColor(OUTSIDE_COLOR))

    def handle(self, key):
        p = self.canvas.mapFromScene(self.canvas.frame.handles[key].pos())
        return QPoint(p.x(), p.y())

    def drag_px(self, start, end, modifiers=Qt.KeyboardModifier.NoModifier):
        QTest.mousePress(self.vp, L, modifiers, start)
        for i in range(1, 5):
            p = start + (end - start) * (i / 4)
            event = QMouseEvent(QEvent.Type.MouseMove, QPointF(p), QPointF(self.vp.mapToGlobal(p)),
                                Qt.MouseButton.NoButton, L, modifiers)
            QApplication.sendEvent(self.vp, event)
        QTest.mouseRelease(self.vp, L, modifiers, end)

    def test_transform_frame_resizes_and_rotates(self):
        """Lot 4 : poignées de taille (le côté opposé reste en place) et de rotation, une étape d'annulation."""
        rect = ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=50)
        self.canvas.add_object(rect)
        self.canvas.select_objects([rect])
        self.assertEqual(len(self.canvas.frame.handles), 10)              # 8 tailles, rotation, ancrage
        before = rect.world_path().boundingRect()
        self.drag_px(self.handle((1, 1)), self.at(110, 70))     # coin haut droit : +20 mm vers la droite
        after = rect.world_path().boundingRect()
        self.assertAlmostEqual(after.left(), before.left(), delta=0.01)
        self.assertAlmostEqual(after.width(), 60.0, delta=0.6)
        self.assertAlmostEqual(after.height(), 20.0, delta=0.01)
        self.canvas.document.undo()
        rect = self.canvas.objects[-1]
        self.assertAlmostEqual(rect.world_path().boundingRect().width(), 40.0, delta=0.01)

        self.canvas.select_objects([rect])
        self.drag_px(self.handle((1, 0)), self.at(100, 60), Qt.KeyboardModifier.AltModifier)   # Alt : du centre
        box = rect.world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 60.0, delta=0.6)
        self.assertAlmostEqual(box.center().x(), before.center().x(), delta=0.01)

        self.drag_px(self.handle("rotate"), self.at(box.center().x() + 30, box.center().y()),
                     Qt.KeyboardModifier.ShiftModifier)                             # quart de tour, par 15°
        self.assertAlmostEqual(rect.rotation_deg, 270.0, delta=0.01)                 # horaire = -90°
        self.assertAlmostEqual(rect.world_path().boundingRect().center().x(), box.center().x(), delta=0.01)

    def test_frame_skew_typed_values_and_pivot(self):
        """Ctrl + milieu d'un côté : inclinaison ; un nombre tapé pendant le geste fixe la valeur ; le point
        d'ancrage se déplace et sert de centre de rotation."""
        rect = ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=50)
        self.canvas.add_object(rect)
        self.canvas.select_objects([rect])
        ctrl = Qt.KeyboardModifier.ControlModifier
        self.drag_px(self.handle((0, 1)), self.at(90, 70), ctrl)       # haut tiré de 20 mm vers la droite
        skewed, = self.canvas.objects
        self.assertEqual(skewed.kind, "svg_path")
        box = skewed.world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 60.0, delta=0.8)
        self.assertAlmostEqual(box.height(), 20.0, delta=0.05)
        self.canvas.document.undo()
        rect = self.canvas.objects[0]
        self.canvas.select_objects([rect])
        start = self.handle((1, 0))
        QTest.mousePress(self.vp, L, Qt.KeyboardModifier.NoModifier, start)
        p = start + QPoint(30, 0)
        QApplication.sendEvent(self.vp, QMouseEvent(QEvent.Type.MouseMove, QPointF(p), QPointF(self.vp.mapToGlobal(p)),
                                                    Qt.MouseButton.NoButton, L, Qt.KeyboardModifier.NoModifier))
        for ch in "55":
            QTest.keyClick(self.canvas, ch)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)                  # Entrée termine le geste
        QTest.mouseRelease(self.vp, L, Qt.KeyboardModifier.NoModifier, p)
        self.assertAlmostEqual(rect.world_path().boundingRect().width(), 55.0, delta=0.01)
        self.canvas.document.undo()
        rect = self.canvas.objects[0]
        self.canvas.select_objects([rect])
        self.drag_px(self.handle("pivot"), self.at(50, 50))             # ancrage sur le coin bas gauche
        self.assertAlmostEqual(self.canvas.frame.pivot[0], 50.0, delta=0.5)
        self.drag_px(self.handle("rotate"), self.at(50, 100), Qt.KeyboardModifier.ShiftModifier)
        corner = rect.world_path().boundingRect()
        self.assertAlmostEqual(corner.top(), 50.0, delta=0.6)             # tourné autour du coin, pas du centre
        self.assertAlmostEqual(corner.left(), 50.0 - 20 * 0.7071, delta=0.8)

    def test_angled_guide_iso_grid_and_equal_spacing(self):
        """Lot 5 : un point s'accroche à un guide incliné ; la grille isométrique cale le déplacement ; une
        troisième pièce se place au même écart que les deux autres."""
        self.canvas.document.set_guide(-1, ("a", 0.0, 0.0, 45.0))
        pos, snapped = self.canvas.snap.snap(self.canvas.mm_to_scene(50.5, 49.5))
        x, y = self.canvas.scene_to_mm(pos)
        self.assertTrue(snapped)
        self.assertAlmostEqual(x, y, delta=0.05)                        # sur la diagonale
        self.canvas.document.set_guides([])
        self.canvas.set_snap_enabled(True)
        self.canvas.set_snap_step(10.0)
        self.canvas.set_grid_kind("iso")
        self.assertAlmostEqual(self.canvas.grid_point(4.0, 9.0)[0], 5.0)
        self.canvas.set_snap_enabled(False)
        a = self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=20, y_mm=20)).obj
        self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=40, y_mm=20))
        c = self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=80, y_mm=20)).obj
        self.canvas.snap.set_kind("align", True)
        self.drag(85, 25, 65.4, 25)                                     # écart voulu : 10 mm après b, c en 60
        self.assertAlmostEqual(c.x_mm, 60.0, delta=0.05)
        self.assertEqual(a.x_mm, 20)

    def test_locked_object_is_not_clicked_nor_framed(self):
        rect = ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=50)
        self.canvas.add_object(rect)
        rect.locked = True
        self.canvas.document.notify_changed([rect])
        self.click(70, 60)
        self.assertEqual(self.canvas.selected_items_vector(), [])
        self.canvas.select_objects([rect])                     # choisi dans la liste : pas de cadre
        self.assertEqual(self.canvas.frame.handles, {})

    def test_snap_to_midpoint_guide_and_alignment_while_moving(self):
        """Lot 5 : le trait s'accroche au milieu d'un côté et à un guide ; un objet déplacé s'aligne."""
        from laser_studio.vector.bezier_path import path_to_subpaths
        self.canvas.add_object(ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=50))
        self.canvas.document.add_guide("v", 150.0)
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(70.8, 50.6)                                  # près du milieu du bas
        self.click(150.9, 100.0)                                # près du guide
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        sub, = path_to_subpaths(self.last().world_path())
        self.assertEqual((round(sub.nodes[0].x, 6), round(sub.nodes[0].y, 6)), (70.0, 50.0))
        self.assertAlmostEqual(sub.nodes[1].x, 150.0, places=6)
        self.canvas.set_draw_tool(None)
        self.drag(150, 170, 320, 170)                           # guide rendu hors du plateau : retiré
        self.assertEqual(self.canvas.document.guides, [])
        self.canvas.document.set_guides([["h", 12], ["x", 3]])  # projet : une entrée illisible est ignorée
        self.assertEqual(self.canvas.document.guides, [("h", 12.0)])

        other = ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=150, y_mm=150)
        self.canvas.add_object(other)
        self.drag(155, 155, 95.6, 125)                          # son bord gauche près du bord droit du rectangle
        self.assertAlmostEqual(other.x_mm, 90.0, places=6)

    def test_shape_modes(self):
        """Lot 6 : rectangle 2 coins, fente, étoile, cercles 2 et 3 points, arc 3 points ; la lettre retapée
        passe au mode suivant."""
        from laser_studio.models.vector_objects import ShapeObject as Shape
        from laser_studio.vector.bezier_path import path_to_subpaths
        self.canvas.set_draw_tool("rect", self.layer)
        self.drag(20, 20, 50, 40)
        self.assertEqual((round(self.last().width_mm, 1), round(self.last().height_mm, 1)), (30.0, 20.0))
        self.canvas.set_draw_tool("slot", self.layer)
        self.click(100, 100)
        self.click(140, 100)
        self.click(120, 105)                                    # largeur : deux fois 5 mm
        box = self.last().world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 50.0, delta=0.6)
        self.assertAlmostEqual(box.height(), 10.0, delta=0.6)
        self.assertAlmostEqual(self.last().corner_radius_mm, 5.0, delta=0.3)
        self.canvas.set_draw_tool("star", self.layer)
        self.drag(200, 100, 200, 120)
        self.assertEqual((self.last().shape_type, self.last().sides), (Shape.STAR, 5))
        self.canvas.set_draw_tool("circle3", self.layer)
        for x, y in ((150, 150), (170, 170), (190, 150)):
            self.click(x, y)
        box = self.last().world_path().boundingRect()
        self.assertAlmostEqual(box.center().x(), 170.0, delta=0.6)
        self.assertAlmostEqual(box.width(), 40.0, delta=1.0)
        self.canvas.set_draw_tool("arc3", self.layer)
        for x, y in ((20, 150), (60, 150), (40, 170)):
            self.click(x, y)
        sub, = path_to_subpaths(self.last().world_path())
        self.assertFalse(sub.closed)
        self.assertAlmostEqual(self.last().world_path().boundingRect().top(), 150.0, delta=0.6)
        self.assertAlmostEqual(self.last().world_path().boundingRect().bottom(), 170.0, delta=0.6)
        asked = []
        self.canvas.tool_requested.connect(asked.append)
        self.canvas.set_draw_tool("circle", self.layer)
        self.key(Qt.Key.Key_C)
        self.assertEqual(asked, ["circle2"])

    def test_polyline_and_bezier_point_by_point(self):
        """Trait et Courbe : un point par clic, Entrée termine ; la courbe passe en édition de ses nœuds."""
        from laser_studio.vector.bezier_path import path_to_subpaths
        self.canvas.set_draw_tool("polyline", self.layer)
        for x, y in ((40, 40), (70, 60), (100, 40)):
            self.click(x, y)
        self.click(100, 40)                                     # même point (double-clic) : ignoré
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        line = self.last()
        self.assertIsInstance(line, SvgPathObject)
        sub, = path_to_subpaths(line.world_path())
        self.assertEqual(len(sub.nodes), 3)
        self.assertFalse(sub.closed)
        self.assertTrue(all(n.handle_out is None for n in sub.nodes))   # droites
        self.assertAlmostEqual(sub.nodes[1].x, 70.0, delta=0.6)
        self.assertAlmostEqual(sub.nodes[1].y, 60.0, delta=0.6)

        self.canvas.set_draw_tool("bezier", self.layer)
        for x, y in ((40, 120), (70, 150), (100, 120)):
            self.click(x, y)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        sub, = path_to_subpaths(self.last().world_path())
        self.assertIsNotNone(sub.nodes[1].handle_in)            # nœud lissé, avec ses poignées
        self.assertFalse(self.canvas.nodes.active)              # comme le trait : l'outil reste actif
        self.assertEqual(self.canvas.draw_tool, "bezier")
        self.assertEqual(len(self.canvas.objects), 2)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)          # retour à la sélection, la courbe choisie
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # Entrée : ses nœuds
        self.assertTrue(self.canvas.nodes.active)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # Entrée à nouveau : sortie
        self.assertFalse(self.canvas.nodes.active)

    def test_enter_cycles_drawing_selection_and_nodes(self):
        """Entrée termine le tracé, puis revient à la sélection (l'objet tracé choisi), puis ouvre ses nœuds,
        puis revient à la sélection, et ainsi de suite."""
        tools = []
        self.canvas.draw_tool_changed.connect(tools.append)
        self.canvas.set_draw_tool("polyline", self.layer)
        for x, y in ((40, 40), (70, 60), (100, 40)):
            self.click(x, y)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # tracé terminé, l'outil reste
        self.assertEqual(self.canvas.draw_tool, "polyline")
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # sélection
        self.assertIsNone(self.canvas.draw_tool)
        self.assertEqual(tools[-1], None)                       # la barre suit
        self.assertEqual([it.obj for it in self.canvas.items.selected()], [self.last()])
        for active in (True, False, True):
            QTest.keyClick(self.canvas, Qt.Key.Key_Return)
            self.assertEqual(self.canvas.nodes.active, active)

    def test_enter_opens_the_nodes_of_a_drawn_shape(self):
        """Rectangle, cercle : Entrée revient à la sélection, puis ouvre ses nœuds (la forme devient un tracé)."""
        self.canvas.set_draw_tool("rect3", self.layer)
        self.click(100, 100)
        self.click(130, 100)
        self.drag(120, 100, 120, 120)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # sélection
        self.assertIsNone(self.canvas.draw_tool)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # nœuds
        self.assertTrue(self.canvas.nodes.active)
        self.assertIsInstance(self.last(), SvgPathObject)
        self.assertEqual(len(self.canvas.nodes.subpaths[0].nodes), 4)
        self.canvas.nodes.exit()
        self.canvas.set_draw_tool("circle", self.layer)
        self.drag(200, 100, 210, 100)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertTrue(self.canvas.nodes.active)               # un cercle garde ses courbes
        self.assertTrue(all(n.handle_out is not None for n in self.canvas.nodes.subpaths[0].nodes))

    def test_nodes_button_on_a_union_keeps_its_curves(self):
        """Union d'un trait et d'une courbe : le bouton Nœuds la change en tracé, courbes comprises."""
        from laser_studio.controllers.vector_editor import VectorEditorController
        from laser_studio.vector.bezier_path import path_to_subpaths
        editor = VectorEditorController(self.canvas.document, self.canvas, self.canvas.layer_manager,
                                        machine=None, dialogs=None)
        self.canvas.set_draw_tool("polyline", self.layer)
        for x, y in ((20, 20), (60, 15), (70, 50), (40, 40), (20, 20)):
            self.click(x, y)
        self.canvas.set_draw_tool("bezier", self.layer)
        for x, y in ((30, 30), (50, 90), (90, 80), (60, 30), (30, 30)):
            self.click(x, y)
        self.canvas.set_draw_tool(None)
        for item in self.canvas.items.all():
            item.setSelected(True)
        editor.grouping.group_selection("union")
        self.canvas.scene_obj.clearSelection()
        self.canvas.item_for(self.last()).setSelected(True)
        editor.grouping.flatten_selection()                     # « Aplatir en tracé » : un groupe garde ses objets
        editor.choose_draw_tool("nodes")
        self.assertTrue(self.canvas.nodes.active)
        subs = path_to_subpaths(self.last().world_path())
        self.assertEqual(len(subs), 1)
        self.assertLess(len(subs[0].nodes), 10)                 # pas des dizaines de petits points
        self.assertGreaterEqual(sum(1 for n in subs[0].nodes if n.handle_out is not None), 3)

    def test_click_on_the_first_point_closes_the_shape(self):
        from laser_studio.vector.bezier_path import path_to_subpaths
        for tool in ("polyline", "bezier"):
            self.canvas.set_draw_tool(tool, self.layer)
            for x, y in ((40, 40), (70, 60), (100, 40), (40, 40)):
                self.click(x, y)
            sub, = path_to_subpaths(self.last().world_path())
            self.assertTrue(sub.closed)
            self.assertEqual(len(sub.nodes), 3)
        self.assertEqual(len(self.canvas.objects), 2)

    def test_drawing_shows_its_points_and_follows_the_cursor(self):
        """Survol sans bouton : l'aperçu suit le curseur ; les points posés sont montrés, le premier en bleu (et
        l'aperçu fermé) quand le curseur est dessus."""
        self.assertTrue(self.vp.hasMouseTracking())
        self.canvas.set_draw_tool("bezier", self.layer)
        for x, y in ((40, 40), (70, 60), (100, 40)):
            self.click(x, y)
        tool = self.canvas.path_draw
        self.assertEqual(tool.overlay.nodes.count(), 3)
        self.assertGreater(tool.overlay.handles.count(), 0)    # poignées de la courbe
        self.move(120, 80)
        end = tool.preview_item.path().currentPosition()
        self.assertAlmostEqual(end.x(), self.canvas.mm_to_scene(120, 80).x(), delta=2)
        self.move(40, 40)
        self.assertEqual(tool.overlay.chosen.count(), 1)
        self.assertEqual(tool.overlay.nodes.count(), 2)

    def test_close_shape_from_the_menu(self):
        from laser_studio.controllers.vector_editor import VectorEditorController
        from laser_studio.i18n import tr
        from PyQt6.QtWidgets import QMenu
        from laser_studio.ui.vector_editor.context_menu import add_selection_entries
        from laser_studio.vector.bezier_path import path_to_subpaths

        def build_context_menu(canvas, selected, _click):          # liste complète, celle de la recherche (F3)
            menu = QMenu()
            self.addCleanup(menu.deleteLater)
            add_selection_entries(menu, canvas, selected)
            return menu
        editor = VectorEditorController(self.canvas.document, self.canvas, self.canvas.layer_manager,
                                        machine=None, dialogs=None)
        commands = editor.commands()
        self.canvas.command_requested.connect(lambda name: commands[name]())
        self.canvas.set_draw_tool("polyline", self.layer)
        for x, y in ((40, 40), (70, 60), (100, 40)):
            self.click(x, y)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.canvas.set_draw_tool(None)
        item = self.canvas.item_for(self.last())
        item.setSelected(True)
        menu = build_context_menu(self.canvas, [item], (0.0, 0.0))
        next(a for a in menu.actions() if a.text() == tr("vector.close_path")).trigger()
        sub, = path_to_subpaths(self.last().world_path())
        self.assertTrue(sub.closed)
        self.assertEqual(len(sub.nodes), 3)
        menu = build_context_menu(self.canvas, [self.canvas.item_for(self.last())], (0.0, 0.0))
        self.assertNotIn(tr("vector.close_path"), [a.text() for a in menu.actions()])   # déjà fermée
        self.canvas.document.undo()
        self.assertFalse(path_to_subpaths(self.last().world_path())[0].closed)

    def test_circle_in_one_gesture_and_escape(self):
        self.canvas.set_draw_tool("circle", self.layer)
        self.drag(200, 100, 210, 100)                           # centre, puis rayon de 10 mm
        self.assertAlmostEqual(self.last().width_mm, 20.0, delta=1.0)
        count = len(self.canvas.objects)
        self.click(250, 150)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)          # tracé commencé : annulé, outil gardé
        self.assertEqual((len(self.canvas.objects), self.canvas.draw_tool), (count, "circle"))
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)          # rien en cours : retour à la sélection
        self.assertIsNone(self.canvas.draw_tool)

    def test_polygon_from_its_centre(self):
        from laser_studio.vector import arrange
        self.canvas.set_draw_tool("polygon", self.layer)
        self.drag(200, 100, 200, 110)                           # centre, puis un sommet à 10 mm
        obj = self.last()
        self.assertEqual((obj.shape_type, obj.sides), ("Polygone Régulier", 6))
        self.assertAlmostEqual(obj.width_mm, 20.0, delta=1.0)
        left, bottom, right, top = arrange.group_bounds([obj])
        self.assertAlmostEqual((left + right) / 2, 200.0, delta=0.5)        # hexagone : centré sur le 1er point
        self.assertAlmostEqual((bottom + top) / 2, 100.0, delta=0.5)
        self.assertAlmostEqual(top - bottom, 20.0, delta=1.0)               # un sommet en haut, un en bas

    def test_drawing_snaps_to_existing_corners(self):
        self.canvas.add_object(ShapeObject("Rectangle", 30, 20, layer_id=self.layer, x_mm=20, y_mm=20))
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(50.6, 40.4)                                  # près du coin (50, 40)
        self.click(90, 40)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        line = self.last()
        self.assertEqual((round(line.x_mm, 3), round(line.y_mm, 3)), (50.0, 40.0))

    def test_measure_keeps_its_annotation(self):
        self.canvas.set_draw_tool("measure", self.layer)
        self.click(10, 10)
        self.click(40, 50)
        texts = [it.text() for it in self.canvas.measure.labels if isinstance(it, QGraphicsSimpleTextItem)]
        self.assertEqual([t.split(" mm")[0] for t in texts], ["50.00"])        # 30 × 40 → 50 mm
        self.canvas.set_draw_tool(None)
        self.assertEqual(len(self.canvas.measure.labels), 2)                   # trait + texte, gardés
        self.canvas.measure.clear_labels()
        self.assertEqual(self.canvas.measure.labels, [])

    def test_drag_moves_the_selection_on_the_grid(self):
        self.canvas.add_object(ShapeObject("Rectangle", 30, 20, layer_id=self.layer, x_mm=20, y_mm=20))
        moved = []
        self.canvas.object_moved.connect(moved.append)
        self.canvas.set_snap_enabled(True)
        self.canvas.set_snap_step(5.0)
        self.drag(30, 30, 43.7, 32.1)
        rect = self.last()
        self.assertEqual((rect.x_mm % 5.0, rect.y_mm % 5.0), (0.0, 0.0))
        self.assertEqual(moved, [rect])
        self.assertEqual(len(self.canvas.document._undo_stack), 1)

    @property
    def outline(self):
        """Un calque sans remplissage (marquage ou découpe) : seul le trait est cliquable."""
        return next(layer.id for layer in self.layers.layers if layer.mode != "engrave_fill")

    def test_an_outline_is_grabbed_and_moved_from_its_inside(self):
        """Contour sans remplissage (marquage, découpe) : saisi en cliquant dedans, pas seulement sur le trait."""
        item = self.canvas.add_object(ShapeObject("Rectangle", 40, 30, layer_id=self.outline, x_mm=50, y_mm=50))
        x0, y0 = item.obj.x_mm, item.obj.y_mm
        self.assertIsNone(self.canvas.object_at(self.at(70, 65)))               # rien de cliquable au centre
        self.assertIs(self.canvas.object_enclosing(self.at(70, 65)), item)
        self.move(70, 65)
        self.assertEqual(self.vp.cursor().shape(), Qt.CursorShape.SizeAllCursor)
        self.drag(70, 65, 80, 70)
        self.assertAlmostEqual(item.obj.x_mm - x0, 10.0, delta=0.6)
        self.assertAlmostEqual(abs(item.obj.y_mm - y0), 5.0, delta=0.6)
        self.assertEqual(len(self.canvas.document._undo_stack), 1)

    def test_the_smallest_outline_around_the_pointer_is_grabbed(self):
        big = self.canvas.add_object(ShapeObject("Rectangle", 120, 90, layer_id=self.outline, x_mm=20, y_mm=20))
        small = self.canvas.add_object(ShapeObject("Rectangle", 20, 20, layer_id=self.outline, x_mm=60, y_mm=50))
        self.assertIs(self.canvas.object_enclosing(self.at(70, 60)), small)
        self.assertIs(self.canvas.object_enclosing(self.at(30, 30)), big)

    def test_a_trait_still_wins_over_an_inside(self):
        outer = self.canvas.add_object(ShapeObject("Rectangle", 100, 80, layer_id=self.outline, x_mm=20, y_mm=20))
        inner = self.canvas.add_object(ShapeObject("Rectangle", 20, 20, layer_id=self.outline, x_mm=60, y_mm=50))
        self.assertIs(self.canvas.object_at(self.at(60, 60)), inner)            # sur le trait de l'objet intérieur
        self.click(60, 60)
        self.assertEqual([it.obj for it in self.canvas.items.selected()], [inner.obj])
        self.assertIsNotNone(outer)

    def test_a_contour_covering_most_of_the_plate_is_not_grabbed_inside(self):
        """Un grand contour (la planche) laisse le cadre de sélection partir de son intérieur."""
        self.canvas.add_object(ShapeObject("Rectangle", 280, 180, layer_id=self.outline, x_mm=10, y_mm=10))
        self.assertIsNone(self.canvas.object_enclosing(self.at(150, 100)))

    def test_an_open_path_is_not_grabbed_inside(self):
        path = QPainterPath()
        path.moveTo(0, 0)
        path.lineTo(30, 0)
        path.lineTo(30, 30)
        item = self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.outline,
                                                    x_mm=50, y_mm=50))
        self.assertIsNone(self.canvas.object_enclosing(self.at(60, 70)))
        self.assertIsNotNone(item)

    def test_middle_button_pans_the_view(self):
        bar = self.canvas.horizontalScrollBar()
        before = bar.value()
        self.drag(150, 100, 140, 100, button=Qt.MouseButton.MiddleButton)
        self.assertGreater(bar.value(), before)

    def test_node_edit_moves_adds_and_removes_points(self):
        path = QPainterPath()
        path.addRect(0, 0, 20, 10)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        item = self.canvas.item_for(self.last())
        item.setSelected(True)
        self.assertTrue(self.canvas.nodes.enter())
        self.assertTrue(self.canvas.nodes.active)

        nodes = self.canvas.nodes

        def handles():
            return [(pi, vi) for pi, sub in enumerate(nodes.subpaths) for vi in range(len(sub.nodes))]

        def mm(h):
            return self.canvas.scene_to_mm(nodes.node_scene_point(*h))

        count = len(handles())
        a, b = mm(handles()[1]), mm(handles()[2])
        QTest.mouseDClick(self.vp, L, Qt.KeyboardModifier.NoModifier, self.at((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
        self.assertEqual(len(handles()), count + 1)             # sommet ajouté sur le segment
        x, y = mm(handles()[0])
        self.drag(x, y, x - 4, y - 3)                           # (contour fermé : sommet de départ en double)
        self.assertTrue(any(abs(hx - (x - 4)) < 0.6 and abs(hy - (y - 3)) < 0.6 for hx, hy in map(mm, handles())))
        x, y = mm(handles()[2])
        QTest.mousePress(self.vp, L, Qt.KeyboardModifier.NoModifier, self.at(x, y))
        QTest.keyClick(self.canvas, Qt.Key.Key_Delete)
        QTest.mouseRelease(self.vp, L, Qt.KeyboardModifier.NoModifier, self.at(x, y))
        self.assertEqual(len(handles()), count)                 # sommet retiré
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        self.assertFalse(self.canvas.nodes.active)
        self.assertIsNone(nodes.overlay)                        # plus aucun point sur le canevas

    def test_node_edit_keeps_the_curves(self):
        path = QPainterPath()
        path.addEllipse(0, 0, 40, 20)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        obj = self.last()
        self.assertTrue(self.canvas.nodes.enter(self.canvas.item_for(obj)))
        nodes = self.canvas.nodes

        def curves():
            p = obj.local_path()
            return sum(p.elementAt(i).type == QPainterPath.ElementType.CurveToElement for i in range(p.elementCount()))

        self.assertEqual(len(nodes.subpaths[0].nodes), 4)       # les 4 nœuds de l'ellipse, pas des dizaines
        top = obj.world_path().pointAtPercent(0.125)            # sur la courbe, entre deux nœuds
        before = obj.world_path().boundingRect()
        QTest.mouseDClick(self.vp, L, Qt.KeyboardModifier.NoModifier, self.at(top.x(), top.y()))
        self.assertEqual((len(nodes.subpaths[0].nodes), curves()), (5, 5))  # nœud ajouté, courbe intacte
        after = obj.world_path().boundingRect()
        self.assertAlmostEqual(after.width(), before.width(), delta=0.3)
        self.assertAlmostEqual(after.height(), before.height(), delta=0.3)
        x, y = self.canvas.scene_to_mm(nodes.node_scene_point(0, 0))
        self.drag(x, y, x + 5, y)
        self.assertEqual(curves(), 5)                           # le glisser d'un nœud garde les courbes

    def test_node_handles(self):
        path = QPainterPath()
        path.addEllipse(0, 0, 40, 20)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        obj = self.last()
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(obj))
        self.assertEqual(nodes.controls, [])                    # aucune poignée avant de choisir un nœud
        x, y = self.canvas.scene_to_mm(nodes.node_scene_point(0, 0))
        self.click(x, y)
        self.assertEqual(nodes.selected, {(0, 0)})
        self.assertEqual(len(nodes.controls), 4)                # ses deux poignées et celles de ses voisins
        node = nodes.subpaths[0].nodes[0]
        before_in = node.handle_in
        hx, hy = self.canvas.scene_to_mm(nodes.control_scene_point(0, 0, "out"))
        self.drag(hx, hy, hx + 3, hy + 3)                       # nœud symétrique : l'autre poignée suit
        self.assertNotEqual(node.handle_in, before_in)
        self.assertAlmostEqual(node.handle_in[0] - node.x, node.x - node.handle_out[0], places=6)
        self.assertAlmostEqual(node.handle_in[1] - node.y, node.y - node.handle_out[1], places=6)
        width = obj.world_path().boundingRect().width()
        QTest.keyClick(self.canvas, Qt.Key.Key_Delete)          # le nœud choisi, la forme gardée au mieux
        self.assertEqual(len(nodes.subpaths[0].nodes), 3)
        self.assertAlmostEqual(obj.world_path().boundingRect().width(), width, delta=width * 0.2)

    def test_several_nodes(self):
        path = QPainterPath()
        path.addRect(0, 0, 20, 10)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        obj = self.last()
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(obj))
        at = [self.canvas.scene_to_mm(nodes.node_scene_point(0, vi)) for vi in range(4)]
        xs, ys = [p[0] for p in at], [p[1] for p in at]
        left = min(xs)
        self.drag(left - 3, min(ys) - 3, left + 3, max(ys) + 3)          # cadre : les deux nœuds de gauche
        self.assertEqual({vi for _pi, vi in nodes.selected}, {i for i, p in enumerate(at) if p[0] < left + 1})
        right = next(i for i, p in enumerate(at) if p[0] > left + 1)
        self.click(*at[right], Qt.KeyboardModifier.ShiftModifier)        # Maj + clic : un de plus
        self.assertEqual(len(nodes.selected), 3)
        before = [(n.x, n.y) for n in nodes.subpaths[0].nodes]
        grabbed = next(vi for _pi, vi in nodes.selected)
        self.drag(*at[grabbed], at[grabbed][0] + 5, at[grabbed][1])     # ils bougent ensemble
        for vi, node in enumerate(nodes.subpaths[0].nodes):
            moved = 5 if (0, vi) in nodes.selected else 0
            self.assertAlmostEqual(node.x - before[vi][0], moved, delta=0.6)
        QTest.keyClick(self.canvas, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(nodes.selected), 4)                         # Ctrl+A : tous les nœuds
        QTest.keyClick(self.canvas, Qt.Key.Key_Delete)                   # plus aucun nœud : plus d'objet
        self.assertNotIn(obj, self.canvas.objects)

    def test_a_segment_is_picked_moved_and_deleted(self):
        path = QPainterPath()
        path.addRect(0, 0, 20, 10)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        obj = self.last()
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(obj))
        sub = nodes.subpaths[0]
        ends = [self.canvas.scene_to_mm(nodes.node_scene_point(0, vi)) for vi in (0, 1)]
        middle = ((ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2)
        self.click(*middle)                                              # clic sur le trait, loin des nœuds
        self.assertEqual(nodes.selected_segments, {(0, 0)})
        self.assertEqual(nodes.selected, {(0, 0), (0, 1)})
        self.assertFalse(nodes.overlay.segments.isEmpty())               # surligné
        before = [(n.x, n.y) for n in sub.nodes]
        self.drag(*middle, middle[0], middle[1] + 4)                     # le segment descend, sans sauter
        moved = [(n.y - b[1]) for n, b in zip(nodes.subpaths[0].nodes, before)]
        self.assertAlmostEqual(abs(moved[0]), 4, delta=0.6)              # (repère local : Y vers le bas)
        self.assertAlmostEqual(moved[1], moved[0], delta=0.01)           # ses deux nœuds ensemble
        self.assertAlmostEqual(moved[2], 0, delta=0.01)
        self.assertEqual(nodes.selected_segments, {(0, 0)})
        QTest.keyClick(self.canvas, Qt.Key.Key_Delete)                   # le contour s'ouvre là
        self.assertIn(obj, self.canvas.objects)
        self.assertEqual(len(nodes.subpaths), 1)
        self.assertFalse(nodes.subpaths[0].closed)
        self.assertEqual(nodes.selected_segments, set())
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        self.canvas.document.undo()                                      # une seule étape : le contour revient fermé
        from laser_studio.vector.bezier_path import path_to_subpaths
        self.assertTrue(path_to_subpaths(self.last().local_path())[0].closed)
        # Le clic suivant (autre test) ne doit pas compter comme un double-clic avec le dernier d'ici.
        QTest.qWait(QApplication.styleHints().mouseDoubleClickInterval() + 50)

    def drag_node(self, start, end, mods=Qt.KeyboardModifier.NoModifier):
        """Glisser d'un nœud : clic sans touche (Maj au clic changerait le choix), touches pendant le glisser."""
        QTest.mousePress(self.vp, L, Qt.KeyboardModifier.NoModifier, self.at(*start))
        for i in range(1, 5):
            p = self.at(start[0] + (end[0] - start[0]) * i / 4, start[1] + (end[1] - start[1]) * i / 4)
            QApplication.sendEvent(self.vp, QMouseEvent(QEvent.Type.MouseMove, QPointF(p),
                                                        QPointF(self.vp.mapToGlobal(p)), Qt.MouseButton.NoButton,
                                                        L, mods))
        QTest.mouseRelease(self.vp, L, mods, self.at(*end))
        QTest.qWait(QApplication.styleHints().mouseDoubleClickInterval() + 50)

    def test_dragged_node_snaps_and_follows_the_keys(self):
        """Accroche sur un nœud d'un autre objet, Ctrl sans accroche, Maj sur un axe, flèches au pas des objets."""
        for x in (100, 140):
            path = QPainterPath()
            path.addRect(0, 0, 20, 10)
            self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                                 x_mm=x, y_mm=100))
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(self.canvas.objects[0]))
        other = self.canvas.objects[1]
        from laser_studio.vector.snap_targets import END, object_targets
        corners = [(x, y) for x, y, kind in object_targets(other)[0] if kind == END]
        start = self.canvas.scene_to_mm(nodes.node_scene_point(0, 0))
        nodes.selected = {(0, 0)}
        nodes.rebuild_handles()
        near = self.canvas.snap.radius_mm() / 3
        goal = corners[0]
        self.drag_node(start, (goal[0] + near, goal[1] + near))           # tombe sur le coin de l'autre objet
        placed = self.canvas.scene_to_mm(nodes.node_scene_point(0, 0))
        self.assertAlmostEqual(placed[0], goal[0], places=3)
        self.assertAlmostEqual(placed[1], goal[1], places=3)
        self.canvas.document.undo()
        nodes.enter(self.canvas.item_for(self.canvas.objects[0]))
        nodes.selected = {(0, 0)}
        nodes.rebuild_handles()
        self.drag_node(start, (goal[0] + near, goal[1] + near), Qt.KeyboardModifier.ControlModifier)
        placed = self.canvas.scene_to_mm(nodes.node_scene_point(0, 0))
        self.assertGreater(abs(placed[0] - goal[0]), near / 2)              # Ctrl : pas d'accroche
        self.canvas.document.undo()
        nodes.enter(self.canvas.item_for(self.canvas.objects[0]))
        nodes.selected = {(0, 0)}
        nodes.rebuild_handles()
        self.drag_node(start, (start[0] + 7, start[1] + 1.3), Qt.KeyboardModifier.ShiftModifier)
        placed = self.canvas.scene_to_mm(nodes.node_scene_point(0, 0))
        self.assertAlmostEqual(placed[1], start[1], places=3)               # Maj : seulement à l'horizontale
        self.assertAlmostEqual(placed[0], start[0] + 7, delta=0.6)
        QTest.keyClick(self.canvas, Qt.Key.Key_Right)
        QTest.keyClick(self.canvas, Qt.Key.Key_Up, Qt.KeyboardModifier.AltModifier)
        moved = self.canvas.scene_to_mm(nodes.node_scene_point(0, 0))
        self.assertAlmostEqual(moved[0], placed[0] + 1, places=3)           # flèche : 1 mm
        self.assertAlmostEqual(moved[1], placed[1] + 0.1, places=3)         # Alt : 0,1 mm, vers le haut
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)

    def test_node_points_frame_follows_the_zoom(self):
        """Le cadre des points (marge en px à l'écran) change avec le zoom, signalé à Qt : un cadre changé en
        douce laissait l'index de la scène pointer sur un élément détruit, et l'application plantait au dessin."""
        path = QPainterPath()
        path.addRect(0, 0, 20, 10)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(self.last()))
        before = nodes.overlay.boundingRect()
        self.canvas.scale(0.25, 0.25)
        self.assertEqual(nodes.overlay.boundingRect(), before)       # jamais changé sans prepareGeometryChange
        self.canvas.viewport().repaint()
        QTest.qWait(20)
        after = nodes.overlay.boundingRect()
        self.assertGreater(after.width() - before.width(), 1)         # marge recalculée pour le nouveau zoom
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        self.canvas.viewport().repaint()

    def test_segment_menu_dissolves_and_splits(self):
        """Clic droit sur un segment : il devient le segment choisi ; Dissoudre retire ses deux nœuds ; Diviser
        ajoute des nœuds (molette : combien), validés par Entrée, annulés par Échap, sans changer la forme."""
        from laser_studio.vector.bezier_path import path_to_subpaths
        path = QPainterPath()
        path.addRect(0, 0, 30, 10)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(self.last()))
        a, b = (nodes.node_scene_point(0, vi) for vi in (0, 1))
        middle = (a + b) / 2
        self.assertTrue(nodes.pick_at(middle))
        self.assertEqual(nodes.selected_segments, {(0, 0)})
        self.assertIsNone(nodes.drag_index)                                # pas de glisser au clic droit
        self.assertTrue(nodes.start_split())
        self.assertTrue(nodes.split_wheel(120))
        self.assertTrue(nodes.split_wheel(120))
        self.assertTrue(nodes.split_wheel(-120))                           # 2 nœuds
        self.assertEqual(nodes.overlay.preview.count(), 2)
        self.assertIn("2", self.canvas.current_hint())
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)                     # annulé
        self.assertEqual((nodes.split_count, len(nodes.subpaths[0].nodes)), (0, 4))
        nodes.start_split()
        nodes.split_wheel(120)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)                     # 2 nœuds ajoutés, toujours en édition
        self.assertTrue(nodes.active)
        sub = nodes.subpaths[0]
        self.assertEqual(len(sub.nodes), 6)
        self.assertEqual(len(nodes.selected), 2)
        xs = sorted(round(sub.nodes[vi].x - sub.nodes[0].x, 3) for _pi, vi in nodes.selected)
        self.assertEqual(xs, [10.0, 20.0])                                 # le côté de 30 mm en trois
        self.assertTrue(sub.closed)
        self.canvas.document.undo()                                         # une seule étape
        self.assertEqual(len(path_to_subpaths(self.last().local_path())[0].nodes), 4)
        nodes.enter(self.canvas.item_for(self.last()))
        nodes.pick_at(middle)
        self.assertTrue(nodes.dissolve_selected_segments())                # ses deux nœuds retirés
        self.assertEqual(len(nodes.subpaths[0].nodes), 2)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)

    def edit_square(self, choose):
        """Carré de 20 mm en (100, 100) en édition des nœuds, ses coins `choose` [(x, y) mm] choisis au clic."""
        path = QPainterPath()
        path.addRect(0, 0, 20, 20)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=120))
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(self.last()))
        for n, (x, y) in enumerate(choose):
            self.click(x, y, Qt.KeyboardModifier.ShiftModifier if n else Qt.KeyboardModifier.NoModifier)
        self.assertEqual(len(nodes.selected), len(choose))
        return nodes

    def places(self):
        """Nœuds du tracé édité, en mm, arrondis (la souris tombe sur un pixel entier)."""
        nodes = self.canvas.nodes
        return {tuple(round(v) for v in self.canvas.scene_to_mm(nodes.node_scene_point(pi, vi)))
                for pi, sub in enumerate(nodes.subpaths) for vi in range(len(sub.nodes))}

    def test_blender_keys_move_slide_and_scale_the_nodes(self):
        """G suit la souris (X, Y : un axe), G G glisse le long du tracé, S rapproche ; clic ou Entrée valide en une
        étape, Échap et clic droit remettent tout en place."""
        nodes = self.edit_square([(120, 120)])
        before = self.places()
        key = lambda k: QTest.keyClick(self.canvas, k)  # noqa: E731
        key(Qt.Key.Key_G)
        self.move(150, 150)
        self.move(157, 154)
        self.assertIn((127, 124), self.places())
        key(Qt.Key.Key_X)
        self.assertIn((127, 120), self.places())
        self.assertIn("[X]", self.canvas.current_hint())
        key(Qt.Key.Key_Y)
        self.assertIn((120, 124), self.places())
        key(Qt.Key.Key_Escape)
        self.assertEqual(self.places(), before)
        self.assertTrue(nodes.active and nodes.selected)        # Échap n'a annulé que le geste
        key(Qt.Key.Key_G)
        self.move(150, 150)
        self.move(144, 151)
        key(Qt.Key.Key_G)                                       # le long du bord du haut
        self.assertIn((114, 120), self.places())
        QTest.mousePress(self.vp, Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, self.at(144, 151))
        self.assertEqual(self.places(), before)
        key(Qt.Key.Key_G)
        self.move(150, 150)
        key(Qt.Key.Key_G)
        self.click(144, 151)                                    # le clic valide
        self.assertIsNone(nodes.gesture)
        self.assertEqual(self.places(), (before - {(120, 120)}) | {(114, 120)})
        self.canvas.document.undo()
        box = self.last().world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 20.0, delta=0.01)
        self.assertTrue(self.last().world_path().contains(QPointF(119, 119)))      # une seule étape
        nodes.enter(self.canvas.item_for(self.last()))
        nodes.select_all()
        key(Qt.Key.Key_S)
        self.move(150, 110)                                     # à 40 mm du milieu, puis à 20 : moitié
        self.move(130, 110)
        self.assertIn("50", self.canvas.current_hint())
        self.assertEqual(self.places(), {(105, 105), (115, 105), (115, 115), (105, 115)})
        key(Qt.Key.Key_X)
        self.assertEqual(self.places(), {(105, 100), (115, 100), (115, 120), (105, 120)})
        key(Qt.Key.Key_Return)
        self.assertTrue(nodes.active)
        self.assertAlmostEqual(self.last().world_path().boundingRect().width(), 10.0, delta=0.6)

    def test_blender_keys_bevel_delete_dissolve_and_merge(self):
        key = lambda *a: QTest.keyClick(self.canvas, *a)  # noqa: E731
        nodes = self.edit_square([(120, 120)])
        key(Qt.Key.Key_B)
        self.move(150, 150)
        self.move(155, 150)                                     # 5 mm de part et d'autre
        self.assertEqual(len(nodes.subpaths[0].nodes), 5)
        self.assertTrue(nodes.wheel(120))
        self.assertTrue(nodes.wheel(120))                       # trois droites par coin
        self.assertIn("3", self.canvas.current_hint())
        self.assertEqual(len(nodes.subpaths[0].nodes), 7)
        key(Qt.Key.Key_Return)
        self.assertFalse(self.last().world_path().contains(QPointF(119, 119)))
        self.assertEqual(len(nodes.selected), 4)
        self.canvas.document.undo()
        self.assertTrue(self.last().world_path().contains(QPointF(119, 119)))
        self.canvas.document.remove(self.last())
        nodes.exit()

        nodes = self.edit_square([(120, 120)])                  # Ctrl+X : le contour reste fermé
        key(Qt.Key.Key_X, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual((len(nodes.subpaths[0].nodes), nodes.subpaths[0].closed), (3, True))
        key(Qt.Key.Key_X)                                       # rien de choisi : un message, pas d'outil
        self.assertTrue(nodes.active)
        self.assertEqual(self.canvas.current_hint(), tr("hint.nodes_none"))
        nodes.exit()
        self.canvas.document.remove(self.last())

        nodes = self.edit_square([(120, 120)])                  # X : le nœud part avec ses deux segments
        key(Qt.Key.Key_X)
        self.assertEqual((len(nodes.subpaths[0].nodes), nodes.subpaths[0].closed), (3, False))
        nodes.exit()
        self.canvas.document.remove(self.last())

        for where, expected in (("center", (110, 120)), ("first", (120, 120)), ("last", (100, 120))):
            nodes = self.edit_square([(120, 120), (100, 120)])
            self.assertTrue(nodes.merge(where))
            self.assertEqual(self.places(), {(100, 100), (120, 100), expected})
            nodes.exit()
            self.canvas.document.remove(self.last())

    def type_keys(self, text):
        for char in text:
            QTest.keyClick(self.canvas, char)

    def test_typed_values_drive_the_node_gestures(self):
        """G X 10, G Y -2,5, S X 0 (aligner), R 90 : exacts, sans toucher la souris."""
        nodes = self.edit_square([(120, 120)])

        def exact():
            return sorted(tuple(round(v, 4) for v in p) for p in nodes.selected_positions())
        self.type_keys("gx10")
        self.assertIn("X 10", self.canvas.current_hint())
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertEqual(exact(), [(130.0, 120.0)])
        self.type_keys("gy-2,5")
        QTest.keyClick(self.canvas, Qt.Key.Key_Backspace)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertEqual(exact(), [(130.0, 118.0)])
        self.click(120, 100, Qt.KeyboardModifier.ShiftModifier)
        self.type_keys("sx0")
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertEqual(exact(), [(125.0, 100.0), (125.0, 118.0)])
        self.type_keys("r90")
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertEqual(exact(), [(116.0, 109.0), (134.0, 109.0)])
        self.assertTrue(nodes.active)

    def test_rotation_follows_the_mouse_counterclockwise(self):
        nodes = self.edit_square([(120, 120)])
        nodes.select_all()
        QTest.keyClick(self.canvas, Qt.Key.Key_R)
        self.assertIsNone(self.canvas.draw_tool)                # pas l'outil Rectangle
        self.move(140, 110)
        self.move(131, 131)                                     # 45° vers le haut
        self.click(131, 131)
        self.assertIn((110, 124), self.places())
        self.assertIn((124, 110), self.places())

    def test_extrude_link_and_separate(self):
        from laser_studio.vector.bezier_nodes import Node, Subpath
        from laser_studio.vector import path_ops
        like = ShapeObject("Rectangle", 1, 1, layer_id=self.layer)
        self.canvas.add_object(path_ops.subpaths_object([Subpath([Node(100, 100), Node(120, 100)])], like))
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(self.last()))
        self.click(120, 100)
        QTest.keyClick(self.canvas, Qt.Key.Key_E)
        self.assertEqual(len(nodes.subpaths[0].nodes), 3)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)          # le nœud ajouté disparaît
        self.assertEqual(self.places(), {(100, 100), (120, 100)})
        self.assertEqual(len(nodes.selected), 1)
        QTest.keyClick(self.canvas, Qt.Key.Key_E)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # pas bougé : rien d'ajouté
        self.assertEqual(len(nodes.subpaths[0].nodes), 2)
        self.type_keys("ey20")
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertEqual(self.places(), {(100, 100), (120, 100), (120, 120)})
        QTest.keyClick(self.canvas, Qt.Key.Key_F)               # un seul nœud choisi : son tracé se ferme
        self.assertTrue(nodes.subpaths[0].closed)
        self.assertEqual(len(nodes.selected_segments), 1)
        QTest.keyClick(self.canvas, Qt.Key.Key_P)               # ce segment part dans un objet à lui
        self.assertTrue(nodes.active)
        self.assertEqual(len(self.canvas.objects), 2)
        box = self.last().world_path().boundingRect()
        self.assertEqual([round(v) for v in (box.left(), box.top(), box.right(), box.bottom())], [100, 100, 120, 120])
        self.assertFalse(nodes.subpaths[0].closed)
        self.canvas.document.undo()                             # une étape
        self.assertEqual(len(self.canvas.objects), 1)

    def test_linked_split_and_proportional_keys(self):
        nodes = self.edit_square([])
        self.move(110, 100)                                     # sur le bord du bas
        QTest.keyClick(self.canvas, Qt.Key.Key_L)
        self.assertEqual(len(nodes.selected), 4)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        QTest.keyClick(self.canvas, Qt.Key.Key_R, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(nodes.split_count, 1)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertIn((110, 100), self.places())
        QTest.keyClick(self.canvas, Qt.Key.Key_O)               # les voisins à 10 mm suivent à moitié, à 20 mm
        nodes.proportional_radius = 20.0
        self.type_keys("gy-8")
        self.assertEqual(self.places(), {(110, 92), (100, 96), (120, 96), (100, 120), (120, 120)})
        self.assertTrue(nodes.wheel(-120))
        self.assertLess(nodes.proportional_radius, 20.0)
        self.assertIsNotNone(nodes.overlay.circle)
        QTest.keyClick(self.canvas, Qt.Key.Key_O)               # plus que le nœud choisi
        self.assertEqual(self.places(), {(110, 92), (100, 100), (120, 100), (100, 120), (120, 120)})
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)
        self.assertEqual(self.places(), {(110, 100), (100, 100), (120, 100), (100, 120), (120, 120)})

    def test_an_edit_during_a_node_gesture_starts_from_the_real_path(self):
        """Un bouton cliqué pendant G abandonne le geste : l'annulation ne garde pas une position provisoire."""
        nodes = self.edit_square([(120, 120)])
        before = self.places()
        QTest.keyClick(self.canvas, Qt.Key.Key_G)
        self.move(150, 150)
        self.move(160, 160)
        nodes.set_node_kind("smooth")
        self.assertIsNone(nodes.gesture)
        self.assertEqual(self.places(), before)
        QTest.keyClick(self.canvas, Qt.Key.Key_G)
        self.move(150, 150)
        self.move(160, 160)
        nodes.exit()                                            # sortir aussi
        self.assertAlmostEqual(self.last().world_path().boundingRect().left(), 100.0, delta=0.5)
        self.assertIsNone(nodes.gesture)

    def test_properties_show_and_align_the_chosen_nodes(self):
        from unittest import mock
        from laser_studio.ui.vector_editor.properties_panel import MIXED_COLOR, VectorPropertiesPanel
        from laser_studio.ui.vector_editor.tab import VectorEditorTab
        tab = VectorEditorTab(self.canvas)
        self.addCleanup(tab.deleteLater)
        w = tab.properties_widgets
        VectorPropertiesPanel(w, self.layers, self.canvas, mock.Mock())
        path = QPainterPath()
        path.addRect(0, 0, 20, 10)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(self.last()))
        nodes.selected = {(0, 0), (0, 1)}                      # le bas du rectangle : même Y, X différents
        nodes.rebuild_handles()
        (x0, y0), (x1, _y1) = nodes.selected_positions()
        self.assertAlmostEqual(w.x.value(), x0, places=2)      # le premier nœud
        self.assertAlmostEqual(w.y.value(), y0, places=2)
        self.assertIn(MIXED_COLOR, w.x.styleSheet())           # X différents : en rouge
        self.assertEqual(w.y.styleSheet(), "")                  # Y alignés : normal
        self.assertFalse(w.rotation.isEnabled())
        w.x.setValue(x0 + 3)                                    # tous prennent ce X
        self.assertEqual([round(x, 3) for x, _y in nodes.selected_positions()], [round(x0 + 3, 3)] * 2)
        self.assertEqual(w.x.styleSheet(), "")
        nodes.exit()                                            # retour aux propriétés de l'objet
        self.assertTrue(w.rotation.isEnabled())

    def test_a_big_path_stays_quick(self):
        # Un tracé importé peut avoir des dizaines de milliers de nœuds : un seul élément dessine tous les points,
        # et Ctrl+A (qui montrait toutes les poignées en temps quadratique) reste immédiat.
        path = QPainterPath()
        path.moveTo(0, 0)
        for i in range(1, 10000):
            path.cubicTo(i * 0.01, 1, i * 0.01 + 0.005, 1, i * 0.01 + 0.01, 0)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=10, y_mm=10))
        nodes = self.canvas.nodes
        start = time.monotonic()
        nodes.enter(self.canvas.item_for(self.last()))
        nodes.select_all()
        self.assertLess(time.monotonic() - start, 3.0)
        self.assertEqual(len(nodes.overlay.chosen), 10000)
        self.assertEqual(self.canvas.scene_obj.items().count(nodes.overlay), 1)

    # -- touches de modification (tools/modifiers.py)

    def drag_with(self, x1, y1, x2, y2, mods):
        QTest.mousePress(self.vp, L, mods, self.at(x1, y1))
        p = self.at(x2, y2)
        QApplication.sendEvent(self.vp, QMouseEvent(QEvent.Type.MouseMove, QPointF(p), QPointF(self.vp.mapToGlobal(p)),
                                                    Qt.MouseButton.NoButton, L, mods))
        QTest.mouseRelease(self.vp, L, mods, p)

    def test_shift_keeps_segments_on_15_degree_steps(self):
        from laser_studio.vector.bezier_path import path_to_subpaths
        shift = Qt.KeyboardModifier.ShiftModifier
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(40, 40)
        self.click(80, 42, shift)                               # presque horizontal : horizontal
        self.click(83, 90, shift)                               # presque vertical : vertical
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        a, b, c = path_to_subpaths(self.last().world_path())[0].nodes
        self.assertAlmostEqual(b.y, a.y, delta=1e-6)
        self.assertAlmostEqual(c.x, b.x, delta=0.05)

    def test_magnetic_grid_places_the_points_and_ctrl_frees_them(self):
        from laser_studio.vector.bezier_path import path_to_subpaths
        self.canvas.set_snap_enabled(True)
        self.canvas.set_snap_step(5.0)
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(41.4, 38.6)                                  # -> (40, 40)
        self.click(63.1, 71.8, Qt.KeyboardModifier.ControlModifier)   # Ctrl : pas d'accroche
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        a, b = path_to_subpaths(self.last().world_path())[0].nodes
        self.assertEqual((round(a.x, 6), round(a.y, 6)), (40, 40))
        self.assertNotEqual(round(b.x, 3) % 5, 0)

    def test_shift_makes_a_circle_and_alt_draws_from_the_centre(self):
        self.canvas.set_draw_tool("ellipse", self.layer)
        self.drag(100, 100, 140, 110)
        self.assertAlmostEqual(self.last().width_mm, 40.0, delta=1.0)
        self.assertAlmostEqual(self.last().height_mm, 10.0, delta=1.0)
        self.drag_with(100, 50, 140, 60, Qt.KeyboardModifier.ShiftModifier)
        circle = self.last()
        self.assertAlmostEqual(circle.width_mm, 40.0, delta=1.0)
        self.assertAlmostEqual(circle.height_mm, circle.width_mm, places=6)
        self.drag_with(200, 100, 220, 110, Qt.KeyboardModifier.AltModifier)   # depuis le centre
        ellipse = self.last()
        self.assertAlmostEqual(ellipse.width_mm, 40.0, delta=1.0)
        self.assertAlmostEqual(ellipse.x_mm + ellipse.width_mm / 2, 200.0, delta=0.5)

    def test_alt_draws_a_circle_from_its_edge(self):
        self.canvas.set_draw_tool("circle", self.layer)
        self.drag_with(100, 100, 120, 100, Qt.KeyboardModifier.AltModifier)   # diamètre entre les deux points
        circle = self.last()
        self.assertAlmostEqual(circle.width_mm, 20.0, delta=0.5)
        self.assertAlmostEqual(circle.x_mm, 100.0, delta=0.5)

    def test_polygon_turns_with_the_cursor(self):
        from laser_studio.vector.bezier_path import path_to_subpaths
        self.canvas.set_draw_tool("polygon", self.layer)
        self.drag(200, 100, 210, 100)                           # un sommet à droite du centre
        nodes = path_to_subpaths(self.last().world_path())[0].nodes
        self.assertTrue(any(abs(n.x - 210) < 0.6 and abs(n.y - 100) < 0.6 for n in nodes))

    def test_shift_squares_the_rectangle(self):
        self.canvas.set_draw_tool("rect3", self.layer)
        self.click(40, 40)
        self.click(80, 40)                                      # base de 40 mm
        self.drag_with(60, 50, 60, 55, Qt.KeyboardModifier.ShiftModifier)
        rect = self.last()
        self.assertAlmostEqual(rect.height_mm, rect.width_mm, places=6)

    def test_shift_drags_along_one_axis_and_alt_leaves_a_copy(self):
        self.canvas.add_object(ShapeObject("Rectangle", 30, 20, layer_id=self.layer, x_mm=20, y_mm=20))
        rect = self.last()
        self.drag_with(30, 30, 60, 34, Qt.KeyboardModifier.ShiftModifier)
        self.assertAlmostEqual(rect.y_mm, 20.0, places=6)               # sur l'axe X seulement
        self.assertAlmostEqual(rect.x_mm, 50.0, delta=0.6)
        self.drag_with(60, 30, 60, 80, Qt.KeyboardModifier.AltModifier)
        self.assertEqual(len(self.canvas.objects), 2)                   # une copie reste en place
        copy = [o for o in self.canvas.objects if o is not rect][0]
        self.assertAlmostEqual(copy.x_mm, rect.x_mm, places=6)
        self.assertGreater(rect.y_mm, copy.y_mm + 40)
        self.canvas.document.undo()
        self.assertEqual(len(self.canvas.objects), 1)

    def test_alt_click_picks_the_object_underneath_in_turn(self):
        alt = Qt.KeyboardModifier.AltModifier
        self.canvas.add_object(ShapeObject("Rectangle", 40, 40, layer_id=self.layer, x_mm=10, y_mm=10))
        self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=25, y_mm=25))
        below, above = self.canvas.objects                              # hors du pivot, au centre du cadre
        self.click(28, 27)
        self.assertEqual([i.obj for i in self.canvas.items.selected()], [above])
        self.click(28, 27, alt)
        self.assertEqual([i.obj for i in self.canvas.items.selected()], [below])
        self.click(28, 27, alt)                                         # en boucle
        self.assertEqual([i.obj for i in self.canvas.items.selected()], [above])
        self.assertEqual(len(self.canvas.objects), 2)                   # un clic sans glisser : pas de copie

    def test_shift_click_adds_and_removes_from_the_selection(self):
        shift = Qt.KeyboardModifier.ShiftModifier
        for x in (20, 80):
            self.canvas.add_object(ShapeObject("Rectangle", 20, 20, layer_id=self.layer, x_mm=x, y_mm=20))
        self.click(30, 30)
        self.click(90, 30, shift)
        self.assertEqual(len(self.canvas.items.selected()), 2)
        self.click(90, 30, shift)                                       # sans déplacer : retiré
        self.assertEqual(len(self.canvas.items.selected()), 1)
        self.assertEqual(self.canvas.document._undo_stack, [])          # de simples clics : rien à annuler

    # -- contrat commun des outils (tools/base.py)

    def key(self, key, modifiers=Qt.KeyboardModifier.NoModifier):
        QTest.keyClick(self.canvas, key, modifiers)

    def test_every_tool_answers_escape_the_same_way(self):
        """Échap : le geste commencé est annulé (l'outil reste), puis retour à la sélection."""
        for tool in ("rect", "polygon", "circle", "ellipse", "polyline", "bezier", "measure"):
            with self.subTest(tool=tool):
                self.canvas.set_draw_tool(tool, self.layer)
                self.click(50, 50)
                self.assertTrue(self.canvas.gesture_in_progress())
                self.key(Qt.Key.Key_Escape)
                self.assertFalse(self.canvas.gesture_in_progress())
                self.assertEqual(self.canvas.draw_tool, tool)
                self.key(Qt.Key.Key_Escape)
                self.assertIsNone(self.canvas.draw_tool)
        self.assertEqual(self.canvas.objects, [])

    def test_backspace_and_ctrl_z_remove_the_last_point(self):
        self.canvas.set_draw_tool("polyline", self.layer)
        for x, y in ((40, 40), (70, 60), (100, 40)):
            self.click(x, y)
        self.key(Qt.Key.Key_Backspace)
        self.key(Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(len(self.canvas.path_draw.points), 1)
        self.key(Qt.Key.Key_Backspace)
        self.assertFalse(self.canvas.gesture_in_progress())
        self.assertEqual(self.canvas.objects, [])
        self.canvas.set_draw_tool("rect3", self.layer)              # rectangle : la base redevient à placer
        self.click(40, 40)
        self.click(80, 40)
        self.assertIsNotNone(self.canvas.drawing.base_p1)
        self.key(Qt.Key.Key_Backspace)
        self.assertIsNone(self.canvas.drawing.base_p1)
        self.assertEqual(self.canvas.drawing.phase, "p1")

    def test_right_click_finishes_a_path_and_cancels_a_shape(self):
        right = Qt.MouseButton.RightButton
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(40, 40)
        self.click(80, 60)
        QTest.mousePress(self.vp, right, Qt.KeyboardModifier.NoModifier, self.at(90, 90))
        self.assertEqual(len(self.canvas.objects), 1)              # tracé terminé, l'outil reste
        self.assertEqual(self.canvas.draw_tool, "polyline")
        self.canvas.set_draw_tool("circle", self.layer)
        self.click(150, 100)
        QTest.mousePress(self.vp, right, Qt.KeyboardModifier.NoModifier, self.at(160, 100))
        self.assertFalse(self.canvas.gesture_in_progress())
        self.assertEqual(self.canvas.draw_tool, "circle")
        QTest.mousePress(self.vp, right, Qt.KeyboardModifier.NoModifier, self.at(160, 100))
        self.assertIsNone(self.canvas.draw_tool)                   # rien en cours : sélection
        self.assertEqual(len(self.canvas.objects), 1)

    def test_double_click_finishes_a_path(self):
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(40, 40)
        self.click(80, 60)
        QTest.mouseDClick(self.vp, L, Qt.KeyboardModifier.NoModifier, self.at(120, 40))
        self.assertFalse(self.canvas.gesture_in_progress())
        self.assertEqual(len(self.canvas.objects), 1)

    def test_escape_clears_the_selection_then_the_nodes(self):
        self.canvas.add_object(ShapeObject("Rectangle", 20, 20, layer_id=self.layer, x_mm=40, y_mm=40))
        item = self.canvas.item_for(self.last())
        item.setSelected(True)
        self.key(Qt.Key.Key_Escape)
        self.assertEqual(self.canvas.items.selected(), [])
        path = QPainterPath()
        path.moveTo(0, 0)
        path.lineTo(20, 0)
        path.lineTo(20, 20)
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=100, y_mm=100))
        nodes = self.canvas.nodes
        nodes.enter(self.canvas.item_for(self.last()))
        nodes.select_all()
        self.key(Qt.Key.Key_Escape)                                # les nœuds choisis d'abord
        self.assertTrue(nodes.active)
        self.assertEqual(nodes.selected, set())
        self.key(Qt.Key.Key_Escape)                                # puis la sortie
        self.assertFalse(nodes.active)

    def test_tool_letters(self):
        asked, commands = [], []
        self.canvas.tool_requested.connect(asked.append)
        self.canvas.command_requested.connect(commands.append)
        for key in (Qt.Key.Key_R, Qt.Key.Key_P, Qt.Key.Key_C, Qt.Key.Key_E, Qt.Key.Key_L, Qt.Key.Key_B,
                    Qt.Key.Key_M, Qt.Key.Key_N, Qt.Key.Key_V, Qt.Key.Key_T):
            self.key(key)
        self.assertEqual(asked, ["rect", "polygon", "circle", "ellipse", "polyline", "bezier", "measure", "nodes",
                                 "select"])
        self.assertEqual(commands, ["text"])
        self.key(Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(commands, ["text", "copy"])               # Ctrl+C reste « copier »
        self.canvas.set_draw_tool("polyline", self.layer)
        self.click(40, 40)
        self.key(Qt.Key.Key_R)                                     # pendant un tracé : pas de changement
        self.assertEqual(len(asked), 9)

    def test_hint_follows_the_tool_and_its_step(self):
        hints = []
        self.canvas.hint_changed.connect(hints.append)
        self.canvas.set_draw_tool("rect3", self.layer)
        from laser_studio.i18n import tr
        self.assertEqual(hints[-1], tr("hint.rect3_1"))               # quelle que soit la langue (Copr : anglais)
        self.click(40, 40)
        self.click(80, 40)
        self.assertEqual(hints[-1], self.canvas.drawing.hint())
        QTest.keyClick(self.canvas, "1")
        self.assertIn("[", self.canvas.drawing.label.item.text())  # la cote active est montrée près du curseur
        self.assertIn("1", self.canvas.drawing.label.item.text())
        self.canvas.set_draw_tool(None)
        self.assertEqual(hints[-1], self.canvas.current_hint())

    def test_modify_tool_trims_rounds_and_offsets(self):
        """Lot 7 : outil Modifier (K). Ajuster retire le morceau entre deux croisements, le congé arrondit au rayon
        tapé, le décalage se règle à la souris ; chaque clic est une étape d'annulation, l'outil reste actif."""
        from laser_studio.vector import path_ops
        from laser_studio.vector.bezier_nodes import Node, Subpath
        rect = self.canvas.add_object(ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=50)).obj
        line = path_ops.subpaths_object([Subpath([Node(70, 40), Node(70, 80)])], rect)
        self.canvas.add_object(line)
        QTest.keyClick(self.canvas, "k")
        self.app.processEvents()
        self.assertEqual(self.canvas.draw_tool, None)          # la lettre passe par le contrôleur (tool_requested)
        self.canvas.set_draw_tool("trim", self.layer)
        self.move(55, 50)                                       # survol du bas, à gauche de la droite
        self.assertFalse(self.canvas.modify.preview.path().isEmpty())
        self.click(55, 50)
        trimmed = self.canvas.objects[-1]
        box = trimmed.world_path().boundingRect()
        self.assertAlmostEqual(box.left(), 70.0, delta=0.05)    # la moitié gauche du rectangle est partie
        self.assertEqual(self.canvas.draw_tool, "trim")
        self.canvas.document.undo()
        self.assertEqual(self.canvas.objects[0].world_path().boundingRect().left(), 50.0)
        self.canvas.set_draw_tool("fillet", self.layer)
        QTest.keyClick(self.canvas, "3")
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)          # rayon gardé pour les clics suivants
        self.assertEqual(self.canvas.modify.values["fillet"], 3.0)
        self.click(50, 70)                                      # coin haut gauche
        rounded = [o for o in self.canvas.objects if o is not line][0]
        self.assertFalse(rounded.world_path().contains(QPointF(50.3, 69.7)))
        self.canvas.set_draw_tool("offset", self.layer)
        self.click(90, 60)                                      # le bord droit du rectangle arrondi
        self.move(95, 60)                                       # 5 mm à l'extérieur
        self.click(95, 60)
        box = self.canvas.objects[-1].world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 50.0, delta=0.8)

    def test_scissors_cut_a_line_and_open_a_closed_outline(self):
        """Ciseaux (S) : un clic coupe un trait en deux objets (le plus court est sélectionné), ouvre un contour
        fermé au point cliqué ; une étape d'annulation par coupe ; l'outil reste actif."""
        from laser_studio.vector import path_ops
        from laser_studio.vector.bezier_nodes import Node, Subpath
        like = ShapeObject("Rectangle", 1, 1, layer_id=self.layer)
        self.canvas.add_object(path_ops.subpaths_object([Subpath([Node(20, 20), Node(80, 20)])], like))
        self.canvas.set_draw_tool("scissors", self.layer)
        self.assertEqual(self.canvas.draw_tool, "scissors")
        self.move(30, 20)
        self.assertFalse(self.canvas.modify.preview.path().isEmpty())      # le trait de coupe s'affiche
        self.click(30, 20)
        self.assertEqual(len(self.canvas.objects), 2)
        widths = sorted(o.world_path().boundingRect().width() for o in self.canvas.objects)
        self.assertAlmostEqual(widths[0], 10.0, delta=0.1)
        self.assertAlmostEqual(widths[1], 50.0, delta=0.1)
        selected = self.canvas.items.selected()
        self.assertEqual(len(selected), 1)                      # le morceau le plus court, prêt pour Suppr
        self.assertAlmostEqual(selected[0].obj.world_path().boundingRect().width(), 10.0, delta=0.1)
        self.assertEqual(self.canvas.draw_tool, "scissors")
        self.click(20, 20)                                      # sur une extrémité : rien à couper
        self.assertEqual(len(self.canvas.objects), 2)
        self.canvas.document.undo()
        self.assertEqual(len(self.canvas.objects), 1)
        self.assertAlmostEqual(self.canvas.objects[0].world_path().boundingRect().width(), 60.0, delta=0.1)
        self.canvas.add_object(ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=60))
        self.click(70, 60)                                      # milieu du bord bas du rectangle
        self.assertEqual(len(self.canvas.objects), 2)           # le trait, et le rectangle ouvert (pas coupé en deux)
        opened = self.canvas.objects[-1]
        self.assertFalse(path_ops.world_subpaths(opened)[0].closed)

    def test_scissors_second_cut_selects_the_piece_between_the_two_cuts(self):
        """Ciseaux : après la seconde coupe, le morceau compris entre les deux coupes est déjà un objet à part,
        sélectionné (Suppr), même s'il est plus long qu'un bout ; un groupe coupé ne sélectionne que le morceau
        issu de la coupe."""
        from laser_studio.models.vector_objects import GroupObject
        from laser_studio.vector import boolean_ops, path_ops
        from laser_studio.vector.bezier_nodes import Node, Subpath
        like = ShapeObject("Rectangle", 1, 1, layer_id=self.layer)
        self.canvas.add_object(path_ops.subpaths_object([Subpath([Node(20, 20), Node(80, 20)])], like))
        self.canvas.set_draw_tool("scissors", self.layer)
        self.click(25, 20)                                      # un bout de 5 mm
        self.click(75, 20)                                      # l'autre bout de 5 mm : le milieu fait 50 mm
        self.assertEqual(len(self.canvas.objects), 3)
        selected = self.canvas.items.selected()
        self.assertEqual(len(selected), 1)
        self.assertAlmostEqual(selected[0].obj.world_path().boundingRect().width(), 50.0, delta=0.1)
        self.canvas.document.remove(selected[0].obj)
        self.assertEqual(len(self.canvas.objects), 2)           # les deux bouts restent
        for o in list(self.canvas.objects):
            self.canvas.document.remove(o)
        a = ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=60)
        b = ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=50, y_mm=100)
        self.canvas.add_object(GroupObject([a, b], operation=boolean_ops.GROUP))
        self.click(60, 60)
        self.click(80, 60)                                      # la partie coupée du premier rectangle
        self.assertEqual(len(self.canvas.objects), 3)           # plus de groupe : un objet par tracé
        selected = self.canvas.items.selected()
        self.assertEqual(len(selected), 1)
        self.assertAlmostEqual(selected[0].obj.world_path().boundingRect().width(), 20.0, delta=0.1)

    def test_scissors_keep_the_holes_with_their_shape(self):
        """Ciseaux : seul le contour coupé se sépare ; ses trous restent avec lui, les autres contours du tracé
        restent ensemble, et les autres objets d'un groupe ne changent pas."""
        from laser_studio.models.vector_objects import GroupObject
        from laser_studio.vector import boolean_ops, path_ops

        def plate(x):
            path = QPainterPath()
            path.setFillRule(Qt.FillRule.OddEvenFill)
            path.addRect(x, 0, 40, 40)
            path.addRect(x + 15, 15, 10, 10)
            return path

        def holed(obj, x, y):
            around = obj.world_path().boundingRect().contains(QPointF(x, y))
            return around and not obj.world_path().contains(QPointF(x, y))

        path = plate(0)
        path.addPath(plate(60))
        self.canvas.add_object(SvgPathObject(local_path_data=path, source_tag="g", layer_id=self.layer,
                                             x_mm=20, y_mm=60))
        self.canvas.set_draw_tool("scissors", self.layer)
        self.click(30, 20)                                      # ouvre la première plaque
        counts = sorted(len(path_ops.world_subpaths(o)) for o in self.canvas.objects)
        self.assertEqual(counts, [2, 2])                        # chaque plaque avec son trou
        self.assertTrue(all(holed(o, 40, 40) or holed(o, 100, 40) for o in self.canvas.objects))
        self.click(50, 20)                                      # seconde coupe : le morceau entre les deux
        self.assertEqual(sorted(len(path_ops.world_subpaths(o)) for o in self.canvas.objects), [1, 2, 2])
        chosen = self.canvas.items.selected()
        self.assertEqual(len(chosen), 1)
        self.assertAlmostEqual(chosen[0].obj.world_path().boundingRect().width(), 20.0, delta=0.1)
        for o in list(self.canvas.objects):
            self.canvas.document.remove(o)

        holed_plate = SvgPathObject(local_path_data=plate(0), source_tag="g", layer_id=self.layer, x_mm=20, y_mm=60)
        shape = ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=90, y_mm=20)
        group = GroupObject([holed_plate, shape], operation=boolean_ops.GROUP)
        group.x_mm += 10                                        # déplacé depuis le groupement
        self.canvas.add_object(group)
        self.click(50, 20)
        self.assertEqual(len(self.canvas.objects), 2)
        self.assertEqual(sum(isinstance(o, ShapeObject) for o in self.canvas.objects), 1)     # toujours une forme
        self.canvas.document.undo()
        self.assertEqual(len(self.canvas.objects), 1)
        self.assertAlmostEqual(self.canvas.objects[0].world_path().boundingRect().left(), 30.0, delta=0.01)

    def test_scissors_shift_click_removes_the_segment_up_to_the_node_or_crossing(self):
        """Ciseaux + Maj : le segment cliqué part jusqu'au nœud ou au croisement le plus proche de chaque côté ;
        rien n'est sélectionné ensuite ; une étape d'annulation."""
        from laser_studio.vector import path_ops
        from laser_studio.vector.bezier_nodes import Node, Subpath
        shift = Qt.KeyboardModifier.ShiftModifier
        like = ShapeObject("Rectangle", 1, 1, layer_id=self.layer)
        self.canvas.add_object(path_ops.subpaths_object(
            [Subpath([Node(20, 20), Node(50, 20), Node(50, 50)])], like))      # deux segments
        self.canvas.set_draw_tool("scissors", self.layer)
        self.click(30, 20, shift)                               # le premier segment, jusqu'au nœud (50, 20)
        self.assertEqual(len(self.canvas.objects), 1)
        box = self.canvas.objects[0].world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 0.0, delta=0.1)     # il ne reste que le segment vertical
        self.assertAlmostEqual(box.height(), 30.0, delta=0.1)
        self.assertEqual(self.canvas.items.selected(), [])
        self.click(50, 35, shift)                               # le dernier segment : l'objet disparaît
        self.assertEqual(len(self.canvas.objects), 0)
        self.canvas.document.undo()
        self.assertEqual(len(self.canvas.objects), 1)
        self.canvas.document.undo()
        self.assertAlmostEqual(self.canvas.objects[0].world_path().boundingRect().width(), 30.0, delta=0.1)
        for o in list(self.canvas.objects):
            self.canvas.document.remove(o)
        self.canvas.add_object(path_ops.subpaths_object([Subpath([Node(20, 20), Node(80, 20)])], like))
        self.canvas.add_object(path_ops.subpaths_object([Subpath([Node(50, 10), Node(50, 40)])], like))
        self.click(30, 20, shift)                               # une seule ligne : retirée jusqu'au croisement
        widths = sorted(round(o.world_path().boundingRect().width(), 1) for o in self.canvas.objects)
        self.assertEqual(widths, [0.0, 30.0])                   # le trait vertical, et la moitié droite

    def test_region_mode_fills_the_cell_closed_by_crossing_lines(self):
        """Modifier › Région : un clic dans la case fermée par quatre traits qui se croisent y crée sa forme."""
        from laser_studio.vector import path_ops
        from laser_studio.vector.bezier_nodes import Node, Subpath
        like = ShapeObject("Rectangle", 1, 1, layer_id=self.layer)
        for (x0, y0), (x1, y1) in (((40, 50), (80, 50)), ((40, 60), (80, 60)), ((50, 40), (50, 70)),
                                   ((70, 40), (70, 70))):
            self.canvas.add_object(path_ops.subpaths_object([Subpath([Node(x0, y0), Node(x1, y1)])], like))
        self.canvas.set_draw_tool("region", self.layer)
        self.move(60, 55)
        self.assertFalse(self.canvas.modify.preview.path().isEmpty())
        self.click(60, 55)
        self.assertEqual(len(self.canvas.objects), 5)
        box = self.canvas.objects[-1].world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 20.0, delta=0.3)
        self.assertAlmostEqual(box.height(), 10.0, delta=0.3)
        self.click(45, 55)                                      # case ouverte : rien
        self.assertEqual(len(self.canvas.objects), 5)

    def test_box_direction_lasso_and_tab(self):
        """Lot 8 : cadre de gauche à droite = objets contenus, de droite à gauche = objets touchés ; Alt + glisser
        dans le vide : lasso ; Tab passe à l'objet suivant."""
        a = self.canvas.add_object(ShapeObject("Rectangle", 20, 20, layer_id=self.layer, x_mm=20, y_mm=20)).obj
        b = self.canvas.add_object(ShapeObject("Rectangle", 20, 20, layer_id=self.layer, x_mm=60, y_mm=20)).obj
        locked = ShapeObject("Rectangle", 5, 5, layer_id=self.layer, x_mm=30, y_mm=60)
        locked.locked = True
        self.canvas.add_object(locked)

        def chosen():
            return [item.obj for item in self.canvas.selected_items_vector()]
        self.drag(10, 10, 70, 70)                               # vers la droite : seul a est entièrement dedans
        self.assertEqual(chosen(), [a])
        self.canvas.scene_obj.clearSelection()
        self.drag(70, 10, 10, 70)                               # vers la gauche : b est touché aussi
        self.assertEqual(sorted(map(id, chosen())), sorted(map(id, [a, b])))
        self.canvas.scene_obj.clearSelection()
        alt = Qt.KeyboardModifier.AltModifier
        QTest.mousePress(self.vp, L, alt, self.at(55, 10))
        for x, y in ((90, 10), (90, 50), (55, 50)):
            p = self.at(x, y)
            QApplication.sendEvent(self.vp, QMouseEvent(QEvent.Type.MouseMove, QPointF(p),
                                                        QPointF(self.vp.mapToGlobal(p)), Qt.MouseButton.NoButton,
                                                        L, alt))
        QTest.mouseRelease(self.vp, L, alt, self.at(55, 50))
        self.assertEqual(chosen(), [b])                         # le lasso entoure b
        self.assertTrue(all(o.x_mm in (20, 60) for o in (a, b)))   # rien n'a bougé ni été copié
        self.assertEqual(len(self.canvas.objects), 3)
        got = []
        self.canvas.command_requested.connect(got.append)
        QTest.keyClick(self.canvas, Qt.Key.Key_Tab)
        self.assertEqual(got, ["select_next"])

    def test_text_typed_on_the_canvas(self):
        """Lot 9 : outil Texte, on clique puis on tape ; les lettres d'outils et Espace vont au texte, Entrée
        termine, l'outil reste actif."""
        typed = []
        self.canvas.text_typed.connect(lambda text, x, y: typed.append((text, round(x), round(y))))
        self.canvas.set_draw_tool("text", self.layer)
        self.click(40, 60)
        self.assertTrue(self.canvas.text_typing.in_progress())
        for ch in "Le rv":                                      # « r » et « v » : pas d'outil Rectangle / Sélection
            QTest.keyClick(self.canvas, ch)
        QTest.keyClick(self.canvas, Qt.Key.Key_Return)
        self.assertEqual(typed, [("Le rv", 40, 60)])
        self.assertEqual(self.canvas.draw_tool, "text")
        self.click(80, 60)
        QTest.keyClick(self.canvas, Qt.Key.Key_Escape)          # rien de tapé : rien de créé
        self.assertEqual(len(typed), 1)
        self.assertFalse(self.canvas.text_typing.in_progress())

    def test_tabs_placed_moved_and_removed_by_mouse(self):
        """Lot 9 : Modifier › Pont. Un clic sur un contour pose un pont, le glisser le déplace, un clic dessus le
        retire ; le G-Code coupe autour (gcode/vector.contour_preview), et le pont suit l'objet déplacé."""
        from laser_studio.gcode.vector import contour_preview
        from laser_studio.models.layer_modes import MODE_CUT
        from laser_studio.models.vector_objects import VectorObject
        from laser_studio.vector.layer_data import extract_vector_layer_data
        cut = next(layer for layer in self.layers.layers if layer.mode == MODE_CUT)
        rect = self.canvas.add_object(ShapeObject("Rectangle", 40, 20, layer_id=cut.id, x_mm=50, y_mm=50)).obj
        self.canvas.set_draw_tool("tab", self.layer)
        self.click(60, 50)
        (x, y), = rect.world_tab_points()
        self.assertAlmostEqual(x, 60.0, delta=0.6)
        self.assertAlmostEqual(y, 50.0, delta=0.01)                 # sur le bord du bas
        self.drag(60, 50, 75, 49)
        (x, y), = rect.world_tab_points()
        self.assertAlmostEqual(x, 75.0, delta=0.6)
        self.assertAlmostEqual(y, 50.0, delta=0.01)                 # reste sur le contour
        data = extract_vector_layer_data(self.canvas.objects, self.layers)
        (_layer, paths), = [entry for entry in contour_preview(data) if entry[0]["mode"] == MODE_CUT]
        self.assertEqual(len(paths), 1)                             # le contour s'ouvre au pont
        self.assertNotEqual(paths[0][0], paths[0][-1])
        copy = VectorObject.from_dict(rect.to_dict())               # enregistré avec le projet
        rect.x_mm += 10
        self.assertAlmostEqual(rect.world_tab_points()[0][0], 85.0, delta=0.6)
        self.assertEqual(copy.tab_points, rect.tab_points)
        self.click(85, 50)
        self.assertEqual(rect.world_tab_points(), [])

    def test_space_held_pans_the_view(self):
        bar = self.canvas.horizontalScrollBar()
        before = bar.value()
        QTest.keyPress(self.canvas, Qt.Key.Key_Space)
        self.move(150, 100)
        self.move(140, 100)
        QTest.keyRelease(self.canvas, Qt.Key.Key_Space)
        self.assertGreater(bar.value(), before)
        self.assertFalse(self.canvas.moving.space_held)

if __name__ == "__main__":
    unittest.main()

