"""Point d'entrée : l'application démarre sans QtWebEngine (build macOS sans PyQt6-WebEngine). L'import manquant
ne doit pas l'arrêter ; Stencil Studio s'ouvre alors dans le navigateur."""
import os
import subprocess
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Dans un autre processus : QtWebEngineWidgets rendu introuvable, puis import du point d'entrée.
SCRIPT = """
import sys
sys.path.insert(0, {src!r})

class NoWebEngine:
    def find_spec(self, name, path=None, target=None):
        if name == "PyQt6.QtWebEngineWidgets":
            raise ImportError("PyQt6-WebEngine absent (test)")
        return None

sys.meta_path.insert(0, NoWebEngine())
import laser_studio.main
print("ok", callable(laser_studio.main.main))
"""


class MainWithoutWebEngineTests(unittest.TestCase):
    def test_entry_point_imports_without_webengine(self):
        try:
            import PyQt6.QtWidgets  # noqa: F401
        except ImportError:
            self.skipTest("environnement : PyQt6 absent")
        result = subprocess.run([sys.executable, "-c", SCRIPT.format(src=os.path.join(REPO, "src"))],
                                capture_output=True, text=True, timeout=120,
                                env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("ok True", result.stdout)


if __name__ == "__main__":
    unittest.main()
