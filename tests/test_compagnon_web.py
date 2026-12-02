"""Laser Studio Compagnon, page web (lot 6), côté serveur : mot de passe (empreinte, blocage), set-password,
connexion par mot de passe ou par code (cookie Secure, HttpOnly, SameSite=Strict), protection contre les requêtes
forgées (en-tête exigé avec le cookie), déconnexion qui révoque la session, page et en-têtes de sécurité."""
import contextlib
import io
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_compagnon.web_password import LOCK_SECONDS, MAX_FAILURES, WebPassword  # noqa: E402

try:
    from laser_compagnon.app import create_app, shutdown
    from laser_compagnon.cli import main as cli_main
    from laser_compagnon.config import load_config
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None

CSRF = {"X-Compagnon": "1"}


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


class WebPasswordTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clock = Clock()
        self.password = WebPassword(self.tmp.name, clock=self.clock)

    def test_set_and_check(self):
        self.assertFalse(self.password.check("n'importe"))              # aucun mot de passe défini
        with self.assertRaises(ValueError):
            self.password.set("court")
        self.password.set("un mot de passe")
        self.assertTrue(self.password.check("un mot de passe"))
        self.assertFalse(self.password.check("un autre"))
        with open(self.password.path, encoding="utf-8") as f:
            self.assertNotIn("un mot de passe", f.read())                # seulement l'empreinte

    def test_lock_after_failures(self):
        self.password.set("un mot de passe")
        for _ in range(MAX_FAILURES):
            self.assertFalse(self.password.check("faux"))
        self.assertTrue(self.password.locked())
        self.assertFalse(self.password.check("un mot de passe"))         # même le bon est refusé pendant le blocage
        self.clock.now += LOCK_SECONDS + 1
        self.assertTrue(self.password.check("un mot de passe"))


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class WebTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = load_config(None)
        config.update(data_dir=self.tmp.name)
        self.app = create_app(config)
        self.addCleanup(shutdown, self.app)
        self.client = self.app.test_client()
        self.app.extensions["compagnon_password"].set("mot de passe")

    def login(self, **body):
        return self.client.post("/api/1/web/login", json=body, headers=CSRF)

    def test_password_login_sets_a_safe_cookie(self):
        response = self.login(password="mot de passe")
        self.assertEqual((response.status_code, response.get_json()["role"]), (200, "admin"))
        cookie = response.headers["Set-Cookie"]
        for attribute in ("compagnon_session=", "Secure", "HttpOnly", "SameSite=Strict", "Path=/"):
            self.assertIn(attribute, cookie)
        session = self.client.get("/api/1/web/session")                  # le cookie seul suffit pour lire
        self.assertEqual(session.get_json()["role"], "admin")

    def test_login_refusals(self):
        self.assertEqual(self.client.post("/api/1/web/login", json={"password": "mot de passe"}).get_json()["code"],
                         "csrf")                                          # sans l'en-tête
        self.assertEqual(self.login(password="faux").get_json()["code"], "bad_password")
        self.assertEqual(self.login().get_json()["code"], "missing_credentials")
        for _ in range(4):
            self.login(password="faux")
        self.assertEqual(self.login(password="mot de passe").status_code, 429)
        os.remove(self.app.extensions["compagnon_password"].path)
        self.app.extensions["compagnon_password"]._locked_until = 0
        self.assertEqual(self.login(password="mot de passe").get_json()["code"], "no_password")

    def test_code_login_gives_the_code_role(self):
        code, _ = self.app.extensions["compagnon_auth"].new_pairing_code("operator")
        self.assertEqual(self.login(code=code).get_json()["role"], "operator")
        self.assertEqual(self.client.get("/api/1/ports").status_code, 403)   # opérateur : pas d'administration

    def test_cookie_needs_the_header_to_change_anything(self):
        self.login(password="mot de passe")
        without = self.client.post("/api/1/machines/inconnue/connect")
        self.assertEqual(without.status_code, 401)                        # requête peut-être forgée : refusée
        with_header = self.client.post("/api/1/machines/inconnue/connect", headers=CSRF)
        self.assertEqual(with_header.get_json()["code"], "machine_not_found")   # authentifiée, va plus loin

    def test_logout_revokes_the_session(self):
        self.login(password="mot de passe")
        response = self.client.post("/api/1/web/logout", headers=CSRF)
        self.assertEqual(response.status_code, 204)
        self.assertIn("Max-Age=0", response.headers["Set-Cookie"])
        self.assertEqual(self.client.get("/api/1/web/session").status_code, 401)
        self.assertEqual(self.app.extensions["compagnon_auth"].clients(), [])   # token révoqué

    def test_page_and_security_headers(self):
        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"/web/app.js", page.data)
        self.assertIn("default-src 'self'", page.headers["Content-Security-Policy"])
        self.assertIn("frame-ancestors 'none'", page.headers["Content-Security-Policy"])
        self.assertEqual(self.client.get("/web/app.js").mimetype, "text/javascript")
        self.assertEqual(self.client.get("/web/../app.py").status_code, 404)   # jamais hors du dossier de la page

    def test_swagger_still_clean(self):
        spec = self.client.get("/api/1/openapi.json").get_json()
        self.assertIn("/api/1/web/login", spec["paths"])
        self.assertNotIn("/", spec["paths"])                              # la page n'est pas dans l'API


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class SetPasswordCommandTests(unittest.TestCase):
    def run_cli(self, config, answers):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch("getpass.getpass", side_effect=answers), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            return cli_main(["--config", config, "set-password"]), err.getvalue()

    def test_set_password(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = os.path.join(tmp, "config.toml")
            with open(config, "w", encoding="utf-8") as f:
                f.write(f'data_dir = "{tmp}/data"\ntls_dir = "{tmp}/tls"\n'.replace("\\", "/"))
            self.assertEqual(self.run_cli(config, ["mot de passe", "autre chose"])[0], 1)   # saisies différentes
            self.assertEqual(self.run_cli(config, ["court", "court"])[0], 1)
            self.assertEqual(self.run_cli(config, ["mot de passe", "mot de passe"])[0], 0)
            self.assertTrue(WebPassword(os.path.join(tmp, "data")).check("mot de passe"))


if __name__ == "__main__":
    unittest.main()
