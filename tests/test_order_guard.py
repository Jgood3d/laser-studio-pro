"""Question posée quand une découpe passe avant une gravure (controllers/order_guard.py) : liste des objets, menu
« Ordre », case « Graver dans l'ordre de la liste », onglet Calques. Rien n'est demandé avec les réglages d'origine."""
import unittest

import support

try:
    from job_fakes import FakeDialogs
    from laser_studio.controllers.order_guard import OrderGuard
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.grbl import GrblConfig
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import GroupObject, ShapeObject
    from laser_studio.ui.tabs.layers.layer_table import LayerManagerWidget
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
except ImportError:  # PyQt6 or numpy missing
    OrderGuard = None


@unittest.skipIf(OrderGuard is None, "environnement : PyQt6 ou numpy absent")
class OrderGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.layers, self.document, self.grbl = LayersModel(), VectorDocument(), GrblConfig()
        self.dialogs = FakeDialogs(answer=False)
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), self.dialogs)
        self.guard = self.editor.order_guard = OrderGuard(self.document, self.layers, self.grbl, self.dialogs)
        self.ids = {layer.mode: layer.id for layer in reversed(self.layers.layers)}
        self.cut, self.mark = self.shape("cut"), self.shape("mark")
        for obj in (self.cut, self.mark):               # from the bottom of the list: engraved, then cut
            self.canvas.add_object(obj)

    def shape(self, mode):
        return ShapeObject("Rectangle", 10, 10, layer_id=self.ids[mode])

    def raise_cut(self):
        return self.editor.object_list.move([(None, self.cut)], 1)

    def test_nothing_is_asked_with_the_default_settings(self):
        self.assertFalse(self.grbl.object_order)
        self.assertTrue(self.raise_cut())
        self.assertEqual((self.document.objects, self.dialogs.calls), ([self.mark, self.cut], []))

    def test_refused_the_object_goes_back_without_an_undo_step(self):
        self.grbl.update(object_order=True)
        steps = len(self.document._undo_stack)
        self.assertFalse(self.raise_cut())
        self.assertEqual(self.dialogs.kinds(), ["confirm_default_no"])
        self.assertEqual(self.document.objects, [self.cut, self.mark])
        self.assertEqual(len(self.document._undo_stack), steps)

    def test_accepted_the_order_is_kept_and_not_asked_again(self):
        self.grbl.update(object_order=True)
        self.dialogs.answer = True
        third = self.shape("cut")
        self.canvas.add_object(third)
        self.assertTrue(self.raise_cut())
        self.assertEqual(self.document.objects, [self.mark, self.cut, third])
        self.assertTrue(self.raise_cut())                        # between two cuts: nothing new to confirm
        self.assertTrue(self.editor.object_list.move([(None, self.mark)], 1))     # an engraving going first again
        self.assertEqual(len(self.dialogs.calls), 1)

    def test_order_menu_and_its_shortcuts_ask_once(self):
        self.grbl.update(object_order=True)
        self.canvas.add_object(self.shape("mark"))
        before = list(self.document.objects)
        self.canvas.select_objects([self.cut])
        self.assertFalse(self.editor.selection.restack(1, to_end=True))
        self.assertEqual((self.document.objects, len(self.dialogs.calls)), (before, 1))

    def test_a_group_engraved_and_cut_moves_freely(self):
        self.grbl.update(object_order=True)
        part = GroupObject([self.shape("cut"), self.shape("mark")])
        self.document.load([])
        self.canvas.add_object(part)
        self.canvas.add_object(self.shape("mark"))
        self.assertTrue(self.editor.object_list.move([(None, part)], 1))
        self.assertEqual(self.dialogs.calls, [])

    def test_ticking_the_box_asks_when_a_cut_is_already_first(self):
        self.grbl.update(object_order=True)
        self.guard.confirm_list_order()
        self.assertEqual((self.grbl.object_order, self.dialogs.calls), (True, []))
        self.grbl.update(object_order=False)
        self.raise_cut()
        self.grbl.update(object_order=True)
        self.guard.confirm_list_order()
        self.assertEqual((self.grbl.object_order, self.dialogs.kinds()), (False, ["confirm_default_no"]))

    def test_layers_tab_asks_only_when_cuts_are_not_done_last(self):
        table = LayerManagerWidget(self.layers)
        self.addCleanup(table.deleteLater)
        table.accepts_move = self.guard.accepts_layer_move
        modes = [layer.mode for layer in self.layers.layers]
        # The cutting layer just under the marking layer, both used by the drawing.
        while modes.index("cut") != modes.index("mark") + 1:
            self.layers.move_layer(self.ids["cut"], 1 if modes.index("cut") < modes.index("mark") else -1)
            modes = [layer.mode for layer in self.layers.layers]
        table.refresh()

        def up():
            table.table.setCurrentCell([layer.id for layer in self.layers.layers].index(self.ids["cut"]), 1)
            table.on_move(-1)
            return [layer.mode for layer in self.layers.layers]
        self.grbl.update(safe_cut_order=False)
        self.assertEqual(up(), modes)                           # refused
        self.assertEqual(self.dialogs.kinds(), ["confirm_default_no"])
        self.grbl.update(safe_cut_order=True)
        self.assertNotEqual(up(), modes)                        # cuts done last anyway: no question
        self.assertEqual(len(self.dialogs.calls), 1)


if __name__ == "__main__":
    unittest.main()
