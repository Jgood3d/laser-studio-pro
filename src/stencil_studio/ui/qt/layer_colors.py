"""Colours of the layered relief (split by colour), as in the web page.

Same as `pickAt`, `setPicks`, `renderPick` and `renderPalette`: eyedropper on the photo (up to 8 preferred
colours), removable picked colours, and plates of the last computation (from back to front) that can be
reordered or refined with the eyedropper. Taken from the branch `feat/stencil`.

    panel = LayerColorsPanel(tr)
    panel.picker_requested.connect(...)      # (active, plate to refine or None)
    panel.picks_changed.connect(...)         # list of "#rrggbb" colours
    panel.order_changed.connect(...)         # "ml_order": identifiers of the plates, from back to front
"""
import re

import numpy as np
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget

HEX = re.compile(r"#[0-9a-fA-F]{6}")
MAX_PICKS = 8
# Pastilles par rangée, comme la page (flex-wrap) : la rangée passe à la ligne au lieu d'élargir le volet des
# réglages (sinon les champs de valeur, à droite des titres, sortaient de l'écran).
SWATCH_COLUMNS = 4


def picks_list(text):
    """Valid picked colours of the `ml_picks` setting (`picksList`).

    Args:
        text: Comma separated "#rrggbb" colours, or None.

    Returns:
        The list of colours.
    """
    return [t.strip() for t in str(text or "").split(",") if HEX.fullmatch(t.strip())]


def merge_picks(colors):
    """Colours without near duplicates (RGB distance under 35), 8 at most (`setPicks`).

    Args:
        colors: "#rrggbb" colours; malformed ones are dropped.

    Returns:
        The colours kept, in order.
    """
    kept = []
    for c in colors:
        if not HEX.fullmatch(c):
            continue
        rgb = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        if any(sum((a - int(k[i:i + 2], 16)) ** 2 for a, i in zip(rgb, (1, 3, 5))) < 35 * 35 for k in kept):
            continue
        kept.append(c)
    return kept[:MAX_PICKS]


def pick_color(rgb, x, y):
    """Colour at a point of the photo: 7 x 7 median, which resists anti-aliasing (`pickAt`).

    Args:
        rgb: Photo as an RGB uint8 array.
        x: Abscissa in px.
        y: Ordinate in px.

    Returns:
        The "#rrggbb" colour, or None outside the photo.
    """
    h, w = rgb.shape[:2]
    x, y = int(round(x)), int(round(y))
    if not (0 <= x < w and 0 <= y < h):
        return None
    patch = rgb[max(0, y - 3):y + 4, max(0, x - 3):x + 4, :3].reshape(-1, 3)
    median = np.sort(patch, axis=0)[len(patch) // 2]
    return "#" + "".join(f"{int(v):02x}" for v in median)


class LayerColorsPanel(QWidget):
    """Eyedropper, picked colours and plates of the layered relief.

    `tr(text, **values)` translates with the catalogue of the page. Signals: `picker_requested(active, plate to
    refine or None)`, `picks_changed(list of colours)` and `order_changed(comma separated plate identifiers)`.
    """

    picker_requested = pyqtSignal(bool, object)
    picks_changed = pyqtSignal(list)
    order_changed = pyqtSignal(str)

    def __init__(self, tr, parent=None):
        super().__init__(parent)
        self.tr = tr
        self.picking, self.target = False, None
        self.picks = []
        self.arrows = []                  # flèches des plaques, grisées entre un clic et le calcul suivant
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)

    def show_colors(self, picks, plates, palette, order_ids):
        """Redraw the panel.

        Args:
            picks: Picked colours.
            plates: Number of plates.
            palette: Colours of the plates of the last computation, from back to front, or None / empty.
            order_ids: Identifiers of these plates, in the same order.
        """
        self.picks = list(picks)
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                self._clear(item.layout())
        top = QHBoxLayout()
        picker = QToolButton()
        picker.setText(self.tr("Colour picker"))
        picker.setToolTip(self.tr("Click colours on the photo (up to 8): the plates follow them. The number of plates "
                                  "stays free."))
        picker.setCheckable(True)
        picker.setChecked(self.picking and self.target is None)
        picker.clicked.connect(lambda on: self.request_picker(on, None))
        top.addWidget(picker)
        if picks:
            clear = QToolButton()
            clear.setText(self.tr("Clear picked colours"))
            clear.clicked.connect(lambda: (self.request_picker(False, None), self.picks_changed.emit([])))
            top.addWidget(clear)
        top.addStretch()
        self._layout.addLayout(top)
        if self.picking and self.target is not None:
            caption = self.tr("Click on the photo to change the colour of plate {n}. Esc to cancel.", n=self.target + 1)
        elif not picks:
            caption = self.tr("No colour picked: the colours are found automatically. Click a plate colour to change it.")
        elif len(picks) == 1:
            caption = self.tr("Pick at least one more colour, or clear them.")
        else:
            caption = self.tr("{n} colours picked; number of plates: {p}", n=len(picks), p=plates)
        label = QLabel(caption)
        label.setWordWrap(True)
        label.setEnabled(False)                        # texte d'aide, en gris
        self._layout.addWidget(label)
        picked = []
        for i, color in enumerate(picks):
            remove = QToolButton()
            remove.setText("×")
            remove.clicked.connect(lambda _c=False, i=i: self.picks_changed.emit([c for j, c in enumerate(picks)
                                                                                    if j != i]))
            picked.append((self._swatch(color, i, lambda i=i: self.request_picker(True, i)), [remove]))
        self._layout.addLayout(self._grid(picked))
        self.arrows = []
        if palette:
            caption = QLabel(self.tr("Plates from back to front (arrows to reorder)"))
            caption.setWordWrap(True)
            self._layout.addWidget(caption)
            plates = []
            for i, color in enumerate(palette):
                arrows = []
                for text, step in (("◀", -1), ("▶", 1)):
                    arrow = QToolButton()
                    arrow.setText(text)
                    arrow.setEnabled(0 <= i + step < len(order_ids))
                    arrow.clicked.connect(lambda _c=False, i=i, step=step: self._move(order_ids, i, step))
                    arrows.append(arrow)
                self.arrows += arrows
                plates.append((self._swatch(color, i, lambda i=i: self.request_picker(True, i, palette)), arrows))
            self._layout.addLayout(self._grid(plates))

    def request_picker(self, active, target, palette=None):
        """Start or stop the eyedropper (to add a colour, or to refine a plate).

        With fewer than 2 picked colours, refining starts from the palette of the computation so that one of them can
        be replaced (`renderPalette` of the page).

        Args:
            active: True to start the eyedropper.
            target: Index of the plate to refine, or None to add a colour.
            palette: Palette of the last computation, or None.
        """
        self.picking, self.target = bool(active), target if active else None
        self.picker_requested.emit(self.picking, self.target)
        if palette and self.picking and len(self.picks) < 2:
            self.picks_changed.emit(list(palette))

    @staticmethod
    def _grid(cells):
        """Swatches with their buttons below (arrows or ×), `SWATCH_COLUMNS` per row, as in the page."""
        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(4)
        for index, (swatch, buttons) in enumerate(cells):
            cell = QVBoxLayout()
            cell.setSpacing(2)
            cell.addWidget(swatch)
            line = QHBoxLayout()
            line.setSpacing(2)
            for button in buttons:
                line.addWidget(button)
            cell.addLayout(line)
            grid.addLayout(cell, index // SWATCH_COLUMNS, index % SWATCH_COLUMNS)
        grid.setColumnStretch(SWATCH_COLUMNS, 1)
        return grid

    def _move(self, order_ids, i, step):
        # Un seul échange par calcul : les flèches restent grisées jusqu'à la nouvelle palette (show_colors).
        for arrow in self.arrows:
            arrow.setEnabled(False)
        ids = list(order_ids)
        ids[i], ids[i + step] = ids[i + step], ids[i]
        self.order_changed.emit(",".join(str(v) for v in ids))

    def _swatch(self, color, i, on_click):
        button = QToolButton()
        button.setFixedSize(34, 26)
        active = self.picking and self.target == i
        border = "palette(highlight)" if active else "palette(mid)"
        button.setStyleSheet(f"background-color: {color}; border: 2px solid {border}; border-radius: 5px;")
        button.setToolTip(f"{color} — {self.tr('click to change it with the picker')}")
        button.clicked.connect(on_click)
        return button

    @classmethod
    def _clear(cls, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                cls._clear(item.layout())
