"""Aide en ligne dans la langue de l'interface : site français à la racine, chaque traduction dans son dossier."""

import unittest

try:
    from laser_studio.core.constants import DOC_URL, HELP_HOME
    from laser_studio.ui.help import doc_url
except ImportError:          # PyQt6 absent
    doc_url = None


@unittest.skipIf(doc_url is None, "PyQt6 non importable ici")
class HelpLanguageTests(unittest.TestCase):
    def test_each_language_opens_its_own_site(self):
        page = "aide/outil-boite/"
        self.assertEqual(doc_url(page, "fr"), DOC_URL + page)
        for language in ("en", "de", "es"):
            self.assertEqual(doc_url(page, language), f"{DOC_URL}{language}/{page}")
        self.assertEqual(doc_url(HELP_HOME, "de"), f"{DOC_URL}de/{HELP_HOME}")

    def test_an_unknown_language_falls_back_to_french(self):
        self.assertEqual(doc_url("faq/", "it"), DOC_URL + "faq/")

    def test_the_interface_language_is_used_by_default(self):
        from unittest import mock
        from laser_studio.ui import help as help_module
        with mock.patch.object(help_module, "get_current_language", return_value="es"):
            self.assertEqual(doc_url("faq/"), DOC_URL + "es/faq/")


if __name__ == "__main__":
    unittest.main()
