"""Sortie de l'application : on quitte avant le nettoyage de PyQt (qui plantait), après ceux de l'application."""
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SCRIPT = """
import atexit, sys
from laser_studio import main as m
atexit.register(m._quit_before_pyqt_cleanup)
atexit.register(print, "nettoyage de l'application")   # enregistré après : passe avant la sortie
m._exit_code = 3
sys.exit(3)
"""


class QuitBeforePyQtCleanupTests(unittest.TestCase):
    def run_script(self, script):
        env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"), QT_QPA_PLATFORM="offscreen")
        return subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, env=env, timeout=60)

    def test_app_cleanups_run_and_exit_code_is_kept(self):
        done = self.run_script(SCRIPT)
        self.assertEqual(done.returncode, 3, done.stderr)
        self.assertIn("nettoyage de l'application", done.stdout)

    def test_abnormal_exit_lets_python_finish(self):
        done = self.run_script(SCRIPT.replace("m._exit_code = 3\n", "").replace("sys.exit(3)", "sys.exit(5)"))
        self.assertEqual(done.returncode, 5, done.stderr)


if __name__ == "__main__":
    unittest.main()
