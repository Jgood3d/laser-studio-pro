"""laser_common est partagé avec le Compagnon, qui tourne sans écran ni PyQt6 : aucun de ses modules ne doit
charger PyQt6 ni laser_studio (même indirectement)."""
import os
import subprocess
import sys
import unittest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")

# Lancé dans un processus neuf : dans la suite de tests, PyQt6 est déjà chargé par les autres tests.
SCRIPT = """
import importlib, pkgutil, sys
import laser_common
for module in pkgutil.walk_packages(laser_common.__path__, "laser_common."):
    importlib.import_module(module.name)
loaded = sorted(name for name in sys.modules if name.split(".")[0] in ("PyQt6", "laser_studio"))
print(" ".join(loaded))
"""


class LaserCommonWithoutQtTests(unittest.TestCase):
    def test_no_qt_nor_laser_studio_import(self):
        env = dict(os.environ, PYTHONPATH=SRC)
        result = subprocess.run([sys.executable, "-c", SCRIPT], capture_output=True, text=True, env=env,
                                timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "", "modules chargés par laser_common : " + result.stdout)


if __name__ == "__main__":
    unittest.main()
