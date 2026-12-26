"""Harmless Qt warnings, kept out of the console."""
import sys

from PyQt6.QtCore import QLoggingCategory, qInstallMessageHandler

# Messages écartés par qt_message_handler.
IGNORED_QT_MESSAGES = (
    # Sous Wayland, seule une fenêtre popup (menu, liste déroulante) peut
    # capturer la souris. Quand un widget de Qt le demande pour une fenêtre
    # normale, Qt ignore la demande et écrit ce message.
    "This plugin supports grabbing the mouse only for popup windows",
    # Sous Windows, dès que le programme liste les polices (liste des polices du texte, police à chasse fixe), Qt
    # essaie aussi les vieilles polices bitmap du système (Fixedsys, Terminal, MS Sans Serif, 8514oem…) que
    # DirectWrite ne sait pas lire : une ligne par police, à chaque lancement. Aucune n'est utilisée par le programme.
    "DirectWrite: CreateFontFaceFromHDC() failed",
    # Plateforme « offscreen » (tests, captures) : elle ne sait pas transmettre les tailles minimale et maximale
    # d'une fenêtre et l'écrit à chaque fenêtre montrée.
    "This plugin does not support propagateSizeHints()",
    # Émoji d'une police en images à tailles fixes (Noto Color Emoji d'Ubuntu) : FreeType ne donne pas de contour
    # à la taille demandée. Le caractère est alors signalé à l'utilisateur comme absent de la gravure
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
    # Sous Wayland, Qt affiche « qt.qpa.wayland.textinput: … Trying to
    # disable … but 0x0 is focused » quand le focus clavier change à la
    # fermeture d'une fenêtre : avertissement interne à Qt, sans conséquence.
    # On masque cette seule catégorie (QT_LOGGING_RULES permet de la
    # réactiver).
    QLoggingCategory.setFilterRules("qt.qpa.wayland.textinput=false")
