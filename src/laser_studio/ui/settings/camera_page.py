""""Camera" page of the Settings window: choice of the device, state of the profile (lens / alignment), preparation
of the sheets to print, assistants of lens calibration and of alignment on the bed, image of the camera in the
vector editor.

    page = CameraPage(lambda: window_controller.camera_controller())

Built at the first display: the list of devices queries the webcams, which the startup of Laser Studio must not
do.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QDoubleSpinBox,
    QGridLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from laser_studio.camera.workspace_alignment import generate_apriltag_targets
from laser_studio.ui.dialogs.camera import preparation

from laser_studio.controllers.camera import CameraController
from laser_studio.i18n import tr
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin


class CameraPage(QWidget):
    """`make_controller()`: the CameraController (created at the first request)."""

    HELP_PAGE = "aide/camera/"

    def __init__(self, make_controller, parent=None):
        super().__init__(parent)
        self._make_controller = make_controller
        self._ctrl: CameraController | None = None

    def showEvent(self, event):
        """Build the page and list the devices at the first display.

        Args:
            event: Qt show event.
        """
        if self._ctrl is None:
            self._ctrl = controller = self._make_controller()
            self._build_ui()
            self._reload_devices()
            self._refresh_status()
            controller.profile_changed.connect(self._refresh_status)
            controller.status_changed.connect(self._on_status)
        super().showEvent(event)

    def _build_ui(self):
        root = QVBoxLayout(self)

        # --- Appareil ---
        device_box = QGroupBox(tr("camera.group.device"))
        form = QFormLayout(device_box)
        self.combo_device = QComboBox()
        self.combo_device.currentIndexChanged.connect(self._on_device_chosen)
        form.addRow(tr("camera.label.device"), self.combo_device)
        btn_refresh = QPushButton(tr("camera.btn.refresh_devices"))
        btn_refresh.clicked.connect(self._reload_devices)
        form.addRow("", btn_refresh)
        root.addWidget(device_box)

        # --- État ---
        status_box = QGroupBox(tr("camera.group.status"))
        status_layout = QVBoxLayout(status_box)
        self.lbl_status = QLabel()
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        status_layout.addWidget(self.lbl_status)
        self.lbl_message = QLabel()
        self.lbl_message.setWordWrap(True)
        self.lbl_message.setStyleSheet("color: gray;")
        status_layout.addWidget(self.lbl_message)
        root.addWidget(status_box)

        root.addWidget(self._build_preparation_box())

        # --- Actions ---
        actions = QHBoxLayout()
        self.btn_lens = QPushButton(tr("camera.btn.calibrate_lens"))
        self.btn_lens.clicked.connect(self._on_calibrate_lens)
        self.btn_align = QPushButton(tr("camera.btn.align_workspace"))
        self.btn_align.clicked.connect(self._on_align_workspace)
        self.btn_overlay = QPushButton(tr("camera.btn.refresh_overlay"))
        self.btn_overlay.clicked.connect(self._on_refresh_overlay)
        actions.addWidget(self.btn_lens)
        actions.addWidget(self.btn_align)
        actions.addWidget(self.btn_overlay)
        root.addLayout(actions)

        # Image de la caméra dans l'éditeur vectoriel : opacité et retrait.
        from PyQt6.QtWidgets import QSlider
        thickness_row = QHBoxLayout()
        thickness_row.addWidget(QLabel(tr("camera.overlay_thickness")))
        self.spin_thickness = QDoubleSpinBox()
        self.spin_thickness.setRange(0.0, 200.0)
        self.spin_thickness.setDecimals(1)
        self.spin_thickness.setSuffix(" mm")
        self.spin_thickness.setToolTip(tr("camera.overlay_thickness_tip"))
        self.spin_thickness.setValue(self._ctrl.overlay_thickness_mm)
        self.spin_thickness.valueChanged.connect(self._ctrl.set_overlay_thickness_mm)
        thickness_row.addWidget(self.spin_thickness)
        thickness_row.addStretch(1)
        root.addLayout(thickness_row)
        view_row = QHBoxLayout()
        view_row.addWidget(QLabel(tr("camera.overlay_opacity")))
        self.slider_opacity = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacity.setRange(5, 100)
        self.slider_opacity.setValue(70)
        self.slider_opacity.valueChanged.connect(lambda v: self._ctrl.set_overlay_opacity(v / 100.0))
        view_row.addWidget(self.slider_opacity, stretch=1)
        self.btn_clear_overlay = QPushButton(tr("camera.btn.clear_overlay"))
        self.btn_clear_overlay.clicked.connect(self._ctrl.clear_overlay)
        view_row.addWidget(self.btn_clear_overlay)
        root.addLayout(view_row)
        root.addStretch(1)

    # ------------------------------------------------------------------
    # Préparation : feuilles à imprimer et gabarit, avant la calibration

    def _build_preparation_box(self) -> QGroupBox:
        box = QGroupBox(tr("camera.group.prepare"))
        lay = QVBoxLayout(box)
        hint = QLabel(tr("camera.prepare.hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: gray;")
        lay.addWidget(hint)

        # Réglages du motif d'alignement : repris par l'assistant « Aligner sur le plateau ».
        saved = getattr(self._ctrl, "align_tag_params", None) or {}
        grid = QGridLayout()
        self.spin_margin = double_spin(2.0, 80.0, saved.get("margin", 20.0), suffix=" mm")
        self.spin_tag = double_spin(15.0, 120.0, saved.get("tag", 40.0), suffix=" mm")
        self.spin_cols = int_spin(2, 5, saved.get("cols", 2))
        self.spin_rows = int_spin(2, 5, saved.get("rows", 2))
        # 0 = tags imprimés à plat sur le plateau ; sinon épaisseur de la matière sur laquelle ils sont gravés.
        self.spin_tag_height = double_spin(0.0, 100.0, saved.get("tag_height", 0.0), decimals=1, suffix=" mm")
        self.spin_tag_height.setToolTip(tr("camera.align_wizard.tag_height_tip"))
        for row, (label, spin) in enumerate((
            (tr("camera.align_wizard.margin"), self.spin_margin),
            (tr("camera.align_wizard.tag_size"), self.spin_tag),
            (tr("camera.align_wizard.cols"), self.spin_cols),
            (tr("camera.align_wizard.rows"), self.spin_rows),
            (tr("camera.align_wizard.tag_height"), self.spin_tag_height),
        )):
            grid.addWidget(QLabel(label), row // 2, (row % 2) * 2)
            grid.addWidget(spin, row // 2, (row % 2) * 2 + 1)
            spin.valueChanged.connect(self._update_tag_summary)
        lay.addLayout(grid)

        self._lbl_tags = QLabel()
        self._lbl_tags.setWordWrap(True)
        lay.addWidget(self._lbl_tags)

        # Damier (calibration optique) puis AprilTags : imprimer ou enregistrer en PDF.
        for text, action in (
            (tr("camera.prepare.board"), preparation.print_board),
            (tr("camera.prepare.tags"), lambda parent, pdf=False: preparation.print_tags(
                parent, self._current_targets(), pdf=pdf)),
        ):
            row = QHBoxLayout()
            row.addWidget(QLabel(text), stretch=1)
            btn_print = QPushButton(tr("camera.prepare.print"))
            btn_print.clicked.connect(lambda _=False, a=action: self._run_prepare(a, False))
            btn_pdf = QPushButton(tr("camera.prepare.pdf"))
            btn_pdf.clicked.connect(lambda _=False, a=action: self._run_prepare(a, True))
            row.addWidget(btn_print)
            row.addWidget(btn_pdf)
            lay.addLayout(row)

        self.btn_template = QPushButton(tr("camera.prepare.template"))
        self.btn_template.clicked.connect(self._on_add_template)
        lay.addWidget(self.btn_template)
        self._update_tag_summary()
        return box

    def _current_targets(self):
        """Positions of the tags according to the displayed settings; [] if the grid does not fit on the bed."""
        try:
            bed_w, bed_h = self._ctrl._bed_size()
            return generate_apriltag_targets(
                bed_w, bed_h,
                margin_mm=self.spin_margin.value(),
                tag_size_mm=self.spin_tag.value(),
                grid=(self.spin_cols.value(), self.spin_rows.value()),
            )
        except ValueError:
            return []

    def _update_tag_summary(self, *_args):
        try:
            bed_w, bed_h = self._ctrl._bed_size()
            targets = generate_apriltag_targets(
                bed_w, bed_h,
                margin_mm=self.spin_margin.value(),
                tag_size_mm=self.spin_tag.value(),
                grid=(self.spin_cols.value(), self.spin_rows.value()),
            )
            text = tr("camera.align_wizard.targets_ok").format(n=len(targets), bed=f"{bed_w:.0f}×{bed_h:.0f}")
        except ValueError as error:
            text = str(error)
        self._lbl_tags.setText(text)
        # Mémorisés : l'assistant d'alignement s'ouvre avec les mêmes positions que celles préparées ici.
        self._ctrl.align_tag_params = {
            "margin": self.spin_margin.value(), "tag": self.spin_tag.value(),
            "cols": self.spin_cols.value(), "rows": self.spin_rows.value(),
            "tag_height": self.spin_tag_height.value(),
        }

    def _run_prepare(self, action, pdf):
        if action is not preparation.print_board and not self._current_targets():
            QMessageBox.warning(self, tr("camera.dialog_title"), self._lbl_tags.text())
            return
        action(self, pdf=pdf)

    def _on_add_template(self):
        self._ctrl.add_targets_to_editor(self._current_targets(), template=True)

    # ------------------------------------------------------------------

    def _reload_devices(self):
        self.combo_device.blockSignals(True)
        self.combo_device.clear()
        devices = self._ctrl.list_devices()
        active_id = self._ctrl.profile.device_id if self._ctrl.profile else None
        select = 0
        for i, dev in enumerate(devices):
            label = f"{dev.name}  ({dev.width}×{dev.height})" if dev.width else dev.name
            self.combo_device.addItem(label, dev)
            if active_id is not None and str(dev.index) == str(active_id):
                select = i
        if not devices:
            self.combo_device.addItem(tr("camera.no_device"), None)
        self.combo_device.setCurrentIndex(select)
        self.combo_device.blockSignals(False)
        if devices:
            self._on_device_chosen(select)

    def _on_device_chosen(self, index: int):
        dev = self.combo_device.itemData(index)
        if dev is None:
            return
        self._ctrl.set_active_device(str(dev.index), dev.name)
        self._refresh_status()

    def _refresh_status(self):
        self.lbl_status.setText(self._ctrl.status_summary())
        ready = self._ctrl.profile is not None and self._ctrl.profile.is_ready
        self.btn_overlay.setEnabled(ready)

    def _on_status(self, message: str):
        self.lbl_message.setText(message)

    def _on_calibrate_lens(self):
        if self._ctrl.profile is None:
            QMessageBox.warning(self, tr("camera.dialog_title"), tr("camera.err.no_device"))
            return
        from laser_studio.ui.dialogs.camera.lens_wizard import LensCalibrationWizard
        if LensCalibrationWizard(self._ctrl, self).exec():
            self._refresh_status()

    def _on_align_workspace(self):
        if self._ctrl.profile is None:
            QMessageBox.warning(self, tr("camera.dialog_title"), tr("camera.err.no_device"))
            return
        if self._ctrl.profile.lens is None:
            QMessageBox.warning(self, tr("camera.dialog_title"), tr("camera.err.need_lens_first"))
            return
        from laser_studio.ui.dialogs.camera.align_wizard import WorkspaceAlignmentWizard
        if WorkspaceAlignmentWizard(self._ctrl, self).exec():
            self._refresh_status()

    def _on_refresh_overlay(self):
        self._ctrl.refresh_overlay()
