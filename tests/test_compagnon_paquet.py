"""Laser Studio Compagnon, service et paquet (lot 2e) : réglages de Gunicorn (un seul processus, TLS 1.2
minimum, annonce dans le processus principal), unité systemd durcie, lanceur, commande fingerprint.
La construction du .deb est essayée par packaging/compagnon/build-deb.sh --test et par la CI de release."""
import contextlib
import io
import os
import ssl
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
PACKAGING = os.path.join(ROOT, "packaging", "compagnon")

try:
    from laser_compagnon.server import server_options
except ImportError:  # Gunicorn absent (Windows) : pip install -r requirements-compagnon.txt
    server_options = None

try:
    import cryptography  # noqa: F401
    from laser_compagnon.cli import main as cli_main
except ImportError:
    cli_main = None


def read(*parts):
    with open(os.path.join(PACKAGING, *parts), encoding="utf-8") as f:
        return f.read()


@unittest.skipIf(server_options is None, "Gunicorn absent (requirements-compagnon.txt)")
class GunicornTests(unittest.TestCase):
    def test_one_process_owns_the_serial_ports(self):
        options = server_options("0.0.0.0", 8443, "c.pem", "k.pem")
        self.assertEqual((options["workers"], options["worker_class"]), (1, "gthread"))
        self.assertEqual(options["bind"], "0.0.0.0:8443")
        self.assertEqual((options["certfile"], options["keyfile"]), ("c.pem", "k.pem"))

    def test_tls_12_minimum(self):
        context = server_options("h", 1, "c", "k")["ssl_context"](None, lambda: ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER))
        self.assertEqual(context.minimum_version, ssl.TLSVersion.TLSv1_2)

    def test_hooks(self):
        calls = []
        options = server_options("h", 1, "c", "k", announce=lambda: calls.append("annonce"),
                                 on_exit=lambda: calls.append("retrait"),
                                 on_worker_exit=lambda: calls.append("liaisons fermées"))
        options["when_ready"](None)
        options["worker_exit"](None, None)
        options["on_exit"](None)
        self.assertEqual(calls, ["annonce", "liaisons fermées", "retrait"])
        bare = server_options("h", 1, "c", "k")                # sans rappels : rien ne casse
        bare["when_ready"](None), bare["worker_exit"](None, None), bare["on_exit"](None)


class PackagingTests(unittest.TestCase):
    def test_service_runs_unprivileged_and_hardened(self):
        unit = read("debian", "laser-studio-compagnon.service")
        for line in ("User=laser-compagnon", "SupplementaryGroups=dialout video", "ProtectSystem=strict",
                     "NoNewPrivileges=yes", "ReadWritePaths=/var/lib/laser-compagnon /etc/laser-compagnon/tls",
                     "ExecStart=/usr/bin/laser-compagnon serve"):
            self.assertIn(line, unit)
        self.assertNotIn("PrivateDevices=yes", unit)         # /dev/ttyUSB* et /dev/video* nécessaires

    def test_launcher_uses_the_private_folder_and_the_service_user(self):
        launcher = read("laser-compagnon")
        self.assertIn('PYTHONPATH="/usr/lib/laser-compagnon', launcher)
        self.assertIn("runuser -u laser-compagnon", launcher)

    def test_apiflask_is_pinned_and_checked(self):
        script = read("build-deb.sh")
        self.assertRegex(script, r"APIFLASK_SHA256=[0-9a-f]{64}\n")
        self.assertIn("empreinte inattendue", script)

    def test_purge_removes_data(self):
        self.assertIn("rm -rf /var/lib/laser-compagnon /etc/laser-compagnon/tls", read("debian", "postrm"))


@unittest.skipIf(cli_main is None, "APIFlask ou cryptography absent (requirements-compagnon.txt)")
class FingerprintCommandTests(unittest.TestCase):
    def test_creates_then_prints_the_same_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = os.path.join(tmp, "config.toml")
            with open(config, "w", encoding="utf-8") as f:
                f.write(f'data_dir = "{tmp}/data"\ntls_dir = "{tmp}/tls"\n'.replace("\\", "/"))
            outputs = []
            for _ in range(2):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(cli_main(["--config", config, "fingerprint"]), 0)
                outputs.append(out.getvalue().strip().splitlines()[-1])
        self.assertEqual(outputs[0], outputs[1])
        self.assertRegex(outputs[0], r"^([0-9A-F]{2}:){31}[0-9A-F]{2}$")


if __name__ == "__main__":
    unittest.main()
