"""Publication de la bibliothèque (tools/library_release.py, .github/workflows/library.yml), sans réseau : zip
déterministe, manifeste, SHA256SUMS, ordre d'envoi et contenus conservés sur une fausse release GitHub."""
import contextlib
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

import support  # noqa: F401
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "tools"))

import library_release as release  # noqa: E402

from laser_studio_plugins.tools.library import package  # noqa: E402

SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="10mm" height="10mm" viewBox="0 0 10 10"/>'
WORKFLOW = os.path.join(REPO, ".github", "workflows", "library.yml")
NOW = datetime.datetime(2027, 1, 2, 3, 4, 5)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


class FakeGitHub:
    """Release en mémoire. `fail_on` : (opération, nom) qui échoue, comme une coupure pendant la publication."""

    def __init__(self):
        self.data = None
        self.files = {}              # name -> (id, content, creation rank)
        self.log = []
        self.fail_on = None
        self.flags = {}
        self._next = 0

    def _do(self, operation, name):
        if self.fail_on == (operation, name):
            raise release.GitHubError("coupure")
        self.log.append((operation, name))

    def _name(self, asset_id):
        return next(name for name, (number, _c, _r) in self.files.items() if number == asset_id)

    def release(self):
        if self.data is None:
            return None
        return {**self.data, "assets": [{"id": number, "name": name, "created_at": f"{rank:04d}"}
                                        for name, (number, _content, rank) in self.files.items()]}

    def create(self, title, prerelease):
        self._do("create", title)
        self.data = {"id": 1, "body": ""}
        self.flags["prerelease"] = prerelease
        return self.release()

    def describe(self, _release_id, _title, body, _prerelease):
        self._do("describe", "")
        self.data["body"] = body

    def download(self, asset_id):
        return self.files[self._name(asset_id)][1]

    def upload(self, name, data):
        self._do("upload", name)
        assert name not in self.files
        self._next += 1
        self.files[name] = (self._next, data, self._next)

    def delete(self, asset_id):
        name = self._name(asset_id)
        self._do("delete", name)
        del self.files[name]

    def rename(self, asset_id, name):
        self._do("rename", name)
        assert name not in self.files
        self.files[name] = self.files.pop(self._name(asset_id))

    def manifest(self, channel="dev"):
        return json.loads(self.files[f"{channel}.json"][1])

    def archives(self):
        return sorted(name for name in self.files if name.endswith(".zip"))


class Case(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.root = os.path.join(self.tmp, "library")
        self.model("signs/plaque", "Plaque")
        write(os.path.join(self.root, "README.md"), "pour les auteurs")
        write(os.path.join(self.root, "_labels.json"), "{}")

    def model(self, key, title, body=SVG):
        write(os.path.join(self.root, *key.split("/"), "m.svg"), body)
        write(os.path.join(self.root, *key.split("/"), "info.json"), json.dumps({"title": {"fr": title}}))

    def build(self, channel="dev", now=NOW, version="3.0.9"):
        out = os.path.join(self.tmp, "out")
        shutil.rmtree(out, ignore_errors=True)
        return out, release.build(channel, out, self.root, now, version)


class BuildTests(Case):
    def test_same_content_gives_the_same_archive(self):
        first = release.build_zip(self.root)
        copy = os.path.join(self.tmp, "copie")
        for name in sorted(release.library_files(self.root), reverse=True):        # other order, other dates, rights
            target = os.path.join(copy, *name.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copyfile(os.path.join(self.root, *name.split("/")), target)
            os.utime(target, (1, 1))
            os.chmod(target, 0o700)
        self.assertEqual(release.build_zip(copy), first)
        write(os.path.join(copy, "signs", "plaque", "m.svg"), SVG + "\n")
        self.assertNotEqual(release.build_zip(copy), first)

    def test_manifest_and_sums_describe_the_archive(self):
        out, manifest = self.build()
        self.assertEqual(sorted(os.listdir(out)), sorted([manifest.file, "SHA256SUMS", "dev.json"]))
        self.assertRegex(manifest.file, r"^bibliotheque-dev-2027-01-02-[0-9a-f]{8}\.zip$")
        with open(os.path.join(out, manifest.file), "rb") as f:
            data = f.read()
        with open(os.path.join(out, "dev.json"), encoding="utf-8") as f:
            content = json.load(f)
        self.assertEqual(content, {
            "format": package.LIBRARY_FORMAT, "channel": "dev", "date": "2027-01-02T03:04:05Z", "app_version": "3.0.9",
            "file": manifest.file, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "models": 1})
        self.assertEqual(package.parse_manifest(content, "dev"), manifest)
        with open(os.path.join(out, "SHA256SUMS"), encoding="utf-8") as f:
            self.assertEqual(f.read(), f"{manifest.sha256}  {manifest.file}\n")

    @unittest.skipUnless(shutil.which("sha256sum"), "environnement : sha256sum absent")
    def test_sums_are_read_by_sha256sum(self):
        out, manifest = self.build()
        command = ["sha256sum", "-c", "SHA256SUMS"]
        self.assertEqual(subprocess.run(command, cwd=out, capture_output=True).returncode, 0)
        with open(os.path.join(out, manifest.file), "ab") as f:
            f.write(b"x")
        self.assertNotEqual(subprocess.run(command, cwd=out, capture_output=True).returncode, 0)

    def test_an_unexpected_file_stops_the_publication(self):
        for name in ("signs/plaque/outil.py", "signs/plaque/été.svg", "signs/plaque/sous/dossier/a.svg"):
            with self.subTest(name):
                path = os.path.join(self.root, *name.split("/"))
                write(path, "x")
                with self.assertRaises(SystemExit) as caught:
                    release.build_zip(self.root)
                self.assertIn(name, str(caught.exception))
                os.unlink(path)

    def test_the_provided_library_can_be_published(self):
        """Chaque fichier de resources/library/ passe les contrôles faits par le logiciel à la réception."""
        with zipfile.ZipFile(io.BytesIO(release.build_zip(release.LIBRARY))) as archive:
            entries = package.check_archive(archive)
        self.assertNotIn("README.md", [entry.filename for entry in entries])
        self.assertIn("_labels.json", [entry.filename for entry in entries])


class PublishTests(Case):
    def setUp(self):
        super().setUp()
        self.github = FakeGitHub()

    def publish(self, day=2, channel="dev"):
        out, manifest = self.build(channel, NOW.replace(day=day))
        with contextlib.redirect_stdout(io.StringIO()):
            return release.publish(channel, out, self.github), manifest

    def assert_coherent(self, channel="dev"):
        """Ce que lit un utilisateur à cet instant : le manifeste désigne un zip présent, à la bonne empreinte."""
        manifest = self.github.manifest(channel)
        self.assertEqual(hashlib.sha256(self.github.files[manifest["file"]][1]).hexdigest(), manifest["sha256"])

    def assert_sums_cover_every_archive(self):
        expected = {name: hashlib.sha256(self.github.files[name][1]).hexdigest() for name in self.github.archives()}
        self.assertEqual(self.github.files["SHA256SUMS"][1].decode(), release.sums_text(expected))

    def test_first_publication_creates_the_release(self):
        done, manifest = self.publish()
        self.assertTrue(done)
        self.assertEqual(self.github.log[0], ("create", "Bibliothèque (dev)"))
        self.assertTrue(self.github.flags["prerelease"])
        self.assertEqual(set(self.github.files), {manifest.file, "SHA256SUMS", "dev.json"})
        self.assertIn("Première publication", self.github.data["body"])
        self.assert_coherent()

    def test_the_stable_channel_is_not_a_prerelease(self):
        self.publish(channel="stable")
        self.assertFalse(self.github.flags["prerelease"])
        self.assertEqual(self.github.manifest("stable")["channel"], "stable")

    def test_same_content_publishes_nothing(self):
        self.publish()
        self.github.log.clear()
        self.assertFalse(self.publish(day=9)[0])
        self.assertEqual(self.github.log, [])

    def test_the_manifest_is_replaced_last(self):
        self.publish()
        self.github.log.clear()
        self.model("signs/autre", "Autre")
        self.publish(day=3)
        names = [name for _operation, name in self.github.log]
        self.assertEqual(self.github.log[-1], ("rename", "dev.json"))
        self.assertLess(max(i for i, name in enumerate(names) if name.startswith("SHA256SUMS")),
                        min(i for i, name in enumerate(names) if name.startswith("dev.json")))

    def test_only_the_last_archives_are_kept_and_listed(self):
        for day in range(2, 8):
            self.model("signs/plaque", f"Plaque {day}")
            _done, manifest = self.publish(day=day)
            self.assert_coherent()
            self.assert_sums_cover_every_archive()
        self.assertEqual([name[17:27] for name in self.github.archives()], ["2027-01-05", "2027-01-06", "2027-01-07"])
        self.assertIn(manifest.file, self.github.archives())

    def test_an_interruption_leaves_the_previous_library_online_then_is_repaired(self):
        self.publish()
        before = self.github.manifest()
        self.model("signs/autre", "Autre")
        _out, new = self.build(now=NOW.replace(day=3))
        for step in (("upload", new.file), ("upload", "SHA256SUMS.new"), ("rename", "SHA256SUMS"), ("describe", ""),
                     ("upload", "dev.json.new")):
            with self.subTest(step):
                self.github.fail_on = step
                with self.assertRaises(release.GitHubError):
                    self.publish(day=3)
                self.assertEqual(self.github.manifest(), before)
                self.assert_coherent()
        self.github.fail_on = None
        self.assertTrue(self.publish(day=3)[0])
        self.assertEqual(self.github.manifest()["sha256"], new.sha256)
        self.assert_sums_cover_every_archive()
        self.assertFalse([name for name in self.github.files if name.endswith(".new")])

    def test_a_cut_during_the_last_step_is_repaired(self):
        self.publish()
        self.model("signs/autre", "Autre")
        self.github.fail_on = ("rename", "dev.json")
        with self.assertRaises(release.GitHubError):
            self.publish(day=3)
        self.github.fail_on = None
        self.publish(day=3)
        self.assert_coherent()

    def test_an_altered_upload_is_not_announced(self):
        self.publish()
        before = self.github.manifest()
        upload = self.github.upload
        self.github.upload = lambda name, data: upload(name, data[:-1])
        self.model("signs/autre", "Autre")
        with self.assertRaises(SystemExit):
            self.publish(day=3)
        self.assertEqual(self.github.manifest(), before)

    def test_the_news_say_what_changed(self):
        self.model("signs/ancien", "Ancien modèle")
        self.publish()
        shutil.rmtree(os.path.join(self.root, "signs", "ancien"))
        self.model("signs/plaque", "Plaque", SVG + "\n")
        self.model("signs/neuf", "Modèle neuf")
        self.publish(day=3)
        latest, older = self.github.data["body"].split(release.NEWS_HEADING)[1:]
        self.assertTrue(latest.startswith("03/01/2027"))
        for line in ("- Nouveau : Modèle neuf", "- Modifié : Plaque", "- Retiré : Ancien modèle"):
            self.assertIn(line, latest)
        self.assertIn("Première publication", older)

    def test_a_failure_of_github_is_not_taken_for_a_missing_release(self):
        github = release.GitHub("a/b", "bibliotheque-dev")
        for message, expected in (("gh: Not Found (HTTP 404)", None), ("gh: Server Error (HTTP 502)", "erreur")):
            def fail(*_args, message=message):
                raise release.GitHubError(message)
            github._gh = fail
            if expected is None:
                self.assertIsNone(github.release())
            else:
                self.assertRaises(release.GitHubError, github.release)

    def test_the_release_is_never_the_latest(self):
        calls = []
        github = release.GitHub("a/b", "bibliotheque-stable")
        github._gh = lambda *args: calls.append(args) or b"{}"
        github.create("t", False)
        github.describe(1, "t", "b", False)
        for call in calls:
            self.assertIn("make_latest=false", call)


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        import yaml
        with open(WORKFLOW, encoding="utf-8") as f:
            self.workflow = yaml.safe_load(f)

    def test_rights_branches_and_guard(self):
        triggers = self.workflow[True]                    # YAML 1.1 reads "on" as true
        self.assertEqual(triggers["push"]["branches"], ["Dev", "main"])
        self.assertIn("workflow_dispatch", triggers)
        self.assertEqual(self.workflow["permissions"], {"contents": "read"})
        self.assertFalse(self.workflow["concurrency"]["cancel-in-progress"])
        publish, build = self.workflow["jobs"]["publish"], self.workflow["jobs"]["build"]
        self.assertNotIn("permissions", build)
        self.assertEqual(publish["permissions"], {"contents": "write"})
        self.assertEqual(publish["needs"], "build")
        self.assertIn(f"github.repository == '{package.REPOSITORY}'", publish["if"])

    def test_the_tags_do_not_launch_the_build_of_a_version(self):
        for channel in package.CHANNELS:
            self.assertFalse(package.release_tag(channel).startswith("v"))
            self.assertIn(channel, release.TITLES)

    def test_the_publication_does_not_need_the_application(self):
        """Le job de publication n'installe rien : publish n'importe que la bibliothèque standard."""
        code = ("import sys; sys.path.insert(0, 'tools'); import library_release; "
                "sys.exit(any(m.startswith(('laser_', 'PyQt6')) for m in sys.modules))")
        self.assertEqual(subprocess.run([sys.executable, "-c", code], cwd=REPO).returncode, 0)
        with open(os.path.join(REPO, "tools", "library_release.py"), encoding="utf-8") as f:
            source = f.read()
        body = re.search(r"\ndef publish\(.*?\n\ndef main", source, re.DOTALL).group(0)
        self.assertNotIn("package()", body)


if __name__ == "__main__":
    unittest.main()
