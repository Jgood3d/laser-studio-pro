"""Sélection traitée comme un groupe (vector/group_transform.py), texte sur contour (vector/text_follow.py)
et menu du clic droit du canevas (ui/vector_editor/context_menu.py)."""
import os
import sys
import unittest

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.i18n import tr
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.vector_objects import GroupObject, RasterObject, ShapeObject, TextObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from PyQt6.QtWidgets import QMenu
    from laser_studio.ui.vector_editor.context_menu import (
        add_selection_entries, build_context_menu, offered_commands,
    )
    from laser_studio.vector import group_transform, text_follow
except ImportError:  # PyQt6 manquant
    VectorCanvasView = None


def labels(menu):
    out = []
    for action in menu.actions():
        if action.menu() is not None:
            out.append(action.text())
            out.extend(labels(action.menu()))
        elif not action.isSeparator():
            out.append(action.text())
    return out


@unittest.skipIf(VectorCanvasView is None, "PyQt6 non importable ici")
class GroupTransformTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_resize_keeps_relative_positions(self):
        a = ShapeObject("Rectangle", 10, 10, layer_id="L", x_mm=0, y_mm=0)
        b = ShapeObject("Rectangle", 10, 10, layer_id="L", x_mm=30, y_mm=0)
        self.assertEqual(tuple(round(v, 6) for v in group_transform.group_bounds([a, b])), (0, 0, 40, 10))
        group_transform.resize_group([a, b], 80, 20)
        self.assertEqual((b.x_mm, b.width_mm, b.height_mm), (60, 20, 20))
        self.assertEqual(tuple(round(v, 6) for v in group_transform.group_bounds([a, b])), (0, 0, 80, 20))

    def test_rotate_and_layer(self):
        a = ShapeObject("Rectangle", 10, 10, layer_id="L", rotation_deg=300)
        group_transform.rotate_quarter([a])
        group_transform.assign_layer([a], "M")
        self.assertEqual((a.rotation_deg, a.layer_id), (30.0, "M"))

    def test_medal_texts_on_a_closed_contour(self):
        circle = ShapeObject("Ellipse", 40, 40, layer_id="L")
        pts = text_follow.closed_follow_path(circle)
        self.assertIsNotNone(pts)
        created = text_follow.medal_texts(circle, pts, "HAUT", "  ", "DejaVu Sans", 4, 1, "L")
        self.assertEqual([o.text for o in created], ["HAUT"])
        self.assertEqual(created[0].follow_guide_id, circle.id)
        self.assertIsNone(text_follow.closed_follow_path(ShapeObject("Ligne", 40, 0.1, layer_id="L")))


@unittest.skipIf(VectorCanvasView is None, "PyQt6 non importable ici")
class ContextMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = VectorCanvasView(LayersModel())
        self.addCleanup(self.canvas.deleteLater)
        self.layer = self.canvas.layer_manager.layers[0].id

    def test_empty_canvas_offers_only_shapes(self):
        menu = build_context_menu(self.canvas, [], (10.0, 10.0))
        self.assertEqual(labels(menu)[0], tr("vector.ctx_add_shape"))
        self.assertNotIn(tr("ui.vector_delete"), labels(menu))

    def full_labels(self, items):
        """Liste complète des actions sur la sélection, celle que la recherche (F3) propose."""
        menu = QMenu()
        self.addCleanup(menu.deleteLater)
        add_selection_entries(menu, self.canvas, items)
        return labels(menu)

    def top_lines(self, menu):
        return [a.text() for a in menu.actions() if not a.isSeparator()]

    def test_short_menu_on_a_selection(self):
        """Huit lignes : Couper, Copier, Coller, Dupliquer, Calque, Ordre, la ligne propre à l'objet, Supprimer.
        Ce qui n'y est plus reste proposé par la recherche."""
        item = self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer))
        item.setSelected(True)
        menu = build_context_menu(self.canvas, [item], (0.0, 0.0))
        lines = self.top_lines(menu)
        self.assertEqual(len(lines), 8)
        self.assertTrue(lines[1].startswith(tr("search.cmd.copy")))
        self.assertTrue(lines[2].startswith(tr("search.cmd.paste")))
        self.assertTrue(lines[6].startswith(tr("vector.edit_nodes")))
        self.assertTrue(lines[7].startswith(tr("ui.vector_delete")))
        self.assertNotIn(tr("vector.ctx_add_shape"), labels(menu))
        self.assertIn("rotate", offered_commands(self.canvas))                    # retiré du menu, gardé dans F3
        ring = self.canvas.add_object(ShapeObject("Ellipse", 40, 40, layer_id=self.layer))
        ring.setSelected(True)
        lines = self.top_lines(build_context_menu(self.canvas, [item, ring], (0.0, 0.0)))
        self.assertTrue(lines[6].startswith(tr("vector.group") + " ("))      # « Grouper (Ctrl+G) »

    def test_short_menu_line_follows_the_object(self):
        """Forme, plusieurs objets, image, groupe : mêmes sept lignes communes, seule la ligne propre change.
        Aucun des sous-menus retirés (Tracé, Transformer, Sélectionner…) ni le texte de médaille n'y revient."""
        def commands(items):
            for it in self.canvas.objects:
                self.canvas.item_for(it).setSelected(False)
            for it in items:
                it.setSelected(True)
            menu = build_context_menu(self.canvas, items, (0.0, 0.0))
            self.addCleanup(menu.deleteLater)
            return [a.data() if a.menu() is None else a.text() for a in menu.actions() if not a.isSeparator()]

        shape = self.canvas.add_object(ShapeObject("Ellipse", 40, 40, layer_id=self.layer))
        other = self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer))
        raster = RasterObject(width_mm=20, height_mm=20, layer_id=self.layer)
        raster.set_image(np.zeros((10, 10), np.uint8))
        image = self.canvas.add_object(raster)
        group = self.canvas.add_object(GroupObject([ShapeObject("Rectangle", 5, 5, layer_id=self.layer)]))
        head = ["cut", "copy", "paste", "duplicate", tr("vector.assign_to_layer"), tr("vector.order_menu")]
        for items, line in (([shape], "nodes"), ([shape, other], "group"), ([image], "image_crop"),
                            ([group], "ungroup")):
            self.assertEqual(commands(items), head + [line, "delete"], line)
        lines = labels(build_context_menu(self.canvas, [image], (0.0, 0.0)))
        for key in ("vector.path_menu", "vector.transform_menu", "vector.select_menu", "vector.duplicate_menu",
                    "vector.lock", "vector.medal"):
            self.assertNotIn(tr(key), lines)

    def test_image_menu_crops_without_medal(self):
        raster = RasterObject(width_mm=20, height_mm=20, layer_id=self.layer)
        raster.set_image(np.zeros((10, 10), np.uint8))
        image = self.canvas.add_object(raster)
        image.setSelected(True)
        lines = self.top_lines(build_context_menu(self.canvas, [image], (0.0, 0.0)))
        self.assertTrue(lines[6].startswith(tr("img.crop_tip")))
        self.assertIsNone(text_follow.medal_guide([image.obj]))
        self.assertNotIn(tr("vector.medal"), self.full_labels([image]))

    def test_menu_shows_only_what_applies(self):
        """Une sélection : ses actions ; en édition des nœuds : celles du segment ou du nœud choisi, rien d'autre."""
        item = self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer))
        item.setSelected(True)
        found = self.full_labels([item])
        self.assertNotIn(tr("vector.group_objects").format(n=1), found)
        self.assertNotIn(tr("vector.concentric_ellipsis"), found)                  # pour une ellipse
        self.assertIn(tr("vector.notches_ellipsis"), found)                       # pour un rectangle
        nodes = self.canvas.nodes
        nodes.enter(item)
        nodes.selected_segments = {(0, 0)}
        nodes.selected = {(0, 0), (0, 1)}
        found = labels(build_context_menu(self.canvas, [self.canvas.item_for(self.canvas.objects[0])], (0.0, 0.0)))
        self.assertIn(tr("vector.dissolve_segment") + "\tCtrl+X", found)
        self.assertNotIn(tr("vector.cut_node") + "\tX", found)
        self.assertNotIn(tr("vector.transform_menu"), found)
        nodes.selected_segments = set()
        found = labels(build_context_menu(self.canvas, [], (0.0, 0.0)))
        self.assertIn(tr("vector.cut_node") + "\tX", found)
        self.assertNotIn(tr("vector.dissolve_segment"), found)
        nodes.exit()

    def test_text_and_shape_offer_text_follow(self):
        text = self.canvas.add_object(TextObject(text="ABC", size_mm=5, layer_id=self.layer))
        ring = self.canvas.add_object(ShapeObject("Ellipse", 40, 40, layer_id=self.layer))
        text.setSelected(True)
        ring.setSelected(True)
        found = self.full_labels([text, ring])
        self.assertIn(tr("vector.text_follow"), found)
        self.assertIn(tr("vector.group_objects").format(n=2), found)

    def test_menu_entries_ask_the_editor(self):
        """Le menu ne modifie rien lui-même : il émet une commande, que le contrôleur traite (branché comme
        dans ui/vector_editor/builder.py)."""
        from laser_studio.controllers.vector_editor import VectorEditorController
        editor = VectorEditorController(self.canvas.document, self.canvas, self.canvas.layer_manager,
                                        machine=None, dialogs=None)
        commands = editor.commands()
        asked = []
        self.canvas.command_requested.connect(asked.append)
        self.canvas.command_requested.connect(lambda name: commands[name]())
        self.canvas.layer_requested.connect(editor.assign_layer)
        item = self.canvas.add_object(ShapeObject("Rectangle", 10, 10, layer_id=self.layer))
        item.setSelected(True)
        menu = QMenu()
        self.addCleanup(menu.deleteLater)
        add_selection_entries(menu, self.canvas, [item])
        transform = next(a.menu() for a in menu.actions() if a.text() == tr("vector.transform_menu"))
        next(a for a in transform.actions() if a.text().startswith(tr("ui.vector_rotate_90"))).trigger()
        self.assertEqual(asked, ["rotate"])
        self.assertEqual(item.obj.rotation_deg, 90.0)
        self.canvas.document.undo()
        self.assertEqual(self.canvas.objects[0].rotation_deg, 0.0)
        # Après Ctrl+Z les objets sont recréés : nouveau clic droit sur la nouvelle sélection.
        restored = self.canvas.item_for(self.canvas.objects[0])
        restored.setSelected(True)
        menu = build_context_menu(self.canvas, [restored], (0.0, 0.0))
        other = self.canvas.layer_manager.layers[1]
        layer_menu = next(a.menu() for a in menu.actions() if a.menu() is not None)
        next(a for a in layer_menu.actions() if a.text().startswith(other.name)).trigger()
        self.assertEqual(self.canvas.objects[0].layer_id, other.id)


if __name__ == "__main__":
    unittest.main()
