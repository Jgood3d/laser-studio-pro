"""Snapping of drawing and measure: ends and corners, midpoints, centres, quadrants, intersections, alignment lines
on these points, guides, then magnetic grid. Each target has its symbol on screen (square: end, triangle:
midpoint, circle: centre, diamond: quadrant, cross: intersection) and its name near the cursor. The targets
(vector/snap_targets.py) are computed once, and forgotten when the document changes.
"""
from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QBrush, QColor, QPainterPath, QPen, QTransform
from PyQt6.QtWidgets import QGraphicsItem, QGraphicsLineItem, QGraphicsPathItem, QGraphicsSimpleTextItem

from laser_studio.i18n import tr
from laser_studio.vector import guide_lines
from laser_studio.vector.snap_targets import ALIGN, CENTER, END, INTERSECTION, KINDS, MID, QUADRANT, SnapTargets

GUIDE = "guide"
# Rayon d'accroche au choix (menu « Accroche ») : pixels à l'écran, quel que soit le zoom.
RADIUS_PX = {"small": 6.0, "medium": 12.0, "large": 20.0}
SNAP_COLOR = "#ffc800"
ALIGN_COLOR = "#ff5ad2"


def _symbol(kind):
    """Symbol of a target, in screen pixels, centred on (0, 0)."""
    path = QPainterPath()
    r = 5.0
    if kind == END:
        path.addRect(-r, -r, 2 * r, 2 * r)
    elif kind == MID:
        path.moveTo(0, -r - 1)
        path.lineTo(r + 1, r)
        path.lineTo(-r - 1, r)
        path.closeSubpath()
    elif kind == CENTER:
        path.addEllipse(QPointF(0, 0), r, r)
    elif kind == QUADRANT:
        path.moveTo(0, -r - 1)
        path.lineTo(r + 1, 0)
        path.lineTo(0, r + 1)
        path.lineTo(-r - 1, 0)
        path.closeSubpath()
    else:                                           # intersection, alignement, guide : une croix
        path.moveTo(-r, -r)
        path.lineTo(r, r)
        path.moveTo(-r, r)
        path.lineTo(r, -r)
    return path


class EndpointSnap:
    """`canvas`: VectorCanvasView. `kinds`: active targets ("Snapping" menu of the editor bar); `radius_px`: radius
    in screen pixels; `suspended`: Ctrl held, nothing snaps for the time of the gesture.
    """

    def __init__(self, canvas):
        self.canvas = canvas
        self.enabled = True
        self.suspended = False
        self.radius_px = RADIUS_PX["medium"]
        self.kinds = set(KINDS)
        self.kind = None            # genre de la dernière accroche (symbole montré par show)
        self.refs = []              # cibles alignées de la dernière accroche (lignes pointillées)
        self._targets = None
        self._marker = None
        self._label = None
        self._lines = []

    def invalidate(self, *_args):
        """The document changed: targets to be recomputed at the next snap.

        Args:
            _args: arguments of the connected signal, not used.
        """
        self._targets = None

    def targets(self):
        """Snap targets of the document (cached).

        Returns:
            The SnapTargets of the active objects.
        """
        if self._targets is None:
            items = [item for item in self.canvas.items.all() if not item.inactive]
            self._targets = SnapTargets.build([item.obj for item in items])
        return self._targets

    def set_kind(self, kind, on):
        """Enable or disable a kind of snap target.

        Args:
            kind: kind of snap target.
            on: True enables it.
        """
        (self.kinds.add if on else self.kinds.discard)(kind)

    def snap(self, scene_pos, targets=None):
        """(position, snapped?) of `scene_pos`: on the closest target within the radius, otherwise aligned on the
        vertical or horizontal of a target or on a guide, otherwise (magnetic grid active) at the closest grid
        node, without mark (False). `targets`: SnapTargets instead of those of the document (node drag: without
        the moving nodes).

        Args:
            scene_pos: scene point to snap.
            targets: SnapTargets to use instead of those of the document.

        Returns:
            The pair (scene position, True if snapped).
        """
        self.kind, self.refs = None, []
        if not self.enabled or self.suspended:
            return scene_pos, False
        canvas = self.canvas
        pos = canvas.scene_to_mm(scene_pos)
        radius = self.radius_mm()
        targets = targets or self.targets()
        found = targets.nearest(pos, radius, self.kinds)
        if found is not None:
            (x, y), self.kind = found
            return canvas.mm_to_scene(x, y), True
        x, y = pos
        guided = False
        if ALIGN in self.kinds:
            aligned = targets.align(pos, radius)
            if aligned is not None:
                (x, y), self.refs = aligned
                self.kind = ALIGN
        for guide in canvas.document.guides:
            if guide[0] == "v" and abs(guide[1] - pos[0]) <= radius:
                x, guided = guide[1], True
            elif guide[0] == "h" and abs(guide[1] - pos[1]) <= radius:
                y, guided = guide[1], True
            elif guide[0] == "a" and not guided:
                foot, distance = guide_lines.project(guide, pos)
                if distance <= radius:
                    (x, y), guided = foot, True
        if guided and self.kind is None:
            self.kind = GUIDE
        if self.kind is not None:
            return canvas.mm_to_scene(x, y), True
        step = canvas.snap_step_mm
        if canvas.snap_enabled and step > 0:
            return canvas.mm_to_scene(*canvas.grid_point(x, y)), False
        return scene_pos, False

    # -- repères à l'écran

    def _make(self):
        scene = self.canvas.scene_obj
        self._marker = QGraphicsPathItem()
        self._marker.setPen(QPen(QColor("#222222"), 1))
        self._marker.setBrush(QBrush(QColor(SNAP_COLOR)))
        self._marker.setZValue(3000)
        self._marker.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
        scene.addItem(self._marker)
        self._label = QGraphicsSimpleTextItem()
        self._label.setBrush(QBrush(QColor(SNAP_COLOR)))
        self._label.setZValue(3000)
        self._label.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIgnoresTransformations, True)
        scene.addItem(self._label)
        pen = QPen(QColor(ALIGN_COLOR), 1, Qt.PenStyle.DashLine)
        pen.setCosmetic(True)
        for _ in range(2):
            line = QGraphicsLineItem()
            line.setPen(pen)
            line.setZValue(2990)
            scene.addItem(line)
            self._lines.append(line)

    def show(self, scene_pos):
        """Symbol of the last snap at `scene_pos`, its name beside, and the alignment lines.

        Args:
            scene_pos: scene point of the snap.
        """
        if self._marker is None:
            self._make()
        kind = self.kind or END
        self._marker.setPath(_symbol(kind))
        self._marker.setBrush(QBrush(QColor(SNAP_COLOR)) if kind not in (INTERSECTION, ALIGN, GUIDE)
                              else QBrush(Qt.BrushStyle.NoBrush))
        self._marker.setPen(QPen(QColor(ALIGN_COLOR if kind in (ALIGN, GUIDE) else "#222222"),
                                 2 if kind in (INTERSECTION, ALIGN, GUIDE) else 1))
        self._marker.setPos(scene_pos)
        self._marker.setVisible(True)
        self._label.setText(tr(f"snap.{kind}"))
        self._label.setPos(scene_pos)
        self._label.setTransform(QTransform.fromTranslate(10, -22))
        self._label.setVisible(True)
        canvas = self.canvas
        for i, line in enumerate(self._lines):
            if i < len(self.refs):
                ref = canvas.mm_to_scene(*self.refs[i])
                line.setLine(ref.x(), ref.y(), scene_pos.x(), scene_pos.y())
                line.setVisible(True)
            else:
                line.setVisible(False)

    def show_lines(self, lines):
        """Alignment lines and equal gaps of a move: [((x1, y1), (x2, y2))] in mm.

        Args:
            lines: list of ((x1, y1), (x2, y2)) in mm.
        """
        if self._marker is None:
            self._make()
        canvas = self.canvas
        while len(self._lines) < len(lines):
            extra = QGraphicsLineItem()
            extra.setPen(self._lines[0].pen())
            extra.setZValue(2990)
            canvas.scene_obj.addItem(extra)
            self._lines.append(extra)
        for i, line in enumerate(self._lines):
            if i < len(lines):
                a, b = canvas.mm_to_scene(*lines[i][0]), canvas.mm_to_scene(*lines[i][1])
                line.setLine(a.x(), a.y(), b.x(), b.y())
            line.setVisible(i < len(lines))

    def radius_mm(self):
        """Snap radius in mm, at the current zoom.

        Returns:
            The snap radius in mm at the current zoom.
        """
        canvas = self.canvas
        return self.radius_px / max(abs(canvas.transform().m11()) * canvas.px_per_mm, 1e-6)

    def hide(self):
        """Hide the snap mark and lines."""
        for item in [self._marker, self._label, *self._lines]:
            if item is not None:
                item.setVisible(False)

    def follow(self, scene_pos):
        """Snapped position of scene_pos, mark shown if snapped, hidden otherwise (hover, drag).

        Args:
            scene_pos: scene point.

        Returns:
            The snapped scene position.
        """
        return self.follow_with(scene_pos, None)

    def follow_with(self, scene_pos, targets):
        """follow, with the targets `targets` (see snap).

        Args:
            scene_pos: scene point.
            targets: SnapTargets to use, None for those of the document.

        Returns:
            The snapped scene position.
        """
        pos, snapped = self.snap(scene_pos, targets)
        if snapped:
            self.show(pos)
        else:
            self.hide()
        return pos

