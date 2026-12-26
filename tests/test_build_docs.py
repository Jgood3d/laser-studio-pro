"""Site de documentation (tools/build_docs.py) : les liens cassés des textes inclus sont trouvés dans le HTML
construit, et chaque image copiée dans documentation/ existe dans le dépôt."""
import os
import re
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
        self.assertNotIn("[[project.extra.alternate]]", texte)   # pas de traductions hors ligne

    def test_config_langue(self):
        for langue in build_docs.LANGUES:
            texte = build_docs.config_langue(langue)  # lève une erreur si zensical.toml ne s'y prête plus
            self.assertIn(f'docs_dir = "documentation/{langue}"', texte)
            self.assertIn(f'site_dir = "build/documentation/{langue}"', texte)
            self.assertIn(f'language = "{langue}"', texte)
            self.assertIn("nav = [", texte)                            # menu traduit
            self.assertNotIn('{ "Accueil" =', texte)
            self.assertNotIn("exclude_docs =", texte)
            self.assertNotIn("code/reference.md", texte)                   # référence en français seulement
            self.assertIn('link = "../en/"', texte)                    # sélecteur de langue décalé
            self.assertIn('link = "https://github.com/', texte)        # liens externes intacts
            self.assertTrue((build_docs.SOURCE / langue / "index.md").is_file(), langue)

    def test_pages_du_menu_traduites(self):
        """Chaque page du menu français existe dans chaque langue (même chemin, pour le sélecteur de langue)."""
        menu = re.search(r'(?ms)^nav = \[\n.*?^\]\n', build_docs.CONFIG.read_text(encoding="utf-8")).group(0)
        pages = re.findall(r'"([^"]+\.md)"', menu)
        self.assertIn("aide/outil-boite.md", pages)
        for langue in build_docs.LANGUES:
            manquantes = [page for page in pages
                          if page != "code/reference.md" and not (build_docs.SOURCE / langue / page).is_file()]
            self.assertEqual(manquantes, [], langue)

    def test_modules_de_la_reference(self):
        noms = [nom for paquet in build_docs.PAQUETS_REFERENCE for nom, _ in build_docs.modules_reference(paquet)]
        self.assertIn("laser_studio.plugin_api", noms)
        self.assertIn("laser_studio.vector.kerf", noms)
        self.assertFalse([nom for nom in noms if "._" in nom or nom.endswith("__init__")])

    def test_images_copiees_existent(self):
        for origine in build_docs.IMAGES:
            self.assertTrue((build_docs.RACINE / origine).exists(), origine)


if __name__ == "__main__":
    unittest.main()
