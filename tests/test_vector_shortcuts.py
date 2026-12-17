"""Raccourcis de l'éditeur vectoriel, par de vraies touches : couper, dégrouper, tout le plateau, les touches de la
liste des objets transmises au canevas, et les lettres des outils dans leurs infobulles."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from PyQt6.QtWidgets import QApplication, QLineEdit

    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import GroupObject, ShapeObject
    from laser_studio.ui.vector_editor.builder import _connect_objects_panel
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.ui.vector_editor.objects_panel import NAME_COLUMN
    from laser_studio.ui.vector_editor.tab import VectorEditorTab
except ImportError:
    VectorEditorController = None
else:
    CONTROL = Qt.KeyboardModifier.ControlModifier
    CONTROL_SHIFT = CONTROL | Qt.KeyboardModifier.ShiftModifier


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class VectorShortcutsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.document, layers = VectorDocument(), LayersModel()
        self.canvas = VectorCanvasView(layers, document=self.document)
        self.editor = VectorEditorController(self.document, self.canvas, layers, MachineConfig(), dialogs=None)
        self.tab = VectorEditorTab(self.canvas)
        self.addCleanup(self.tab.deleteLater)
        commands = self.editor.commands()
        self.canvas.command_requested.connect(lambda name: commands[name]())        # comme builder.py
        self.canvas.tool_requested.connect(self.editor.choose_draw_tool)
        _connect_objects_panel(self.tab.objects_panel, self.document, self.canvas, layers, self.editor)
        self.tree = self.tab.objects_panel.tree
        self.layer = layers.layers[0].id
        self.tab.resize(1000, 700)
        self.tab.show()
        self.app.processEvents()

    def add(self, *xs):
        """Un rectangle de 20 × 10 mm à chaque abscisse, tous sélectionnés."""
        objects = [self.document.add(ShapeObject("Rectangle", 20, 10, layer_id=self.layer, x_mm=x, y_mm=50))
                   for x in xs]
        self.canvas.select_objects(objects)
        self.app.processEvents()
        return objects

    def key(self, key, modifiers=Qt.KeyboardModifier.NoModifier, widget=None):
        QTest.keyClick(widget or self.canvas, key, modifiers)
        self.app.processEvents()

    def test_cut_then_paste_and_undo(self):
        kept, cut = self.add(10, 60)
        self.canvas.select_objects([cut])
        self.key(Qt.Key.Key_X, CONTROL)
        self.assertEqual(self.document.objects, [kept])
        self.key(Qt.Key.Key_V, CONTROL_SHIFT)
        self.assertEqual([obj.x_mm for obj in self.document.objects], [10, 60])
        self.key(Qt.Key.Key_Z, CONTROL)
        self.key(Qt.Key.Key_Z, CONTROL)
        self.assertEqual([obj.id for obj in self.document.objects], [kept.id, cut.id])

    def test_cut_without_selection_keeps_the_clipboard(self):
        obj, = self.add(10)
        self.key(Qt.Key.Key_C, CONTROL)
        self.canvas.select_objects([])
        self.key(Qt.Key.Key_X, CONTROL)
        self.assertEqual((self.document.objects, len(self.document.clipboard)), ([obj], 1))

    def test_shift_ungroups_instead_of_grouping(self):
        self.add(10, 60)
        self.key(Qt.Key.Key_G, CONTROL)
        self.assertIsInstance(self.document.objects[0], GroupObject)
        self.key(Qt.Key.Key_G, CONTROL_SHIFT)
        self.assertEqual([obj.kind for obj in self.document.objects], ["shape", "shape"])
        self.canvas.select_objects(self.document.objects)
        self.key(Qt.Key.Key_D, CONTROL_SHIFT)                  # Ctrl+Maj+D n'est pas Ctrl+D
        self.assertEqual(len(self.document.objects), 2)

    def test_nodes_keep_their_keys(self):
        """Ctrl+X dissout les nœuds choisis (et ne coupe pas l'objet sans nœud choisi) ; Ctrl+Maj+G ne fait rien."""
        self.add(10)
        self.key(Qt.Key.Key_N)
        nodes = self.canvas.nodes
        self.assertTrue(nodes.active)
        self.key(Qt.Key.Key_X, CONTROL)
        self.key(Qt.Key.Key_G, CONTROL_SHIFT)
        self.assertEqual((len(self.document.objects), self.document.clipboard), (1, None))
        nodes.selected = {(0, 0)}
        self.key(Qt.Key.Key_X, CONTROL)
        self.assertEqual((len(nodes.subpaths[0].nodes), self.document.clipboard), (3, None))

    def test_plate_fits_the_view_from_every_zero_key(self):
        self.add(10)                                           # la sélection ne change rien : c'est le plateau
        viewport = self.canvas.viewport().rect()
        for key, modifiers in ((Qt.Key.Key_0, CONTROL), (Qt.Key.Key_Agrave, CONTROL), (Qt.Key.Key_0, CONTROL_SHIFT),
                               (Qt.Key.Key_0, CONTROL | Qt.KeyboardModifier.KeypadModifier)):
            with self.subTest(key=key, modifiers=modifiers):
                self.canvas.scale(20, 20)
                self.key(key, modifiers)
                plate = self.canvas.mapFromScene(self.canvas.grid.bounds()).boundingRect()
                self.assertTrue(viewport.contains(plate))
                self.assertGreater(max(plate.width() / viewport.width(), plate.height() / viewport.height()), 0.5)

    def test_control_zero_is_not_a_typed_dimension(self):
        for tool, part in (("rect", self.canvas.drawing), ("polyline", self.canvas.path_draw),
                           ("measure", self.canvas.measure)):
            with self.subTest(tool=tool):
                self.canvas.set_draw_tool(tool, self.layer)
                point = self.canvas.mapFromScene(self.canvas.mm_to_scene(40, 40))
                QTest.mouseClick(self.canvas.viewport(), Qt.MouseButton.LeftButton, pos=point)
                self.assertTrue(part.in_progress())
                self.canvas.scale(20, 20)
                self.key("0", CONTROL)
                self.assertFalse(part.fields.typed())
                self.assertLess(self.canvas.transform().m11(), 10)
                self.key("0")
                self.assertTrue(part.fields.typed())

    def test_the_objects_list_passes_its_keys_to_the_canvas(self):
        self.add(10, 60)
        self.tab.activateWindow()
        self.tree.setFocus()
        if not self.tree.hasFocus():
            self.skipTest("plateforme sans gestion du focus")
        self.key(Qt.Key.Key_G, CONTROL, self.tree)
        self.assertEqual([obj.kind for obj in self.document.objects], ["group"])
        self.key(Qt.Key.Key_Z, CONTROL, self.tree)
        self.canvas.select_objects(self.document.objects[:1])
        self.key(Qt.Key.Key_X, widget=self.tree)               # une lettre seule cherche un nom dans la liste
        self.assertFalse(self.document.objects[0].is_construction())
        self.key(Qt.Key.Key_Delete, widget=self.tree)
        self.assertEqual([obj.x_mm for obj in self.document.objects], [60])
        self.key(Qt.Key.Key_A, CONTROL, self.tree)
        self.assertEqual(len(self.tree.selectedItems()), 1)

    def list_with_groups(self):
        """Deux groupes de deux rectangles, dépliés dans la liste active ; renvoie leurs lignes."""
        for pair in ((10, 60), (110, 160)):
            self.add(*pair)
            self.key(Qt.Key.Key_G, CONTROL)
        self.tab.activateWindow()
        self.tree.setFocus()
        self.assertTrue(self.tree.hasFocus())
        self.tree.expandAll()
        return [self.tree.topLevelItem(i) for i in range(2)]

    def pick(self, *rows):
        """Vrais clics sur le nom des lignes, avec Ctrl à partir de la deuxième."""
        for i, row in enumerate(rows):
            at = self.tree.visualItemRect(row).center()
            at.setX(self.tree.columnViewportPosition(NAME_COLUMN) + self.tree.columnWidth(NAME_COLUMN) - 5)
            QTest.mouseClick(self.tree.viewport(), Qt.MouseButton.LeftButton,
                             CONTROL if i else Qt.KeyboardModifier.NoModifier, at)
        self.app.processEvents()

    def counts(self):
        return [len(obj.children) for obj in self.document.objects]

    def test_delete_in_the_list_takes_only_the_chosen_rows(self):
        first, _second = self.list_with_groups()
        steps = len(self.document._undo_stack)
        self.pick(first.child(0))
        self.assertEqual(self.tree.selectedItems(), [first.child(0)])           # et non la ligne du groupe
        self.key(Qt.Key.Key_X, CONTROL, self.tree)                              # ne coupe pas tout le groupe
        self.key(Qt.Key.Key_Delete, widget=self.tree)
        self.assertEqual(self.counts(), [2, 1])                                 # « first » : le dessus de la pile
        self.key(Qt.Key.Key_Delete, widget=self.tree)                           # second appui : plus rien de choisi
        self.assertEqual((self.counts(), len(self.document._undo_stack)), ([2, 1], steps + 1))
        self.key(Qt.Key.Key_Z, CONTROL, self.tree)
        self.assertEqual(self.counts(), [2, 2])

    def test_delete_rows_of_several_groups_in_one_step(self):
        first, second = self.list_with_groups()
        self.pick(first.child(0), second.child(1))
        self.key(Qt.Key.Key_Backspace, widget=self.tree)
        self.assertEqual(self.counts(), [1, 1])
        self.document.undo()
        self.assertEqual(self.counts(), [2, 2])

    def test_delete_a_group_and_one_of_its_rows(self):
        first, second = self.list_with_groups()
        kept = second.data(0, Qt.ItemDataRole.UserRole)
        self.pick(first, first.child(0))
        self.key(Qt.Key.Key_Delete, widget=self.tree)
        self.assertEqual(self.document.objects, [kept])
        self.document.undo()
        self.assertEqual(self.counts(), [2, 2])
        # Tous les objets d'un groupe : le groupe vidé disparaît.
        self.app.processEvents()
        self.tree.expandAll()
        first = self.tree.topLevelItem(0)
        self.pick(first.child(0), first.child(1))
        self.key(Qt.Key.Key_Delete, widget=self.tree)
        self.assertEqual(self.counts(), [2])

    def test_a_chosen_row_stays_chosen_when_the_list_is_rebuilt(self):
        """Monter deux fois un objet d'un groupe : la seconde fois ne monte pas le groupe."""
        _first, second = self.list_with_groups()
        row = second.child(1)
        obj = row.data(0, Qt.ItemDataRole.UserRole)
        self.pick(row)
        self.tab.objects_panel.up_button.click()
        self.app.processEvents()
        self.assertEqual([o for _group, o in self.tab.objects_panel.selected_entries()], [obj])

    def test_renaming_keeps_its_keys(self):
        self.add(10)
        self.tab.activateWindow()
        self.tree.setFocus()
        self.tree.editItem(self.tree.topLevelItem(0), NAME_COLUMN)
        field = self.tree.findChild(QLineEdit)
        field.setFocus()
        for key, modifiers in ((Qt.Key.Key_D, CONTROL), (Qt.Key.Key_X, CONTROL), (Qt.Key.Key_Z, CONTROL),
                               (Qt.Key.Key_Delete, Qt.KeyboardModifier.NoModifier)):
            self.key(key, modifiers, field)
        self.assertEqual(len(self.document.objects), 1)

    def test_tool_tooltips_give_their_letter(self):
        letters = {None: "V", "nodes": "N", "rect": "R", "polygon": "P", "circle": "C", "ellipse": "E",
                   "polyline": "L", "bezier": "B", "measure": "M", "trim": "K", "scissors": "S"}
        self.assertEqual(set(letters), set(self.tab.draw_buttons))
        for tool, letter in letters.items():
            self.assertEqual(self.tab.draw_buttons[tool].toolTip().count(f"({letter})"), 1, tool)
        self.assertIn("(T)", self.tab._create_actions[0].toolTip())


if __name__ == "__main__":
    unittest.main()
