"""Bibliothèque : chaque modèle dit qui l'a fait, sous quelle licence et d'où il vient (info.json), et aucun fichier
ne garde un chemin personnel. Bloquant : un modèle ajouté sans ces renseignements fait échouer la suite."""
import json
import os
import re
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from laser_studio_plugins.tools.library.catalog import LICENSES   # noqa: E402

LIBRARY = os.path.join(REPO, "src", "laser_studio", "resources", "library")
LANGUAGES = ("fr", "en", "de", "es")
TEXT_FILES = (".svg", ".json", ".txt", ".md")
PERSONAL_PATH = re.compile(r"/home/|/Users/|[A-Za-z]:\\\\?Users", re.IGNORECASE)


def _models():
    for folder, _dirs, files in os.walk(LIBRARY):
        if "info.json" in files:
            with open(os.path.join(folder, "info.json"), encoding="utf-8") as f:
                yield os.path.relpath(folder, LIBRARY), json.load(f)


class LibraryMetadataTests(unittest.TestCase):
    def test_every_model_has_authors_a_known_license_and_a_source(self):
        models = list(_models())
        self.assertGreater(len(models), 20)
        for key, info in models:
            with self.subTest(model=key):
                self.assertNotIn("author", info)                   # ancien champ : remplacé par « authors »
                authors = info.get("authors")
                self.assertIsInstance(authors, list)
                self.assertTrue(authors and all(isinstance(a, str) and a.strip() for a in authors))
                self.assertIn(info.get("license"), LICENSES)         # identifiant SPDX connu de l'application
                source = info.get("source")
                self.assertIsInstance(source, dict)
                self.assertEqual(set(source), set(LANGUAGES))
                self.assertTrue(all(text.strip() for text in source.values()))

    def test_credits_name_an_author_and_a_known_license(self):
        for key, info in _models():
            for credit in info.get("credits", []):
                with self.subTest(model=key, credit=credit.get("author")):
                    self.assertTrue(credit.get("author"))
                    self.assertIn(credit.get("license"), LICENSES)

    def test_the_packages_declare_every_license_used(self):
        used = set()
        for _key, info in _models():
            used.add(info["license"])
            used.update(credit["license"] for credit in info.get("credits", []))
        with open(os.path.join(REPO, "packaging", "fedora", "laser-studio-pro.spec"), encoding="utf-8") as f:
            spec_license = next(line for line in f if line.startswith("License:"))
        with open(os.path.join(REPO, "packaging", "debian", "debian", "copyright"), encoding="utf-8") as f:
            copyright_text = f.read()
        for license_id in used:
            with self.subTest(license=license_id):
                self.assertIn(license_id, spec_license)
                self.assertIn(f"License: {license_id}", copyright_text)

    def test_no_file_keeps_a_personal_path(self):
        for folder, _dirs, files in os.walk(LIBRARY):
            for name in files:
                if not name.endswith(TEXT_FILES):
                    continue
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8", errors="replace") as f:
                    match = PERSONAL_PATH.search(f.read())
                with self.subTest(file=os.path.relpath(path, LIBRARY)):
                    self.assertIsNone(match, match and match.group(0))


if __name__ == "__main__":
    unittest.main()
