""""À propos et soutien" (about and support) window: presentation of the software (banner, version, description,
licence), then three cards to write to the support, join the WhatsApp community and support the project on ko-fi.

    AboutDialog(window, on_documentation=forms.help).exec()
"""

from PyQt6.QtCore import QRect, Qt, QUrl
from PyQt6.QtGui import QCursor, QDesktopServices, QPixmap
from PyQt6.QtWidgets import (
    QApplication, QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QToolTip, QVBoxLayout, QWidget,
)

from laser_studio.core.constants import COMMUNITY_QR_IMAGE, COMMUNITY_URL, KOFI_URL, SUPPORT_EMAIL
from laser_studio.core.paths import find_resource
from laser_studio.core.version import APP_VERSION
from laser_studio.i18n import tr
from laser_studio.ui.about.banner_pixmap import AboutBannerPixmap
from laser_studio.ui.widgets.screen_fit import fit_to_screen

COFFEE_IMAGE = "buy_me_a_coffee.png"
QR_SIZE = 110                    # côté du QR code (px)
COFFEE_SIZE = 40                 # logo de la tasse (px)
# Cartes et badge : couleurs de la palette du thème choisi, pour suivre tous les thèmes.
CARD_STYLE = ("QFrame#aboutCard { border: 1px solid palette(mid); border-radius: 8px;"
              " background: palette(alternate-base); }")
BADGE_STYLE = ("background: palette(highlight); color: palette(highlighted-text); border-radius: 9px;"
               " padding: 2px 10px;")


def _label(text, *, bold=False, scale=1.0, muted=False):
    """Wrapped text; `scale`: size relative to the system font, to follow a large font."""
    label = QLabel(text)
    label.setWordWrap(True)
    font = label.font()
    font.setBold(bold)
    font.setPointSizeF(font.pointSizeF() * scale)
    label.setFont(font)
    if muted:
        label.setStyleSheet("color: palette(placeholder-text)")
    return label


def _image(filename, size, accessible_name=""):
    """Square image of `size` px; missing (incomplete package), an empty QLabel: the text and the button are enough."""
    label = QLabel()
    label.setAccessibleName(accessible_name)
    path = find_resource(filename)
    if path:
        label.setPixmap(QPixmap(path).scaled(
            size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
    return label


class AboutDialog(QDialog):
    """"À propos et soutien" window, to open with exec(). `on_documentation()` opens the documentation (link at the
    bottom); without it, the link is only text.
    """

    MIN_WIDTH = 800
    BANNER_HEIGHT = 170
    MARGIN = 24                  # marges gauche et droite de la fenêtre
    CARD_MARGIN = 16             # marges intérieures d'une carte
    CARD_SPACING = 12

    def __init__(self, parent=None, on_documentation=None):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.about_title"))
        self._on_documentation = on_documentation
        # La largeur suit la police du système : une carte doit tenir l'adresse du support sur une ligne, et ses
        # deux boutons côte à côte (plus large qu'on ne le croit avec une grande police).
        metrics = self.fontMetrics()
        buttons = (metrics.horizontalAdvance(tr("dialog.about.write"))
                   + metrics.horizontalAdvance(tr("dialog.about.copy")) + 3 * 24)
        card_width = max(metrics.horizontalAdvance(SUPPORT_EMAIL) + 8, buttons) + 2 * self.CARD_MARGIN
        self.width_px = max(self.MIN_WIDTH, 3 * card_width + 2 * self.CARD_SPACING + 2 * self.MARGIN)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._banner_label())
        body = QVBoxLayout()
        body.setContentsMargins(self.MARGIN, 18, self.MARGIN, 18)
        body.setSpacing(10)
        body.addLayout(self._identity())
        body.addWidget(_label(tr("dialog.about.description")))
        body.addWidget(_label(tr("dialog.about.license"), muted=True))
        body.addSpacing(8)
        body.addWidget(_label(tr("dialog.about.reach_us"), bold=True))
        cards = QHBoxLayout()
        cards.setSpacing(self.CARD_SPACING)
        cards.addWidget(self._support_card(), 1)
        cards.addWidget(self._community_card(), 1)
        cards.addWidget(self._coffee_card(), 1)
        body.addLayout(cards)
        body.addSpacing(6)
        body.addLayout(self._footer())
        layout.addLayout(body)
        # Hauteur des textes repliés à cette largeur : sans elle, Qt peut couper les cartes.
        height = layout.totalHeightForWidth(self.width_px)
        self.setMinimumSize(self.width_px, height)
        self.resize(self.width_px, height)
        fit_to_screen(self)                    # jamais plus grande que l'écran (portable à 150 %)

    # -- haut de la fenêtre

    def _banner_label(self):
        """The banner as a strip (the middle of the image), or a message in red if it cannot be found."""
        screen_owner = self.parentWidget() or self
        banner = AboutBannerPixmap(self.width_px, screen_owner.devicePixelRatioF())
        label = QLabel()
        error = banner.error_message()
        if error is not None:
            label.setText(error)
            label.setStyleSheet("color: #cc6666;")
            label.setWordWrap(True)
            return label
        ratio = banner.devicePixelRatio()
        height = min(banner.height(), round(self.BANNER_HEIGHT * ratio))
        strip = banner.copy(QRect(0, (banner.height() - height) // 2, banner.width(), height))
        strip.setDevicePixelRatio(ratio)
        label.setPixmap(strip)
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        return label

    @staticmethod
    def _identity():
        """Name of the software and version badge."""
        row = QHBoxLayout()
        row.setSpacing(12)
        row.addWidget(_label("Laser Studio Pro", bold=True, scale=1.5))
        badge = QLabel(f"{tr('menu.help.version')} {APP_VERSION}")
        badge.setStyleSheet(BADGE_STYLE)
        row.addWidget(badge)
        row.addStretch(1)
        return row

    # -- cartes

    @staticmethod
    def _card(title, text, *widgets):
        """Card: title, text, then `widgets` (the last one, its button, stays at the bottom)."""
        card = QFrame()
        card.setObjectName("aboutCard")
        # Largeur ignorée : les trois cartes se partagent la place à parts égales, quel que soit leur texte.
        card.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        card.setStyleSheet(CARD_STYLE)
        column = QVBoxLayout(card)
        column.setContentsMargins(AboutDialog.CARD_MARGIN, 16, AboutDialog.CARD_MARGIN, 16)
        column.setSpacing(10)
        column.addWidget(_label(title, bold=True, scale=1.15))
        column.addWidget(_label(text))
        for widget in widgets[:-1]:
            column.addWidget(widget)
        column.addStretch(1)
        column.addWidget(widgets[-1])
        for button in card.findChildren(QPushButton):
            button.setAutoDefault(False)        # Entrée ne déclenche pas un e-mail ou une page web par mégarde
        return card

    def _support_card(self):
        address = QLabel(SUPPORT_EMAIL)
        address.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.copy_button = QPushButton(tr("dialog.about.copy"))
        self.copy_button.setToolTip(tr("dialog.about.copy_tip"))
        self.copy_button.clicked.connect(self.copy_address)
        self.email_button = QPushButton(tr("dialog.about.write"))
        self.email_button.setProperty("role", "primary")       # couleurs du thème (theme.py)
        self.email_button.clicked.connect(lambda: self.open_url(f"mailto:{SUPPORT_EMAIL}"))
        buttons = QWidget()
        row = QHBoxLayout(buttons)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.email_button, 1)
        row.addWidget(self.copy_button)
        return self._card(tr("dialog.about.support_title"), tr("dialog.about.support_text"), address, buttons)

    def _community_card(self):
        self.qr_label = _image(COMMUNITY_QR_IMAGE, QR_SIZE, tr("ui.community_qr_name"))
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.community_button = QPushButton(tr("dialog.about.open_link"))
        self.community_button.clicked.connect(lambda: self.open_url(COMMUNITY_URL))
        return self._card(tr("dialog.about.community_title"), tr("dialog.about.community_text"),
                          self.qr_label, self.community_button)

    def _coffee_card(self):
        link = _label(KOFI_URL.removeprefix("https://"), muted=True)
        self.coffee_button = QPushButton(tr("dialog.about.coffee_button"))
        self.coffee_button.clicked.connect(lambda: self.open_url(KOFI_URL))
        return self._card(tr("dialog.about.coffee_title"), tr("dialog.about.coffee_text"),
                          _image(COFFEE_IMAGE, COFFEE_SIZE), link, self.coffee_button)

    # -- bas de la fenêtre

    def _footer(self):
        """Link to the documentation and Close button."""
        row = QHBoxLayout()
        if self._on_documentation is not None:
            text = tr("dialog.about.doc_hint").format(
                documentation=f'<a href="doc">{tr("menu.help.documentation").lower()}</a>')
        else:
            text = tr("dialog.about.doc_hint").format(documentation=tr("menu.help.documentation").lower())
        self.doc_label = _label(text, muted=True)
        self.doc_label.linkActivated.connect(lambda _link: self._on_documentation())
        row.addWidget(self.doc_label, 1)
        close = QPushButton(tr("dialog.about.close"))
        close.clicked.connect(self.reject)
        row.addWidget(close)
        return row

    # -- actions

    def copy_address(self):
        """Copy the support address to the clipboard and say so in a bubble."""
        QApplication.clipboard().setText(SUPPORT_EMAIL)
        QToolTip.showText(QCursor.pos(), tr("dialog.about.copied"), self.copy_button)

    @staticmethod
    def open_url(url):
        """Open `url` (web page or e-mail) with the application of the system.

        Args:
            url: web address or "mailto:" link.
        """
        QDesktopServices.openUrl(QUrl(url))
