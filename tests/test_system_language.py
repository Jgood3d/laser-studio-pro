"""Langue du premier démarrage : celle du système, sinon l'anglais."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.core import preferences  # noqa: E402
from laser_studio.i18n import language  # noqa: E402


class SystemLanguageTests(unittest.TestCase):
    def test_first_supported_system_language(self):
        self.assertEqual(language.system_language(["de-DE", "en-US"]), "de")
        self.assertEqual(language.system_language(["it-IT", "es_ES"]), "es")

    def test_falls_back_to_english(self):
        self.assertEqual(language.system_language(["it-IT", "ja"]), "en")
        self.assertEqual(language.system_language([]), "en")

    def test_stored_choice_wins_over_system(self):
        previous = language._current_lang
        self.addCleanup(setattr, language, "_current_lang", previous)
        with preferences.in_memory(ui={"language": "de"}):
            language._current_lang = None
            self.assertEqual(language.get_current_language(), "de")
        with preferences.in_memory():
            language._current_lang = None
            self.assertEqual(language.get_current_language(), language.system_language())


if __name__ == "__main__":
    unittest.main()
