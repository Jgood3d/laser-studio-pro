"""laser_common est partagé avec le Compagnon, qui tourne sans écran ni PyQt6 : aucun module de laser_common
ni de laser_compagnon ne doit charger PyQt6 ni laser_studio (même indirectement)."""
import os
import subprocess
import sys
import unittest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")

# Lancé dans un processus neuf : dans la suite de tests, PyQt6 est déjà chargé par les autres tests.
SCRIPT = """
import importlib, pkgutil, sys
for package_name in sys.argv[1:]:
    package = importlib.import_module(package_name)
    for module in pkgutil.walk_packages(package.__path__, package_name + "."):
        if module.name != "laser_compagnon.__main__":      # lancerait la commande
            importlib.import_module(module.name)
loaded = sorted(name for name in sys.modules if name.split(".")[0] in ("PyQt6", "laser_studio"))
print(" ".join(loaded))
"""


try:
    import apiflask  # noqa: F401
except ImportError:  # requirements-compagnon.txt pas installé : laser_compagnon ne se charge pas
    apiflask = None


class LaserCommonWithoutQtTests(unittest.TestCase):
    def check(self, package):
        env = dict(os.environ, PYTHONPATH=SRC)
        result = subprocess.run([sys.executable, "-c", SCRIPT, package], capture_output=True, text=True, env=env,
                                timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "", f"modules chargés par {package} : " + result.stdout)

    def test_laser_common(self):
        self.check("laser_common")

    @unittest.skipIf(apiflask is None, "APIFlask absent (requirements-compagnon.txt)")
    def test_laser_compagnon(self):
        self.check("laser_compagnon")


if __name__ == "__main__":
    unittest.main()
