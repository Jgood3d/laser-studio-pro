"""Fill rule of a path. The editor fills each object even-odd: a contour drawn twice at the same place cancels out.
The overlapping parts of a same object (tight letters, pen path crossing itself, joined pieces) would therefore
leave a hole in the engraving; welding the object replaces it with the contour of the area it covers with
"nonzero", readable even-odd. Qt geometry (QtGui) only, without widget.
"""
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QImage, QPainter, QTransform

# Scale of fill rule conversions (Qt flattens curves to about one unit).
FILL_RULE_SCALE = 100.0
# Side (pixels) of the image that compares the two fill rules of a path.
FILL_RULE_PROBE_PX = 1024


def even_odd_equivalent(path, fill_rule):
    """Path to fill even-odd that covers the same area as `path` filled with `fill_rule` ("nonzero" or "evenodd").

    Args:
        path: the `QPainterPath`.
        fill_rule: "nonzero" (default) or "evenodd".

    Returns:
        A new path with the even-odd rule.
    """
    if (fill_rule or "nonzero").strip().lower() == "evenodd" or not rules_differ(path):
        # Both rules fill the same way (common case: holes drawn in the opposite direction): curves kept.
        result = type(path)(path)
        result.setFillRule(Qt.FillRule.OddEvenFill)
        return result
    # simplified() flattens curves into small lines: only when the area really changes.
    up = QTransform.fromScale(FILL_RULE_SCALE, FILL_RULE_SCALE)
    scaled = up.map(path)
    scaled.setFillRule(Qt.FillRule.WindingFill)
    result = QTransform.fromScale(1 / FILL_RULE_SCALE, 1 / FILL_RULE_SCALE).map(scaled.simplified())
    result.setFillRule(Qt.FillRule.OddEvenFill)
    return result


def rules_differ(path):
    """True if `path` does not cover the same area with "nonzero" as even-odd (contours overlapping in the same
    direction), compared on an image of FILL_RULE_PROBE_PX on a side.

    Args:
        path: the `QPainterPath`.

    Returns:
        True if the two rules fill differently.
    """
    box = path.boundingRect()
    if box.isEmpty():
        return False
    scale = FILL_RULE_PROBE_PX / max(box.width(), box.height())
    to_image = QTransform.fromScale(scale, scale) * QTransform.fromTranslate(-box.left() * scale,
                                                                              -box.top() * scale)
    pictures = []
    for rule in (Qt.FillRule.WindingFill, Qt.FillRule.OddEvenFill):
        # Width multiple of 4: no padding bytes at the end of a line (never cleared, they would distort
        # the comparison).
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
    """`path` welded: its overlapping parts form a single area (the same path, curves kept, when there is nothing to
    weld).

    Args:
        path: the `QPainterPath`.

    Returns:
        The welded path.
    """
    return even_odd_equivalent(path, "nonzero")
