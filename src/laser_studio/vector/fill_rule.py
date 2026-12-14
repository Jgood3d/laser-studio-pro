"""Règle de remplissage d'un tracé. L'éditeur remplit chaque objet en pair-impair : un contour tracé deux fois
au même endroit s'annule. Les parties d'un même objet qui se recouvrent (lettres serrées, tracé à la plume qui se
recoupe, morceaux joints) laisseraient donc un trou à la gravure ; souder l'objet le remplace par le contour de la
surface qu'il couvre en « nonzero », lisible en pair-impair. Géométrie Qt (QtGui) seulement, sans widget."""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QTransform

# Échelle des conversions de règle de remplissage (Qt aplatit les courbes à environ une unité près).
FILL_RULE_SCALE = 100.0
# Côté (pixels) de l'image qui compare les deux règles de remplissage d'un tracé.
FILL_RULE_PROBE_PX = 1024


def even_odd_equivalent(path, fill_rule):
    """Tracé à remplir en pair-impair qui couvre la même surface que `path` rempli avec `fill_rule`
    (« nonzero » ou « evenodd »)."""
    if (fill_rule or "nonzero").strip().lower() == "evenodd" or not rules_differ(path):
        # Les deux règles remplissent pareil (cas courant : trous tracés en sens inverse) : courbes gardées.
        result = type(path)(path)
        result.setFillRule(Qt.FillRule.OddEvenFill)
        return result
    # simplified() aplatit les courbes en petites droites : seulement quand la surface change vraiment.
    up = QTransform.fromScale(FILL_RULE_SCALE, FILL_RULE_SCALE)
    scaled = up.map(path)
    scaled.setFillRule(Qt.FillRule.WindingFill)
    result = QTransform.fromScale(1 / FILL_RULE_SCALE, 1 / FILL_RULE_SCALE).map(scaled.simplified())
    result.setFillRule(Qt.FillRule.OddEvenFill)
    return result


def rules_differ(path):
    """Vrai si `path` ne couvre pas la même surface en « nonzero » qu'en pair-impair (des contours qui se
    recouvrent dans le même sens), comparé sur une image de FILL_RULE_PROBE_PX de côté."""
    box = path.boundingRect()
    if box.isEmpty():
        return False
    scale = FILL_RULE_PROBE_PX / max(box.width(), box.height())
    to_image = QTransform.fromScale(scale, scale) * QTransform.fromTranslate(-box.left() * scale,
                                                                              -box.top() * scale)
    pictures = []
    for rule in (Qt.FillRule.WindingFill, Qt.FillRule.OddEvenFill):
        # Largeur multiple de 4 : pas d'octets de bourrage en fin de ligne (jamais effacés, ils fausseraient
        # la comparaison).
        image = QImage(FILL_RULE_PROBE_PX + 4, FILL_RULE_PROBE_PX + 4, QImage.Format.Format_Grayscale8)
        image.fill(0)
        filled = to_image.map(path)
        filled.setFillRule(rule)
        painter = QPainter(image)
        painter.fillPath(filled, QColor(255, 255, 255))
        painter.end()
        pictures.append(image.constBits().asstring(image.sizeInBytes()))
    return pictures[0] != pictures[1]


def welded(path):
    """`path` soudé : ses parties qui se recouvrent forment une seule surface (le même tracé, courbes gardées,
    quand il n'y a rien à souder)."""
    return even_odd_equivalent(path, "nonzero")
