"""Table of the layers (LayerManagerWidget): view of the LayersModel model, in the Configure tab. The list keeps the
essential; the pane on the right shows the other settings of the chosen layer, those of its mode only.
"""
from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QAction
from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QTableWidget, QHeaderView, QColorDialog, QComboBox, QFormLayout, QLabel,
    QCheckBox, QLineEdit, QMessageBox, QAbstractItemView, QStackedWidget, QToolButton, QVBoxLayout,
)
from laser_studio.i18n import tr
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin
from laser_studio.models.layer_modes import CONTOUR_MODES, SCAN_ANGLE_PRESETS
from laser_studio.models.layers import (
    CUT_MODE, ENGRAVE_MODE, LAYER_MODE_TR_KEYS, LAYER_MODES, KERF_WIDTH_MAX_MM, KERF_WIDTH_MIN_MM,
    LEAD_RADIUS_MAX_MM, LEAD_RADIUS_MIN_MM, TAB_COUNT_MAX, TAB_WIDTH_MAX_MM, TAB_WIDTH_MIN_MM, LaserLayer,
    LayersModel, PERF_LENGTH_MAX_MM, PERF_LENGTH_MIN_MM, PERF_MODE, RAMP_POWER_MAX_PCT,
    RAMP_POWER_MIN_PCT,
)


class _LayerTable(QTableWidget):
    """Hovering a cell does not choose its layer. When the mouse is tracked (the theme style does so for hovering),
    Qt passes each move to edit(): it gave the focus to the field of the hovered cell (mode list, power…), and
    this focus chose the layer.
    """

    def edit(self, index, trigger=None, event=None):
        if trigger is None:                                          # edit(index): opening requested by the code
            return super().edit(index)
        if event is not None and event.type() == QEvent.Type.MouseMove:
            return False
        return super().edit(index, trigger, event)


class LayerManagerWidget(QWidget):
    """List of the layers: Colour | Name | Mode | Power | Speed | Passes | Active. On the right, the `details` pane
    shows the other settings of the chosen layer (one page per layer), in words, and only those which are useful
    in its mode (DETAIL_MODES).

    View of the layers model (LayersModel): each input calls `mgr.update(...)`, and the table updates from the
    signals of the model, whatever the origin of the change (input, material, machine profile, project).
    `layers_changed` relays `mgr.changed`.
    """

    layers_changed = pyqtSignal()

    COLUMN_KEYS = ["layers.col.color", "layers.col.name", "layers.col.mode",
                   "layers.col.power", "layers.col.speed", "layers.col.passes", "layers.col.active"]

    # Settings of the side panel, in order: (editor key, label, modes where it is used; None = all).
    DETAIL_ROWS = (
        ("line_interval", "layers.detail.fill_step", (ENGRAVE_MODE,)),
        ("scan_angle", "layers.detail.scan_angle", (ENGRAVE_MODE,)),
        ("overscan", "layers.detail.overscan", (ENGRAVE_MODE,)),
        ("by_object", "layers.detail.by_object", (ENGRAVE_MODE,)),
        ("tabs", "layers.detail.tabs", (CUT_MODE,)),
        ("tab_width", "layers.detail.tab_width", (CUT_MODE,)),
        ("kerf", "layers.detail.kerf", (CUT_MODE,)),
        ("lead", "layers.detail.lead", (CUT_MODE,)),
        ("perf_dash", "layers.detail.perf_dash", (PERF_MODE,)),
        ("perf_gap", "layers.detail.perf_gap", (PERF_MODE,)),
        ("ramp", "layers.detail.ramp", CONTOUR_MODES),
        ("laser_cmd", "layers.detail.laser", None),
        ("air", "layers.detail.air", None),
    )

    def __init__(self, layer_manager: LayersModel, parent=None, focal_getter=None):
        super().__init__(parent)
        self.mgr = layer_manager
        # Optional callable (e.g. lambda: self.machine.focal)
        # returning the laser spot size (mm) set in "Paramètres
        # Machine" (machine settings) — same link logic as the "Image & Filtres" tab
        # ("Focale laser" (laser focal) mode for the dithering line interval).
        self.focal_getter = focal_getter
        # accepts_move(layer id, delta): False refuses the move (OrderGuard, set by the main window).
        self.accepts_move = None
        # Editors of each row, by layer identifier: {setting: widget}.
        self._editors = {}

        self.COLUMNS = [tr(k) for k in self.COLUMN_KEYS]

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Add / delete / move up / move down: actions, displayed by
        # the layers tab in a floating bar on the table (LayersTab).
        self.layer_actions = []
        for key, tip_key, slot in (
            ("layers.add", None, self.on_add),
            ("layers.remove", None, self.on_remove),
            ("layers.move_up", "layers.move_up_tip", lambda: self.on_move(-1)),
            ("layers.move_down", "layers.move_down_tip", lambda: self.on_move(1)),
        ):
            action = QAction(tr(key), self)
            if tip_key:
                action.setToolTip(tr(tip_key))
            action.triggered.connect(lambda _checked=False, s=slot: s())
            self.layer_actions.append(action)

        self.table = _LayerTable(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        # Each cell contains a component (setCellWidget): without a setting, the columns
        # keep Qt's default width (100 px), narrower than their content (headers
        # cut, fields overflowing into the next column). So each column takes the
        # width of its content, header included; the name takes the remaining room.
        header = self.table.horizontalHeader()
        for col in range(len(self.COLUMNS)):
            header.setSectionResizeMode(
                col, QHeaderView.ResizeMode.Stretch if col == 1 else QHeaderView.ResizeMode.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        layout.addWidget(self.table, 1)
        # Side panel of the chosen layer's settings: one page per row, in the same order.
        self.details = QStackedWidget()
        self.details.setMinimumWidth(340)
        layout.addWidget(self.details)
        self.table.currentCellChanged.connect(lambda row, *_: self._show_details(row))

        # Subscription to the model.
        for signal in (self.mgr.layers_reset, self.mgr.layer_added,
                       self.mgr.layer_removed, self.mgr.layers_reordered):
            signal.connect(self.refresh)
        self.mgr.layer_changed.connect(self._sync_row)
        self.mgr.changed.connect(self.layers_changed)

        self.refresh()

    # -- row construction ------------------------------------------------------
    def refresh(self, *_args):
        """Rebuild all rows from the model; the chosen layer stays chosen if it still exists.

        Args:
            _args: ignored arguments of the connected signals.
        """
        chosen = self.table.property(f"row_layer_{self.table.currentRow()}")   # before a possible move
        self.table.blockSignals(True)
        self.table.setRowCount(0)
        while self.details.count():
            page = self.details.widget(0)
            self.details.removeWidget(page)
            page.deleteLater()
        self._editors = {}
        for layer in self.mgr.layers:
            self._add_row(layer)
        self.table.blockSignals(False)
        ids = [layer.id for layer in self.mgr.layers]
        if ids:
            row = ids.index(chosen) if chosen in ids else 0
            self.table.setCurrentCell(row, 1)
            self._show_details(row)

    def _add_row(self, layer: LaserLayer):
        row = self.table.rowCount()
        self.table.insertRow(row)
        lid = layer.id
        editors = {}

        # Colour (swatch button)
        btn_color = QToolButton()
        btn_color.setFixedSize(28, 22)
        self._style_color_button(btn_color, layer.color)
        btn_color.clicked.connect(lambda _=False, i=lid: self._pick_color(i))
        self.table.setCellWidget(row, 0, self._centered(btn_color))
        editors["color"] = btn_color

        name_edit = QLineEdit(layer.name)
        if self.mgr.is_base_layer(layer):
            # Base layer: fixed name (see LayersModel.ensure_base_layers).
            name_edit.setReadOnly(True)
            name_edit.setToolTip(tr("layers.base_name_tip"))
        else:
            name_edit.textChanged.connect(lambda t, i=lid: self._set(i, "name", t))
        self.table.setCellWidget(row, 1, name_edit)
        editors["name"] = name_edit

        combo_mode = QComboBox()
        for mode_id in LAYER_MODES:
            combo_mode.addItem(tr(LAYER_MODE_TR_KEYS[mode_id]), mode_id)
        idx_mode = combo_mode.findData(layer.mode)
        if idx_mode >= 0:
            combo_mode.setCurrentIndex(idx_mode)
        combo_mode.currentIndexChanged.connect(
            lambda idx, i=lid, c=combo_mode: self._set(i, "mode", c.itemData(idx))
        )
        self.table.setCellWidget(row, 2, combo_mode)
        editors["mode"] = combo_mode

        spin_power = double_spin(0, 100, layer.power)
        spin_power.valueChanged.connect(lambda v, i=lid: self._set(i, "power", v))
        self.table.setCellWidget(row, 3, spin_power)
        editors["power"] = spin_power

        spin_speed = int_spin(1, 20000, layer.speed)
        spin_speed.valueChanged.connect(lambda v, i=lid: self._set(i, "speed", v))
        self.table.setCellWidget(row, 4, spin_speed)
        editors["speed"] = spin_speed

        spin_passes = int_spin(1, 50, layer.passes)
        spin_passes.valueChanged.connect(lambda v, i=lid: self._set(i, "passes", v))
        self.table.setCellWidget(row, 5, spin_passes)
        editors["passes"] = spin_passes

        fill_cell = QWidget()
        fill_layout = QHBoxLayout(fill_cell)
        fill_layout.setContentsMargins(2, 0, 2, 0)
        fill_layout.setSpacing(2)

        spin_fill = double_spin(0.02, 5.0, layer.line_interval, decimals=2, step=0.02)
        spin_fill.valueChanged.connect(lambda v, i=lid: self._set(i, "line_interval", v))
        spin_fill.valueChanged.connect(lambda _v, s=spin_fill: self._update_fill_quality(s))
        fill_layout.addWidget(spin_fill)
        editors["line_interval"] = spin_fill

        btn_focal = QToolButton()
        btn_focal.setCheckable(True)
        btn_focal.setChecked(layer.line_interval_linked)
        btn_focal.setFixedSize(30, 22)          # 🔗 / 🎯 and the theme margins: 29 px, cut at 24
        btn_focal.setEnabled(self.focal_getter is not None)
        self._style_link_button(btn_focal, layer.line_interval_linked)
        btn_focal.toggled.connect(lambda checked, i=lid: self._on_link_toggled(checked, i))
        fill_layout.addWidget(btn_focal)
        spin_fill.setEnabled(not layer.line_interval_linked)
        editors["line_interval_linked"] = btn_focal

        self._update_fill_quality(spin_fill)

        # Overscan: specific to filled engraving (greyed out for other modes), and only if the option
        # is enabled in "Configuration GRBL", which gives its mode and distance.
        chk_overscan = QCheckBox()
        chk_overscan.setChecked(layer.overscan)
        chk_overscan.setToolTip(tr("layers.overscan_tip"))
        chk_overscan.setEnabled(layer.mode == ENGRAVE_MODE)
        chk_overscan.stateChanged.connect(lambda v, i=lid: self._set(i, "overscan", bool(v)))
        editors["overscan"] = chk_overscan

        # Laser command of the layer: that of "Configuration GRBL", or M4 / M3 for this layer only.
        combo_laser = QComboBox()
        for cmd, key in (("", "layers.laser_auto"), ("M4", "layers.laser_m4"), ("M3", "layers.laser_m3")):
            combo_laser.addItem(tr(key), cmd)
        combo_laser.setCurrentIndex(max(0, combo_laser.findData(layer.laser_cmd)))
        combo_laser.setToolTip(tr("layers.laser_tip"))
        combo_laser.currentIndexChanged.connect(
            lambda idx, i=lid, c=combo_laser: self._set(i, "laser_cmd", c.itemData(idx))
        )
        editors["laser_cmd"] = combo_laser

        # Holding tabs: specific to cutting (greyed out for other modes); the width only matters if
        # the layer has at least one tab.
        chk_tabs = QCheckBox()
        chk_tabs.setChecked(layer.tabs)
        chk_tabs.setToolTip(tr("layers.tabs_tip"))
        chk_tabs.setEnabled(layer.mode == CUT_MODE)
        chk_tabs.stateChanged.connect(lambda v, i=lid: self._set(i, "tabs", bool(v)))
        spin_tabs = int_spin(1, TAB_COUNT_MAX, max(1, layer.tab_count))
        spin_tabs.setToolTip(tr("layers.tab_count_tip"))
        spin_tabs.setEnabled(layer.mode == CUT_MODE and layer.tabs)
        spin_tabs.valueChanged.connect(lambda v, i=lid: self._set(i, "tab_count", v))
        editors["tabs"] = chk_tabs
        editors["tab_count"] = spin_tabs

        spin_tab_width = double_spin(TAB_WIDTH_MIN_MM, TAB_WIDTH_MAX_MM, layer.tab_width, decimals=1, step=0.1)
        spin_tab_width.setToolTip(tr("layers.tab_width_tip"))
        spin_tab_width.setEnabled(layer.mode == CUT_MODE and layer.tabs)
        spin_tab_width.valueChanged.connect(lambda v, i=lid: self._set(i, "tab_width", v))
        editors["tab_width"] = spin_tab_width

        # Kerf compensation: checkbox + kerf width, specific to cutting.
        chk_kerf = QCheckBox()
        chk_kerf.setChecked(layer.kerf)
        chk_kerf.setToolTip(tr("layers.kerf_tip"))
        chk_kerf.setEnabled(layer.mode == CUT_MODE)
        chk_kerf.stateChanged.connect(lambda v, i=lid: self._set(i, "kerf", bool(v)))
        spin_kerf = double_spin(KERF_WIDTH_MIN_MM, KERF_WIDTH_MAX_MM, layer.kerf_width, decimals=2, step=0.01)
        spin_kerf.setToolTip(tr("layers.kerf_tip"))
        spin_kerf.setEnabled(layer.mode == CUT_MODE and layer.kerf)
        spin_kerf.valueChanged.connect(lambda v, i=lid: self._set(i, "kerf_width", v))
        editors["kerf"] = chk_kerf
        editors["kerf_width"] = spin_kerf

        # Lead-in and lead-out arcs: checkbox + radius, specific to cutting.
        chk_lead = QCheckBox()
        chk_lead.setChecked(layer.lead)
        chk_lead.setToolTip(tr("layers.lead_tip"))
        chk_lead.setEnabled(layer.mode == CUT_MODE)
        chk_lead.stateChanged.connect(lambda v, i=lid: self._set(i, "lead", bool(v)))
        spin_lead = double_spin(LEAD_RADIUS_MIN_MM, LEAD_RADIUS_MAX_MM, layer.lead_radius, decimals=1, step=0.1)
        spin_lead.setToolTip(tr("layers.lead_tip"))
        spin_lead.setEnabled(layer.mode == CUT_MODE and layer.lead)
        spin_lead.valueChanged.connect(lambda v, i=lid: self._set(i, "lead_radius", v))
        editors["lead"] = chk_lead
        editors["lead_radius"] = spin_lead

        # Perforation ("Perforation" mode only): length of a dash | length of a gap, in mm.
        for field, editor_key in (("perf_dash", "perf_dash"), ("perf_gap", "perf_gap")):
            spin_perf = double_spin(PERF_LENGTH_MIN_MM, PERF_LENGTH_MAX_MM, getattr(layer, field), decimals=1, step=0.1)
            spin_perf.setToolTip(tr("layers.perf_tip"))
            spin_perf.setEnabled(layer.mode == PERF_MODE)
            spin_perf.valueChanged.connect(lambda v, i=lid, f=field: self._set(i, f, v))
            editors[editor_key] = spin_perf

        # Power ramp: checkbox + power of the last pass (%), for the outline modes.
        chk_ramp = QCheckBox()
        chk_ramp.setChecked(layer.ramp)
        chk_ramp.setToolTip(tr("layers.ramp_tip"))
        chk_ramp.setEnabled(layer.mode in CONTOUR_MODES)
        chk_ramp.stateChanged.connect(lambda v, i=lid: self._set(i, "ramp", bool(v)))
        spin_ramp = double_spin(RAMP_POWER_MIN_PCT, RAMP_POWER_MAX_PCT, layer.ramp_power, decimals=0, step=5.0)
        spin_ramp.setToolTip(tr("layers.ramp_tip"))
        spin_ramp.setEnabled(layer.mode in CONTOUR_MODES and layer.ramp)
        spin_ramp.valueChanged.connect(lambda v, i=lid: self._set(i, "ramp_power", v))
        editors["ramp"] = chk_ramp
        editors["ramp_power"] = spin_ramp

        # Scan direction (filled engraving): predefined angles, or any angle typed in the field.
        combo_scan = QComboBox()
        combo_scan.setEditable(True)
        combo_scan.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        combo_scan.setMinimumWidth(78)
        for preset in SCAN_ANGLE_PRESETS:
            combo_scan.addItem(self._scan_angle_text(preset), preset)
        combo_scan.setEditText(self._scan_angle_text(layer.scan_angle))
        combo_scan.setToolTip(tr("layers.scan_angle_tip"))
        combo_scan.setEnabled(layer.mode == ENGRAVE_MODE)
        combo_scan.activated.connect(lambda _i, i=lid, c=combo_scan: self._commit_scan_angle(i, c))
        combo_scan.lineEdit().editingFinished.connect(lambda i=lid, c=combo_scan: self._commit_scan_angle(i, c))
        editors["scan_angle"] = combo_scan

        # Air assist: blowing during this layer (M8 / M9), whatever the mode.
        chk_air = QCheckBox()
        chk_air.setChecked(layer.air)
        chk_air.setToolTip(tr("layers.air_tip"))
        chk_air.stateChanged.connect(lambda v, i=lid: self._set(i, "air", bool(v)))
        editors["air"] = chk_air

        # Object by object engraving (filled engraving only).
        chk_by_object = QCheckBox()
        chk_by_object.setChecked(layer.by_object)
        chk_by_object.setToolTip(tr("layers.by_object_tip"))
        chk_by_object.stateChanged.connect(lambda v, i=lid: self._set(i, "by_object", bool(v)))
        editors["by_object"] = chk_by_object

        chk_enabled = QCheckBox()

        chk_enabled.setChecked(layer.enabled)
        chk_enabled.stateChanged.connect(lambda v, i=lid: self._set(i, "enabled", bool(v)))
        self.table.setCellWidget(row, 6, self._centered(chk_enabled))
        editors["enabled"] = chk_enabled

        # Side panel: a lone field, or the cell that groups it with its checkbox (tabs, kerf, arc, ramp, step).
        # Switch + value (tabs, kerf, arc, ramp): the switch carries the label, on the left, so that
        # all the values of the side panel line up in the same column.
        switched = {"tabs": "tab_count", "kerf": "kerf_width", "lead": "lead_radius", "ramp": "ramp_power"}
        page = QWidget()
        # Settings at the top, empty space below: without the stretch, the multi-line title and the spacing between
        # rows took all the free height (title in the middle, settings pushed to the bottom).
        column = QVBoxLayout(page)
        form = QFormLayout()
        column.addLayout(form)
        column.addStretch(1)
        title = QLabel()
        title.setStyleSheet("font-weight: bold;")
        title.setWordWrap(True)
        form.addRow(title)
        editors["title"] = title
        for key, label_key, _modes in self.DETAIL_ROWS:
            if key in switched:
                editors[key].setText(tr(label_key))
                form.addRow(editors[key], editors[switched[key]])
            else:
                form.addRow(tr(label_key), fill_cell if key == "line_interval" else editors[key])
        fill_layout.setStretch(0, 1)
        editors["form"] = form
        self.details.addWidget(page)
        self._editors[lid] = editors
        self._update_details(lid)
        # A click in a field of the row chooses the layer (the side panel follows): the fields take the click.
        for key in ("color", "name", "mode", "power", "speed", "passes", "enabled"):
            editors[key].installEventFilter(self)
            editors[key].setProperty("layer_id", lid)
        self.table.setRowHeight(row, 30)
        self.table.setProperty(f"row_layer_{row}", lid)

    def eventFilter(self, obj, event):
        """Choose the layer only on a user gesture: click or keyboard focus.

        Args:
            obj: field that receives the event, with its "layer_id" property.
            event: Qt event.

        Returns:
            The result of the parent filter.
        """
        # Click, or keyboard Tab: focus given back by Qt without a gesture (window reactivated by coming back with
        # the mouse, field next to a vanished field, menu closed) changed the chosen layer on mere hover. The click in a
        # number field reaches its inner input field: it counts through the focus reason.
        chosen = event.type() == QEvent.Type.FocusIn and event.reason() in (
            Qt.FocusReason.MouseFocusReason, Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
            Qt.FocusReason.ShortcutFocusReason)
        if chosen or event.type() == QEvent.Type.MouseButtonPress:
            ids = [layer.id for layer in self.mgr.layers]
            lid = obj.property("layer_id")
            if lid in ids and self.table.currentRow() != ids.index(lid):
                self.table.setCurrentCell(ids.index(lid), 1)
        return super().eventFilter(obj, event)

    def _show_details(self, row):
        if 0 <= row < self.details.count():
            self.details.setCurrentIndex(row)

    def _update_details(self, layer_id):
        """Title of the pane, and only the settings which are useful in the mode of the layer."""
        editors, layer = self._editors.get(layer_id), self.mgr.get(layer_id)
        if editors is None or layer is None:
            return
        editors["title"].setText(tr("layers.detail.title").format(name=layer.name))
        for row, (_key, _label, modes) in enumerate(self.DETAIL_ROWS, start=1):
            editors["form"].setRowVisible(row, modes is None or layer.mode in modes)

    @staticmethod
    def _centered(widget):
        """Cell which centres `widget` (colour swatch, "Active" box)."""
        cell = QWidget()
        layout = QHBoxLayout(cell)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignCenter)
        return cell

    @staticmethod
    def _style_color_button(button, color):
        button.setStyleSheet(f"background-color:{color}; border:1px solid #222;")

    # -- model -> view -----------------------------------------------------------
    def _sync_row(self, layer_id, changes):
        """A layer has changed in the model: update its row, without emitting input again (signals blocked) and
        without touching a field which already shows the right value (an input in progress is not disturbed).

        Args:
            layer_id: identifier of the changed layer.
            changes: names of the changed attributes.
        """
        editors = self._editors.get(layer_id)
        layer = self.mgr.get(layer_id)
        if editors is None or layer is None:
            return
        for key in changes:
            widget = editors.get(key)
            if widget is None:
                continue
            value = getattr(layer, key)
            widget.blockSignals(True)
            try:
                if key == "color":
                    self._style_color_button(widget, value)
                elif key == "name":
                    if widget.text() != value:
                        widget.setText(value)
                elif key == "scan_angle":
                    text = self._scan_angle_text(value)
                    if widget.currentText() != text:
                        widget.setEditText(text)
                elif key in ("mode", "laser_cmd"):
                    idx = widget.findData(value)
                    if idx >= 0 and idx != widget.currentIndex():
                        widget.setCurrentIndex(idx)
                elif key in ("line_interval_linked", "enabled", "overscan", "tabs", "kerf", "lead", "ramp", "air",
                             "by_object"):
                    if widget.isChecked() != value:
                        widget.setChecked(value)
                elif widget.value() != value:
                    widget.setValue(value)
            finally:
                widget.blockSignals(False)
            if key == "mode" and "overscan" in editors:
                editors["overscan"].setEnabled(value == ENGRAVE_MODE)
            if key == "mode" and "scan_angle" in editors:
                editors["scan_angle"].setEnabled(value == ENGRAVE_MODE)
            if key == "mode" and "by_object" in editors:
                editors["by_object"].setEnabled(value == ENGRAVE_MODE)
            if key in ("mode", "tabs") and "tabs" in editors:
                is_cut = layer.mode == CUT_MODE
                editors["tabs"].setEnabled(is_cut)
                editors["tab_count"].setEnabled(is_cut and layer.tabs)
                editors["tab_width"].setEnabled(is_cut and layer.tabs)
            if key in ("mode", "kerf") and "kerf" in editors:
                is_cut = layer.mode == CUT_MODE
                editors["kerf"].setEnabled(is_cut)
                editors["kerf_width"].setEnabled(is_cut and layer.kerf)
            if key in ("mode", "lead") and "lead" in editors:
                is_cut = layer.mode == CUT_MODE
                editors["lead"].setEnabled(is_cut)
                editors["lead_radius"].setEnabled(is_cut and layer.lead)
            if key == "mode" and "perf_dash" in editors:
                editors["perf_dash"].setEnabled(layer.mode == PERF_MODE)
                editors["perf_gap"].setEnabled(layer.mode == PERF_MODE)
            if key in ("mode", "ramp") and "ramp" in editors:
                in_contour = layer.mode in CONTOUR_MODES
                editors["ramp"].setEnabled(in_contour)
                editors["ramp_power"].setEnabled(in_contour and layer.ramp)
            if key == "line_interval_linked":
                self._style_link_button(widget, value)
                editors["line_interval"].setEnabled(not value)
            if key == "line_interval":
                self._update_fill_quality(editors["line_interval"])
        if "mode" in changes or "name" in changes:
            self._update_details(layer_id)

    # -- view -> model -----------------------------------------------------------
    def _set(self, layer_id, attr, value):
        self.mgr.update(layer_id, **{attr: value})

    @staticmethod
    def _scan_angle_text(angle):
        """Scan angle as displayed: "45°", "22.5°"."""
        return f"{float(angle):g}°"

    def _commit_scan_angle(self, layer_id, combo):
        """Validate the angle chosen in the list or typed: number in degrees (comma or point, "°" optional), brought
        back into [0, 180[ by the model. An unusable input gives back the angle of the layer.

        Args:
            layer_id: identifier of the layer.
            combo: editable list holding the typed angle.
        """
        text = combo.currentText().strip().replace("°", "").replace(",", ".").strip()
        try:
            self.mgr.update(layer_id, scan_angle=float(text))
        except ValueError:
            pass
        layer = self.mgr.get(layer_id)
        if layer is not None:
            combo.setEditText(self._scan_angle_text(layer.scan_angle))

    def _pick_color(self, layer_id):
        layer = self.mgr.get(layer_id)
        if layer is None:
            return
        color = QColorDialog.getColor(QColor(layer.color), self, tr("layers.color_dialog_title"))
        if color.isValid():
            self.mgr.update(layer_id, color=color.name())

    def _focal_interval(self, spin_fill=None):
        """Size of the laser dot (mm), brought back within the bounds of the fill interval field; None if it is not
        known.

        Args:
            spin_fill: fill interval field whose bounds apply, or None.

        Returns:
            The laser dot size in mm, or None if unknown.
        """
        if self.focal_getter is None:
            return None
        focal = self.focal_getter()
        if not focal or focal <= 0:
            return None
        if spin_fill is None:
            return focal
        return max(spin_fill.minimum(), min(spin_fill.maximum(), focal))

    def _style_link_button(self, button, linked):
        if linked:
            button.setText("🔗")
            button.setToolTip(tr("layers.link_tip_linked"))
            button.setStyleSheet("background-color:#2f6f4f;")
        else:
            button.setText("🎯")
            button.setToolTip(tr("layers.link_tip_unlinked"))
            button.setStyleSheet("")

    def _on_link_toggled(self, checked, layer_id):
        fields = {"line_interval_linked": checked}
        if checked:
            spin_fill = self._editors.get(layer_id, {}).get("line_interval")
            interval = self._focal_interval(spin_fill)
            if interval is not None:
                fields["line_interval"] = interval
        self.mgr.update(layer_id, **fields)

    def _update_fill_quality(self, spin_fill):
        """Colour the border of the field according to how well the chosen interval suits the size of the laser dot:
        same thresholds as the quality dot of the Image & Filters tab (interval/focal ratio).

        Args:
            spin_fill: fill interval field to colour.
        """
        focal = self._focal_interval()
        if focal is None:
            spin_fill.setStyleSheet("")
            return
        ratio = spin_fill.value() / focal
        if ratio < 0.6:
            color = "#e05656"      # too fine
        elif ratio < 0.9:
            color = "#e0a656"      # fine
        elif ratio <= 2.25:
            color = "#56c271"      # correct / recommended
        else:
            color = "#999999"      # coarse but correct
        spin_fill.setStyleSheet(f"border: 1px solid {color};")

    def refresh_focal_quality(self):
        """To call when the size of the dot changes in Machine Settings. The "linked" layers have their fill
        interval recomputed automatically; the others only have their quality dot refreshed.
        """
        for layer_id, editors in list(self._editors.items()):
            layer = self.mgr.get(layer_id)
            spin_fill = editors["line_interval"]
            interval = self._focal_interval(spin_fill)
            if layer is not None and layer.line_interval_linked and interval is not None:
                self.mgr.update(layer_id, line_interval=interval)
            self._update_fill_quality(spin_fill)

    def link_all_to_focal(self):
        """Link all layers to the size of the dot at once AND apply the value of the focal to each at once: called
        automatically at startup and on validation of the Machine Settings, to avoid having to tick the 🔗 on each
        layer one by one.

        The contour layers (Cut, Mark) are not linked: they keep their own interval (for instance 0.06 mm for the
        Mark layer).
        """
        if self.focal_getter is None:
            return
        focal = self._focal_interval()
        for layer in list(self.mgr.layers):
            if layer.mode in CONTOUR_MODES:
                self.mgr.update(layer.id, line_interval_linked=False)
                continue
            fields = {"line_interval_linked": True}
            if focal is not None:
                fields["line_interval"] = focal
            self.mgr.update(layer.id, **fields)

    def on_add(self):
        """Add a layer and select it."""
        linked = self.focal_getter is not None
        default_interval = self.focal_getter() if linked else None
        self.mgr.add_layer(line_interval=default_interval, line_interval_linked=linked)
        self.table.setCurrentCell(self.table.rowCount() - 1, 1)          # the new layer, ready to be set

    def on_remove(self):
        """Remove the selected layer, after confirmation if it is used."""
        row = self.table.currentRow()
        if row < 0 or row >= len(self.mgr.layers):
            return
        layer = self.mgr.layers[row]
        if self.mgr.is_base_layer(layer):
            QMessageBox.information(self, tr("layers.base_title"), tr("layers.base_cannot_delete")
                                    .format(name=layer.name))
            return
        self.mgr.remove_layer(layer.id)

    def on_move(self, delta):
        """Move the selected layer up (-1) or down (+1), then keep the moved row selected to be able to chain
        clicks.

        Args:
            delta: -1 to move the layer up, +1 down.
        """
        row = self.table.currentRow()
        if row < 0 or row >= len(self.mgr.layers):
            return
        layer_id = self.mgr.layers[row].id
        if self.accepts_move is not None and not self.accepts_move(layer_id, delta):
            return
        new_row = self.mgr.move_layer(layer_id, delta)
        if new_row is None:
            return
        self.table.setCurrentCell(new_row, 1)
        self.table.selectRow(new_row)

    def current_layer_id(self):
        """Identifier of the selected layer, else of the first one, else None.

        Returns:
            The identifier of the selected or first layer, or None without layer.
        """
        row = self.table.currentRow()
        if 0 <= row < len(self.mgr.layers):
            return self.mgr.layers[row].id
        return self.mgr.layers[0].id if self.mgr.layers else None
