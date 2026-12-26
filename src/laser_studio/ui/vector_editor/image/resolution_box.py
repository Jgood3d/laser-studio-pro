"""Resolution of the engraving of an image: in lines/mm, in DPI, or fitted on the focal of the laser."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QLabel,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from laser_studio.i18n import tr
from laser_studio.image.resolution import (
    WARN_BELOW_RATIO, clamp, dpi_to_lmm, focal_to_lmm, lmm_to_dpi, resolution_quality,
)
from laser_studio.ui.widgets import AutoHideLabel
from laser_studio.ui.widgets.spin_boxes import double_spin

# Modes de saisie, dans l'ordre de la liste (et des pages de `stack`).
RESOLUTION_LMM, RESOLUTION_DPI, RESOLUTION_FOCAL = 0, 1, 2


class ResolutionBox(QWidget):
    """Input mode, then the page of the mode (lines/mm, DPI or focal), and the notice about the spacing between
    lines (`quality_label`, hidden if empty).

    The fields stay consistent with each other: typed DPI give the lines/mm, typed lines/mm give the DPI, and in
    focal mode the lines/mm follow the spot size (set_focal, apply_focal). Each change of the real resolution
    emits resolution_changed:

        box = ResolutionBox()
        box.set_focal(machine.focal)
        box.resolution_changed.connect(image.schedule_processing)

    `lines_per_mm_spin` is authoritative: it is the resolution used by dithering, whatever the mode. Starts
    fitted on the focal.
    """

    # Résolution réellement utilisée (lignes/mm), quel que soit le mode de saisie.
    resolution_changed = pyqtSignal(float)
    configure_focal_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._focal = None  # taille du spot laser (mm), voir set_focal
        self.lines_per_mm_spin = double_spin(1.0, 50.0, 10.0)
        self.lines_per_mm_spin.valueChanged.connect(self._on_lines_per_mm_typed)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(
            [tr("img.mode_lmm"), "DPI", tr("img.mode_focal")]
        )

        self.dpi_spin = double_spin(10.0, 2000.0, 254.0)
        self.dpi_spin.setDecimals(0)
        self.dpi_spin.setSuffix(" DPI")
        self.dpi_spin.valueChanged.connect(self._on_dpi_typed)

        self.focal_info_label = QLabel()
        self.focal_info_label.setStyleSheet("color: #888888;")
        configure_button = QPushButton(tr("img.configure_focal"))
        configure_button.clicked.connect(self.configure_focal_requested)

        self.stack = QStackedWidget()
        # Hauteur de son contenu, sans s'étirer : sinon la place libre de
        # l'onglet allait dans la pile et écartait la liste « Résolution »
        # et le champ DPI.
        self.stack.setSizePolicy(
            QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum
        )
        self.stack.addWidget(self._page(self.lines_per_mm_spin))
        self.stack.addWidget(self._page(self.dpi_spin))
        self.stack.addWidget(
            self._page(self.focal_info_label, configure_button)
        )

        self.quality_label = AutoHideLabel()
        self.quality_label.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.mode_combo)
        layout.addWidget(self.stack)
        layout.addWidget(self.quality_label)

        self.mode_combo.setCurrentIndex(RESOLUTION_FOCAL)
        self.stack.setCurrentIndex(RESOLUTION_FOCAL)
        # Branché après le choix du mode de départ : refresh() fait le premier calcul.
        self.mode_combo.currentIndexChanged.connect(self.apply_mode)

    # -- résolution

    def lines_per_mm(self):
        """Current resolution, in lines/mm.

        Returns:
            The current resolution in lines/mm.
        """
        return self.lines_per_mm_spin.value()

    def set_lines_per_mm(self, lmm):
        """Lines/mm entered (project opened): DPI and notice follow, as for a typed value.

        Args:
            lmm: resolution in lines/mm.
        """
        self.lines_per_mm_spin.setValue(lmm)

    def saved_state(self):
        """(mode, DPI, lines/mm) to remember for the next startup (see restore_state).

        Returns:
            The tuple (mode index, DPI, lines/mm).
        """
        return self.mode_combo.currentIndex(), self.dpi_spin.value(), self.lines_per_mm()

    def restore_state(self, mode, dpi, lmm):
        """Settings remembered by saved_state (None: value kept; unreadable value: ignored). The fields are filled
        without signal, then refresh() recomputes everything according to the mode.

        Args:
            mode: index of the input mode, None to keep it.
            dpi: resolution in DPI, None to keep it.
            lmm: resolution in lines/mm, None to keep it.
        """
        for value, spin in ((lmm, self.lines_per_mm_spin), (dpi, self.dpi_spin)):
            if value is not None:
                try:
                    spin.blockSignals(True)
                    spin.setValue(float(value))
                except (TypeError, ValueError):
                    pass
                finally:
                    spin.blockSignals(False)
        if mode is not None:
            try:
                self.mode_combo.setCurrentIndex(int(mode))
            except (TypeError, ValueError):
                pass
        self.refresh()

    def set_focal(self, focal):
        """Size of the laser spot (mm): used by the focal mode and the notice about the spacing between lines.
        Recomputes nothing (see apply_focal).

        Args:
            focal: size of the laser spot in mm.
        """
        self._focal = focal

    def refresh(self):
        """Recompute everything according to the displayed mode (startup, restored settings)."""
        self.apply_mode(self.mode_combo.currentIndex())

    def apply_mode(self, index):
        """Input mode chosen: its page is shown, and the lines/mm are recomputed according to it (displayed DPI,
        focal); in lines/mm mode, the typed value is authoritative.

        Args:
            index: input mode, `RESOLUTION_DPI`, `RESOLUTION_FOCAL` or the lines/mm mode.
        """
        self.stack.setCurrentIndex(index)
        if index == RESOLUTION_DPI:
            self._on_dpi_typed(self.dpi_spin.value())
        elif index == RESOLUTION_FOCAL:
            self.apply_focal()
        else:
            self._sync_dpi(self.lines_per_mm())
            self._resolution_updated()

    def apply_focal(self):
        """Lines/mm fitted on the spot size (lines/mm = 1 / focal), equivalent DPI, and reminder of the focal on the
        page of the focal mode. The focal is a characteristic of the laser: it applies whatever the displayed
        mode.
        """
        focal = self._focal if self._focal and self._focal > 0 else 0.1
        lmm = self._set_lines_per_mm(focal_to_lmm(focal))
        self._sync_dpi(lmm)
        self.focal_info_label.setText(
            tr("image.focal_info").format(focal=focal, lmm=lmm, dpi=lmm_to_dpi(lmm)))
        self._resolution_updated()

    def _on_dpi_typed(self, dpi):
        """Typed DPI: corresponding lines/mm (see image.resolution)."""
        self._set_lines_per_mm(dpi_to_lmm(dpi))
        self._resolution_updated()

    def _on_lines_per_mm_typed(self, lmm):
        self._sync_dpi(lmm)
        self._resolution_updated()

    def _set_lines_per_mm(self, lmm):
        """Lines/mm (bounded to the field), without signal of the field. Return the value set."""
        spin = self.lines_per_mm_spin
        lmm = clamp(lmm, spin.minimum(), spin.maximum())
        spin.blockSignals(True)
        spin.setValue(lmm)
        spin.blockSignals(False)
        return lmm

    def _sync_dpi(self, lmm):
        self.dpi_spin.blockSignals(True)
        self.dpi_spin.setValue(lmm_to_dpi(lmm))
        self.dpi_spin.blockSignals(False)

    def _resolution_updated(self):
        """Notice about the spacing between lines, then resolution_changed."""
        self._update_quality()
        self.resolution_changed.emit(self.lines_per_mm())

    def _update_quality(self):
        """Notice shown only for a spacing too fine compared with the spot (risk of over engraving or burning), in
        multiples of the focal (thresholds in image.resolution); nothing as long as the focal is unknown.
        """
        quality = resolution_quality(self._focal, self.lines_per_mm()) if self._focal else None
        if quality is None or quality[1] >= WARN_BELOW_RATIO:
            self.quality_label.setText("")
            return
        spacing, ratio, key, color = quality
        self.quality_label.setText(
            tr("image.quality_result").format(spacing=spacing, ratio=ratio, quality=tr(key)))
        self.quality_label.setStyleSheet(f"color: {color};")

    @staticmethod
    def _page(*widgets):
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        for widget in widgets:
            layout.addWidget(widget)
        return page

