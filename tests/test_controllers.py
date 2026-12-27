"""Contrôleurs (controllers/) testés seuls, sans la fenêtre : faux onglets,
faux graveur, boîtes de message interceptées."""

import json
import os
import sys
import tempfile
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from PIL import Image
    from job_fakes import memory_preferences
    from PyQt6.QtWidgets import (
        QApplication,
        QComboBox,
        QFileDialog,
        QMessageBox,
    )
    from laser_studio.controllers import job_queue as jq
    from laser_studio.controllers.job_queue import Engraver, JobQueueController
    from laser_studio.controllers.materials import MaterialsController
    from laser_studio.controllers.matrix_image import MatrixImageController
    from laser_studio.controllers import project as project_module
    from laser_studio.controllers.png2svg import Png2SvgController
    from laser_studio.controllers.project import ProjectController
    from laser_studio.i18n import tr
    from laser_studio.models.layers import LayersModel
except ImportError:  # PyQt6, Pillow... missing
    JobQueueController = None

SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">'
    '<path d="M0 0 L50 0 L50 20 Z"/><rect x="60" y="5" width="20" '
    'height="10"/></svg>'
)


class _QtTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.messages = []
        for name in ("information", "warning", "critical"):
            patcher = mock.patch.object(
                QMessageBox,
                name,
                side_effect=lambda *a, _n=name: self.messages.append(_n),
            )
            patcher.start()
            self.addCleanup(patcher.stop)


@unittest.skipIf(JobQueueController is None, "PyQt6 non importable ici")
class Png2SvgControllerTests(_QtTest):
    def make(self, layers=None):
        added = []
        controller = Png2SvgController(
            None,
            layers or LayersModel(),
            bed_height=lambda: 300.0,
            add_to_vector_editor=added.extend,
        )
        return controller, added

    def test_svg_objects_go_to_the_vector_editor(self):
        controller, added = self.make()
        controller.send_to_vector_editor(SVG)
        self.assertGreaterEqual(len(added), 1)
        self.assertEqual(self.messages, ["information"])  # success

    def layer_ids(self, svg_body):
        """Calque de gravure, calque de découpe et calques des objets d'un SVG envoyé à l'éditeur."""
        layers = LayersModel()
        controller, added = self.make(layers)
        controller.send_to_vector_editor(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="100" height="50">{svg_body}</svg>')
        return (layers.layer_for_role("engrave").id, layers.layer_for_role("cut").id,
                {obj.layer_id for obj in added})

    def test_filled_shapes_go_to_the_engraving_layer(self):
        """Rendu « Remplissage » : surfaces noires à graver, pas à découper."""
        engrave, _cut, used = self.layer_ids('<path d="M10 10 H60 V40 H10 Z" fill="#000000"/>')
        self.assertEqual(used, {engrave})

    def test_red_shapes_go_to_the_cut_layer_and_black_ones_to_the_engraving_layer(self):
        engrave, cut, used = self.layer_ids(
            '<path d="M10 10 H60 V40 H10 Z" fill="#000000"/><path d="M70 10 H90 V40 Z" fill="#ff0000"/>')
        self.assertEqual(used, {engrave, cut})

    def test_outline_and_centerline_strokes_go_to_the_cut_layer(self):
        """Rendu « Contour » et ligne centrale : traits à suivre, donc découpe."""
        _engrave, cut, used = self.layer_ids(
            '<path d="M10 10 H60 V40 H10 Z" fill="none" stroke="#000000" stroke-width="0.3"/>')
        self.assertEqual(used, {cut})

    def test_empty_svg_adds_nothing(self):
        controller, added = self.make()
        controller.send_to_vector_editor(
            '<svg xmlns="http://www.w3.org/2000/svg"/>'
        )
        self.assertEqual((added, self.messages), ([], ["information"]))

    def test_invalid_svg_is_reported(self):
        controller, added = self.make()
        controller.send_to_vector_editor("pas du SVG")
        self.assertEqual((added, self.messages), ([], ["critical"]))

    def test_export_writes_the_chosen_file(self):
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from job_fakes import FakeDialogs
        with tempfile.TemporaryDirectory() as folder:
            target = os.path.join(folder, "dessin")
            dialogs = FakeDialogs(path=target)
            controller = Png2SvgController(None, LayersModel(), bed_height=lambda: 300.0,
                                           add_to_vector_editor=lambda objects: None, dialogs=dialogs)
            self.assertEqual(controller.export_svg(SVG), target + ".svg")       # extension added
            with open(target + ".svg", encoding="utf-8") as f:
                self.assertEqual(f.read(), SVG)
            self.assertIsNone(Png2SvgController(None, LayersModel(), bed_height=lambda: 300.0,
                                                add_to_vector_editor=lambda o: None,
                                                dialogs=FakeDialogs(path="")).export_svg(SVG))   # cancelled

    def test_without_layer_nothing_happens(self):
        layers = LayersModel()
        layers.layers = []
        controller, added = self.make(layers)
        controller.send_to_vector_editor(SVG)
        self.assertEqual((added, self.messages), ([], ["warning"]))


class FakeMatrixPage:
    def __init__(self):
        self.source_image = None
        self.source = None
        self.checked = False
        self._invert = False

    def set_source_image(self, image, name, width_mm):
        self.source_image = image
        self.source = (image.mode, name, width_mm)

    def set_image_test_checked(self, checked):
        self.checked = checked

    def tile_settings(self):
        return (100.0, 10.0, 10.0, 0.5, 0.5)

    def image_test_invert(self):
        """Négatif du test image (indépendant de « Graver une image »)."""
        return self._invert


@unittest.skipIf(JobQueueController is None, "PyQt6 non importable ici")
class MatrixImageControllerTests(_QtTest):
    def make(self, loaded=None):
        page = FakeMatrixPage()
        settings = dict(
            bright=0,
            contrast=0,
            gamma=100,
            sharp=0,
            invert=False,
            algo="Floyd-Steinberg",
        )
        controller = MatrixImageController(
            page, loaded_image=lambda: loaded, image_settings=lambda: settings
        )
        return controller, page

    def test_loaded_image_is_used_at_its_width(self):
        controller, page = self.make((Image.new("RGB", (40, 20)), 120.0))
        controller.use_loaded_image()
        self.assertEqual(page.source[0], "L")
        self.assertEqual(page.source[2], 120.0)

    def test_without_loaded_image_a_message_is_shown(self):
        controller, page = self.make()
        controller.use_loaded_image()
        self.assertEqual((page.source, self.messages), (None, ["information"]))

    def test_checking_the_test_takes_the_loaded_image(self):
        controller, page = self.make((Image.new("L", (40, 20)), 80.0))
        controller.on_image_test_toggled(False)
        self.assertIsNone(page.source_image)
        controller.on_image_test_toggled(True)
        self.assertIsNotNone(page.source_image)

    def test_real_width_from_a_plausible_resolution(self):
        width = MatrixImageController._real_width_mm
        image = Image.new("L", (300, 10))
        self.assertAlmostEqual(width(image, (300, 300)), 25.4)
        self.assertIsNone(width(image, (5, 5)))  # implausible resolution
        self.assertIsNone(width(image, None))

    def test_tile_is_an_engraving_of_the_image(self):
        controller, page = self.make((Image.new("L", (200, 200), 128), 100.0))
        tile = controller.build_tile(10.0)
        self.assertEqual(tile["arr"].shape, (100, 100))  # 10 mm at 10 l/mm
        self.assertFalse(tile["grayscale"])


class FakeQueueTab:
    def __init__(self):
        self.names, self.status, self.sent = [], "", []
        self.run_enabled, self.row = True, -1

    def add_job(self, name):
        self.names.append(name)

    def remove_job(self, row):
        del self.names[row]

    def set_jobs(self, names):
        self.names = list(names)

    def job_names(self):
        return list(self.names)

    def selected_row(self):
        return self.row

    def select_job(self, row):
        self.row = row

    def set_status(self, text):
        self.status = text

    def set_run_enabled(self, enabled):
        self.run_enabled = enabled

    # Also serves as the record of the G-Code sent (SentGcodeLog).
    def clear_lines(self):
        self.sent = []

    def append_lines(self, lines):
        self.sent += lines


class FakeEngraver:
    """Envoi instantané : chaque job finit proprement, sauf ceux listés."""

    def __init__(self, connected=True, failing=(), busy=False):
        self.calls, self.connected, self.failing, self.busy = [], connected, failing, busy
        self.refused = 0

    def engraver(self):
        def record(name, result=None):
            return lambda *a: (self.calls.append((name,) + a[:1]), result)[1]

        return Engraver(
            is_connected=lambda: self.connected,
            last_state=lambda: "Idle",
            confirm_homed=lambda: True,
            start_stream=self.start_stream,
            stream_ended=record("stream_ended"),
            pause_status_poll=record("pause"),
            resume_status_poll=record("resume"),
            jobs_finished=record("jobs_finished"),
            may_send=self.may_send,
        )

    def may_send(self):
        """Comme EngraverController.allowed : refuse et le dit (ici, un appel noté)."""
        ok = self.connected and not self.busy
        if not ok:
            self.refused += 1
        return ok

    def start_stream(self, gcode, on_finished):
        self.calls.append(("start", gcode))
        on_finished(gcode not in self.failing)
        return True                                   # send accepted (None: engraver busy)


@unittest.skipIf(JobQueueController is None, "PyQt6 non importable ici")
class JobQueueControllerTests(_QtTest):
    def setUp(self):
        super().setUp()
        self.dir = tempfile.mkdtemp()
        patcher = mock.patch.object(jq, "get_autosave_dir", lambda: self.dir)
        patcher.start()
        self.addCleanup(patcher.stop)
        patcher = mock.patch.object(
            QMessageBox,
            "question",
            return_value=QMessageBox.StandardButton.Yes,
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def make(self, gcodes=(), **engraver):
        tab, fake = FakeQueueTab(), FakeEngraver(**engraver)
        console = {"text": ""}
        queue = JobQueueController(
            tab,
            None,
            fake.engraver(),
            current_gcode=lambda: console["text"],
            log_to_console=lambda text: None,
            sent_log=tab,
        )
        for gcode in gcodes:
            console["text"] = gcode
            queue.add_current_gcode()
        return queue, tab, fake

    def test_jobs_are_added_with_unique_names(self):
        queue, tab, _ = self.make(["G1 X1", "G1 X2"])
        self.assertEqual(len(set(tab.names)), 2)
        self.assertEqual(
            [job["gcode"] for job in queue.jobs], ["G1 X1", "G1 X2"]
        )
        queue2, _, _ = self.make([""])
        self.assertEqual((queue2.jobs, self.messages), ([], ["warning"]))

    def test_reordering_follows_the_list(self):
        queue, tab, _ = self.make(["G1 X1", "G1 X2", "G1 X3"])
        tab.names = [tab.names[2], tab.names[0], tab.names[1]]
        queue.on_reordered()
        self.assertEqual(
            [job["gcode"] for job in queue.jobs], ["G1 X3", "G1 X1", "G1 X2"]
        )

    def test_queue_is_saved_and_restored(self):
        queue, tab, _ = self.make(["G1 X1", "G1 X2"])
        path = os.path.join(self.dir, jq.QUEUE_FILENAME)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(queue.jobs, f)
        restored, tab2, _ = self.make()
        restored.load()
        self.assertEqual(tab2.names, tab.names)
        self.assertEqual(
            [job["gcode"] for job in restored.jobs], ["G1 X1", "G1 X2"]
        )

    def test_queue_does_not_start_while_the_engraver_is_busy(self):
        """Un job direct (ou un homing) en cours : la file ne démarre pas, sinon deux envois se mélangent."""
        queue, tab, fake = self.make(["G1 X1"], busy=True)
        queue.run()
        self.assertEqual([c for c in fake.calls if c[0] == "start"], [])
        self.assertEqual(fake.refused, 1)
        self.assertEqual(len(queue.jobs), 1)

    def test_jobs_are_sent_one_after_the_other(self):
        queue, tab, fake = self.make(["G1 X1", "G1 X2"])
        queue.run()
        starts = [c[1] for c in fake.calls if c[0] == "start"]
        self.assertEqual(starts, ["G1 X1", "G1 X2"])
        self.assertEqual(fake.calls[0], ("pause",))
        self.assertEqual(fake.calls[-2:], [("resume",), ("jobs_finished",)])
        self.assertEqual((queue.jobs, tab.names), ([], []))  # queue emptied
        self.assertTrue(tab.run_enabled)
        self.assertEqual(self.messages, ["information"])

    def test_an_interrupted_job_stops_the_queue(self):
        queue, tab, fake = self.make(["G1 X1", "G1 X2"], failing=("G1 X1",))
        queue.run()
        self.assertEqual(
            [c[1] for c in fake.calls if c[0] == "start"], ["G1 X1"]
        )
        self.assertEqual(len(queue.jobs), 2)  # queue kept
        self.assertEqual(self.messages, ["warning"])

    def test_a_stop_forgets_only_the_engraved_plates(self):
        queue, tab, fake = self.make(["G1 X1"], failing=("G1 X3",))
        queue.add_plates([("Plateau 1/2", "G1 X2"), ("Plateau 2/2", "G1 X3")])
        with mock.patch.object(queue._dialogs, "ask_material_change", lambda _name, answer: answer(True)):
            queue.run()
        self.assertEqual(tab.names, [tab.names[0], "Plateau 2/2"])
        self.assertEqual([job["gcode"] for job in queue.jobs], ["G1 X1", "G1 X3"])

    def test_the_queue_waits_for_the_material_without_blocking(self):
        """Sans onglet de gravure : la question « Changez la matière » ne bloque pas la fenêtre ; la file attend la
        réponse, puis continue (ou s'arrête sur « Plus tard »)."""
        for ready, starts, kept in ((True, ["G1 X1", "G1 X2"], 0), (False, ["G1 X1"], 1)):
            with self.subTest(ready=ready):
                self.messages.clear()
                queue, tab, fake = self.make()
                queue.add_plates([("Plateau 1/2", "G1 X1"), ("Plateau 2/2", "G1 X2")])
                queue.run()
                boxes = [w for w in QApplication.topLevelWidgets() if isinstance(w, QMessageBox) and w.isVisible()]
                self.assertEqual(len(boxes), 1)
                box = boxes[0]
                self.assertFalse(box.isModal())
                self.assertEqual([c[1] for c in fake.calls if c[0] == "start"], ["G1 X1"])   # waits
                self.assertFalse(tab.run_enabled)
                ready_button = next(b for b in box.buttons() if b.text() == tr("follow.material_ready"))
                (ready_button if ready else box.escapeButton()).click()
                self.assertEqual([c[1] for c in fake.calls if c[0] == "start"], starts)
                self.assertEqual((len(queue.jobs), tab.run_enabled), (kept, True))

    def test_the_whole_queue_goes_to_one_engraving_tab(self):
        """Onglets de gravure : la file entière part dans un seul onglet (EngraverController.send_queue) ; la file
        n'envoie rien elle-même, se vide à la fin propre, et reste là après un échec."""
        from PyQt6.QtCore import QObject, pyqtSignal

        class Follow(QObject):
            state_changed = pyqtSignal(str)

        for end, messages, kept in (("finished", ["information"], 0), ("interrupted", ["warning"], 2)):
            with self.subTest(end=end):
                self.messages.clear()
                queue, tab, fake = self.make(["G1 X1", "G1 X2"])
                follow, handed = Follow(), []
                queue._engraver.run_in_tab = lambda jobs: handed.append(jobs) or follow
                queue.run()
                self.assertEqual([[job["gcode"] for job in jobs] for jobs in handed], [["G1 X1", "G1 X2"]])
                self.assertEqual(fake.calls, [])                     # neither send nor pause of the status polling
                self.assertFalse(tab.run_enabled)
                follow.state_changed.emit("running")
                self.assertEqual((self.messages, tab.run_enabled), ([], False))
                follow.state_changed.emit(end)
                self.assertEqual((self.messages, tab.run_enabled, len(queue.jobs)), (messages, True, kept))

    def test_nothing_is_sent_when_disconnected(self):
        queue, _, fake = self.make(["G1 X1"], connected=False)
        queue.run()
        self.assertEqual((fake.calls, fake.refused), ([], 1))


@unittest.skipIf(JobQueueController is None, "PyQt6 non importable ici")
class ProjectControllerTests(_QtTest):
    def setUp(self):
        super().setUp()
        self.dir = tempfile.mkdtemp()
        patcher = mock.patch.object(
            project_module, "get_autosave_dir", lambda: self.dir
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        # Recent projects in a temporary file, never in the
        # user's settings.
        memory_preferences(self)
        self.state = {"bright": 12, "raw_image_b64": None}
        self.image = Image.new("L", (8, 4), 200)
        self.restored, self.recent = [], []
        self.project = ProjectController(
            None,
            capture=lambda deferred=False: (dict(self.state), self.image),
            restore=lambda data, image: self.restored.append((data, image)),
            show_recent_projects=self.recent.append,
            log_to_console=lambda text: None,
        )
        self.project.mark_saved()

    def save_to(self, path):
        # The controller goes through UserDialogs, which opens the Qt dialog: we intercept it.
        with mock.patch.object(
            QFileDialog,
            "getSaveFileName",
            return_value=(path, ""),
        ):
            return self.project.save_as()

    def test_saved_file_contains_the_state_and_the_image(self):
        path = os.path.join(self.dir, "p.lsp")
        self.assertTrue(self.save_to(path))
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["bright"], 12)
        image = ProjectController.decode_image(data["raw_image_b64"])
        self.assertEqual((image.size, image.getpixel((0, 0))), ((8, 4), 200))
        self.assertEqual(self.recent[-1], [path])  # recent projects
        self.assertEqual(self.messages, ["information"])

    def test_a_giant_image_in_a_project_is_refused_before_decoding(self):
        # Project received from a third party: 10,000 x 9,000 pixels fit in a few KB of PNG, but not in memory.
        import base64
        import io
        from PIL import Image
        buffer = io.BytesIO()
        Image.new("1", (10_000, 9_000)).save(buffer, format="PNG")
        with self.assertRaises(ValueError):
            ProjectController.decode_image(base64.b64encode(buffer.getvalue()).decode())

    def test_cancelled_or_failed_save(self):
        self.assertFalse(self.save_to(""))
        self.assertFalse(self.save_to("/nexiste/pas/p.lsp"))
        self.assertEqual(self.messages, ["critical"])

    def test_opened_project_is_restored_with_its_image(self):
        path = os.path.join(self.dir, "p.lsp")
        self.save_to(path)
        self.project.open_path(path)
        data, image = self.restored[-1]
        self.assertEqual(data["bright"], 12)
        self.assertEqual(image.size, (8, 4))

    def test_project_name_is_suggested_saved_and_read_back(self):
        shown = []
        self.project._show_name = lambda name, path: shown.append((name, path))
        self.project.set_name("  Porte-clés atelier ")
        self.assertEqual(shown[-1], ("Porte-clés atelier", ""))
        path = os.path.join(self.dir, "atelier.lsp")
        with mock.patch.object(QFileDialog, "getSaveFileName", return_value=(path, "")) as dialog:
            self.project.save()                                         # never saved: the dialog
        self.assertEqual(dialog.call_args.args[2], "Porte-clés atelier.lsp")           # suggested name
        from laser_studio.i18n import tr
        self.assertEqual(dialog.call_args.args[3], tr("project.save_filter"))      # whatever the language
        self.assertEqual(shown[-1], ("Porte-clés atelier", path))
        self.project.set_name("")
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            self.project.open_path(path)                                               # name cleared: modified
        self.assertEqual(self.restored[-1][0]["project_name"], "Porte-clés atelier")
        self.assertEqual(shown[-1], ("Porte-clés atelier", path))                      # saved name
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        del data["project_name"]                                                        # old project
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        self.project.open_path(path)
        self.assertEqual(shown[-1], ("atelier", path))                                  # file name

    def test_a_name_typed_without_extension_gets_lsp(self):
        self.assertTrue(self.save_to(os.path.join(self.dir, "sans-extension")))
        self.assertTrue(os.path.exists(os.path.join(self.dir, "sans-extension.lsp")))
        self.assertEqual(self.project.path, os.path.join(self.dir, "sans-extension.lsp"))
        from PyQt6.QtWidgets import QMessageBox
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as asked:
            self.assertFalse(self.save_to(os.path.join(self.dir, "sans-extension")))   # exists: we ask
        asked.assert_called_once()

    def test_an_old_json_project_opens_and_is_saved_as_lsp_next_to_it(self):
        old = os.path.join(self.dir, "ancien.json")
        self.save_to(old)
        self.assertTrue(self.project.open_path(old))
        with mock.patch.object(QFileDialog, "getSaveFileName") as dialog:
            self.assertTrue(self.project.save())
        dialog.assert_not_called()
        self.assertTrue(os.path.exists(os.path.join(self.dir, "ancien.lsp")))
        self.assertTrue(os.path.exists(old))                                 # the original stays intact

    def test_ctrl_s_saves_in_place_under_the_name_of_the_header(self):
        from PyQt6.QtWidgets import QMessageBox
        path = os.path.join(self.dir, "boule.lsp")
        self.save_to(path)
        self.state["bright"] = 40
        with mock.patch.object(QFileDialog, "getSaveFileName") as dialog:
            self.assertTrue(self.project.save())                             # no question, at the same place
            dialog.assert_not_called()
            with open(path, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["bright"], 40)
            self.project.set_name("boule rouge")                             # rename: the name in front
            self.assertTrue(self.project.save())
            renamed = os.path.join(self.dir, "boule rouge.lsp")
            self.assertEqual(self.project.path, renamed)
            self.assertTrue(os.path.exists(path))                            # the old file stays
            self.project.set_name("boule")                                   # name of another project: we ask
            with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No) as asked:
                self.assertFalse(self.project.save())
            asked.assert_called_once()
            dialog.assert_not_called()

    def test_a_broken_file_changes_nothing(self):
        path = os.path.join(self.dir, "casse.lsp")
        with open(path, "w", encoding="utf-8") as f:
            f.write("{pas du json")
        self.project.open_path(path)
        self.assertEqual((self.restored, self.messages), ([], ["critical"]))

    def test_failed_recovery_keeps_the_autosave(self):
        """Récupération après plantage qui échoue : la sauvegarde reste, pour un nouvel essai. Réussie, elle
        reste aussi, jusqu'à l'enregistrement : le projet récupéré n'est encore nulle part ailleurs."""
        autosave = os.path.join(self.dir, project_module.AUTOSAVE_FILENAME)
        with open(autosave, "w", encoding="utf-8") as f:
            f.write("{abîmé")
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.project.offer_autosave_recovery()
        self.assertTrue(os.path.exists(autosave))
        with open(autosave, "w", encoding="utf-8") as f:                 # readable backup
            json.dump(self.project.data(), f)
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.project.offer_autosave_recovery()
        self.assertTrue(os.path.exists(autosave))
        self.assertTrue(self.project.is_modified())
        self.assertNotIn([autosave], self.recent)
        # Recovered but not saved: neither a file nor the autosave name.
        self.assertEqual((self.project.name, self.project.path), ("", ""))
        self.assertEqual(self.restored[-1][0]["bright"], 12)
        self.save_to(os.path.join(self.dir, "recupere.lsp"))
        self.assertFalse(os.path.exists(autosave))
        self.assertFalse(self.project.is_modified())

    def test_autosave_can_be_opened_again(self):
        self.state["nœuds"] = [[i, i / 3, None, None] for i in range(3000)]
        self.project.set_name("boîte")
        self.project.autosave()
        writer = project_module.get_background_writer()
        self.assertTrue(writer.wait_idle(10))
        path = os.path.join(self.dir, project_module.AUTOSAVE_FILENAME)
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), json.dumps(self.project.data()))
        # A failing backup leaves the previous one intact.
        self.state["nœuds"] = object()
        self.project.autosave()
        self.assertTrue(writer.wait_idle(10))
        self.assertIsInstance(writer.pop_error(path), TypeError)
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No):
            self.assertTrue(self.project.open_path(path))          # modified project: the question can be asked
        self.assertEqual(len(self.restored[-1][0]["nœuds"]), 3000)

    def test_data_without_image(self):
        self.assertIsNone(
            self.project.data(encode_image=False)["raw_image_b64"]
        )
        self.image = None
        self.assertIsNone(self.project.data()["raw_image_b64"])


@unittest.skipIf(JobQueueController is None, "PyQt6 non importable ici")
class MaterialsControllerTests(_QtTest):
    def make(self):
        self.applied, self.current = [], {
            "sp_e": 1,
            "pw_e": 2,
            "sp_c": 3,
            "pw_c": 4,
            "pass_c": 5,
        }
        combo = QComboBox()
        self.addCleanup(combo.deleteLater)
        materials = {"Personnalisé": {"sp_e": 9}, "Bois": {"sp_e": 8}}
        combo.addItems(list(materials))
        controller = MaterialsController(
            None,
            combo,
            materials,
            current_settings=lambda: dict(self.current),
            apply_settings=self.applied.append,
        )
        return controller, combo

    def test_selected_material_is_applied_and_saved(self):
        controller, combo = self.make()
        combo.setCurrentIndex(combo.findData("Bois"))
        controller.apply_selected()
        # Material completed with the three base layers (engraving, cutting, marking).
        (applied,) = self.applied
        self.assertEqual(applied["sp_e"], 8)
        self.assertEqual(sorted(d["role"] for d in applied["layers"]), ["cut", "engrave", "mark"])
        # No more "Save" button: the window copies the current settings into the
        # chosen material at each layer change.
        self.assertTrue(controller.store_current_settings())
        self.assertEqual(controller.materials["Bois"]["sp_e"], self.current["sp_e"])
        self.assertFalse(controller.store_current_settings())     # nothing new

    def test_new_and_deleted_materials(self):
        controller, combo = self.make()
        with mock.patch("laser_studio.ui.user_dialogs.MaterialDialog.answer",
                        return_value=(" Verre ", "#102030", "#f0e0d0")):
            controller.new_material()
        self.assertEqual(combo.currentText(), "Verre")
        self.assertIn("Verre", controller.materials)
        # Choice by internal name: the displayed text is translated ("Custom" in English, as in the RPM).
        combo.setCurrentIndex(combo.findData("Personnalisé"))
        controller.delete_selected()  # forbidden
        self.assertIn("Personnalisé", controller.materials)
        with mock.patch.object(
            QMessageBox,
            "question",
            return_value=QMessageBox.StandardButton.Yes,
        ):
            combo.setCurrentIndex(combo.findData("Verre"))
            controller.delete_selected()
        self.assertNotIn("Verre", controller.materials)

    def test_dialogs_are_injected(self):
        """Avec des boîtes de dialogue simulées : aucune boîte Qt, réponses choisies."""
        from job_fakes import FakeDialogs
        controller, combo = self.make()
        controller._dialogs = dialogs = FakeDialogs(answer=False, text="  Cuir  ")
        controller.new_material()
        self.assertEqual(combo.currentText(), "Cuir")
        controller.delete_selected()                     # deletion refused
        self.assertIn("Cuir", controller.materials)
        combo.setCurrentIndex(combo.findData("Personnalisé"))
        controller.delete_selected()                     # the default profile cannot be deleted
        self.assertEqual(dialogs.kinds(), ["ask_material", "confirm_yes_no", "warning"])
        dialogs.text = None                              # input cancelled
        controller.new_material()
        self.assertNotIn("", controller.materials)

    def test_material_look_and_image_preset(self):
        """Un profil fourni a les couleurs et le préréglage de sa matière d'aperçu ; un profil créé par l'utilisateur
        a ses deux couleurs (proposées d'après le profil choisi), gardées quand les calques changent, exportées et
        importées ; une couleur illisible (fichier importé) est ignorée."""
        from job_fakes import FakeDialogs
        from laser_studio.controllers.materials import image_preset, material_look
        from laser_studio.gcode.preview import PREVIEW_MATERIALS
        self.assertEqual(material_look("Ardoise / Carrelage", {}),
                         {key: PREVIEW_MATERIALS["slate"][key] for key in ("material_rgb", "burn_rgb")})
        self.assertEqual(image_preset("Cuir 2mm", {}), "leather")
        self.assertEqual(image_preset("Inconnu", {}), "")
        # User profile with a dark material and a light burn: photo in negative, like black acrylic.
        self.assertEqual(image_preset("Mon acrylique", {"material_color": "#101010", "burn_color": "#f0f0f0"}),
                         "acrylic_black")
        self.assertEqual(image_preset("Mon bois", {"material_color": "#c8a070", "burn_color": "#503723"}), "")
        self.assertEqual(material_look("Inconnu", {"material_color": "pas une couleur"})["material_rgb"],
                         PREVIEW_MATERIALS["light"]["material_rgb"])
        controller, combo = self.make()
        controller._dialogs = dialogs = FakeDialogs(text="Liège 5mm")
        controller.new_material()
        self.assertEqual(dialogs.kinds(), ["ask_material"])
        cork = controller.materials["Liège 5mm"]
        self.assertEqual((cork["material_color"], cork["burn_color"]), ("#e1e1e1", "#191919"))   # light background
        self.assertEqual(controller.current_image_preset(), "")
        cork_look = {"material_color": "#c8a070", "burn_color": "#503723"}
        controller.model.store("Liège 5mm", {**cork, **cork_look})
        self.assertEqual(controller.current_look(), {"material_rgb": (200, 160, 112), "burn_rgb": (80, 55, 35)})
        self.current["sp_e"] = 77                        # a layer changes: the colours stay
        self.assertTrue(controller.store_current_settings())
        self.assertEqual(controller.materials["Liège 5mm"]["burn_color"], "#503723")
        with tempfile.TemporaryDirectory() as folder:
            dialogs.path = os.path.join(folder, "m.json")
            controller.export_materials()
            with open(dialogs.path, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["Liège 5mm"]["material_color"], "#c8a070")
            controller.model.remove("Liège 5mm")
            controller.import_materials()
        self.assertEqual(controller.materials["Liège 5mm"]["burn_color"], "#503723")

    def test_colors_of_any_profile_are_edited_and_reset(self):
        """« Couleurs… » : un profil fourni prend les couleurs choisies (gardées dans le profil, préréglage d'image
        inchangé) ; « Rétablir » retire les clés de couleur ; un profil de l'utilisateur revient au fond clair."""
        from job_fakes import FakeDialogs
        from laser_studio.controllers.materials import LOOK_KEYS, image_preset
        controller, combo = self.make()
        controller.set_materials({"Acrylique 3mm": {"sp_e": 3}, "Mon bois": {"material_color": "#c8a070",
                                                                             "burn_color": "#503723"}})
        controller.choose("Acrylique 3mm")
        controller._dialogs = dialogs = FakeDialogs()
        dialogs.colors = ("#ffffff", "#202020")                       # white acrylic
        controller.edit_colors()
        acrylic = controller.materials["Acrylique 3mm"]
        self.assertEqual((acrylic["material_color"], acrylic["burn_color"], acrylic["sp_e"]), ("#ffffff", "#202020", 3))
        self.assertEqual(controller.current_look(), {"material_rgb": (255, 255, 255), "burn_rgb": (32, 32, 32)})
        self.assertEqual(controller.current_image_preset(), "acrylic_black")    # the colours: the preview only
        self.assertEqual(dialogs.calls[-1][2], ("#19191c", "#f5f5f5"))            # Reset: the black acrylic
        dialogs.colors = None                                         # cancelled: nothing changes
        controller.edit_colors()
        self.assertEqual(controller.materials["Acrylique 3mm"]["material_color"], "#ffffff")
        dialogs.colors = "reset"
        controller.edit_colors()
        self.assertFalse(set(LOOK_KEYS) & set(controller.materials["Acrylique 3mm"]))
        self.assertEqual(controller.current_look()["burn_rgb"], (245, 245, 245))
        controller.choose("Mon bois")
        controller.edit_colors()
        self.assertFalse(set(LOOK_KEYS) & set(controller.materials["Mon bois"]))
        self.assertEqual(controller.current_look()["material_rgb"], (225, 225, 225))   # light background
        self.assertEqual(image_preset("Mon bois", {"material_color": "#19191c"}), "")   # own profile: neutral

    def test_replacing_the_list(self):
        controller, combo = self.make()
        controller.set_materials({"A": {}, "B": {}}, block_signals=True)
        self.assertEqual(
            [combo.itemText(i) for i in range(combo.count())], ["A", "B"]
        )


if __name__ == "__main__":
    unittest.main()
