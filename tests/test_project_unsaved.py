"""« Nouveau », « Enregistrer sous » et la question sur un projet modifié, dans la vraie fenêtre."""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:  # PyQt6 manquant
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class UnsavedProjectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()               # préférences isolées : rien chez l'utilisateur
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": cls.tmp, "XDG_DATA_HOME": cls.tmp}):
            from laser_studio.ui.app import main_window
            cls.app = QApplication.instance() or QApplication([])
            from job_fakes import start_memory_preferences
            start_memory_preferences(cls)           # rien d'écrit dans les réglages de l'utilisateur
            cls.win = main_window.FullLaserStudio()

    def setUp(self):
        from job_fakes import FakeDialogs
        from laser_studio.controllers import project as module
        for patcher in (mock.patch.object(module, "get_autosave_dir", lambda: self.tmp),
                        mock.patch.object(self.win.connection, "shutdown"),
                        mock.patch.object(self.win.follows, "shutdown"),
                        mock.patch.object(self.win.power_inhibit, "shutdown")):
            patcher.start()
            self.addCleanup(patcher.stop)
        self.project, self.document = self.win.project, self.win.vector_document
        self.dialogs = self.project._dialogs = FakeDialogs(answer=False)
        self.project.new()
        self.other = os.path.join(self.tmp, "autre.lsp")
        self.add(5)
        self.save_as(self.other)
        self.project.new()
        self.dialogs.calls.clear()

    def add(self, width=40):
        from laser_studio.models.vector_objects import ShapeObject
        self.win.vector_canvas.push_undo_snapshot()
        return self.document.add(ShapeObject("Rectangle", width, 20, layer_id=self.win.layer_manager.layers[0].id))

    def save_as(self, path):
        self.dialogs.path = path
        self.assertTrue(self.project.save_as())

    def close(self):
        event = mock.Mock()
        self.win.closeEvent(event)
        return event.accept.called

    def leaving(self):
        """(nom, action, dessin ensuite si elle a lieu) des trois façons de quitter le projet."""
        return (("nouveau", self.project.new, []), ("ouvrir", lambda: self.project.open_path(self.other), [5]),
                ("fermer", self.close, None))

    def widths(self):
        return [obj.width_mm for obj in self.document.objects]

    def test_every_answer_for_every_way_to_leave(self):
        for name, leave, after in self.leaving():
            for case, answer, path, done in (("oui", True, "garde.lsp", True), ("non", False, "", True),
                                             ("annuler", None, "", False), ("oui, boîte annulée", True, "", False),
                                             ("oui, échec", True, "absent/garde.lsp", False)):
                with self.subTest(way=name, case=case):
                    self.dialogs.answer = False
                    self.project.new()
                    self.add()
                    self.dialogs.calls.clear()
                    self.dialogs.answer, self.dialogs.path = answer, path and os.path.join(self.tmp, path)
                    kept = os.path.join(self.tmp, "garde.lsp")
                    if os.path.exists(kept):
                        os.remove(kept)
                    self.assertEqual(leave(), done)
                    self.assertEqual(self.dialogs.kinds().count("ask_save"), 1)
                    self.assertEqual(self.widths(), [40] if not done or after is None else after)
                    if not done:
                        self.assertTrue(self.project.is_modified())
                        self.assertTrue(self.document.can_undo())
                    self.assertEqual(os.path.exists(kept), case == "oui")
                    if case == "oui":
                        with open(kept, encoding="utf-8") as f:
                            self.assertEqual([o["width_mm"] for o in json.load(f)["vector_objects"]], [40])

    def test_nothing_is_asked_when_nothing_changed(self):
        for state in ("vide", "enregistré", "ouvert"):
            for name, leave, _after in self.leaving():
                with self.subTest(state=state, way=name):
                    self.dialogs.answer = False
                    self.project.new()
                    if state == "enregistré":
                        self.add()
                        self.save_as(os.path.join(self.tmp, "sans-question.lsp"))
                    elif state == "ouvert":
                        self.project.open_path(self.other)
                    self.app.processEvents()
                    self.dialogs.calls.clear()
                    self.dialogs.answer = None                          # une question de trop arrêterait tout
                    self.assertTrue(leave())
                    self.assertNotIn("ask_save", self.dialogs.kinds())

    def test_everything_in_the_file_counts_and_undo_brings_it_back(self):
        self.project.open_path(self.other)
        self.assertFalse(self.project.is_modified())
        self.add()
        self.assertTrue(self.project.is_modified())
        self.document.undo()
        self.assertFalse(self.project.is_modified())
        w = self.win
        layer = w.layer_manager.layers[0]
        for name, change, back in (
                ("calque", lambda: w.layer_manager.update(layer.id, speed=1234),
                 lambda speed=layer.speed: w.layer_manager.update(layer.id, speed=speed)),
                ("guide", lambda: self.document.add_guide("h", 12), lambda: self.document.set_guides([])),
                ("paramètre", lambda: self.document.set_parameters({"a": "3"}),
                 lambda: self.document.set_parameters({})),
                ("placement", lambda: w.placement.update(offset_x=7), lambda: w.placement.update(offset_x=0)),
                ("plateau", lambda w0=w.machine.bed_w: w.machine.update(bed_w=w0 + 1),
                 lambda w0=w.machine.bed_w: w.machine.update(bed_w=w0)),
                ("relief", lambda: w.relief.settings.update(speed=w.relief.settings.speed + 1),
                 lambda speed=w.relief.settings.speed: w.relief.settings.update(speed=speed)),
                ("nom", lambda: self.project.set_name("x"), lambda: self.project.set_name("autre"))):
            with self.subTest(name):
                with w.state.material_autosave_paused():
                    change()
                    self.assertTrue(self.project.is_modified())
                    back()
                self.assertFalse(self.project.is_modified())

    def test_text_being_typed_counts(self):
        canvas = self.win.vector_canvas
        self.win.vector_editor.choose_draw_tool("text")
        typing = canvas.text_typing
        from PyQt6.QtCore import QPointF, Qt
        from PyQt6.QtGui import QMouseEvent
        left = Qt.MouseButton.LeftButton
        typing.press(QMouseEvent(QMouseEvent.Type.MouseButtonPress, QPointF(50, 50), QPointF(50, 50), left, left,
                                 Qt.KeyboardModifier.NoModifier))
        typing.editor.setPlainText("Bonjour")
        self.dialogs.answer = None
        self.assertFalse(self.project.new())
        self.assertEqual([obj.text for obj in self.document.objects], ["Bonjour"])

    def test_new_empties_the_piece_and_keeps_the_workshop(self):
        w = self.win
        w.layer_manager.update(w.layer_manager.layers[0].id, speed=1234)
        kept = (w.layer_manager.to_list(), json.dumps(w.materials.materials), w.machine.to_project())
        self.project.open_path(self.other)
        w.layer_manager.load_list(kept[0])
        self.add()
        self.document.add_guide("h", 12)
        self.document.set_parameters({"a": "3"})
        w.placement.update(origin="center", offset_x=12, offset_y=7)      # profil : bas gauche
        w.relief.settings.update(speed=777)
        w.vector_canvas.select_objects(self.document.objects[:1])
        self.assertTrue(w.vector_canvas.nodes.enter())
        w.job.generated.emit("G1 X10 S100", 1, 10.0, 60.0)
        worker = w.job.worker = mock.Mock()                             # génération pas encore finie
        w.job.running = "drawing"
        self.assertTrue(w.tab_console_gcode.gcode())
        self.assertTrue(self.project.new())
        self.assertEqual((self.document.objects, self.document.guides, self.document.parameters), ([], [], {}))
        self.assertEqual((self.document.can_undo(), self.document.can_redo()), (False, False))
        self.assertFalse(w.vector_canvas.nodes.active)
        self.assertEqual((self.project.name, self.project.path, w.header.name_edit.text()), ("", "", ""))
        self.assertEqual((w.tab_console_gcode.gcode(), w.job_display.last_gcode_text), ("", None))
        self.assertFalse(any(a.isEnabled() for a in w.app_actions.gcode_export_actions.values()))
        worker.blockSignals.assert_called_once_with(True)
        w.job.worker = None
        self.assertEqual((w.layer_manager.to_list(), json.dumps(w.materials.materials), w.machine.to_project()), kept)
        self.assertEqual((w.placement.origin, w.placement.offset_x, w.placement.offset_y), ("bottom_left", 0, 0))
        self.assertEqual(w.job_position_box.offset_x_spin.value(), 0)
        self.assertEqual(w.relief.settings.speed, 777)
        self.assertNotIn("warning", self.dialogs.kinds())

    def test_new_takes_the_anchor_of_the_machine_profile(self):
        """Une machine réglée au centre le reste après « Nouveau » ; seuls les décalages reviennent à zéro."""
        w = self.win
        w.machines.current_profile()["origin"] = "center"
        w.placement.update(origin="bottom_left", offset_x=12, offset_y=7)
        self.assertTrue(self.project.new())
        self.assertEqual((w.placement.origin, w.placement.offset_x, w.placement.offset_y), ("center", 0, 0))

    def gcode(self):
        return self.win.tab_console_gcode.gcode()

    def recover(self):
        """Récupération après plantage : le projet « autre » comme sauvegarde automatique."""
        with open(self.other, encoding="utf-8") as f, \
                open(os.path.join(self.tmp, "laser_studio_pro_autosave.json"), "w", encoding="utf-8") as autosave:
            autosave.write(f.read())
        self.dialogs.answer = True                                      # Oui : récupérer
        self.project.offer_autosave_recovery()

    def test_a_generation_that_just_ended_does_not_come_back(self):
        """Le thread a fini, son G-Code attend d'être affiché : il ne revient pas dans le projet suivant."""
        job = self.win.job
        job.dialogs = self.dialogs
        self.addCleanup(setattr, job, "dialogs", self.win.dialogs)
        for leave in (self.project.new, lambda: self.project.open_path(self.other)):
            self.add()
            self.dialogs.answer = True
            self.assertTrue(job.generate())
            job.worker.wait(10000)
            self.dialogs.answer = False
            self.assertTrue(leave())
            self.app.processEvents()
            self.assertEqual(self.gcode(), "")

    def test_opening_or_recovering_forgets_the_gcode(self):
        for name, opening in (("ouvrir", lambda: self.project.open_path(self.other)), ("récupérer", self.recover)):
            with self.subTest(name):
                self.project.mark_saved()
                self.win.job.generated.emit("G1 X10 S100", 1, 10.0, 60.0)
                opening()
                self.assertEqual(self.widths(), [5])
                self.assertEqual((self.gcode(), self.win.job_display.last_gcode_text), ("", None))
                self.assertFalse(any(a.isEnabled() for a in self.win.app_actions.gcode_export_actions.values()))

    def test_gcode_stays_when_the_opening_fails_or_is_refused(self):
        broken = os.path.join(self.tmp, "casse.lsp")
        with open(broken, "w", encoding="utf-8") as f:
            json.dump({"vector_objects": [None]}, f)
        self.add()
        self.win.job.generated.emit("G1 X10 S100", 1, 10.0, 60.0)
        for answer, path in ((None, self.other), (False, broken)):
            self.dialogs.answer = answer
            self.assertFalse(self.project.open_path(path))
            self.assertEqual((self.gcode(), self.win.job_display.last_gcode_text), ("G1 X10 S100", "G1 X10 S100"))

    def test_preview_of_a_running_job_stays(self):
        for leave in (self.project.new, lambda: self.project.open_path(self.other)):
            self.win.job.generated.emit("G1 X10 S100", 1, 10.0, 60.0)
            with mock.patch.object(self.win.connection, "is_streaming", return_value=True), \
                    mock.patch.object(self.win.connection, "soft_reset") as reset:
                self.assertTrue(leave())
            reset.assert_not_called()
            self.assertEqual((self.gcode(), self.win.job_display.last_gcode_text), ("", "G1 X10 S100"))

    def test_a_running_job_goes_on_untouched(self):
        """Graveur simulé : « Nouveau », puis une ouverture, en pleine gravure ; toutes ses lignes partent."""
        from laser_common.grbl.simulator import SIMULATED_PORT
        connection, finished = self.win.connection, []
        lines = ["G21", "G90", "M4 S0"] + [f"G1 X{i % 7} Y{i % 5} S100 F6000" for i in range(400)] + ["M5"]
        gcode = "\n".join(lines)
        self.win.placement.update(offset_x=50)
        self.win.job.generated.emit(gcode, len(lines), 10.0, 60.0)
        with mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "20"}):
            self.assertTrue(connection.connect(SIMULATED_PORT))
        self.addCleanup(connection.disconnect)
        received, write = [], connection.usb.ser.write
        connection.usb.ser.write = lambda data: (received.append(bytes(data)), write(data))[1]

        def wait(condition):
            end = time.monotonic() + 30
            while not condition() and time.monotonic() < end:
                self.app.processEvents()
                time.sleep(0.005)
            self.assertTrue(condition())

        connection.pause_status_poll()                               # comme « Envoyer au laser »
        self.win.engraver.start_stream(gcode, finished.append)
        sent = lambda: b"".join(data for data in received if data != b"?").count(b"\n")         # noqa: E731
        wait(lambda: sent() > 20)
        for leave in (self.project.new, lambda: self.project.open_path(self.other)):
            before = sent()
            self.assertTrue(leave())
            self.assertTrue(connection.is_streaming())
            self.assertEqual((self.gcode(), self.win.job_display.last_gcode_text), ("", gcode))
            wait(lambda n=before: sent() > n)
        wait(lambda: finished)
        self.assertEqual(finished, [True])
        stream = b"".join(data for data in received if data != b"?").decode().split("\n")
        expected = [line.replace(" ", "") for line in lines]                                  # envoyées sans espaces
        self.assertEqual([line for line in stream if line in expected], expected)              # tout, dans l'ordre
        self.assertFalse(any("\x18" in line or "!" in line for line in stream))                 # ni arrêt ni pause

    def test_new_closes_an_open_group_and_a_sketch(self):
        from laser_studio.models.vector_objects import GroupObject, ShapeObject
        group = self.document.add(GroupObject([ShapeObject("Rectangle", 20, 10, x_mm=x) for x in (0, 40)]))
        self.document.open_group(group)
        self.project.new()
        self.assertEqual((self.document.objects, self.document.open_groups), ([], []))
        self.win.vector_editor.sketches.new_sketch()
        self.assertTrue(self.win.vector_canvas.sketch.active)
        self.project.new()
        self.assertFalse(self.win.vector_canvas.sketch.active)
        self.assertEqual(self.document.objects, [])

    def test_opening_forgets_the_undo_steps_of_the_previous_project(self):
        self.add()
        self.project.open_path(self.other)
        self.assertEqual((self.document.can_undo(), self.document.can_redo()), (False, False))

    def test_unreadable_project_changes_nothing(self):
        self.project.open_path(self.other)
        self.add()
        self.document.undo()
        self.add()
        before, steps = self.project.data(), len(self.document._undo_stack)
        with open(self.other, encoding="utf-8") as f:
            good = json.load(f)
        bad = {**good, "vector_objects": good["vector_objects"] + [{"kind": "inconnu"}, None], "bed_w": 77,
               "layers": [], "materials_db": {}, "vector_guides": [["h", 3]], "vector_parameters": {"b": "1"}}
        for text in ("{abîmé", "[1]", "", json.dumps(bad)):
            with self.subTest(text[:8]):
                path = os.path.join(self.tmp, "casse.lsp")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                self.dialogs.answer = False
                self.dialogs.calls.clear()
                self.assertFalse(self.project.open_path(path))
                self.assertIn("error", self.dialogs.kinds())
                self.assertEqual(self.project.data(), before)
                self.assertEqual(len(self.document._undo_stack), steps)
                self.assertEqual(self.project.path, self.other)
                self.assertTrue(self.project.is_modified())

    def test_cancelled_save_as_changes_neither_the_name_nor_the_file(self):
        self.project.open_path(self.other)
        self.dialogs.path = ""
        self.win.app_actions.save_project_as.trigger()
        self.assertEqual((self.project.name, self.project.path), ("autre", self.other))
        self.dialogs.path = os.path.join(self.tmp, "copie.lsp")
        self.win.app_actions.save_project_as.trigger()
        self.assertEqual((self.project.name, self.project.path), ("autre", self.dialogs.path))

    def test_shortcuts(self):
        actions = self.win.app_actions
        self.assertEqual(actions.new_project.shortcut().toString(), "Ctrl+N")
        self.assertEqual(actions.save_project_as.shortcut().toString(), "Ctrl+Shift+S")

    def test_abandoned_project_keeps_its_autosave(self):
        """« Nouveau » et l'ouverture n'effacent pas la sauvegarde automatique ; enregistrer, si."""
        autosave = os.path.join(self.tmp, "laser_studio_pro_autosave.json")
        for leave in (self.project.new, lambda: self.project.open_path(self.other)):
            self.add()
            with open(autosave, "w", encoding="utf-8") as f:
                json.dump(self.project.data(), f)
            self.assertTrue(leave())
            self.assertTrue(os.path.exists(autosave))


if __name__ == "__main__":
    unittest.main()
