"""Barre d'outils réduite par défaut (lot 6) : l'ancienne barre par défaut, jamais choisie, laisse place à la
nouvelle ; une barre personnalisée est gardée telle quelle (#190). Préférences simulées : rien n'est écrit."""
import unittest
from unittest import mock

import support  # noqa: F401

try:
    from laser_studio.ui.app.menu import toolbar_config
except ImportError:  # PyQt6 missing
    toolbar_config = None


@unittest.skipIf(toolbar_config is None, "PyQt6 non importable ici")
class ToolbarDefaultsTests(unittest.TestCase):
    def load(self, stored):
        prefs = mock.Mock()
        prefs.get_list.return_value = stored
        with mock.patch.object(toolbar_config, "ui_preferences", return_value=prefs):
            return toolbar_config.load_toolbar_actions()

    def test_nothing_stored_gives_the_reduced_bar(self):
        self.assertEqual(self.load([]), ["open_project", "estimate", "camera_live"])

    def test_old_default_gives_the_reduced_bar(self):
        self.assertEqual(self.load(list(toolbar_config.OLD_DEFAULT_ACTIONS)), list(toolbar_config.DEFAULT_ACTIONS))

    def test_customized_bar_is_kept(self):
        custom = ["png2svg", "library", "generator_keychain"]
        self.assertEqual(self.load(custom), custom)
        changed = list(toolbar_config.OLD_DEFAULT_ACTIONS[:-1])           # old bar without full screen
        expected = ["generator_stencil" if item == "stencil_studio" else item for item in changed]
        self.assertEqual(self.load(changed), expected)

    def test_old_stencil_studio_button_opens_the_tool(self):
        """Le bouton « Stencil Studio » (version web retirée) d'une barre enregistrée devient celui de l'outil."""
        self.assertEqual(self.load(["png2svg", "stencil_studio"]), ["png2svg", "generator_stencil"])
        self.assertIn("generator_stencil", toolbar_config.KNOWN_ACTION_IDS)
        # Both buttons saved: a single one remains.
        both = ["generator_stencil", "png2svg", "stencil_studio"]
        self.assertEqual(self.load(both), ["generator_stencil", "png2svg"])

    def test_relief_can_be_put_in_the_bar(self):
        """« Gravure en relief » doit être proposée dans Paramètres > Barre d'outils et gardée une fois ajoutée."""
        self.assertIn("relief", toolbar_config.KNOWN_ACTION_IDS)
        self.assertIsNotNone(toolbar_config.catalog_label("relief"))
        self.assertEqual(self.load(["png2svg", "relief"]), ["png2svg", "relief"])


if __name__ == "__main__":
    unittest.main()
