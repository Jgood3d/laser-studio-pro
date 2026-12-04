"""Laser Studio Compagnon, fichiers (lot 3a) : envoi d'un G-Code et de ses informations, encombrement lu par
le Compagnon, empreinte vérifiée, quotas, miniature, fichier en cours de gravure, et API."""
import hashlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_compagnon.config import ConfigError, load_config
from laser_compagnon.files import FileError, FileStore

try:
    from laser_compagnon.app import create_app, shutdown
except ImportError:  # APIFlask absent : pip install -r requirements-compagnon.txt
    create_app = None

GCODE = b"G21\nG90\nG0 X10 Y5\nM4 S500\nG1 X40 Y25 F1000\nM5\n"
PNG = b"\x89PNG\r\n\x1a\n" + b"\0" * 32
MB = 2 ** 20


class FileStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.used = set()
        self.store = FileStore(self.tmp.name, MB, 3 * MB, in_use=lambda file_id: file_id in self.used)

    def assertCode(self, code, action, *args, **kwargs):
        with self.assertRaises(FileError) as ctx:
            action(*args, **kwargs)
        self.assertEqual(ctx.exception.code, code)
        return ctx.exception

    def test_add_reads_the_gcode_itself(self):
        record = self.store.add(GCODE, {"name": "Carré", "estimated_seconds": 42.0, "bounds": "faux"})
        self.assertEqual(record["name"], "Carré")
        self.assertEqual(record["lines"], 6)
        self.assertEqual(record["bounds"], {"xmin": 10.0, "ymin": 5.0, "xmax": 40.0, "ymax": 25.0})
        self.assertEqual(record["sha256"], hashlib.sha256(GCODE).hexdigest())
        self.assertEqual(record["estimated_seconds"], 42.0)
        self.assertEqual(self.store.get(record["id"]), record)
        self.assertEqual(self.store.read_text(record["id"]), GCODE.decode())

    def test_checksum_is_checked(self):
        self.assertCode("checksum_mismatch", self.store.add, GCODE, sha256="0" * 64)
        self.store.add(GCODE, sha256=hashlib.sha256(GCODE).hexdigest().upper())

    def test_not_gcode(self):
        self.assertCode("not_gcode", self.store.add, b"\xff\xfe\x00binaire")
        self.assertCode("not_gcode", self.store.add, b"; seulement un commentaire\n")

    def test_thumbnail(self):
        record = self.store.add(GCODE, thumbnail=PNG)
        self.assertTrue(record["has_thumbnail"])
        with open(self.store.thumbnail_path(record["id"]), "rb") as f:
            self.assertEqual(f.read(), PNG)
        self.assertCode("invalid_thumbnail", self.store.add, GCODE, thumbnail=b"GIF89a")
        plain = self.store.add(GCODE)
        self.assertCode("no_thumbnail", self.store.thumbnail_path, plain["id"])

    def test_quotas(self):
        self.assertEqual(self.assertCode("file_too_large", self.store.add, b"G0 X1\n" * (MB // 6 + 1)).status, 413)
        big = b"G0 X1\n" * (MB // 6 - 1)
        for _ in range(3):
            self.store.add(big)
        self.assertEqual(self.assertCode("storage_full", self.store.add, big).status, 507)

    def test_list_and_update(self):
        first = self.store.add(GCODE, {"name": "A"})
        self.store.add(GCODE, {"name": "B"})
        self.assertEqual(sorted(r["name"] for r in self.store.all()), ["A", "B"])
        updated = self.store.update(first["id"], name="  Renommé ", material="Contreplaqué 3 mm")
        self.assertEqual((updated["name"], updated["material"]), ("Renommé", "Contreplaqué 3 mm"))
        self.assertCode("invalid_name", self.store.update, first["id"], name="   ")

    def test_delete_and_file_in_use(self):
        record = self.store.add(GCODE, thumbnail=PNG)
        self.used.add(record["id"])
        self.assertEqual(self.assertCode("file_in_use", self.store.delete, record["id"]).status, 409)
        self.used.clear()
        self.store.delete(record["id"])
        self.assertEqual(os.listdir(self.store.dir), [])
        self.assertCode("file_not_found", self.store.get, record["id"])

    def test_ids_are_never_paths(self):
        for bad in ("../../etc/passwd", "abc", "ABCDEF123456", "zzzzzzzzzzzz"):
            with self.subTest(bad=bad):
                self.assertCode("file_not_found", self.store.get, bad)


class QuotaConfigTests(unittest.TestCase):
    def test_quota_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "config.toml")
            for text in ("max_file_mb = 0\n", "max_storage_mb = true\n", "max_file_mb = 50\nmax_storage_mb = 10\n"):
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                with self.subTest(text=text), self.assertRaises(ConfigError):
                    load_config(path)


@unittest.skipIf(create_app is None, "APIFlask absent (requirements-compagnon.txt)")
class FilesApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        config = load_config(None)
        config.update(data_dir=self.tmp.name, max_file_mb=1, max_storage_mb=10)
        app = create_app(config)
        self.addCleanup(shutdown, app)
        self.client = app.test_client()
        store = self.client.application.extensions["compagnon_auth"]
        code, _ = store.new_pairing_code()
        token, _ = store.pair(code, "PC")
        self.auth = {"Authorization": f"Bearer {token}"}

    def upload(self, data=GCODE, **fields):
        form = {"file": (io.BytesIO(data), "carre.gcode"), **fields}
        return self.client.post("/api/1/files", data=form, headers=self.auth, content_type="multipart/form-data")

    def test_upload_then_read_back(self):
        response = self.upload(thumbnail=(io.BytesIO(PNG), "mini.png"), material="Bois", estimated_seconds="12.5")
        self.assertEqual(response.status_code, 201, response.get_json())
        record = response.get_json()
        self.assertEqual((record["name"], record["material"], record["estimated_seconds"]), ("carre", "Bois", 12.5))
        file_id = record["id"]
        self.assertEqual([f["id"] for f in self.client.get("/api/1/files", headers=self.auth).get_json()["files"]],
                         [file_id])
        content = self.client.get(f"/api/1/files/{file_id}/content", headers=self.auth)
        self.assertEqual((content.data, content.mimetype), (GCODE, "text/plain"))
        self.assertIn("carre.gcode", content.headers["Content-Disposition"])
        self.assertEqual(self.client.get(f"/api/1/files/{file_id}/thumbnail", headers=self.auth).data, PNG)
        renamed = self.client.patch(f"/api/1/files/{file_id}", json={"name": "Carré 40"}, headers=self.auth)
        self.assertEqual(renamed.get_json()["name"], "Carré 40")
        self.assertEqual(self.client.delete(f"/api/1/files/{file_id}", headers=self.auth).status_code, 204)
        self.assertEqual(self.client.get(f"/api/1/files/{file_id}", headers=self.auth).get_json()["code"],
                         "file_not_found")

    def test_errors(self):
        self.assertEqual(self.upload(b"\xff\xfe").get_json()["code"], "not_gcode")
        self.assertEqual(self.upload(sha256="0" * 64).get_json()["code"], "checksum_mismatch")
        too_big = self.upload(b"G0 X1\n" * (3 * MB // 6))                 # au-delà de MAX_CONTENT_LENGTH
        self.assertEqual((too_big.status_code, too_big.get_json()["code"]), (413, "file_too_large"))
        self.assertEqual(self.client.get("/api/1/files").status_code, 401)


if __name__ == "__main__":
    unittest.main()
