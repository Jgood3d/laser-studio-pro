"""Mise à jour de la bibliothèque depuis Laser Studio Pro (package.py, download.py, installed.py,
update_dialog.py), sans réseau : les fichiers de la release sont servis par une fausse fonction d'ouverture
d'adresse."""
import email.message
import hashlib
import http.client
import io
import json
import os
import shutil
import stat
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
import zipfile
from unittest import mock

import support
from job_fakes import memory_preferences

from laser_common import https
from laser_studio.core import update_check
from laser_studio_plugins.tools.library import catalog, download, package

try:
    from PyQt6.QtCore import Qt

    from laser_studio_plugins.tools.library import build as library_build, installed, thumbnails
    from laser_studio_plugins.tools.library.dialog import LibraryDetails, LibraryDialog
    from laser_studio_plugins.tools.library.update_dialog import UpdateDialog
    from laser_studio.plugin_loader import tool_plugins
    tool_plugins()                   # the texts of the plugin join the translations
except ImportError:  # PyQt6 missing
    installed = None

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
       'width="20mm" height="20mm" viewBox="0 0 20 20"><g inkscape:groupmode="layer" inkscape:label="Cut">'
       '<rect width="10" height="10" style="fill:none;stroke:#ff0000"/></g></svg>')
VERSION = "3.0.9"


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def zip_of(entries):
    """Zip des (nom ou ZipInfo, contenu), sans aucun contrôle."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, content in entries:
            archive.writestr(name, content)
    return buffer.getvalue()


def library_zip(*models):
    """Bibliothèque téléchargeable : un modèle par clé « catégorie/dossier »."""
    return zip_of([(f"{key}/m.svg", SVG) for key in models])


class Server:
    """Les fichiers de la release d'un canal, et les adresses demandées."""

    def __init__(self):
        self.files = {}
        self.asked = []
        self.read_hook = None            # called at each block: cut, cancellation

    def publish(self, data, models=1, channel="stable", **changes):
        name = f"bibliotheque-{channel}-2027-01-02-{hashlib.sha256(data).hexdigest()[:8]}.zip"
        manifest = {"format": 1, "channel": channel, "date": "2027-01-02T03:04:05Z", "app_version": VERSION,
                    "file": name, "size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "models": models,
                    **changes}
        self.files[package.file_url(channel, name)] = data
        self.files[package.file_url(channel, f"{channel}.json")] = json.dumps(manifest).encode()
        return manifest

    def open(self, url):
        self.asked.append(url)
        if url not in self.files:
            raise urllib.error.HTTPError(url, 404, "Not Found", email.message.Message(), io.BytesIO())
        response = io.BytesIO(self.files[url])
        read = response.read1

        def read1(size):
            if self.read_hook and url.endswith(".zip"):
                self.read_hook()
            return read(min(size, 64))
        response.read1 = read1
        return response


class PackageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def extract(self, data):
        path, folder = os.path.join(self.tmp, "a.zip"), os.path.join(self.tmp, "sortie")
        with open(path, "wb") as f:
            f.write(data)
        package.extract_archive(path, folder)
        return folder

    def test_versions(self):
        self.assertEqual(package.parse_version("3.0.10-dev"), (3, 0, 10))
        self.assertGreater(package.parse_version("3.0.10"), package.parse_version("3.0.9"))
        for text in ("", "3", None, 3, "v3.0.9"):
            self.assertIsNone(package.parse_version(text))

    def test_manifest_fields_are_checked(self):
        good = Server().publish(library_zip("a/b"))
        self.assertEqual(package.parse_manifest(good, "stable").as_dict(), good)
        wrong = {"channel": "dev", "date": "hier", "app_version": "?", "file": "../a.zip", "size": -1,
                 "sha256": "ABC", "models": True}
        for name, value in wrong.items():
            with self.subTest(name), self.assertRaises(package.LibraryUpdateError) as caught:
                package.parse_manifest({**good, name: value}, "stable")
            self.assertEqual((caught.exception.code, caught.exception.detail), ("manifest", name))
        for data in ([], None, {}, {**good, "format": "1"}):
            self.assertRaises(package.LibraryUpdateError, package.parse_manifest, data)

    def test_a_too_recent_format_is_said_before_reading_the_rest(self):
        with self.assertRaises(package.LibraryUpdateError) as caught:
            package.parse_manifest({"format": package.LIBRARY_FORMAT + 1})
        self.assertEqual(caught.exception.code, "format")

    def test_an_aberrant_size_is_refused(self):
        manifest = Server().publish(b"x", size=package.MAX_ARCHIVE_BYTES + 1)
        with self.assertRaises(package.LibraryUpdateError) as caught:
            package.parse_manifest(manifest)
        self.assertEqual(caught.exception.code, "too_big")

    def test_a_good_archive_is_extracted(self):
        folder = self.extract(zip_of([("_labels.json", "{}"), ("a/b/m.svg", SVG)]))
        with open(os.path.join(folder, "a", "b", "m.svg"), encoding="utf-8") as f:
            self.assertEqual(f.read(), SVG)

    def test_trapped_archives_are_refused_before_writing_anything(self):
        link = zipfile.ZipInfo("a/b/lien.svg")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        traps = {
            "parent": [("../m.svg", "x")], "parent inside": [("a/../../m.svg", "x")], "absolute": [("/a/m.svg", "x")],
            "drive": [("C:/m.svg", "x")], "backslash": [("a\\..\\..\\m.svg", "x")], "device": [("a/b/con.svg", "x")],
            "program": [("a/b/outil.py", "x")], "no type": [("a/b/outil", "x")], "folder": [("a/b.svg/", "")],
            "link": [(link, "/etc/passwd")], "case duplicate": [("a/b/m.svg", "x"), ("a/b/M.SVG", "y")],
            "file and folder": [("a/b.svg", "x"), ("a/b.svg/m.svg", "y")], "deep": [("a/b/c/m.svg", "x")],
        }
        for label, entries in traps.items():
            with self.subTest(label):
                with self.assertRaises(package.LibraryUpdateError) as caught:
                    self.extract(zip_of([("a/b/ok.svg", "x"), *entries]))
                self.assertEqual(caught.exception.code, "archive")
                self.assertEqual(os.listdir(self.tmp), ["a.zip"])

    def test_duplicates_and_bombs_are_refused(self):
        with self.assertWarns(UserWarning):
            double = zip_of([("a/b/m.svg", "x"), ("a/b/m.svg", "y")])
        with self.assertRaises(package.LibraryUpdateError):
            self.extract(double)
        for limit in ("MAX_UNPACKED_BYTES", "MAX_FILES"):
            with mock.patch.object(package, limit, 1), self.assertRaises(package.LibraryUpdateError) as caught:
                self.extract(zip_of([("a/b/m.svg", "xx"), ("a/b/n.svg", "xx")]))
            self.assertEqual(caught.exception.code, "too_big")

    def test_an_understated_size_does_not_pass(self):
        """Taille décompressée annoncée plus petite que la vraie : le contrôle d'avant l'extraction est trompé."""
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("a/b/m.svg", b"0" * 100_000)
        data = buffer.getvalue().replace((100_000).to_bytes(4, "little"), (10).to_bytes(4, "little"))
        with self.assertRaises(package.LibraryUpdateError) as caught:
            self.extract(data)
        self.assertEqual(caught.exception.code, "archive")

    def test_something_else_than_a_zip(self):
        with self.assertRaises(package.LibraryUpdateError) as caught:
            self.extract(b"<html>erreur</html>")
        self.assertEqual(caught.exception.code, "archive")


class HttpsTests(unittest.TestCase):
    def test_only_https_addresses_even_after_a_redirect(self):
        for url in ("http://github.com/a", "file:///etc/passwd", "ftp://github.com/a"):
            with self.assertRaises(package.LibraryUpdateError) as caught:
                download.open_url(url)
            self.assertEqual(caught.exception.code, "insecure")
        request = urllib.request.Request("https://github.com/a")
        redirect = https.HttpsRedirects().redirect_request
        headers = email.message.Message()
        self.assertEqual(redirect(request, None, 302, "", headers, "https://example.org/b").full_url,
                         "https://example.org/b")
        with self.assertRaises(https.InsecureAddress):
            redirect(request, None, 302, "", headers, "http://example.org/b")

    def test_certificates_are_always_checked(self):
        import ssl
        context = https.ssl_context()
        self.assertEqual((context.verify_mode, context.check_hostname), (ssl.CERT_REQUIRED, True))

    @unittest.skipIf(os.name == "nt", "environnement : magasin de certificats de Windows")
    def test_authorities_of_the_system_when_python_does_not_find_its_own(self):
        """AppImage et macOS : Python cherche les autorités là où elles étaient sur la machine de compilation."""
        missing = mock.Mock(cafile=None)
        with mock.patch.object(https.ssl, "get_default_verify_paths", return_value=missing), \
                mock.patch.object(https.ssl, "create_default_context") as context, \
                mock.patch.object(https.os.path, "isfile", side_effect=lambda p: p == https.CA_BUNDLES[1]):
            https.ssl_context()
        context.return_value.load_verify_locations.assert_called_once_with(cafile=https.CA_BUNDLES[1])

    def test_network_errors_have_one_type(self):
        for error in (urllib.error.URLError("pas de réseau"), TimeoutError("trop long"), http.client.BadStatusLine("")):
            def opener(_url, error=error):
                raise error
            with self.assertRaises(package.LibraryUpdateError) as caught:
                download.fetch_json("https://x", download.Task(), opener)
            self.assertEqual(caught.exception.code, "network")

    def test_cancel_and_commit_exclude_each_other(self):
        task = download.Task()
        task.commit()
        self.assertFalse(task.cancel())
        task = download.Task()
        self.assertTrue(task.cancel())
        self.assertRaises(download.Cancelled, task.commit)


@unittest.skipIf(installed is None, "PyQt6 non importable ici")
class InstallCase(unittest.TestCase):
    """Un dossier de données vide, une fausse release, et la bibliothèque d'origine `provided` (signs/origine)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data = os.path.join(tmp.name, "data")
        self.app_dir = os.path.join(tmp.name, "app")
        self.bundle = os.path.join(tmp.name, "bundle")
        os.mkdir(self.data)
        write(os.path.join(self.bundle, "resources", "library", "signs", "origine", "m.svg"), SVG)
        from laser_studio.core import paths
        for patch in (mock.patch.object(installed, "user_data_dir", lambda: self.data),
                      mock.patch.object(installed, "app_version", lambda: VERSION),
                      mock.patch.object(paths, "get_app_dir", lambda: self.app_dir),
                      mock.patch.object(paths, "get_bundle_dir", lambda: self.bundle)):
            patch.start()
            self.addCleanup(patch.stop)
        self.server = Server()

    def install(self, channel="stable", task=None):
        return installed.install(channel, task or download.Task(), self.server.open)

    def keys(self):
        """Modèles que montrerait la fenêtre."""
        return sorted(item.key for c in catalog.load_catalog(catalog.library_roots()) for item in c.items)

    def leftovers(self):
        base = os.path.join(self.data, installed.DIRNAME)
        return sorted(os.listdir(base)) if os.path.isdir(base) else []

    def assert_refused(self, code, channel="stable"):
        before, files = self.keys(), self.leftovers()
        with self.assertRaises(package.LibraryUpdateError) as caught:
            self.install(channel)
        self.assertEqual(caught.exception.code, code)
        self.assertEqual((self.keys(), self.leftovers()), (before, files))      # nothing changed, nothing left


class InstallTests(InstallCase):
    def test_the_downloaded_library_replaces_the_provided_one(self):
        self.server.publish(library_zip("signs/a", "signs/b"), 2)
        self.assertEqual(self.install(), installed.INSTALLED)
        self.assertEqual(self.keys(), ["signs/a", "signs/b"])                     # signs/origine is gone
        status = installed.status()
        self.assertEqual((status.manifest.channel, status.manifest.date[:10]), ("stable", "2027-01-02"))
        self.server.publish(library_zip("signs/b"))
        self.install()
        self.assertEqual(self.keys(), ["signs/b"])                                # signs/a removed too
        self.assertEqual(len(self.leftovers()), 2)                                # installed.json and one folder

    def test_the_folder_added_by_hand_is_kept_and_read_first(self):
        by_hand = os.path.join(self.app_dir, "resources", "library")
        write(os.path.join(by_hand, "signs", "a", "mien.svg"), SVG)
        self.assertEqual(self.keys(), ["signs/a", "signs/origine"])
        self.server.publish(library_zip("signs/a", "signs/b"), 2)
        self.install()
        self.assertEqual(self.keys(), ["signs/a", "signs/b"])
        item = catalog.load_catalog(catalog.library_roots())[0].items[0]
        self.assertTrue(item.svg_path.endswith("mien.svg"))
        installed.restore()
        self.assertEqual(os.listdir(os.path.join(by_hand, "signs", "a")), ["mien.svg"])

    def test_return_to_the_provided_library(self):
        self.server.publish(library_zip("signs/a"))
        self.install()
        installed.restore()
        self.assertEqual((self.keys(), self.leftovers()), (["signs/origine"], []))
        installed.restore()                                                       # twice: harmless

    def test_the_same_library_is_not_downloaded_twice(self):
        self.server.publish(library_zip("signs/a"))
        self.install()
        self.server.asked.clear()
        self.assertEqual(self.install(), installed.UP_TO_DATE)
        self.assertEqual(self.server.asked, [package.file_url("stable", "stable.json")])

    def test_from_one_channel_to_the_other(self):
        self.server.publish(library_zip("signs/a"))
        self.server.publish(library_zip("signs/a", "signs/essai"), 2, "dev")
        self.install()
        self.install("dev")
        self.assertEqual((installed.status().manifest.channel, len(self.keys())), ("dev", 2))
        self.install()
        self.assertEqual((installed.status().manifest.channel, self.keys()), ("stable", ["signs/a"]))

    def test_refusals_leave_the_library_as_it_was(self):
        good = library_zip("signs/a")
        cases = {
            "checksum": lambda: self.server.publish(good, sha256="0" * 64),
            "network": lambda: self.server.publish(good, size=len(good) + 10),        # cut before the end
            "too_big": lambda: self.server.publish(good, size=len(good) - 10),
            "format": lambda: self.server.publish(good, format=99),
            "older": lambda: self.server.publish(good, app_version="3.0.8"),
            "archive": lambda: self.server.publish(zip_of([("../../pirate.svg", SVG)])),
            "invalid": lambda: self.server.publish(good, models=2),
            "manifest": lambda: self.server.publish(good, channel="stable", file="ailleurs/a.zip"),
        }
        for first in (False, True):                    # with the provided library, then with a downloaded one
            if first:
                self.server.publish(library_zip("signs/ancien"))
                self.install()
            for code, publish in cases.items():
                with self.subTest(code, installed=first):
                    publish()
                    self.assert_refused(code)
        self.server.files.clear()
        self.assert_refused("not_found")

    def test_the_fingerprint_is_checked_before_opening_the_archive(self):
        self.server.publish(library_zip("signs/a"), sha256="0" * 64)
        with mock.patch.object(installed, "extract_archive") as extract:
            self.assert_refused("checksum")
        extract.assert_not_called()

    def test_an_unreadable_model_is_refused(self):
        self.server.publish(zip_of([("signs/a/m.svg", SVG), ("signs/a/info.json", '{"credits": 3}')]))
        self.assert_refused("invalid")

    def test_cut_and_full_disk(self):
        self.server.publish(library_zip("signs/a"))

        def cut():
            raise ConnectionResetError("coupure")
        self.server.read_hook = cut
        self.assert_refused("network")
        self.server.read_hook = None
        with mock.patch.object(installed, "extract_archive", side_effect=OSError(28, "No space left")):
            self.assert_refused("disk")
        with mock.patch.object(installed, "atomic_write_json", side_effect=OSError(28, "No space left")):
            self.assert_refused("disk")

    def test_cancellation_at_any_block(self):
        self.server.publish(library_zip("signs/a", "signs/b"), 2)
        for block in range(4):
            task, count = download.Task(), iter(range(100))
            self.server.read_hook = lambda task=task, count=count, block=block: (
                task.cancel() if next(count) == block else None)
            with self.assertRaises(download.Cancelled):
                self.install(task=task)
            self.assertEqual((self.keys(), self.leftovers()), (["signs/origine"], []))

    def test_never_in_the_folder_of_the_application(self):
        """get_autosave_dir se rabat sur le dossier de l'application quand celui de l'utilisateur est impossible."""
        self.server.publish(library_zip("signs/a"))
        os.makedirs(self.app_dir)
        with mock.patch.object(installed, "user_data_dir", lambda: self.app_dir):
            self.assert_refused("disk")
        self.assertEqual(os.listdir(self.app_dir), [])

    def test_a_more_recent_application_uses_its_own_library(self):
        self.server.publish(library_zip("signs/a"))
        self.install()
        for version, keys, problem in (("3.0.9-dev", ["signs/a"], ""), ("3.0.8", ["signs/a"], ""),
                                       ("3.0.10", ["signs/origine"], "older")):
            with mock.patch.object(installed, "app_version", lambda version=version: version):
                self.assertEqual((self.keys(), installed.status().problem), (keys, problem), version)

    def test_a_damaged_installation_never_prevents_the_window_from_opening(self):
        def folder():
            return os.path.join(self.data, installed.DIRNAME, next(n for n in self.leftovers() if n.startswith("lib")))

        def state(text):
            write(os.path.join(self.data, installed.DIRNAME, installed.STATE_FILE), text)
        damages = {
            "model removed": lambda: os.unlink(os.path.join(folder(), "signs", "a", "m.svg")),
            "folder removed": lambda: shutil.rmtree(folder()),
            "unreadable model": lambda: write(os.path.join(folder(), "signs", "a", "info.json"), '{"texts": [1]}'),
            "state cut": lambda: state('{"folder": "lib'),
            "state empty": lambda: state(""),
            "state of another shape": lambda: state("[]"),
            "folder elsewhere": lambda: state('{"folder": "../..", "manifest": {}}'),
        }
        for label, damage in damages.items():
            with self.subTest(label):
                self.server.publish(library_zip("signs/a", "signs/b"), 2)
                self.install()
                self.assertEqual(self.keys(), ["signs/a", "signs/b"])
                damage()
                self.assertEqual((self.keys(), installed.status().problem), (["signs/origine"], "damaged"))
                self.assertIsNotNone(library_build.request(None, None))
                self.assertEqual(self.install(), installed.INSTALLED)               # repaired by a new download
                installed.restore()

    def test_an_interrupted_download_is_removed_later(self):
        base = os.path.join(self.data, installed.DIRNAME)
        os.makedirs(os.path.join(base, "staging-vieux"))
        os.makedirs(os.path.join(base, "staging-en-cours"))
        os.utime(os.path.join(base, "staging-vieux"), (1, 1))
        self.server.publish(library_zip("signs/a"))
        self.install()
        self.assertNotIn("staging-vieux", self.leftovers())
        self.assertIn("staging-en-cours", self.leftovers())


@unittest.skipIf(installed is None, "PyQt6 non importable ici")
class NewerModelTests(unittest.TestCase):
    """Un modèle que cette version ne sait pas faire est montré, pas importé."""

    def setUp(self):
        self.app = support.qapp()
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def item(self, info):
        write(os.path.join(self.tmp, "signs", "a", "m.svg"), SVG)
        write(os.path.join(self.tmp, "signs", "a", "info.json"), json.dumps(info))
        return catalog.load_catalog([self.tmp])[0].items[0]

    def test_which_models_ask_for_a_newer_application(self):
        block = {"parameters": [{"key": "a", "default": 1, "min": 0, "max": 2}]}
        for info, expected in (({}, False), ({"format": catalog.MODEL_FORMAT}, False),
                               ({"format": catalog.MODEL_FORMAT + 1}, True), ({"format": "2"}, True),
                               ({"parametric": {"builder": "chevalet-photo", **block}}, False),
                               ({"parametric": {"builder": "inconnu", **block}}, True),
                               ({"parametric": {"builder": ["x"], **block}}, True), ({"parametric": block}, True)):
            with self.subTest(info):
                self.assertEqual(self.item(info).needs_update, expected)

    def test_the_provided_models_work_with_this_version(self):
        from test_library import LIBRARY
        blocked = [i.key for c in catalog.load_catalog([LIBRARY]) for i in c.items if i.needs_update]
        self.assertEqual(blocked, [])

    def test_import_is_blocked_everywhere(self):
        item = self.item({"format": catalog.MODEL_FORMAT + 1})
        dialog = LibraryDialog(None, catalog.load_catalog([self.tmp]))
        self.addCleanup(dialog.deleteLater)
        dialog.finish_thumbnails()
        self.assertFalse(dialog.page_state.ready)
        self.assertIn("version plus récente", dialog.page_state.status)
        self.assertIn("Version plus récente", dialog.grid.item(0).text())
        dialog.accept()
        self.assertIsNone(dialog.chosen())
        details = LibraryDetails(None, item)
        self.addCleanup(details.deleteLater)
        details.finish_preview()
        self.assertEqual((details.state()[0], details.state()[2]), (False, "error"))
        ctx = mock.Mock()
        self.assertEqual(library_build.build(ctx, mock.Mock(item=item)), [])
        ctx.import_objects.assert_not_called()


class DialogCase(InstallCase):
    def setUp(self):
        super().setUp()
        self.app = support.qapp()
        patch = mock.patch.object(thumbnails, "_cache_dir", return_value=None)
        patch.start()
        self.addCleanup(patch.stop)
        real = installed.install
        patch = mock.patch.object(installed, "install",
                                  lambda channel, task, _opener=None: real(channel, task, self.server.open))
        patch.start()
        self.addCleanup(patch.stop)

    def dialog(self):
        dialog = UpdateDialog()
        self.addCleanup(dialog.deleteLater)
        return dialog

    def wait(self, condition):
        deadline = time.monotonic() + 20
        while not condition() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.005)
        self.assertTrue(condition())


class UpdateDialogTests(DialogCase):
    def test_nothing_is_asked_before_the_click(self):
        dialog = self.dialog()
        dialog.show()
        self.app.processEvents()
        self.assertEqual(self.server.asked, [])
        self.assertEqual(dialog.channel(), "stable")
        self.assertIn("d'origine", dialog.current_label.text())
        self.assertFalse(dialog.restore_button.isEnabled())

    def test_download_then_return_to_the_provided_library(self):
        self.server.publish(library_zip("signs/a"), channel="dev")
        dialog = self.dialog()
        dialog.channels["dev"].setChecked(True)
        dialog.download_button.click()
        self.assertTrue(dialog.busy())
        self.assertFalse(dialog.download_button.isEnabled())
        self.wait(lambda: not dialog.busy())
        self.assertTrue(dialog.changed)
        self.assertIn("2 janvier 2027", dialog.current_label.text())
        self.assertEqual(self.dialog().channel(), "dev")                       # offered again next time
        dialog.restore_button.click()
        self.assertEqual(self.keys(), ["signs/origine"])
        self.assertFalse(dialog.restore_button.isEnabled())

    def test_an_error_is_explained(self):
        self.server.publish(library_zip("signs/a"), format=7)
        dialog = self.dialog()
        dialog.start()
        self.wait(lambda: not dialog.busy())
        self.assertFalse(dialog.changed)
        self.assertIn("version plus récente", dialog.message_label.text())
        self.assertIn("n'a pas changé", dialog.message_label.text())

    def test_cancel_answers_at_once_even_if_the_network_does_not(self):
        self.server.publish(library_zip("signs/a"))
        reached, release = threading.Event(), threading.Event()
        self.addCleanup(release.set)

        def stuck():
            reached.set()
            release.wait(20)
        self.server.read_hook = stuck
        dialog = self.dialog()
        dialog.start()
        self.wait(reached.is_set)
        dialog.close_button.click()
        self.assertFalse(dialog.busy())
        self.assertIn("annulé", dialog.message_label.text())
        release.set()
        self.wait(lambda: not dialog._worker.busy())
        self.assertEqual((self.keys(), self.leftovers(), dialog.changed), (["signs/origine"], [], False))

    def test_every_reason_has_its_text(self):
        from laser_studio.i18n.translations import TRANSLATIONS
        from laser_studio_plugins.tools.library.update_dialog import error_text
        for code in ("network", "not_found", "insecure", "too_big", "manifest", "format", "older", "checksum",
                     "archive", "invalid", "disk"):
            self.assertTrue(TRANSLATIONS.get(f"library.update.err.{code}"), code)
            self.assertNotIn("library.update", error_text(package.LibraryUpdateError(code, "{x}")))
        self.assertIn("boum", error_text(RuntimeError("boum")))

    def test_the_grid_is_filled_again_without_restarting(self):
        page = LibraryDialog(None, catalog.load_catalog(catalog.library_roots()))
        self.addCleanup(page.deleteLater)
        self.assertEqual(page.current_item().key, "signs/origine")
        self.server.publish(library_zip("signs/a", "signs/b", "noel/c"), 3)

        def update(dialog):
            dialog.start()
            self.wait(lambda: not dialog.busy())
        with mock.patch.object(UpdateDialog, "exec", update):
            page.update_button.click()
        self.assertEqual((page.grid.count(), page.category_list.count()), (3, 3))
        self.assertTrue(page.page_state.ready)
        page.finish_thumbnails()


class NewsTests(DialogCase):
    """Message « De nouveaux modèles sont disponibles » en haut de la grille."""

    def setUp(self):
        super().setUp()
        memory_preferences(self)
        real = installed.published
        for patch in (mock.patch.object(update_check, "_active", True),
                      mock.patch.object(installed, "published", lambda: real(self.server.open))):
            patch.start()
            self.addCleanup(patch.stop)

    def page(self):
        page = LibraryDialog(None, catalog.load_catalog(catalog.library_roots()))
        self.addCleanup(page.deleteLater)
        self.wait(lambda: not page._news_call.busy())
        page.finish_thumbnails()
        return page

    def told(self):
        return not self.page().news_bar.isHidden()

    def ask_again(self):
        update_check.remember("library", update_check.last_answer("library"), 0)

    def test_provided_library_told_only_if_there_are_more_designs(self):
        self.server.publish(library_zip("signs/a"), 1)
        self.assertFalse(self.told())
        self.server.publish(library_zip("signs/a", "signs/b"), 2)
        self.assertFalse(self.told())                                   # not asked twice the same day
        self.ask_again()
        self.assertTrue(self.told())
        self.server.asked.clear()
        self.assertTrue(self.told())                                    # still there, without asking
        self.assertEqual(self.server.asked, [])

    def test_the_search_keeps_the_keyboard(self):
        self.server.publish(library_zip("signs/a", "signs/b"), 2)
        page = self.page()
        page.show()
        page.activateWindow()
        self.wait(lambda: page.focusWidget() is not None)
        self.assertIs(page.focusWidget(), page.search_edit)

    def test_closed_for_this_library_only(self):
        self.server.publish(library_zip("signs/a", "signs/b"), 2)
        self.page().news_bar.close_button.click()
        self.assertFalse(self.told())
        self.server.publish(library_zip("signs/a", "signs/b", "signs/c"), 3)
        self.ask_again()
        self.assertTrue(self.told())

    def test_downloaded_library(self):
        self.server.publish(library_zip("signs/a"), 1)
        self.install()
        self.assertFalse(self.told())
        self.server.publish(library_zip("signs/b"), 1, date="2027-01-03T00:00:00Z")
        self.ask_again()
        self.assertTrue(self.told())
        self.server.publish(library_zip("signs/c"), 1, channel="dev")
        self.install("dev")                                             # ahead of the stable one
        self.assertFalse(self.told())

    def test_library_of_an_older_application_is_not_told(self):
        self.server.publish(library_zip("signs/a", "signs/b"), 2, app_version="3.0.8")
        self.assertFalse(self.told())

    def test_nothing_online_or_no_connection(self):
        self.assertFalse(self.told())
        self.assertFalse(update_check.due("library"))                   # "nothing published" is an answer
        self.ask_again()
        with mock.patch.object(installed, "published", side_effect=package.LibraryUpdateError("network")):
            self.assertFalse(self.told())
        self.assertTrue(update_check.due("library"))

    def test_message_gone_after_the_update(self):
        self.server.publish(library_zip("signs/a", "signs/b"), 2)
        page = self.page()

        def update(dialog):
            dialog.start()
            self.wait(lambda: not dialog.busy())
        with mock.patch.object(UpdateDialog, "exec", update):
            page.news_bar.action_button.click()
        self.wait(lambda: not page._news_call.busy())
        self.assertTrue(page.news_bar.isHidden())
        page.finish_thumbnails()

    def test_the_drawings_stay_hidden_with_the_message_and_after_the_update(self):
        drawing = json.dumps({"kind": "drawing"})
        provided = os.path.join(self.bundle, "resources", "library", "animaux", "chat")
        write(os.path.join(provided, "m.svg"), SVG)
        write(os.path.join(provided, "info.json"), drawing)
        self.server.publish(zip_of([(f"{key}/m.svg", SVG) for key in ("animaux/chat", "signs/a", "signs/b")]
                                   + [("animaux/chat/info.json", drawing)]), 3)
        page = self.page()
        self.assertEqual((page.news_bar.isHidden(), page.drawings_box.isHidden(), page.grid.count()),
                         (False, False, 2))
        page.drawings_box.setChecked(False)
        self.assertEqual((page.news_bar.isHidden(), page.grid.count()), (False, 1))

        def update(dialog):
            dialog.start()
            self.wait(lambda: not dialog.busy())
        with mock.patch.object(UpdateDialog, "exec", update):
            page.news_bar.action_button.click()
        self.wait(lambda: not page._news_call.busy())
        self.assertTrue(page.news_bar.isHidden())
        self.assertFalse(page.drawings_box.isChecked())
        self.assertEqual(sorted(item.key for item in page.visible_items()), ["signs/a", "signs/b"])
        self.assertTrue(next(page.category_list.item(row) for row in range(page.category_list.count())
                             if page.category_list.item(row).data(Qt.ItemDataRole.UserRole) == "animaux").isHidden())
        page.finish_thumbnails()


if __name__ == "__main__":
    unittest.main()
