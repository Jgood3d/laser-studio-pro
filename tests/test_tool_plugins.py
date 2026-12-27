"""Outils de l'éditeur vectoriel en plugins : découverte des dossiers de laser_studio_plugins/tools/
(plugin_loader), puis une seule liste lue par la fenêtre des générateurs, le menu Outils, la barre d'outils et
GeneratorsController."""
import ast
import os
import sys
import tempfile
import textwrap
import unittest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
import support  # noqa: F401
TOOLS_DIR = os.path.join(SRC, "laser_studio_plugins", "tools")
# Only application modules a plugin imports: the contract and its helpers.
PLUGIN_API = {"laser_studio.plugin_api", "laser_studio.plugin_ui"}

from laser_studio.i18n.translations import SUPPORTED_LANGUAGES, TRANSLATIONS  # noqa: E402
from laser_studio.plugin_api import ToolPlugin  # noqa: E402
from laser_studio.plugin_loader import discover, tool_plugin, tool_plugins  # noqa: E402

PLUGIN_SOURCE = """
from laser_studio.plugin_api import ToolPlugin
PLUGIN = ToolPlugin({key!r}, "t", "m", "i", None, None, None, None, order={order})
"""


class DiscoveryTests(unittest.TestCase):
    """Chaque sous-dossier du paquet est un plugin ; un plugin cassé est écarté sans bloquer les autres."""

    def setUp(self):
        self.root = tempfile.TemporaryDirectory()
        self.addCleanup(self.root.cleanup)
        sys.path.insert(0, self.root.name)
        self.addCleanup(sys.path.remove, self.root.name)
        self.package = f"faux_plugins_{id(self)}"
        os.mkdir(os.path.join(self.root.name, self.package))
        self.write("__init__.py", "")

    def write(self, path, source):
        path = os.path.join(self.root.name, self.package, path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(textwrap.dedent(source))

    def plugin(self, folder, key, order=100):
        self.write(f"{folder}/__init__.py", PLUGIN_SOURCE.format(key=key, order=order))

    def test_folders_found_and_sorted_by_order(self):
        self.plugin("zeta", "zeta", order=1)
        self.plugin("alpha", "alpha", order=2)
        self.write("module_seul.py", "PLUGIN = None")          # not a folder: ignored
        self.assertEqual([p.key for p in discover(self.package, ToolPlugin)], ["zeta", "alpha"])

    def test_broken_plugins_are_skipped(self):
        self.plugin("bon", "bon")
        self.write("casse/__init__.py", "raise RuntimeError('cassé')")
        self.write("sans_plugin/__init__.py", "")
        self.write("mauvais_type/__init__.py", "PLUGIN = 'pas un ToolPlugin'")
        self.plugin("doublon", "bon")
        with self.assertLogs(level="ERROR") as logs:
            found = discover(self.package, ToolPlugin)
        self.assertEqual([p.key for p in found], ["bon"])
        self.assertEqual(len(logs.records), 4)

    def test_plugin_texts_join_the_translations_or_the_plugin_is_skipped(self):
        new_key = f"essai_{id(self)}.title"
        self.addCleanup(TRANSLATIONS.pop, new_key, None)
        source = """
from laser_studio.plugin_api import ToolPlugin
PLUGIN = ToolPlugin({key!r}, "t", "m", "i", None, None, None, None, texts={texts!r})
"""
        self.write("neuf/__init__.py", source.format(key="neuf", texts={new_key: {"fr": "Essai"}}))
        self.write("vole/__init__.py", source.format(key="vole", texts={"menu.file": {"fr": "Volé"},
                                                                        new_key + "2": {"fr": "x"}}))
        with self.assertLogs(level="ERROR"):
            found = discover(self.package, ToolPlugin)
        self.assertEqual([p.key for p in found], ["neuf"])
        self.assertEqual(TRANSLATIONS[new_key], {"fr": "Essai"})
        self.assertNotEqual(TRANSLATIONS["menu.file"], {"fr": "Volé"})       # nothing is overwritten
        self.assertNotIn(new_key + "2", TRANSLATIONS)                         # all or nothing


class ToolRegistryTests(unittest.TestCase):

    def test_every_tool_folder_is_loaded(self):
        """Aucun dossier de laser_studio_plugins/tools/ n'a été écarté au chargement."""
        folder = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src",
                              "laser_studio_plugins", "tools")
        folders = {name for name in os.listdir(folder) if os.path.isfile(os.path.join(folder, name, "__init__.py"))}
        self.assertEqual({tool.key for tool in tool_plugins()}, folders)
        self.assertEqual([tool.key for tool in tool_plugins()],
                         ["library", "box", "puzzle", "ornament", "keychain", "coaster", "garland", "stencil",
                          "qrcode"])

    def test_keys_are_unique(self):
        keys = [tool.key for tool in tool_plugins()]
        self.assertEqual(len(keys), len(set(keys)))

    def test_texts_exist_in_every_language(self):
        for tool in tool_plugins():
            for key in (tool.title, tool.menu_title, tool.short_title or tool.title, tool.description):
                self.assertIn(key, TRANSLATIONS, tool.key)
                self.assertEqual(set(TRANSLATIONS[key]), set(SUPPORTED_LANGUAGES), key)

    def test_every_tool_has_its_help_page(self):
        """Une page du site par outil (bouton d'aide et F1 de la fenêtre des générateurs) : lien relatif
        « aide/outil-boite/ », servi depuis documentation/aide/outil-boite.md."""
        documentation = os.path.join(os.path.dirname(SRC), "documentation")
        for tool in tool_plugins():
            page = tool.help_page
            self.assertTrue(page, tool.key)
            self.assertNotIn(":", page, tool.key)                       # relative to DOC_URL, not a full address
            self.assertFalse(page.startswith("/"), tool.key)
            self.assertTrue(page.endswith("/"), tool.key)               # URL as folders (use_directory_urls)
            self.assertTrue(os.path.isfile(os.path.join(documentation, page.rstrip("/") + ".md")), page)

    def test_lookup(self):
        self.assertEqual(tool_plugin("box").icon, "draw-cuboid")
        self.assertIsNone(tool_plugin("inconnu"))

    def test_saved_toolbar_ids_still_known(self):
        """Les boutons déjà enregistrés dans les préférences des utilisateurs restent reconnus."""
        try:
            from laser_studio.ui.app.menu.toolbar_config import KNOWN_ACTION_IDS
        except ImportError:
            raise unittest.SkipTest("PyQt6 non importable ici") from None
        for saved in ("library", "generator_box", "generator_puzzle", "generator_ornament", "generator_keychain"):
            self.assertIn(saved, KNOWN_ACTION_IDS)
        for tool in tool_plugins():
            self.assertEqual(tool.toolbar_id in KNOWN_ACTION_IDS, tool.toolbar, tool.key)

    def test_every_dialog_builds_and_gives_its_choice(self):
        """Chaque fenêtre se construit avec les arguments de GeneratorsController et renvoie ce qu'attend sa
        fabrication."""
        try:
            from PyQt6.QtWidgets import QApplication, QDialogButtonBox
        except ImportError:
            raise unittest.SkipTest("PyQt6 non importable ici") from None
        from laser_studio.plugin_ui import PageState
        from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
        from laser_studio.models.layers import LaserLayer
        type(self).app = QApplication.instance() or QApplication([])   # kept: the following tests reuse it
        layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        requests = {"library": tool_plugin("library").request(None, None),
                    "box": (layers, 400.0, 300.0, None), "puzzle": (layers, 400.0, 300.0, None, None),
                    "ornament": (layers, None, (300.0, 200.0)), "keychain": (layers, None, (0.0, 0.0)),
                    "coaster": (layers, None, (0.0, 0.0)), "garland": (layers, None), "stencil": (None,),
                    "qrcode": (layers, None)}
        for tool in tool_plugins():
            with self.subTest(tool.key):
                dialog = tool.dialog(None, *requests[tool.key])
                # Page contract: a state for the shared footer, no OK / Cancel button of its own
                self.assertIsInstance(dialog.page_state, PageState)
                roles = {box.buttonRole(b) for box in dialog.findChildren(QDialogButtonBox) for b in box.buttons()}
                self.assertFalse(roles & {QDialogButtonBox.ButtonRole.AcceptRole,
                                          QDialogButtonBox.ButtonRole.RejectRole})
                if tool.key == "library":
                    # Nothing chosen until the user has clicked "Import".
                    dialog._chosen = (requests["library"][0][0].items[0], None, None)
                    self.assertIn("item", vars(tool.choice(dialog)))
                elif tool.key == "stencil":
                    # No layer to choose: the outlines are sorted by their groups (CUT, ENGRAVE…).
                    self.assertLessEqual({"settings", "path"}, set(vars(tool.choice(dialog))))
                else:
                    self.assertLessEqual({"settings", "cut_layer"}, set(vars(tool.choice(dialog))))
                dialog.deleteLater()

    def test_controller_names_no_tool(self):
        """GeneratorsController ne cite aucun outil : tout passe par le registre."""
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src", "laser_studio",
                            "controllers", "generators.py")
        with open(path, encoding="utf-8") as f:
            source = f.read()
        for tool in tool_plugins():
            self.assertNotIn(f'"{tool.key}"', source, tool.key)

    def test_controller_commands_follow_the_registry(self):
        from laser_studio.controllers.generators import GeneratorsController
        commands = GeneratorsController.commands(GeneratorsController.__new__(GeneratorsController))
        self.assertLessEqual({"generators", "jig", *(tool.key for tool in tool_plugins())},
                             set(commands))



def imported_modules(path):
    """Modules importés par le fichier `path` (imports relatifs exclus)."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), path)
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names.add(node.module)
    return names


def python_files(folder):
    return [os.path.join(base, n) for base, _dirs, files in os.walk(folder) for n in files if n.endswith(".py")]


class DependencyRuleTests(unittest.TestCase):
    """Un plugin dépend de l'application par plugin_api / plugin_ui seulement ; l'application ne dépend d'aucun
    plugin ; les plugins ne dépendent pas les uns des autres."""

    def outside_api(self, key):
        found = set()
        for path in python_files(os.path.join(TOOLS_DIR, key)):
            found |= {m for m in imported_modules(path)
                      if m.split(".")[0] == "laser_studio" and m not in PLUGIN_API}
        return found

    def test_tools_use_only_the_plugin_api(self):
        for key in sorted(os.listdir(TOOLS_DIR)):
            if not os.path.isfile(os.path.join(TOOLS_DIR, key, "__init__.py")):
                continue
            with self.subTest(key):
                self.assertEqual(self.outside_api(key), set(), "importer par laser_studio.plugin_api ou plugin_ui")

    def test_plugins_do_not_import_each_other(self):
        for key in sorted(os.listdir(TOOLS_DIR)):
            for path in python_files(os.path.join(TOOLS_DIR, key)):
                others = {m for m in imported_modules(path) if m.startswith("laser_studio_plugins.")}
                self.assertEqual(others, set(), path)

    def test_application_imports_no_plugin(self):
        """plugin_loader trouve les plugins par leur nom de paquet (une chaîne), sans les importer en dur."""
        for path in python_files(os.path.join(SRC, "laser_studio")):
            plugins = {m for m in imported_modules(path) if m.split(".")[0] == "laser_studio_plugins"}
            self.assertEqual(plugins, set(), path)

    def test_plugin_geometry_does_not_import_qt(self):
        for path in python_files(TOOLS_DIR):
            if os.path.basename(path) in ("geometry.py", "catalog.py"):
                qt = {m for m in imported_modules(path) if m.startswith("PyQt")}
                self.assertEqual(qt, set(), path)


if __name__ == "__main__":
    unittest.main()
