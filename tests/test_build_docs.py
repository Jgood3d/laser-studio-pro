"""Site de documentation (tools/build_docs.py) : les liens cassés des textes inclus sont trouvés dans le HTML
construit, et chaque image copiée dans documentation/ existe dans le dépôt."""
import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import build_docs  # noqa: E402


class LiensCassesTests(unittest.TestCase):
    def test_lien_ancre_et_image(self):
        with tempfile.TemporaryDirectory() as dossier:
            site = Path(dossier)
            (site / "guide").mkdir()
            (site / "guide" / "index.html").write_text('<h2 id="étape">É</h2>', encoding="utf-8")
            (site / "index.html").write_text(
                '<a href="guide/">ok</a> <a href="guide/#%C3%A9tape">ok</a> <a href="#haut" id="haut">ok</a>'
                ' <a href="https://example.org/x">externe</a> <a href="/laser-studio-pro/">absolu</a>'
                ' <a href="absent/">cassé</a> <a href="guide/#nulle-part">ancre cassée</a>'
                ' <img src="logo.png">', encoding="utf-8")
            self.assertEqual(build_docs.liens_casses(site),
                             ["index.html -> absent/", "index.html -> guide/#nulle-part", "index.html -> logo.png"])

    def test_config_hors_ligne(self):
        texte = build_docs.config_hors_ligne()  # lève une erreur si zensical.toml ne s'y prête plus
        self.assertIn('site_dir = "build/documentation-hors-ligne"', texte)
        self.assertNotIn('site_dir = "build/documentation"\n', texte)

    def test_images_copiees_existent(self):
        for origine in build_docs.IMAGES:
            self.assertTrue((build_docs.RACINE / origine).exists(), origine)


if __name__ == "__main__":
    unittest.main()
