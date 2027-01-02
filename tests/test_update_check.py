"""Annonce des nouvelles versions du logiciel (core/update_check.py, controllers/app_update.py), sans réseau. Celle
des nouveaux modèles est dans test_library_update.py."""
import time
import unittest
import urllib.error
from unittest import mock

import support
from job_fakes import memory_preferences

from laser_studio.core import update_check

try:
    from laser_studio.controllers import app_update
    from laser_studio.ui.settings.appearance import AppearancePage
    from laser_studio.ui.widgets.notice_bar import NoticeBar
except ImportError:  # PyQt6 missing
    app_update = None


class Response:
    """Réponse de GitHub après redirection vers `url`."""

    def __init__(self, url):
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def geturl(self):
        return self.url


@unittest.skipIf(app_update is None, "PyQt6 non importable ici")
class UpdateCase(unittest.TestCase):
    def setUp(self):
        self.app = support.qapp()
        memory_preferences(self)
        patch = mock.patch.object(update_check, "_active", True)
        patch.start()
        self.addCleanup(patch.stop)


class WhenToAskTests(UpdateCase):
    def test_once_a_day(self):
        self.assertTrue(update_check.due("app", 1_000_000))
        update_check.remember("app", "3.1.0", 1_000_000)
        self.assertFalse(update_check.due("app", 1_000_000 + update_check.DAY_S - 1))
        self.assertTrue(update_check.due("app", 1_000_000 + update_check.DAY_S))
        self.assertTrue(update_check.due("app", 999_000))               # clock put right since
        self.assertTrue(update_check.due("library", 1_000_000))         # each subject has its own day
        self.assertEqual((update_check.last_answer("app"), update_check.last_answer("library")), ("3.1.0", None))

    def test_only_the_real_application_and_only_if_wanted(self):
        self.assertTrue(update_check.allowed())
        update_check.set_enabled(False)
        self.assertFalse(update_check.allowed())
        update_check.set_enabled(True)
        with mock.patch.object(update_check, "_active", False):
            self.assertFalse(update_check.allowed())


class LatestVersionTests(UpdateCase):
    def test_version_read_in_the_address(self):
        base = "https://github.com/Jgood3d/laser-studio-pro/releases"
        for end, expected in (("/tag/v3.1.0", "3.1.0"), ("/tag/bibliotheque-dev", None), ("", None)):
            self.assertEqual(app_update.latest_version(lambda url, timeout, end=end: Response(base + end)), expected)

    def test_numbers_are_compared_as_numbers(self):
        newer = app_update.is_newer
        self.assertTrue(newer("3.0.10", "3.0.9") and newer("3.1.0", "3.0.9-dev"))
        for version in ("3.0.9", "3.0.8", None, "x"):
            self.assertFalse(newer(version, "3.0.9"), version)


class MessageTests(UpdateCase):
    def controller(self, fetch):
        self.bar, self.opened = NoticeBar("Voir"), []
        self.addCleanup(self.bar.deleteLater)
        controller = app_update.AppUpdateController(self.bar, lambda: self.opened.append(1), fetch, "3.0.9")
        self.addCleanup(controller.deleteLater)
        return controller

    def run_to_the_end(self, controller):
        controller.start()
        deadline = time.monotonic() + 20
        while controller._call.busy() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertFalse(controller._call.busy())

    def test_new_version_told_then_closed_for_good(self):
        fetch = mock.Mock(return_value="3.1.0")
        self.run_to_the_end(self.controller(fetch))
        self.assertFalse(self.bar.isHidden())
        self.assertIn("3.1.0", self.bar.label.text())
        self.bar.action_button.click()
        self.assertEqual((self.opened, self.bar.isHidden()), ([1], False))
        self.run_to_the_end(self.controller(fetch))                 # same day: told again, not asked again
        self.assertEqual((fetch.call_count, self.bar.isHidden()), (1, False))
        self.bar.close_button.click()
        self.assertTrue(self.bar.isHidden())
        self.run_to_the_end(self.controller(fetch))
        self.assertTrue(self.bar.isHidden())
        update_check.remember("app", "3.2.0")                       # the next version is told
        self.run_to_the_end(self.controller(fetch))
        self.assertFalse(self.bar.isHidden())

    def test_nothing_when_up_to_date_or_turned_off(self):
        self.run_to_the_end(self.controller(lambda: "3.0.9"))
        self.assertTrue(self.bar.isHidden())
        update_check.remember("app", "3.1.0")
        update_check.set_enabled(False)
        fetch = mock.Mock()
        self.run_to_the_end(self.controller(fetch))
        self.assertTrue(self.bar.isHidden())
        fetch.assert_not_called()

    def test_without_connection_nothing_is_shown_and_it_asks_again_next_time(self):
        fetch = mock.Mock(side_effect=urllib.error.URLError("pas de réseau"))
        self.run_to_the_end(self.controller(fetch))
        self.assertTrue(self.bar.isHidden())
        self.assertTrue(update_check.due("app"))

    def test_box_of_the_settings(self):
        page = AppearancePage({}, {}, updates=update_check)
        self.addCleanup(page.deleteLater)
        self.assertTrue(page.updates_check.isChecked())
        page.updates_check.click()
        self.assertFalse(update_check.enabled())


if __name__ == "__main__":
    unittest.main()
