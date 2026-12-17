"""Groupe ouvert (double-clic) et édition directe des nœuds d'un objet d'un groupe : le groupe survit à la
conversion d'une forme, à Annuler, à l'enregistrement et aux objets dessinés ; le reste du dessin est estompé."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import QEvent, QPointF, Qt
    from PyQt6.QtGui import QMouseEvent, QPainterPath
    from PyQt6.QtWidgets import QApplication

    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import GroupObject, ShapeObject, SvgPathObject, TextObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.vector import boolean_ops
except ImportError:
    VectorEditorController = None


def path(x, y=50):
    """Rectangle 20 × 10 en tracé : de (x, y - 10) à (x + 20, y), le Y local descend."""
    outline = QPainterPath()
    outline.addRect(0, 0, 20, 10)
    return SvgPathObject(local_path_data=outline, source_tag="g", layer_id="L1", x_mm=x, y_mm=y)


def rect(x, y=80):
    return ShapeObject("Rectangle", 20, 10, layer_id="L1", x_mm=x, y_mm=y)


def kinds(objects):
    return [(obj.operation, kinds(obj.children)) if isinstance(obj, GroupObject) else obj.kind for obj in objects]


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class OpenGroupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.document = VectorDocument()
        layers = LayersModel()
        self.canvas = VectorCanvasView(layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.canvas.resize(600, 600)
        self.editor = VectorEditorController(self.document, self.canvas, layers, MachineConfig(), dialogs=None)
        self.canvas.nodes_mode_changed.connect(self.editor.on_nodes_mode_changed)       # comme builder.py
        self.canvas.selection_changed.connect(self.editor.on_selection_for_nodes)
        self.canvas.group_nodes_requested.connect(self.editor.grouping.edit_nodes_at)
        self.document.objects_reset.connect(self.editor.grouping.finish_direct_edit)
        self.grouping, self.nodes = self.editor.grouping, self.canvas.nodes

    def add(self, *objects):
        for obj in objects:
            self.document.add(obj)
        return objects if len(objects) > 1 else objects[0]

    def click_nodes(self, group, x, y):
        """Outil Nœuds, puis un vrai clic en (x, y) mm."""
        self.canvas.select_objects([group])
        self.editor.choose_draw_tool("nodes")
        self.assertFalse(self.nodes.active)
        at = QPointF(self.canvas.mapFromScene(self.canvas.mm_to_scene(x, y)))
        left, none = Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier
        for kind, buttons in ((QEvent.Type.MouseButtonPress, left),
                              (QEvent.Type.MouseButtonRelease, Qt.MouseButton.NoButton)):
            send = self.canvas.mousePressEvent if buttons else self.canvas.mouseReleaseEvent
            send(QMouseEvent(kind, at, self.canvas.viewport().mapToGlobal(at), left, buttons, none))

    def move_all_nodes(self):
        self.nodes.select_all()
        self.nodes._last_nudge_time = 0.0
        self.assertTrue(self.nodes.nudge(1, 0))

    # -- groupe ouvert

    def test_converted_shape_and_drawn_object_stay_in_the_group(self):
        below, group, above = self.add(rect(0), GroupObject([path(50), rect(100)], name="Pièce"), rect(150))
        _traced, shape = self.grouping.enter_group(group)
        self.canvas.select_objects([shape])
        self.assertTrue(self.nodes.enter())                           # rectangle changé en tracé
        self.move_all_nodes()
        self.nodes.exit()
        self.canvas.add_drawn(rect(120))
        closed = self.grouping.close_group()
        self.assertEqual(kinds(self.document.objects),
                         ["shape", ("group", ["svg_path", "svg_path", "shape"]), "shape"])
        self.assertIs(self.document.objects[0], below)
        self.assertIs(self.document.objects[2], above)
        self.assertEqual((closed.name, closed.id), ("Pièce", group.id))

    def test_undo_keeps_the_group_open_then_closed(self):
        group = self.add(GroupObject([path(50), rect(100)]))
        self.grouping.enter_group(group)
        self.editor.nudge_selection(1, 0)
        self.document.undo()
        self.assertEqual(len(self.document.open_groups), 1)
        self.assertIsNotNone(self.grouping.close_group())
        self.document.undo()                                          # la fermeture s'annule : rouvert
        self.assertEqual(len(self.document.open_groups), 1)
        self.document.undo()                                          # puis l'ouverture
        self.assertEqual(self.document.open_groups, [])
        self.assertEqual(kinds(self.document.objects), [("group", ["svg_path", "shape"])])

    def test_undo_of_the_opening_puts_a_turned_group_back(self):
        group = self.add(GroupObject([path(50), rect(100)]))
        group.rotation_deg = 90.0
        before = group.world_path().boundingRect()
        self.grouping.enter_group(group)
        self.document.undo()
        after = self.document.objects[0].world_path().boundingRect()
        self.assertAlmostEqual(before.left(), after.left(), places=3)
        self.assertAlmostEqual(before.top(), after.top(), places=3)

    def test_nested_groups_open_and_close_one_by_one(self):
        group = self.add(GroupObject([GroupObject([path(50), rect(100)], operation=boolean_ops.UNION), rect(150)]))
        inner, outer_shape = self.grouping.enter_group(group)
        self.grouping.enter_group(inner)
        self.assertTrue(self.document.is_outside(outer_shape))
        self.grouping.close_group()
        self.assertFalse(self.document.is_outside(outer_shape))
        self.grouping.close_group()
        self.assertEqual(kinds(self.document.objects), [("group", [("union", ["svg_path", "shape"]), "shape"])])

    def test_open_group_is_saved_and_engraved_closed(self):
        group = self.add(GroupObject([path(50), path(60)], operation=boolean_ops.UNION))
        area = group.world_path().boundingRect()
        self.grouping.enter_group(group)
        saved, = self.document.serialize()
        self.assertEqual((saved["kind"], saved["operation"], len(saved["children"])), ("group", "union", 2))
        (_layer, engraved), = self.document.closed_objects()[0].engraving_parts()      # un contour, pas deux
        self.assertEqual(engraved.boundingRect(), area)
        self.assertEqual(len(self.document.objects), 2)               # toujours ouvert

    def test_the_rest_of_the_drawing_is_dimmed_and_out_of_reach(self):
        other, group = self.add(rect(0), GroupObject([path(50), rect(100)]))
        item = self.canvas.item_for(other)
        children = self.grouping.enter_group(group)
        self.assertLess(item.opacity(), 1.0)
        self.assertEqual(self.canvas.item_for(children[0]).opacity(), 1.0)
        self.assertTrue(item.shape().isEmpty())                       # la souris le traverse
        self.canvas.scene_obj.clearSelection()
        self.canvas.items.select_all_active()
        self.assertEqual({id(obj) for obj in self.editor.selected_objects()}, {id(obj) for obj in children})
        self.assertIsNone(self.canvas.modify._nearest((0, 80)))       # ciseaux, ajuster…
        self.grouping.close_group()
        self.assertEqual(item.opacity(), 1.0)
        self.assertFalse(item.shape().isEmpty())
        self.assertIsNotNone(self.canvas.modify._nearest((0, 80)))

    def test_copy_of_a_group_left_outside(self):
        """Les objets d'une copie de groupe ont les mêmes identifiants que ceux de l'original."""
        group = self.add(GroupObject([path(50), rect(100)]))
        copy, = self.document.duplicate([group])
        self.canvas.select_objects([copy])
        loose = self.grouping.ungroup_selection()
        children = self.grouping.enter_group(group)
        self.assertFalse(any(self.document.is_outside(obj) for obj in children))
        self.assertTrue(all(self.document.is_outside(obj) for obj in loose))

    def test_retouched_outside_object_stays_outside(self):
        other, group = self.add(rect(0), GroupObject([path(50), rect(100)]))
        self.grouping.enter_group(group)
        self.canvas.select_objects([other])                           # depuis la liste des objets
        self.assertTrue(self.nodes.enter())
        self.move_all_nodes()
        self.nodes.exit()
        self.grouping.close_group()
        self.assertEqual(kinds(self.document.objects), ["svg_path", ("group", ["svg_path", "shape"])])

    # -- édition directe

    def test_click_edits_the_object_in_place_and_updates_the_union(self):
        group = self.add(GroupObject([path(50), path(60)], operation=boolean_ops.UNION))
        left = group.world_path().boundingRect().left()
        self.click_nodes(group, 50, 45)                               # bord gauche du premier
        self.assertTrue(self.nodes.active)
        self.assertAlmostEqual(self.nodes.target_item.obj.x_mm, 50)
        self.move_all_nodes()
        self.nodes.exit()
        closed, = self.document.objects
        self.assertEqual(kinds([closed]), [("union", ["svg_path", "svg_path"])])
        self.assertAlmostEqual(closed.world_path().boundingRect().left(), left + 1, places=3)
        self.assertEqual(self.editor.selected_objects(), [closed])
        self.document.undo()
        back, = self.document.objects
        self.assertEqual(self.document.open_groups, [])
        self.assertAlmostEqual(back.world_path().boundingRect().left(), left, places=3)

    def test_undo_during_the_editing_goes_on_with_the_same_path(self):
        self.click_nodes(self.add(GroupObject([path(50), rect(100)])), 50, 45)
        self.move_all_nodes()
        self.move_all_nodes()
        self.document.undo()
        self.assertTrue(self.nodes.active)
        self.assertIn(self.nodes.target_item.obj, self.document.objects)
        self.nodes.exit()
        self.assertEqual(kinds(self.document.objects), [("group", ["svg_path", "shape"])])
        self.document.undo()                                          # reste une étape
        self.assertEqual(kinds(self.document.objects), [("group", ["svg_path", "shape"])])
        self.assertFalse(self.document.can_undo())
        self.document.redo()
        self.assertEqual(self.document.open_groups, [])
        self.assertEqual(kinds(self.document.objects), [("group", ["svg_path", "shape"])])

    def test_nothing_changed_gives_the_same_group_back(self):
        group = self.add(GroupObject([GroupObject([path(50), rect(100)]), rect(150)]))
        group.rotation_deg = 10.0
        self.document.notify_changed([group])
        before = self.document.serialize()
        corner = group.placement().map(QPointF(100, 85))              # bord du rectangle du sous-groupe
        self.click_nodes(group, corner.x(), corner.y())
        self.assertEqual(self.nodes.target_item.obj.kind, "svg_path")
        self.nodes.exit()
        self.assertEqual(self.document.serialize(), before)           # le rectangle est resté un rectangle
        self.assertFalse(self.document.can_undo())

    def test_text_of_a_group_is_not_converted(self):
        group = self.add(GroupObject([TextObject("ABC", layer_id="L1", x_mm=10, y_mm=10), rect(100)]))
        self.assertFalse(self.grouping.edit_nodes_at(group, 10, 10))
        self.assertEqual(self.document.objects, [group])

    def test_deleting_the_edited_object_takes_it_out_of_the_group(self):
        def delete_every_node():
            self.nodes.select_all()
            self.nodes.delete_selected_node()

        for delete in (self.editor.delete_selected, delete_every_node):
            self.document.load([])
            self.click_nodes(self.add(GroupObject([path(50), rect(100), rect(150)])), 50, 45)
            delete()
            self.assertFalse(self.nodes.active)
            self.assertEqual(kinds(self.document.objects), [("group", ["shape", "shape"])])


if __name__ == "__main__":
    unittest.main()
