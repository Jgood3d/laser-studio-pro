"""QR code page: content (link, text or Wi-Fi), code settings, engraving layer and preview of the engraved code.

The code is computed in a separate thread (BackgroundPreview): the first code loads OpenCV.
"""
from PyQt6.QtCore import QPointF, QRectF
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPalette
from PyQt6.QtWidgets import QCheckBox, QDialog, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout

from laser_studio.plugin_api import format_numbers, tr
from laser_studio.plugin_ui import (
    BackgroundPreview, ChoiceButtons, LayerPicker, PageState, PreviewPane, Section, ZoomablePreview, double_spin,
    int_spin, theme_color,
)

from . import geometry
from .build import error_text

# Plate and engraving colours of the preview (material colours, not interface ones)
MATERIAL = "#e8d3a8"
ENGRAVED = "#3b2a1a"
PAD = 16                     # margin (px) around the framed code
SECTIONS = ("content", "code", "layer")
# "Reset" puts these back; the content and the layer stay
DEFAULTS = {"size_mm": 30.0, "ec": "Q", "quiet": 4, "invert": False}


class QrPreview(ZoomablePreview):
    """The code on its plate, framed, at the zoom and panning of ZoomablePreview."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(260, 220)
        self.path = None
        self.size_mm = 1.0

    def set_code(self, result, size_mm):
        """Show a code, or nothing.

        Args:
            result: `QrResult` to draw, or None.
            size_mm: side of the code with its quiet zone, in mm.
        """
        self.path = None
        self.size_mm = size_mm
        if result is not None:
            path = QPainterPath()               # even-odd fill by default: holes stay light
            for poly in result.polygons:
                path.moveTo(poly[0][0], size_mm - poly[0][1])
                for x, y in poly[1:]:
                    path.lineTo(x, size_mm - y)
                path.closeSubpath()
            self.path = path
        self.update()

    def paintEvent(self, _event):
        """Draw the plate and the engraved modules.

        Args:
            _event: paint event, unused.
        """
        p = QPainter(self)
        p.fillRect(self.rect(), theme_color("canvas", "#1a1d24"))
        p.setPen(self.palette().color(QPalette.ColorRole.Mid))
        p.drawRect(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5))
        if self.path is not None:
            side = max(1e-6, self.size_mm)
            scale = max(1e-6, min(self.width() - 2 * PAD, self.height() - 2 * PAD) / side) * self.zoom
            p.translate(QPointF(self.width() / 2, self.height() / 2) + self.pan)
            p.scale(scale, scale)
            p.translate(-side / 2, -side / 2)
            p.fillRect(QRectF(0, 0, side, side), QColor(MATERIAL))
            p.fillPath(self.path, QColor(ENGRAVED))
        p.end()


class QrCodeDialog(QDialog):
    """Page of the QR code tool."""

    def __init__(self, parent=None, layers=None, saved_settings=None):
        super().__init__(parent)
        self.setWindowTitle(tr("qrcode.title"))
        self.page_state = PageState(self, reset_tip=tr("qrcode.reset_tip"))
        saved = saved_settings or {}
        folded = set(saved.get("sections", []))
        self.sections = {key: Section(tr(f"qrcode.section.{key}"), key not in folded) for key in SECTIONS}
        column = QVBoxLayout()
        for section in self.sections.values():
            column.addWidget(section)
        column.addStretch(1)

        form = self.sections["content"].form
        self.combo_kind = ChoiceButtons()
        self.combo_kind.addItem(tr("qrcode.kind_text"), "text")
        self.combo_kind.addItem(tr("qrcode.kind_wifi"), "wifi")
        self._select(self.combo_kind, saved.get("kind", "text"))
        form.addRow(tr("qrcode.kind"), self.combo_kind)
        self.edit_text = QLineEdit(str(saved.get("text", "https://")))
        self.edit_text.setToolTip(tr("qrcode.text_tip"))
        form.addRow(tr("qrcode.text"), self.edit_text)
        self.edit_ssid = QLineEdit(str(saved.get("ssid", "")))
        self.edit_ssid.setToolTip(tr("qrcode.ssid_tip"))
        form.addRow(tr("qrcode.ssid"), self.edit_ssid)
        # Not remembered: the settings are saved in clear in the preferences
        self.edit_password = QLineEdit()
        self.edit_password.setToolTip(tr("qrcode.password_tip"))
        form.addRow(tr("qrcode.password"), self.edit_password)
        self.combo_security = ChoiceButtons()
        for key in geometry.SECURITIES:
            self.combo_security.addItem(tr("qrcode.security_none") if key == "nopass" else key, key)
        self._select(self.combo_security, saved.get("security", "WPA"))
        form.addRow(tr("qrcode.security"), self.combo_security)

        form = self.sections["code"].form
        self.spin_size = double_spin(5.0, 500.0, float(saved.get("size_mm", DEFAULTS["size_mm"])), decimals=1)
        self.spin_size.setToolTip(tr("qrcode.size_tip"))
        form.addRow(tr("qrcode.size"), self.spin_size)
        self.combo_ec = ChoiceButtons()
        for key in geometry.EC_LEVELS:
            self.combo_ec.addItem(key, key, tr("qrcode.ec_tip"))
        self._select(self.combo_ec, saved.get("ec", DEFAULTS["ec"]))
        form.addRow(tr("qrcode.ec"), self.combo_ec)
        self.spin_quiet = int_spin(0, 10, int(saved.get("quiet", DEFAULTS["quiet"])))
        self.spin_quiet.setToolTip(tr("qrcode.quiet_tip"))
        form.addRow(tr("qrcode.quiet"), self.spin_quiet)
        self.chk_invert = QCheckBox(tr("qrcode.invert"))
        self.chk_invert.setToolTip(tr("qrcode.invert_tip"))
        self.chk_invert.setChecked(bool(saved.get("invert", DEFAULTS["invert"])))
        form.addRow("", self.chk_invert)
        self.warning = QLabel()
        self.warning.setProperty("warning", True)
        self.warning.setWordWrap(True)
        form.addRow(self.warning)
        self.warning.hide()

        self.combo_layer = LayerPicker(layers or [], "engrave", saved.get("layer"))
        self.sections["layer"].form.addRow(tr("qrcode.layer"), self.combo_layer)

        self.preview = QrPreview()
        self.pane = PreviewPane(self.preview, [(ENGRAVED, tr("qrcode.legend.engraved"))], tr("qrcode.zoom_fit"),
                                self)
        root = QHBoxLayout(self)
        root.addLayout(column, 3)
        root.addWidget(self.pane, 4)

        self._error = ""
        self._shown = None
        self._worker = BackgroundPreview(self._prepare, self._deliver, 150, self)
        self.pane.follow(self._worker)
        self.pane.busy_shown.connect(self._refresh_status)
        for edit in (self.edit_text, self.edit_ssid, self.edit_password):
            edit.textChanged.connect(self._worker.schedule)
        for combo in (self.combo_kind, self.combo_security, self.combo_ec):
            combo.currentIndexChanged.connect(self._worker.schedule)
        for spin in (self.spin_size, self.spin_quiet):
            spin.valueChanged.connect(self._worker.schedule)
        self.chk_invert.toggled.connect(self._worker.schedule)
        self.combo_kind.currentIndexChanged.connect(self._show_kind_rows)
        self._show_kind_rows()
        self._worker.run_now()

    @staticmethod
    def _select(combo, data):
        index = combo.findData(data)
        if index >= 0:
            combo.setCurrentIndex(index)

    def _show_kind_rows(self):
        """Only the fields of the chosen content."""
        wifi = self.combo_kind.currentData() == "wifi"
        form = self.sections["content"].form
        form.setRowVisible(self.edit_text, not wifi)
        for widget in (self.edit_ssid, self.edit_password, self.combo_security):
            form.setRowVisible(widget, wifi)

    def text(self):
        """Text to encode, from the content fields.

        Returns:
            The text, possibly empty.
        """
        if self.combo_kind.currentData() == "wifi":
            if not self.edit_ssid.text():
                return ""
            return geometry.payload("wifi", ssid=self.edit_ssid.text(), password=self.edit_password.text(),
                                    security=self.combo_security.currentData())
        return self.edit_text.text().strip()

    def params(self):
        """Arguments of `geometry.build_qr` read from the fields.

        Returns:
            A dictionary: text, ec, size_mm, quiet, invert.
        """
        return {"text": self.text(), "ec": self.combo_ec.currentData(), "size_mm": self.spin_size.value(),
                "quiet": self.spin_quiet.value(), "invert": self.chk_invert.isChecked()}

    def layer_id(self):
        """Identifier of the chosen engraving layer.

        Returns:
            The layer identifier, or None without layer.
        """
        return self.combo_layer.layer_id()

    def settings(self):
        """Settings to remember (not the Wi-Fi password).

        Returns:
            A dictionary of simple values, given back in `saved_settings` at the next opening.
        """
        return {"kind": self.combo_kind.currentData(), "text": self.edit_text.text(), "ssid": self.edit_ssid.text(),
                "security": self.combo_security.currentData(), "size_mm": self.spin_size.value(),
                "ec": self.combo_ec.currentData(), "quiet": self.spin_quiet.value(),
                "invert": self.chk_invert.isChecked(), "layer": self.layer_id(),
                "sections": [key for key, section in self.sections.items() if not section.is_expanded()]}

    def reset_settings(self):
        """"Reset" (footer of the generators window): size, correction, quiet zone and inversion by default."""
        self.spin_size.setValue(DEFAULTS["size_mm"])
        self._select(self.combo_ec, DEFAULTS["ec"])
        self.spin_quiet.setValue(DEFAULTS["quiet"])
        self.chk_invert.setChecked(DEFAULTS["invert"])

    # -- preview ---------------------------------------------------------------------------------------------
    def _prepare(self):
        """Interface thread: read the fields; the code is made in the preview thread.

        Returns:
            A function returning (params, `QrResult`, reading check), or None for an empty content.
        """
        params = self.params()
        if not params["text"]:
            self._show(params, None, tr("qrcode.empty"))
            return None

        def job():
            result = geometry.build_qr(**params)
            return params, result, geometry.scan_check(result, params["invert"])
        return job

    def _deliver(self, res, error):
        """Result of the preview thread.

        Args:
            res: (params, `QrResult`, reading check), or None on error.
            error: exception raised by the thread, or None.
        """
        if error is not None:
            self._show(self.params(), None, error_text(error))
            return
        params, result, scan = res
        notes = []
        if params["quiet"] < geometry.MIN_QUIET:
            notes.append(format_numbers(tr("qrcode.small_quiet"), minimum=geometry.MIN_QUIET))
        if result.module_mm < geometry.MIN_MODULE_MM:
            notes.append(format_numbers(tr("qrcode.small_modules"), module=round(result.module_mm, 2),
                                        minimum=geometry.MIN_MODULE_MM))
        if scan == "fail":
            notes.append(tr("qrcode.scan_fail"))
        elif scan == "inverted":
            notes.append(tr("qrcode.scan_inverted"))
        self.warning.setText("\n".join(notes))
        self.warning.setVisible(bool(notes))
        self._show(params, result, "")

    def _show(self, params, result, error):
        """Put a code (or an error) in the preview and the footer.

        Args:
            params: settings of the code.
            result: `QrResult`, or None.
            error: error text, "" without error.
        """
        self._error = error
        self._shown = result
        self.preview.set_code(result, params["size_mm"])
        if result is None:
            self.warning.hide()
            self.pane.size_label.setText("")
        else:
            self.pane.size_label.setText(format_numbers(
                tr("qrcode.preview_size"), n=result.modules, module=round(result.module_mm, 2),
                size=float(params["size_mm"])))
        self.page_state.update(ready=result is not None)
        self._refresh_status()

    def _refresh_status(self, busy=False):
        """Footer: the error, "Computing the preview…" or "Preview up to date".

        Args:
            busy: True while the preview is being computed.
        """
        if self._error:
            self.page_state.update(status=self._error, level="error")
        elif busy:
            self.page_state.update(status=tr("qrcode.computing"), level="busy")
        else:
            self.page_state.update(status=tr("qrcode.status_ok") if self._shown is not None else "", level="")

    def preview_busy(self) -> bool:
        """True while the preview is waiting for or running a computation.

        Returns:
            True if a computation is pending or running.
        """
        return self._worker.busy()
