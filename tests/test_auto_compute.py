"""Calcul automatique du G-Code (controllers/auto_compute.py, JobController.generate(auto=True)) : quand il part,
quand il ne part pas, l'annulation, et les protections : rien ne part au graveur sans l'utilisateur, ni un G-Code
périmé ou en cours de calcul."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.join(REPO, "tests"))

from laser_common.cancel import Cancelled, cancellable, checked, checkpoint          # noqa: E402
from laser_studio.gcode import compute_time                                          # noqa: E402
from laser_studio.gcode.raster_objects import RasterItem                             # noqa: E402
from laser_studio.models import auto_state as au                                     # noqa: E402
from laser_studio.models import launch_step as ls                                    # noqa: E402
from laser_studio.models import machine_state as ms                                  # noqa: E402

try:
    from PyQt6.QtCore import QObject, pyqtSignal
    from PyQt6.QtWidgets import QApplication
    from job_fakes import FakeDialogs, make_drawn_job, make_job, start_memory_preferences
    from laser_studio.controllers import job as job_module
    from laser_studio.controllers.auto_compute import AutoComputeController
    from laser_studio.models.vector_objects import ShapeObject
    from test_engraver_controller import make_engraver
except ImportError:  # PyQt6 manquant
    QApplication = None


class CancelTests(unittest.TestCase):
    def test_checkpoint_only_stops_the_calculation_that_asked_for_it(self):
        checkpoint()                                                      # hors d'un calcul : sans effet
        seen = []
        with self.assertRaises(Cancelled), cancellable(lambda: len(seen) >= 4):
            seen.extend(checked(iter([1, 2]), every=2))
            for item in checked(range(100), every=2):
                seen.append(item)
        self.assertEqual(seen, [1, 2, 0, 1])
        checkpoint()


class ComputeTimeTests(unittest.TestCase):
    def test_a_photo_is_long_and_a_plain_image_is_not(self):
        params = mock.Mock(lines_mm=10.0, algo="Floyd-Steinberg")
        alpha = np.full((300, 400), 255, np.uint8)
        place = {"w_mm": 400.0, "h_mm": 300.0}
        gray = RasterItem(np.full((300, 400), 128, np.uint8), alpha, **place)      # 12 Mpx de demi-teintes
        black = RasterItem(np.zeros((300, 400), np.uint8), alpha, **place)
        self.assertGreater(compute_time.compute_seconds({}, [gray], params), 60)
        self.assertLess(compute_time.compute_seconds({}, [black], params), 1)

    def test_this_pc_is_compared_to_the_one_of_the_measures(self):
        self.assertGreater(compute_time.pc_slowness(), 0)


if QApplication is not None:
    class FakeWorker(QObject):
        """Thread de calcul dont le test décide de la fin."""
        finished = pyqtSignal(object, int, float, float)
        progress = pyqtSignal(int)
        error = pyqtSignal(str)
        made = []

        def __init__(self, *_args, **_kwargs):
            super().__init__()
            self.interrupted = False
            FakeWorker.made.append(self)

        def start(self):
            pass

        def requestInterruption(self):
            self.interrupted = True

        def isFinished(self):
            return True

        def isRunning(self):
            return False

        def done(self, text="G1 X1 S100"):
            self.finished.emit(text, 1, 10.0, 60.0)


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class AutoTests(unittest.TestCase):
    """Le contrôleur et le job, avec un thread de calcul simulé ; la console reçoit ce que le job publie."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self, drawn=True):
        FakeWorker.made = []
        patcher = mock.patch.object(job_module, "AdvancedGCodeWorker", FakeWorker)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.job, self.dialogs = make_drawn_job() if drawn else make_job()
        self.console, self.visible, self.burning, self.resuming = "", True, False, False
        self.job.generated.connect(lambda text, *_rest: setattr(self, "console", text))
        self.job.imported.connect(lambda text, _path: setattr(self, "console", text))
        self.auto = AutoComputeController(
            self.job, current_gcode=lambda: self.console, visible=lambda: self.visible,
            burning=lambda: self.burning, resuming=lambda: self.resuming)
        self.layer = self.job.layers.layers[0].id
        return self.job

    def open_page(self):
        self.auto.wake()
        self.elapse()

    def elapse(self):
        """Le délai du calcul automatique est passé."""
        if self.auto._timer.isActive():
            self.auto._timer.stop()
            self.auto._run()

    def change(self, power):
        self.job.layers.update(self.layer, power=power)

    @property
    def workers(self):
        return FakeWorker.made

    def test_it_starts_on_the_page_then_after_a_change_and_not_without_one(self):
        self.make()
        self.visible = False
        self.open_page()
        self.assertEqual(self.workers, [])                                # page pas affichée
        self.visible = True
        self.open_page()
        self.assertEqual((len(self.workers), self.auto.state), (1, au.COMPUTING))
        self.workers[0].done()
        self.assertEqual((self.console, self.auto.state), ("G1 X1 S100", au.NONE))
        self.open_page()
        self.assertEqual(len(self.workers), 1)                            # rien n'a changé : pas de calcul
        self.change(12)
        self.assertEqual(len(self.workers), 1)                            # attend la fin du réglage
        self.elapse()
        self.assertEqual(len(self.workers), 2)
        self.assertEqual(self.dialogs.calls, [])

    def test_a_change_undone_does_not_calculate_again(self):
        job = self.make()
        before = job.layers.layers[0].power
        self.open_page()
        self.workers[0].done()
        self.change(before + 1)
        self.change(before)
        self.assertTrue(job.is_stale(self.console))
        self.elapse()
        self.assertEqual((len(self.workers), job.is_stale(self.console)), (1, False))

    def test_a_change_during_the_calculation_never_gives_an_up_to_date_gcode(self):
        job = self.make()
        self.open_page()
        self.change(12)                                                   # même pendant le tout premier calcul
        self.assertTrue(self.workers[0].interrupted)
        self.workers[0].blockSignals(False)                               # résultat déjà parti du thread
        self.workers[0].done("G1 X9 S100")
        self.assertEqual((self.console, job.running), ("", ""))
        self.elapse()
        self.workers[1].done()
        self.assertEqual((self.console, job.is_stale(self.console)), ("G1 X1 S100", False))

    def test_cancel_keeps_the_previous_gcode_and_does_not_start_again_alone(self):
        job = self.make()
        self.open_page()
        self.workers[0].done()
        self.change(12)
        self.elapse()
        self.auto.cancel()
        self.assertTrue(self.workers[1].interrupted)
        self.assertEqual((self.console, self.auto.state), ("G1 X1 S100", au.CANCELLED))
        self.assertTrue(job.is_stale(self.console))                        # et il ne peut pas partir
        self.open_page()
        self.assertEqual(len(self.workers), 2)
        self.change(13)
        self.elapse()
        self.assertEqual(len(self.workers), 3)

    def test_imported_or_hand_edited_gcode_is_never_replaced(self):
        job = self.make()
        job.imported.emit("G1 X5 S1", "fichier.gcode")
        self.change(12)
        self.elapse()
        self.open_page()
        self.assertEqual((self.workers, self.console), ([], "G1 X5 S1"))
        self.console = ""
        self.open_page()
        self.workers[0].done()
        self.change(13)
        self.elapse()
        self.console = "G1 X1 S55"                                         # retouché pendant le calcul
        self.auto.console_edited()
        self.assertEqual((job.running, self.workers[1].interrupted), ("", True))
        self.open_page()
        self.assertEqual(len(self.workers), 2)

    def test_a_relief_is_not_replaced_by_the_drawing_and_goes_stale_if_a_setting_changes_meanwhile(self):
        job = self.make()
        job.relief_worker = FakeWorker()
        job._start(job.relief_worker, "relief")
        self.change(12)
        job.relief_worker.done("G1 X7 S1")
        self.assertTrue(job.is_stale(self.console))
        self.elapse()
        self.open_page()
        self.assertEqual((len(self.workers), self.console), (1, "G1 X7 S1"))

    def test_not_during_an_engraving_nor_with_a_job_to_resume(self):
        self.make()
        self.burning = True
        self.open_page()
        self.assertEqual((self.workers, self.auto.state), ([], au.BURNING))
        self.burning, self.resuming = False, True
        self.open_page()
        self.assertEqual(self.workers, [])
        self.resuming = False
        self.open_page()                                                  # fin de la gravure
        self.assertEqual(len(self.workers), 1)

    def test_too_long_waits_for_a_click(self):
        job = self.make()
        with mock.patch.object(job_module, "compute_seconds", return_value=40.0), \
                mock.patch.object(job_module, "pc_slowness", return_value=2.0):
            self.open_page()
            self.assertEqual((self.workers, self.auto.state, job.too_long_s), ([], au.LONG, 80.0))
            self.assertTrue(job.generate())                               # « Calculer l'aperçu »
            self.assertEqual(self.auto.state, au.COMPUTING)

    def test_the_estimate_learns_from_the_real_durations(self):
        job = self.make()
        with mock.patch.object(job_module, "compute_seconds", return_value=2.0), \
                mock.patch.object(job_module, "pc_slowness", return_value=1.0):
            self.open_page()
            job._started_at -= 30                                          # il dure, et l'utilisateur l'annule
            self.auto.cancel()
            self.change(12)
            self.elapse()
            self.assertEqual((len(self.workers), self.auto.state), (1, au.LONG))

    def test_empty_drawing(self):
        self.make(drawn=False)
        self.open_page()
        self.assertEqual((self.workers, self.auto.state, self.job.problem, self.dialogs.calls),
                         ([], au.EMPTY, ("", ""), []))
        square = ShapeObject("Rectangle", 10, 10)
        square.layer_id = self.layer
        self.job.document.add(square)
        self.elapse()
        self.assertEqual(len(self.workers), 1)

    def test_questions_wait_in_the_block_and_an_answer_is_kept(self):
        job = self.make()
        job.layers.update(self.layer, speed=int(job.machine.max_speed) + 100)
        self.open_page()
        self.assertEqual((self.workers, self.auto.state, self.dialogs.calls), ([], au.QUESTION, []))
        self.assertIn(job.layers.layers[0].name, job.problem[0])
        self.assertTrue(job.generate())                                   # demandé : la question est posée
        self.assertEqual(self.dialogs.kinds(), ["ask_yes_no"])
        self.workers[0].done()
        self.change(12)
        self.elapse()                                                     # même vitesse : déjà accepté
        self.assertEqual((len(self.workers), self.dialogs.kinds()), (2, ["ask_yes_no"]))

    def test_duplicates_wait_in_the_block(self):
        job = self.make()
        twin = ShapeObject("Rectangle", 10, 10)
        twin.layer_id = self.layer
        job.document.add(twin)
        self.elapse()
        self.assertEqual((self.workers, self.auto.state, self.dialogs.calls), ([], au.QUESTION, []))
        self.assertTrue(job.problem[0])

    def test_a_failure_opens_no_window_and_is_not_retried(self):
        job = self.make()
        failures = []
        job.failed.connect(failures.append)
        self.open_page()
        self.workers[0].error.emit("division by zero\n\nTraceback…")
        self.assertEqual((failures, self.dialogs.calls), ([], []))
        self.assertIn("division by zero", job.problem[0])
        self.open_page()
        self.assertEqual(len(self.workers), 1)
        with mock.patch.object(job_module, "extract_vector_layer_data", side_effect=ValueError("oups")):
            self.change(12)
            self.elapse()
        self.assertEqual(self.dialogs.calls, [])
        self.assertIn("oups", job.problem[0])

    def test_f5_during_an_automatic_calculation_makes_it_a_requested_one(self):
        job = self.make()
        started = []
        job.started.connect(lambda: started.append(job.automatic))
        self.open_page()
        self.assertTrue(job.generate())
        self.assertEqual((len(self.workers), started), (1, [True, False]))

    def test_real_thread_stops_quickly(self):
        job, _dialogs = make_drawn_job()
        job.layers.update(job.layers.layers[0].id, mode=job_module.MODE_FILL, line_interval=0.02)
        job.placement.update(offset_x=50)
        square = ShapeObject("Rectangle", 190, 190)
        square.layer_id = job.layers.layers[0].id
        job.holder["objects"].append(square)
        with mock.patch("laser_studio.gcode.vector._scanline_fill_union",
                        side_effect=lambda _groups, _y: time.sleep(0.002) or []):           # 19 s sans annulation
            self.assertTrue(job.generate())
            worker = job.worker
            time.sleep(0.05)
            job.cancel()
            self.assertTrue(worker.wait(5000))
        job.shutdown()
        self.app.processEvents()                                          # avancement déjà émis : livré, sans suite


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class NothingLeavesTests(unittest.TestCase):
    """Aucun chemin n'envoie un G-Code périmé ou pendant un calcul."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def refused(self, connection, dialogs):
        self.assertEqual(dialogs.kinds(), ["warning"])
        connection.start_stream.assert_not_called()

    def test_send_queue_and_compagnon_refuse_a_stale_gcode(self):
        for path in ("send_job", "confirm_safe_gcode"):
            with self.subTest(path=path):
                engraver, connection, dialogs, _events = make_engraver(gcode_stale=lambda text: True)
                self.assertFalse(getattr(engraver, path)("G1 X1 S100"))
                self.refused(connection, dialogs)

    def test_everything_is_refused_during_a_calculation(self):
        for path, args in (("send_job", ()), ("confirm_safe_gcode", ("G1 X1",)), ("resume_job", ()),
                           ("allowed", (ms.SEND_JOB,))):                  # allowed : la file d'attente
            with self.subTest(path=path):
                engraver, connection, dialogs, _events = make_engraver(computing=lambda: True)
                engraver.resume_point = ("G1 X1 S1\nG1 X2 S1\nG1 X3 S1\n", 1, None)
                self.assertFalse(getattr(engraver, path)(*args))
                self.refused(connection, dialogs)

    def test_resuming_after_a_pause_stays_possible_during_a_calculation(self):
        engraver, connection, _dialogs, _events = make_engraver(state=ms.STREAMING, computing=lambda: True)
        engraver.resume()
        connection.resume.assert_called_once()

    def test_repeat_refuses_a_gcode_replaced_since_and_keeps_the_console(self):
        job, _dialogs = make_drawn_job()
        job._set_job_gcode("G1 X1 S100")                                  # envoyé, puis le dessin change
        job.mark_stale()
        job._set_job_gcode("G1 X2 S100")
        self.assertTrue(job.is_stale("G1 X1 S100"))
        self.assertFalse(job.is_stale("G1 X2 S100"))
        engraver, connection, dialogs, events = make_engraver(gcode_stale=job.is_stale)
        connection.last_sent_gcode = "G1 X1 S100"
        engraver.repeat_last_job()
        self.refused(connection, dialogs)
        self.assertEqual(events, [])
        job.mark_stale()
        job._set_job_gcode("G1 X1 S100")                                  # changement annulé : de nouveau bon
        self.assertFalse(job.is_stale("G1 X1 S100"))


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class LaunchBoxAutoTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        from laser_studio.ui.tabs.preview_2d.launch_box import LaunchBox
        box = LaunchBox()
        self.addCleanup(box.deleteLater)
        return box

    def end_guards(self, box):
        for guard, end in ((box._guard, box._end_guard), (box._auto_guard, box._end_auto_guard)):
            guard.stop()
            end()

    def test_button_and_sentence_of_each_state(self):
        from laser_studio.i18n import tr
        box = self.make()
        box.set_step(ls.CONNECT)
        for state, note, button in ((au.COMPUTING, True, "launch.auto.cancel"), (au.LONG, True, "launch.compute"),
                                    (au.CANCELLED, True, "launch.compute"), (au.QUESTION, False, "launch.compute"),
                                    (au.BURNING, True, None), (au.EMPTY, True, None), (au.NONE, False, None)):
            box.set_auto(state, 24.0)
            self.end_guards(box)
            with self.subTest(state=state):
                self.assertEqual(box.auto_note.isHidden(), not note)
                self.assertNotIn("launch.auto", box.auto_note.text())
                self.assertEqual(box.auto_button.isHidden(), button is None)
                if button:
                    self.assertEqual(box.auto_button.text(), tr(button))
        box.set_step(ls.COMPUTE)                                          # le gros bouton le propose déjà
        box.set_auto(au.LONG, 24.0)
        self.assertTrue(box.auto_button.isHidden())
        self.assertIn("24", box.auto_note.text())

    def test_a_short_calculation_does_not_make_the_block_blink(self):
        box = self.make()
        box.set_step(ls.CONNECT)
        box.set_auto(au.COMPUTING)
        self.assertTrue(box.auto_note.isHidden() and box.auto_button.isHidden())

    def test_every_button_that_changes_role_waits_except_pause(self):
        box = self.make()
        clicks = []
        box.run_requested.connect(lambda: clicks.append(box.step))
        box.skip_requested.connect(lambda: clicks.append("skip"))
        box.cancel_requested.connect(lambda: clicks.append("cancel"))
        box.compute_requested.connect(lambda: clicks.append("compute"))
        box.set_step(ls.COMPUTE)
        for step in (ls.COMPUTING, ls.FRAME, ls.LAUNCH, ls.RECOMPUTE, ls.RESUME):
            box.set_step(step)
            box.button.click()
            box.skip_button.click()
        box.set_auto(au.COMPUTING)
        self.end_guards(box)
        box.auto_button.click()
        box.set_auto(au.CANCELLED)
        box.auto_button.click()                                           # double clic sur « Annuler »
        self.assertEqual(clicks, ["cancel"])
        box.set_step(ls.PAUSE)
        box.button.click()
        self.assertEqual(clicks, ["cancel", ls.PAUSE])


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class WindowTests(unittest.TestCase):
    """Dans la vraie fenêtre, graveur simulé connecté."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp()
        with mock.patch.dict(os.environ, {"XDG_CONFIG_HOME": cls.tmp, "XDG_DATA_HOME": cls.tmp}):
            from laser_studio.ui.app import main_window
            cls.app = QApplication.instance() or QApplication([])
            start_memory_preferences(cls)
            cls.win = main_window.FullLaserStudio()

    def wait(self, condition, seconds=30):
        end = time.monotonic() + seconds
        while not condition() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition())

    def test_the_page_calculates_alone_and_sends_nothing_to_the_engraver(self):
        from laser_common.grbl.simulator import SIMULATED_PORT
        win = self.win
        dialogs = win.engraver.dialogs = win.job.dialogs = FakeDialogs(answer=True)
        self.addCleanup(win.connection.disconnect)
        with mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "20"}):
            win.engraver.refresh_ports()
            ports = win.machine_panel.connection_panel.ports_combo
            ports.setCurrentIndex(next(i for i in range(ports.count()) if SIMULATED_PORT in ports.itemText(i)))
            win.engraver.toggle_connection()
        self.wait(lambda: win.connection.state == ms.READY and win.engraver.homing_supported is not None)
        win.show()
        self.addCleanup(win.hide)
        win.tabs.show(win.tab_vector_editor)
        dialogs.calls.clear()
        with mock.patch.object(win.connection, "start_stream") as stream, \
                mock.patch.object(win.connection, "run_commands") as commands, \
                mock.patch.object(win.connection, "send_command") as command, \
                mock.patch.object(win.connection, "jog") as jog:
            win.vector_document.add(ShapeObject("Rectangle", 40, 30, x_mm=20, y_mm=20,
                                                layer_id=win.layer_manager.layers[0].id))
            win.tabs.show(win.tab_vector_2d)
            self.wait(lambda: "G1" in win.tab_console_gcode.gcode())
            win.tabs.show(win.tab_vector_editor)                           # revenu à l'éditeur avant la fin
            win.placement.update(offset_x=5)
            win.job.generate(auto=True)
            self.wait(lambda: not win.job.running)
            self.assertIs(win.main_tabs_view.currentWidget(), win.tab_vector_editor)      # on n'est pas déplacé
            for sent in (stream, commands, command, jog):
                sent.assert_not_called()
        self.assertEqual(dialogs.calls, [])
        self.assertFalse(win.job.is_stale(win.tab_console_gcode.gcode()))


if __name__ == "__main__":
    unittest.main()
