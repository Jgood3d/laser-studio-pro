"""Contour d'un texte pour les outils qui le gravent ou le découpent (dessous de verre, porte-clés, boule de Noël,
guirlande), avec une seule règle de hauteur : la « Hauteur du texte » est celle des majuscules (le « H »).

Qt (QFont, QPainterPath) mais aucun widget : utilisable dans le fil de calcul d'un aperçu. Résultats gardés en cache
(la frappe recalcule souvent le même texte) ; les chemins rendus sont des copies, l'appelant peut les transformer.
"""
import threading
from functools import lru_cache

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QPainterPath, QTransform

TEXT_REF_PX = 200          # taille de référence de la police : grande, pour des courbes précises
LINE_SPACING = 1.15        # pas des lignes, en tailles de police
_LOCK = threading.RLock()  # fil de l'aperçu et fil de l'interface partagent les caches


def make_font(family, bold=False, italic=False, letter_spacing=100.0):
    """QFont de référence (TEXT_REF_PX pixels), contours vectoriels préférés."""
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
    """Hauteur du « H » de la police, rapportée à sa taille (environ 0,7)."""
    with _LOCK:
        return _cap_height(family, bool(bold), bool(italic)) / TEXT_REF_PX


def font_cap_height(font):
    """Hauteur du « H » de `font`, dans ses unités (pixels de sa taille)."""
    size = font.pixelSize() if font.pixelSize() > 0 else font.pointSizeF()
    return cap_height_ratio(font.family(), font.bold(), font.italic()) * size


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
    """Contour du texte (plusieurs lignes possibles), en mm, Y vers le haut : chaque ligne centrée sur x = 0, ligne
    de base de la première à y = 0, les suivantes en dessous. Le « H » de la police mesure `cap_height_mm`.
    Chemin vide si le texte est vide ou n'a aucun caractère dessinable."""
    with _LOCK:
        path = _text_path(text or "", family, round(float(cap_height_mm), 6), bool(bold), bool(italic),
                          round(float(letter_spacing), 6), round(float(line_spacing), 6))
        return QPainterPath(path)


@lru_cache(maxsize=2048)
def _missing(char, family, bold, italic):
    return _glyph_path(char, make_font(family, bold, italic)).isEmpty()


def missing_glyphs(text, family, bold=False, italic=False):
    """Caractères visibles du texte que la police (et ses polices de secours) ne sait pas dessiner en contour,
    émoji en couleur par exemple : ils disparaissent de la gravure. Chaîne sans doublon, dans l'ordre du texte."""
    out = []
    with _LOCK:
        for char in text or "":
            if char.isspace() or char in out or not char.isprintable() or char == "\ufe0f":
                continue
            if _missing(char, family, bool(bold), bool(italic)):
                out.append(char)
    return "".join(out)
