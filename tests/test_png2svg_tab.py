"""Onglet « Vectorisation d'image » (Png2SvgTab) : relais des signaux."""

import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.tabs.png2svg import Png2SvgTab
except ImportError:  # PyQt6, potrace... manquants
    Png2SvgTab = None


def record(signal):
    received = []
    signal.connect(lambda *args: received.append(args))
    return received


@unittest.skipIf(Png2SvgTab is None, "Png2SvgTab non importable ici")
class Png2SvgTabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        tab = Png2SvgTab()
        self.addCleanup(tab.deleteLater)
        return tab

    def test_converter_requests_are_relayed(self):
        tab = self.make()
        sent, changed = record(tab.send_to_vector_requested), record(
            tab.image_changed
        )
        exported = record(tab.export_requested)
        tab.converter.sendToVectorEditor.emit("<svg/>")
        tab.converter.imageChanged.emit()
        tab.converter.exportRequested.emit("<svg/>")
        self.assertEqual(sent, [("<svg/>",)])
        self.assertEqual(changed, [()])
        self.assertEqual(exported, [("<svg/>",)])

    def test_preview_follows_the_theme_with_the_drawing_on_white(self):
        """Fond de l'aperçu aux couleurs du thème ; le SVG posé sur une feuille blanche (traits noirs lisibles en
        sombre) ; « Envoyer vers l'éditeur » : le bouton principal du thème, pas un vert fixe."""
        from laser_studio.ui.app.theme import theme_color
        from laser_studio.ui.tabs.png2svg.svg_view import HAS_SVG_WIDGET
        tab = self.make()
        button = tab.converter.btn_send_vector
        self.assertEqual((button.property("role"), button.styleSheet()), ("primary", ""))
        if not HAS_SVG_WIDGET:
            self.skipTest("environnement : QtSvgWidgets absent")
        view = tab.converter.svg_view
        self.assertEqual(view.backgroundBrush().color(), theme_color("canvas", "#ffffff"))
        view.load_svg_bytes(b'<svg xmlns="http://www.w3.org/2000/svg" width="40" height="20">'
                            b'<rect width="40" height="20"/></svg>')
        self.assertEqual(view._paper.rect(), view.sceneRect())
        self.assertEqual(view._paper.brush().color().name(), "#ffffff")
        view.clear()
        self.assertTrue(view._paper.rect().isEmpty())

    def test_fit_button_shows_its_whole_text(self):
        """« Ajuster » (et ses traductions) entier, avec les marges du thème : il était limité à 60 px."""
        from unittest import mock
        from laser_studio.i18n import language
        from laser_studio.ui.app.theme import apply_app_theme
        saved_style, saved_palette = self.app.styleSheet(), self.app.palette()
        self.addCleanup(self.app.setPalette, saved_palette)
        self.addCleanup(self.app.setStyleSheet, saved_style)
        apply_app_theme(self.app, "new_dusk")
        for code in ("fr", "en", "de", "es"):
            with mock.patch.object(language, "_current_lang", code):     # rien d'écrit dans les préférences
                tab = self.make()
            tab.resize(1366, 700)
            tab.show()
            self.app.processEvents()
            button = tab.converter.btn_zoom_fit
            with self.subTest(language=code):
                self.assertGreaterEqual(button.width(), button.sizeHint().width())
            tab.close()

    def test_no_fullscreen_button_in_the_tab(self):
        # Plein écran : celui de la barre d'outils principale.
        tab = self.make()
        self.assertFalse(hasattr(tab, "fullscreen_requested"))


if __name__ == "__main__":
    unittest.main()
