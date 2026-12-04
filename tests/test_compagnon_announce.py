"""Laser Studio Compagnon, découverte (lot 2d) : annonce mDNS « _laserstudio._tcp » avec seulement des
informations publiques, renommage en cas de doublon, retrait à l'arrêt. Faux Zeroconf : rien n'est émis."""
import ipaddress
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    import zeroconf  # noqa: F401
    from laser_compagnon.announce import SERVICE_TYPE, Announcer, local_addresses, service_info
except ImportError:  # zeroconf absent : pip install -r requirements-compagnon.txt
    Announcer = None


class FakeZeroconf:
    def __init__(self):
        self.calls = []

    def register_service(self, info, allow_name_change=False):
        self.calls.append(("register", info.name, allow_name_change))

    def unregister_service(self, info):
        self.calls.append(("unregister", info.name))

    def close(self):
        self.calls.append(("close",))


@unittest.skipIf(Announcer is None, "zeroconf absent (requirements-compagnon.txt)")
class AnnounceTests(unittest.TestCase):
    def test_service_info_is_public_only(self):
        info = service_info("abc-123", "Atelier", 8443, ["192.168.1.20"])
        self.assertEqual(info.type, SERVICE_TYPE)
        self.assertEqual(info.name, "Atelier._laserstudio._tcp.local.")
        self.assertEqual(info.port, 8443)
        self.assertEqual(info.parsed_addresses(), ["192.168.1.20"])
        props = {k.decode(): v.decode() for k, v in info.properties.items()}
        self.assertEqual(set(props), {"id", "name", "api", "path", "version"})
        self.assertEqual((props["id"], props["api"], props["path"]), ("abc-123", "1", "/api/1"))

    def test_start_then_stop(self):
        fake = FakeZeroconf()
        announcer = Announcer("abc", "Atelier", 8443, zeroconf_factory=lambda: fake, addresses=["10.0.0.5"])
        self.assertTrue(announcer.start())
        self.assertEqual(announcer.announced_name, "Atelier._laserstudio._tcp.local.")
        announcer.stop()
        announcer.stop()                                   # deuxième arrêt sans effet
        self.assertEqual(fake.calls, [("register", "Atelier._laserstudio._tcp.local.", True),
                                      ("unregister", "Atelier._laserstudio._tcp.local."), ("close",)])

    def test_no_network_no_announce(self):
        created = []
        announcer = Announcer("abc", "Atelier", 8443, zeroconf_factory=lambda: created.append(1), addresses=[])
        self.assertFalse(announcer.start())
        self.assertEqual(created, [])
        announcer.stop()

    def test_local_addresses_skip_loopback(self):
        for address in local_addresses():
            self.assertFalse(ipaddress.ip_address(address).is_loopback, address)


if __name__ == "__main__":
    unittest.main()
