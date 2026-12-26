"""Small utilities shared by the interface elements."""

import os
from contextlib import contextmanager

from PyQt6.QtCore import QByteArray, QPointF, QRect, QRectF, QSize, Qt, QTimer
from PyQt6.QtGui import QIcon, QIconEngine, QPainter, QPalette, QPen, QPixmap, QPolygonF
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import QApplication, QFrame, QPushButton, QScrollArea, QToolButton

from laser_studio.core.constants import JOG_BUTTON_SIZE
from laser_studio.core.paths import find_resource
from laser_studio.ui.app.theme import has_mono_drawing, mono_icons_active, monochrome_svg

# Couleur du texte dans les icônes Breeze (classe ColorScheme-Text).
BREEZE_TEXT_COLOR = "#232629"
BREEZE_DIR = os.path.join("icons", "breeze", "22x22")
BREEZE_CONTEXTS = ("actions", "categories", "apps", "devices", "preferences")


class _ThemedIconEngine(QIconEngine):
    """Icon drawn at each display, in the text colour of the current theme: it follows a theme change on the fly (a
    frozen icon would keep the colour of the initial theme). `render(painter, rect, color)` draws in `rect`;
    greyed out, the icon takes the "disabled" colour of the theme.
    """

    def __init__(self, render):
        super().__init__()
        self._render = render

    def paint(self, painter, rect, mode, state):
        group = QPalette.ColorGroup.Disabled if mode == QIcon.Mode.Disabled else QPalette.ColorGroup.Normal
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        self._render(painter, QRectF(rect), QApplication.palette().color(group, QPalette.ColorRole.WindowText))
        painter.restore()

    def pixmap(self, size, mode, state):
        pixmap = QPixmap(size)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        self.paint(painter, QRect(0, 0, size.width(), size.height()), mode, state)
        painter.end()
        return pixmap

    def scaledPixmap(self, size, mode, state, scale):
        # Écran haute densité : dessinée en pixels réels, nette.
        pixmap = self.pixmap(QSize(round(size.width() * scale), round(size.height() * scale)), mode, state)
        pixmap.setDevicePixelRatio(scale)
        return pixmap

    def clone(self):
        return _ThemedIconEngine(self._render)


def painted_icon(palette, draw):
    """Drawn icon (32 px reference) in the text colour of the theme, redrawn at each display: it follows the light
    or dark theme, even changed on the fly. `draw(painter, color)` draws the content of the icon. (`palette`:
    kept for the callers; the palette of the application gives the colour.)

    Args:
        palette: ignored, the palette of the application gives the colour.
        draw: function (painter, color) drawing on a 32 px square.

    Returns:
        The QIcon.
    """
    def render(painter, rect, color):
        painter.translate(rect.topLeft())
        painter.scale(rect.width() / 32.0, rect.height() / 32.0)
        draw(painter, color)
    return QIcon(_ThemedIconEngine(render))


def _picture(painter, color):
    painter.setPen(QPen(color, 2))
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawRoundedRect(3, 5, 26, 22, 3, 3)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(color)
    painter.drawEllipse(QPointF(22, 12), 3, 3)
    painter.drawPolygon(QPolygonF([QPointF(5, 25), QPointF(13, 14), QPointF(19, 21), QPointF(22, 18),
                                   QPointF(27, 25)]))


def picture_icon(palette):
    """"Image" icon of the "Load an image" buttons: frame, mountains and sun, text colour of the theme.

    Args:
        palette: passed to painted_icon(), which ignores it.

    Returns:
        The "image" QIcon.
    """
    return painted_icon(palette, _picture)


def import_button(text, icon):
    """Big import button at the head of the import tabs: same look everywhere (main button of the theme, icon on the
    left, label on two lines: "… (or drag and drop)"). The file dropped on it is received by the window
    (FullLaserStudio.dropEvent).

    Args:
        text: label, on two lines.
        icon: icon shown on the left.

    Returns:
        The QPushButton.
    """
    button = QPushButton(text)
    button.setIcon(icon)
    button.setIconSize(QSize(28, 28))
    button.setProperty("role", "primary")          # couleurs du thème (theme.py)
    button.setMinimumHeight(52)
    return button


def tool_button(icon, tooltip, color=None):
    """Square icon button of the machine panels, label as a tooltip.

    `color`: background colour (Pause, Resume, Reset, Emergency stop and Send buttons). Without colour, the
    button is flat.

    Args:
        icon: icon of the button.
        tooltip: label shown as a tooltip.
        color: CSS background colour, None for a flat button.

    Returns:
        The square QToolButton.
    """
    button = QToolButton()
    button.setIcon(icon)
    button.setIconSize(QSize(24, 24))
    button.setToolTip(tooltip)
    button.setFixedSize(JOG_BUTTON_SIZE, JOG_BUTTON_SIZE)
    button.setAutoRaise(color is None)
    if color:
        # Désactivé (graveur non connecté) : le fond des boutons désactivés du thème, discret, au lieu de sa
        # couleur qui le ferait paraître actif (un gris fixe clair attirait l'œil plus que les boutons utiles).
        button.setStyleSheet(
            f"QToolButton {{ background-color: {color}; "
            "border-radius: 4px; }"
            "QToolButton:disabled { background-color: palette(alternate-base); }"
        )
    return button


def palette_icon(name, palette, fallback=None):
    """Icon `name` of the bundled Breeze pack (resources/icons/breeze), drawn in the text colour of `palette`.

    Redrawn at each display (_ThemedIconEngine), it stays readable on light and dark themes, even changed on the
    fly, whatever the icon theme of the desktop (Adwaita has no node, ungroup… icons). The coloured parts of the
    icon (red, blue) are kept. `fallback` if the icon is missing.

    Args:
        name: icon of the Breeze pack, without extension.
        palette: kept for the callers, the colour follows the application.
        fallback: QIcon returned if the icon is missing, None for an empty one.

    Returns:
        The QIcon.
    """
    path = next(
        (p for p in (find_resource(os.path.join(BREEZE_DIR, ctx, f"{name}.svg"))
                     for ctx in BREEZE_CONTEXTS) if p),
        None,
    )
    if path is None and not (mono_icons_active() and has_mono_drawing(name)):
        return fallback if fallback is not None else QIcon()
    svg = ""
    if path is not None:
        with open(path, encoding="utf-8") as f:
            svg = f.read()
    renderers = {}                          # (couleur, une seule couleur ?) -> QSvgRenderer, lu une fois

    def render(painter, rect, color):
        mono = mono_icons_active()          # lu à l'affichage : suit le thème changé à chaud
        if not svg and not mono:            # dessin propre aux thèmes d'une seule couleur, plus de mise
            if fallback is not None:
                fallback.paint(painter, rect.toRect())
            return
        key = (color.name(), mono)
        if key not in renderers:
            text = monochrome_svg(name, svg, key[0]) if mono else svg.replace(BREEZE_TEXT_COLOR, key[0])
            renderers[key] = QSvgRenderer(QByteArray(text.encode("utf-8")))
        renderers[key].render(painter, rect)

    return QIcon(_ThemedIconEngine(render))


def themed_icon(widget, theme_icon, fallback):
    """Icon of the system theme, otherwise standard icon of the Qt style.

    Args:
        widget: widget whose style gives the fallback.
        theme_icon: name of the system theme icon.
        fallback: QStyle standard pixmap.

    Returns:
        The QIcon.
    """
    return QIcon.fromTheme(theme_icon, widget.style().standardIcon(fallback))


def scaled_to_width_hidpi(pixmap, width, ratio):
    """Reduce `pixmap` to show it over `width` logical pixels, sharp on a screen at scale `ratio` (2.0 for a high
    resolution screen set to 200 %).

    Reducing to `width` real pixels then letting Qt enlarge the image ×ratio at display would make it blurry: it
    is therefore reduced to width × ratio real pixels, marked as such.

    Args:
        pixmap: image to reduce.
        width: target width in logical pixels.
        ratio: screen scale factor, values under 1 counting as 1.

    Returns:
        The reduced pixmap, its device pixel ratio set.
    """
    ratio = max(1.0, ratio)
    scaled = pixmap.scaledToWidth(
        round(width * ratio), Qt.TransformationMode.SmoothTransformation)
    scaled.setDevicePixelRatio(ratio)
    return scaled


def highlight(widget, focus=False):
    """Show `widget` to the user: scroll to it and surround it for two seconds, without activating it. `focus`: also
    give it the keyboard (a setting field, never a button which acts).

    Args:
        widget: widget to point out.
        focus: True to also give it the keyboard focus.
    """
    area = widget.parentWidget()
    while area is not None:
        if isinstance(area, QScrollArea):
            area.ensureWidgetVisible(widget)
        area = area.parentWidget()
    if focus:
        widget.setFocus(Qt.FocusReason.ShortcutFocusReason)
    frame = QFrame(widget.parentWidget())
    frame.setObjectName("search_highlight")
    frame.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    frame.setStyleSheet("#search_highlight { border: 3px solid palette(highlight); border-radius: 6px;"
                        " background: transparent; }")

    def place():                                        # la mise en page peut finir après l'affichage de l'onglet
        frame.setGeometry(widget.geometry().adjusted(-4, -4, 4, 4))
        frame.raise_()
        frame.show()

    place()
    for delay, slot in ((50, place), (2000, frame.deleteLater)):
        timer = QTimer(frame)                           # disparaît avec le cadre, donc avec la fenêtre
        timer.setSingleShot(True)
        timer.timeout.connect(slot)
        timer.start(delay)


@contextmanager
def busy_cursor():
    """Wait cursor during a long computation (nesting, series, export).

    Yields:
        Nothing, the wait cursor shows inside the block.
    """
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        yield
    finally:
        QApplication.restoreOverrideCursor()


def zoom_shortcuts(widget, zoom_in, zoom_out):
    """Ctrl++ (or Ctrl+=, the "+" key of QWERTY keyboards) and Ctrl+- call `zoom_in()` / `zoom_out()` when `widget`
    or one of its fields has the focus.

    Args:
        widget: widget, with its children, where the shortcuts act.
        zoom_in: function called by Ctrl++.
        zoom_out: function called by Ctrl+-.
    """
    from PyQt6.QtGui import QKeySequence, QShortcut     # importé ici : seuls quelques onglets s'en servent

    for keys, slot in ((QKeySequence.StandardKey.ZoomIn, zoom_in), (QKeySequence("Ctrl+="), zoom_in),
                       (QKeySequence.StandardKey.ZoomOut, zoom_out)):
        shortcut = QShortcut(keys if isinstance(keys, QKeySequence) else QKeySequence(keys), widget)
        shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        shortcut.activated.connect(slot)
