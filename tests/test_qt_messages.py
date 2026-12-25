"""Filtre des avertissements de Qt sans conséquence
(ui.app.qt_messages.qt_message_handler)."""
import contextlib
import io
import os
import sys
import unittest

sys.path.insert(
    0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtCore import qInstallMessageHandler, qWarning
    from laser_studio.ui.app import qt_messages
except ImportError:  # PyQt6 manquant
    qt_messages = None


@unittest.skipIf(qt_messages is None, "qt_messages non importable ici")
class QtMessageHandlerTests(unittest.TestCase):
    def emit(self, text):
        err = io.StringIO()
        previous = qInstallMessageHandler(qt_messages.qt_message_handler)
        try:
            with contextlib.redirect_stderr(err):
                qWarning(text)
        finally:
            qInstallMessageHandler(previous)      # le filtre de tools/run_tests.py reste en place
        return err.getvalue()

    # sys.stderr est remplacé pour tout le processus pendant emit : un autre thread (laissé par un autre test)
    # peut y écrire au même moment. On vérifie donc la présence ou l'absence du message, pas une sortie exacte.
    def test_wayland_mouse_grab_warning_is_dropped(self):
        self.assertNotIn("grabbing the mouse", self.emit(
            "This plugin supports grabbing the mouse only for popup windows"))

    def test_offscreen_size_hints_warning_is_dropped(self):
        self.assertNotIn("propagateSizeHints", self.emit("This plugin does not support propagateSizeHints()"))

    def test_bitmap_emoji_glyph_warning_is_dropped(self):
        self.assertNotIn("load glyph", self.emit("load glyph failed err=24 face=0x5555cb40ed10, glyph=128"))

    def test_windows_legacy_bitmap_font_warnings_are_dropped(self):
        self.assertNotIn("Fixedsys", self.emit(
            'DirectWrite: CreateFontFaceFromHDC() failed (erreur) for QFontDef(Family="Fixedsys", pointsize=9)'))

    def test_other_font_messages_are_still_shown(self):
        self.assertIn("Cannot open font file\n", self.emit("Cannot open font file"))

    def test_other_messages_are_still_shown(self):
        self.assertIn("Something else went wrong\n", self.emit("Something else went wrong"))


if __name__ == "__main__":
    unittest.main()
