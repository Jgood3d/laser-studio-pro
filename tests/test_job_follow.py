"""Gravures en parallèle (controllers/job_follow.py) : deux graveuses d'un même Compagnon (vrai Compagnon lancé en
HTTPS dans le processus, graveurs simulés), chacune suivie dans son onglet jusqu'à la fin ; machine occupée tant
que l'onglet est ouvert ; fermeture d'un onglet pendant la gravure (confirmation, la gravure continue) ; onglet de
suivi et onglets retirables du centre."""
import logging
import os
import tempfile
import threading
import time
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from PyQt6.QtWidgets import QTabWidget, QWidget
    from werkzeug.serving import make_server
    from job_fakes import FakeDialogs
    from laser_compagnon import tls
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.cameras import CameraManager
    from laser_compagnon.config import load_config
    from laser_compagnon.machines import MachineRegistry
    from laser_studio.compagnon import known
    from laser_studio.compagnon.client import CompagnonClient
    from laser_studio.controllers import job_follow as jf
    from laser_common.grbl.simulator import SIMULATED_PORT
    from laser_studio.controllers.compagnon import CompagnonController
    from laser_studio.controllers.machine_connection import MachineConnection
    from laser_studio.core.preferences import MemoryStore, Preferences
    from laser_studio.ui.app.tabs import MainTabs
    from laser_studio.ui.tabs.job_follow import JobFollowTab
    from laser_studio.ui.app.follow_tabs import RESUMABLE_COMPAGNON, RESUMABLE_USB
except ImportError:  # PyQt6 or Compagnon dependencies missing
    create_app = None

SIM_PORTS = [{"id": f"sim{i}", "device": "SIMULATION", "description": "Graveur simulé", "usb": False}
             for i in (1, 2)]
LONG = "G21\nG90\nM4 S300\n" + "".join(f"G1 X{100 * (i % 2)} Y{i} F600\n" for i in range(40)) + "M5\n"


def wait(app, condition, timeout=20.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        app.processEvents()
        if condition():
            return True
        time.sleep(0.02)
    return False


@unittest.skipIf(create_app is None, "environnement : PyQt6 ou dépendances du Compagnon absentes")
class ParallelJobsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        logging.getLogger("werkzeug").setLevel(logging.CRITICAL)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50"})
        cls.env.start()
        cert, key = tls.default_paths(os.path.join(cls.tmp.name, "tls"))
        tls.ensure_certificate(cert, key)
        config = load_config(None)
        config.update(name="Atelier", data_dir=os.path.join(cls.tmp.name, "data"))
        registry = MachineRegistry(config["data_dir"], list_ports=lambda: SIM_PORTS)
        registry.add("sim1", "Phecda")
        registry.add("sim2", "Atomstack")
        # No camera: the test Compagnon must never open the machine's webcams.
        cls.server_app = create_app(config, cert_sha256=tls.fingerprint(cert), registry=registry,
                                    camera_manager=CameraManager(config["data_dir"], list_devices=list))
        cls.server = make_server("127.0.0.1", 0, cls.server_app, threaded=True,
                                 ssl_context=tls.server_context(cert, key))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        port = cls.server.server_port
        code, _ = cls.server_app.extensions["compagnon_auth"].new_pairing_code("admin")
        client = CompagnonClient("127.0.0.1", port, tls.fingerprint(cert))
        client.pair(code, "tests")
        cls.prefs = Preferences(MemoryStore())
        known.remember(cls.prefs, {"id": client.discover()["id"], "name": "Atelier", "host": "127.0.0.1",
                                   "port": port, "fingerprint": client.fingerprint, "token": client.token})
        cls.client = client

    @classmethod
    def tearDownClass(cls):
        shutdown(cls.server_app)
        cls.server.shutdown()
        cls.env.stop()
        cls.tmp.cleanup()

    def setUp(self):
        self.compagnon = CompagnonController(self.prefs, dialogs=None)
        refreshed = []
        self.compagnon.machines_changed.connect(lambda: refreshed.append(True))
        self.compagnon.refresh_machines()
        self.assertTrue(wait(self.app, lambda: refreshed))
        self.ports = sorted(label.split(" - ")[0] for label in self.compagnon.remote_ports())
        self.dialogs = FakeDialogs()
        self.follows = jf.JobFollowController(self.compagnon.remote_for, self.dialogs)
        self.addCleanup(self.follows.shutdown)
        for machine in ("sim1", "sim2"):                     # connected, as through the Engraver panel
            self.client.connect_machine(machine)

    def hurry(self):
        """La fin des gravures n'a plus rien à tester : graveuses simulées du Compagnon à toute vitesse (elles
        reprennent LASER_STUDIO_SIMULATION à la connexion suivante)."""
        for machine in self.server_app.extensions["compagnon_machines"].all():
            board = getattr(machine.usb, "ser", None)
            if board is not None and hasattr(board, "speed"):
                board.speed = 5000

    def tearDown(self):
        self.hurry()                                       # engraving left running: we do not wait for its end
        for machine in ("sim1", "sim2"):
            wait(self.app, lambda machine=machine: not self.client.machine(machine).get("job"))
            self.client.disconnect_machine(machine)

    def test_two_engravers_in_parallel(self):
        opened, progress = [], {}
        self.follows.opened.connect(opened.append)
        first = self.follows.launch(self.ports[0], LONG)
        second = self.follows.launch(self.ports[1], LONG)
        for follow in (first, second):
            follow.progress.connect(lambda acked, total, port=follow.port: progress.setdefault(port, []).append(
                (acked, total)))
        self.assertEqual(opened, [first, second])
        self.assertEqual(self.follows.busy_ports(), set(self.ports))
        self.assertTrue(wait(self.app, lambda: first.state == second.state == jf.RUNNING))
        self.assertTrue(self.follows.any_active())
        self.hurry()
        self.assertTrue(wait(self.app, lambda: first.state == second.state == jf.FINISHED, timeout=30))
        self.assertFalse(self.follows.any_active())
        total = len(first.gcode_text.splitlines())
        self.assertEqual({p[-1] for p in progress.values()}, {(total, total)})
        self.assertEqual(first.label, "Compagnon Atelier / Phecda")
        self.assertTrue(self.follows.close(first))                # finished: no question
        self.assertEqual(self.dialogs.kinds(), [])
        self.assertEqual(self.follows.busy_ports(), {self.ports[1]})

    def test_closing_a_running_tab_asks_and_leaves_the_job_running(self):
        follow = self.follows.launch(self.ports[0], LONG)
        self.assertTrue(wait(self.app, lambda: follow.state == jf.RUNNING))
        self.dialogs.answer = False
        self.assertFalse(self.follows.close(follow))
        self.assertEqual(self.dialogs.kinds(), ["confirm"])
        self.dialogs.answer = True
        self.assertTrue(self.follows.close(follow))
        self.assertEqual(self.follows.busy_ports(), set())
        self.assertTrue(self.client.machine("sim1")["job"])         # continues on the Compagnon

    def test_pause_resume_and_emergency_stop_of_every_job(self):
        follow = self.follows.launch(self.ports[0], LONG)
        other = self.follows.launch(self.ports[1], LONG)
        self.assertTrue(wait(self.app, lambda: follow.state == other.state == jf.RUNNING))
        follow.pause()
        self.assertTrue(wait(self.app, lambda: follow.state == jf.PAUSED))
        follow.resume()
        self.assertTrue(wait(self.app, lambda: follow.state == jf.RUNNING))
        # Header Pause button: all engravings paused through the Compagnon's API, then all resumed.
        self.follows.pause_all()
        self.assertTrue(wait(self.app, lambda: follow.state == other.state == jf.PAUSED))
        self.follows.resume_all()
        self.assertTrue(wait(self.app, lambda: follow.state == other.state == jf.RUNNING))
        self.follows.emergency_stop_all()
        self.assertTrue(wait(self.app, lambda: follow.state == other.state == jf.INTERRUPTED))

    def test_a_queue_waits_for_the_material_on_a_compagnon(self):
        """Plateaux d'un grand dessin : la file attend après chaque job que la matière soit changée ; arrêtée à ce
        moment, rien n'est envoyé à la machine."""
        short = LONG[:LONG.index("G1 X0 Y10")] + "M5\n"
        queue = [(f"Plateau {i}", short, short, True) for i in (1, 2, 3)]
        follow = self.follows.launch(self.ports[0], short, short, queue=queue)
        self.assertTrue(wait(self.app, lambda: follow.state == jf.WAITING, timeout=30))
        self.assertEqual((follow.index, follow.active, follow.job_id), (1, True, None))
        self.assertFalse(wait(self.app, lambda: follow.state != jf.WAITING, timeout=1))
        self.follows.resume_all()
        self.assertEqual(follow.state, jf.WAITING)
        follow.continue_queue()
        self.assertTrue(wait(self.app, lambda: follow.state == jf.WAITING and follow.index == 2, timeout=30))
        follow.cancel()
        self.assertEqual(follow.state, jf.CANCELLED)
        follow.continue_queue()                                        # too late: nothing starts
        self.assertEqual(follow.state, jf.CANCELLED)
        self.assertTrue(self.follows.close(follow))

    def test_a_whole_queue_in_one_follow(self):
        """File d'attente sur une machine du Compagnon : un seul suivi, les jobs l'un après l'autre jusqu'au
        dernier ; la machine reste occupée jusqu'à la fin."""
        short = LONG[:LONG.index("G1 X0 Y10")] + "M5\n"
        queue = [(f"Job {i}", short, short) for i in (1, 2, 3)]
        opened, changed = [], []
        self.follows.opened.connect(opened.append)
        follow = self.follows.launch(self.ports[0], short, short, queue=queue)
        follow.job_changed.connect(lambda: changed.append(follow.index))
        self.assertEqual(opened, [follow])
        self.hurry()                    # jobs finished before the reply of the Compagnon that starts them
        self.assertTrue(wait(self.app, lambda: follow.state == jf.FINISHED, timeout=40))
        self.assertEqual((changed, len(self.follows.follows)), ([1, 2], 1))
        self.assertEqual(follow.acked, follow.total)
        self.assertEqual(self.follows.busy_ports(), {self.ports[0]})         # until the tab is closed

    def test_a_job_ended_before_the_start_reply_is_shown_ended(self):
        """Job très court, fini avant la réponse du Compagnon qui le lance (job.finished ignoré) ou entre deux
        relevés du flux d'événements : le suivi le voit fini."""
        self.hurry()
        follow = self.follows.launch(self.ports[0], LONG[:LONG.index("G1 X0 Y10")] + "M5\n")
        self.assertTrue(wait(self.app, lambda: follow.state == jf.FINISHED, timeout=20))
        self.assertEqual(follow.acked, follow.total)

    def start_on_the_compagnon(self, machine):
        """Gravure lancée sans ce Laser Studio (avant son ouverture, ou par un autre poste) ; son résumé."""
        record = self.client.upload(LONG.encode("utf-8"), name="atelier.gcode")
        return self.client.start_job(machine, record["id"])

    def test_running_jobs_reopen_their_tabs(self):
        """Au démarrage : une gravure en cours sur chaque machine, un onglet chacune, avec son G-Code téléchargé ;
        machines occupées ; pas de second onglet si on relit les machines."""
        for machine in ("sim1", "sim2"):
            self.start_on_the_compagnon(machine)
        refreshed = []
        self.compagnon.machines_changed.connect(lambda: refreshed.append(True))
        self.compagnon.refresh_machines()
        self.assertTrue(wait(self.app, lambda: refreshed))
        self.assertEqual(sorted(port for port, _job in self.compagnon.running_jobs()), self.ports)
        opened = []
        self.follows.opened.connect(opened.append)
        self.follows.follow_running_jobs(self.compagnon.running_jobs())
        self.follows.follow_running_jobs(self.compagnon.running_jobs())       # download in progress: nothing
        self.assertTrue(wait(self.app, lambda: len(opened) == 2))
        self.follows.follow_running_jobs(self.compagnon.running_jobs())       # tabs open: nothing
        self.assertEqual(len(self.follows.follows), 2)
        self.assertEqual(self.follows.busy_ports(), set(self.ports))
        for follow in opened:
            self.assertEqual(follow.gcode_text, LONG)
        self.hurry()
        self.assertTrue(wait(self.app, lambda: all(f.state == jf.FINISHED for f in opened), timeout=30))
        self.assertEqual({f.acked for f in opened}, {opened[0].total})

    def test_a_job_ended_before_its_tab_opened_is_shown_ended(self):
        """Finie entre la lecture des machines et l'ouverture de l'onglet (pas de job.finished reçu) : l'état de
        la machine le dit, la fiche d'historique est relue."""
        job = self.start_on_the_compagnon("sim1")
        self.hurry()
        self.assertTrue(wait(self.app, lambda: not self.client.machine("sim1").get("job"), timeout=30))
        self.follows.follow_running(self.ports[0], job, LONG)
        self.assertTrue(wait(self.app, lambda: self.follows.follows[0].state == jf.FINISHED))


@unittest.skipIf(create_app is None, "environnement : PyQt6 ou dépendances du Compagnon absentes")
class UsbFollowTests(unittest.TestCase):
    """Graveur USB (simulé) : le port ouvert passe du panneau à l'onglet de suivi, qui envoie la gravure."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "500"})
        env.start()
        self.addCleanup(env.stop)
        self.panel = MachineConnection()
        self.assertTrue(self.panel.connect(SIMULATED_PORT))
        self.addCleanup(self.panel.disconnect)
        self.dialogs = FakeDialogs()
        self.recorder = mock.Mock()
        self.follows = jf.JobFollowController(lambda port: None, self.dialogs,
                                              recorder_factory=lambda connection: self.recorder)
        self.addCleanup(self.follows.shutdown)

    def test_open_port_is_handed_over_and_the_job_followed_to_the_end(self):
        usb = self.panel.usb
        panel_states = []
        self.panel.connection_changed.connect(panel_states.append)
        taken = self.panel.hand_over()
        self.assertIs(taken.usb, usb)                                  # same link: port not reopened
        self.assertTrue(taken.is_connected())
        self.assertFalse(self.panel.is_connected())                    # the panel can prepare what comes next
        self.assertEqual(panel_states, [False])
        follow = self.follows.launch_local(taken, SIMULATED_PORT, "Graveur simulé", LONG)
        self.assertEqual(self.follows.busy_ports(), {SIMULATED_PORT})
        self.assertTrue(self.follows.local_active())
        self.assertFalse(self.follows.close(follow))                   # USB in progress: never closed
        self.assertEqual(self.dialogs.kinds(), ["warning"])
        self.assertTrue(wait(self.app, lambda: follow.state == jf.FINISHED, timeout=30))
        self.assertEqual(follow.acked, follow.total)
        self.recorder.job_started.assert_called_once_with(LONG, resumed_from_line=None)
        self.recorder.job_ended.assert_called_once_with(True)
        self.assertFalse(self.follows.local_active())
        self.assertTrue(self.follows.close(follow))
        self.assertFalse(taken.is_connected())                         # port released
        self.assertEqual(self.follows.busy_ports(), set())

    def test_queue_in_one_follow_stops_at_the_first_failure(self):
        """File d'attente USB : un seul suivi enchaîne les jobs ; un arrêt pendant le 2e arrête la file (le 3e ne
        part pas). Sans échec, elle va jusqu'au bout."""
        queue = [(f"Job {i}", LONG, LONG) for i in (1, 2, 3)]
        follow = self.follows.launch_local(self.panel.hand_over(), SIMULATED_PORT, "Graveur simulé", LONG,
                                           queue=queue)
        self.assertTrue(wait(self.app, lambda: follow.index == 1 and follow.acked > 3, timeout=30))
        self.assertEqual(follow.state, jf.RUNNING)                     # still the same engraving, next job
        self.follows.emergency_stop_all()
        self.assertTrue(wait(self.app, lambda: not follow.active))
        self.assertIn(follow.state, (jf.CANCELLED, jf.INTERRUPTED))
        self.assertEqual(follow.index, 1)
        self.assertEqual(self.recorder.job_started.call_count, 2)     # the 3rd job never started
        self.assertEqual([c.args for c in self.recorder.job_ended.call_args_list], [(True,), (False,)])
        follow.close()

    def test_queue_in_one_follow_goes_to_the_end(self):
        short = LONG[:LONG.index("G1 X0 Y10")] + "M5\n"
        queue = [(f"Job {i}", short, short) for i in (1, 2, 3)]
        follow = self.follows.launch_local(self.panel.hand_over(), SIMULATED_PORT, "Graveur simulé", short,
                                           queue=queue)
        self.assertTrue(wait(self.app, lambda: follow.state == jf.FINISHED, timeout=30))
        self.assertEqual((follow.index, follow.acked, self.recorder.job_ended.call_count), (2, follow.total, 3))
        follow.close()

    def test_emergency_stop_interrupts_the_usb_job(self):
        follow = self.follows.launch_local(self.panel.hand_over(), SIMULATED_PORT, "Graveur simulé", LONG)
        self.assertTrue(wait(self.app, lambda: follow.acked > 3))
        self.follows.emergency_stop_all()
        self.assertTrue(wait(self.app, lambda: not follow.active))
        self.assertIn(follow.state, (jf.CANCELLED, jf.INTERRUPTED))
        self.recorder.job_ended.assert_called_once_with(False)


@unittest.skipIf(create_app is None, "environnement : PyQt6 ou dépendances du Compagnon absentes")
class FollowTabViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def test_follow_tab_shows_the_material_colors(self):
        """L'aperçu de l'onglet de suivi prend les couleurs du matériau au lancement (acrylique noir : fond sombre,
        brûlure claire), comme celui de « Graver », et non le fond clair par défaut."""
        from PyQt6.QtCore import QObject, pyqtSignal
        from laser_studio.ui.app.follow_tabs import connect_follow_tabs

        class Follows(QObject):
            opened = pyqtSignal(object)

        class Follow(QObject):
            state_changed, progress, position, log, job_changed = (pyqtSignal(object), pyqtSignal(int, int),
                                                                   pyqtSignal(float, float), pyqtSignal(str),
                                                                   pyqtSignal())
            pause = resume = cancel = emergency_stop = staticmethod(lambda: None)

        follows, follow, tabs = Follows(), Follow(), mock.Mock()
        follow.label, follow.gcode_text, follow.local, follow.queue = "Phecda", LONG, True, []
        look = {"material_rgb": (25, 25, 28), "burn_rgb": (245, 245, 245)}
        connect_follow_tabs(follows, tabs, layer_colors=dict, log=print, material=lambda: ("Acrylique 3mm", look))
        follows.opened.emit(follow)
        tab = tabs.add_removable.call_args[0][0]
        self.addCleanup(tab.deleteLater)
        self.assertEqual(tab.preview.material_preset(), look)
        self.assertEqual(tab.preview.material_value.text(), "Acrylique 3mm")

    def test_a_finished_engraving_says_so_and_ok_closes_its_tab(self):
        """Fin sans erreur : l'onglet est montré avec « La gravure s'est terminée avec succès » ; « OK » le ferme
        (la graveuse est libérée). Une gravure arrêtée n'affiche rien et garde son onglet."""
        from PyQt6.QtCore import QObject, pyqtSignal
        from PyQt6.QtWidgets import QMessageBox
        from laser_studio.ui.app.follow_tabs import connect_follow_tabs

        class Follows(QObject):
            opened = pyqtSignal(object)

        class Follow(QObject):
            state_changed, progress, position, log, job_changed = (pyqtSignal(object), pyqtSignal(int, int),
                                                                   pyqtSignal(float, float), pyqtSignal(str),
                                                                   pyqtSignal())
            pause = resume = cancel = emergency_stop = staticmethod(lambda: None)

        follows, tabs = Follows(), mock.Mock()
        connect_follow_tabs(follows, tabs, layer_colors=dict, log=print)
        for state in ("cancelled", "finished"):
            follow = Follow()
            follow.label, follow.gcode_text, follow.local, follow.queue = "Phecda", LONG, True, []
            follows.opened.emit(follow)
            tab = tabs.add_removable.call_args[0][0]
            self.addCleanup(tab.deleteLater)
            with mock.patch("laser_studio.ui.app.follow_tabs.beep_job_done"):
                follow.state_changed.emit(state)
            if state == "cancelled":
                self.assertIsNone(tab.done_box)
                tabs.close.assert_not_called()
                continue
            tabs.show.assert_called_with(tab)
            self.assertTrue(tab.done_box.isVisible())
            tabs.close.assert_not_called()                                # nothing closes before "OK"
            tab.done_box.button(QMessageBox.StandardButton.Ok).click()
            tabs.close.assert_called_once_with(tab)

    def test_tab_shows_state_progress_and_buttons(self):
        tab = JobFollowTab("Compagnon Atelier / Phecda", LONG)
        self.addCleanup(tab.deleteLater)
        requests = []
        for name in ("pause_requested", "resume_requested", "stop_requested", "emergency_stop_requested"):
            getattr(tab, name).connect(lambda name=name: requests.append(name))
        self.assertFalse(tab.pause_button.isEnabled())                       # not started yet
        tab.set_state(jf.RUNNING)
        tab.set_progress(22, 44)
        self.assertEqual(tab.title(), "Compagnon Atelier / Phecda — 50 %")
        tab.pause_button.click()
        tab.set_state(jf.PAUSED)
        tab.pause_button.click()
        tab.emergency_button.click()
        self.assertEqual(requests, ["pause_requested", "resume_requested", "emergency_stop_requested"])
        tab.set_state(jf.FINISHED)
        self.assertFalse(tab.stop_button.isEnabled())
        self.assertEqual(tab.progress_bar.value(), 100)

    def test_queue_tab_shows_the_job_and_its_place(self):
        tab = JobFollowTab("Phecda", LONG)
        self.addCleanup(tab.deleteLater)
        self.assertTrue(tab.queue_label.isHidden())                          # engraving only: nothing more
        tab.set_job(LONG, 1, 5, "Job 1")
        tab.set_state(jf.RUNNING)
        tab.preview.burn.done, tab.preview.burn.lines_acked = 5, 30           # job 1 partly engraved
        tab.set_job(LONG, 2, 5, "Job 2")                                     # same G-Code: path reset
        self.assertEqual(tab.preview.burn.done, 0)
        self.assertEqual(tab.preview.burn.lines_acked, 0)
        tab.set_state(jf.RUNNING)
        self.assertFalse(tab.queue_label.isHidden())
        self.assertIn("2/5", tab.queue_label.text())
        self.assertEqual(tab.title(), "Phecda — 2/5 — 0 %")
        tab.set_state(jf.INTERRUPTED)
        self.assertTrue(tab.title().startswith("Phecda — 2/5 — "))          # stop at the first failure: where

    def test_resume_from_graver_only_for_an_engraving_stopped_before_the_end(self):
        usb = JobFollowTab("/dev/ttyUSB0 - USB Serial", LONG, resumable=RESUMABLE_USB)
        compagnon = JobFollowTab("Compagnon Atelier / Phecda", LONG, resumable=RESUMABLE_COMPAGNON)
        for tab in (usb, compagnon):
            self.addCleanup(tab.deleteLater)
        # The Compagnon does not resume a cancelled engraving: interrupted only.
        for state, usb_shown, compagnon_shown in ((jf.RUNNING, False, False), (jf.INTERRUPTED, True, True),
                                                  (jf.CANCELLED, True, False), (jf.FINISHED, False, False)):
            usb.set_state(state)
            compagnon.set_state(state)
            with self.subTest(state=state):
                self.assertEqual(usb.resume_in_panel_button.isHidden(), not usb_shown)
                self.assertEqual(compagnon.resume_in_panel_button.isHidden(), not compagnon_shown)
        requests = []
        usb.resume_in_panel_requested.connect(lambda: requests.append(True))
        usb.set_state(jf.INTERRUPTED)
        usb.resume_in_panel_button.click()
        self.assertEqual(requests, [True])

    def test_removable_tab_closes_only_when_allowed(self):
        view = QTabWidget()
        self.addCleanup(view.deleteLater)
        tabs = MainTabs(view, QWidget(), splitter=None, bottom_panel=None, preview_splitter=None,
                        vector_editor=None, recenter_vector_editor=None, png2svg=None)
        view.addTab(QWidget(), "Éditeur")
        tab, allowed = QWidget(), []
        tabs.add_removable(tab, "Phecda", on_close=lambda: bool(allowed))
        self.assertIs(view.currentWidget(), tab)
        bar = view.tabBar()
        self.assertIsNone(bar.tabButton(0, bar.ButtonPosition.RightSide))     # the other tabs: no close button
        self.assertIsNotNone(bar.tabButton(1, bar.ButtonPosition.RightSide))
        tabs.set_title(tab, "Phecda — 10 %")
        self.assertEqual(view.tabText(1), "Phecda — 10 %")
        view.tabCloseRequested.emit(1)
        self.assertEqual(view.count(), 2)                                     # refused: stays
        allowed.append(True)
        view.tabCloseRequested.emit(1)
        self.assertEqual(view.count(), 1)

    def test_header_buttons_follow_the_tabs(self):
        from laser_studio.ui.app.header import AppHeader
        view, header = QTabWidget(), AppHeader()
        self.addCleanup(view.deleteLater)
        self.addCleanup(header.deleteLater)
        tabs = MainTabs(view, QWidget(), splitter=None, bottom_panel=None, preview_splitter=None,
                        vector_editor=None, recenter_vector_editor=None, png2svg=None)
        extra, editor, layers = QWidget(), QWidget(), QWidget()
        for widget, title in ((extra, "Relief"), (editor, "Préparer"), (layers, "Configurer")):
            view.addTab(widget, title)
        tabs.bind_header(header)
        tabs.set_closable((extra,))
        self.assertTrue(view.tabBar().isHidden())                             # the buttons replace the tabs
        self.assertEqual([b.text() for b in header.buttons.values()], ["Préparer", "Configurer", "Relief"])
        header.buttons[layers].click()
        self.assertIs(view.currentWidget(), layers)
        self.assertTrue(header.buttons[layers].isChecked())
        header.close_requested.emit(extra)                                    # close button: tab hidden
        self.assertEqual(list(header.buttons), [editor, layers])
        tabs.show(extra)                                                      # Tools menu: back again
        self.assertIn(extra, header.buttons)
        tab = QWidget()
        tabs.add_removable(tab, "Phecda", on_close=lambda: True)
        tabs.set_title(tab, "Phecda — 10 %")
        self.assertEqual(header.buttons[tab].text(), "Phecda — 10 %")
        header.close_requested.emit(tab)
        self.assertNotIn(tab, header.buttons)

    def test_several_engraving_tabs_are_grouped_behind_one_button(self):
        """Un onglet de gravure : son bouton, comme avant. Dès deux : un seul « Gravures (N) ▾ », dont le menu
        liste chacune avec son avancement et ouvre son onglet ; la croix ferme celle qui est affichée."""
        from laser_studio.i18n import tr
        from laser_studio.ui.app.header import AppHeader
        view, header = QTabWidget(), AppHeader()
        self.addCleanup(view.deleteLater)
        self.addCleanup(header.deleteLater)
        tabs = MainTabs(view, QWidget(), splitter=None, bottom_panel=None, preview_splitter=None,
                        vector_editor=None, recenter_vector_editor=None, png2svg=None)
        editor = QWidget()
        view.addTab(editor, "Préparer")
        tabs.bind_header(header)
        first, second, third = QWidget(), QWidget(), QWidget()
        tabs.add_removable(first, "Phecda — 10 %", on_close=lambda: True)
        self.assertIsNone(header.engravings_button)
        self.assertEqual(header.buttons[first].text(), "Phecda — 10 %")
        tabs.add_removable(second, "Ray5 — 40 %", on_close=lambda: True)
        tabs.add_removable(third, "Compagnon / Atomstack — 70 %", on_close=lambda: True)
        grouped = header.engravings_button
        self.assertEqual(grouped.text(), tr("header.engravings").format(count=3) + " ▾")
        self.assertIs(header.buttons[first], grouped)
        menu = grouped.menu()
        self.assertEqual([a.text() for a in menu.actions()],
                         ["Phecda — 10 %", "Ray5 — 40 %", "Compagnon / Atomstack — 70 %"])
        tabs.set_title(second, "Ray5 — 45 %")                                 # the progress follows
        menu = header.engravings_button.menu()
        self.assertEqual(menu.actions()[1].text(), "Ray5 — 45 %")
        tabs.show(editor)
        self.assertFalse(header.engravings_button.isChecked())
        header.engravings_button.menu().actions()[0].trigger()                # opens its tab
        self.assertIs(view.currentWidget(), first)
        self.assertTrue(header.engravings_button.isChecked())
        header.close_requested.emit(first)                                    # the close button: the one shown
        self.assertEqual(header.engravings_button.text(), tr("header.engravings").format(count=2) + " ▾")
        header.close_requested.emit(second)
        self.assertIsNone(header.engravings_button)                           # only one left: its button
        single = header.buttons[third]
        self.assertEqual(single.toolTip(), "Compagnon / Atomstack — 70 %")      # full title as tooltip
        # Shortened in the middle if the font is wide: the start and the progress stay readable.
        self.assertTrue(single.text().startswith("Compagnon") and single.text().endswith("— 70 %"))


if __name__ == "__main__":
    unittest.main()
