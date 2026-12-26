"""Contour of a text for the tools that engrave or cut it (coaster, keychain, Christmas ornament, garland), with a
single height rule: the "Hauteur du texte" (text height) is that of the capitals (the "H").

Qt (QFont, QPainterPath) but no widget: usable in the computation thread of a preview. Results kept in cache
(typing often recomputes the same text); the returned paths are copies, the caller may transform them.
"""
import threading
from functools import lru_cache

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPainterPath, QTransform

TEXT_REF_PX = 200          # taille de référence de la police : grande, pour des courbes précises
LINE_SPACING = 1.15        # pas des lignes, en tailles de police
_LOCK = threading.RLock()  # fil de l'aperçu et fil de l'interface partagent les caches


def make_font(family, bold=False, italic=False, letter_spacing=100.0):
    """Reference QFont (TEXT_REF_PX pixels), vector outlines preferred.

    Args:
        family: font family.
        bold: bold face.
        italic: italic face.
        letter_spacing: percent of the normal spacing.

    Returns:
        The `QFont`.
    """
    font = QFont(family)
    font.setPixelSize(TEXT_REF_PX)
    font.setBold(bool(bold))
    font.setItalic(bool(italic))
    font.setStyleStrategy(QFont.StyleStrategy.PreferOutline)
    if abs(letter_spacing - 100.0) > 1e-9:
        font.setLetterSpacing(QFont.SpacingType.PercentageSpacing, letter_spacing)
    return font


def _glyph_path(text, font):
    path = QPainterPath()
    path.addText(0.0, 0.0, font, text)
    return path


@lru_cache(maxsize=64)
def _cap_height(family, bold, italic):
    height = _glyph_path("H", make_font(family, bold, italic)).boundingRect().height()
    return height if height > 0 else TEXT_REF_PX * 0.7      # police sans « H » : proportion courante


def cap_height_ratio(family, bold=False, italic=False):
    """Height of the "H" of the font, relative to its size (about 0.7).

    Args:
        family: font family.
        bold: bold face.
        italic: italic face.

    Returns:
        The ratio.
    """
    with _LOCK:
        return _cap_height(family, bool(bold), bool(italic)) / TEXT_REF_PX


@lru_cache(maxsize=256)
def _text_path(text, family, cap_height_mm, bold, italic, letter_spacing, line_spacing):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    full = QPainterPath()
    full.setFillRule(Qt.FillRule.WindingFill)
    if not lines:
        return full
    font = make_font(family, bold, italic, letter_spacing)
    scale = cap_height_mm / _cap_height(family, bold, italic)
    step = TEXT_REF_PX * line_spacing
    for index, line in enumerate(lines):
        path = QTransform(1, 0, 0, -1, 0, 0).map(_glyph_path(line, font))      # Y vers le haut
        rect = path.boundingRect()
        if rect.isEmpty():
            continue
        full.addPath(QTransform.fromTranslate(-rect.center().x(), -index * step).map(path))
    full = QTransform.fromScale(scale, scale).map(full.simplified())
    full.setFillRule(Qt.FillRule.WindingFill)
    return full


def text_path(text, family, cap_height_mm, bold=False, italic=False, letter_spacing=100.0,
              line_spacing=LINE_SPACING):
    """Contour of the text (several lines possible), in mm, Y upwards: each line centred on x = 0, baseline of the
    first at y = 0, the following ones below. The "H" of the font measures `cap_height_mm`. Empty path if the
    text is empty or has no drawable character.

    Args:
        text: content.
        family: font family.
        cap_height_mm: height of the "H".
        bold: bold face.
        italic: italic face.
        letter_spacing: percent of the normal spacing.
        line_spacing: line pitch factor.

    Returns:
        A new `QPainterPath`.
    """
    with _LOCK:
        path = _text_path(text or "", family, round(float(cap_height_mm), 6), bool(bold), bool(italic),
                          round(float(letter_spacing), 6), round(float(line_spacing), 6))
        return QPainterPath(path)


@lru_cache(maxsize=2048)
def _missing(char, family, bold, italic):
    return _glyph_path(char, make_font(family, bold, italic)).isEmpty()


def missing_glyphs(text, family, bold=False, italic=False):
    """Visible characters of the text that the font (and its fallback fonts) cannot draw as outlines, color emoji
    for instance: they disappear from the engraving. String without duplicates, in text order.

    Args:
        text: content.
        family: font family.
        bold: bold face.
        italic: italic face.

    Returns:
        The missing characters.
    """
    out = []
    with _LOCK:
        for char in text or "":
            if char.isspace() or char in out or not char.isprintable() or char == "\ufe0f":
                continue
            if _missing(char, family, bool(bold), bool(italic)):
                out.append(char)
    return "".join(out)
