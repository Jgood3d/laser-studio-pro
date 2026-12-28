"""Still laser at low power to focus (Tools menu): power never above 5 %, laser never left on."""
import unittest
from unittest import mock

import support
from laser_common.grbl import commands
from laser_studio.controllers import engraver as engraver_module
from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms
from laser_studio.models.grbl import GrblConfig
from laser_studio.ui.app.menu.actions import AppActions
from laser_studio.ui.settings.grbl_config.page import GrblConfigPage
from test_engraver_controller import make_engraver


class FocusLaserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def lit(self, accept=True, **kw):
        """Engraver whose focusing laser was just asked for, and its connection, dialogs, on / off signals."""
        engraver, connection, dialogs, _events = make_engraver(**kw)
        dialogs.confirm_default_no = mock.Mock(return_value=accept)
        states = []
        engraver.pointing_changed.connect(states.append)
        engraver.toggle_focus_laser()
        return engraver, connection, dialogs, states

    def test_the_laser_lights_where_the_head_is(self):
        self.assertEqual(commands.focus_commands(30), [
            "G21", "G91", "M3 S30", "G1 X0.100 F3000", "G1 X-0.100", "G90"])
        engraver, connection, dialogs, states = self.lit()
        connection.run_commands.assert_called_once_with(commands.focus_commands(30.0))      # 3 % of S1000
        self.assertEqual(engraver._point_timer.interval(), 30000)
        engraver.toggle_focus_laser()                                                       # second click: off
        connection.point_off.assert_called_once_with()
        self.assertEqual((states[0], states[-1], engraver.pointing), (True, False, False))
        engraver.toggle_focus_laser()
        self.assertEqual(dialogs.confirm_default_no.call_count, 1)                          # warned once

    def test_nothing_is_lit_without_consent_nor_engraver(self):
        for engraver, connection, _dialogs, states in (self.lit(accept=False), self.lit(connected=False),
                                                       self.lit(state=ms.STREAMING)):
            connection.run_commands.assert_not_called()
            self.assertFalse(engraver.pointing)
            self.assertEqual(states, [False])                                               # button unticked again

    def test_power_never_exceeds_five_percent(self):
        grbl = GrblConfig()
        self.assertEqual(grbl.focus_power_pct, 3.0)
        for value, kept in ((80, 5.0), (-1, 0.1), (float("nan"), 0.1), (4, 4.0)):
            grbl.apply_profile({"focus_power_pct": value})
            self.assertEqual(grbl.focus_power_pct, kept)
        page = GrblConfigPage()
        self.addCleanup(page.deleteLater)
        page.bind_settings(grbl)
        page.focus_power_spin.setValue(50)
        self.assertEqual((page.focus_power_spin.value(), grbl.focus_power_pct), (5.0, 5.0))

    def test_power_follows_the_real_maximum_of_the_machine(self):
        """S-Max left at 1000 on a machine whose $30 is 255: 3 % would have been 12 %."""
        engraver, connection, dialogs, _events = make_engraver()
        dialogs.confirm_default_no = lambda *_: True
        for smax, power in (("255", 7.65), ("abc", 30.0), ("0", 30.0)):
            connection.read_settings.return_value = {"$22": "1", "$30": smax, "$32": "1"}
            engraver.check_grbl_settings()
            connection.run_commands.reset_mock()
            engraver.toggle_focus_laser()
            connection.run_commands.assert_called_once_with(commands.focus_commands(power))
            engraver.toggle_focus_laser()

    def test_a_move_switches_the_laser_off_first(self):
        for move in ("home", "set_work_zero", "go_to_work_zero"):
            engraver, connection, _dialogs, _states = self.lit()
            connection.run_commands.reset_mock()
            with mock.patch.object(engraver_module.QTimer, "singleShot") as later:
                getattr(engraver, move)()
                connection.point_off.assert_called_once_with()
                connection.home.assert_not_called()
                connection.run_commands.assert_not_called()
                later.call_args[0][1]()                                                     # the laser is off
            self.assertEqual(connection.home.call_count + connection.run_commands.call_count, 1, move)
        engraver, connection, _dialogs, _states = self.lit()
        with mock.patch.object(engraver_module.QTimer, "singleShot") as later:
            engraver.jog(5.0, 0.0, 3000)
            connection.jog.assert_not_called()
            later.call_args[0][1]()
        connection.jog.assert_called_once_with(5.0, 0.0, 3000)

    def test_leaving_switches_the_laser_off(self):
        engraver, connection, _dialogs, _states = self.lit()
        connection.send_command.return_value = "ok"
        engraver.toggle_connection()                                                        # disconnection
        self.assertEqual([c[0] for c in connection.method_calls if c[0] in ("send_command", "disconnect")],
                         ["send_command", "disconnect"])
        connection.soft_reset.assert_not_called()
        for failure in ({"return_value": ""}, {"side_effect": OSError}):                    # no answer: reset
            engraver, connection, _dialogs, _states = self.lit()
            connection.send_command.configure_mock(**failure)
            engraver.laser_off_before_leaving()
            connection.soft_reset.assert_called_once_with()
            self.assertFalse(engraver.pointing)

    def test_on_a_compagnon(self):
        engraver, connection, dialogs, _events = make_engraver()
        dialogs.confirm_default_no = lambda *_: True
        connection.remote = object()
        engraver.toggle_focus_laser()                                                       # position unknown
        connection.point_remote.assert_not_called()
        engraver._status_updated("Idle", 20.0, 10.0, 0.0)
        engraver.toggle_focus_laser()
        connection.point_remote.assert_called_once_with(20.1, 10.0, 3.0)
        connection.run_commands.assert_not_called()

    def test_the_button_says_what_it_does(self):
        actions = AppActions()
        self.addCleanup(actions.deleteLater)
        asked = []
        actions.focus_laser_requested.connect(lambda: asked.append(1))
        actions.focus_laser.trigger()
        self.assertEqual(asked, [1])
        for on, key in ((True, "menu.tools.focus_laser_off"), (False, "menu.tools.focus_laser")):
            actions.set_focus_laser_on(on)
            self.assertEqual((actions.focus_laser.isChecked(), actions.focus_laser.text()), (on, tr(key)))


if __name__ == "__main__":
    unittest.main()
