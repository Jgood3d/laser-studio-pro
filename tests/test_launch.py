"""Bloc de lancement de « Graver » : l'étape suivante (models/launch_step.py), le bouton (LaunchBox) et le
contrôleur (LaunchController), jusqu'au graveur simulé dans la vraie fenêtre."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from laser_studio.models import launch_step as ls          # noqa: E402
from laser_studio.models import machine_state as ms        # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
except ImportError:  # PyQt6 manquant
    QApplication = None


def step(state=ms.READY, homing_needed=False, has_gcode=True, stale=False, computing=False, framed=False,
         hold=False, resume=False, empty=False, resume_outdated=False):
    return ls.launch_step(state, homing_needed=homing_needed, has_gcode=has_gcode, stale=stale,
                          computing=computing, framed=framed, hold=hold, resume=resume, empty=empty,
                          resume_outdated=resume_outdated)


class LaunchStepTests(unittest.TestCase):
    def test_each_situation_gives_its_step(self):
        for expected, kwargs in (
                (ls.CONNECT, {"state": ms.DISCONNECTED}),
                (ls.CONNECT, {"state": ms.DISCONNECTED, "framed": True}),
                (ls.HOME, {"homing_needed": True}),
                (ls.COMPUTE, {"has_gcode": False}),
                (ls.RECOMPUTE, {"stale": True, "framed": True}),
                (ls.COMPUTING, {"computing": True}),
                (ls.FRAME, {}),
                (ls.LAUNCH, {"framed": True}),
                (ls.PAUSE, {"state": ms.STREAMING}),
                (ls.RESUME, {"state": ms.STREAMING, "hold": True}),
                (ls.RESUME, {"hold": True}),                             # pause hors gravure
                (ls.UNLOCK, {"state": ms.ALARM, "homing_needed": True}),
                (ls.DISCONNECT, {"state": ms.UNRESPONSIVE}),
                (ls.HOMING, {"state": ms.HOMING}),
                (ls.BUSY, {"state": ms.COMMANDS, "framed": True}),
                (ls.RECONNECTING, {"state": ms.RECONNECTING}),
                # Reprise : après l'alarme, l'origine et la connexion ; avant le calcul et le cadrage.
                (ls.UNLOCK, {"state": ms.ALARM, "resume": True}),
                (ls.HOME, {"homing_needed": True, "resume": True}),
                (ls.CONNECT, {"state": ms.DISCONNECTED, "resume": True}),
                (ls.BUSY, {"state": ms.COMMANDS, "resume": True}),
                (ls.RESUME_JOB, {"resume": True, "stale": True}),
                (ls.COMPUTING, {"resume": True, "computing": True}),       # rien ne part pendant un calcul
                (ls.EMPTY, {"has_gcode": False, "empty": True}),
                (ls.EMPTY, {"stale": True, "empty": True}),
                (ls.FRAME, {"empty": True}),                              # G-Code importé, sans dessin
                (ls.PAUSE, {"state": ms.STREAMING, "resume": True})):
            with self.subTest(expected=expected, **kwargs):
                self.assertEqual(step(**kwargs), expected)

    def test_settings_changed_since_the_stop_put_a_new_job_first_and_the_resume_second(self):
        for expected, kwargs in (
                (ls.RECOMPUTE, {"resume": True, "resume_outdated": True, "stale": True}),
                (ls.FRAME, {"resume": True, "resume_outdated": True}),
                (ls.LAUNCH, {"resume": True, "resume_outdated": True, "framed": True}),
                (ls.UNLOCK, {"state": ms.ALARM, "resume": True, "resume_outdated": True}),
                (ls.RESUME_JOB, {"resume": True})):                          # mêmes réglages : la reprise d'abord
            with self.subTest(expected=expected, **kwargs):
                self.assertEqual(step(**kwargs), expected)
        for shown, current, resume, outdated in ((True, ls.FRAME, True, True), (True, ls.COMPUTING, True, True),
                                                 (False, ls.FRAME, True, False), (False, ls.FRAME, False, True),
                                                 (False, ls.UNLOCK, True, True), (False, ls.PAUSE, True, True),
                                                 (False, ls.HOME, True, True)):
            with self.subTest(step=current, resume=resume, outdated=outdated):
                self.assertEqual(ls.second_resume(current, resume=resume, resume_outdated=outdated), shown)

    def test_without_homing_the_origin_step_is_skipped(self):
        self.assertEqual(step(homing_needed=False, has_gcode=False), ls.COMPUTE)


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class LaunchBoxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        from laser_studio.ui.tabs.preview_2d.launch_box import LaunchBox
        box = LaunchBox()
        self.addCleanup(self.destroy, box)
        return box

    @staticmethod
    def destroy(box):
        """Bloc détruit tout de suite, son délai arrêté. Avec un simple deleteLater, il était détruit pendant les
        tests suivants, son délai encore en route : Python plantait sous EL10 (Qt 6.11, Python 3.12)."""
        from PyQt6.QtCore import QCoreApplication, QEvent
        box._guard.stop()
        box.deleteLater()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)

    def test_every_step_has_its_text_and_hint(self):
        from laser_studio.i18n import tr
        box = self.make()
        for name in (ls.CONNECT, ls.HOME, ls.COMPUTE, ls.RECOMPUTE, ls.COMPUTING, ls.EMPTY, ls.LAUNCH, ls.FRAME,
                     ls.PAUSE, ls.RESUME, ls.RESUME_JOB, ls.UNLOCK, ls.DISCONNECT, ls.HOMING, ls.BUSY, ls.RECONNECTING):
            box.set_step(name)
            if box._guard.isActive() and name not in (ls.LAUNCH, ls.RESUME_JOB):      # délai du changement de rôle
                box._guard.stop()
                box._end_guard()
            with self.subTest(step=name):
                self.assertEqual(box.button.text(), tr(f"launch.{name}"))
                self.assertNotEqual(box.hint.text(), f"launch.hint.{name}")          # traduite
                self.assertEqual(box.button.isEnabled(), name not in ls.WAITING | {ls.LAUNCH, ls.RESUME_JOB})  # délai
                self.assertEqual(box.skip_button.isHidden(), name != ls.FRAME)   # lancer sans cadrer : à « Cadrer »
                self.assertEqual(box.skip_home_button.isHidden(), name != ls.HOME)    # passer l'origine : à « Origine »

    def test_launch_waits_a_moment_after_framing(self):
        """Le bouton devient « Lancer » (après un cadrage ou un calcul) : inactif un court instant, un double clic
        ne lance rien."""
        from PyQt6.QtTest import QTest
        from laser_studio.ui.tabs.preview_2d import launch_box
        box = self.make()
        clicks = []
        box.run_requested.connect(lambda: clicks.append(True))
        box.set_step(ls.FRAME)
        box.set_step(ls.LAUNCH)
        box.button.click()
        box.skip_button.click()
        self.assertEqual(clicks, [])
        QTest.qWait(launch_box.LAUNCH_GUARD_MS + 200)
        box.button.click()
        self.assertEqual(clicks, [True])
        box.set_step(ls.COMPUTE)
        box.set_step(ls.LAUNCH)                      # calcul fini pendant un double clic sur « Calculer »
        box.button.click()
        self.assertEqual(clicks, [True])
        self.assertFalse(box.button.isEnabled())


    def test_resume_job_has_its_small_button_and_the_same_delay_as_launch(self):
        from laser_studio.i18n import tr
        box = self.make()
        box.set_step(ls.HOME)
        box.set_step(ls.RESUME_JOB)                  # double clic sur « Origine » : rien ne part
        self.assertFalse(box.button.isEnabled())
        self.assertFalse(box.skip_resume_button.isHidden())
        box.set_step(ls.FRAME)
        self.assertTrue(box.skip_resume_button.isHidden())
        box.set_resume_pending(True)
        self.assertFalse(box.resume_note.isHidden())
        box.set_step(ls.HOME)                        # reprise : pas de « Passer l'origine »
        self.assertTrue(box.skip_home_button.isHidden())
        self.assertEqual(box.resume_note.text(), tr("launch.resume_pending_home"))
        box.set_resume_pending(False)                # job neuf : de nouveau proposé
        self.assertFalse(box.skip_home_button.isHidden())

    def test_resume_in_second_button_with_its_sentence(self):
        from laser_studio.i18n import tr
        box = self.make()
        clicks = []
        box.resume_requested.connect(lambda: clicks.append(True))
        box.set_step(ls.FRAME)
        self.assertTrue(box.resume_button.isHidden())
        box.set_resume_second(True)
        self.assertFalse(box.resume_button.isHidden())
        self.assertFalse(box.resume_outdated_note.isHidden())
        self.assertEqual(box.resume_outdated_note.text(), tr("launch.resume_outdated"))
        box.resume_button.click()
        self.assertEqual(clicks, [True])
        box.set_resume_second(False)
        self.assertTrue(box.resume_button.isHidden())
        self.assertTrue(box.resume_outdated_note.isHidden())

    def test_a_calculation_problem_shows_with_a_button_to_where_it_is_fixed(self):
        from laser_studio.i18n import tr
        box = self.make()
        targets = []
        box.go_requested.connect(targets.append)
        box.set_problem("Rien à graver", "layers")
        self.assertEqual((box.problem.isHidden(), box.problem.text()), (False, "Rien à graver"))
        self.assertEqual(box.problem_button.text(), tr("launch.go_to").format(name=tr("tab.layers")))
        box.problem_button.click()
        self.assertEqual(targets, ["layers"])
        box.set_problem("", "")                                           # calcul suivant, ou cause disparue
        self.assertTrue(box.problem.isHidden() and box.problem_button.isHidden())


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class LaunchControllerTests(unittest.TestCase):
    """Chaque étape appelle l'action du bouton existant, et rien d'autre."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self, state=ms.READY, homed=False, gcode="G1 X1 S10"):
        from PyQt6.QtCore import QObject, pyqtSignal
        from laser_studio.controllers.launch import LaunchController

        class Signals(QObject):
            connection_changed = pyqtSignal(bool)
            position_lost = pyqtSignal()
            state_changed = pyqtSignal(str)
            status_updated = pyqtSignal(str, float, float, float)
            started = pyqtSignal()
            generated = pyqtSignal(object, int, float, float)
            failed = pyqtSignal(str)
            stopped = pyqtSignal()
            imported = pyqtSignal(str, str)
            cleared = pyqtSignal()
            gcode_stale_changed = pyqtSignal(bool)
            gcode_restored = pyqtSignal(str)
            disconnected = pyqtSignal()
            changed = pyqtSignal(dict)
            resume_available = pyqtSignal(bool)

        signals = Signals()
        self.addCleanup(signals.deleteLater)
        connection = mock.Mock(state=state, homed=homed, last_state="Idle")
        for name in ("connection_changed", "position_lost", "state_changed", "status_updated"):
            setattr(connection, name, getattr(signals, name))
        connection.can = lambda action: ms.allowed(connection.state, action)
        engraver = mock.Mock(homing_supported=True, gcode_restored=signals.gcode_restored,
                             disconnected=signals.disconnected, resume_available=signals.resume_available,
                             resume_point=None)
        job = mock.Mock(**{name: getattr(signals, name) for name in (
            "started", "generated", "failed", "stopped", "imported", "cleared", "gcode_stale_changed")})
        job.is_stale.return_value = False
        placement = mock.Mock(changed=signals.changed)
        generate = mock.Mock()
        launch = LaunchController(connection, engraver, job, placement, current_gcode=lambda: gcode,
                                  generate=generate)
        return launch, connection, engraver, generate, signals

    def called(self, engraver):
        return [name for name, _args, _kwargs in engraver.method_calls]

    def test_each_step_calls_the_existing_action(self):
        for state, homed, gcode, expected in ((ms.DISCONNECTED, False, "", "toggle_connection"),
                                              (ms.UNRESPONSIVE, False, "", "toggle_connection"),
                                              (ms.READY, False, "", "home"),
                                              (ms.ALARM, True, "", "unlock"),
                                              (ms.STREAMING, True, "G1", "pause"),
                                              (ms.READY, True, "G1", "frame")):
            launch, _connection, engraver, generate, _signals = self.make(state, homed, gcode)
            launch.run()
            with self.subTest(expected=expected):
                self.assertEqual(self.called(engraver), [expected])
                generate.assert_not_called()

    def test_compute_then_frame_then_launch(self):
        launch, connection, engraver, generate, signals = self.make(homed=True, gcode="")
        self.assertEqual(launch.step, ls.COMPUTE)
        launch.run()
        generate.assert_called_once_with()
        signals.started.emit()
        self.assertEqual(launch.step, ls.COMPUTING)
        launch._current_gcode = lambda: "G1 X1 S10"
        signals.generated.emit("G1 X1 S10", 1, 10.0, 1.0)
        self.assertEqual(launch.step, ls.FRAME)
        launch.run()                                                     # cadrer
        self.assertEqual(launch.step, ls.LAUNCH)
        launch.run()                                                     # lancer
        self.assertEqual(self.called(engraver), ["frame", "send_job"])
        signals.changed.emit({"offset_x": 3})                              # la pièce bouge : recadrer
        self.assertEqual(launch.step, ls.FRAME)
        launch.launch_without_framing()
        self.assertEqual(self.called(engraver), ["frame", "send_job", "send_job"])

    def test_a_click_only_does_what_the_button_showed(self):
        """L'étape a changé entre l'affichage et le clic : rien ne part, le bouton est seulement mis à jour."""
        # « Pause » affichée, la gravure vient de finir (étape réelle : Lancer) : pas d'envoi.
        launch, connection, engraver, _generate, _signals = self.make(ms.STREAMING, homed=True)
        launch.framed = True
        self.assertEqual(launch.step, ls.PAUSE)
        connection.state = ms.READY
        launch.run()
        self.assertEqual((self.called(engraver), launch.step), ([], ls.LAUNCH))
        # « Calculer » affiché, le G-Code vient d'arriver : ni calcul ni envoi.
        launch, connection, engraver, generate, _signals = self.make(homed=True, gcode="")
        launch._current_gcode = lambda: "G1 X1 S10"
        launch.run()
        generate.assert_not_called()
        self.assertEqual((self.called(engraver), launch.step), ([], ls.FRAME))
        # « Connecter » affiché, le graveur vient de se connecter : pas de déconnexion.
        launch, connection, engraver, _generate, _signals = self.make(ms.DISCONNECTED, homed=True)
        connection.state = ms.READY
        launch.run()
        self.assertEqual((self.called(engraver), launch.step), ([], ls.FRAME))

    def fake_follows(self, *states):
        """JobFollowController réduit : des suivis dans les états `states`, pause_all / resume_all espionnés."""
        from PyQt6.QtCore import QObject, pyqtSignal

        class Follows(QObject):
            changed = pyqtSignal()
        follows = Follows()
        self.addCleanup(follows.deleteLater)
        follows.follows = [mock.Mock(state=state) for state in states]
        follows.pause_all, follows.resume_all = mock.Mock(), mock.Mock()
        return follows

    def test_header_pause_button_only_pauses_or_resumes(self):
        """Bouton Pause de l'en-tête (sans délai de changement de rôle) : même affiché « Pause » par retard, un clic
        à l'étape Lancer, Cadrer ou Origine n'envoie rien ; il ne fait que pause et sortie de pause."""
        from laser_studio.controllers.pause_all import PauseAllController
        from laser_studio.ui.app.header import AppHeader
        sending = ("start_stream", "run_commands", "send_command", "jog")
        for state, homed, framed, step in ((ms.READY, True, True, ls.LAUNCH), (ms.READY, True, False, ls.FRAME),
                                           (ms.READY, False, False, ls.HOME)):
            launch, connection, engraver, generate, _signals = self.make(state, homed)
            launch.framed = framed
            launch.refresh()
            follows = self.fake_follows()
            pause = PauseAllController(launch, follows)
            self.addCleanup(pause.deleteLater)
            header = AppHeader()
            self.addCleanup(header.deleteLater)
            header.pause_clicked.connect(pause.click)
            header.set_pause_action(ls.PAUSE)            # « Pause » encore affichée : l'étape vient de changer
            with self.subTest(step=step):
                self.assertEqual(launch.step, step)
                self.assertIsNone(pause.action())
                header.pause_button.click()
                launch.pause_or_resume(ls.PAUSE)          # même appelé directement : l'étape n'est pas « Pause »
                launch.pause_or_resume(ls.RESUME)
                self.assertEqual(self.called(engraver), [])
                generate.assert_not_called()
                for name in sending:
                    getattr(connection, name).assert_not_called()
                follows.pause_all.assert_not_called()
                follows.resume_all.assert_not_called()
        # Gravure en cours, puis en pause : pause, puis sortie de pause seule (jamais la reprise d'un job).
        launch, connection, engraver, _generate, _signals = self.make(ms.STREAMING, homed=True)
        pause = PauseAllController(launch, self.fake_follows())
        self.addCleanup(pause.deleteLater)
        pause.click()
        connection.last_state = "Hold:0"
        launch.refresh()
        launch.pause_or_resume(ls.PAUSE)                  # déjà en pause : rien
        pause.click()
        self.assertEqual(self.called(engraver), ["pause", "resume_realtime"])

    def test_header_pause_applies_to_every_engraving(self):
        """Plusieurs gravures : un clic les met TOUTES en pause, le second les reprend toutes ; états mêlés : pause
        d'abord."""
        from laser_studio.controllers.pause_all import PauseAllController
        self.assertEqual(ls.header_pause(ls.FRAME, ["running", "paused"]), ls.PAUSE)     # mêlés : pause d'abord
        self.assertEqual(ls.header_pause(ls.RESUME, ["running"]), ls.PAUSE)
        self.assertEqual(ls.header_pause(ls.PAUSE, []), ls.PAUSE)
        self.assertEqual(ls.header_pause(ls.FRAME, ["paused", "finished"]), ls.RESUME)
        self.assertEqual(ls.header_pause(ls.RESUME, ["finished"]), ls.RESUME)
        self.assertIsNone(ls.header_pause(ls.LAUNCH, ["finished", "cancelled", "refused"]))
        launch, _connection, engraver, _generate, _signals = self.make(ms.READY, homed=True)
        follows = self.fake_follows("running", "paused")
        pause = PauseAllController(launch, follows)
        self.addCleanup(pause.deleteLater)
        shown = []
        pause.changed.connect(shown.append)
        pause.click()
        follows.pause_all.assert_called_once_with()
        follows.resume_all.assert_not_called()
        for follow in follows.follows:
            follow.state = "paused"
        follows.changed.emit()
        self.assertEqual(shown, [ls.PAUSE, ls.RESUME])                     # le libellé suit l'état
        pause.click()
        follows.resume_all.assert_called_once_with()
        self.assertEqual(self.called(engraver), [])                        # panneau au repos : rien

    def test_f7_and_f8_pause_and_resume_the_engravings_in_their_tabs(self):
        """F7 / F8 : une gravure part dans son onglet de suivi, qui prend la liaison ; F7 et F8 agissent donc comme
        le bouton de l'en-tête. F7 ne fait jamais sortir de pause ; F8 sans gravure en pause renvoie False (le
        panneau garde alors la reprise d'un job interrompu)."""
        from laser_studio.controllers.pause_all import PauseAllController
        launch, _connection, engraver, _generate, _signals = self.make(ms.READY, homed=True)
        follows = self.fake_follows("running")
        pause = PauseAllController(launch, follows)
        self.addCleanup(pause.deleteLater)
        self.assertFalse(pause.resume())                                   # rien en pause : F8 laisse la main
        pause.pause()
        follows.pause_all.assert_called_once_with()
        follows.follows[0].state = "paused"
        pause.pause()                                                      # déjà en pause : F7 ne reprend pas
        follows.resume_all.assert_not_called()
        self.assertTrue(pause.resume())
        follows.resume_all.assert_called_once_with()
        follows.pause_all.assert_called_once_with()
        self.assertEqual(self.called(engraver), [])                        # panneau au repos : rien

    def test_launch_without_framing_needs_the_frame_or_launch_step_shown(self):
        launch, connection, engraver, _generate, _signals = self.make(ms.STREAMING, homed=True)
        connection.state = ms.READY                                      # gravure finie, bouton encore à « Pause »
        launch.launch_without_framing()
        self.assertEqual(self.called(engraver), [])
        launch.launch_without_framing()                                  # le bouton montre maintenant « Cadrer »
        self.assertEqual(self.called(engraver), ["send_job"])

    def test_skip_homing_sends_nothing_and_lasts_until_disconnection_alarm_or_lost_position(self):
        launch, connection, engraver, generate, signals = self.make(homed=False, gcode="")
        self.assertEqual(launch.step, ls.HOME)
        launch.skip_homing()
        self.assertEqual((launch.step, self.called(engraver)), (ls.COMPUTE, []))   # rien n'est envoyé
        generate.assert_not_called()
        for forget in (lambda: signals.connection_changed.emit(False), signals.position_lost.emit,
                       lambda: (setattr(connection, "state", ms.ALARM), launch.refresh(),
                                setattr(connection, "state", ms.READY), launch.refresh())):
            launch.skip_homing()
            self.assertEqual(launch.step, ls.COMPUTE)
            forget()
            with self.subTest(forget=forget):
                self.assertEqual(launch.step, ls.HOME)                            # l'origine est redemandée
        self.assertEqual(self.called(engraver), [])

    def test_skip_homing_only_when_origin_is_shown(self):
        launch, connection, engraver, _generate, _signals = self.make(ms.STREAMING, homed=False)
        connection.state = ms.READY                                       # bouton encore à « Pause »
        launch.skip_homing()
        self.assertFalse(launch.homing_skipped)
        self.assertEqual(launch.step, ls.HOME)
        launch, connection, engraver, _generate, _signals = self.make(homed=False)
        connection.homed = True                                           # homing fini, bouton encore à « Origine »
        launch.skip_homing()
        self.assertFalse(launch.homing_skipped)

    def test_resume_comes_after_unlock_and_homing_and_calls_f8(self):
        launch, connection, engraver, generate, signals = self.make(ms.ALARM, homed=False)
        pending = []
        launch.resume_pending.connect(pending.append)
        engraver.resume_point = ("G1 X1", 10, None)
        signals.resume_available.emit(True)
        self.assertEqual((launch.step, pending), (ls.UNLOCK, [True]))  # alarme : déverrouiller d'abord
        connection.state = ms.READY
        launch.refresh()
        self.assertEqual(launch.step, ls.HOME)                          # position perdue : origine
        connection.homed = True
        launch.refresh()
        self.assertEqual((launch.step, pending), (ls.RESUME_JOB, [True, False]))
        launch.run()
        self.assertEqual(self.called(engraver), ["resume"])             # F8, avec ses confirmations
        generate.assert_not_called()

    def test_resume_with_homing_unknown_requires_the_origin(self):
        """$$ pas encore lu (homing_supported None) : dans le doute, l'origine avant la reprise ; un $22=0 lu
        reprend sans elle (avertissement de la confirmation) ; sans reprise, rien ne change."""
        launch, connection, engraver, _generate, signals = self.make(homed=False)
        engraver.homing_supported = None
        launch.refresh()
        self.assertEqual(launch.step, ls.FRAME)                         # job neuf : pas d'origine demandée
        engraver.resume_point = ("G1 X1", 10, None)
        signals.resume_available.emit(True)
        self.assertEqual(launch.step, ls.HOME)
        engraver.homing_supported = False                               # $22=0 lu
        launch.refresh()
        self.assertEqual(launch.step, ls.RESUME_JOB)

    def test_no_skipping_the_origin_while_a_job_waits_to_be_resumed(self):
        """Reprendre sans origine graverait la fin du job décalée : « Passer l'origine » est refusé pendant une
        reprise, et une origine passée avant l'incident est redemandée ; après abandon de la reprise, le
        parcours normal revient, avec « Passer l'origine »."""
        launch, connection, engraver, _generate, signals = self.make(homed=False)
        launch.skip_homing()                                            # job neuf : permis
        self.assertEqual(launch.step, ls.FRAME)
        engraver.resume_point = ("G1 X1", 10, None)
        signals.resume_available.emit(True)                             # incident
        self.assertEqual(launch.step, ls.HOME)                          # origine redemandée
        launch.skip_homing()
        self.assertEqual((launch.step, launch.homing_skipped), (ls.HOME, False))
        connection.homed = True
        launch.refresh()
        self.assertEqual(launch.step, ls.RESUME_JOB)
        launch.decline_resume()
        self.assertEqual(launch.step, ls.FRAME)                         # parcours normal
        self.assertEqual(self.called(engraver), [])                    # rien n'est envoyé ni oublié
        connection.homed = False
        launch.refresh()
        self.assertEqual(launch.step, ls.HOME)
        launch.skip_homing()                                            # reprise abandonnée : de nouveau permis
        self.assertEqual(launch.step, ls.FRAME)
        signals.resume_available.emit(True)                             # nouvelle interruption
        self.assertEqual(launch.step, ls.HOME)

    def test_resume_is_not_done_if_the_button_showed_something_else(self):
        launch, connection, engraver, _generate, signals = self.make(homed=True)
        self.assertEqual(launch.step, ls.FRAME)
        engraver.resume_point = ("G1 X1", 10, None)                    # arrivé sans signal : bouton pas à jour
        launch.run()
        self.assertEqual(self.called(engraver), [])
        self.assertEqual(launch.step, ls.RESUME_JOB)
        engraver.resume_point = None
        launch.decline_resume()                                         # affiché « Reprendre », réel « Cadrer »
        self.assertFalse(launch.resume_declined)

    def test_settings_changed_since_the_stop_keep_the_resume_as_a_second_button(self):
        """Le G-Code du job interrompu n'est plus celui du dessin à jour : le bouton mène une nouvelle gravure, la
        reprise (F8, G-Code tel qu'il est parti) reste en second bouton ; sans changement, rien ne bouge."""
        launch, connection, engraver, generate, signals = self.make(homed=True)
        seconds, pending = [], []
        launch.resume_second.connect(seconds.append)
        launch.resume_pending.connect(pending.append)
        engraver.resume_point = ("G1 X1", 10, None)
        signals.resume_available.emit(True)
        self.assertEqual((launch.step, seconds), (ls.RESUME_JOB, []))  # mêmes réglages : la reprise d'abord
        launch.resume_outdated_job()                                    # second bouton pas affiché : rien
        self.assertEqual(self.called(engraver), [])
        launch.job.is_stale.side_effect = lambda text: text == "G1 X1"  # réglage changé depuis l'arrêt
        signals.gcode_stale_changed.emit(True)
        self.assertEqual((launch.step, seconds, pending), (ls.FRAME, [True], []))
        connection.homed = False
        launch.refresh()
        self.assertEqual((launch.step, seconds), (ls.HOME, [True, False]))   # nouvelle gravure : origine d'abord
        launch.skip_homing()
        self.assertEqual(launch.step, ls.FRAME)                         # et elle se passe comme d'habitude
        launch.run()
        self.assertEqual(self.called(engraver), ["frame"])              # le gros bouton : nouvelle gravure
        launch.resume_outdated_job()
        self.assertEqual(self.called(engraver), ["frame", "resume"])    # le second : F8, ses confirmations
        generate.assert_not_called()
        launch.job.is_stale.side_effect = None                          # réglage remis comme avant
        signals.gcode_stale_changed.emit(False)
        self.assertEqual((launch.step, seconds), (ls.HOME, [True, False, True, False]))   # reprise : origine


    def test_a_frame_from_the_bottom_panel_counts(self):
        launch, connection, engraver, _generate, _signals = self.make(homed=True)
        launch.note_framed()
        self.assertEqual(launch.step, ls.LAUNCH)
        launch, connection, engraver, _generate, _signals = self.make(state=ms.DISCONNECTED, homed=True)
        launch.note_framed()                                              # refusé : pas de cadrage
        self.assertFalse(launch.framed)


# Gravure qu'on interrompt (arrêt d'urgence, alarme, coupure) : assez longue (≈ 40 s au graveur simulé) pour
# être toujours en cours au moment de l'incident, même quand la fenêtre met du temps à afficher une page. Avec
# 400 lignes, elle finissait parfois avant le clic et le test échouait selon les tests lancés avant lui.
# Elle avance lentement (F300) : voir LONG_JOB de test_engraver_controller.py (le planificateur simulé ne doit pas se
# vider si le thread d'envoi est retardé).
LONG_JOB = "G21\nG90\nM4 S0\n" + "".join(f"G1 X{i % 50} Y{(i // 50) % 100} F300 S300\n" for i in range(4000)) + "M5\n"

@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class LaunchWithSimulatedEngraverTests(unittest.TestCase):
    """Toutes les étapes, dans la vraie fenêtre, avec le graveur simulé : ce sont les actions existantes qui
    partent (connexion, homing, calcul, cadrage, envoi avec sa confirmation, pause, reprise, déverrouillage)."""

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
        win = self.win
        for patcher in (mock.patch.object(win.connection, "shutdown"), mock.patch.object(win.follows, "shutdown"),
                        mock.patch.object(win.power_inhibit, "shutdown"),
                        mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "20"}),
                        mock.patch.object(win.engraver, "launch_local", None)):       # l'envoi reste ici
            patcher.start()
            self.addCleanup(patcher.stop)
        self.dialogs = win.engraver.dialogs = win.job.dialogs = FakeDialogs(answer=True)
        self.addCleanup(win.connection.disconnect)
        # Délai d'un bouton qui change de rôle (LAUNCH_GUARD_MS, testé à part) : raccourci, chaque press() l'attendait.
        for guard in (win.launch_box._guard, win.launch_box._auto_guard):
            self.addCleanup(guard.setInterval, guard.interval())
            guard.setInterval(300)

    def wait(self, condition, seconds=30):
        end = time.monotonic() + seconds
        while not condition() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition())

    def press(self, button):
        """Clic, une fois passé le délai d'un bouton qui vient de changer de rôle."""
        self.wait(button.isEnabled)
        button.click()

    def test_nothing_to_engrave_shows_graver_and_its_button_opens_prepare(self):
        from laser_studio.models.vector_objects import ShapeObject
        win, box = self.win, self.win.launch_box
        win.project._clear()                                                       # projet vide, sans question
        win.tabs.show(win.tab_vector_editor)
        win.job.generate()                                                         # « Générer » depuis Préparer
        self.assertEqual(self.dialogs.kinds(), [])                                # pas de fenêtre
        self.assertIs(win.main_tabs_view.currentWidget(), win.tab_vector_2d)      # « Graver », où se voit le bloc
        self.assertFalse(box.problem.isHidden())
        box.problem_button.click()
        self.assertIs(win.main_tabs_view.currentWidget(), win.tab_vector_editor)
        win.job.generate()
        self.assertFalse(box.problem.isHidden())                                  # toujours rien à graver
        win.vector_document.add(ShapeObject("Rectangle", 40, 30, x_mm=20, y_mm=20,
                                            layer_id=win.layer_manager.layers[0].id))
        self.assertTrue(box.problem.isHidden())                                   # la cause a disparu

    def start_job(self):
        """Graveur simulé connecté, origine faite, une gravure en cours sur le port du panneau."""
        from laser_common.grbl.simulator import SIMULATED_PORT
        win, launch, box, connection = self.win, self.win.launch, self.win.launch_box, self.win.connection
        win.engraver.refresh_ports()
        ports = win.machine_panel.connection_panel.ports_combo
        ports.setCurrentIndex(next(i for i in range(ports.count()) if SIMULATED_PORT in ports.itemText(i)))
        win.engraver.toggle_connection()
        self.wait(lambda: connection.state == ms.READY and win.engraver.homing_supported is not None)
        if launch.step == ls.HOME:
            self.press(box.button)
            self.wait(lambda: connection.homed and connection.state == ms.READY)
        job = LONG_JOB
        win.tab_console_gcode.set_gcode(job)
        win.engraver.send_job()
        self.wait(lambda: win.engraver._acked > 40)
        self.assertEqual(launch.step, ls.PAUSE)

    def resume_from_the_block(self):
        """Clic sur « Reprendre le job » (après son délai) : la reprise F8 part, avec confirmation et compte à
        rebours ; puis arrêt pour finir proprement."""
        win, launch, box, connection = self.win, self.win.launch, self.win.launch_box, self.win.connection
        self.wait(lambda: launch.step == ls.RESUME_JOB)
        self.assertTrue(box.resume_note.isHidden())
        self.dialogs.calls.clear()
        self.dialogs.countdowns.clear()
        self.press(box.button)
        self.wait(lambda: connection.is_streaming())
        self.assertIn("confirm_default_no", self.dialogs.kinds())                   # confirmation de F8
        self.assertEqual(len(self.dialogs.countdowns), 1)
        self.assertEqual(launch.step, ls.PAUSE)
        win.engraver.emergency_stop()
        self.wait(lambda: not connection.is_streaming())

    def test_resume_after_an_emergency_stop_unlock_then_origin(self):
        from job_fakes import engraving_in_motion
        launch, box = self.win.launch, self.win.launch_box
        self.start_job()
        with engraving_in_motion(self.win.connection, self.wait):
            self.win.engraver.emergency_stop()                                     # en pleine gravure
        self.wait(lambda: launch.step == ls.UNLOCK)                                # alarme : d'abord déverrouiller
        self.assertFalse(box.resume_note.isHidden())                               # le job attend
        self.press(box.button)
        self.wait(lambda: launch.step == ls.HOME)                                  # position perdue : origine
        self.press(box.button)
        self.resume_from_the_block()

    def test_resume_after_an_alarm_during_the_engraving(self):
        launch, box, connection = self.win.launch, self.win.launch_box, self.win.connection
        self.start_job()
        board = connection.usb.ser
        board._alarm = True                                                        # fin de course touchée
        board._emit("ALARM:1")
        self.wait(lambda: launch.step == ls.UNLOCK)
        self.wait(lambda: self.win.engraver.resume_point is not None)
        self.press(box.button)
        self.wait(lambda: launch.step in (ls.HOME, ls.RESUME_JOB))
        if launch.step == ls.HOME:
            self.press(box.button)
        self.resume_from_the_block()

    def test_cable_cut_then_origin_required_and_decline_resume(self):
        launch, box, connection, engraver = self.win.launch, self.win.launch_box, self.win.connection, \
            self.win.engraver
        self.start_job()
        board = connection.usb.ser
        board.write = mock.Mock(side_effect=OSError("câble débranché"))            # coupure USB
        self.wait(lambda: connection.state == ms.READY and launch.step == ls.HOME, 60)   # port rouvert
        self.assertIsNotNone(engraver.resume_point)
        self.assertTrue(box.skip_home_button.isHidden())                           # reprise : origine obligatoire
        self.press(box.button)                                                         # Origine
        self.wait(lambda: launch.step == ls.RESUME_JOB)
        box.skip_resume_button.click()                                             # Abandonner la reprise
        self.assertNotEqual(launch.step, ls.RESUME_JOB)                            # parcours normal
        self.assertIsNotNone(engraver.resume_point)                                # F8 le peut encore
        self.assertFalse(connection.is_streaming())                                # rien n'est parti

    def test_settings_changed_after_a_stop_new_job_first_and_the_resume_sends_the_old_gcode(self):
        """Réglage changé après l'arrêt d'une gravure : le calcul automatique se fait, le gros bouton mène une
        nouvelle gravure, et le second bouton « Reprendre le job » renvoie le G-Code tel qu'il était parti, au point
        d'arrêt ; lancer la nouvelle gravure oublie la reprise."""
        from job_fakes import engraving_in_motion
        from laser_common.grbl.streaming import resume_gcode
        from laser_studio.models.vector_objects import ShapeObject
        win, launch, box, connection, engraver = self.win, self.win.launch, self.win.launch_box, \
            self.win.connection, self.win.engraver
        win.project._clear()                                                       # projet vide, sans question
        engraver._set_resume_point(None)                                           # reprise laissée par un autre test
        layer = next(layer for layer in win.layer_manager.layers if layer.role == "engrave")
        win.layer_manager.update(layer.id, speed=300)                              # gravure lente : on l'arrête
        win.vector_document.add(ShapeObject("Rectangle", 40, 30, x_mm=20, y_mm=20, layer_id=layer.id))
        win.show()                                                                 # calcul automatique : page affichée
        self.addCleanup(win.hide)
        win.tabs.show(win.tab_vector_2d)
        self.addCleanup(win.tabs.show, win.tab_vector_editor)
        from laser_common.grbl.simulator import SIMULATED_PORT
        engraver.refresh_ports()
        ports = win.machine_panel.connection_panel.ports_combo
        ports.setCurrentIndex(next(i for i in range(ports.count()) if SIMULATED_PORT in ports.itemText(i)))
        engraver.toggle_connection()
        self.wait(lambda: connection.state == ms.READY and engraver.homing_supported is not None)
        self.wait(lambda: launch.step in (ls.HOME, ls.FRAME), 60)                  # calcul automatique fait
        if launch.step == ls.HOME:
            self.press(box.button)
            self.wait(lambda: launch.step == ls.FRAME)
        sent = win.tab_console_gcode.gcode()
        self.press(box.skip_button)                                                # Lancer sans cadrer
        self.wait(lambda: engraver._acked > 20)
        with engraving_in_motion(connection, self.wait):
            engraver.emergency_stop()
        self.wait(lambda: launch.step == ls.UNLOCK and engraver.resume_point is not None)
        self.press(box.button)                                                     # Déverrouiller
        self.wait(lambda: launch.step == ls.HOME)
        self.press(box.button)                                                     # Origine
        self.wait(lambda: launch.step == ls.RESUME_JOB)                            # mêmes réglages : la reprise
        self.assertTrue(box.resume_button.isHidden())
        win.layer_manager.update(layer.id, power=layer.power / 2)                  # réglage changé depuis l'arrêt
        self.wait(lambda: launch.step == ls.FRAME and win.tab_console_gcode.gcode() != sent, 60)
        self.assertFalse(box.resume_button.isHidden())                             # la reprise, en second
        self.assertFalse(box.resume_outdated_note.isHidden())
        self.assertTrue(box.resume_note.isHidden())
        gcode_text, acked, head = engraver.resume_point
        self.assertEqual(gcode_text, sent)                                         # le G-Code tel qu'il est parti
        expected = resume_gcode(sent, acked, head=head)[0]
        with mock.patch.object(engraver, "start_stream", wraps=engraver.start_stream) as stream:
            self.press(box.resume_button)
            self.wait(lambda: connection.is_streaming())
        self.assertEqual(stream.call_args[0][0], expected)                         # au point d'arrêt
        self.assertIsNone(engraver.resume_point)                                   # une reprise ne part qu'une fois
        with engraving_in_motion(connection, self.wait):
            engraver.emergency_stop()                                              # arrêtée de nouveau
        self.wait(lambda: launch.step == ls.UNLOCK and engraver.resume_point is not None)
        self.press(box.button)                                                     # Déverrouiller
        self.wait(lambda: launch.step == ls.HOME)
        self.press(box.button)                                                     # Origine
        self.wait(lambda: launch.step in (ls.FRAME, ls.RESUME_JOB))
        if launch.step == ls.RESUME_JOB:
            launch.decline_resume()
        self.press(box.skip_button)                                                # nouvelle gravure, à jour
        self.wait(lambda: connection.is_streaming())
        self.assertIsNone(engraver.resume_point)                                   # l'ancienne reprise est oubliée
        self.assertTrue(box.resume_button.isHidden())
        self.assertEqual(connection.last_sent_gcode, win.tab_console_gcode.gcode())
        engraver.emergency_stop()
        self.wait(lambda: not connection.is_streaming())

    def test_every_step_with_the_simulated_engraver(self):
        from job_fakes import engraving_in_motion
        from laser_common.grbl.simulator import SIMULATED_PORT
        from laser_studio.i18n import tr
        from laser_studio.models.vector_objects import ShapeObject
        win, launch, box = self.win, self.win.launch, self.win.launch_box
        connection = win.connection
        win.project._clear()                                                       # projet vide, sans question
        win.vector_document.add(ShapeObject("Rectangle", 40, 30, x_mm=20, y_mm=20,
                                            layer_id=win.layer_manager.layers[0].id))
        self.assertEqual((launch.step, box.button.text()), (ls.CONNECT, tr("launch.connect")))
        win.engraver.refresh_ports()
        ports = win.machine_panel.connection_panel.ports_combo
        ports.setCurrentIndex(next(i for i in range(ports.count()) if SIMULATED_PORT in ports.itemText(i)))
        self.press(box.button)                                                         # Connecter
        self.wait(lambda: connection.state == ms.READY and win.engraver.homing_supported is not None)
        self.assertEqual(launch.step, ls.HOME)                                     # $22=1 : homing géré
        self.assertFalse(box.skip_home_button.isHidden())
        box.skip_home_button.click()                                               # Passer l'origine : rien d'envoyé
        self.assertEqual((launch.step, connection.homed), (ls.COMPUTE, False))
        launch.forget_homing_skip()                                                # (même effet qu'une déconnexion)
        self.assertEqual(launch.step, ls.HOME)
        self.press(box.button)                                                         # Origine
        self.wait(lambda: connection.homed and connection.state == ms.READY)
        self.assertEqual(launch.step, ls.COMPUTE)
        self.press(box.button)                                                         # Calculer
        self.wait(lambda: launch.step == ls.FRAME)
        self.assertTrue(win.tab_console_gcode.gcode().strip())
        self.assertFalse(box.skip_button.isHidden())
        self.press(box.button)                                                         # Cadrer
        self.wait(lambda: launch.step == ls.LAUNCH)
        win.placement.update(offset_x=win.placement.offset_x + 1)                  # la pièce bouge
        self.assertEqual(launch.step, ls.RECOMPUTE)                                # G-Code périmé : recalculer
        self.press(box.button)
        self.wait(lambda: launch.step == ls.FRAME)
        self.press(box.skip_button)                                                    # Lancer sans cadrer
        self.assertIn("confirm_default_no", self.dialogs.kinds())                  # la sécurité d'avant reste
        self.assertEqual(len(self.dialogs.countdowns), 1)
        self.wait(lambda: launch.step == ls.PAUSE)
        self.wait(lambda: connection.last_state == "Run")                         # la gravure a démarré
        badge = win.header.engraver_badge                                          # pastille de l'en-tête
        width = badge.width()
        self.wait(lambda: badge.text().startswith(tr("badge.engraving")) and "%" in badge.text())
        self.press(box.button)                                                         # Pause
        self.wait(lambda: launch.step == ls.RESUME)
        self.wait(lambda: badge.text() == tr("badge.paused"))
        self.press(box.button)                                                         # Reprendre
        self.wait(lambda: launch.step == ls.PAUSE)
        with engraving_in_motion(connection, self.wait):
            win.engraver.emergency_stop()                                          # arrêt d'urgence en marche
        self.wait(lambda: launch.step == ls.UNLOCK)
        self.assertEqual(badge.text(), tr("badge.alarm"))
        self.press(box.button)                                                         # Déverrouiller
        self.wait(lambda: launch.step == ls.HOME)                                  # position perdue : homing
        self.assertEqual((badge.text(), badge.isHidden()), (tr("badge.connected"), False))
        self.assertEqual(badge.width(), width)                                     # largeur stable
        win.tabs.show(win.tab_vector_editor)
        badge.click()                                                              # ouvre « Graver »
        self.assertIs(win.main_tabs_view.currentWidget(), win.tab_vector_2d)
        win.engraver.toggle_connection()
        self.wait(lambda: badge.isHidden())                                        # plus de graveur


if __name__ == "__main__":
    unittest.main()
