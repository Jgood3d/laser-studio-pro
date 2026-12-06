"""tools/move_texts.py : déplacer des clés de traduction vers le texts.py d'un plugin."""
import ast
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
import move_texts  # noqa: E402

MODULE = '''"""Textes."""

TEXTS = {
    "box.title": {
        "fr": "Boîte",
    },
    # Relu dans les anciens projets : ne pas changer.
    "box.done": {
        "fr": "Fait",
    },
    "menu.tools.box": {"fr": "Boîte…"},
    "menu.tools.boxer": {"fr": "Autre"},
    "vector.keep": {"fr": "Reste"},
}
'''


class MoveTextsTests(unittest.TestCase):
    def test_moves_prefixed_and_exact_keys_with_their_comment(self):
        folder = tempfile.mkdtemp()
        source, target = os.path.join(folder, "app.py"), os.path.join(folder, "texts.py")
        with open(source, "w", encoding="utf-8") as f:
            f.write(MODULE)
        self.assertEqual(move_texts.main([target, "Traductions.", f"{source}=box.,menu.tools.box"]), 0)
        namespace = {}
        with open(source, encoding="utf-8") as f:
            exec(f.read(), namespace)
        self.assertEqual(sorted(namespace["TEXTS"]), ["menu.tools.boxer", "vector.keep"])
        with open(target, encoding="utf-8") as f:
            moved = f.read()
        ast.parse(moved)
        exec(moved, namespace)
        self.assertEqual(sorted(namespace["TEXTS"]), ["box.done", "box.title", "menu.tools.box"])
        self.assertIn("# Relu dans les anciens projets", moved)


if __name__ == "__main__":
    unittest.main()
