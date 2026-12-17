"""Laser Studio Compagnon, socle (lot 2a) : configuration, identifiant stable, /api/1/discover, /health,
Swagger et format des erreurs."""
import os
import sys
import tempfile
import unittest
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_compagnon.config import ConfigError, compagnon_id, load_config

try:
    from laser_compagnon.app import create_app, shutdown
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def write(self, text):
        path = os.path.join(self.tmp.name, "config.toml")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def test_defaults_without_file(self):
        config = load_config(os.path.join(self.tmp.name, "absent.toml"))
        self.assertEqual(config["port"], 8443)
        self.assertTrue(config["name"])                       # nom de la machine par défaut

    def test_file_overrides_defaults(self):
        config = load_config(self.write('name = "Atelier"\nport = 9443\n'))
        self.assertEqual((config["name"], config["port"]), ("Atelier", 9443))

    def test_unknown_key_is_refused(self):
        with self.assertRaisesRegex(ConfigError, "prot"):
            load_config(self.write("prot = 9443\n"))

    def test_bad_values_are_refused(self):
        for text in ('port = "8443"\n', "port = 0\n", "port = true\n", 'name = "  "\n', "port = = 1\n"):
            with self.subTest(text=text), self.assertRaises(ConfigError):
                load_config(self.write(text))

    def test_id_is_created_once_then_kept(self):
        data_dir = os.path.join(self.tmp.name, "data")
        first = compagnon_id(data_dir)
        self.assertEqual(str(uuid.UUID(first)), first)
        self.assertEqual(compagnon_id(data_dir), first)

    def test_damaged_id_is_not_replaced_silently(self):
        with open(os.path.join(self.tmp.name, "compagnon_id"), "w", encoding="utf-8") as f:
            f.write("abîmé")
        with self.assertRaises(ConfigError):
            compagnon_id(self.tmp.name)


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = load_config(None)
        config.update(name="Atelier", data_dir=self.tmp.name)
        self.app = create_app(config)
        self.addCleanup(shutdown, self.app)
        self.client = self.app.test_client()

    def test_discover(self):
        body = self.client.get("/api/1/discover").get_json()
        self.assertEqual(body["name"], "Atelier")
        self.assertEqual(body["api_version"], 1)
        self.assertIn("resume_checks", body["features"])     # les clients s'y fient pour la reprise
        self.assertEqual(body["id"], compagnon_id(self.tmp.name))
        # Rien de sensible.
        self.assertEqual(set(body), {"id", "name", "version", "api_version", "features", "cert_sha256"})

    def test_health(self):
        response = self.client.get("/api/1/health")
        self.assertEqual((response.status_code, response.get_json()), (200, {"status": "ok"}))

    def test_swagger(self):
        spec = self.client.get("/api/1/openapi.json").get_json()
        self.assertIn("/api/1/discover", spec["paths"])
        self.assertIn("/api/1/health", spec["paths"])
        self.assertEqual(self.client.get("/api/1/docs").status_code, 200)

    def test_error_format(self):
        response = self.client.get("/api/1/inconnu")
        self.assertEqual(response.status_code, 404)
        body = response.get_json()
        self.assertEqual(body["code"], "not_found")
        self.assertEqual(set(body), {"code", "message", "details"})

    def test_route_can_give_its_own_code(self):
        from apiflask import abort

        @self.app.get("/api/1/essai-occupe")
        def busy():
            abort(409, "Graveur occupé", extra_data={"code": "machine_busy", "state": "Run"})

        body = self.client.get("/api/1/essai-occupe").get_json()
        self.assertEqual(body["code"], "machine_busy")
        self.assertEqual(body["details"], {"state": "Run"})


if __name__ == "__main__":
    unittest.main()
