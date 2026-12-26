"""Préférences mémorisées (core/preferences.py) : valeurs relues converties, écriture,
isolation des tests (in_memory)."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from laser_studio.core import preferences
    from laser_studio.core.preferences import MemoryStore, Preferences
except ImportError:  # PyQt6 manquant
    preferences = None


@unittest.skipIf(preferences is None, "PyQt6 non importable ici")
class PreferencesTests(unittest.TestCase):
    def test_values_read_back_as_qsettings_gives_them(self):
        # Selon le système, QSettings rend des chaînes : "true", "12", une chaîne seule pour une liste.
        prefs = Preferences(MemoryStore({"flag": "true", "off": "false", "count": "12", "bad": "abc",
                                         "ratio": "0.5", "one": "/projet.lsp", "many": ["a", "b"]}))
        self.assertTrue(prefs.get_bool("flag"))
        self.assertFalse(prefs.get_bool("off", True))
        self.assertTrue(prefs.get_bool("absent", True))           # absent : la valeur par défaut
        self.assertEqual(prefs.get_int("count"), 12)
        self.assertEqual(prefs.get_int("bad", 7), 7)              # illisible : la valeur par défaut
        self.assertEqual(prefs.get_float("ratio"), 0.5)
        self.assertEqual(prefs.get_list("one"), ["/projet.lsp"])
        self.assertEqual(prefs.get_list("many"), ["a", "b"])
        self.assertEqual(prefs.get_list("absent"), [])

    def test_set_and_remove(self):
        prefs = Preferences(MemoryStore())
        prefs.set("app_theme", "dark")
        self.assertEqual(prefs.get("app_theme"), "dark")
        prefs.remove("app_theme")
        self.assertIsNone(prefs.get("app_theme"))

    def test_app_preferences_have_a_named_store(self):
        """Sans nom d'application, QSettings() ne mémorise rien : les réglages caméra se perdaient sous Windows."""
        self.assertTrue(preferences.APP_CONFIG)
        self.assertEqual(preferences.app_preferences().store.applicationName(), preferences.APP_CONFIG)

    def test_in_memory_keeps_the_user_settings_untouched(self):
        with preferences.in_memory(ui={"language": "de"}) as stores:
            self.assertEqual(preferences.ui_preferences().get("language"), "de")
            preferences.machine_preferences().set("machine_bed_w_mm", 400.0)
            preferences.app_preferences().set("preview_material", "slate")
            self.assertEqual(stores[preferences.MACHINE_CONFIG].values, {"machine_bed_w_mm": 400.0})
            self.assertEqual(stores[preferences.APP_CONFIG].values, {"preview_material": "slate"})
            self.assertIsInstance(preferences.ui_preferences().store, MemoryStore)
        self.assertNotIsInstance(preferences.ui_preferences().store, MemoryStore)   # vrais fichiers ensuite


@unittest.skipIf(preferences is None, "PyQt6 non importable ici")
class ConfigDirTests(unittest.TestCase):
    """--config-dir / LASER_STUDIO_CONFIG_DIR : réglages et données dans un dossier à part, rien ailleurs."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = os.path.join(self.tmp.name, "reglages")
        self.elsewhere = os.path.join(self.tmp.name, "ailleurs")
        os.makedirs(self.elsewhere)

    def test_option_is_taken_from_the_arguments(self):
        for argv in (["lsp", "--config-dir", self.folder, "projet.lsp"],
                     ["lsp", f"--config-dir={self.folder}", "projet.lsp"]):
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop(preferences.CONFIG_DIR_ENV, None)
                self.assertEqual(preferences.take_config_dir_option(argv), self.folder)
                self.assertEqual(argv, ["lsp", "projet.lsp"])          # Qt et l'ouverture de projet ne le voient pas
                self.assertEqual(preferences.config_dir(), self.folder)
        argv = ["lsp", "projet.lsp"]
        self.assertIsNone(preferences.take_config_dir_option(argv))
        self.assertEqual(argv, ["lsp", "projet.lsp"])

    def test_settings_and_data_stay_in_the_folder(self):
        from PyQt6.QtCore import QSettings
        from laser_studio.core.paths import get_autosave_dir
        env = {preferences.CONFIG_DIR_ENV: self.folder, "XDG_CONFIG_HOME": self.elsewhere,
               "XDG_DATA_HOME": self.elsewhere, "APPDATA": self.elsewhere}
        with mock.patch.dict(os.environ, env):
            for get in (preferences.ui_preferences, preferences.machine_preferences, preferences.app_preferences):
                prefs = get()
                self.assertEqual(prefs.store.format(), QSettings.Format.IniFormat)
                self.assertEqual(os.path.dirname(prefs.store.fileName()), self.folder)
                prefs.set("essai", "valeur")
                self.assertEqual(get().get("essai"), "valeur")
            self.assertEqual(get_autosave_dir(), os.path.join(self.folder, "data"))
        self.assertEqual(sorted(os.listdir(self.folder)), ["AppConfig.ini", "MachineConfig.ini", "UIConfig.ini",
                                                           "data"])
        self.assertEqual(os.listdir(self.elsewhere), [])

    def test_without_the_option_nothing_changes(self):
        from laser_studio.core.paths import get_autosave_dir
        with mock.patch.dict(os.environ, {"XDG_DATA_HOME": self.elsewhere}):
            os.environ.pop(preferences.CONFIG_DIR_ENV, None)
            self.assertIsNone(preferences.config_dir())
            store = preferences.ui_preferences().store
            self.assertEqual((store.organizationName(), store.applicationName()),
                             (preferences.ORGANIZATION, preferences.UI_CONFIG))
            if sys.platform.startswith("linux"):
                self.assertEqual(get_autosave_dir(), os.path.join(self.elsewhere, "LaserStudioPro"))


class WindowTestsUseMemoryPreferencesTests(unittest.TestCase):
    """Garde-fou : un test qui construit la fenêtre dans le processus des tests la construit avec des
    préférences en mémoire (job_fakes.start_memory_preferences ou preferences.in_memory). Sans elle, la
    fenêtre écrirait dans les vrais réglages de l'utilisateur. Les scripts lancés dans un processus à
    part (chaîne SCRIPT, XDG_CONFIG_HOME posé avant Qt) ne sont pas concernés."""

    def test_every_window_test_isolates_the_preferences(self):
        folder = os.path.dirname(os.path.abspath(__file__))
        for name in sorted(os.listdir(folder)):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                src = f.read()
            if "cls.win = main_window.FullLaserStudio()" in src:
                self.assertTrue("start_memory_preferences(cls)" in src or "preferences.in_memory()" in src, name)

if __name__ == "__main__":
    unittest.main()
