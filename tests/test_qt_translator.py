"""Boutons standard de Qt (Oui / Non / Annuler) traduits dans la langue de l'interface (qtbase_<langue>.qm)."""

import unittest
from unittest import mock

try:
    from PyQt6.QtCore import QCoreApplication
    from PyQt6.QtWidgets import QApplication
    from laser_studio.i18n import language
except ImportError:          # PyQt6 absent
    language = None


@unittest.skipIf(language is None, "PyQt6 non importable ici")
class QtTranslatorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def install(self, lang):
        with mock.patch.object(language, "get_current_language", return_value=lang):
            translator = language.install_qt_translator(self.app)
        if translator is not None:
            self.addCleanup(self.app.removeTranslator, translator)
        return translator

    def test_yes_and_no_are_translated(self):
        expected = {"fr": ("&Oui", "&Non"), "de": ("&Ja", "&Nein"), "es": ("&Sí", "&No")}
        for lang, (yes, no) in expected.items():
            with self.subTest(lang=lang):
                translator = self.install(lang)
                if translator is None:
                    self.skipTest("traductions de Qt absentes sur cette machine")
                self.assertEqual(QCoreApplication.translate("QPlatformTheme", "&Yes"), yes)
                self.assertEqual(QCoreApplication.translate("QPlatformTheme", "&No"), no)
                self.app.removeTranslator(translator)

    def test_english_needs_no_translator(self):
        self.assertIsNone(self.install("en"))


if __name__ == "__main__":
    unittest.main()
