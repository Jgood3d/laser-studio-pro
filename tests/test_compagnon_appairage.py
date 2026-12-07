"""Appairage de Laser Studio Compagnon dans Laser Studio (lot 4b) : adresse saisie, contrôleur (recherche,
empreinte, appairage, oubli, erreurs traduites), page des Paramètres (le code n'est saisissable qu'après
l'empreinte) et branchement des deux. Travail « en arrière-plan » exécuté sur place : résultats déterministes."""
import os
import sys
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.compagnon import known
from laser_studio.compagnon.client import CompagnonError
from laser_studio.core.preferences import MemoryStore, Preferences

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.compagnon import CompagnonController, parse_address
    from laser_studio.i18n import tr
    from laser_studio.ui.settings.compagnon_page import CompagnonPage
except ImportError:  # PyQt6 absent
    CompagnonController = None

FINGERPRINT = "AB:CD:EF"
ATELIER = {"id": "abc", "name": "Atelier", "host": "192.168.1.20", "port": 8443}


class FakeClient:
    """Client du Compagnon : `pair` réussit avec le code 123456, échoue sinon."""

    def __init__(self, host, port, fingerprint, token=None):
        self.host, self.port, self.fingerprint = host, port, fingerprint
        self.token = token

    def machines(self):
        return [{"id": "m1", "name": "Phecda"}]

    def cameras(self):
        return [{"id": "0", "name": "Webcam"}]

    def discover(self):
        return {"id": "abc", "name": "Atelier"}

    def power(self, action):
        if self.token == "operateur":
            raise CompagnonError("http_error", "Forbidden", 403)
        if self.token == "occupe":
            raise CompagnonError("job_running", "Gravure en cours", 409)
        return {"action": action}

    def pair(self, code, client_name):
        if code != "123456":
            raise CompagnonError("pairing_refused", "code faux", 403)
        self.token = "jeton"
        return {"token": self.token}


class Dialogs:
    def __init__(self, answer):
        self.answer = answer

    def confirm_default_no(self, _title, _text):
        return self.answer


@unittest.skipIf(CompagnonController is None, "PyQt6 absent")
class AppairageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.prefs = Preferences(MemoryStore())
        self.found = [dict(ATELIER)]
        self.controller = self.make_controller()
        self.events = []
        for name in ("known_changed", "discovered", "fingerprint_ready", "paired", "failed", "machines_changed"):
            getattr(self.controller, name).connect(lambda *args, n=name: self.events.append((n, args)))

    def make_controller(self, answer=True):
        return CompagnonController(self.prefs, Dialogs(answer), browse=lambda: self.found,
                                   fetch=lambda host, port: FINGERPRINT, client_factory=FakeClient,
                                   run=lambda task: task())

    def test_parse_address(self):
        self.assertEqual(parse_address(" 192.168.1.20 "), ("192.168.1.20", 8443))
        self.assertEqual(parse_address("atelier.local:9443"), ("atelier.local", 9443))
        self.assertEqual(parse_address("[fe80::1]:8443"), ("fe80::1", 8443))
        self.assertEqual(parse_address("fe80::1"), ("fe80::1", 8443))           # IPv6 sans port
        for bad in ("", "a b", "hote:port", "hote:70000", "[fe80::1", ":8443"):
            with self.subTest(bad=bad):
                self.assertIsNone(parse_address(bad))

    def test_check_then_pair(self):
        self.controller.check("192.168.1.20")
        self.assertEqual(self.events, [("fingerprint_ready", ("192.168.1.20", 8443, FINGERPRINT))])
        self.controller.pair("192.168.1.20", 8443, FINGERPRINT, " 123456 ")
        self.assertEqual(self.events[1], ("paired", ("Atelier",)))
        self.assertEqual(self.events[-1], ("machines_changed", ()))           # machines relues après l'appairage
        self.assertEqual(self.controller.remote_ports(), ["compagnon:abc/m1 - Compagnon Atelier / Phecda"])
        cameras = self.controller.remote_cameras()                     # caméras relues avec les machines
        self.assertEqual([(c.index, c.name) for c in cameras],
                         [("compagnon-camera:abc/0", "Compagnon Atelier / Webcam")])
        self.assertEqual(self.controller.remote_capture("compagnon-camera:abc/0").camera_id, "0")
        stored = known.load(self.prefs)[0]
        self.assertEqual((stored["id"], stored["fingerprint"], stored["token"]), ("abc", FINGERPRINT, "jeton"))

    def test_errors_are_translated(self):
        self.controller.check("pas une adresse")
        self.controller.pair("192.168.1.20", 8443, FINGERPRINT, "000000")
        self.assertEqual(self.events, [("failed", (tr("compagnon.bad_address"),)),
                                       ("failed", (tr("compagnon.err.pairing_refused"),))])
        self.assertEqual(known.load(self.prefs), [])

    def test_discovery_keeps_the_pairing_of_a_moved_compagnon(self):
        known.remember(self.prefs, {**ATELIER, "host": "192.168.1.99", "fingerprint": FINGERPRINT, "token": "t"})
        self.controller.refresh()
        self.assertEqual(known.load(self.prefs)[0]["host"], "192.168.1.20")
        self.assertEqual([name for name, _ in self.events], ["known_changed", "discovered"])

    def test_rediscover_adds_a_compagnon_started_later(self):
        known.remember(self.prefs, {**ATELIER, "fingerprint": FINGERPRINT, "token": "t"})
        online = []

        def factory(host, port, fingerprint, token=None):
            if not online:
                raise CompagnonError("network", "injoignable")
            return FakeClient(host, port, fingerprint, token)
        controller = CompagnonController(self.prefs, Dialogs(True), browse=list, client_factory=factory,
                                         run=lambda task: task())
        changed = []
        controller.machines_changed.connect(lambda: changed.append(True))
        controller.rediscover()                                        # Compagnon éteint : rien
        self.assertEqual((controller.remote_ports(), changed), ([], []))
        online.append(True)
        controller.rediscover()                                        # allumé après Laser Studio
        self.assertEqual(controller.remote_ports(), ["compagnon:abc/m1 - Compagnon Atelier / Phecda"])
        controller.rediscover()                                        # rien de nouveau : pas de signal
        self.assertEqual(changed, [True])

    def test_rediscover_follows_a_compagnon_that_moved(self):
        known.remember(self.prefs, {**ATELIER, "host": "192.168.1.99", "fingerprint": FINGERPRINT, "token": "t"})

        def factory(host, port, fingerprint, token=None):
            if host != ATELIER["host"]:
                raise CompagnonError("network", "injoignable")
            return FakeClient(host, port, fingerprint, token)
        controller = CompagnonController(self.prefs, Dialogs(True), browse=lambda: self.found,
                                         client_factory=factory, run=lambda task: task())
        controller.discovery_available = lambda: True
        controller.rediscover()
        self.assertEqual(known.load(self.prefs)[0]["host"], ATELIER["host"])
        self.assertEqual(len(controller.remote_ports()), 1)

    def test_power_asks_first_then_reports(self):
        known.remember(self.prefs, {**ATELIER, "fingerprint": FINGERPRINT, "token": "t"})
        sent = []
        for answer in (False, True):
            controller = self.make_controller(answer=answer)
            controller.power_sent.connect(sent.append)
            controller.power("abc", "reboot")
        self.assertEqual(sent, [tr("compagnon.reboot_sent").format(name="Atelier")])
        controller.power("abc", "suspend")                             # action inconnue : rien
        self.assertEqual(len(sent), 1)

    def test_power_refusals_are_translated(self):
        for token, key in (("operateur", "compagnon.err.admin_only"), ("occupe", "compagnon.err.job_running")):
            with self.subTest(token=token):
                known.remember(self.prefs, {**ATELIER, "fingerprint": FINGERPRINT, "token": token})
                controller = self.make_controller()
                failed = []
                controller.failed.connect(failed.append)
                controller.power("abc", "poweroff")
                self.assertEqual(failed, [tr(key)])

    def test_page_power_buttons(self):
        page = CompagnonPage()
        requests = []
        page.power_requested.connect(lambda *args: requests.append(args))
        page.set_known([])
        self.assertFalse(page.poweroff_button.isEnabled())
        page.set_known([{**ATELIER, "fingerprint": FINGERPRINT}])
        page.known_list.setCurrentRow(0)
        page.reboot_button.click()
        page.poweroff_button.click()
        self.assertEqual(requests, [("abc", "reboot"), ("abc", "poweroff")])

    def test_forget_asks_first(self):
        known.remember(self.prefs, {**ATELIER, "fingerprint": FINGERPRINT, "token": "t"})
        self.make_controller(answer=False).forget("abc")
        self.assertEqual(len(known.load(self.prefs)), 1)
        self.make_controller(answer=True).forget("abc")
        self.assertEqual(known.load(self.prefs), [])

    def test_fingerprint_on_two_lines(self):
        from laser_studio.ui.settings.compagnon_page import fingerprint_lines
        full = ":".join(f"{i:02X}" for i in range(32))
        first, second = fingerprint_lines(full).split("\n")
        self.assertEqual((len(first.split(":")), len(second.split(":"))), (16, 16))
        self.assertEqual(f"{first}:{second}", full)

    def test_page_code_only_after_the_fingerprint(self):
        dialog = CompagnonPage()
        requests = []
        dialog.pair_requested.connect(lambda *args: requests.append(args))
        self.assertFalse(dialog.code_edit.isEnabled())
        dialog.show_fingerprint("192.168.1.20", 8443, FINGERPRINT)
        self.assertEqual(dialog.fingerprint_label.text(), "AB:CD\nEF")
        dialog.code_edit.setText("12345")
        self.assertFalse(dialog.pair_button.isEnabled())
        dialog.code_edit.setText("123456")
        self.assertTrue(dialog.pair_button.isEnabled())
        dialog.pair_button.click()
        self.assertEqual(requests, [("192.168.1.20", 8443, FINGERPRINT, "123456")])
        dialog.set_known([])
        self.assertFalse(dialog.forget_button.isEnabled())

    def test_page_wiring(self):
        # Recherche simulée (browse) : elle ne dépend pas de zeroconf, absent des tests du paquet Fedora.
        self.controller.discovery_available = lambda: True
        dialog = CompagnonPage(self.controller)
        self.assertEqual(dialog.discovered_list.count(), 0)               # rien tant que la page est cachée
        dialog.show()
        self.assertEqual(dialog.discovered_list.count(), 1)               # recherche lancée à l'affichage
        dialog.discovered_list.itemClicked.emit(dialog.discovered_list.item(0))
        self.assertEqual(dialog._target[2], FINGERPRINT)                 # empreinte lue pour le choix
        dialog.code_edit.setText("123456")
        dialog.pair_button.click()
        self.assertEqual(dialog.status_label.text(), tr("compagnon.paired").format(name="Atelier"))
        self.assertIn("Atelier", dialog.known_list.item(0).text())
        dialog.close()


if __name__ == "__main__":
    unittest.main()
