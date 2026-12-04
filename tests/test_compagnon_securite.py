"""Laser Studio Compagnon, sécurité (lot 2b) : certificat HTTPS et empreinte, appairage par code, tokens
hachés, rôles opérateur / administrateur, révocation, commandes pair / tokens / revoke."""
import contextlib
import io
import json
import os
import re
import stat
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_compagnon.auth_store import MAX_FAILURES, PAIRING_TTL, AuthStore, PairingRefused

try:
    import cryptography  # noqa: F401
    from laser_compagnon import tls
except ImportError:  # cryptography absent : pip install -r requirements-compagnon.txt
    tls = None

try:
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.cli import main as cli_main
    from laser_compagnon.config import load_config
except ImportError:
    create_app = None


class Clock:
    def __init__(self):
        self.now = 1_000_000.0

    def __call__(self):
        return self.now


class AuthStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clock = Clock()
        self.store = AuthStore(self.tmp.name, clock=self.clock)

    def test_pairing_gives_a_token_once(self):
        code, _ = self.store.new_pairing_code()
        token, client = self.store.pair(code, "PC atelier")
        self.assertEqual((client["name"], client["role"]), ("PC atelier", "operator"))
        self.assertEqual(self.store.verify(token)["id"], client["id"])
        with self.assertRaises(PairingRefused):
            self.store.pair(code, "Téléphone")                 # code à usage unique

    def test_admin_role(self):
        code, _ = self.store.new_pairing_code("admin")
        _token, client = self.store.pair(code, "Antoine")
        self.assertEqual(client["role"], "admin")

    def test_expired_code(self):
        code, _ = self.store.new_pairing_code()
        self.clock.now += PAIRING_TTL + 1
        with self.assertRaises(PairingRefused):
            self.store.pair(code, "PC")

    def test_code_cancelled_after_too_many_failures(self):
        code, _ = self.store.new_pairing_code()
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(MAX_FAILURES):
            with self.assertRaises(PairingRefused):
                self.store.pair(wrong, "Intrus")
        with self.assertRaises(PairingRefused):
            self.store.pair(code, "PC")                        # même le bon code ne passe plus

    def test_bad_client_name(self):
        code, _ = self.store.new_pairing_code()
        for name in ("", "   ", "x" * 65):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.store.pair(code, name)

    def test_only_hashes_are_written(self):
        code, _ = self.store.new_pairing_code()
        with open(os.path.join(self.tmp.name, "pairing.json"), encoding="utf-8") as f:
            self.assertNotIn(code, f.read())
        token, _ = self.store.pair(code, "PC")
        with open(os.path.join(self.tmp.name, "tokens.json"), encoding="utf-8") as f:
            text = f.read()
        self.assertNotIn(token, text)
        self.assertIn("token_sha256", json.loads(text)[0])
        self.assertNotIn("token_sha256", self.store.clients()[0])

    def test_revoke(self):
        code, _ = self.store.new_pairing_code()
        token, client = self.store.pair(code, "PC")
        self.assertTrue(self.store.revoke(client["id"]))
        self.assertIsNone(self.store.verify(token))
        self.assertFalse(self.store.revoke(client["id"]))

    def test_unknown_or_empty_token(self):
        self.assertIsNone(self.store.verify("faux"))
        self.assertIsNone(self.store.verify(""))


@unittest.skipIf(tls is None, "cryptography absent (requirements-compagnon.txt)")
class TlsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cert, self.key = tls.default_paths(os.path.join(self.tmp.name, "tls"))

    def test_created_once_then_kept(self):
        self.assertTrue(tls.ensure_certificate(self.cert, self.key))
        first = tls.fingerprint(self.cert)
        self.assertRegex(first, r"^([0-9A-F]{2}:){31}[0-9A-F]{2}$")
        self.assertFalse(tls.ensure_certificate(self.cert, self.key))
        self.assertEqual(tls.fingerprint(self.cert), first)
        tls.server_context(self.cert, self.key)                # certificat et clé vont ensemble

    @unittest.skipIf(os.name == "nt", "environnement : droits POSIX")
    def test_private_key_is_private(self):
        tls.ensure_certificate(self.cert, self.key)
        self.assertEqual(stat.S_IMODE(os.stat(self.key).st_mode), 0o600)

    def test_one_file_without_the_other_is_an_error(self):
        tls.ensure_certificate(self.cert, self.key)
        os.remove(self.key)
        with self.assertRaises(tls.TlsError):
            tls.ensure_certificate(self.cert, self.key)


@unittest.skipIf(create_app is None or tls is None, "APIFlask ou cryptography absent (requirements-compagnon.txt)")
class ApiSecurityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = load_config(None)
        config.update(name="Atelier", data_dir=self.tmp.name)
        self.app = create_app(config, cert_sha256="AA:BB")
        self.addCleanup(shutdown, self.app)
        self.client = self.app.test_client()
        self.store = self.app.extensions["compagnon_auth"]

    def paired(self, role="operator", name="PC"):
        code, _ = self.store.new_pairing_code(role)
        response = self.client.post("/api/1/pair", json={"code": code, "client_name": name})
        self.assertEqual(response.status_code, 201, response.get_json())
        return response.get_json()

    def bearer(self, token):
        return {"Authorization": f"Bearer {token}"}

    def test_discover_gives_the_fingerprint(self):
        self.assertEqual(self.client.get("/api/1/discover").get_json()["cert_sha256"], "AA:BB")

    def test_pair(self):
        body = self.paired(name="Téléphone")
        self.assertEqual(body["client"]["name"], "Téléphone")
        self.assertTrue(body["token"])

    def test_wrong_code(self):
        self.store.new_pairing_code()
        body = self.client.post("/api/1/pair", json={"code": "abcdef", "client_name": "PC"}).get_json()
        self.assertEqual(body["code"], "pairing_refused")

    def test_tokens_need_a_token(self):
        response = self.client.get("/api/1/tokens")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(set(response.get_json()), {"code", "message", "details"})
        response = self.client.get("/api/1/tokens", headers=self.bearer("faux"))
        self.assertEqual(response.status_code, 401)

    def test_operator_is_not_admin(self):
        token = self.paired()["token"]
        self.assertEqual(self.client.get("/api/1/tokens", headers=self.bearer(token)).status_code, 403)

    def test_admin_lists_and_revokes(self):
        admin = self.paired("admin", "Antoine")["token"]
        other = self.paired(name="PC")
        listed = self.client.get("/api/1/tokens", headers=self.bearer(admin)).get_json()["clients"]
        self.assertEqual({c["name"] for c in listed}, {"Antoine", "PC"})
        self.assertNotIn("token_sha256", listed[0])
        url = f"/api/1/tokens/{other['client']['id']}"
        self.assertEqual(self.client.delete(url, headers=self.bearer(admin)).status_code, 204)
        self.assertEqual(self.client.delete(url, headers=self.bearer(admin)).get_json()["code"], "client_not_found")
        self.assertIsNone(self.store.verify(other["token"]))

    def test_swagger_declares_the_bearer_scheme(self):
        spec = self.client.get("/api/1/openapi.json").get_json()
        self.assertEqual(spec["components"]["securitySchemes"]["BearerAuth"]["scheme"].lower(), "bearer")


@unittest.skipIf(create_app is None or tls is None, "APIFlask ou cryptography absent (requirements-compagnon.txt)")
class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.config_path = os.path.join(self.tmp.name, "config.toml")
        with open(self.config_path, "w", encoding="utf-8") as f:
            f.write(f'data_dir = "{self.tmp.name}/data"\ntls_dir = "{self.tmp.name}/tls"\n'.replace("\\", "/"))

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = cli_main(["--config", self.config_path, *args])
        return code, out.getvalue(), err.getvalue()

    def test_pair_then_tokens_then_revoke(self):
        code, out, _ = self.run_cli("pair", "--admin")
        self.assertEqual(code, 0)
        pairing_code = re.search(r"Code d'appairage : (\d{6})", out).group(1)
        self.assertIn("administrateur", out)
        cert, _key = tls.default_paths(os.path.join(self.tmp.name, "tls"))
        self.assertIn(tls.fingerprint(cert), out)
        _token, client = AuthStore(os.path.join(self.tmp.name, "data")).pair(pairing_code, "Antoine")
        self.assertIn(client["id"], self.run_cli("tokens")[1])
        self.assertEqual(self.run_cli("revoke", client["id"])[0], 0)
        self.assertEqual(self.run_cli("revoke", client["id"])[0], 1)
        self.assertIn("Aucun client", self.run_cli("tokens")[1])

    def test_bad_config_is_reported(self):
        with open(self.config_path, "w", encoding="utf-8") as f:
            f.write("prot = 1\n")
        code, _out, err = self.run_cli("tokens")
        self.assertEqual(code, 2)
        self.assertIn("prot", err)


if __name__ == "__main__":
    unittest.main()
