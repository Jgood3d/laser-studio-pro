"""3D preview of a flat part (keychain, Christmas bauble): software rendering (QPainter, no OpenGL).

The computation (extrusion of the contours, sorting, grain) is in `laser_studio.vector.plate_3d`, without Qt.
Here:
  - `Plate3DView`: the widget, which keeps the view angle (drag to rotate, wheel to zoom, double click to go back
    to the initial view) and the material;
  - `Plate3DPanel`: the view and its settings (material, thickness, PNG export), like the 3D preview of the box.
"""
import math

from PyQt6.QtCore import QPointF, QRect, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QTransform
from PyQt6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget,
)

from laser_studio.i18n import tr
from laser_studio.ui.widgets.auto_hide_label import AutoHideLabel
from laser_studio.vector import plate_3d, view_3d

DEFAULT_YAW = math.radians(-30.0)
DEFAULT_PITCH = math.radians(38.0)
_MAX_PITCH = math.radians(89.0)


def texture_from_pil(texture):
    """(PIL image "L", x, y, width, height) of `vector.plate_texture` -> (QImage, width, height, x, y) for
    `Plate3DPanel.set_faces(..., texture=)`. None -> None.

    Args:
        texture: (PIL "L" image, x, y, width, height) of vector.plate_texture, or None.

    Returns:
        The tuple (QImage, width, height, x, y) for Plate3DPanel.set_faces(), or None.
    """
    if texture is None:
        return None
    image, x0, y0, width, height = texture
    qimage = QImage(image.convert("RGBA").tobytes("raw", "RGBA"), image.width, image.height,
                    QImage.Format.Format_RGBA8888).copy()
    return qimage, width, height, x0, y0


class Plate3DView(QWidget):
    """3D rendering; `set_faces()` provides the part (`plate_3d.keychain_faces`, `ornament_faces`…). `order`
    (drawing order of the faces) and `grain` (grain of a face): those of the plates by default; the box,
    assembled from standing plates, gives its own (`view_3d.visible_faces`).
    """

    def __init__(self, parent=None, order=None, grain=None):
        super().__init__(parent)
        self._order = order or plate_3d.visible_faces
        self._grain = grain or plate_3d.grain_lines
        self.faces = []
        self._message = ""
        self._material = view_3d.DEFAULT_MATERIAL
        self._yaw, self._pitch, self._zoom = DEFAULT_YAW, DEFAULT_PITCH, 1.0
        self._centre, self._radius = (0.0, 0.0, 0.0), 1.0
        self._drag = None
        self._texture = None                 # (QImage, largeur mm, hauteur mm) : image raster posée sur le dessus
        self.setMinimumSize(320, 280)

    # ------------------------------------------------------------------
    def set_faces(self, faces, extent=None):
        """`extent`: (centre, radius) to keep, so that the scale does not move when the part changes shape (lid
        opening); without: that of the faces.

        Args:
            faces: faces of the part.
            extent: (centre, radius) to keep the scale, None for that of the faces.
        """
        self.faces, self._message = list(faces), ""
        self._centre, self._radius = extent or plate_3d.extent(self.faces)
        self.update()

    def set_texture(self, image, width_mm=0.0, height_mm=0.0, x0=0.0, y0=0.0):
        """Raster image (grayscale, white = not engraved) laid on top of the parts: its bottom left corner is at
        (x0, y0) in the reference of the contours, and it measures width_mm x height_mm. None: no image.

        Args:
            image: QImage in grayscale, white not engraved, or None.
            width_mm: width of the image in mm.
            height_mm: height of the image in mm.
            x0: X of its bottom left corner.
            y0: Y of its bottom left corner.
        """
        ok = image is not None and width_mm > 0 and height_mm > 0
        self._texture = (image, float(width_mm), float(height_mm), float(x0), float(y0)) if ok else None
        self.update()

    def set_message(self, message):
        """Nothing to show (input error, batch…): the text replaces the part.

        Args:
            message: text shown instead of the part.
        """
        self.faces, self._message = [], message
        self.update()

    def set_material(self, key):
        """Choose the material.

        Args:
            key: key of view_3d.MATERIALS, unknown ones giving the default.
        """
        self._material = key if key in view_3d.MATERIALS else view_3d.DEFAULT_MATERIAL
        self.update()

    def reset_view(self):
        """Go back to the initial view."""
        self._yaw, self._pitch, self._zoom = DEFAULT_YAW, DEFAULT_PITCH, 1.0
        self.update()

    # ------------------------------------------------------------------
    def mousePressEvent(self, event):
        """Start rotating.

        Args:
            event: Qt mouse event.
        """
        self._drag = (event.position().x(), event.position().y())

    def mouseMoveEvent(self, event):
        """Rotate while dragging.

        Args:
            event: Qt mouse event.
        """
        if self._drag is None:
            return
        x, y = event.position().x(), event.position().y()
        self._yaw -= (x - self._drag[0]) * 0.01
        self._pitch = min(max(self._pitch + (y - self._drag[1]) * 0.01, -_MAX_PITCH), _MAX_PITCH)
        self._drag = (x, y)
        self.update()

    def mouseReleaseEvent(self, _event):
        """Stop rotating.

        Args:
            _event: Qt mouse event.
        """
        self._drag = None

    def mouseDoubleClickEvent(self, _event):
        """Reset the view.

        Args:
            _event: Qt mouse event.
        """
        self.reset_view()

    def wheelEvent(self, event):
        """Zoom with the mouse wheel.

        Args:
            event: Qt wheel event.
        """
        step = 1.0 + 0.0012 * event.angleDelta().y()
        self._zoom = min(max(self._zoom * step, 0.3), 6.0)
        self.update()

    # ------------------------------------------------------------------
    def paintEvent(self, _event):
        """Draw the part.

        Args:
            _event: Qt paint event.
        """
        painter = QPainter(self)
        self._paint(painter, self.width(), self.height(), self.palette().window().color())

    def render_image(self, width=1600, height=1200, background=None):
        """The current rendering (same angle, zoom and material) into a QImage, for the export.

        Args:
            width: image width in pixels.
            height: image height in pixels.
            background: background QColor, None for white.

        Returns:
            The rendered QImage.
        """
        image = QImage(int(width), int(height), QImage.Format.Format_ARGB32)
        painter = QPainter(image)
        self._paint(painter, int(width), int(height), background or QColor(255, 255, 255))
        painter.end()
        return image

    def save_png(self, path, width=1600, height=1200):
        """Save the current rendering as PNG.

        Args:
            path: file to write.
            width: image width in pixels.
            height: image height in pixels.

        Returns:
            True if the file was written.
        """
        return self.render_image(width, height).save(path, "PNG")

    def _paint(self, painter, width, height, background):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(0, 0, width, height, background)
        if not self.faces:
            painter.setPen(QColor(217, 83, 79))
            painter.drawText(QRect(0, 0, width, height).adjusted(14, 14, -14, -14),
                             int(Qt.AlignmentFlag.AlignCenter.value) | int(Qt.TextFlag.TextWordWrap.value),
                             self._message)
            return
        base, grain = view_3d.MATERIALS[self._material]
        burnt = plate_3d.engrave_color(self._material)
        scale = min(width, height) / (2.0 * self._radius) * 0.9 * self._zoom
        cx, cy, _ = view_3d.project_point(self._centre, self._yaw, self._pitch)
        mid_x, mid_y = width / 2.0, height / 2.0

        def screen(point):
            return QPointF(mid_x + (point[0] - cx) * scale, mid_y - (point[1] - cy) * scale)

        for face, pts, holes, shade in self._order(self.faces, self._yaw, self._pitch):
            path = QPainterPath()
            for loop in [pts] + holes:
                path.moveTo(screen(loop[0]))
                for q in loop[1:]:
                    path.lineTo(screen(q))
                path.closeSubpath()
            path.setFillRule(Qt.FillRule.OddEvenFill)
            body = getattr(face, "kind", "body") == "body"      # les faces de la boîte n'ont pas de « kind »
            engraved = not body
            fill = QColor(*(min(255, int(c * shade)) for c in (burnt if engraved else base)))
            if engraved:
                painter.setPen(Qt.PenStyle.NoPen)
            else:
                painter.setPen(QPen(QColor(*(int(c * 0.5) for c in fill.getRgb()[:3])), 0.6))
            painter.setBrush(fill)
            painter.drawPath(path)
            if grain > 0.0:
                self._draw_grain(painter, path, face, grain, fill, screen)
            if self._texture is not None and body and face.normal[2] > 0.5:
                self._draw_texture(painter, path, face.points[0][2], screen)

    def _draw_texture(self, painter, path, z, screen):
        """The raster image on a top face (z plane): the projection is affine, a QTransform is enough. Multiply:
        white leaves the wood, black burns it.

        Args:
            painter: painter of the view.
            path: clipping path of the top face.
            z: height of the face plane.
            screen: converts a projected point to widget coordinates.
        """
        image, width_mm, height_mm, x0, y0 = self._texture
        pw, ph = image.width(), image.height()
        if pw < 1 or ph < 1:
            return
        origin = screen(view_3d.project_point((x0, y0 + height_mm, z), self._yaw, self._pitch))
        right = screen(view_3d.project_point((x0 + width_mm, y0 + height_mm, z), self._yaw, self._pitch))
        down = screen(view_3d.project_point((x0, y0, z), self._yaw, self._pitch))
        transform = QTransform((right.x() - origin.x()) / pw, (right.y() - origin.y()) / pw,
                               (down.x() - origin.x()) / ph, (down.y() - origin.y()) / ph, origin.x(), origin.y())
        painter.save()
        painter.setClipPath(path)
        painter.setTransform(transform)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
        painter.drawImage(0, 0, image)
        painter.restore()

    def _draw_grain(self, painter, path, face, grain, fill, screen):
        """Grain: thin lines parallel to the wood fibre, limited to the face."""
        lines = self._grain(face, grain)
        if not lines:
            return
        red, green, blue, _alpha = fill.getRgb()
        painter.save()
        painter.setClipPath(path)
        for start, end, alpha in lines:
            painter.setPen(QPen(QColor(int(red * 0.62), int(green * 0.6), int(blue * 0.55), alpha), 0.7))
            painter.drawLine(screen(view_3d.project_point(start, self._yaw, self._pitch)),
                             screen(view_3d.project_point(end, self._yaw, self._pitch)))
        painter.restore()


class Plate3DPanel(QWidget):
    """The 3D view, the material (as for the box), the thickness of the plate and the PNG export.

    `thickness_changed`: the thickness has changed, the part must be rebuilt (`set_faces`). The material only
    changes the drawing. `settings()` returns what must be remembered ("material", "thickness_mm").
    """

    thickness_changed = pyqtSignal()

    def __init__(self, saved=None, parent=None):
        super().__init__(parent)
        saved = saved or {}
        self.view3d = Plate3DView()
        self.view3d.setToolTip(tr("plate3d.view3d_hint"))

        self.combo_material = QComboBox()
        # Le nom de matière le plus long n'impose pas sa largeur à l'aperçu (fenêtre des générateurs en 1366 x 768)
        self.combo_material.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo_material.setMinimumContentsLength(6)
        for key in view_3d.MATERIALS:
            self.combo_material.addItem(tr(f"plate3d.material_{key}"), key)
        index = self.combo_material.findData(saved.get("material", view_3d.DEFAULT_MATERIAL))
        self.combo_material.setCurrentIndex(max(0, index))
        self.view3d.set_material(self.combo_material.currentData())
        self.combo_material.currentIndexChanged.connect(
            lambda *_: self.view3d.set_material(self.combo_material.currentData()))

        self.spin_thickness = QDoubleSpinBox()
        self.spin_thickness.setRange(plate_3d.MIN_THICKNESS, plate_3d.MAX_THICKNESS)
        self.spin_thickness.setDecimals(2)
        self.spin_thickness.setSingleStep(0.1)
        self.spin_thickness.setSuffix(" mm")
        self.spin_thickness.setValue(saved.get("thickness_mm", plate_3d.DEFAULT_THICKNESS))
        self.spin_thickness.setToolTip(tr("plate3d.thickness_tip"))
        self.spin_thickness.valueChanged.connect(lambda *_: self.thickness_changed.emit())

        self.btn_export_png = QPushButton(tr("plate3d.export_png"))
        self.btn_export_png.clicked.connect(self._export_png)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.lbl_note = AutoHideLabel()            # ex. « Lot : l'aperçu montre le premier prénom »
        self.lbl_note.setWordWrap(True)
        self.lbl_note.setStyleSheet("color: #ffb86b;")
        layout.addWidget(self.lbl_note)
        layout.addWidget(self.view3d, 1)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr("plate3d.material")))
        row.addWidget(self.combo_material, 1)
        row.addWidget(QLabel(tr("plate3d.thickness")))
        row.addWidget(self.spin_thickness)
        row.addWidget(self.btn_export_png)
        layout.addLayout(row)
        hint = QLabel(tr("plate3d.view3d_hint"))
        hint.setStyleSheet("color: #8b93a7; font-size: 12px;")
        layout.addWidget(hint)

    def material(self):
        """Chosen material.

        Returns:
            The key of the chosen material.
        """
        return self.combo_material.currentData()

    def thickness(self):
        """Chosen thickness (mm).

        Returns:
            The thickness in mm.
        """
        return self.spin_thickness.value()

    def settings(self):
        """Settings to remember.

        Returns:
            Dictionary with "material" and "thickness_mm".
        """
        return {"material": self.material(), "thickness_mm": self.thickness()}

    def set_faces(self, faces, note="", texture=None):
        """The part to show; `note`: a remark displayed above (empty: none). `texture`: (QImage, width mm, height
        mm[, x0, y0]) of a raster image laid on top (see `texture_from_pil`), or None.

        Args:
            faces: faces of the part.
            note: remark shown above, "" for none.
            texture: (QImage, width mm, height mm[, x0, y0]) as given by texture_from_pil(), or None.
        """
        self.lbl_note.setText(note)
        self.view3d.set_faces(faces)
        self.view3d.set_texture(*(texture or (None, 0.0, 0.0)))

    def set_message(self, message):
        """No part: `message` (input error…) takes the place of the view.

        Args:
            message: text shown instead of the view.
        """
        self.lbl_note.setText("")
        self.view3d.set_message(message)

    def _export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("plate3d.export_png"), tr("plate3d.default_png"),
                                              tr("plate3d.png_filter"))
        if path:
            if not path.lower().endswith(".png"):
                path += ".png"
            self.view3d.save_png(path)
