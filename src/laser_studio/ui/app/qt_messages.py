"""Harmless Qt warnings, kept out of the console."""
import sys

from PyQt6.QtCore import QLoggingCategory, qInstallMessageHandler

# Messages discarded by qt_message_handler.
IGNORED_QT_MESSAGES = (
    # On Wayland, only a popup window (menu, drop-down list) can
    # grab the mouse. When a Qt widget asks for it for a normal
    # window, Qt ignores the request and writes this message.
    "This plugin supports grabbing the mouse only for popup windows",
    # On Windows, as soon as the program lists the fonts (text font list, fixed width font), Qt
    # also tries the old bitmap fonts of the system (Fixedsys, Terminal, MS Sans Serif, 8514oem…) that
    # DirectWrite cannot read: one line per font, at each launch. None is used by the program.
    "DirectWrite: CreateFontFaceFromHDC() failed",
    # "offscreen" platform (tests, screenshots): it cannot pass on the minimum and maximum
    # sizes of a window and writes so for each window shown.
    "This plugin does not support propagateSizeHints()",
    # Emoji of a font made of fixed size images (Ubuntu's Noto Color Emoji): FreeType gives no outline
    # at the requested size. The character is then reported to the user as missing from the engraving
    # (vector/text_outline.missing_glyphs).
    "load glyph failed err=",
)


def qt_message_handler(mode, context, message):
    """Print the Qt messages as usual, except those of IGNORED_QT_MESSAGES.

    Args:
        mode: severity given by Qt, unused.
        context: Qt message context, whose category prefixes the text.
        message: text, dropped if it contains a fragment of IGNORED_QT_MESSAGES.
    """
    if any(ignored in message for ignored in IGNORED_QT_MESSAGES):
        return
    category = context.category
    prefix = f"{category}: " if category and category != "default" else ""
    sys.stderr.write(f"{prefix}{message}\n")


def install_qt_message_filters():
    """Install the filters, to call at launch before QApplication."""
    qInstallMessageHandler(qt_message_handler)
    # On Wayland, Qt displays "qt.qpa.wayland.textinput: … Trying to
    # disable … but 0x0 is focused" when the keyboard focus changes on
    # closing a window: warning internal to Qt, without consequence.
    # Only this category is hidden (QT_LOGGING_RULES allows turning
    # it back on).
    QLoggingCategory.setFilterRules("qt.qpa.wayland.textinput=false")
