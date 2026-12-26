"""Autotest de Stencil Studio (src/stencil_studio/selftest.py) : mêmes résultats que les valeurs
attendues (OpenCV, numpy, scipy, moteur du Studio), et page web à la même version que core.py.
Lancé ici pour qu'il ne se casse plus sans que personne le voie."""
import os
import subprocess
import sys
import unittest

STUDIO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "stencil_studio")

try:
    import cv2
    import scipy  # noqa: F401
except ImportError:  # OpenCV, SciPy missing
    cv2 = None


@unittest.skipIf(cv2 is None, "OpenCV / SciPy non importables ici")
class StencilSelftestTests(unittest.TestCase):
    def test_selftest_is_conform(self):
        # Run as a user would ("py selftest.py" in the Studio folder).
        run = subprocess.run([sys.executable, "selftest.py"], cwd=STUDIO, capture_output=True, text=True, timeout=300)
        self.assertEqual(run.returncode, 0, run.stdout[-3000:] + run.stderr[-3000:])
        self.assertIn("Tout est conforme.", run.stdout)


if __name__ == "__main__":
    unittest.main()
