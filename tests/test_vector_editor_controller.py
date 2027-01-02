"""Contrôleur de l'éditeur vectoriel (controllers/vector_editor.py) avec un vrai
document et un vrai canevas hors écran, et calculs de disposition
(vector/arrange.py). Les boîtes de dialogue sont simulées (FakeDialogs)."""
import os
import tempfile
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from PyQt6.QtCore import QEvent, Qt
    from PyQt6.QtGui import QKeyEvent, QPainterPath
    from PyQt6.QtWidgets import QApplication, QToolButton
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import RasterObject, ShapeObject, SvgPathObject, TextObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.vector import arrange, boolean_ops
    from laser_studio.i18n import tr
    from job_fakes import FakeDialogs
except ImportError:  # PyQt6 missing
    VectorEditorController = None


def rect(x, y, w=20.0, h=10.0, layer="L1"):
    return ShapeObject("Rectangle", w, h, layer_id=layer, x_mm=x, y_mm=y)


def _polyline(points):
    path = QPainterPath()
    path.moveTo(*points[0])
    for x, y in points[1:]:
        path.lineTo(x, y)
    return path


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class EditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.canvas.set_work_area(300.0, 200.0)
        self.dialogs = FakeDialogs()
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(),
                                             self.dialogs)
        self.refreshed = []
        self.editor.properties_changed.connect(self.refreshed.append)

    def tearDown(self):
        self.canvas.deleteLater()

    def add(self, *objects):
        for obj in objects:
            self.canvas.add_object(obj)
        return objects

    def select(self, *objects):
        self.canvas.scene_obj.clearSelection()
        for obj in objects:
            self.canvas.item_for(obj).setSelected(True)

    def bounds(self, obj):
        return arrange.group_bounds([obj])

    # -- delete all

    def test_delete_all_confirmed_is_one_undo_step(self):
        self.add(rect(0, 0), rect(50, 0), rect(100, 0))
        self.editor.delete_all()
        self.assertEqual(self.document.objects, [])
        self.assertEqual(self.dialogs.kinds(), ["confirm_default_no"])
        self.assertEqual(self.refreshed, [None])
        self.document.undo()
        self.assertEqual(len(self.document.objects), 3)

    def test_delete_all_refused_keeps_everything(self):
        self.dialogs.answer = False
        self.add(rect(0, 0), rect(50, 0))
        self.editor.delete_all()
        self.assertEqual((len(self.document.objects), self.document.can_undo()), (2, False))

    def test_delete_all_on_empty_editor_asks_nothing(self):
        self.editor.delete_all()
        self.assertEqual(self.dialogs.calls, [])

    # -- alignment, distribution

    def test_align_left_and_undo(self):
        a, b = self.add(rect(10, 0), rect(60, 30))
        self.select(a, b)
        self.editor.align("left")
        self.assertAlmostEqual(self.bounds(b)[0], self.bounds(a)[0])
        self.assertTrue(self.refreshed)
        self.document.undo()
        moved = [o for o in self.document.objects if o.y_mm == 30][0]
        self.assertAlmostEqual(moved.x_mm, 60)

    def test_align_needs_two_objects(self):
        (a,) = self.add(rect(10, 0))
        self.select(a)
        self.editor.align("left")
        self.assertFalse(self.document.can_undo())

    def test_distribute_horizontally_keeps_the_ends(self):
        a, b, c = self.add(rect(0, 0), rect(30, 0), rect(100, 0))
        self.select(a, b, c)
        self.editor.distribute("h")
        self.assertEqual((a.x_mm, c.x_mm), (0, 100))
        gap_ab = self.bounds(b)[0] - self.bounds(a)[2]
        gap_bc = self.bounds(c)[0] - self.bounds(b)[2]
        self.assertAlmostEqual(gap_ab, gap_bc)

    # -- properties panel: position, layer, size

    def test_move_selection_moves_the_group_corner(self):
        a, b = self.add(rect(10, 10), rect(50, 40))
        self.select(a, b)
        self.editor.move_selection_to(0.0, 0.0, 45.0)
        self.assertEqual(arrange.group_bounds([a, b])[:2], (0.0, 0.0))
        self.assertEqual((a.rotation_deg, b.rotation_deg), (0.0, 0.0))   # no group rotation
        self.assertTrue(self.document.can_undo())

    def test_move_single_object_also_rotates(self):
        (a,) = self.add(rect(10, 10))
        self.select(a)
        self.editor.move_selection_to(5.0, 5.0, 30.0)
        self.assertEqual(a.rotation_deg, 30.0)

    def test_set_selected_layer(self):
        L0, L1 = self.layers.layers[0].id, self.layers.layers[1].id
        (a,) = self.add(rect(10, 10, layer=L0))
        self.select(a)
        self.editor.set_selected_layer(L1)
        self.assertEqual(a.layer_id, L1)
        self.editor.set_selected_layer(L1)                       # same layer: no extra step
        self.assertEqual(len(self.document._undo_stack), 1)

    def test_resize_with_anchor_keeps_the_corner(self):
        (a,) = self.add(rect(10, 10))
        self.select(a)
        before = arrange.shape_world_anchor(a, "tr")
        self.assertIs(self.editor.resize_selected_shape(40.0, 25.0, "tr"), a)
        after = arrange.shape_world_anchor(a, "tr")
        self.assertEqual((a.width_mm, a.height_mm), (40.0, 25.0))
        self.assertAlmostEqual(before.x(), after.x())
        self.assertAlmostEqual(before.y(), after.y())

    def test_resize_same_size_or_no_shape_does_nothing(self):
        (a,) = self.add(rect(10, 10))
        self.select(a)
        self.assertIsNone(self.editor.resize_selected_shape(20.0, 10.0))
        self.canvas.scene_obj.clearSelection()
        self.assertIsNone(self.editor.resize_selected_shape(30.0, 10.0))
        self.assertFalse(self.document.can_undo())

    def test_resize_selection_scales_the_whole_selection(self):
        a, b = self.add(rect(10, 10), rect(40, 30))                 # 50 × 30 bounding box, corner (10, 10)
        self.select(a, b)
        self.assertCountEqual(self.editor.resize_selection(100.0, 30.0), [a, b])
        self.assertEqual(arrange.group_bounds([a, b]), (10.0, 10.0, 110.0, 40.0))   # bottom-left corner fixed
        self.assertEqual((b.x_mm, b.width_mm, b.height_mm), (70.0, 40.0, 10.0))     # relative position kept
        self.assertEqual(self.editor.resize_selection(100.0, 30.0), [])            # same size: nothing
        self.assertEqual(len(self.document._undo_stack), 1)

    def test_resize_selection_of_a_shape_uses_its_own_size(self):
        (a,) = self.add(rect(10, 10))
        self.select(a)
        self.assertEqual(self.editor.resize_selection(40.0, 25.0, "bl"), [a])
        self.assertEqual((a.width_mm, a.height_mm, a.x_mm, a.y_mm), (40.0, 25.0, 10.0, 10.0))

    def test_resize_selection_keeps_a_flat_side(self):
        a, b = self.add(rect(0, 10, h=0.0), rect(30, 10, h=0.0))        # two lines on the same row
        self.select(a, b)
        self.editor.resize_selection(100.0, 5.0)
        self.assertEqual((a.height_mm, b.height_mm), (0.0, 0.0))        # no infinite stretch
        self.assertEqual(b.x_mm, 60.0)

    def test_set_text_properties(self):
        text, = self.add(TextObject("ABC", layer_id="L1"))
        self.select(text)
        self.assertIs(self.editor.set_text_properties(size_mm=20.0, bold=True, letter_spacing_mm=1.5), text)
        self.assertEqual((text.size_mm, text.bold, text.letter_spacing_mm), (20.0, True, 1.5))
        self.assertEqual(len(self.document._undo_stack), 1)                # one step for the whole
        self.assertIsNone(self.editor.set_text_properties(size_mm=20.0))    # same value: nothing
        self.editor.set_text_properties(size_mm=2.0)
        self.editor.set_text_properties(size_mm=25.0)                       # "2" then "25": one step
        self.assertEqual(len(self.document._undo_stack), 2)
        self.assertIsNone(self.editor.set_text_properties(text=""))         # empty text refused
        self.assertIsNone(self.editor.set_text_properties(rotation_deg=45.0))   # not a text setting
        self.assertEqual((text.text, text.rotation_deg), ("ABC", 0.0))

    # -- rotation, no selection, layers

    def test_rotate_without_selection_says_so(self):
        self.editor.rotate_selected()
        self.assertEqual(self.dialogs.kinds(), ["info"])

    def test_rotate_selected(self):
        (a,) = self.add(rect(10, 10))
        self.select(a)
        self.editor.rotate_selected()
        self.editor.rotate_selected()
        self.assertEqual(a.rotation_deg, 180.0)
        self.assertEqual(self.refreshed, [a, a])

    def test_no_layer_blocks_insertion_and_import(self):
        self.layers.layers.clear()
        self.assertIsNone(self.editor.add_basic_shape("Cercle", 10.0, 10.0))
        self.editor.importer.import_file("dessin.svg")
        self.assertEqual(self.dialogs.kinds(), ["warning", "warning"])
        self.assertEqual(self.document.objects, [])

    # -- import

    def test_import_svg_adds_objects_and_shows_the_editor(self):
        shown = []
        self.editor.show_editor.connect(lambda: shown.append(True))
        path = os.path.join(tempfile.mkdtemp(), "dessin.svg")
        with open(path, "w") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="60mm" height="40mm" viewBox="0 0 60 40">'
                    '<path d="M 5 5 L 55 5 L 55 35 Z"/></svg>')
        self.editor.importer.import_file(path)
        self.assertEqual(len(self.document.objects), 1)
        self.assertEqual((shown, self.dialogs.kinds()), ([True], ["notify"]))
        self.document.undo()
        self.assertEqual(self.document.objects, [])

    def test_import_image_puts_it_on_the_canvas(self):
        from PIL import Image
        from job_fakes import memory_preferences
        memory_preferences(self)
        path = os.path.join(tempfile.mkdtemp(), "photo.png")
        Image.new("L", (96, 48), 128).save(path, dpi=(96, 96))
        self.editor.importer.import_file(path)
        (obj,) = self.document.objects
        self.assertIsInstance(obj, RasterObject)
        self.assertAlmostEqual(obj.width_mm, 25.4, places=1)            # 96 px at 96 DPI = 1 inch
        self.assertEqual(obj.name, "photo.png")
        self.assertAlmostEqual(obj.lines_mm(), 10.0)                      # 0.1 mm focal: 10 lines/mm
        self.assertEqual(obj.layer_id, self.layers.layer_for_role("engrave").id)

    def test_photo_larger_than_the_bed_is_reduced_and_it_is_said(self):
        from PIL import Image
        from job_fakes import memory_preferences
        memory_preferences(self)
        self.editor.machine.update(bed_w=400.0, bed_h=400.0)
        messages = []
        self.editor.status.connect(lambda text, *_: messages.append(text))
        path = os.path.join(tempfile.mkdtemp(), "grande.png")
        Image.new("L", (4000, 3000), 128).save(path, dpi=(72, 72))
        obj = self.editor.importer.import_image(path)
        self.assertAlmostEqual(obj.width_mm, 400.0, delta=0.01)
        self.assertAlmostEqual(obj.height_mm, 300.0, delta=0.01)
        self.assertTrue(any("400.0 x 300.0" in m and "1411" in m for m in messages), messages)

    def page_with_a_disc(self, mode="L", size=1000):
        """Page vide de `size` px (96 DPI) avec un rond de 300 px au milieu."""
        from PIL import Image, ImageDraw
        from job_fakes import memory_preferences
        memory_preferences(self)
        self.editor.machine.update(bed_w=200.0, bed_h=200.0)
        page = Image.new(mode, (size, size), 255 if mode == "L" else (0, 0, 0, 0))
        half = size // 2
        ImageDraw.Draw(page).ellipse((half - 150, half - 150, half + 149, half + 149),
                                     fill=0 if mode == "L" else (0, 0, 0, 255))
        path = os.path.join(tempfile.mkdtemp(), "rond.png")
        page.save(path, dpi=(96, 96))
        return path

    def test_blank_margins_are_removed_at_the_true_scale(self):
        """Le dessin seul garde sa vraie taille : la page, elle, serait réduite au plateau."""
        for mode in ("L", "RGBA"):                                       # white page, transparent page
            with self.subTest(mode):
                self.document.load([])
                self.dialogs.calls.clear()
                obj = self.editor.importer.import_image(self.page_with_a_disc(mode))
                self.assertEqual(self.dialogs.kinds()[0], "choose")
                self.assertAlmostEqual(obj.width_mm, 300 / 96 * 25.4, delta=0.3)
                self.assertEqual(obj.settings["crop"], [350, 350, 650, 650])
                self.assertEqual(obj.image_arrays()[0].shape, (1000, 1000))         # whole image kept

    def test_blank_margins_can_be_kept_or_the_import_cancelled(self):
        path = self.page_with_a_disc()
        self.dialogs.choice = "keep"
        obj = self.editor.importer.import_image(path)
        self.assertAlmostEqual(obj.width_mm, 200.0, delta=0.01)
        self.assertNotIn("crop", obj.settings)
        self.document.load([])
        self.dialogs.choice = None
        self.assertIsNone(self.editor.importer.import_image(path))
        self.assertEqual(self.document.objects, [])

    def test_images_without_margins_ask_nothing(self):
        from PIL import Image
        from laser_studio.image.size import content_box
        self.assertIsNone(content_box(Image.new("L", (50, 50), 255)))      # blank page
        self.assertIsNone(content_box(Image.new("L", (50, 50), 90)))       # photo
        thin = Image.new("L", (200, 200), 255)
        thin.paste(0, (3, 3, 197, 197))
        self.assertIsNone(content_box(thin))                                # margins of 1.5 %

    def test_imported_files_join_the_recent_ones(self):
        path = self.page_with_a_disc()
        importer, shown = self.editor.importer, []
        importer.show_recent_files = shown.append
        importer.import_file(path)
        self.assertEqual(shown, [[path]])
        self.dialogs.choice = None                                          # cancelled: not remembered again
        other = os.path.join(os.path.dirname(path), "autre.png")
        os.rename(path, other)
        importer.import_file(other)
        self.assertEqual(shown, [[path]])
        importer.refresh_recent_files()                                     # gone from the disk: not shown
        self.assertEqual(shown[-1], [])

    def test_image_settings_are_one_undo_step_per_slider(self):
        from PIL import Image
        from job_fakes import memory_preferences
        memory_preferences(self)                                        # last algorithm: the default one
        path = os.path.join(tempfile.mkdtemp(), "photo.png")
        Image.new("L", (40, 20), 128).save(path)
        self.editor.importer.import_file(path)
        (obj,) = self.document.objects
        self.select(obj)
        obj.settings = {}
        images = self.editor.images
        for value in (10, 20, 30):                                      # a dragged slider
            images.set_properties(brightness=value)
        images.set_properties(algorithm="Atkinson")
        self.assertEqual((obj.settings, obj.algo), ({"brightness": 30}, "Atkinson"))
        self.assertIsNone(images.set_properties(brightness=30))         # nothing changes
        images.set_properties(brightness=0)                             # neutral value: nothing recorded
        self.assertEqual(obj.settings, {})
        self.document.undo()
        self.document.undo()
        self.assertNotEqual(self.document.objects[0].algo, "Atkinson")
        self.assertEqual(self.document.objects[0].settings, {"brightness": 30})
        self.document.undo()
        self.assertEqual(self.document.objects[0].settings, {})

    def test_unreadable_dxf_is_reported(self):
        path = os.path.join(tempfile.mkdtemp(), "casse.dxf")
        with open(path, "wb") as f:
            f.write(b"\x00\x01binaire")
        self.editor.importer.import_file(path)
        self.assertEqual((self.dialogs.kinds(), self.document.objects), (["error"], []))


class FakeForms:
    """Répond à la place des fenêtres de saisie (EditorForms)."""

    def __init__(self, resize=None, medal=None, text=True):
        self.resize, self.medal_values, self.text_answer = resize, medal, text

    def group_resize(self, width_mm, height_mm):
        return self.resize

    def medal(self, layers):
        return self.medal_values

    def text(self, layers, obj, on_preview, is_new=False, before_apply=lambda: None):
        return self.text_answer


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class SelectionCommandsTests(unittest.TestCase):
    """Opérations sur la sélection reprises du canevas (VectorEditorController) : elles passent par le
    document, une étape d'annulation chacune."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(),
                                             FakeDialogs(), forms=FakeForms())
        self.canvas.nodes_mode_changed.connect(self.editor.on_nodes_mode_changed)       # like builder.py
        self.canvas.selection_changed.connect(self.editor.on_selection_for_nodes)

    def add(self, *objects):
        for obj in objects:
            self.canvas.add_object(obj)
        return objects

    def test_double_click_on_a_path_edits_its_nodes_until_enter(self):
        path = QPainterPath()
        path.addRect(0, 0, 20, 10)
        traced, = self.add(SvgPathObject(local_path_data=path, source_tag="g", layer_id="L1", x_mm=50, y_mm=50))
        hints = []
        self.editor.status.connect(hints.append)
        self.editor.edit_object(traced)
        nodes = self.canvas.nodes
        self.assertTrue(nodes.active)
        self.assertIs(nodes.target_item.obj, traced)
        self.editor.edit_object(traced)                              # double-click on a vertex: not restarted
        self.assertEqual(hints, [tr("vector.nodes_hint")])
        self.canvas.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Return, Qt.KeyboardModifier.NoModifier))
        self.assertFalse(nodes.active)
        self.assertEqual(self.document.objects, [traced])            # path unchanged, nothing to undo
        self.assertFalse(self.document.can_undo())

    def test_node_bar_commands(self):
        traced = self.traced()                                       # rectangle: four corner nodes
        commands = self.editor.commands()
        hints = []
        self.editor.status.connect(hints.append)
        commands["node_smooth"]()                                    # not in node editing: we say so
        self.assertEqual(hints, [tr("vector.nodes_pick_node")])
        self.editor.edit_object(traced)
        nodes = self.canvas.nodes
        nodes.selected = {(0, 1)}
        commands["node_smooth"]()
        corner = nodes.subpaths[0].nodes[1]
        self.assertEqual(corner.kind, "smooth")
        self.assertIsNotNone(corner.handle_in)                       # rounded corner: handles created
        path = traced.local_path()
        self.assertTrue(any(path.elementAt(i).type == QPainterPath.ElementType.CurveToElement
                            for i in range(path.elementCount())))
        commands["segment_line"]()                                   # both segments of the corner: straight lines
        self.assertIsNone(nodes.subpaths[0].segment(0)[1])
        self.assertIsNone(nodes.subpaths[0].segment(1)[1])
        steps = len(self.document._undo_stack)
        commands["segment_curve"]()
        self.assertIsNotNone(nodes.subpaths[0].segment(1)[1])
        self.assertEqual(len(self.document._undo_stack), steps + 1)  # one button: one undo step
        nodes.select_all()
        commands["node_auto"]()                                      # all selected nodes at once
        self.assertEqual({n.kind for n in nodes.subpaths[0].nodes}, {"auto"})
        nodes.selected = {(0, 0), (0, 1)}
        commands["segment_line"]()                                   # the only segment between the two
        self.assertIsNone(nodes.subpaths[0].segment(0)[1])
        self.assertIsNotNone(nodes.subpaths[0].segment(1)[1])

    def traced(self):
        path = QPainterPath()
        path.addRect(0, 0, 20, 10)
        traced, = self.add(SvgPathObject(local_path_data=path, source_tag="g", layer_id="L1", x_mm=50, y_mm=50))
        return traced

    def test_nodes_button_follows_the_node_editing(self):
        traced = self.traced()
        tools = []
        self.editor.draw_tool_changed.connect(tools.append)
        self.canvas.select_objects([traced])
        self.editor.choose_draw_tool("nodes")                      # path selected: its nodes right away
        self.assertTrue(self.canvas.nodes.active)
        self.canvas.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_Enter, Qt.KeyboardModifier.NoModifier))
        self.assertEqual(tools[-1], None)                            # Enter: back to the arrow
        self.editor.edit_object(traced)                              # double-click: the button gets checked too
        self.assertEqual(tools[-1], "nodes")
        self.editor.choose_draw_tool(None)                           # Selection button: exit
        self.assertFalse(self.canvas.nodes.active)

    def test_nodes_button_waits_for_a_path(self):
        traced = self.traced()
        shape, = self.add(TextObject("ABC", layer_id="L1"))
        self.canvas.select_objects([shape])
        self.editor.choose_draw_tool("nodes")                      # a text is not converted into a path
        self.assertFalse(self.canvas.nodes.active)
        self.assertIn(shape, self.document.objects)
        self.canvas.select_objects([traced])                       # click on a path: its nodes
        self.assertTrue(self.canvas.nodes.active)
        self.assertIs(self.canvas.nodes.target_item.obj, traced)

    def test_double_click_on_a_text_opens_its_box(self):
        text, = self.add(TextObject("ABC", layer_id="L1"))
        shown = []
        self.editor.properties_changed.connect(shown.append)
        self.editor.edit_object(text)                                # FakeForms.text: dialog accepted
        self.assertEqual(shown, [text])
        self.assertFalse(self.canvas.nodes.active)

    def test_paste_image_from_system_clipboard(self):
        from PyQt6.QtGui import QColor, QImage
        clipboard = QApplication.clipboard()
        self.addCleanup(clipboard.clear)
        a, = self.add(rect(0, 0))
        self.canvas.select_objects([a])
        self.editor.copy_selected()
        image = QImage(96, 48, QImage.Format.Format_RGB32)          # 96 px at 96 DPI: 25.4 mm wide
        image.fill(QColor("black"))
        clipboard.setImage(image)                                      # copied elsewhere, after the Ctrl+C
        pasted, = self.editor.paste_clipboard()
        self.assertIsInstance(pasted, RasterObject)
        self.assertEqual(pasted.name, tr("vector.pasted_image"))
        self.assertAlmostEqual(pasted.width_mm, 25.4, places=1)
        self.assertEqual(self.editor.selected_objects(), [pasted])
        self.document.undo()                                           # one undo step
        a, = self.document.objects
        self.assertIsInstance(a, ShapeObject)
        self.canvas.select_objects([a])
        self.editor.copy_selected()                                    # Ctrl+C in the editor takes over again
        pasted, = self.editor.paste_clipboard()
        self.assertIsInstance(pasted, ShapeObject)

    def test_copy_paste_duplicate_delete(self):
        a, = self.add(rect(0, 0))
        self.canvas.select_objects([a])
        self.editor.copy_selected()
        pasted = self.editor.paste_clipboard()
        self.assertEqual(len(self.document.objects), 2)
        self.assertEqual(self.editor.selected_objects(), pasted)              # the pasted copy is selected
        copies = self.editor.duplicate_selected()
        self.assertEqual(len(self.document.objects), 3)
        self.canvas.select_objects(copies)
        self.editor.delete_selected()
        self.assertEqual(len(self.document.objects), 2)
        self.document.undo()
        self.assertEqual(len(self.document.objects), 3)

    def test_explode_and_basic_shape(self):
        a, = self.add(rect(0, 0))
        self.canvas.select_objects([a])
        self.assertEqual(len(self.editor.grouping.explode_selection()), 4)               # a rectangle: 4 segments
        shape = self.editor.add_basic_shape("Cercle", 50.0, 50.0, size_mm=10.0)
        self.assertEqual((shape.shape_type, shape.x_mm, shape.y_mm), ("Ellipse", 45.0, 45.0))
        self.assertEqual(self.editor.selected_objects(), [shape])

    def test_polygon_sides_change_in_one_undo_step(self):
        poly, = self.add(ShapeObject(ShapeObject.POLYGON, 20.0, 20.0, sides=6, layer_id="L1"))
        self.canvas.select_objects([poly])
        self.editor.set_selected_sides(7)
        self.editor.set_selected_sides(8)                            # clicks close together: a single step
        self.assertEqual(poly.sides, 8)
        self.document.undo()
        self.assertEqual(self.document.objects[0].sides, 6)
        a, = self.add(rect(0, 0))
        self.canvas.select_objects([a])
        self.editor.set_selected_sides(5)                            # not a polygon: nothing changes
        self.assertEqual(a.sides, 6)

    def test_double_click_on_a_shape_points_to_the_properties(self):
        messages = []
        self.editor.status.connect(messages.append)
        a, = self.add(rect(0, 0))
        self.editor.edit_object(a)
        self.assertEqual(messages, [tr("objects.shape_edit_hint")])

    def test_resize_through_the_form(self):
        a, b = self.add(rect(0, 0), rect(30, 0))
        self.canvas.select_objects([a, b])
        self.editor.forms.resize = (100.0, 20.0)
        self.editor.resize_group()
        self.assertEqual((round(b.x_mm, 6), round(b.width_mm, 6)), (60.0, 40.0))
        self.editor.forms.resize = None                                      # cancelled: nothing changes
        self.editor.resize_group()
        self.assertEqual(round(b.width_mm, 6), 40.0)

    def test_text_follow_resync_and_medal(self):
        text = TextObject(text="ABC", size_mm=5, layer_id="L1")
        ring = ShapeObject("Ellipse", 40, 40, layer_id="L1", x_mm=0, y_mm=0)
        self.add(text, ring)
        self.canvas.select_objects([text, ring])
        self.assertIs(self.editor.text_follow.follow(), text)
        self.assertEqual(text.follow_guide_id, ring.id)
        ring.x_mm += 10
        self.assertEqual(self.editor.text_follow.resync_linked([ring]), 1)            # the text follows the outline
        self.canvas.select_objects([ring])
        self.editor.forms.medal_values = dict(top_text="HAUT", bottom_text="BAS", font_family="DejaVu Sans",
                                              size_mm=4, margin_mm=1, layer_id="L1")
        self.editor.text_follow.medal()
        self.assertEqual(sorted(o.text for o in self.editor.selected_objects()), ["BAS", "HAUT"])


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class ArrangeTests(unittest.TestCase):
    def test_align_offsets(self):
        a, b = rect(10, 0), rect(60, 30)
        self.assertEqual(arrange.align_offsets([a, b], "left"), [(0.0, 0.0), (-50.0, 0.0)])
        self.assertEqual(arrange.align_offsets([a, b], "bottom"), [(0.0, 0.0), (0.0, -30.0)])

    def test_distribute_offsets_vertical(self):
        a, b, c = rect(0, 0), rect(0, 50), rect(0, 60)
        moves = {id(o): d for o, d in arrange.distribute_offsets([c, a, b], "v")}
        self.assertEqual((moves[id(a)], moves[id(c)]), (0.0, 0.0))
        self.assertAlmostEqual(moves[id(b)], -20.0)              # 20 mm gap on either side

    def test_resize_without_anchor_keeps_the_origin(self):
        a = rect(10, 10)
        arrange.resize_shape(a, 40.0, 30.0)
        self.assertEqual((a.x_mm, a.y_mm, a.width_mm, a.height_mm), (10, 10, 40.0, 30.0))


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class TabCommandsTests(unittest.TestCase):
    """Onglet de l'éditeur (ui/vector_editor/tab.py) : chaque bouton a son action dans le contrôleur."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        from laser_studio.ui.vector_editor.tab import VectorEditorTab
        self.layers = LayersModel()
        self.canvas = VectorCanvasView(self.layers, document=VectorDocument())
        self.dialogs = FakeDialogs()
        self.editor = VectorEditorController(self.canvas.document, self.canvas, self.layers, MachineConfig(),
                                             self.dialogs)
        self.tab = VectorEditorTab(self.canvas)
        self.addCleanup(self.tab.deleteLater)

    def test_mirror_rotate_and_lock_the_selection(self):
        commands = self.editor.commands()
        a = self.canvas.add_object(ShapeObject("Rectangle", 10, 4, layer_id=self.layers.layers[0].id, x_mm=10)).obj
        self.canvas.select_objects([a])
        commands["mirror_h"]()
        self.assertTrue(a.mirror_h)
        commands["rotate_step_ccw"]()
        self.assertAlmostEqual(a.rotation_deg, 15.0)
        commands["lock"]()
        self.assertTrue(a.is_locked())
        commands["mirror_v"]()                                    # locked: no longer transformed
        self.assertFalse(a.mirror_v)
        commands["unlock_all"]()
        self.assertFalse(a.is_locked())
        self.canvas.document.undo()                                # each action: one undo step
        self.assertTrue(self.canvas.objects[0].is_locked())

    def test_construction_and_shape_settings(self):
        commands = self.editor.commands()
        star = ShapeObject(ShapeObject.STAR, 20, 20, sides=5, layer_id=self.layers.layers[0].id)
        self.canvas.add_object(star)
        self.canvas.select_objects([star])
        self.editor.set_selected_shape_value("corner_radius_mm", 1.5)
        self.editor.set_selected_sides(7)
        self.assertEqual((star.corner_radius_mm, star.sides), (1.5, 7))
        commands["construction"]()
        self.assertTrue(star.is_construction())
        self.assertEqual(star.engraving_parts(), [])               # never engraved
        commands["construction"]()
        self.assertFalse(star.is_construction())

    def test_boolean_buttons_divide_and_flatten(self):
        commands = self.editor.commands()
        layer = self.layers.layers[0].id
        a = ShapeObject("Rectangle", 10, 10, layer_id=layer, x_mm=0, y_mm=0)
        b = ShapeObject("Rectangle", 10, 10, layer_id=layer, x_mm=5, y_mm=5)
        for obj in (a, b):
            self.canvas.add_object(obj)
        self.canvas.select_objects([a])
        self.assertFalse(self.tab.edit_actions["union"].isEnabled())     # a single object: nothing to combine
        self.canvas.select_objects([a, b])
        self.assertTrue(self.tab.edit_actions["divide"].isEnabled())
        commands["divide"]()
        self.assertEqual(len(self.canvas.objects), 3)                    # three regions
        self.canvas.document.undo()
        self.canvas.select_objects(list(self.canvas.objects))
        commands["union_group"]()                                        # Shift + button: editable group
        group, = self.canvas.objects
        self.assertTrue(group.is_boolean())
        commands["flatten"]()
        flat, = self.canvas.objects
        self.assertEqual(flat.kind, "svg_path")
        self.assertAlmostEqual(flat.world_path().boundingRect().width(), 15.0, places=3)

    def test_boolean_buttons_fuse_into_one_path_in_one_undo_step(self):
        """Comme Inkscape : Union donne un seul tracé (un seul ensemble de nœuds), sur le calque du dessous."""
        commands = self.editor.commands()
        bottom, top = self.layers.layers[0].id, self.layers.layers[1].id
        a = ShapeObject("Rectangle", 10, 10, layer_id=bottom, x_mm=0, y_mm=0)
        b = ShapeObject("Rectangle", 10, 10, layer_id=top, x_mm=5, y_mm=5)
        for obj in (a, b):
            self.canvas.add_object(obj)
        self.canvas.select_objects([a, b])
        commands["union"]()
        fused, = self.canvas.objects
        self.assertEqual(fused.kind, "svg_path")
        self.assertEqual(fused.layer_id, bottom)
        self.assertAlmostEqual(fused.world_path().boundingRect().width(), 15.0, places=3)
        self.canvas.document.undo()                                       # a single step
        self.assertEqual(len(self.canvas.objects), 2)
        self.canvas.select_objects(list(self.canvas.objects))
        commands["difference"]()
        cut, = self.canvas.objects
        self.assertAlmostEqual(cut.world_path().boundingRect().width(), 10.0, places=3)
        far = ShapeObject("Rectangle", 5, 5, layer_id=bottom, x_mm=50, y_mm=50)
        self.canvas.add_object(far)
        self.canvas.select_objects([cut, far])
        self.assertIsNone(commands["intersection"]())                     # nothing in common: nothing changes
        self.assertEqual(len(self.canvas.objects), 2)

    def test_path_retouches_replace_the_path_in_one_undo_step(self):
        from laser_studio.vector import path_ops
        commands = self.editor.commands()
        layer = self.layers.layers[0].id
        line = path_ops.world_path_to_svg_object(_polyline([(0, 0), (5, 0.01), (10, 0), (10, 10)]), layer, "path")
        self.canvas.add_object(line)
        self.canvas.select_objects([line])
        commands["simplify"]()
        simple, = self.canvas.objects
        self.assertEqual(simple.world_path().elementCount(), 3)
        self.canvas.document.undo()
        self.assertEqual(self.canvas.objects[0].world_path().elementCount(), 4)
        self.canvas.select_objects(list(self.canvas.objects))
        self.dialogs.number = 2.0
        commands["stroke_outline"]()
        band, = self.canvas.objects
        self.assertAlmostEqual(band.world_path().boundingRect().height(), 12.0, places=1)   # 2 mm line

    def test_close_gaps_joins_separate_lines(self):
        from laser_studio.vector import path_ops
        layer = self.layers.layers[0].id
        parts = [path_ops.world_path_to_svg_object(_polyline(pts), layer, "path")
                 for pts in ([(0, 0), (10, 0)], [(10.2, 0), (10, 10)], [(0, 0.1), (10, 10)])]
        for part in parts:
            self.canvas.add_object(part)
        self.canvas.select_objects(parts)
        self.dialogs.number = 0.5
        self.editor.commands()["close_gaps"]()
        joined, = self.canvas.objects
        self.assertTrue(path_ops.can_offset(joined))                     # closed outline

    def test_punch_cut_with_line_and_open_group(self):
        from laser_studio.vector import boolean_ops, path_ops
        from laser_studio.models.vector_objects import GroupObject
        commands = self.editor.commands()
        layer = self.layers.layers[0].id
        plate = ShapeObject("Rectangle", 20, 20, layer_id=layer, x_mm=0, y_mm=0)
        hole = ShapeObject("Rectangle", 4, 4, layer_id=layer, x_mm=8, y_mm=8)
        for obj in (plate, hole):
            self.canvas.add_object(obj)
        self.canvas.select_objects([plate, hole])
        commands["punch"]()
        pierced, = self.canvas.objects                                    # the tool disappears
        self.assertEqual(len(path_ops._tuples(pierced.world_path())), 2)  # outline and hole
        line = path_ops.world_path_to_svg_object(_polyline([(4, -5), (4, 25)]), layer, "path")
        self.canvas.add_object(line)
        self.canvas.select_objects([pierced, line])
        pieces = commands["cut_with_line"]()
        self.assertEqual(len(pieces), 2)
        self.assertEqual(len(self.canvas.objects), 3)                     # two pieces and the line
        self.canvas.select_objects(pieces)
        commands["union_group"]()
        group = next(o for o in self.canvas.objects if isinstance(o, GroupObject))
        self.editor.edit_object(group)                                    # double-click: the group opens
        self.assertFalse(any(isinstance(o, GroupObject) for o in self.canvas.objects))
        self.assertEqual(len(self.canvas.objects), 3)
        self.canvas.scene_obj.clearSelection()
        commands["close_group"]()
        again = next(o for o in self.canvas.objects if isinstance(o, GroupObject))
        self.assertEqual(again.operation, boolean_ops.UNION)

    def test_hovering_a_boolean_button_previews_the_result(self):
        layer = self.layers.layers[0].id
        a = ShapeObject("Rectangle", 10, 10, layer_id=layer, x_mm=0, y_mm=0)
        b = ShapeObject("Rectangle", 10, 10, layer_id=layer, x_mm=5, y_mm=0)
        for obj in (a, b):
            self.canvas.add_object(obj)
        self.canvas.select_objects([a, b])
        grouping = self.editor.grouping
        shown = []
        self.canvas.show_overlay = lambda path=None, show=self.canvas.show_overlay: (shown.append(path), show(path))
        with mock.patch.object(boolean_ops, "combine", wraps=boolean_ops.combine) as combine:
            grouping.preview_operation("union")
            grouping.preview_operation("")                                # the mouse only passes by
            self.assertFalse(grouping.preview_timer.isActive())
            combine.assert_not_called()
            grouping.preview_operation("union")
            grouping.preview_timer.timeout.emit()                         # it stops on the button
            combine.assert_called_once()
            self.assertTrue(self.canvas._overlay.isVisible())
            self.assertAlmostEqual(shown[-1].boundingRect().width(), 15.0, places=3)
            grouping.preview_operation("")
            self.assertFalse(self.canvas._overlay.isVisible())

    def test_no_preview_when_it_would_freeze_the_window(self):
        layer = self.layers.layers[0].id
        objects = [ShapeObject("Rectangle", 10, 10, layer_id=layer, x_mm=i, y_mm=0) for i in range(100)]
        for obj in objects:
            self.canvas.add_object(obj)
        messages = []
        self.editor.status.connect(messages.append)
        self.canvas.select_objects(objects)
        with mock.patch.object(boolean_ops, "combine", return_value=boolean_ops.QPainterPath()) as combine, \
                mock.patch.object(boolean_ops, "divide", return_value=[]) as divide:
            for operation, computed in (("exclusion", 0), ("divide", 0), ("union", 1)):
                self.editor.grouping.preview_operation(operation)
                self.editor.grouping.preview_timer.timeout.emit()
                self.assertEqual(combine.call_count + divide.call_count, computed)
            self.assertEqual(len(messages), 2)
            self.canvas.select_objects(objects[:20])                      # fewer objects: the preview comes back
            self.editor.grouping.preview_operation("exclusion")
            self.editor.grouping.preview_timer.timeout.emit()
            self.assertEqual(combine.call_count, 2)

    def test_transform_window_with_copies_and_scale_by_measure(self):
        layer = self.layers.layers[0].id
        square = ShapeObject("Rectangle", 10, 10, layer_id=layer, x_mm=0, y_mm=0)
        self.canvas.add_object(square)
        self.canvas.select_objects([square])
        self.dialogs.values = [20.0, 0.0, 50.0, 0.0, 0.0, 2]          # 2 copies, 20 mm to the right, half size
        copies = self.editor.commands()["transform"]()
        self.assertEqual(len(self.canvas.objects), 3)
        widths = [round(o.world_path().boundingRect().width(), 2) for o in copies]
        self.assertEqual(widths, [5.0, 2.5])
        self.canvas.document.undo()
        square = self.canvas.objects[0]
        self.canvas.select_objects([square])
        self.canvas.measure.last_length = 5.0                          # the measurement taken on the canvas
        self.dialogs.number = 20.0
        self.assertTrue(self.editor.commands()["scale_by_measure"]())
        self.assertAlmostEqual(square.world_path().boundingRect().width(), 40.0, places=3)

    def test_typed_and_angled_guides(self):
        self.dialogs.values = [10.0, 20.0, 30.0]
        self.editor.transforms.edit_guide(-1, 0.0, 0.0)
        self.assertEqual(self.canvas.document.guides, [("a", 10.0, 20.0, 30.0)])
        self.dialogs.values = [0.0, 15.0, 0.0]                         # angle 0: becomes horizontal
        self.editor.transforms.edit_guide(0, 0.0, 0.0)
        self.assertEqual(self.canvas.document.guides, [("h", 15.0)])
        self.canvas.document.set_guides([["a", 0, 0, 45], ["v", 5]])          # as saved in the project
        self.assertEqual(self.canvas.document.guides, [("a", 0.0, 0.0, 45.0), ("v", 5.0)])

    def test_offset_makes_several_copies(self):
        layer = self.layers.layers[0].id
        square = ShapeObject("Rectangle", 10, 10, layer_id=layer, x_mm=20, y_mm=20)
        self.canvas.add_object(square)
        self.canvas.select_objects([square])
        self.dialogs.values = [1.0, 3]
        self.editor.commands()["offset"]()
        self.assertEqual(len(self.canvas.objects), 4)
        widths = sorted(round(o.world_path().boundingRect().width(), 1) for o in self.canvas.objects)
        self.assertEqual(widths, [10.0, 12.0, 14.0, 16.0])

    def test_select_similar_invert_open_order_and_paste_in_place(self):
        from laser_studio.vector import path_ops
        from laser_studio.vector.bezier_nodes import Node, Subpath
        commands = self.editor.commands()
        first = self.layers.layers[0].id
        a = ShapeObject("Rectangle", 10, 10, layer_id=first, x_mm=0)
        b = ShapeObject("Rectangle", 10, 10, layer_id=first, x_mm=20)
        c = ShapeObject("Ellipse", 30, 10, layer_id=first, x_mm=40)
        line = path_ops.subpaths_object([Subpath([Node(0, 50), Node(10, 50)])], a)
        for obj in (a, b, c, line):
            self.canvas.add_object(obj)

        def chosen():                                               # the scene order is not fixed
            return {id(obj) for obj in self.editor.selected_objects()}
        self.canvas.select_objects([a])
        commands["select_same_size"]()
        self.assertEqual(chosen(), {id(a), id(b)})
        commands["select_invert"]()
        self.assertEqual(chosen(), {id(c), id(line)})
        commands["select_open"]()
        self.assertEqual(chosen(), {id(line)})
        commands["select_next"]()                                   # Tab: the next one, wrapping to the first
        self.assertEqual(chosen(), {id(a)})
        commands["raise_top"]()
        self.assertIs(self.canvas.objects[-1], a)
        commands["lower"]()
        self.assertIs(self.canvas.objects[-2], a)
        self.canvas.select_objects([c])
        self.editor.copy_selected()
        pasted, = commands["paste_in_place"]()
        self.assertEqual((pasted.x_mm, pasted.y_mm), (c.x_mm, c.y_mm))

    def test_laser_view_shows_order_and_problems(self):
        from laser_studio.controllers.laser_view import LaserViewController
        from laser_studio.models.layer_modes import MODE_CUT
        cut = next(layer for layer in self.layers.layers if layer.mode == MODE_CUT)
        for x in (10, 10):                                              # the same square twice
            self.canvas.add_object(ShapeObject("Rectangle", 20, 20, layer_id=cut.id, x_mm=x, y_mm=10))
        laser = LaserViewController(self.editor, None)
        messages = []
        self.editor.status.connect(messages.append)
        laser.set_enabled(True)
        self.assertEqual([code for _obj, code in laser.issues], ["duplicate"])
        self.assertIs(laser.issues[0][0], self.canvas.objects[1])
        self.assertTrue(self.canvas.laser_view.items)                   # paths, numbers, arrows, red halo
        self.assertIn("1", messages[-1])
        laser.set_enabled(False)
        self.assertEqual(self.canvas.laser_view.items, [])

    def test_every_command_of_the_tab_has_an_action(self):
        from laser_studio.ui.vector_editor.tab import COMMANDS
        from laser_studio.controllers.generators import GeneratorsController
        from laser_studio.controllers.layout import LayoutController
        from laser_studio.controllers.plates import PlatesController
        layout = LayoutController(self.editor, forms=None)
        parts = [self.editor.commands(), GeneratorsController(self.editor, layout, forms=None).commands(),
                 layout.commands(), PlatesController(self.editor).commands()]
        names = [name for part in parts for name in part]
        self.assertEqual(len(names), len(set(names)))                  # no command handled twice
        # The buttons of the tab, plus the keyboard and right-click commands of the canvas.
        keyboard = {"copy", "cut", "zoom_plate", "paste", "group", "ungroup", "resize", "close_path",
                    "mirror_h", "mirror_v",
                    "rotate_step_ccw", "rotate_step_cw", "lock", "unlock_all", "construction", "flatten", "weld",
                    "punch", "cut_with_line", "close_group", "transform", "scale_by_measure", "concentric", "notches",
                    "stencil_bridges", "simplify", "smooth", "reverse", "close_gaps", "stroke_outline",
                    "outline_grow", "outline_shrink",
                    "paste_in_place", "select_invert", "select_open", "select_next", "select_previous", "raise",
                    "lower", "raise_top", "lower_bottom", "align_center", "select_same_layer", "select_same_kind",
                    "select_same_size"}
        keyboard |= {f"sketch_{name}" for name in ("horizontal", "vertical", "parallel", "perpendicular", "equal",
                                                   "midpoint", "fix", "make", "edit", "dimension", "unconstrain",
                                                   "parameters", "exit", "curves_refused", "new")}   # sketch
        # Shift + boolean button: editable combined group
        keyboard |= {f"{operation}_group" for operation in ("union", "difference", "intersection", "exclusion")}
        # Right click of node editing, also in the action search (F3)
        keyboard |= {"segment_delete", "segment_dissolve", "segment_split", "node_cut", "node_dissolve", "node_link",
                     "node_separate", "node_merge_center", "node_merge_first", "node_merge_last", "nodes_exit",
                     "text_resync"}
        keyboard |= {"delete_all", "zoom_in", "zoom_out"}              # right click in empty space
        self.assertEqual(sorted(set(COMMANDS) | keyboard), sorted(names))   # "library": generators page
        self.assertTrue(all(callable(action) for part in parts for action in part.values()))

    def test_buttons_emit_their_command(self):
        got = []
        self.tab.command.connect(got.append)
        self.tab.top_buttons["import"].click()
        next(a for a in self.tab.edit_toolbar.actions() if a.text() == tr("ui.vector_generators")).trigger()
        self.tab.edit_actions["nesting"].trigger()                      # in the "Arrange" menu
        self.tab.edit_actions["rotate"].trigger()
        self.assertEqual(got, ["import", "generators", "nesting", "rotate"])

    def test_rare_tools_are_grouped_in_named_menus(self):
        # Edit bar: the rarer tools are in "Arrange", "Combine" and "Paths and texts",
        # each with its name written in the menu.
        bar = self.tab.edit_toolbar
        buttons = [a for a in bar.actions() if not a.isSeparator()]
        arrange, paths = self.tab.group_actions["arrange"], self.tab.group_actions["paths"]
        self.assertEqual([a.text() for a in self.tab.group_actions["combine"].menu().actions()],
                         [self.tab.edit_actions[n].text() for n in ("union", "difference", "intersection",
                                                                    "exclusion", "divide")])
        self.assertIn(arrange, buttons)
        self.assertEqual([a.text() for a in arrange.menu().actions()],
                         [self.tab.edit_actions[n].text() for n in ("serial", "circular", "nesting", "plates_split",
                                                                    "plate_add", "jig")])
        self.assertEqual(len(paths.menu().actions()), 6)             # including Offset, Cut around
        self.assertFalse(any(a.text().startswith("🧩") for a in arrange.menu().actions()))   # no emoji
        self.assertEqual(bar.widgetForAction(arrange).popupMode(), QToolButton.ToolButtonPopupMode.InstantPopup)
        self.assertEqual(arrange.toolTip(), tr("vector.group_arrange_tip"))

    def test_draw_tool_goes_through_the_controller(self):
        self.tab.draw_tool_requested.connect(self.editor.choose_draw_tool)
        self.editor.draw_tool_changed.connect(self.tab.show_draw_tool)
        self.tab.draw_buttons["circle"].trigger()
        self.assertEqual(self.canvas.draw_tool, "circle")
        self.assertEqual([k for k, a in self.tab.draw_buttons.items() if a.isChecked()], ["circle"])
        self.layers.layers.clear()                              # no layer: tool refused, selection checked
        self.tab.draw_buttons["polyline"].trigger()
        self.assertIsNone(self.canvas.draw_tool)
        self.assertEqual([k for k, a in self.tab.draw_buttons.items() if a.isChecked()], [None])
        self.assertEqual(self.dialogs.kinds(), ["warning"])

    def test_snap_settings_reach_the_canvas(self):
        self.tab.snap_check.setChecked(True)
        self.tab.snap_step_spin.setValue(2.5)
        self.assertEqual((self.canvas.snap_enabled, self.canvas.snap_step_mm), (True, 2.5))


if __name__ == "__main__":
    unittest.main()
