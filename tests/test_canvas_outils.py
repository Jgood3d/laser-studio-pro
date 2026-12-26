"""Outils du canevas de « Préparer » : contour décalé d'un texte (Décaler le contour, Ctrl+) et Ctrl+(), Convertir en
tracé, Cadrer, et sortie des nœuds quand un autre objet est choisi."""
import unittest

import numpy as np

import support  # noqa: F401

try:
    from PyQt6.QtCore import QEvent, QPointF, Qt
    from PyQt6.QtGui import QKeyEvent
    from PyQt6.QtTest import QTest

    from laser_studio.controllers.path_actions import OUTLINE_STEP_MM
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.gcode.raster_objects import encode_image
    from laser_studio.models.vector_objects import (GroupObject, RasterObject, ShapeObject, SketchObject, SvgPathObject,
                                                    TextObject)
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio.ui.vector_editor import shortcuts
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.vector import boolean_ops, path_ops, sketch
    from laser_studio.vector.order import nesting_depths
except ImportError:
    VectorEditorController = None


def _polygons(path):
    return [[(p.x(), p.y()) for p in poly] for poly in path_ops.path_to_polylines(path)]


def _area(poly):
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]))) / 2


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class CanvasToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        load_bundled_fonts()

    def setUp(self):
        self.document, self.layers = VectorDocument(), LayersModel()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.canvas.resize(900, 700)
        self.canvas.set_work_area(400, 300)
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), dialogs=None)
        commands = self.editor.commands()
        self.canvas.command_requested.connect(lambda name: commands[name]())                  # like builder.py
        self.canvas.tool_requested.connect(self.editor.choose_draw_tool)
        self.canvas.nodes_mode_changed.connect(self.editor.on_nodes_mode_changed)
        self.canvas.selection_changed.connect(self.editor.on_selection_for_nodes)
        self.layer = self.layers.layers[0].id
        self.text = self.document.add(TextObject("Porte clef", font_family="Rubik", size_mm=20, layer_id=self.layer,
                                                 x_mm=20, y_mm=60))

    def key(self, key, modifiers=Qt.KeyboardModifier.NoModifier):
        QTest.keyClick(self.canvas, key, modifiers)

    # -- offset outline of a text

    def test_text_outline_is_smooth_closed_and_encloses_every_letter(self):
        text_path = self.text.world_path()
        letters = _polygons(text_path)
        # Cause of the defect: curves flattened to within 1 mm, an "o" became a hexagon.
        self.assertGreater(min(len(poly) for poly in letters if _area(poly) > 5), 20)
        outline = path_ops.offset_path(text_path, 2.0, outer=True)
        polys = _polygons(outline)
        self.assertTrue(polys)
        self.assertEqual(set(nesting_depths(polys)), {0})                  # no hole
        self.assertGreater(min(_area(poly) for poly in polys), 20.0)       # no stray sliver
        for poly in polys:
            self.assertAlmostEqual(poly[0][0], poly[-1][0], places=6)      # closed
            self.assertAlmostEqual(poly[0][1], poly[-1][1], places=6)
        for poly in letters:
            for x, y in poly:
                self.assertTrue(outline.contains(QPointF(x, y)), (x, y))
        grown, box = outline.boundingRect(), text_path.boundingRect()
        for a, b in ((grown.left(), box.left() - 2), (grown.right(), box.right() + 2),
                     (grown.top(), box.top() - 2), (grown.bottom(), box.bottom() + 2)):
            self.assertAlmostEqual(a, b, delta=0.1)

    def test_offset_rounds_corners_and_moves_holes_the_other_way(self):
        plate = path_ops.polygon_path([(0, 0), (40, 0), (40, 40), (0, 40)])
        plate.addPath(path_ops.polygon_path([(10, 10), (20, 10), (20, 20), (10, 20)]))
        polys = sorted(_polygons(path_ops.offset_path(plate, 2.0)), key=_area)
        # Rounded corners; allowed deviation: 0.015 mm over the outline (computed through a 0.02 mm per pixel image).
        self.assertAlmostEqual(_area(polys[1]), 44 * 44 - (4 - 3.14159) * 4, delta=176 * 0.015)
        self.assertAlmostEqual(_area(polys[0]), 36.0, delta=24 * 0.015)                    # the hole shrinks
        self.assertTrue(path_ops.offset_path(plate, -25.0).isEmpty())                     # nothing left

    def test_offset_dialog_gives_a_text_a_single_base(self):
        class Dialogs:
            @staticmethod
            def ask_values(_title, _fields):
                return [2.0, 1]
        self.editor.dialogs = Dialogs()
        self.canvas.select_objects([self.text])
        created = self.editor.paths.offset_selection()
        self.assertEqual(len(created), 1)
        self.assertEqual(set(nesting_depths(_polygons(created[0].world_path()))), {0})

    # -- Cut around…

    class _Dialogs:
        """Réponses toutes prêtes : marge, forme choisie pour une image."""

        def __init__(self, margin=2.0, shape="silhouette"):
            self.margin, self.shape, self.infos = margin, shape, []

        def ask_values(self, _title, _fields):
            return None if self.margin is None else [self.margin]

        def choose(self, _title, _text, _choices):
            return self.shape

        def info(self, _title, text):
            self.infos.append(text)

        def warning(self, *_args):
            self.infos.append("warning")

    def raster(self, alpha_disc=True, **kwargs):
        """Image de 40 x 20 mm : un disque de 12 mm sur un fond (transparent, ou blanc si `alpha_disc` est faux)."""
        rows, columns = np.mgrid[0:100, 0:200]
        disc = (rows - 50) ** 2 + (columns - 100) ** 2 <= 30 ** 2
        if alpha_disc:
            gray, alpha = np.full((100, 200), 128, np.uint8), np.where(disc, 255, 0).astype(np.uint8)
        else:
            gray, alpha = np.where(disc, 20, 255).astype(np.uint8), np.full((100, 200), 255, np.uint8)
        return self.document.add(RasterObject(image_b64=encode_image(gray, alpha), width_mm=40.0, height_mm=20.0,
                                              layer_id=self.layer, x_mm=50, y_mm=100, **kwargs))

    def cut_around(self, obj, **answers):
        self.editor.dialogs = self._Dialogs(**answers)
        self.canvas.select_objects([obj])
        return self.editor.paths.cut_around_selection()

    def test_cut_around_a_vector_object_makes_a_cut_contour_beside_it(self):
        box = self.text.world_path().boundingRect()
        created = self.cut_around(self.text, margin=3.0)
        self.assertEqual(len(created), 1)
        self.assertEqual(created[0].layer_id, self.layers.layer_for_role("cut").id)
        self.assertNotEqual(created[0].layer_id, self.text.layer_id)               # the object stays on its layer
        self.assertIn(self.text, self.document.objects)
        self.assertAlmostEqual(created[0].world_path().boundingRect().width(), box.width() + 6, delta=0.2)
        self.assertEqual(set(nesting_depths(_polygons(created[0].world_path()))), {0})  # holes filled
        self.assertEqual(self.editor.selected_objects(), created)

    def test_cut_around_an_image_rectangle_has_square_corners_and_the_margin(self):
        image = self.raster()
        frame = image.world_path().boundingRect()
        created = self.cut_around(image, margin=3.0, shape="rectangle")
        box = created[0].world_path().boundingRect()
        self.assertAlmostEqual(box.width(), frame.width() + 6, delta=0.01)
        self.assertAlmostEqual(box.height(), frame.height() + 6, delta=0.01)
        self.assertAlmostEqual(box.center().x(), frame.center().x(), delta=0.01)
        self.assertEqual(len(_polygons(created[0].world_path())[0]), 5)             # 4 corners, closed: not rounded

    def test_cut_around_an_image_rectangle_follows_its_rotation(self):
        image = self.raster()
        image.rotation_deg = 90.0
        frame = image.world_path().boundingRect()
        created = self.cut_around(image, margin=0.0, shape="rectangle")
        box = created[0].world_path().boundingRect()
        self.assertAlmostEqual(box.width(), frame.width(), delta=0.01)
        self.assertAlmostEqual(box.height(), frame.height(), delta=0.01)
        self.assertGreater(box.height(), box.width())                               # 20 x 40: rotated

    def test_cut_around_a_cut_out_image_follows_its_piece(self):
        image = self.raster(alpha_disc=True)
        created = self.cut_around(image, margin=1.0, shape="silhouette")
        box, frame = created[0].world_path().boundingRect(), image.world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 12 + 2, delta=0.5)  # 12 mm disc + 1 mm around
        self.assertAlmostEqual(box.height(), 12 + 2, delta=0.5)
        self.assertAlmostEqual(box.center().x(), frame.center().x(), delta=0.3)
        self.assertAlmostEqual(box.center().y(), frame.center().y(), delta=0.3)

    def test_cut_around_a_photo_follows_its_subject_on_a_plain_background(self):
        image = self.raster(alpha_disc=False)
        created = self.cut_around(image, margin=0.5, shape="silhouette")
        box = created[0].world_path().boundingRect()
        self.assertLess(box.width(), 20)                                            # the subject, not the 40 mm frame
        self.assertGreater(box.width(), 12)

    def test_cut_around_a_plain_image_falls_back_on_the_rectangle(self):
        gray = np.full((50, 100), 200, np.uint8)
        image = self.document.add(RasterObject(image_b64=encode_image(gray, np.full((50, 100), 255, np.uint8)),
                                               width_mm=30.0, height_mm=15.0, layer_id=self.layer, x_mm=10, y_mm=10))
        statuses = []
        self.editor.status.connect(statuses.append)
        created = self.cut_around(image, margin=1.0, shape="silhouette")
        self.assertAlmostEqual(created[0].world_path().boundingRect().width(), 32.0, delta=0.01)
        self.assertEqual(len(statuses), 1)

    def test_cut_around_cancelled_or_without_target_does_nothing(self):
        before = len(self.document.objects)
        self.assertEqual(self.cut_around(self.text, margin=None), [])
        self.assertEqual(len(self.document.objects), before)
        self.canvas.select_objects([])
        self.assertEqual(self.editor.paths.cut_around_selection(), [])
        self.assertEqual(len(self.editor.dialogs.infos), 1)

    # -- Ctrl+) and Ctrl+(

    def test_ctrl_parentheses_grow_and_shrink_the_same_outline(self):
        box = self.text.world_path().boundingRect()
        self.canvas.select_objects([self.text])
        self.key(Qt.Key.Key_ParenRight, Qt.KeyboardModifier.ControlModifier)
        self.key(Qt.Key.Key_ParenRight, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        contours = [obj for obj in self.document.objects if getattr(obj, "outline_of", None)]
        self.assertEqual(len(contours), 1)
        contour = contours[0]
        self.assertEqual((contour.outline_of, contour.outline_mm, contour.layer_id), (self.text.id, 2.0, self.layer))
        self.assertIn(self.text, self.document.objects)
        self.assertLess(self.document.objects.index(contour), self.document.objects.index(self.text))   # below
        self.assertEqual(self.editor.selected_objects(), [contour])
        self.assertAlmostEqual(contour.world_path().boundingRect().width(), box.width() + 4, delta=0.1)
        # Recomputed from the text, not from the previous outline: same shape as a direct 1 mm offset.
        self.key(Qt.Key.Key_ParenLeft, Qt.KeyboardModifier.ControlModifier)
        self.assertEqual(contour.outline_mm, 1.0)
        direct = path_ops.offset_path(self.text.world_path(), 1.0, outer=True).boundingRect()
        self.assertAlmostEqual(contour.world_path().boundingRect().width(), direct.width(), places=3)
        self.key(Qt.Key.Key_ParenLeft, Qt.KeyboardModifier.ControlModifier)                # 0: it disappears
        self.assertNotIn(contour, self.document.objects)
        self.assertEqual(self.editor.selected_objects(), [self.text])

    def test_close_presses_are_one_undo_step_and_spaced_ones_are_not(self):
        before = self.document.serialize()
        self.canvas.select_objects([self.text])
        self.editor.paths.outline_step(OUTLINE_STEP_MM)
        self.editor.paths.outline_step(OUTLINE_STEP_MM)
        self.editor.paths._last_outline_time = -1e9                       # later press
        self.editor.paths.outline_step(OUTLINE_STEP_MM)
        self.document.undo()
        self.assertEqual([getattr(o, "outline_mm", None) for o in self.document.objects], [2.0, None])
        self.document.undo()
        self.assertEqual(self.document.serialize(), before)

    def test_shortcuts_in_azerty_and_qwerty(self):
        ctrl, shift = Qt.KeyboardModifier.ControlModifier, Qt.KeyboardModifier.ShiftModifier

        def command(key, modifiers=Qt.KeyboardModifier.NoModifier):
            return shortcuts.key_command(QKeyEvent(QEvent.Type.KeyPress, key, modifiers))

        for modifiers in (ctrl, ctrl | shift):                  # AZERTY without Shift, QWERTY with
            self.assertEqual(command(Qt.Key.Key_ParenRight, modifiers), "outline_grow")
            self.assertEqual(command(Qt.Key.Key_ParenLeft, modifiers), "outline_shrink")
        self.assertIsNone(command(Qt.Key.Key_ParenRight, ctrl | Qt.KeyboardModifier.AltModifier))
        self.assertEqual(command(Qt.Key.Key_0, ctrl | shift), "zoom_plate")                    # unchanged
        self.assertEqual(command(Qt.Key.Key_4), "zoom_fit")
        self.assertEqual(command(Qt.Key.Key_4, shift), "zoom_fit")                             # top-row 4 on AZERTY
        self.assertEqual(command(Qt.Key.Key_Apostrophe), "zoom_fit")                           # … without Shift
        self.assertEqual(command(Qt.Key.Key_4, Qt.KeyboardModifier.KeypadModifier), "zoom_fit")
        self.assertNotEqual(command(Qt.Key.Key_4, ctrl), "zoom_fit")
        self.assertEqual(shortcuts.command_shortcut("outline_grow"), "Ctrl+)")
        self.assertEqual(shortcuts.command_shortcut("zoom_fit"), "4")

    # -- Convert to path

    def test_convert_text_to_path_keeps_place_and_holes(self):
        self.text.rotation_deg, self.text.name = 15.0, "Titre"
        before = self.text.world_path()
        self.canvas.select_objects([self.text])
        self.editor.commands()["to_path"]()
        path = self.document.objects[-1]
        self.assertIsInstance(path, SvgPathObject)
        self.assertEqual((path.id, path.name, path.layer_id, path.rotation_deg, path.x_mm, path.y_mm),
                         (self.text.id, "Titre", self.layer, 15.0, 20, 60))
        self.assertEqual(self.editor.selected_objects(), [path])
        after = path.world_path()
        self.assertAlmostEqual(after.boundingRect().width(), before.boundingRect().width(), places=3)
        polys = _polygons(before)
        hole = next(poly for poly, depth in zip(polys, nesting_depths(polys)) if depth == 1)
        middle = QPointF(sum(x for x, _y in hole) / len(hole), sum(y for _x, y in hole) / len(hole))
        self.assertFalse(after.contains(middle))                           # the hole of a letter stays a hole
        self.assertTrue(self.canvas.nodes.enter(self.canvas.item_for(path)))
        self.canvas.nodes.exit()
        self.document.undo()
        self.assertEqual(self.document.objects[0].kind, "text")

    def _same_outline(self, before, after):
        """Same points in the same places: a wrong mirror or rotation would move them."""
        polys_before, polys_after = _polygons(before), _polygons(after)
        self.assertEqual([len(poly) for poly in polys_before], [len(poly) for poly in polys_after])
        for poly_before, poly_after in zip(polys_before, polys_after):
            for (x0, y0), (x1, y1) in zip(poly_before, poly_after):
                self.assertAlmostEqual(x0, x1, places=3)
                self.assertAlmostEqual(y0, y1, places=3)

    def test_convert_every_shape_and_sketch_keeps_rotation_and_mirrors(self):
        objects = [ShapeObject(kind, 30, 20, layer_id=self.layer, x_mm=150, y_mm=80) for kind in (
            "Rectangle", "Ellipse", ShapeObject.POLYGON, ShapeObject.STAR)]
        drawn = sketch.from_geometry([[(0, 0), (40, 0), (40, 10)]], [True], [(20, 30, 5)])
        objects.append(SketchObject(drawn, layer_id=self.layer, x_mm=100, y_mm=100))
        for obj in objects:
            obj.rotation_deg, obj.mirror_h = 30.0, True
            self.document.add(obj)
        before = [obj.world_path() for obj in objects]
        self.canvas.select_objects(objects)
        converted = self.editor.commands()["to_path"]()
        by_id = {path.id: path for path in converted}
        self.assertEqual(len(by_id), len(objects))
        for obj, outline in zip(objects, before):
            path = by_id[obj.id]
            self.assertIsInstance(path, SvgPathObject, obj.kind)
            self.assertEqual((path.rotation_deg, path.mirror_h, path.layer_id), (30.0, True, self.layer))
            self._same_outline(outline, path.world_path())

    def test_convert_group_converts_its_objects_and_keeps_the_group(self):
        ring = ShapeObject("Ellipse", 30, 30, layer_id=self.layer, x_mm=150, y_mm=80)
        hole = ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=160, y_mm=90)
        inner = GroupObject([ShapeObject("Rectangle", 5, 5, layer_id=self.layer, x_mm=200, y_mm=80)])
        group = self.document.add(GroupObject([ring, hole, inner], operation=boolean_ops.DIFFERENCE))
        group.rotation_deg = 20.0
        before = group.world_path()
        self.canvas.select_objects([group])
        [converted] = self.editor.commands()["to_path"]()
        self.assertIsInstance(converted, GroupObject)
        self.assertEqual((converted.id, converted.operation), (group.id, boolean_ops.DIFFERENCE))
        self.assertTrue(all(isinstance(child, SvgPathObject) for child in converted.children[:2]))
        self.assertIsInstance(converted.children[2].children[0], SvgPathObject)       # subgroups too
        after = converted.world_path()
        self._same_outline(before, after)
        middle = converted.placement().map(hole.world_path().boundingRect().center())
        self.assertFalse(after.contains(middle))                                      # the hole stays a hole

    def test_convert_mixed_selection_skips_paths_and_images_in_one_undo_step(self):
        shape = self.document.add(ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=150, y_mm=80))
        path = self.document.add(path_ops.as_path(ShapeObject("Ellipse", 10, 10, layer_id=self.layer)))
        gray = np.zeros((4, 4), np.uint8)
        image = self.document.add(RasterObject(image_b64=encode_image(gray, gray + 255), width_mm=4.0, height_mm=4.0,
                                               layer_id=self.layer, x_mm=200, y_mm=10))
        self.canvas.select_objects([self.text, shape, path, image])
        self.assertFalse(path_ops.can_convert_to_path(path) or path_ops.can_convert_to_path(image))
        converted = self.editor.commands()["to_path"]()
        self.assertEqual({obj.id for obj in converted}, {self.text.id, shape.id})
        self.assertIn(path, self.document.objects)
        self.assertIn(image, self.document.objects)
        self.document.undo()
        self.assertEqual([obj.kind for obj in self.document.objects], ["text", "shape", "svg_path", "raster"])
        self.canvas.select_objects([path, image])
        self.assertEqual(self.editor.commands()["to_path"](), [])                     # nothing to convert

    def test_convert_keeps_the_rank_in_the_stack_and_redo_works(self):
        bottom = self.document.add(ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=150, y_mm=80))
        self.document.add(ShapeObject("Rectangle", 4, 4, layer_id=self.layer, x_mm=152, y_mm=82))
        self.canvas.select_objects([bottom])
        [path] = self.editor.commands()["to_path"]()
        self.assertIs(self.document.objects[1], path)                 # a white object above still hollows it
        self.document.undo()
        self.document.redo()
        self.assertEqual([obj.kind for obj in self.document.objects], ["text", "svg_path", "shape"])

    def test_convert_bottom_object_of_an_open_combined_group_keeps_it_at_the_bottom(self):
        ring = ShapeObject("Rectangle", 30, 30, layer_id=self.layer, x_mm=50, y_mm=50)
        hole = ShapeObject("Ellipse", 10, 10, layer_id=self.layer, x_mm=60, y_mm=60)
        group = self.document.add(GroupObject([ring, hole], operation=boolean_ops.DIFFERENCE))
        before = group.world_path()
        self.document.open_group(group)
        self.canvas.select_objects([ring])
        self.editor.commands()["to_path"]()
        closed = self.document.close_group()
        self.assertEqual([child.kind for child in closed.children], ["svg_path", "shape"])
        self._same_outline(before, closed.world_path())

    def test_convert_group_then_undo_and_redo(self):
        group = self.document.add(GroupObject([ShapeObject("Ellipse", 10, 10, layer_id=self.layer, x_mm=150, y_mm=80),
                                               ShapeObject("Rectangle", 8, 8, layer_id=self.layer, x_mm=170, y_mm=80)]))
        self.canvas.select_objects([group])
        self.editor.commands()["to_path"]()
        self.document.undo()
        self.assertEqual([child.kind for child in self.document.objects[-1].children], ["shape", "shape"])
        self.document.redo()
        self.assertEqual([child.kind for child in self.document.objects[-1].children], ["svg_path", "svg_path"])

    def test_convert_an_open_sketch_leaves_the_sketch(self):
        drawn = sketch.from_geometry([[(0, 0), (40, 0), (40, 40), (0, 40)]], [True], [])
        obj = self.document.add(SketchObject(drawn, layer_id=self.layer, x_mm=10, y_mm=10))
        self.canvas.sketch.enter(obj)
        self.canvas.select_objects([obj])
        self.key(Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier)
        self.assertFalse(self.canvas.sketch.active)
        self.assertEqual(self.document.objects[-1].kind, "svg_path")

    def test_convert_to_path_shortcut(self):
        ctrl_shift = Qt.KeyboardModifier.ControlModifier | Qt.KeyboardModifier.ShiftModifier
        event = QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_C, ctrl_shift)
        self.assertEqual(shortcuts.key_command(event), "to_path")
        self.assertEqual(shortcuts.command_shortcut("to_path"), "Ctrl+Shift+C")

    # -- Fit

    def test_fit_shows_every_piece_or_the_whole_bed(self):
        self.canvas.show()
        self.addCleanup(self.canvas.hide)
        far = self.document.add(ShapeObject("Rectangle", 10, 10, layer_id=self.layer, x_mm=350, y_mm=250))
        self.canvas.select_objects([far])                     # even with a selection: all the pieces
        for _ in range(8):
            self.canvas.navigation.zoom_in()
        self.key(Qt.Key.Key_4)
        seen = self.canvas.mapToScene(self.canvas.viewport().rect()).boundingRect()
        for item in self.canvas.items.all():
            self.assertTrue(seen.contains(item.sceneBoundingRect()), item.obj.kind)
        self.document.remove_all(list(self.document.objects))
        self.editor.commands()["zoom_fit"]()
        seen = self.canvas.mapToScene(self.canvas.viewport().rect()).boundingRect()
        self.assertTrue(seen.contains(self.canvas.grid.bounds()))

    # -- nodes: choosing another object exits

    def _two_shapes(self):
        self.document.remove(self.text)
        first = self.document.add(ShapeObject("Rectangle", 40, 30, layer_id=self.layer, x_mm=20, y_mm=20))
        other = self.document.add(ShapeObject("Rectangle", 40, 30, layer_id=self.layer, x_mm=200, y_mm=20))
        self.canvas.show()
        self.addCleanup(self.canvas.hide)
        self.canvas.navigation.show_plate()
        self.canvas.select_objects([first])
        self.assertTrue(self.canvas.nodes.enter())
        return first, other

    def test_click_on_another_object_leaves_the_nodes(self):
        _first, other = self._two_shapes()
        before = self.document.serialize()
        point = self.canvas.mapFromScene(self.canvas.item_for(other).sceneBoundingRect().center())
        QTest.mouseClick(self.canvas.viewport(), Qt.MouseButton.LeftButton, pos=point)
        self.assertFalse(self.canvas.nodes.active)
        self.assertEqual(self.editor.selected_objects(), [other])
        self.assertEqual(self.document.serialize(), before)              # opened without change: intact
        self.assertFalse(self.document.can_undo())

    def test_choice_in_the_list_keeps_the_changes_and_the_undo(self):
        _first, other = self._two_shapes()
        self.canvas.nodes.select_all()
        self.canvas.nodes.nudge(1, 0)
        self.canvas.select_objects([other])                              # like the "Objects" list
        self.assertFalse(self.canvas.nodes.active)
        self.assertEqual(self.editor.selected_objects(), [other])
        self.assertEqual(self.document.objects[0].kind, "svg_path")      # modified: kept
        self.document.undo()
        self.assertEqual(self.document.objects[0].kind, "shape")

    def test_typed_values_of_blender_keys_are_not_the_fit_key(self):
        self._two_shapes()
        fitted = []
        self.canvas.command_requested.connect(fitted.append)
        self.canvas.nodes.select_all()
        for key in (Qt.Key.Key_G, Qt.Key.Key_X, Qt.Key.Key_4, Qt.Key.Key_Apostrophe):
            self.key(key)
        self.assertNotIn("zoom_fit", fitted)
        self.key(Qt.Key.Key_Escape)

    def test_tab_or_a_click_on_the_edited_object_itself(self):
        _first, other = self._two_shapes()
        item = self.canvas.nodes.target_item
        inside = self.canvas.mapFromScene(item.sceneBoundingRect().center())
        QTest.mouseClick(self.canvas.viewport(), Qt.MouseButton.LeftButton, pos=inside)
        self.assertTrue(self.canvas.nodes.active)                        # inside the edited path: we stay there
        self.editor.selection.cycle(1)                                   # Tab
        self.assertFalse(self.canvas.nodes.active)
        self.assertEqual(self.editor.selected_objects(), [other])
        self.assertEqual(self.document.objects[0].kind, "shape")


if __name__ == "__main__":
    unittest.main()
