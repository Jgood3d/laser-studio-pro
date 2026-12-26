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
except ImportError:  # PyQt6 missing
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
            qInstallMessageHandler(previous)      # the filter of tools/run_tests.py stays in place
        return err.getvalue()

    # sys.stderr is replaced for the whole process during emit: another thread (left by another test)
    # may write to it at the same time. So we check for the presence or absence of the message, not an exact output.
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
