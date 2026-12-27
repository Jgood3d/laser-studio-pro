"""Plusieurs plateaux : répartition des pièces d'un dessin plus grand que le plateau (vector/plates.py), plateaux du
document (annuler, enregistrer), question à l'import, file d'attente qui attend le changement de matière
(controllers/plates.py, job_queue.py, job_follow.py), jusqu'à la gravure simulée dans la vraie fenêtre."""
import json
import time
import unittest
from unittest import mock

import support

try:
    from laser_studio.controllers.plates import PlatesController
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import GroupObject, ShapeObject, SvgPathObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.vector.plates import plan_plates
    from laser_studio.vector.serial_apply import object_bounds
    from job_fakes import FakeDialogs
except ImportError:  # PyQt6 missing
    VectorEditorController = None


def rect(x, y, w, h, layer="cut"):
    return ShapeObject("Rectangle", w, h, layer_id=layer, x_mm=x, y_mm=y)


def model(count, size=60.0, step=70.0, layer="cut", engrave="engrave"):
    """Un modèle comme ceux de la bibliothèque : un groupe de découpe, un groupe de gravure ; `count` carrés en ligne,
    chacun avec un petit carré gravé dedans."""
    return [GroupObject([rect(i * step, 0, size, size, layer) for i in range(count)], name="Cut"),
            GroupObject([rect(i * step + 20, 20, 10, 10, engrave) for i in range(count)], name="Engrave")]


def inside(objects, w, h):
    return all(b[0] >= -0.01 and b[1] >= -0.01 and b[2] <= w + 0.01 and b[3] <= h + 0.01
               for b in map(object_bounds, objects))


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def plan(self, objects, w=150.0, h=150.0, **kw):
        return plan_plates(objects, w, h, is_cut=lambda obj: obj.layer_id == "cut", **kw)

    def test_parts_are_spread_whole_and_the_model_is_untouched(self):
        objects = model(6)
        before = json.dumps([o.to_dict() for o in objects], default=str)
        plan = self.plan(objects)
        self.assertEqual([len(plate) for plate in plan.plates], [4, 2])
        for plate in plan.plates:
            self.assertTrue(inside(plate, 150, 150))
            for part in plate:                               # outline and engraving, at the same place in the part
                outline, engraving = part.children
                a, b = object_bounds(outline), object_bounds(engraving)
                self.assertEqual((outline.layer_id, engraving.layer_id), ("cut", "engrave"))
                self.assertAlmostEqual(b[0] - a[0], object_bounds(model(1)[1])[0] - object_bounds(model(1)[0])[0])
        self.assertEqual(json.dumps([o.to_dict() for o in objects], default=str), before)

    def test_a_part_as_large_as_the_bed_or_only_turned(self):
        plan = self.plan([rect(0, 0, 150, 150), rect(200, 0, 40, 140), rect(300, 0, 100, 200)], 200, 150)
        self.assertEqual((sum(len(p) for p in plan.plates), plan.oversized), (3, []))
        self.assertTrue(all(inside(plate, 200, 150) for plate in plan.plates))

    def test_a_part_larger_than_the_bed_spreads_nothing(self):
        plan = self.plan([rect(0, 0, 60, 60), rect(100, 0, 400, 60)])
        self.assertEqual(plan.plates, [])
        self.assertEqual([tuple(round(v) for v in size) for size in plan.oversized], [(400, 60)])

    def test_the_free_room_of_the_current_plate_is_used(self):
        obstacle = [[(0, 0), (150, 0), (150, 70), (0, 70), (0, 0)]]
        plan = self.plan(model(3), obstacles=obstacle)
        self.assertEqual([len(p) for p in plan.plates], [2, 1])
        self.assertTrue(all(object_bounds(part)[1] >= 70 for part in plan.plates[0]))
        full = [[(0, 0), (150, 0), (150, 150), (0, 150), (0, 0)]]
        self.assertEqual([len(p) for p in self.plan(model(2), obstacles=full).plates], [0, 2])

    def test_a_part_drawn_with_separate_lines_is_not_taken_apart(self):
        from PyQt6.QtGui import QPainterPath
        lines = []
        for x0, y0, x1, y1 in ((0, 0, 60, 0), (60, 0, 60, 60), (60, 60, 0, 60), (0, 60, 0, 0)):
            path = QPainterPath()
            path.moveTo(x0, y0)
            path.lineTo(x1, y1)
            lines.append(SvgPathObject(local_path_data=path, layer_id="cut", x_mm=0, y_mm=0))
        plan = self.plan([*lines, rect(200, 0, 60, 60)])
        self.assertEqual(plan.pieces, 2)


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class DocumentPlatesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def widths(self, doc):
        return [obj.width_mm if hasattr(obj, "width_mm") else obj.w_mm for obj in doc.objects]

    def test_show_undo_save_and_open(self):
        doc = VectorDocument()
        a, b, c = rect(0, 0, 10, 10), rect(0, 0, 20, 20), rect(0, 0, 30, 30)
        doc.add(a)
        doc.push_snapshot()
        doc.insert_plates([[b], [c]])
        self.assertEqual((doc.plate_count, doc.plate, doc.plate_sizes()), (3, 0, [1, 1, 1]))
        saved = (doc.serialize(), doc.serialize_plates())
        doc.show_plate(2)
        self.assertEqual([o.id for o in doc.objects], [c.id])
        self.assertEqual((doc.serialize(), doc.serialize_plates()), saved)       # looking modifies nothing
        doc.push_snapshot()
        doc.clear_plate()
        doc.show_plate(0)
        doc.undo()                                                                # goes back to the plate that changed
        self.assertEqual((doc.plate, [o.id for o in doc.objects]), (2, [c.id]))
        doc.undo()
        self.assertEqual((doc.plate_count, [o.id for o in doc.objects]), (1, [a.id]))
        doc.redo()
        self.assertEqual(doc.plate_count, 3)
        opened = VectorDocument()
        opened.load(*json.loads(json.dumps(saved)))
        self.assertEqual((opened.plate_count, opened.serialize_plates()), (3, saved[1]))
        opened.show_plate(1)
        opened.remove_plate()
        self.assertEqual((opened.plate_count, opened.plate, [o.id for o in opened.objects]), (2, 0, [a.id]))
        opened.load(saved[0])                                                     # project of an older version
        self.assertEqual(opened.plate_count, 1)

    def test_an_unreadable_plate_changes_nothing(self):
        doc = VectorDocument()
        doc.add(rect(0, 0, 10, 10))
        with self.assertRaises(ValueError):
            doc.load([], [[{"kind": "inconnu"}]])
        self.assertEqual(len(doc.objects), 1)


class PlateDialogs(FakeDialogs):
    """Réponses par ordre d'arrivée (`choices`), et fenêtre de progression sans rien afficher."""

    def __init__(self, *choices):
        super().__init__()
        self.choices, self.offered = list(choices), []

    def choose(self, title, text, choices):
        self._record("choose", title, text)
        self.offered.append([key for key, _label in choices])
        return self.choices.pop(0)

    def progress(self, title, text, count, cancelled):
        self.cancelled = cancelled
        return mock.Mock()


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class EditorTest(unittest.TestCase):
    """Éditeur sur un plateau de 150 mm, sans fenêtre."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def make(self, *choices, offset=(0.0, 0.0)):
        layers = LayersModel()
        self.cut, self.engrave = layers.layer_for_role("cut").id, layers.layer_for_role("engrave").id
        self.document = VectorDocument()
        canvas = VectorCanvasView(layers, document=self.document)
        self.addCleanup(canvas.deleteLater)
        machine = MachineConfig()
        machine.update(bed_w=150.0, bed_h=150.0)
        self.dialogs = PlateDialogs(*choices)
        self.editor = VectorEditorController(self.document, canvas, layers, machine, self.dialogs)
        self.editor.plates = PlatesController(self.editor, job_offset=lambda: offset)
        return self.editor

    def model(self, count):
        return model(count, layer=self.cut, engrave=self.engrave)


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class ImportTests(EditorTest):
    def test_spread_then_undo(self):
        editor = self.make("plates")
        self.assertEqual(len(editor.import_objects(self.model(6), plates=True)), 4)
        self.assertEqual((self.document.plate_sizes(), self.document.plate), ([4, 2], 0))
        self.assertEqual(self.dialogs.offered, [["plates", "keep"]])
        self.document.undo()                                                      # a single step
        self.assertEqual(self.document.plate_sizes(), [0])

    def test_keep_cancel_and_no_question_when_it_fits(self):
        editor = self.make("keep", None)
        editor.import_objects(self.model(6), plates=True)
        self.assertEqual((self.document.plate_count, len(self.document.objects)), (1, 2))
        self.document.load([])
        self.assertEqual(editor.import_objects(self.model(6), plates=True), [])
        self.assertEqual(self.document.objects, [])
        editor.import_objects(self.model(2), plates=True)                         # fits: nothing asked
        editor.document.load([])
        editor.import_objects(self.model(6))                                      # other tools: as before
        self.assertEqual(len(self.dialogs.offered), 2)

    def test_one_plate_is_enough_once_arranged(self):
        editor = self.make("plates")
        editor.import_objects(self.model(4), plates=True)
        self.assertEqual(self.document.plate_sizes(), [4])
        self.assertTrue(inside(self.document.objects, 150, 150))

    def test_added_beside_a_drawing_that_stays(self):
        editor = self.make("right", "plates")
        editor.import_objects([rect(0, 0, 150, 80, self.cut)])
        first = self.document.objects[0]
        place = object_bounds(first)
        editor.import_objects(self.model(3), plates=True)
        self.assertEqual(self.document.plate_sizes(), [3, 1])
        self.assertIs(self.document.objects[0], first)
        self.assertEqual(object_bounds(first), place)

    def test_the_job_position_reduces_the_bed(self):
        editor = self.make("plates", offset=(80.0, 0.0))
        editor.import_objects(self.model(2), plates=True)
        self.assertTrue(inside(self.document.objects, 70, 150))

    def test_too_large_a_part_is_said_and_imported_as_before(self):
        editor = self.make()
        editor.import_objects([rect(0, 0, 400, 60, self.cut), rect(0, 100, 20, 20, self.cut)], plates=True)
        self.assertEqual((self.dialogs.kinds(), len(self.document.objects)), (["warning"], 2))
        self.assertIn("400 × 60", self.dialogs.last_text("warning"))

    def test_replace_empties_only_the_displayed_plate(self):
        editor = self.make("plates", "replace")
        editor.import_objects(self.model(6), plates=True)
        editor.import_objects([rect(0, 0, 20, 20, self.cut)], plates=True)
        self.assertEqual(self.document.plate_sizes(), [1, 2])

    def test_split_add_and_remove_by_command(self):
        editor = self.make("plates")
        plates = editor.plates
        editor.import_objects(self.model(6))
        plates.commands()["plates_split"]()
        self.assertEqual(self.document.plate_sizes(), [4, 2])
        plates.commands()["plate_add"]()
        self.assertEqual((self.document.plate_sizes(), self.document.plate), ([4, 0, 2], 1))
        plates.remove_plate()                                                     # empty: no question
        self.assertNotIn("confirm_default_no", self.dialogs.kinds())
        plates.remove_plate()
        self.assertEqual((self.document.plate_sizes(), self.dialogs.kinds()[-1]), ([2], "confirm_default_no"))


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class GeneratorTests(EditorTest):
    """Les outils (boîte…) posent la même question, sauf un dessin déjà calé (puzzle sur l'image)."""

    def context(self, *choices):
        from laser_studio.plugin_api import ToolContext
        editor = self.make(*choices)
        editor.machine.update(bed_w=400.0, bed_h=400.0)
        return ToolContext(editor, mock.Mock())

    def box(self, ctx):
        from types import SimpleNamespace
        from laser_studio_plugins.tools.box import build, geometry
        params = geometry.BoxParams(156, 156, 106, max_width=380.0, lid_type="lip", handle=True, engrave_motif=True,
                                    motif_shape="leaf")
        build.build(ctx, SimpleNamespace(params=params, cut_layer=self.cut, engrave_layer=self.engrave, decors=[]))

    def test_a_box_is_spread(self):
        ctx = self.context("plates")
        self.box(ctx)
        self.assertGreater(self.document.plate_count, 1)
        self.assertTrue(ctx.spread)
        seen = []
        for plate in range(self.document.plate_count):
            self.document.show_plate(plate)
            self.assertTrue(inside(self.document.objects, 400, 400))
            seen += [layer for obj in self.document.objects for layer, _path in obj.engraving_parts()]
        self.assertGreaterEqual(seen.count(self.cut), 7)
        self.assertIn(self.engrave, seen)                                         # the leaf follows its panel

    def test_a_box_imported_as_is_still_advises_nesting(self):
        ctx = self.context("keep")
        self.box(ctx)
        self.assertEqual((self.document.plate_count, ctx.spread), (1, False))

    def test_a_drawing_with_its_place_is_never_spread(self):
        ctx = self.context()
        self.assertTrue(ctx.import_objects([rect(300, 0, 200, 50, self.cut), rect(0, 0, 50, 50, self.cut)],
                                           keep_position=True))
        self.assertEqual(self.dialogs.calls, [])


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class WindowTests(unittest.TestCase):
    """De l'import à la gravure simulée, dans la vraie fenêtre."""

    @classmethod
    def setUpClass(cls):
        import os
        from job_fakes import start_memory_preferences
        cls.app = support.qapp()
        start_memory_preferences(cls)
        cls.enterClassContext(mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "5000"}))
        cls.enterClassContext(mock.patch("laser_studio.controllers.job_queue.JobQueueController.save"))
        from laser_studio.ui.app.main_window import FullLaserStudio
        cls.win = FullLaserStudio()

    def wait(self, condition, timeout=40):
        end = time.time() + timeout
        while time.time() < end:
            self.app.processEvents()
            if condition():
                return True
            time.sleep(0.01)
        return False

    def spread(self):
        """6 carrés sur 2 plateaux de 150 mm, puis en file d'attente."""
        win = self.win
        win.vector_document.load([])
        win.job_queue.clear()
        win.machine.update(bed_w=150.0, bed_h=150.0)
        cut = win.layer_manager.layer_for_role("cut").id
        with mock.patch.object(win.vector_editor.dialogs, "choose", return_value="plates"):
            win.vector_editor.import_objects([rect(i * 70, 0, 60, 60, cut) for i in range(6)], plates=True)
        self.assertEqual(win.vector_document.plate_sizes(), [4, 2])

    def queue_all(self):
        win = self.win
        with mock.patch.object(win.dialogs, "info") as info, mock.patch.object(win.dialogs, "warning") as warning:
            win.tab_vector_editor.plates_bar.queue_button.click()
            self.assertTrue(self.wait(lambda: not win.plate_queue.running))
        self.assertFalse(warning.called, warning.call_args)
        self.assertTrue(info.called)

    def test_every_plate_is_computed_and_queued(self):
        self.spread()
        win = self.win
        bar = win.tab_vector_editor.plates_bar
        self.assertFalse(bar.isHidden())
        bar.buttons[1].click()
        self.assertEqual((win.vector_document.plate, bar.buttons[1].isChecked()), (1, True))
        self.queue_all()
        jobs = win.job_queue.jobs
        self.assertEqual([job["name"] for job in jobs], ["Plateau 1/2", "Plateau 2/2"])
        self.assertTrue(all(job["confirm"] for job in jobs))
        self.assertGreater(len(jobs[0]["gcode"]), len(jobs[1]["gcode"]))             # 4 parts, then 2
        self.assertEqual(win.vector_document.plate, 1)                              # back to the displayed plate
        # Put in the queue again: the old plates are replaced.
        with mock.patch.object(win.dialogs, "choose", return_value="replace"):
            self.queue_all()
        self.assertEqual(len(win.job_queue.jobs), 2)
        # The project keeps the plates, and opens on the first.
        data = json.loads(json.dumps(win.project.data()))
        self.assertEqual((len(data["vector_objects"]), [len(p) for p in data["vector_plates"]]), (4, [2]))

    def test_a_plate_that_cannot_be_computed_leaves_the_queue_unchanged(self):
        self.spread()
        win = self.win
        with mock.patch.object(win.job, "generate", return_value=False), \
                mock.patch.object(win.dialogs, "warning") as warning:
            win.plate_queue.start()
        self.assertTrue(warning.called)
        self.assertEqual((win.job_queue.jobs, win.plate_queue.running), ([], False))

    def run_queue(self):
        from PyQt6.QtWidgets import QMessageBox
        win, panel = self.win, self.win.machine_panel
        yes = QMessageBox.StandardButton.Yes
        for name in ("question", "warning", "information"):
            patcher = mock.patch.object(QMessageBox, name, return_value=yes)
            patcher.start()
            self.addCleanup(patcher.stop)
        win.grbl.update(countdown_s=0)
        if not win.connection.is_connected():
            panel.connection_panel.refresh_requested.emit()
            panel.connection_panel.connect_requested.emit()
        self.assertTrue(win.connection.is_connected())
        win.job_queue.run()
        (follow,) = win.follows.follows
        self.assertTrue(self.wait(lambda: follow.state == "waiting"), follow.state)
        return follow, win.main_tabs_view.currentWidget()

    def test_the_queue_waits_for_the_material_then_goes_on(self):
        self.spread()
        self.queue_all()
        win = self.win
        follow, tab = self.run_queue()
        self.assertEqual((follow.index, follow.active), (1, True))
        self.assertIn("2/2", tab.queue_label.text())
        self.assertIsNotNone(tab.material_box)
        self.assertFalse(tab.material_box.isModal())                                # other engravers stay reachable
        self.assertFalse(self.wait(lambda: follow.state != "waiting", 0.5))         # nothing starts by itself
        win.pause_all.resume()                                                     # F8 never launches the next plate
        self.assertEqual(follow.state, "waiting")
        tab.pause_button.click()                                                    # "Matière en place : continuer"
        self.assertTrue(self.wait(lambda: follow.state == "finished"), follow.state)
        self.assertIsNone(tab.material_box)
        self.assertEqual(win.job_queue.jobs, [])
        tab.done_box.accept()
        self.assertTrue(self.wait(lambda: not win.follows.follows))

    def test_stopped_while_waiting_only_the_remaining_plate_stays(self):
        self.spread()
        self.queue_all()
        win = self.win
        follow, tab = self.run_queue()
        tab.stop_button.click()
        self.assertEqual(follow.state, "cancelled")
        self.assertEqual([job["name"] for job in win.job_queue.jobs], ["Plateau 2/2"])
        win.tabs.close(tab)
        self.assertTrue(self.wait(lambda: not win.follows.follows))
        self.assertIsNone(win.engraver.resume_point)                                # plate 2 never began


if __name__ == "__main__":
    unittest.main()
