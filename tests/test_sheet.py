"""Sheet laid on the bed: size of the canvas chosen in "Préparer" (models/sheet.py, ui/vector_editor/sheet_panel.py),
without moving the drawing nor the safety limits of the machine, and saved in the project."""
import json
import os
import tempfile
import unittest
from unittest import mock

import numpy as np

import support

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtTest import QTest
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.sheet import STANDARD_SHEETS, SheetConfig, sheet_name
    from laser_studio.models.vector_objects import ShapeObject
    from laser_studio.ui.vector_editor.sheet_panel import SheetButton
except ImportError:  # PyQt6 missing
    SheetConfig = None


@unittest.skipIf(SheetConfig is None, "PyQt6 non importable ici")
class SheetModelTests(unittest.TestCase):
    def setUp(self):
        support.qapp()
        self.sheet, self.machine = SheetConfig(), MachineConfig()
        self.machine.update(bed_w=400.0, bed_h=400.0)

    def test_bed_by_default_then_sheet(self):
        self.assertEqual(self.sheet.size(self.machine), (400.0, 400.0))
        self.sheet.choose(420, 297)
        self.assertEqual(self.sheet.size(self.machine), (420.0, 297.0))
        self.assertEqual(self.sheet.room(self.machine), (400.0, 297.0))        # what the machine reaches

    def test_unusable_sizes_give_the_bed(self):
        for data in ({}, {"sheet_w_mm": 297.0}, {"sheet_w_mm": "x", "sheet_h_mm": 210},
                     {"sheet_w_mm": -5, "sheet_h_mm": 9}, {"sheet_w_mm": float("nan"), "sheet_h_mm": 210.0},
                     {"sheet_w_mm": None, "sheet_h_mm": None}):
            self.sheet.choose(297, 210)
            self.sheet.load_project(data)
            self.assertTrue(self.sheet.is_bed, data)

    def test_names(self):
        sizes = ((297.0, 210.0), (210.0, 297.0), (200.0, 300.0), (250.5, 80.0))
        self.assertEqual([sheet_name(*size) for size in sizes], ["A4", "A4", "20 × 30 cm", "250.5 × 80 mm"])


@unittest.skipIf(SheetConfig is None, "PyQt6 non importable ici")
class SheetPanelTests(unittest.TestCase):
    def setUp(self):
        support.qapp()
        self.machine, self.sheet = MachineConfig(), SheetConfig()
        self.machine.update(bed_w=400.0, bed_h=400.0)
        self.button = SheetButton()
        self.addCleanup(self.button.deleteLater)
        self.panel = self.button.panel
        self.button.sheet_chosen.connect(self.sheet.choose)
        self.sheet.changed.connect(lambda _fields: self.show())
        self.show()

    def show(self):
        self.button.show_sheet(self.sheet.width, self.sheet.height, self.machine)

    def checked(self):
        return [tile.text() for tile in self.panel.tiles if tile.isChecked()]

    def chosen(self):
        return self.sheet.width, self.sheet.height

    def test_tiles_turn_and_typed_size(self):
        bed, _a5, a4, a3 = self.panel.tiles[:4]
        self.assertEqual(len(self.panel.tiles), len(STANDARD_SHEETS) + 1)
        self.assertEqual((self.checked(), a3.too_big, a4.too_big), ([bed.text()], True, False))
        a4.click()
        self.assertEqual((self.chosen(), self.checked()), ((297.0, 210.0), ["A4"]))
        self.assertIn("A4", self.button.toolTip())
        a4.click()                                                       # the chosen tile stays ticked
        self.assertEqual(self.checked(), ["A4"])
        self.panel.portrait_button.click()
        self.assertEqual((self.chosen(), self.checked()), ((210.0, 297.0), ["A4"]))
        self.panel.width_spin.setValue(123.5)
        self.assertEqual((self.chosen(), self.checked()), ((123.5, 297.0), []))
        bed.click()
        self.assertEqual((self.chosen(), self.checked()), ((0.0, 0.0), [bed.text()]))
        self.panel.landscape_button.click()                              # the bed does not turn
        self.assertEqual((self.chosen(), a4.dimensions), ((0.0, 0.0), "297 × 210"))

    def test_warning_only_if_something_exceeds_the_bed(self):
        self.assertFalse(self.panel.warning.isHidden())
        self.machine.update(bed_w=900.0, bed_h=900.0)
        self.show()
        self.assertTrue(self.panel.warning.isHidden())

    def test_menu_stays_open_on_a_tile_and_closes_on_escape(self):
        menu = self.button.menu()
        menu.popup(self.button.mapToGlobal(self.button.rect().bottomLeft()))
        QTest.mouseClick(self.panel.tiles[2], Qt.MouseButton.LeftButton)
        QTest.mouseClick(self.panel, Qt.MouseButton.LeftButton, pos=self.panel.rect().topLeft())
        self.assertTrue(menu.isVisible())
        QTest.keyClick(self.panel.width_spin, Qt.Key.Key_Escape)
        self.assertFalse(menu.isVisible())


@unittest.skipIf(SheetConfig is None, "PyQt6 non importable ici")
class SheetInWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": cls.tmp, "XDG_DATA_HOME": cls.tmp}):
            from laser_studio.ui.app import main_window
            support.qapp()
            from job_fakes import start_memory_preferences
            start_memory_preferences(cls)
            cls.win = main_window.FullLaserStudio()

    def setUp(self):
        self.win.machine.update(bed_w=400.0, bed_h=400.0)
        self.win.sheet.choose(0, 0)
        self.win.vector_document.load([])
        self.canvas = self.win.vector_canvas

    def area(self):
        return self.canvas.work_w_mm, self.canvas.work_h_mm

    def choose(self, width, height):
        self.win.tab_vector_editor.sheet_button.sheet_chosen.emit(width, height)

    def test_canvas_follows_and_the_drawing_does_not_move(self):
        obj = ShapeObject("Rectangle", 50, 30, layer_id=self.win.layer_manager.layers[0].id, x_mm=20, y_mm=10)
        self.canvas.add_object(obj)
        before = obj.to_dict()
        self.choose(297.0, 210.0)
        self.assertEqual(self.area(), (297.0, 210.0))
        self.assertEqual(obj.to_dict(), before)
        self.assertIn("A4", self.win.header.subtitle.text())
        self.assertEqual((self.win.machine.bed_w, self.win.machine.bed_h), (400.0, 400.0))      # limits kept
        self.win.machine.update(bed_w=500.0)
        self.assertEqual(self.area(), (297.0, 210.0))
        self.choose(0.0, 0.0)
        self.assertEqual(self.area(), (500.0, 400.0))
        self.assertNotIn("A4", self.win.header.subtitle.text())

    def test_alignment_and_nesting_use_the_sheet(self):
        obj = ShapeObject("Rectangle", 50, 30, layer_id=self.win.layer_manager.layers[0].id, x_mm=0, y_mm=0)
        self.canvas.add_object(obj)
        self.canvas.item_for(obj).setSelected(True)
        self.win.vector_layout.remember_sheet(100.0, 100.0)
        self.choose(300.0, 200.0)
        self.assertEqual(self.win.vector_layout.sheet_default(), (300.0, 200.0))
        editor = self.win.vector_editor
        editor.set_align_reference("bed")
        self.addCleanup(editor.set_align_reference, "selection")
        editor.align("right")
        self.assertAlmostEqual(obj.x_mm, 250.0, places=3)

    def test_camera_image_stays_on_the_bed(self):
        self.canvas.set_camera_background(np.zeros((40, 40, 3), dtype=np.uint8), 400.0, 400.0)
        self.addCleanup(self.canvas.camera.clear)
        self.choose(297.0, 210.0)
        corner = self.canvas.camera.item.sceneBoundingRect().bottomLeft()
        origin = self.canvas.mm_to_scene(0.0, 0.0)
        self.assertAlmostEqual(corner.x(), origin.x(), places=3)
        self.assertAlmostEqual(corner.y(), origin.y(), places=3)

    def test_saved_in_the_project(self):
        self.choose(210.0, 297.0)
        path = os.path.join(self.tmp, "feuille.lsp")
        data = self.win.project.data(encode_image=False)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        self.choose(0.0, 0.0)
        with open(path, encoding="utf-8") as f:
            self.win.state.restore_project(json.load(f), None)
        self.assertEqual(self.area(), (210.0, 297.0))
        del data["sheet_w_mm"], data["sheet_h_mm"]                       # project of an older version
        self.win.state.restore_project(data, None)
        self.assertEqual(self.area(), (400.0, 400.0))


if __name__ == "__main__":
    unittest.main()
