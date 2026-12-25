"""Contrôleur du graveur (controllers/engraver.py) et commandes GRBL
(grbl/commands.py) : connexion, pilotage, envoi d'un job, configuration $$.
Sans fenêtre : connexion et boîtes de dialogue simulées. Et un parcours
complet avec le graveur GRBL simulé (grbl/simulator.py)."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from laser_common.grbl import commands  # noqa: E402

try:
    from PyQt6.QtCore import QObject, pyqtSignal
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.engraver import EngraverController
    from laser_studio.core.constants import ORIGIN_CENTER
    from laser_studio.gcode.params import JobParams
    from laser_studio.i18n import tr
    from laser_studio.models import machine_state as ms
    from laser_studio.models.grbl import GrblConfig
    from job_fakes import FakeDialogs, engraving_in_motion
except ImportError:  # PyQt6 manquant
    EngraverController = None


try:
    from laser_studio.i18n import language
    language._current_lang = "fr"  # les tests lisent les textes français, quelle que soit la langue du poste
except ImportError:  # PyQt6 manquant : les tests sont ignorés
    pass


class CommandsTests(unittest.TestCase):
    """Commandes GRBL, sans Qt."""

    def test_simple_commands(self):
        self.assertEqual((commands.HOME, commands.UNLOCK, commands.READ_SETTINGS), ("$H", "$X", "$$"))
        self.assertEqual((commands.SET_WORK_ZERO, commands.GO_TO_WORK_ZERO), ("G92 X0 Y0", "G0 X0 Y0"))

    def test_jog(self):
        self.assertEqual(commands.jog_command(10.0, -0.1, 3000), "$J=G91 G21 X10.000 Y-0.100 F3000")

    def test_frame_goes_round_with_the_laser_barely_on(self):
        square = [(10.0, 5.0), (50.0, 5.0), (50.0, 35.0), (10.0, 35.0), (10.0, 5.0)]
        self.assertEqual(commands.frame_commands([square, [(0, 0), (1, 0), (0, 0)]], 5), [
            "G90", "G0 X10.000 Y5.000", "M3 S5", "G1 X50.000 Y5.000 F3000", "G1 X50.000 Y35.000",
            "G1 X10.000 Y35.000", "G1 X10.000 Y5.000", "M5",
            "G0 X0.000 Y0.000", "M3 S5", "G1 X1.000 Y0.000 F3000", "G1 X0.000 Y0.000", "M5",   # laser éteint entre deux
        ])

    def test_point_lights_the_laser_still_at_the_point(self):
        """En mode laser, GRBL n'allume le laser que pendant un G1 : un petit trait qui finit au point."""
        self.assertEqual(commands.point_commands(10.0, 20.0, 5), [
            "G90", "G0 X9.900 Y20.000", "M3 S5", "G1 X10.000 Y20.000 F3000"])

    def test_setting_lines(self):
        text = " $22=1 \n$32=1 (laser)\nGrbl 1.1h\n$$\nok\n"
        self.assertEqual(commands.setting_lines(text), ["$22=1", "$32=1"])          # commentaire écarté
        self.assertEqual(commands.response_setting_lines(text), ["$22=1", "$32=1 (laser)", "$$"])
        self.assertEqual(commands.setting_lines(None), [])

    def test_only_numeric_settings_are_ever_written(self):
        """Effacer la carte, une ligne de démarrage (le laser s'y allumerait), un déplacement ou la veille
        ont la même forme qu'un réglage : jamais importés ni envoyés."""
        text = "$110=6000\n$RST=*\n$N0=M3 S1000\n$J=G91 X50 F3000\n$SLP=1\n$32 = 1"
        self.assertEqual(commands.setting_lines(text), ["$110=6000", "$32=1"])

    def test_homing_support(self):
        self.assertEqual(commands.homing_support({"$22": "1"}), (True, None))
        self.assertEqual(commands.homing_support({"$22": "0"}), (False, "disabled"))
        self.assertEqual(commands.homing_support({"$32": "1"}), (False, "unsupported"))
        self.assertIsNone(commands.homing_support({"$22": "abc"}))

    def test_homing_line_replaced_for_an_engraver_without_homing(self):
        text, replaced = commands.without_homing("G21\n$H\nG1 X1\n $h \nM5")
        self.assertEqual((text, replaced), ("G21\nG4 P0\nG1 X1\nG4 P0\nM5", 2))   # même nombre de lignes
        self.assertEqual(commands.without_homing("G21\n$HX\n"), ("G21\n$HX\n", 0))


def make_engraver(connected=True, homed=True, dialogs=None, gcode="G0 X1\n", state=None, **kw):
    connection = mock.Mock()
    connection.remote = None                      # graveur USB, pas une machine d'un Compagnon
    connection.is_connected.return_value = connected
    # État du graveur et permissions : la vraie table (models/machine_state.py).
    connection.state = state or (ms.READY if connected else ms.DISCONNECTED)
    connection.can.side_effect = lambda action: ms.allowed(connection.state, action)
    connection.homed = homed
    connection.last_state = "Idle"
    connection.port = "/dev/ttyUSB0"
    dialogs = dialogs or FakeDialogs()
    engraver = EngraverController(connection, GrblConfig(), dialogs, current_gcode=lambda: gcode, **kw)
    events = []
    for name in ("direct_job_started", "direct_job_finished", "job_done", "disconnected"):
        getattr(engraver, name).connect(lambda name=name: events.append(name))
    engraver.stream_starting.connect(lambda text: events.append(("stream_starting", text)))
    engraver.stream_ended.connect(lambda clean: events.append(("stream_ended", clean)))
    engraver.gcode_restored.connect(lambda text: events.append(("gcode_restored", text)))
    engraver.log.connect(lambda text: events.append(("log", text)))
    return engraver, connection, dialogs, events


@unittest.skipIf(EngraverController is None, "PyQt6 non importable ici")
class SendJobTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_countdown_before_the_laser_starts(self):
        # Après la confirmation, le compte à rebours (lunettes de protection) ; annulé : rien ne part.
        engraver, connection, dialogs, events = make_engraver()
        engraver.grbl.update(countdown_s=7)
        dialogs.countdown_answer = False
        self.assertFalse(engraver.send_job())
        self.assertEqual(dialogs.countdowns, [7])
        connection.start_stream.assert_not_called()
        dialogs.countdown_answer = True
        self.assertTrue(engraver.send_job())
        connection.start_stream.assert_called_once()

    def test_job_starts_after_the_launch_confirmation(self):
        engraver, connection, dialogs, events = make_engraver()
        self.assertTrue(engraver.send_job())
        self.assertEqual(dialogs.kinds(), ["confirm_default_no"])
        self.assertTrue(dialogs.calls[0][2].startswith(tr("startup.safety.body")))   # rappel de sécurité
        self.assertEqual(events, ["direct_job_started", ("stream_starting", "G0 X1\n")])
        connection.pause_status_poll.assert_called_once()
        connection.start_stream.assert_called_once()
        self.assertEqual(connection.start_stream.call_args[0][0], "G0 X1\n")

    def test_compagnon_job_goes_to_its_follow_tab(self):
        """Machine d'un Compagnon : la gravure part dans son onglet de suivi (pas dans ce panneau), qui se
        déconnecte une fois la gravure lancée pour préparer le job suivant ; la machine est grisée."""
        class Follow(QObject):
            state_changed = pyqtSignal(str)

        engraver, connection, _dialogs, events = make_engraver()
        connection.remote = object()
        connection.port = "compagnon:abc/m1"
        launched, follow = [], Follow()
        engraver.launch_remote = lambda port, text, machine, queue: launched.append((port, text, machine)) or follow
        engraver.busy_ports = lambda: {"compagnon:abc/m1"}
        busy = []
        engraver.busy_ports_changed.connect(busy.append)
        self.assertTrue(engraver.send_job())
        self.assertEqual(launched, [("compagnon:abc/m1", "G0 X1\n", "G0 X1\n")])
        connection.start_stream.assert_not_called()
        self.assertNotIn("direct_job_started", events)
        self.assertEqual(busy[-1], ["compagnon:abc/m1"])
        connection.disconnect.assert_not_called()                  # pas pendant l'envoi du fichier
        follow.state_changed.emit("running")
        connection.disconnect.assert_called_once()
        self.assertIn("disconnected", events)

    def test_job_found_running_at_connection_goes_to_its_follow_tab(self):
        """Panneau connecté à une machine d'un Compagnon qui grave déjà : la gravure est suivie dans un onglet, et
        ce panneau se libère."""
        engraver, connection, _dialogs, events = make_engraver()
        connection.port = "compagnon:abc/m1"
        engraver.follow_running = mock.Mock()
        job = {"id": "j1", "file_id": "f1"}
        engraver.follow_remote_job(job, "G0 X1\n", 0)
        engraver.follow_running.assert_called_once_with("compagnon:abc/m1", job, "G0 X1\n")
        connection.follow_remote_job.assert_not_called()
        self.assertNotIn("direct_job_started", events)
        connection.disconnect.assert_called_once()

    def test_usb_job_goes_to_its_follow_tab_with_the_open_port(self):
        """Graveur USB : la liaison série ouverte passe à l'onglet de suivi (hand_over, sans rouvrir le port) ;
        ce panneau repart déconnecté."""
        engraver, connection, _dialogs, events = make_engraver(selected_port=lambda: "/dev/ttyUSB0 - USB Serial")
        engraver.launch_remote, engraver.launch_local = mock.Mock(), mock.Mock()
        self.assertTrue(engraver.send_job())
        engraver.launch_remote.assert_not_called()
        connection.start_stream.assert_not_called()
        engraver.launch_local.assert_called_once_with(connection.hand_over.return_value, "/dev/ttyUSB0",
                                                      "/dev/ttyUSB0 - USB Serial", "G0 X1\n", "G0 X1\n",
                                                      queue=None)
        self.assertIn("disconnected", events)

    def test_without_follow_tabs_the_usb_job_stays_in_the_panel(self):
        engraver, connection, _dialogs, _events = make_engraver()
        self.assertTrue(engraver.send_job())
        connection.start_stream.assert_called_once()
        connection.hand_over.assert_not_called()

    def test_refusals(self):
        cases = [
            (dict(gcode="  \n"), ["warning"]),                         # pas de G-Code
            (dict(connected=False), ["warning"]),                      # pas connecté
            (dict(homed=False, dialogs=FakeDialogs(answer=False)), ["confirm_default_no"]),   # pas de homing
            (dict(dialogs=FakeDialogs(answer=False)), ["confirm_default_no"]),                # lancement refusé
        ]
        for kw, kinds in cases:
            engraver, connection, dialogs, events = make_engraver(**kw)
            self.assertFalse(engraver.send_job(), kw)
            self.assertEqual(dialogs.kinds(), kinds, kw)
            connection.start_stream.assert_not_called()

    def test_without_homing_a_single_window_lists_it(self):
        # Une seule fenêtre : la sécurité, puis « À vérifier » avec ce qui pose problème (ici, pas de homing).
        engraver, connection, dialogs, _ = make_engraver(homed=False)
        self.assertTrue(engraver.send_job())
        self.assertEqual([c[1] for c in dialogs.calls], [tr("laser.confirm_title")])
        self.assertIn(tr("laser.check_not_homed"), dialogs.calls[0][2])
        engraver, connection, dialogs, _ = make_engraver()                  # rien à signaler : pas de liste
        engraver.send_job()
        self.assertNotIn(tr("laser.check_title"), dialogs.calls[0][2])

    def test_end_of_a_direct_job(self):
        engraver, connection, dialogs, events = make_engraver()
        engraver.send_job()
        on_finished = connection.start_stream.call_args[0][1]
        events.clear()
        on_finished(True)
        self.assertEqual(events, [("stream_ended", True), "direct_job_finished", "job_done"])
        connection.check_position_after_stream.assert_called_once()
        connection.resume_status_poll.assert_called_once()
        self.assertEqual(dialogs.kinds()[-1], "info")
        on_finished(False)                                              # job interrompu
        self.assertEqual(dialogs.kinds()[-1], "warning")

    def test_gcode_that_rewrites_the_board_is_confirmed_first(self):
        # Fichier d'un autre outil : « $130=… » change la taille du plateau, S au-delà du S-Max (1000).
        risky = "G21\n$130=500\nG1 X5 S1500\n"
        engraver, connection, dialogs, events = make_engraver(gcode=risky, dialogs=FakeDialogs(answer=False))
        self.assertFalse(engraver.send_job())
        self.assertEqual(dialogs.kinds(), ["confirm_default_no"])
        self.assertIn("$130=500", dialogs.calls[0][2])
        self.assertIn("G1 X5 S1500", dialogs.calls[0][2])
        connection.start_stream.assert_not_called()
        engraver, connection, dialogs, events = make_engraver(gcode=risky)
        self.assertTrue(engraver.send_job())                       # une seule fenêtre, lignes listées dedans
        self.assertEqual(dialogs.kinds(), ["confirm_default_no"])

    def test_risky_lines_ignore_comments_and_harmless_dollar_commands(self):
        from laser_common.grbl.commands import risky_lines
        text = "; S5000\n(S9999) G1 X2 S10\n$H\n$$\n$X\n$J=G91 X1 F100\n$RST=*\n$N0=M3 S1000\n$SLP\n"
        self.assertEqual(risky_lines(text, 1000), ["$RST=*", "$N0=M3 S1000", "$SLP"])
        self.assertEqual(risky_lines("G1 X1 S1000\nG1 X2 S999.5\n", 1000), [])    # au S-Max : normal
        self.assertEqual(len(risky_lines("G1 S2000\n" * 50, 1000)), 10)           # liste bornée

    def test_a_stopped_job_can_be_resumed_where_it_stopped(self):
        job = "".join(f"G1 X{i} S100\n" for i in range(40))
        engraver, connection, dialogs, events = make_engraver(gcode=job)
        available = []
        engraver.resume_available.connect(available.append)
        engraver.start_stream(job, lambda clean: None)
        engraver._lines_acked(30)
        engraver.end_stream(False)                                 # alarme, arrêt, coupure
        self.assertEqual(available[-1], True)
        self.assertTrue(engraver.resume_job())
        sent = connection.start_stream.call_args_list[-1][0][0].split("\n")
        self.assertEqual(sent[:6], ["G21", "M5", "G90", "G0 X14.000 Y0.000", "G1", "G1 X15 S100"])   # 30 - 15
        self.assertIn("16", dialogs.calls[-1][2])                     # ligne de reprise annoncée
        engraver.end_stream(True)                                  # fin propre : plus rien à reprendre
        self.assertEqual((available[-1], engraver.resume_point), (False, None))

    def test_resume_starts_at_the_exact_stop_position(self):
        # La première position rapportée machine arrêtée est exacte : seul le reste du trait est regravé ; le
        # homing fait ensuite (tête à l'origine) ne la change plus.
        job = "".join(f"G1 X{i} Y0 S100 F1000\n" for i in range(40))
        engraver, connection, dialogs, events = make_engraver(gcode=job)
        engraver.start_stream(job, lambda clean: None)
        engraver._status_updated("Run", 25.0, 0.0, 0.0)
        engraver._lines_acked(30)
        engraver.end_stream(False)
        engraver._status_updated("Alarm", 27.4, 0.0, 0.0)            # position exacte à l'arrêt
        engraver._status_updated("Idle", 0.0, 0.0, 0.0)              # après le homing
        self.assertTrue(engraver.resume_job())
        sent = connection.start_stream.call_args_list[-1][0][0].split("\n")
        self.assertEqual(sent[3:6], ["G0 X27.400 Y0.000", "G1 F1000", "G1 X28 Y0 S100 F1000"])

    def test_resume_in_alarm_explains_what_to_do_first(self):
        # Après un arrêt d'urgence, GRBL est en alarme : la reprise ne part pas, elle explique (homing ou $X).
        job = "".join(f"G1 X{i} S100\n" for i in range(40))
        engraver, connection, dialogs, _events = make_engraver(gcode=job, state=ms.ALARM)
        engraver.start_stream(job, lambda clean: None)
        engraver._lines_acked(30)
        engraver.end_stream(False)
        self.assertFalse(engraver.resume_job())
        self.assertEqual(dialogs.kinds(), ["warning"])
        connection.start_stream.assert_called_once()                # seulement l'envoi d'origine
        self.assertIsNotNone(engraver.resume_point)                 # le point de reprise est gardé

    def test_green_resume_button_resumes_the_interrupted_job(self):
        # Le cas vécu : après l'arrêt d'urgence et le déverrouillage, on clique sur le bouton vert « Reprise »
        # (F8) ; ~ n'y ferait rien, c'est le job interrompu qui repart. Pendant un envoi, il reste la reprise ~.
        job = "".join(f"G1 X{i} S100\n" for i in range(40))
        engraver, connection, dialogs, _events = make_engraver(gcode=job)
        connection.is_streaming.return_value = False
        engraver.start_stream(job, lambda clean: None)
        engraver._lines_acked(30)
        engraver.end_stream(False)
        engraver.resume()
        connection.resume.assert_not_called()
        self.assertEqual(connection.start_stream.call_count, 2)       # le job repris
        self.assertEqual(dialogs.kinds(), ["confirm_default_no"])
        connection.is_streaming.return_value = True                  # en pause pendant l'envoi repris
        engraver.resume()
        connection.resume.assert_called_once()

    def test_pause_and_resume_keys_do_nothing_when_disconnected(self):
        engraver, connection, dialogs, events = make_engraver(connected=False)
        engraver.pause()
        engraver.resume()
        connection.pause.assert_not_called()
        connection.resume.assert_not_called()
        engraver, connection, dialogs, events = make_engraver(state=ms.STREAMING)
        engraver.pause()
        connection.pause.assert_called_once()

    def test_repeat_sends_the_last_gcode_again(self):
        engraver, connection, dialogs, events = make_engraver(gcode="G0 X9\n")
        connection.last_sent_gcode = "G0 X1\n"
        engraver.repeat_last_job()
        self.assertEqual(events[0], ("gcode_restored", "G0 X1\n"))
        self.assertEqual(connection.start_stream.call_args[0][0], "G0 X1\n")

    def test_repeat_without_previous_job(self):
        engraver, connection, dialogs, events = make_engraver()
        connection.last_sent_gcode = None
        engraver.repeat_last_job()
        self.assertEqual((events, dialogs.calls), ([], []))

    def test_queue_streams_use_the_same_path(self):
        engraver, connection, dialogs, events = make_engraver()
        engraver.start_stream("G1 X2\n", print)
        engraver.end_stream(False)
        self.assertEqual(events, [("stream_starting", "G1 X2\n"), ("stream_ended", False)])
        self.assertEqual(dialogs.calls, [])


@unittest.skipIf(EngraverController is None, "PyQt6 non importable ici")
class ControlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_commands_need_a_connection(self):
        engraver, connection, dialogs, _ = make_engraver(connected=False)
        engraver.jog(1.0, 0.0, 3000)
        engraver.home()
        engraver.set_work_zero()
        engraver.frame()
        self.assertEqual(dialogs.kinds(), ["warning"] * 4)
        connection.run_commands.assert_not_called()
        connection.jog.assert_not_called()

    def test_nothing_is_sent_while_a_job_runs(self):
        """Pendant un job : déplacement, console, cadrage, homing, $$ et second job refusés, avec un message."""
        engraver, connection, dialogs, _ = make_engraver(state=ms.STREAMING)
        engraver.jog(1.0, 0.0, 3000)
        engraver.send_console_command("G0 X0 Y0")
        engraver.frame()
        engraver.home()
        engraver.read_settings()
        self.assertFalse(engraver.send_job())
        self.assertEqual(dialogs.kinds(), ["warning"] * 6)
        connection.run_commands.assert_not_called()
        connection.start_stream.assert_not_called()
        connection.send_command.assert_not_called()

    def test_frame_follows_the_image_position(self):
        geometry = JobParams(width_mm=40.0, height_mm=30.0, origin_pos=ORIGIN_CENTER, offset_x=100.0,
                             offset_y=80.0, speed_engrave=1000, power_engrave=30.0, laser_cmd="M4", s_max=1000)
        engraver, connection, _, _ = make_engraver(job_geometry=lambda: geometry, gcode="")
        engraver.frame()                                           # pas encore de G-Code : le cadre de l'image
        square = [(80.0, 65.0), (120.0, 65.0), (120.0, 95.0), (80.0, 95.0), (80.0, 65.0)]
        connection.run_commands.assert_called_once_with(commands.frame_commands([square], 5.0))   # 0,5 % de S1000

    def test_frame_follows_what_will_be_engraved(self):
        # G-Code d'une pièce en L : le rectangle l'englobe, le contour suit son creux.
        job = "G90\nM4 S0\nG0 X0 Y0\nG1 X20 Y0 S500 F1000\nG1 X20 Y6\nG1 X6 Y6\nG1 X6 Y20\nG1 X0 Y20\nG1 X0 Y0\nM5\n"
        engraver, connection, dialogs, _ = make_engraver(gcode=job)
        engraver.frame()
        sent = connection.run_commands.call_args[0][0]
        self.assertEqual(sent[1:4], ["G0 X0.000 Y0.000", "M3 S5", "G1 X20.000 Y0.000 F3000"])
        self.assertIn("G1 X20.000 Y20.000", sent)                       # coin du rectangle, hors de la pièce
        engraver.frame(contour=True)
        sent = connection.run_commands.call_args[0][0]
        self.assertNotIn("G1 X20.000 Y20.000", sent)                    # le contour rentre dans le creux
        self.assertEqual((sent[-1], sent.count("M3 S5")), ("M5", 1))
        engraver.grbl.update(frame_power_pct=2.0)                       # diode qui ne s'allume qu'à 2 %
        engraver.frame()
        self.assertIn("M3 S20", connection.run_commands.call_args[0][0])
        engraver, connection, dialogs, _ = make_engraver(gcode="")
        engraver.frame(contour=True)                                    # contour sans G-Code : le dire
        self.assertEqual(dialogs.kinds(), ["warning"])
        connection.run_commands.assert_not_called()

    def test_point_center_of_what_will_be_engraved(self):
        """« Centre de la gravure » : laser à 0,5 % immobile au centre (X et Y) de la pièce, 30 s au plus ; le clic
        suivant l'éteint."""
        job = "G90\nM4 S0\nG0 X0 Y0\nG1 X20 Y0 S500 F1000\nG1 X20 Y6\nG1 X6 Y6\nG1 X6 Y20\nG1 X0 Y20\nG1 X0 Y0\nM5\n"
        engraver, connection, _dialogs, events = make_engraver(gcode=job)
        engraver.point_center()
        connection.run_commands.assert_called_once_with(commands.point_commands(10.0, 10.0, 5.0))
        self.assertTrue(engraver.pointing)
        self.assertTrue(engraver._point_timer.isActive())
        self.assertEqual(engraver._point_timer.interval(), 30000)
        self.assertIn(("log", tr("laser.point_center_log").format(x=10.0, y=10.0, seconds=30)), events)
        engraver.point_center()                                        # second clic : éteint
        connection.point_off.assert_called_once_with()
        self.assertFalse(engraver.pointing or engraver._point_timer.isActive())

    def test_point_center_goes_off_after_30_s_and_retries_a_busy_link(self):
        engraver, connection, _dialogs, _events = make_engraver(gcode="G90\nM4\nG1 X10 Y0 S500 F1000\n")
        engraver.point_center()
        connection.point_off.return_value = False                      # commande précédente encore en cours
        connection.is_streaming.return_value = False
        engraver._point_timer.timeout.emit()                           # 30 s écoulées
        self.assertTrue(engraver.pointing)
        self.assertEqual(engraver._point_timer.interval(), 300)        # nouvel essai
        connection.point_off.return_value = True
        engraver._point_timer.timeout.emit()
        self.assertFalse(engraver.pointing)
        engraver.point_center()
        engraver.emergency_stop()                                      # le reset éteint le laser
        self.assertFalse(engraver.pointing or engraver._point_timer.isActive())

    def test_point_center_on_a_compagnon(self):
        engraver, connection, _dialogs, _events = make_engraver(gcode="G90\nM4\nG1 X10 Y0 S500 F1000\nG1 X10 Y4\n")
        connection.remote = object()
        engraver.point_center()
        connection.point_remote.assert_called_once_with(5.0, 2.0, 0.5)
        connection.run_commands.assert_not_called()
        self.assertTrue(engraver.pointing)

    def test_realtime_commands_are_logged(self):
        engraver, connection, _, events = make_engraver()
        engraver.pause()
        engraver.resume()
        engraver.reset()
        engraver.emergency_stop()
        self.assertEqual(connection.soft_reset.call_count, 2)
        self.assertEqual(len([e for e in events if e[0] == "log"]), 4)

    def test_unlock_only_when_connected(self):
        engraver, connection, _, _ = make_engraver(connected=False)
        engraver.unlock()
        connection.unlock.assert_not_called()

    def test_disconnect(self):
        engraver, connection, dialogs, events = make_engraver()
        engraver.toggle_connection()
        connection.disconnect.assert_called_once()
        self.assertIn("disconnected", events)

    def test_never_connects_to_an_engraver_busy_in_its_tab(self):
        """Gravure dans un onglet : le panneau reste libre pour une AUTRE graveuse, jamais pour celle-ci (deux
        liaisons sur le même port)."""
        engraver, connection, dialogs, _ = make_engraver(connected=False, selected_port=lambda: "/dev/ttyUSB0 - X")
        engraver.busy_ports = lambda: {"/dev/ttyUSB0"}
        engraver.toggle_connection()
        connection.connect.assert_not_called()
        self.assertEqual(dialogs.kinds(), ["warning"])
        engraver, connection, dialogs, _ = make_engraver(connected=False, selected_port=lambda: "/dev/ttyUSB1 - Y")
        engraver.busy_ports = lambda: {"/dev/ttyUSB0"}
        connection.connect.return_value = False
        engraver.toggle_connection()
        connection.connect.assert_called_once_with("/dev/ttyUSB1", 115200)

    def test_failed_connection_shows_an_error(self):
        engraver, connection, dialogs, _ = make_engraver(connected=False, selected_port=lambda: "/dev/ttyUSB9 - X")
        connection.connect.return_value = False
        engraver.toggle_connection()
        connection.connect.assert_called_once_with("/dev/ttyUSB9", 115200)
        self.assertEqual(dialogs.kinds(), ["error"])

    def test_connects_at_the_chosen_speed_and_remembers_it(self):
        from laser_studio.controllers.engraver import load_last_baudrate
        from laser_studio.core import preferences
        with preferences.in_memory():
            engraver, connection, _, _ = make_engraver(connected=False, selected_port=lambda: "COM4 - CH340",
                                                       selected_baudrate=lambda: 250000)
            engraver.grbl.read_settings = mock.Mock()
            engraver.check_grbl_settings = mock.Mock()
            connection.connect.return_value = True
            engraver.toggle_connection()
            connection.connect.assert_called_once_with("COM4", 250000)
            self.assertEqual(load_last_baudrate(), 250000)

    def test_no_port_selected(self):
        engraver, connection, dialogs, _ = make_engraver(connected=False)
        engraver.toggle_connection()
        self.assertEqual(dialogs.kinds(), ["warning"])
        connection.connect.assert_not_called()

    def test_reconnection_result_is_reported(self):
        connection = mock.Mock()
        dialogs = FakeDialogs()
        engraver = EngraverController(connection, GrblConfig(), dialogs)
        slot = connection.reconnected.connect.call_args[0][0]
        slot(True)
        slot(False)
        self.assertEqual(dialogs.kinds(), ["warning", "error"])
        self.assertIsNotNone(engraver)


@unittest.skipIf(EngraverController is None, "PyQt6 non importable ici")
class GrblSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_read_settings(self):
        engraver, connection, dialogs, _ = make_engraver()
        connection.send_command.return_value = "$22=1\n$32=1\nok\n"
        engraver.read_settings()
        connection.send_command.assert_called_once_with("$$")
        self.assertEqual(engraver.grbl.grbl_settings, "$22=1\n$32=1")

    def test_paused_engraver_is_not_reported_as_silent(self):
        """En pause (Hold), GRBL refuse $$ : pas de « ne répond pas », un conseil, et $$ relu après la reprise."""
        engraver, connection, dialogs, events = make_engraver()
        connection.read_settings.return_value = {}
        connection.last_state = "Hold"
        logs = []
        engraver.log.connect(logs.append)
        engraver.check_grbl_settings()
        self.assertEqual(dialogs.kinds(), [])
        self.assertIn(tr("laser.grbl_paused"), logs)
        connection.can.return_value = True
        connection.read_settings.return_value = {"$22": "1", "$32": "1"}
        with mock.patch("laser_studio.controllers.engraver.QTimer.singleShot",
                        side_effect=lambda _ms, slot: slot()):
            engraver.resume()
        self.assertFalse(engraver._settings_pending)
        self.assertEqual(dialogs.kinds(), [])

    def test_send_settings_asks_and_reports_errors(self):
        engraver, connection, dialogs, events = make_engraver()
        engraver.grbl.update(grbl_settings="$22=1\n$32=1\n")
        connection.send_command.side_effect = ["ok", "error:3"]
        engraver.send_settings()
        self.assertEqual(dialogs.kinds(), ["confirm_default_no", "warning"])
        self.assertEqual([c.args[0] for c in connection.send_command.call_args_list], ["$22=1", "$32=1"])

    def test_send_settings_refused(self):
        engraver, connection, dialogs, _ = make_engraver(dialogs=FakeDialogs(answer=False))
        engraver.grbl.update(grbl_settings="$22=1\n")
        engraver.send_settings()
        connection.send_command.assert_not_called()

    def test_export_then_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "grbl.txt")
            engraver, _, _, _ = make_engraver(dialogs=FakeDialogs(path=path))
            engraver.grbl.update(grbl_settings="$22=1\n$32=1")
            engraver.export_settings()
            engraver.grbl.update(grbl_settings="")
            engraver.import_settings()
            self.assertEqual(engraver.grbl.grbl_settings, "$22=1\n$32=1")


@unittest.skipIf(EngraverController is None, "PyQt6 non importable ici")
class SimulatedEngraverTests(unittest.TestCase):
    """Parcours complet avec le graveur GRBL simulé : connexion, réglages,
    homing, envoi d'un job jusqu'à sa fin."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50",
                                               "XDG_CONFIG_HOME": cls.tmp.name})
        cls.env.start()
        from job_fakes import start_memory_preferences
        start_memory_preferences(cls)           # la connexion retient le dernier port : jamais chez l'utilisateur

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.tmp.cleanup()

    def wait(self, condition, timeout=10.0):
        end = time.time() + timeout
        while not condition() and time.time() < end:
            self.app.processEvents()
            time.sleep(0.01)
        return condition()

    def test_connect_home_and_send_a_job(self):
        from laser_studio.controllers.machine_connection import MachineConnection
        from laser_common.grbl.simulator import SIMULATED_PORT
        connection = MachineConnection()
        dialogs = FakeDialogs()
        ports = []
        homing = []
        engraver = EngraverController(connection, GrblConfig(), dialogs,
                                      selected_port=lambda: ports[0][ports[1]] if ports else "",
                                      current_gcode=lambda: "G21\nG90\nM4 S0\nG1 X5 Y5 F3000 S100\nG0 X0 Y0\nM5\n",
                                      set_homing_available=lambda available, tip: homing.append(available) or False)
        engraver.ports_changed.connect(lambda labels, index: ports.extend([labels, index]))
        try:
            engraver.refresh_ports()
            self.assertTrue(ports[0][ports[1]].startswith(SIMULATED_PORT))
            engraver.toggle_connection()
            self.assertTrue(connection.is_connected())
            self.assertEqual(homing, [True])                      # le simulateur a le homing ($22=1)
            self.assertNotIn("warning", dialogs.kinds())          # mode laser actif ($32=1)
            engraver.home()
            self.assertTrue(self.wait(lambda: not connection.is_busy()))
            ended = []
            engraver.stream_ended.connect(ended.append)
            self.assertTrue(engraver.send_job())
            self.assertTrue(self.wait(lambda: ended), "le job ne s'est pas terminé")
            self.assertEqual(ended, [True])
            self.assertEqual(dialogs.kinds()[-1], "info")         # « Gravure terminée »
        finally:
            connection.shutdown()

    def test_job_with_homing_runs_on_an_engraver_without_homing(self):
        # Le cas vécu : G-Code généré avant la connexion avec « $H » (case cochée par défaut), graveur sans
        # homing ($22=0) : GRBL refusait le $H (error:5) et le job s'arrêtait dès le début.
        from laser_studio.controllers.machine_connection import MachineConnection
        connection = MachineConnection()
        dialogs = FakeDialogs()
        ports, logs = [], []
        engraver = EngraverController(connection, GrblConfig(), dialogs,
                                      selected_port=lambda: ports[0][ports[1]] if ports else "",
                                      current_gcode=lambda: "G21\nG90\n$H\nM4 S0\nG1 X5 Y5 F3000 S100\nM5\n",
                                      set_homing_available=lambda available, tip: False)
        engraver.ports_changed.connect(lambda labels, index: ports.extend([labels, index]))
        engraver.log.connect(logs.append)
        try:
            engraver.refresh_ports()
            engraver.toggle_connection()
            engraver.send_console_command("$22=0")                   # machine sans homing
            self.assertTrue(self.wait(lambda: not connection.is_busy()))
            engraver.check_grbl_settings()                            # comme à la connexion
            ended = []
            engraver.stream_ended.connect(ended.append)
            self.assertTrue(engraver.send_job())
            self.assertTrue(self.wait(lambda: ended), "le job ne s'est pas terminé")
            self.assertEqual(ended, [True])                           # jusqu'au bout, sans error:5
            self.assertIn(tr("laser.homing_skipped_log"), logs)
        finally:
            connection.shutdown()


# Gravure qu'on interrompt (arrêt d'urgence, alarme, coupure) : assez longue (≈ 40 s au graveur simulé) pour
# être toujours en cours au moment de l'incident, même quand la fenêtre met du temps à afficher une page. Avec
# 400 lignes, elle finissait parfois avant le clic et le test échouait selon les tests lancés avant lui.
# Elle avance lentement (F300) : le simulateur n'avance son horloge que lorsqu'on lui parle, et à la vitesse 50
# un déplacement de 1 mm à F3000 ne dure que 0,4 ms réelles. Si le thread d'envoi était retardé de 30 ms (machine
# chargée, CI), le planificateur était vide au moment du reset : GRBL « Idle », donc pas d'alarme, et le test
# d'arrêt d'urgence échouait de temps en temps. À F300 il tient plus de 100 ms de retard.
LONG_JOB = "G21\nG90\nM4 S0\n" + "".join(f"G1 X{i % 50} Y{(i // 50) % 100} F300 S300\n" for i in range(4000)) + "M5\n"

@unittest.skipIf(EngraverController is None, "PyQt6 non importable ici")
class SimulatedWindowTests(unittest.TestCase):
    """Le même parcours dans la fenêtre : boutons, suivi d'envoi, aperçu 2D."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"LASER_STUDIO_SIMULATION": "50", "XDG_CONFIG_HOME": cls.tmp.name,
                                               "XDG_DATA_HOME": cls.tmp.name})
        cls.env.start()
        from laser_studio.ui.app import main_window
        cls.app = QApplication.instance() or QApplication([])
        from job_fakes import start_memory_preferences
        start_memory_preferences(cls)           # rien d'écrit dans les réglages de l'utilisateur
        cls.win = main_window.FullLaserStudio()
        cls.win.grbl.update(countdown_s=0)      # pas de compte à rebours (ni de bips) pendant les tests

    @classmethod
    def tearDownClass(cls):
        # La fenêtre n'est pas fermée : closeEvent demande s'il faut enregistrer le projet.
        cls.win.connection.shutdown()
        cls.win.follows.shutdown()
        cls.env.stop()
        cls.tmp.cleanup()

    def wait(self, condition, timeout=10.0):
        end = time.time() + timeout
        while not condition() and time.time() < end:
            self.app.processEvents()
            time.sleep(0.01)
        return condition()

    def close_follow_tab(self, follow):
        """Croix de l'onglet de suivi de `follow` (la liaison série revient au panneau s'il est libre)."""
        view = self.win.main_tabs_view
        index = next(i for i in range(view.count()) if getattr(view.widget(i), "machine_label", None) == follow.label)
        view.tabCloseRequested.emit(index)

    def test_connect_and_send_from_the_panels(self):
        from PyQt6.QtWidgets import QMessageBox
        from laser_common.grbl.simulator import SIMULATED_PORT
        win, panel = self.win, self.win.machine_panel
        yes = QMessageBox.StandardButton.Yes
        with mock.patch.object(QMessageBox, "question", return_value=yes), \
                mock.patch.object(QMessageBox, "warning", return_value=yes), \
                mock.patch.object(QMessageBox, "information"):
            panel.connection_panel.refresh_requested.emit()
            self.assertTrue(panel.connection_panel.selected_port().startswith(SIMULATED_PORT))
            panel.connection_panel.connect_requested.emit()
            self.assertTrue(win.connection.is_connected())
            self.assertTrue(panel.jog_panel.isEnabled())                    # commandes déverrouillées
            win.tab_console_gcode.set_gcode("G21\nG90\nM4 S0\nG1 X5 Y5 F3000 S100\nG0 X0 Y0\nM5\n")
            stop = win.header.emergency_button
            self.assertFalse(stop.isHidden())                               # en-tête : graveur connecté
            self.assertTrue(win.app_actions.emergency_stop.isEnabled())     # F9 : graveur connecté
            panel.jog_panel.send_job_requested.emit()
            # La gravure part dans son onglet de suivi, avec le port ouvert ; le panneau est libre.
            (follow,) = win.follows.follows
            tab = win.main_tabs_view.currentWidget()
            self.assertEqual(tab.machine_label, follow.label)
            self.assertFalse(win.connection.is_connected())
            self.assertFalse(stop.isHidden())                               # arrêt d'urgence dans l'en-tête
            # Panneau libre pour une autre graveuse, pas pour celle-ci : grisée dans la liste des ports.
            model = panel.connection_panel.ports_combo.model()
            busy = [model.item(row) for row in range(model.rowCount())
                    if model.item(row).text().startswith(SIMULATED_PORT)]
            self.assertTrue(busy and not any(item.isEnabled() for item in busy))
            self.assertTrue(win.app_actions.emergency_stop.isEnabled())
            self.assertTrue(self.wait(lambda: follow.state == "finished"), "le job ne s'est pas terminé")
        self.assertTrue(stop.isHidden())                                  # gravure finie, panneau sans port
        self.assertEqual(tab.progress_bar.value(), 100)
        self.assertEqual(tab.preview.burn.done, len(tab.preview.burn.segments))   # tout est rouge
        self.close_follow_tab(follow)
        self.assertTrue(win.connection.is_connected())                    # le port revient au panneau
        self.assertTrue(panel.connection_panel.selected_port().startswith(SIMULATED_PORT))
        panel.connection_panel.connect_requested.emit()                   # déconnexion
        self.assertFalse(win.connection.is_connected())

    def test_the_queue_runs_in_one_engraving_tab(self):
        """File d'attente de 3 jobs : un seul onglet de gravure pour toute la file, qui montre le job et sa place ;
        la graveuse reste occupée (grisée) jusqu'à la fin, puis la file se vide."""
        from PyQt6.QtWidgets import QMessageBox
        from laser_common.grbl.simulator import SIMULATED_PORT
        win, panel = self.win, self.win.machine_panel
        yes = QMessageBox.StandardButton.Yes
        job = "G21\nG90\nM4 S0\n" + "".join(f"G1 X{i % 20} Y{i // 20} F600 S300\n" for i in range(60)) + "M5\n"
        with mock.patch.object(QMessageBox, "question", return_value=yes), \
                mock.patch.object(QMessageBox, "warning", return_value=yes), \
                mock.patch.object(QMessageBox, "information") as information:
            panel.connection_panel.refresh_requested.emit()
            panel.connection_panel.connect_requested.emit()
            self.assertTrue(win.connection.is_connected())
            win.tab_console_gcode.set_gcode(job)
            for _ in range(3):
                win.job_queue.add_current_gcode()
            win.job_queue.run()
            (follow,) = win.follows.follows
            tab = win.main_tabs_view.currentWidget()
            self.assertEqual(tab.machine_label, follow.label)
            self.assertFalse(win.connection.is_connected())
            self.assertIn("1/3", tab.queue_label.text())
            bar = win.statusBar().machine_label.text()                   # panneau libre : pas « déconnecté »
            self.assertIn(tr("status.engravings_one"), bar)
            self.assertTrue(self.wait(lambda: follow.index == 1, 30))
            self.assertIn("2/3", tab.queue_label.text())
            self.assertIn("2/3", win.main_tabs_view.tabText(win.main_tabs_view.indexOf(tab)))
            model = panel.connection_panel.ports_combo.model()
            busy = [model.item(row) for row in range(model.rowCount())
                    if model.item(row).text().startswith(SIMULATED_PORT)]
            self.assertTrue(busy and not any(item.isEnabled() for item in busy))    # grisée pendant la file
            self.assertTrue(self.wait(lambda: follow.state == "finished", 30))
            self.assertEqual((len(win.follows.follows), follow.index), (1, 2))
            self.assertTrue(self.wait(lambda: information.called))
            self.assertEqual(win.job_queue.jobs, [])                       # file vidée à la fin propre
            self.close_follow_tab(follow)
            self.assertTrue(win.connection.is_connected())                  # le port revient au panneau
        panel.connection_panel.connect_requested.emit()
        self.assertTrue(self.wait(lambda: not win.connection.is_connected()))

    def test_first_steps_with_the_simulated_engraver(self):
        # Aide › Premiers pas : catalogue, connexion, homing et cadrage, chaque étape cochée quand elle est faite.
        from PyQt6.QtWidgets import QMessageBox
        from laser_studio.ui.dialogs.first_steps import FirstStepsDialog
        from laser_studio.ui.dialogs.machine_catalog import MachineCatalogDialog
        win = self.win
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes), \
                mock.patch.object(QMessageBox, "warning"), mock.patch.object(QMessageBox, "information"):
            win.app_actions.first_steps.trigger()
            dialog = win.findChild(FirstStepsDialog)
            self.addCleanup(dialog.close)
            dialog.buttons["machine"].click()
            (catalog,) = [w for w in QApplication.topLevelWidgets()
                          if isinstance(w, MachineCatalogDialog) and w.isVisible()]   # le catalogue s'ouvre
            catalog.close()
            dialog.buttons["connect"].click()
            self.assertTrue(self.wait(lambda: win.connection.is_connected()))
            dialog.buttons["connect"].click()                               # déjà connecté : ne déconnecte pas
            self.assertTrue(win.connection.is_connected())
            dialog.buttons["home"].click()
            self.assertTrue(self.wait(lambda: win.first_steps.done()["home"]))
            self.assertTrue(self.wait(lambda: win.connection.state == ms.READY))
            dialog.buttons["frame"].click()
            self.assertEqual(win.first_steps.done(), dict.fromkeys(win.first_steps.done(), True))
            self.assertEqual(dialog.states["home"].text(), tr("first_steps.done"))
            self.wait(lambda: win.connection.state == ms.READY)
        win.engraver.toggle_connection()                                    # déconnexion

    def test_header_emergency_stop_stops_the_engraving_like_f9(self):
        """Un clic sur le bouton de l'en-tête, sur n'importe quelle page : la gravure de l'onglet de suivi s'arrête
        (interrompue, GRBL en alarme), puis une gravure envoyée par le panneau lui-même."""
        from PyQt6.QtWidgets import QMessageBox
        win, panel = self.win, self.win.machine_panel
        stop = win.header.emergency_button
        yes = QMessageBox.StandardButton.Yes
        job = LONG_JOB
        with mock.patch.object(QMessageBox, "question", return_value=yes), \
                mock.patch.object(QMessageBox, "warning", return_value=yes), \
                mock.patch.object(QMessageBox, "information"):
            self.assertTrue(stop.isHidden())                                # aucun graveur connecté
            panel.connection_panel.refresh_requested.emit()
            panel.connection_panel.connect_requested.emit()
            self.assertFalse(stop.isHidden())
            win.tab_console_gcode.set_gcode(job)
            panel.jog_panel.send_job_requested.emit()
            (follow,) = win.follows.follows                                # gravure dans son onglet de suivi
            self.assertTrue(self.wait(lambda: follow.acked > 40))
            win.tabs.show(win.tab_vector_editor)                            # depuis « Préparer »
            self.assertFalse(stop.isHidden())
            pause = win.header.pause_button                                 # Pause de l'en-tête, un clic
            self.assertTrue(self.wait(lambda: not pause.isHidden() and pause.text() == tr("launch.pause")))
            pause.click()
            self.assertTrue(self.wait(lambda: follow.state == "paused" and pause.text() == tr("launch.resume")))
            pause.click()
            self.assertTrue(self.wait(lambda: follow.state == "running" and pause.text() == tr("launch.pause")))
            self.assertTrue(follow.active)                                  # gravure toujours en cours
            with engraving_in_motion(follow.connection, self.wait):
                stop.click()                                                # un seul clic
            self.assertTrue(self.wait(lambda: not follow.active))
            self.close_follow_tab(follow)
            self.assertTrue(self.wait(lambda: win.connection.state == ms.ALARM))
            win.engraver.unlock()
            self.assertTrue(self.wait(lambda: win.connection.state == ms.READY))
            win.connection.pause_status_poll()
            win.engraver.start_stream(job, lambda ok: None)                 # gravure sur le port du panneau
            self.assertTrue(self.wait(lambda: win.connection.is_streaming()))
            stop.click()
            self.assertTrue(self.wait(lambda: not win.connection.is_streaming()))
            win.connection.resume_status_poll()
            self.assertTrue(self.wait(lambda: win.connection.state in (ms.ALARM, ms.READY)))
            if win.connection.state == ms.ALARM:                            # reset en mouvement : alarme
                win.engraver.unlock()
                self.assertTrue(self.wait(lambda: win.connection.state == ms.READY))
        panel.connection_panel.connect_requested.emit()                     # déconnexion
        self.assertTrue(self.wait(lambda: stop.isHidden()))

    def test_cable_cut_in_a_follow_tab_then_resume_from_graver(self):
        """Coupure USB pendant une gravure suivie : le port se rouvre dans l'onglet, « Reprendre depuis Graver »
        rend le graveur au panneau avec son point de reprise, et le bloc Lancement mène à l'Origine (obligatoire,
        $22 gardé du passage dans l'onglet), puis à « Reprendre le job » (F8)."""
        from PyQt6.QtWidgets import QMessageBox
        from laser_studio.models import launch_step as ls
        from laser_studio.ui.tabs.preview_2d import launch_box
        win, panel = self.win, self.win.machine_panel
        launch, box = win.launch, win.launch_box
        yes = QMessageBox.StandardButton.Yes
        with mock.patch.object(QMessageBox, "question", return_value=yes), \
                mock.patch.object(QMessageBox, "warning", return_value=yes), \
                mock.patch.object(QMessageBox, "information"):
            panel.connection_panel.refresh_requested.emit()
            panel.connection_panel.connect_requested.emit()
            self.assertTrue(self.wait(lambda: win.engraver.homing_supported is True))
            win.engraver.home()
            self.assertTrue(self.wait(lambda: win.connection.homed and win.connection.state == ms.READY))
            job = LONG_JOB
            win.tab_console_gcode.set_gcode(job)
            panel.jog_panel.send_job_requested.emit()
            (follow,) = win.follows.follows                                # gravure dans son onglet de suivi
            tab = win.main_tabs_view.currentWidget()
            self.assertTrue(self.wait(lambda: follow.acked > 40))
            self.assertTrue(tab.resume_in_panel_button.isHidden())          # en cours : rien à reprendre
            self.assertTrue(follow.active)                                  # gravure toujours en cours
            follow.connection.usb.ser.write = mock.Mock(side_effect=OSError("câble débranché"))
            self.assertTrue(self.wait(lambda: follow.state == "interrupted"))
            reopened = follow.connection
            self.assertTrue(self.wait(lambda: reopened.state == ms.READY and not reopened.homed, 30))  # port rouvert
            self.assertFalse(tab.resume_in_panel_button.isHidden())
            tab.resume_in_panel_button.click()
            self.assertEqual(win.follows.follows, [])                       # onglet fermé, port rendu
            self.assertIs(win.main_tabs_view.currentWidget(), win.tab_vector_2d)
            self.assertTrue(win.connection.is_connected())
            self.assertIsNotNone(win.engraver.resume_point)
            self.assertTrue(self.wait(lambda: launch.step == ls.HOME))      # origine perdue à la coupure
            self.assertTrue(box.skip_home_button.isHidden())               # et obligatoire
            self.assertTrue(self.wait(box.button.isEnabled))                # délai du changement de rôle
            box.button.click()
            self.assertTrue(self.wait(lambda: launch.step == ls.RESUME_JOB))
            self.assertTrue(self.wait(lambda: box.button.isEnabled(), launch_box.LAUNCH_GUARD_MS / 1000 + 2))
            box.button.click()                                              # F8
            # La reprise part dans un nouvel onglet de gravure ; le panneau est libre.
            self.assertTrue(self.wait(lambda: len(win.follows.follows) == 1), "la reprise n'est pas partie")
            (resumed,) = win.follows.follows
            self.assertFalse(win.connection.is_connected())
            self.assertIsNone(win.engraver.resume_point)                    # une seule reprise
            self.assertTrue(self.wait(lambda: resumed.acked > follow.acked + 5))
            with engraving_in_motion(resumed.connection, self.wait):
                win.header.emergency_button.click()
            self.assertTrue(self.wait(lambda: not resumed.active))
            self.close_follow_tab(resumed)
            self.assertTrue(self.wait(lambda: win.connection.state == ms.ALARM))
            win.engraver.unlock()
            self.assertTrue(self.wait(lambda: win.connection.state == ms.READY))   # le graveur suivant part de là
        panel.connection_panel.connect_requested.emit()                     # déconnexion
        self.assertTrue(self.wait(lambda: not win.connection.is_connected()))

    def test_resume_from_graver_is_refused_while_the_panel_holds_another_engraver(self):
        from laser_studio.i18n import tr
        win = self.win
        follow, tab = mock.Mock(), mock.Mock()
        with mock.patch.object(win.connection, "is_connected", return_value=True), \
                mock.patch.object(win.dialogs, "warning") as warning, mock.patch.object(win.tabs, "close") as close:
            win.resume_followed_job(tab, follow)
        close.assert_not_called()                                           # la croix perdrait le job
        self.assertEqual(warning.call_args[0][1], tr("follow.resume_panel_busy"))

    def test_resume_after_an_emergency_stop(self):
        # Le cas vécu : arrêt d'urgence en pleine gravure, alarme, déverrouillage, puis « Reprendre ».
        from PyQt6.QtWidgets import QMessageBox
        win, panel = self.win, self.win.machine_panel
        resume = panel.job_actions_panel.buttons["resume"]
        yes = QMessageBox.StandardButton.Yes
        with mock.patch.object(QMessageBox, "question", return_value=yes), \
                mock.patch.object(QMessageBox, "warning", return_value=yes) as warning, \
                mock.patch.object(QMessageBox, "information"):
            panel.connection_panel.refresh_requested.emit()
            panel.connection_panel.connect_requested.emit()
            job = LONG_JOB
            win.tab_console_gcode.set_gcode(job)
            panel.jog_panel.send_job_requested.emit()
            (follow,) = win.follows.follows                                # gravure dans son onglet de suivi
            self.assertTrue(self.wait(lambda: follow.acked > 40))
            self.assertTrue(follow.active)                                  # gravure toujours en cours
            with engraving_in_motion(follow.connection, self.wait):
                win.app_actions.emergency_stop.trigger()                   # F9
            self.assertTrue(self.wait(lambda: not follow.active))
            self.close_follow_tab(follow)                                   # le port revient au panneau
            self.assertTrue(self.wait(lambda: win.connection.state == ms.ALARM))
            self.assertTrue(self.wait(lambda: resume.isEnabled()))          # cliquable en alarme : il explique
            warning.reset_mock()
            resume.click()
            self.assertIn("homing", warning.call_args[0][2])
            self.assertFalse(win.connection.is_streaming())
            win.engraver.unlock()
            self.assertTrue(self.wait(lambda: win.connection.state == ms.READY and resume.isEnabled()))
            entries = len(win.job_history.entries())
            stopped_at = follow.acked
            panel.jog_panel.resume_requested.emit()                          # bouton vert « Reprise » (F8)
            # La reprise part dans un nouvel onglet de gravure, le panneau repart libre.
            self.assertTrue(self.wait(lambda: len(win.follows.follows) == 1), "la reprise n'est pas partie")
            (resumed,) = win.follows.follows
            tab = win.main_tabs_view.currentWidget()
            self.assertEqual(tab.machine_label, resumed.label)
            self.assertFalse(win.connection.is_connected())
            self.assertIsNone(win.engraver.resume_point)                    # une seule reprise
            self.assertFalse(resume.isEnabled())
            first_lines = resumed.connection.streamer.lines[:4]
            self.assertEqual(first_lines[:3], ["G21", "M5", "G90"])
            self.assertTrue(first_lines[3].startswith("G0 X"))                # retour, laser éteint, au point d'arrêt
            # L'onglet garde le job entier ; le tracé déjà gravé y est tout de suite, puis avance jusqu'à la fin.
            self.assertEqual(resumed.gcode_text, job)
            self.assertTrue(0 < resumed.acked < stopped_at)                  # reprise un peu avant l'arrêt
            already = resumed.acked
            self.assertTrue(self.wait(lambda: resumed.acked > already))     # avancement en lignes du job entier
            self.assertEqual(tab.progress_bar.value(), int(100 * resumed.acked / resumed.total))
            resumed.connection.usb.ser.speed = 5000                   # la fin de la reprise n'a rien à tester : vite
            self.assertTrue(self.wait(lambda: resumed.state == "finished", 60), "la reprise ne s'est pas terminée")
            self.assertEqual(tab.progress_bar.value(), 100)
            self.assertEqual(tab.preview.burn.done, len(tab.preview.burn.segments))   # tout est rouge
            self.assertTrue(self.wait(lambda: len(win.job_history.entries()) == entries + 1))
            entry = win.job_history.entries()[-1]
            self.assertEqual((entry["result"], entry["resumed_from_line"] > already), ("done", True))
            self.close_follow_tab(resumed)
            self.assertTrue(win.connection.is_connected())                  # le port revient au panneau
            self.assertIsNone(win.engraver.resume_point)                    # fin propre : rien à reprendre
        panel.connection_panel.connect_requested.emit()


if __name__ == "__main__":
    unittest.main()
