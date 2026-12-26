"""« python -m unittest tests.test_x » : le dossier des tests au chemin (support, job_fakes…) et l'isolation."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import support  # noqa: F401
