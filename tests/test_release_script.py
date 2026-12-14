"""Script de publication (tools/release.py) : les fragments de changelog.d/ deviennent la section du CHANGELOG et le
brouillon des notes de version, et chaque fichier qui porte la version est mis à jour. Joué sur une copie des
fichiers concernés, dans un dossier temporaire."""
import contextlib
import io
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import release  # noqa: E402

FILES = ("CHANGELOG.md", "src/laser_studio/core/version.py",
         "packaging/fedora/laser-studio-pro.spec", "packaging/linux/io.github.jgood3d.LaserStudioPro.metainfo.xml")


class ReleaseScriptTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root)
        for name in FILES:
            os.makedirs(os.path.dirname(os.path.join(self.root, name)), exist_ok=True)
            shutil.copy(os.path.join(REPO, name), os.path.join(self.root, name))
        self.fragments = os.path.join(self.root, "changelog.d")
        os.makedirs(self.fragments)
        self.fragment("README.md", "ignoré")
        self.fragment("taille.ajoute.md", "**Largeur et hauteur.** Détail de la nouveauté.")
        self.fragment("port.corrige.md", "**Port retrouvé.** Détail de la correction.")
        for name, value in (("REPO", self.root), ("FRAGMENTS", self.fragments)):
            patcher = mock.patch.object(release, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        patcher = mock.patch.object(release.subprocess, "run")     # carte des signaux et auteur git
        self.run_mock = patcher.start()
        self.addCleanup(patcher.stop)
        self.run_mock.return_value.stdout = "Julien"

    def fragment(self, name, text):
        with open(os.path.join(self.fragments, name), "w", encoding="utf-8") as f:
            f.write(text + "\n")

    def test_release(self):
        old = release.current_version()
        major, minor, patch = release.as_tuple(old)
        new = f"{major}.{minor}.{patch + 1}"
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(release.main([new, "--date", "2099-01-05"]), 0)
        self.assertEqual(release.current_version(), new)
        changelog = release.read("CHANGELOG.md")
        section = changelog[changelog.index(f"## [{new}] — 2099-01-05"):changelog.index(f"## [{old}]")]
        self.assertLess(section.index("### Ajouté\n**Largeur"), section.index("### Corrigé\n**Port"))
        self.assertEqual(sorted(os.listdir(self.fragments)), ["README.md"])        # fragments rangés, supprimés
        spec = release.read("packaging/fedora/laser-studio-pro.spec")
        self.assertIn(f"%global base_version {new}\n", spec)
        self.assertIn(f"%changelog\n* Mon Jan 05 2099 Julien <Julien> - {new}-1\n- Version {new}\n", spec)
        self.assertRegex(spec, r"\nRelease:\s+1%")
        metainfo = release.read("packaging/linux/io.github.jgood3d.LaserStudioPro.metainfo.xml")
        self.assertRegex(metainfo, rf'\n  <releases>\n    <release version="{new}" date="2099-01-05">\n      '
                                   rf'<description>\n        <p>TO WRITE</p>\n      </description>\n    </release>\n'
                                   rf'    <release version="{old}"')
        notes = release.read(f"RELEASE_NOTES_{new}.md")
        self.assertTrue(notes.startswith(f"## [{new}]"))
        self.assertIn("### Nouveautés\n- **Largeur et hauteur**\n", notes)

    def test_refusals(self):
        old = release.current_version()
        for argv in ([old], ["3.1"], ["99.0.0", "--date", "hier"]):
            with self.subTest(argv=argv), self.assertRaises(SystemExit), \
                    contextlib.redirect_stderr(io.StringIO()):
                release.main(argv)
        self.fragment("oubli.supprime.md", "**Rubrique inconnue.**")
        with self.assertRaises(SystemExit):
            release.load_fragments(self.fragments)
        self.assertEqual(release.current_version(), old)                       # rien n'a été écrit

    def test_preview_writes_nothing(self):
        with mock.patch("builtins.print") as printed:
            release.main(["--apercu"])
        self.assertIn("**Largeur et hauteur.**", printed.call_args.args[0])
        self.assertEqual(len(os.listdir(self.fragments)), 3)


if __name__ == "__main__":
    unittest.main()
