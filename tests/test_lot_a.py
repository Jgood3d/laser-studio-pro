"""Lot A : homing automatique par défaut, taille d'origine des images, flèches du clavier."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

from PIL import Image

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui_source import project_state_source, ui_source  # noqa: E402

from laser_studio.image import size as isz
from laser_studio.vector import nudge as vn


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class HomingTests(unittest.TestCase):
    def test_auto_homing_is_checked_by_default(self):
        page = read(os.path.join("ui", "settings", "grbl_config", "page.py"))
        self.assertIn("self.homing_check.setChecked(True)", page)
        self.assertNotIn("self.homing_check.setChecked(False)", page)
        self.assertIn("(self.tab_grbl_config.homing_check, self.tab_matrix.homing_check), available, tip)",
                      ui_source())

    def test_it_is_not_overridden_by_machine_profiles_or_projects(self):
        self.assertNotIn("chk_homing", read(os.path.join("controllers", "machine_profiles.py")))
        window = read(os.path.join("ui", "app", "window_state.py"))
        profiles = window[window.index("    # -- Réglages machine"):window.index("    # -- Projet : état")]
        self.assertNotIn("chk_homing", profiles)
        self.assertNotIn("chk_homing", project_state_source())


class NaturalSizeTests(unittest.TestCase):
    def test_read_dpi(self):
        self.assertEqual(isz.read_dpi({"dpi": (300.0, 300.0)}), 300.0)
        self.assertEqual(isz.read_dpi({"dpi": 150}), 150.0)
        self.assertAlmostEqual(isz.read_dpi({"jfif_unit": 2, "jfif_density": (118, 118)}), 118 * 2.54)
        self.assertEqual(isz.read_dpi({"jfif_unit": 1, "jfif_density": (96, 96)}), 96.0)
        for bad in ({}, {"dpi": (1, 1)}, {"dpi": (0, 0)}, {"dpi": ("x", "y")}, {"dpi": (99999, 99999)},
                    {"jfif_unit": 0, "jfif_density": (72, 72)}):
            self.assertIsNone(isz.read_dpi(bad), bad)

    def test_size_from_dpi_and_default(self):
        w, h, dpi, shrunk = isz.natural_size_mm(600, 300, 300.0)
        self.assertAlmostEqual((w, h), (50.8, 25.4))
        self.assertEqual((dpi, shrunk), (300.0, False))
        w, h, dpi, shrunk = isz.natural_size_mm(960, 480)
        self.assertAlmostEqual((w, h), (254.0, 127.0))
        self.assertEqual(dpi, 96.0)

    def test_big_image_is_reduced_to_the_bed_keeping_proportions(self):
        w, h, dpi, shrunk = isz.natural_size_mm(4000, 3000, 72.0, 400, 400)
        self.assertTrue(shrunk)
        self.assertAlmostEqual(w, 400.0)
        self.assertAlmostEqual(h, 300.0)
        w, h, _, shrunk = isz.natural_size_mm(3000, 4000, 72.0, 400, 300)
        self.assertAlmostEqual((w, h), (225.0, 300.0))
        self.assertTrue(shrunk)

    def test_small_image_is_not_enlarged_and_minimum_size(self):
        w, h, _, shrunk = isz.natural_size_mm(100, 50, 300.0, 400, 400)
        self.assertFalse(shrunk)
        self.assertAlmostEqual(w, 100 / 300 * 25.4)
        self.assertGreaterEqual(isz.natural_size_mm(1, 1, 5000.0)[0], 0.1)


class OpenImageTests(unittest.TestCase):
    """Lecture d'une image importée (image/size.open_grayscale_image) : niveaux de gris et DPI du fichier."""

    def open(self, image, ext="png", **save_kw):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "x." + ext)
            image.save(path, **save_kw)
            gray, dpi = isz.open_grayscale_image(path)
            gray.load()
        return gray, dpi

    def test_png_and_jpeg_resolution(self):
        self.assertAlmostEqual(self.open(Image.new("L", (60, 30), 128), dpi=(300, 300))[1], 300, delta=0.1)
        jpeg = self.open(Image.new("RGB", (60, 30), (10, 20, 30)), ext="jpg", dpi=(150, 150))
        self.assertAlmostEqual(jpeg[1], 150, delta=0.1)
        self.assertIsNone(self.open(Image.new("L", (60, 30), 128))[1])

    def test_transparent_png_is_flattened_on_white_and_keeps_its_resolution(self):
        gray, dpi = self.open(Image.new("RGBA", (30, 15), (0, 0, 0, 0)), dpi=(150, 150))
        self.assertEqual((gray.mode, gray.getpixel((0, 0))), ("L", 255))
        self.assertAlmostEqual(dpi, 150, delta=0.1)


def types_ns(**kw):
    import types
    return types.SimpleNamespace(**kw)


# --- flèches du clavier (VectorEditorController.nudge_selection, demandé par le canevas) --------------
class Obj:
    def __init__(self, x=10.0, y=20.0):
        self.x_mm, self.y_mm = x, y


class FakeCanvas:
    """Ce que nudge_selection utilise du canevas : la sélection et l'étape d'annulation."""

    def __init__(self, objects):
        self.objects, self.snapshots = objects, 0

    def selected_items_vector(self):
        return [types_ns(obj=o) for o in self.objects]

    def push_undo_snapshot(self):
        self.snapshots += 1


class FakeDocument:
    def __init__(self):
        self.changed = []

    def notify_changed(self, objects):
        self.changed.append(list(objects))


def nudge_editor(n=1):
    from laser_studio.controllers.vector_editor import VectorEditorController
    canvas, document = FakeCanvas([Obj(10.0 + i, 20.0) for i in range(n)]), FakeDocument()
    return VectorEditorController(document, canvas, layers=None, machine=None, dialogs=None), canvas, document


class NudgeTests(unittest.TestCase):
    def test_step_sizes(self):
        self.assertEqual((vn.nudge_step(), vn.nudge_step(shift=True), vn.nudge_step(alt=True),
                          vn.nudge_step(shift=True, alt=True)),
                         (1.0, 10.0, 0.1, 0.1))

    def test_nothing_selected_lets_the_view_scroll(self):
        editor, canvas, _doc = nudge_editor(0)
        self.assertFalse(editor.nudge_selection(1, 0))
        self.assertEqual(canvas.snapshots, 0)

    def test_directions_use_a_y_up_world(self):
        editor, canvas, _doc = nudge_editor()
        for dx, dy, expected in ((1, 0, (11.0, 20.0)), (-1, 0, (10.0, 20.0)), (0, 1, (10.0, 21.0)),
                                 (0, -1, (10.0, 20.0))):
            self.assertTrue(editor.nudge_selection(dx, dy))
            o = canvas.objects[0]
            self.assertEqual((round(o.x_mm, 6), round(o.y_mm, 6)), expected)

    def test_modifiers_and_redraw(self):
        editor, canvas, document = nudge_editor()
        editor.nudge_selection(1, 0, shift=True)
        self.assertAlmostEqual(canvas.objects[0].x_mm, 20.0)
        editor.nudge_selection(0, 1, alt=True)
        self.assertAlmostEqual(canvas.objects[0].y_mm, 20.1)
        editor.nudge_selection(0, 1, shift=True, alt=True)        # Maj + Alt : pas fin
        self.assertAlmostEqual(canvas.objects[0].y_mm, 20.2)
        self.assertEqual(len(document.changed), 3)                  # le canevas redessine via le document

    def test_every_selected_object_moves_together(self):
        editor, canvas, _doc = nudge_editor(3)
        editor.nudge_selection(1, 1)
        self.assertEqual([(o.x_mm, o.y_mm) for o in canvas.objects], [(11.0, 21.0), (12.0, 21.0), (13.0, 21.0)])

    def test_a_held_key_makes_a_single_undo_step_and_a_later_press_a_new_one(self):
        editor, canvas, _doc = nudge_editor()
        clock = [100.0]
        with mock.patch.object(time, "monotonic", lambda: clock[0]):
            for _ in range(10):
                editor.nudge_selection(1, 0)
                clock[0] += 0.05
            self.assertEqual(canvas.snapshots, 1)
            clock[0] += 2.0
            editor.nudge_selection(1, 0)
            self.assertEqual(canvas.snapshots, 2)
        self.assertAlmostEqual(canvas.objects[0].x_mm, 21.0)

    def test_key_handler_asks_for_the_four_arrows(self):
        # Les quatre flèches, dans le repère machine (Y vers le haut) ; leur traduction est testée avec de vrais
        # événements dans test_canvas_parts.
        from PyQt6.QtCore import Qt
        from laser_studio.ui.vector_editor.shortcuts import ARROWS
        self.assertEqual(ARROWS, {Qt.Key.Key_Left: (-1, 0), Qt.Key.Key_Right: (1, 0), Qt.Key.Key_Up: (0, 1),
                                  Qt.Key.Key_Down: (0, -1)})


if __name__ == "__main__":
    unittest.main()
