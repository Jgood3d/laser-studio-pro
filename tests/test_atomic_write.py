"""Tests de l'écriture atomique (autosave, file d'attente, sauvegarde de projet)."""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from laser_common import files
from laser_common.files import atomic_write_json, atomic_write_text, background_json, json_pieces


class JsonPiecesTests(unittest.TestCase):
    VALUE = {"é": "à \"ç\"", "vide": [], "rien": {}, "tuple": (1, 2.5, None), 3: True, "clé": {1: "x", None: 2},
             "nœuds": [[i / 7, -i, None, [i, 1e-12]] for i in range(2500)],
             "mêlé": [1, {"a": [1, 2]}, "b", [[0.1, 0.2]] * 20, (3, 4), {}, float("inf")]}

    def test_same_text_as_json_dumps(self):
        for value in (self.VALUE, {k: v for k, v in self.VALUE.items() if isinstance(k, str)}, [], {}, "x", None):
            self.assertEqual("".join(json_pieces(value)), json.dumps(value))
            self.assertEqual(background_json(value), json.dumps(value))

    def test_long_lists_are_cut_and_functions_called(self):
        """json.dumps garde le verrou de Python : jamais plus de PIECE_ITEMS éléments à la fois."""
        sizes, dumps = [], json.dumps
        with mock.patch.object(files.json, "dumps", side_effect=lambda v: (sizes.append(
                len(v) if isinstance(v, list) else 1), dumps(v))[1]):
            text = "".join(json_pieces({"a": lambda: list(range(10 * files.PIECE_ITEMS + 1))}))
        self.assertEqual(json.loads(text), {"a": list(range(10 * files.PIECE_ITEMS + 1))})
        self.assertEqual((max(sizes), len(sizes)), (files.PIECE_ITEMS, 12))

    def test_a_value_that_is_not_json_is_refused(self):
        with self.assertRaises(TypeError):
            background_json({"a": [1, object()]})


class AtomicWriteTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "data.json")

    def tearDown(self):
        self.dir.cleanup()

    def _read(self):
        with open(self.path, encoding="utf-8") as f:
            return json.load(f)

    def test_creates_and_overwrites(self):
        atomic_write_json(self.path, {"a": 1})
        self.assertEqual(self._read(), {"a": 1})
        atomic_write_json(self.path, {"a": 2, "texte": "é à ç"})
        self.assertEqual(self._read(), {"a": 2, "texte": "é à ç"})
        self.assertEqual(os.listdir(self.dir.name), ["data.json"])  # pas de .tmp qui traîne

    def test_unserializable_data_keeps_old_file(self):
        atomic_write_json(self.path, {"ok": True})
        with self.assertRaises(TypeError):
            atomic_write_json(self.path, {"bad": object()})
        self.assertEqual(self._read(), {"ok": True})
        self.assertEqual(os.listdir(self.dir.name), ["data.json"])

    def test_failure_during_replace_keeps_old_file_and_cleans_tmp(self):
        atomic_write_json(self.path, {"ok": True})
        with mock.patch("laser_common.files.os.replace", side_effect=OSError("disque plein")):
            with self.assertRaises(OSError):
                atomic_write_text(self.path, json.dumps({"new": 1}))
        self.assertEqual(self._read(), {"ok": True})
        self.assertEqual(os.listdir(self.dir.name), ["data.json"])

    def test_failure_during_write_keeps_old_file_and_cleans_tmp(self):
        atomic_write_json(self.path, {"ok": True})
        with mock.patch("laser_common.files.os.fsync", side_effect=OSError("erreur E/S")):
            with self.assertRaises(OSError):
                atomic_write_text(self.path, json.dumps({"new": 1}))
        self.assertEqual(self._read(), {"ok": True})
        self.assertEqual(os.listdir(self.dir.name), ["data.json"])

    def test_indent_option(self):
        atomic_write_json(self.path, {"a": 1}, indent=4)
        with open(self.path, encoding="utf-8") as f:
            self.assertIn('\n    "a": 1', f.read())


if __name__ == "__main__":
    unittest.main()
