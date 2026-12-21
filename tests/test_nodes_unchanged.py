"""Entrer dans les nœuds d'un objet et en sortir : sans modification il reste identique ; modifié, il devient un tracé
qui garde son nom, son rang, son calque et ses réglages, et Annuler le rend."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import QPoint, Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication

    from laser_studio.controllers.job import JobController
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.i18n import tr
    from laser_studio.models.grbl import GrblConfig
    from laser_studio.models.job_placement import JobPlacement
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import GroupObject, ShapeObject, TextObject
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
except ImportError:
    VectorEditorController = None


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class NodesUnchangedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        load_bundled_fonts()                    # module lancé seul : sans police, le texte n'aurait pas de tracé

    def setUp(self):
        self.document, self.layers = VectorDocument(), LayersModel()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.canvas.resize(900, 700)
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), dialogs=None)
        commands = self.editor.commands()
        self.canvas.command_requested.connect(lambda name: commands[name]())                  # comme builder.py
        self.canvas.tool_requested.connect(self.editor.choose_draw_tool)
        self.canvas.nodes_mode_changed.connect(self.editor.on_nodes_mode_changed)
        self.canvas.selection_changed.connect(self.editor.on_selection_for_nodes)
        self.canvas.group_nodes_requested.connect(self.editor.grouping.edit_nodes_at)
        self.document.objects_reset.connect(self.editor.grouping.finish_direct_edit)
        self.nodes = self.canvas.nodes
        self.layer = self.layers.layers[0].id
        self.below = self.add(ShapeObject("Ellipse", 20, 10, layer_id=self.layer, x_mm=10, y_mm=20))
        self.shape = self.add(ShapeObject("Rectangle", 40, 20, layer_id=self.layer, x_mm=60, y_mm=20, rotation_deg=30))
        self.text = self.add(TextObject("Bonjour", font_family="Rubik", layer_id=self.layer, x_mm=20, y_mm=80))
        self.shape.name, self.text.name = "Plaque", "Titre"
        self.shape.tab_points = [[0.5, 0.0]]
        self.shape.construction = True
        self.above = self.add(ShapeObject("Rectangle", 20, 10, layer_id=self.layer, x_mm=150, y_mm=20))

    def add(self, obj):
        return self.document.add(obj)

    def key(self, key, modifiers=Qt.KeyboardModifier.NoModifier):
        QTest.keyClick(self.canvas, key, modifiers)

    def enter(self, obj):
        self.canvas.select_objects([obj])
        self.assertTrue(self.nodes.enter())
        self.assertEqual(self.nodes.target_item.obj.kind, "svg_path")

    def test_every_way_out_gives_the_object_back(self):
        def undo():
            self.assertFalse(self.document.undo())
            self.nodes.exit()

        def click_then_leave():
            QTest.mouseClick(self.canvas.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(5, 5))      # dans le vide
            self.nodes.select_all()                                  # choisir des nœuds n'est pas modifier
            self.key(Qt.Key.Key_G)
            self.key(Qt.Key.Key_Escape)                              # geste abandonné
            self.key(Qt.Key.Key_Escape)
            self.key(Qt.Key.Key_Escape)

        before = self.document.serialize()
        for obj in (self.shape, self.text):
            for name, leave, stays in (
                    ("Échap", lambda: self.key(Qt.Key.Key_Escape), True),
                    ("Entrée", lambda: self.key(Qt.Key.Key_Return), True),
                    ("flèche", lambda: self.editor.choose_draw_tool(None), True),
                    ("outil", lambda: self.editor.choose_draw_tool("rect"), False),
                    ("annuler", undo, True), ("clic", click_then_leave, True)):
                with self.subTest(obj=obj.kind, way=name):
                    self.enter(obj)
                    leave()
                    self.assertFalse(self.nodes.active)
                    self.assertEqual(self.document.objects, [self.below, self.shape, self.text, self.above])
                    self.assertEqual(self.document.serialize(), before)
                    self.assertEqual(self.editor.selected_objects(), [obj] if stays else [])
                    self.assertFalse(self.document.can_undo())
                    self.editor.choose_draw_tool(None)

    def test_going_to_another_object_gives_the_first_one_back(self):
        self.enter(self.shape)
        self.enter(self.text)
        self.assertIn(self.shape, self.document.objects)
        self.nodes.select_all()
        self.nodes.nudge(1, 0)
        self.nodes.exit()
        self.assertEqual([o.kind for o in self.document.objects], ["shape", "shape", "svg_path", "shape"])
        self.document.undo()
        self.assertEqual([o.kind for o in self.document.objects], ["shape", "shape", "text", "shape"])

    def test_modified_object_keeps_what_it_had(self):
        before = self.document.serialize()
        place, bridges = self.shape.world_path().boundingRect(), self.shape.world_tab_points()
        self.editor.object_list.set_locked_objects([self.shape], True)
        self.enter(self.shape)
        path = self.nodes.target_item.obj
        self.assertAlmostEqual(path.world_path().boundingRect().x(), place.x(), places=6)
        self.assertAlmostEqual(path.world_tab_points()[0][0], bridges[0][0], places=6)
        self.nodes.select_all()
        self.nodes.nudge(1, 0)
        self.nodes.exit()
        self.assertIs(self.document.objects[1], path)                                          # même rang
        self.assertEqual((path.id, path.name, path.layer_id, path.locked, path.construction, path.rotation_deg),
                         (self.shape.id, "Plaque", self.layer, True, True, 30))
        self.assertAlmostEqual(path.world_path().boundingRect().x(), place.x() + 1, places=4)
        self.document.undo()
        self.assertEqual(self.document.objects[1].kind, "shape")
        self.document.undo()
        self.assertEqual(self.document.serialize(), before)
        self.document.redo()
        self.document.redo()
        self.assertEqual(self.document.objects[1].kind, "svg_path")

    def test_undo_inside_gives_the_object_back(self):
        self.enter(self.text)
        self.nodes.select_all()
        self.nodes.nudge(1, 0)
        self.key(Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual((self.document.objects[2].kind, self.document.objects[2].name), ("text", "Titre"))
        self.assertFalse(self.nodes.active)

    def test_arrows_right_after_another_editing_are_kept(self):
        """Deux éditions rapprochées : la seconde prend sa propre étape d'annulation, rien n'est perdu en sortant."""
        for obj in (self.shape, self.above):
            self.enter(obj)
            self.nodes.select_all()
            self.nodes.nudge(1, 0)
            self.nodes.exit()
        self.assertEqual([o.kind for o in self.document.objects], ["shape", "svg_path", "text", "svg_path"])

    def test_project_saved_meanwhile_keeps_the_object(self):
        before = self.document.serialize()
        self.enter(self.text)
        self.assertEqual(self.document.serialize(), before)

    def test_acting_on_something_else_meanwhile_keeps_the_object(self):
        """Supprimer un autre objet dans la liste, changer le calque : le texte reste un texte."""
        self.enter(self.text)
        self.editor.object_list.delete_rows([(None, self.above)])
        self.assertEqual(self.document.objects, [self.below, self.shape, self.text])
        self.enter(self.text)
        self.editor.object_list.rename(self.nodes.target_item.obj, "Enseigne")
        self.editor.object_list.set_locked_objects([self.nodes.target_item.obj], True)
        self.nodes.exit()
        self.assertEqual(self.document.objects, [self.below, self.shape, self.text])
        self.assertEqual((self.text.name, self.text.locked), ("Enseigne", True))
        while self.document.can_undo():
            self.document.undo()
        self.assertEqual((self.document.objects[2].kind, self.document.objects[2].name), ("text", "Titre"))

    def test_first_change_after_acting_elsewhere_can_be_undone(self):
        self.enter(self.text)
        self.editor.object_list.rename(self.shape, "Socle")
        self.nodes.select_all()
        self.nodes.nudge(1, 0)
        self.nodes.exit()
        self.assertEqual(self.document.objects[2].kind, "svg_path")
        self.document.undo()
        self.assertEqual(self.document.objects[2].kind, "text")

    def test_deleting_the_edited_object_does_not_bring_it_back(self):
        self.enter(self.text)
        self.editor.object_list.delete(None, self.nodes.target_item.obj)
        self.nodes.exit()
        self.assertEqual(self.document.objects, [self.below, self.shape, self.above])

    def test_text_is_warned_until_it_is_changed(self):
        warning = tr("hint.nodes_text")
        self.enter(self.shape)
        self.assertNotIn(warning, self.canvas.current_hint())
        self.enter(self.text)
        self.assertIn(warning, self.canvas.current_hint())
        self.nodes.select_all()
        self.nodes.nudge(1, 0)
        self.assertNotIn(warning, self.canvas.current_hint())

    def test_object_of_an_open_group(self):
        group = GroupObject([ShapeObject("Rectangle", 20, 10, layer_id=self.layer, x_mm=x, y_mm=120)
                             for x in (10, 50)], name="Pièce")
        self.add(group)
        before = self.document.serialize()
        child = self.editor.grouping.enter_group(group)[0]
        self.enter(child)
        self.nodes.exit()
        self.assertIn(child, self.document.objects)
        self.assertEqual(self.document.serialize(), before)

    def test_gcode_is_out_of_date_only_after_a_change(self):
        job = JobController(self.layers, GrblConfig(), MachineConfig(), JobPlacement(), self.document, None)
        group = self.add(GroupObject([ShapeObject("Rectangle", 20, 10, layer_id=self.layer, x_mm=x, y_mm=120)
                                      for x in (10, 50)]))
        job._set_job_gcode("G1")
        self.enter(self.shape)
        self.nodes.exit()
        self.assertTrue(self.editor.grouping.edit_nodes_at(group, 10, 125))
        self.nodes.exit()
        self.assertFalse(job.is_stale("G1"))
        self.enter(self.document.object_by_id(self.shape.id))   # groupe refermé : les objets sont recréés
        self.nodes.select_all()
        self.nodes.nudge(1, 0)
        self.nodes.exit()
        self.assertTrue(job.is_stale("G1"))
        job._set_job_gcode("G2")                               # déjà un tracé : le modifier compte aussi
        self.enter(self.document.objects[1])
        self.assertFalse(job.is_stale("G2"))
        self.nodes.select_all()
        self.nodes.nudge(1, 0)
        self.assertTrue(job.is_stale("G2"))


if __name__ == "__main__":
    unittest.main()
