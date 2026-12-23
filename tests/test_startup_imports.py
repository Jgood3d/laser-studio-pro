"""Démarrage : ce que la fenêtre principale importe. numba (0,1 s) et scipy.spatial (0,12 s) ne sont chargés qu'à
leur première utilisation (tramage par diffusion d'erreur, édition proportionnelle des nœuds)."""
import os
import subprocess
import sys
import unittest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")

try:
    import PyQt6.QtWidgets  # noqa: F401
    HAS_QT = True
except ImportError:  # pragma: no cover
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class StartupImportsTests(unittest.TestCase):
    def test_the_main_window_does_not_load_numba_nor_scipy_spatial(self):
        code = ("import sys\nimport laser_studio.main\nimport laser_studio.ui.app.main_window\n"
                "print(sorted(m for m in ('numba', 'scipy.spatial') if m in sys.modules))")
        env = dict(os.environ, PYTHONPATH=SRC, QT_QPA_PLATFORM="offscreen")
        out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, check=True)
        self.assertEqual(out.stdout.strip().splitlines()[-1], "[]")


if __name__ == "__main__":
    unittest.main()
