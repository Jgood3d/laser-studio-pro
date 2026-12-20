"""Règles de dépendance des dossiers de calcul (voir ARCHITECTURE.md, section 6) :

- vector/ : géométrie ; QtGui (QPainterPath, QTransform, QFont…) et les valeurs de QtCore
  (QPointF, Qt) sont acceptés comme bibliothèque de géométrie, jamais QtWidgets ;
- gcode/, image/, camera/, compagnon/, models/machine_catalog.py et models/action_search.py : aucun import de
  PyQt6, testables sans Qt.

Le dialogue avec GRBL est dans laser_common/grbl/ : tests/test_laser_common_sans_qt.py vérifie que tout
laser_common se charge sans PyQt6 ni laser_studio.

Lu dans le code (imports), sans rien importer."""
import ast
import os
import unittest

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "laser_studio")
# Dossiers sans aucun Qt.
WITHOUT_QT = ("gcode", "image", "camera", "compagnon")
# Fichiers sans Qt dans un dossier qui en contient (models/ : QObject à signaux ; vector/ : nœuds de Bézier).
WITHOUT_QT_FILES = (os.path.join("models", "machine_catalog.py"), os.path.join("models", "action_search.py"),
                    os.path.join("vector", "bezier_nodes.py"))
# Modules Qt acceptés dans vector/ (géométrie).
VECTOR_ALLOWED = ("PyQt6.QtCore", "PyQt6.QtGui")


def qt_imports(folder):
    """{fichier relatif: [modules PyQt6 importés]} des fichiers Python de `folder`."""
    found = {}
    for base, _dirs, files in os.walk(os.path.join(ROOT, folder)):
        for name in (n for n in files if n.endswith(".py")):
            path = os.path.join(base, name)
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read(), path)
            modules = []
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    modules += [alias.name for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.module:
                    modules.append(node.module)
                    if node.module == "PyQt6":                       # from PyQt6 import QtWidgets
                        modules += [f"PyQt6.{alias.name}" for alias in node.names]
            qt = [m for m in modules if m == "PyQt6" or m.startswith("PyQt6.")]
            if qt:
                found[os.path.relpath(path, ROOT)] = qt
    return found


class PureModulesTests(unittest.TestCase):
    def test_vector_uses_qt_only_as_a_geometry_library(self):
        for path, modules in qt_imports("vector").items():
            for module in modules:
                if module != "PyQt6":
                    self.assertIn(module, VECTOR_ALLOWED, f"{path} : {module} (pas de QtWidgets dans vector/)")

    def test_computation_folders_do_not_import_qt(self):
        for folder in WITHOUT_QT:
            self.assertEqual(qt_imports(folder), {}, folder)
        for path in WITHOUT_QT_FILES:
            self.assertTrue(os.path.isfile(os.path.join(ROOT, path)), path)
            self.assertNotIn(path, qt_imports(os.path.dirname(path)), path)


if __name__ == "__main__":
    unittest.main()
