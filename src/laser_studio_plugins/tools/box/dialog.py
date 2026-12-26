"""Page of the finger jointed box generator (view): "Start from" (presets), settings arranged in foldable sections
(box, material, lid, compartments, engraving and decoration, feet, layers), zoomable preview of the plan and 3D
view, status line under the preview.

- Only the settings of the chosen lid are shown.
- The box is computed in a separate thread (BackgroundPreview), 180 ms after the last change: the page does not
  freeze, even for a large box. The 3D view is only computed if its tab is shown.
- An error is written under the field at fault, with the one click fix when it is safe.
- Decorations: a list editable in place; the face is chosen in the list or with a click in the preview, the
  decoration is dragged with the mouse.

The computations are in geometry.py and model_3d.py, the creation of the objects in build.py.
"""
import dataclasses
import math
import os
import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QInputDialog, QLabel, QLineEdit,
    QMenu, QMessageBox, QPushButton, QScrollArea, QSlider, QSpinBox, QToolButton, QVBoxLayout, QWidget,
)

from laser_studio.plugin_api import format_numbers, generator_error_text, tr
from laser_studio.plugin_ui import (
    BackgroundPreview, ChoiceButtons, FontComboBox, LayerPicker, PageState, PlanAnd3DTabs, Plate3DView, PreviewPane,
    Section, double_spin, fit_scroll_width, int_spin, palette_icon, with_slider,
)

from . import geometry as bg
from . import model_3d as box_3d
from . import presets as box_presets
from .build import fits_bed, missing_faces
from .geometry import BoxDecor
from .labels import FACE_LABEL_KEYS, LID_LABEL_KEYS, panel_label
from .preview import ENGRAVE_COLOR, BoxPreview

# Réglages remis par « Réinitialiser » (ceux d'une boîte neuve ; tests/test_box_dialog.py le vérifie). Les
# décors, les calques et la matière de l'aperçu 3D restent.
DEFAULTS = {
    "dimensions": "outer", "width": 100.0, "depth": 70.0, "height": 50.0, "thickness": 3.0, "kerf": 0.1,
    "finger_width": 0.0, "clearance": 0.1, "gap": 3.0, "lid_type": "finger", "hinge_length": 20.0,
    "hinge_count": 2, "hinge_plates": 3, "pin_diameter": 3.0, "hinge_style": "round", "plate_radius": 0.0,
    "pin_through": True, "pin_fit": 0.1, "handle": False, "handle_radius": 10.0, "magnets": False,
    "magnet_diameter": 6.0, "magnet_count": 2, "engrave_motif": False, "motif_shape": "butterfly",
    "motif_size": 30.0, "engrave_index": False, "index_size": 4.0, "dividers_x": 0, "dividers_y": 0,
    "ratios_x": [], "ratios_y": [], "feet": False, "foot_size": 15.0, "foot_layers": 2,
}
# Un préréglage ne remet pas ces réglages, qui viennent de la matière et du graveur (sauf s'il les donne).
MATERIAL_KEYS = ("kerf", "clearance", "finger_width", "gap")
LIDS = ("none", "finger", "lip", "sliding", "hinged", "pinned")
SECTIONS = ("box", "material", "lid", "dividers", "engrave", "feet", "layers")
DEFAULT_FOLDED = ("dividers", "engrave", "feet", "layers")

# Réglage <-> champ : une seule table pour la lecture (params, settings), les préréglages et « Réinitialiser ».
SPINS = {
    "width": "spin_x", "depth": "spin_y", "height": "spin_z", "thickness": "spin_thickness", "kerf": "spin_kerf",
    "finger_width": "spin_finger", "clearance": "spin_clearance", "gap": "spin_gap", "hinge_length": "spin_hinge",
    "hinge_count": "spin_hinge_count", "hinge_plates": "spin_hinge_plates", "pin_diameter": "spin_pin",
    "plate_radius": "spin_plate_radius", "pin_fit": "spin_fit", "handle_radius": "spin_handle",
    "magnet_diameter": "spin_magnet_d", "magnet_count": "spin_magnet_n", "motif_size": "spin_motif",
    "index_size": "spin_index", "dividers_x": "spin_div_x", "dividers_y": "spin_div_y",
    "foot_size": "spin_foot_size", "foot_layers": "spin_foot_layers",
}
CHECKS = {"pin_through": "chk_through", "handle": "chk_handle", "magnets": "chk_magnets",
          "engrave_motif": "chk_motif", "engrave_index": "chk_index", "feet": "chk_feet"}
CHOICES = {"dimensions": "combo_mode", "lid_type": "combo_lid", "hinge_style": "combo_style",
           "motif_shape": "combo_motif", "material": "combo_material"}
RATIOS = {"ratios_x": "edit_ratio_x", "ratios_y": "edit_ratio_y"}

# Code d'erreur -> champ en cause (fonction de `info` quand il dépend d'un axe).
_AXIS = {"X": "spin_x", "Y": "spin_y", "Z": "spin_z"}
ERROR_FIELDS = {
    "thickness": "spin_thickness", "kerf": "spin_kerf", "clearance": "spin_clearance",
    "finger_width": "spin_finger", "finger_too_small": "spin_finger", "hinge_length": "spin_hinge",
    "hinge_too_long": "spin_hinge", "pin_diameter": "spin_pin", "pin_fit": "spin_fit",
    "plate_radius": "spin_plate_radius", "hinge_count": "spin_hinge_count", "hinges_dont_fit": "spin_hinge_count",
    "hinge_plates": "spin_hinge_plates", "handle_radius": "spin_handle", "motif_size": "spin_motif",
    "index_size": "spin_index", "foot_size": "spin_foot_size", "foot_layers": "spin_foot_layers",
    "magnet_size": "spin_magnet_d", "magnet_room": "spin_magnet_d", "dividers_too_low": "spin_z",
    "too_small": lambda info: _AXIS.get(info.get("axis")), "too_large": lambda info: _AXIS.get(info.get("axis")),
    "compartment_too_small": lambda info: {"X": "spin_div_x", "Y": "spin_div_y"}.get(info.get("axis")),
    "divider_ratios": lambda info: {"X": "edit_ratio_x", "Y": "edit_ratio_y"}.get(info.get("axis")),
}


def error_message(error):
    """(Translated) text of a BoxError; unknown code: generic message.

    Args:
        error: `BoxError` to describe.

    Returns:
        The translated message.
    """
    return generator_error_text("box", error, generic_key="box.err.generic")


def mm(value, decimals=1):
    """"100,0" (comma except in English), for the texts of the page.

    Args:
        value: number to write.
        decimals: number of decimals.

    Returns:
        The formatted text, without unit.
    """
    return format_numbers("{v:.{d}f}", v=float(value), d=decimals)


def _ratio_text(ratios):
    return ":".join(f"{r:g}" for r in ratios)


def _parse_ratios(text):
    """'1:2:1' -> (1.0, 2.0, 1.0); empty -> (); unreadable -> (0.0,), then refused by the validation."""
    parts = [x for x in re.split(r"[\s:;/]+", text.strip()) if x]
    try:
        return tuple(float(x.replace(",", ".")) for x in parts)
    except ValueError:
        return (0.0,)


def _spin(minimum, maximum, value, decimals=1, step=1.0, suffix=" mm"):
    return double_spin(minimum, maximum, value, decimals, step, suffix)


def _row(*widgets, stretch=True):
    """Several fields on one row of the form."""
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    for widget in widgets:
        row.addWidget(widget)
    if stretch:
        row.addStretch(1)
    return box


def _muted(text=""):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setStyleSheet("color: palette(placeholder-text);")
    return label


class BoxGeneratorDialog(QDialog):
    """Input of the box parameters; `params()`, `decors()` and the chosen layers are read at import."""

    def __init__(self, parent, layers, bed_w_mm, bed_h_mm, initial=None):
        super().__init__(parent)
        self.setWindowTitle(tr("box.title"))
        # Pas de boutons à elle : « Importer », « Réinitialiser » et l'état sont dans le pied de la fenêtre des
        # générateurs, qui lit page_state.
        self.page_state = PageState(self, reset_tip=tr("box.reset_tip"))
        self._layers = list(layers)
        self._bed_w = float(bed_w_mm)
        self._bed_h = float(bed_h_mm)
        saved = initial if isinstance(initial, dict) else {}
        self._decors = []                   # [BoxDecor]
        self._decor_index = -1              # décor choisi (modifié par l'éditeur sous la liste)
        self._shown = (None, None)          # (clé des réglages, BoxResult) de l'aperçu affiché
        self._built = {}                    # dernière boîte calculée dans le fil : {"key", "result"}
        self._faces_key = None              # réglages de la vue 3D affichée
        self._extent = (None, None)         # (clé, étendue) de la vue 3D : calculée une fois par boîte
        self._error_text = ""
        self._error_field = None
        self._preset_file = None            # None : fichier par défaut du dossier utilisateur
        self._loading = True                # pas de calcul pendant la construction

        root = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(self._build_presets_row())
        folded = saved.get("folded_sections", DEFAULT_FOLDED)
        folded = set(folded) if isinstance(folded, (list, tuple)) else set(DEFAULT_FOLDED)
        self.sections = {key: Section(tr(f"box.section.{key}"), key not in folded) for key in SECTIONS}
        column = QVBoxLayout()
        column.setContentsMargins(0, 0, 8, 0)
        column.setSpacing(2)
        for section in self.sections.values():
            column.addWidget(section)
            section.toggled.connect(lambda _on: self._refresh_titles())
        column.addStretch(1)
        self._build_box_section(self.sections["box"].form)
        self._build_material_section(self.sections["material"].form)
        self._build_lid_section(self.sections["lid"].form)
        self._build_dividers_section(self.sections["dividers"].form)
        self._build_engrave_section(self.sections["engrave"].form)
        self._build_feet_section(self.sections["feet"].form)
        self._build_layers_section(self.sections["layers"].form, saved)
        self._align_labels()
        host = QWidget()
        host.setLayout(column)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setWidget(host)
        fit_scroll_width(self.scroll)
        left.addWidget(self.scroll, 1)
        root.addLayout(left, 3)
        root.addLayout(self._build_preview_column(), 4)

        # Erreur sous le champ en cause : la raison, et la correction quand elle est sûre
        self.error_box = QWidget()
        error_row = QHBoxLayout(self.error_box)
        error_row.setContentsMargins(0, 0, 0, 2)
        self.lbl_field_error = QLabel()
        self.lbl_field_error.setWordWrap(True)
        self.lbl_field_error.setProperty("error", True)
        self.btn_fix = QPushButton()
        self.btn_fix.clicked.connect(self._apply_fix)
        error_row.addWidget(self.lbl_field_error, 1)
        error_row.addWidget(self.btn_fix)
        self.error_box.hide()
        self._fix = None                    # (champ, valeur) proposés par « Mettre … »

        self._worker = BackgroundPreview(self._prepare_preview, self._show_preview, 180, self)
        self._worker3d = BackgroundPreview(self._prepare_3d, self._show_3d, 0, self)
        self.pane.follow(self._worker)
        self.pane.busy_shown.connect(lambda _busy: self._refresh_status())
        self.apply_settings({**DEFAULTS, **saved})
        self._set_decors([BoxDecor.from_dict(d) for d in saved.get("decors", [])
                          if BoxDecor.from_dict(d) is not None] if isinstance(saved.get("decors"), list) else [])
        self._connect_changes()
        self._loading = False
        self._changed()
        self._worker.run_now()              # la page s'ouvre sans attendre le calcul

    # ------------------------------------------------------------------
    # Construction
    # ------------------------------------------------------------------
    def _build_presets_row(self):
        self.combo_preset = QComboBox()
        self.combo_preset.setPlaceholderText(tr("box.preset_placeholder"))
        self.combo_preset.activated.connect(self._preset_chosen)      # choix à la main seulement
        self.btn_presets = QToolButton()
        self.btn_presets.setText("⋯")
        self.btn_presets.setToolTip(tr("box.preset_more_tip"))
        self.btn_presets.setAccessibleName(tr("box.preset_more_tip"))
        self.btn_presets.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.btn_presets)
        self.act_save_preset = menu.addAction(tr("box.preset_save_as"), self._ask_save_preset)
        self.act_delete_preset = menu.addAction(tr("box.preset_delete"), self._delete_preset)
        menu.aboutToShow.connect(self._refresh_preset_menu)
        self.btn_presets.setMenu(menu)
        self._fill_presets()
        label = QLabel(tr("box.start_from"))
        label.setBuddy(self.combo_preset)
        box = _row(label, self.combo_preset, self.btn_presets, stretch=False)
        box.layout().setStretch(1, 1)
        return box

    def _build_box_section(self, form):
        self.combo_mode = ChoiceButtons()
        self.combo_mode.addItem(tr("box.mode_outer_button"), "outer", tr("box.mode_outer_tip"))
        self.combo_mode.addItem(tr("box.mode_inner_button"), "inner", tr("box.mode_inner_tip"))
        form.addRow(tr("box.dimensions_are"), self.combo_mode)
        for name, key, value in (("spin_x", "box.width_x", 100.0), ("spin_y", "box.depth_y", 70.0),
                                 ("spin_z", "box.height_z", 50.0)):
            spin = _spin(10, bg.MAX_SIZE, value)
            setattr(self, name, spin)
            form.addRow(tr(key), with_slider(spin, 1))

    def _build_material_section(self, form):
        self.spin_thickness = _spin(0.5, 25, 3.0, decimals=2, step=0.1)
        form.addRow(tr("box.thickness"), with_slider(self.spin_thickness, 10))
        self.spin_kerf = _spin(0.0, 2.0, 0.1, decimals=2, step=0.01)
        self.spin_kerf.setToolTip(tr("box.kerf_tip"))
        form.addRow(tr("box.kerf"), self.spin_kerf)
        # Réglages fins : repliés, rarement changés
        self.fine = Section(tr("box.section.fine"), False)
        form.addRow(self.fine)
        self.spin_finger = _spin(0.0, 200, 0.0)
        self.spin_finger.setSpecialValueText(tr("box.finger_auto"))
        self.spin_finger.setToolTip(tr("box.finger_tip"))
        self.spin_clearance = _spin(0.0, 2.0, 0.1, decimals=2, step=0.05)
        self.spin_clearance.setToolTip(tr("box.clearance_tip"))
        self.spin_gap = _spin(0.5, 50, 3.0)
        self.spin_gap.setToolTip(tr("box.gap_tip"))
        self.fine.form.addRow(tr("box.finger"), self.spin_finger)
        self.fine.form.addRow(tr("box.clearance"), self.spin_clearance)
        self.fine.form.addRow(tr("box.gap"), self.spin_gap)

    def _build_lid_section(self, form):
        self.combo_lid = ChoiceButtons(columns=3)
        for kind in LIDS:
            self.combo_lid.addItem(tr(f"box.lid_button_{kind}"), kind, tr(LID_LABEL_KEYS[kind]))
        self.lid_form = form
        form.addRow(self.combo_lid)
        self.lbl_lid = _muted()
        form.addRow(self.lbl_lid)
        # Charnière vivante
        self.spin_hinge = _spin(5.0, bg.MAX_HINGE, 20.0)
        self.spin_hinge.setToolTip(tr("box.hinge_length_tip"))
        form.addRow(tr("box.hinge_length"), self.spin_hinge)
        # Charnière à axe : plaques percées empilées autour d'une tige
        self.spin_hinge_count = int_spin(1, bg.MAX_HINGES, 2)
        self.spin_hinge_plates = int_spin(3, 9, 3)
        self.spin_hinge_plates.setSingleStep(2)                       # toujours impair : 3, 5, 7, 9
        self.spin_hinge_plates.setToolTip(tr("box.hinge_plates_tip"))
        self.combo_style = ChoiceButtons()
        self.combo_style.addItem(tr("box.hinge_style_round"), "round")
        self.combo_style.addItem(tr("box.hinge_style_butterfly"), "butterfly")
        self.combo_style.setToolTip(tr("box.hinge_style_tip"))
        self.spin_pin = _spin(0.5, 12.0, 3.0, decimals=1, step=0.5)
        self.spin_pin.setToolTip(tr("box.pin_diameter_tip"))
        self.spin_plate_radius = _spin(0.0, 25.0, 0.0, decimals=1, step=0.5)
        self.spin_plate_radius.setSpecialValueText(tr("box.plate_auto"))
        self.spin_plate_radius.setToolTip(tr("box.plate_radius_tip"))
        self.chk_through = QCheckBox(tr("box.pin_through"))
        self.chk_through.setToolTip(tr("box.pin_through_tip"))
        self.spin_fit = _spin(0.0, 2.0, 0.1, decimals=2, step=0.05)
        self.spin_fit.setToolTip(tr("box.pin_fit_tip"))
        form.addRow(tr("box.hinge_count"), self.spin_hinge_count)
        form.addRow(tr("box.hinge_plates"), self.spin_hinge_plates)
        form.addRow(tr("box.hinge_style"), self.combo_style)
        form.addRow(tr("box.pin_diameter"), self.spin_pin)
        form.addRow(tr("box.plate_radius"), self.spin_plate_radius)
        form.addRow(self.chk_through)
        form.addRow(tr("box.pin_fit"), self.spin_fit)
        # Aimants (couvercles à charnière) : paires et diamètre sur une ligne
        self.chk_magnets = QCheckBox(tr("box.magnets"))
        self.chk_magnets.setToolTip(tr("box.magnets_tip"))
        self.spin_magnet_n = int_spin(1, bg.MAX_MAGNETS, 2)
        self.spin_magnet_n.setAccessibleName(tr("box.magnet_count"))
        self.spin_magnet_d = _spin(3.0, 20.0, 6.0, decimals=1, step=0.5)
        self.spin_magnet_d.setAccessibleName(tr("box.magnet_diameter"))
        self.magnet_row = _row(self.spin_magnet_n, QLabel(tr("box.magnet_pairs")), self.spin_magnet_d)
        form.addRow(self.chk_magnets)
        form.addRow("", self.magnet_row)
        # Encoche d'ouverture (pas avec le couvercle à doigts)
        self.chk_handle = QCheckBox(tr("box.handle"))
        self.chk_handle.setToolTip(tr("box.handle_tip"))
        self.spin_handle = _spin(1.0, 100.0, 10.0, decimals=1, step=0.5)
        form.addRow(self.chk_handle)
        form.addRow(tr("box.handle_radius"), self.spin_handle)

    def _build_dividers_section(self, form):
        self.sections["dividers"].setToolTip(tr("box.dividers_tip"))
        self.spin_div_x = int_spin(0, bg.MAX_DIVIDERS, 0)
        self.spin_div_y = int_spin(0, bg.MAX_DIVIDERS, 0)
        self.edit_ratio_x = QLineEdit()
        self.edit_ratio_y = QLineEdit()
        for edit in (self.edit_ratio_x, self.edit_ratio_y):
            edit.setPlaceholderText(tr("box.ratios_placeholder"))
            edit.setToolTip(tr("box.ratios_tip"))
        form.addRow(tr("box.dividers_x"), self.spin_div_x)
        form.addRow(tr("box.ratios_x"), self.edit_ratio_x)
        form.addRow(tr("box.dividers_y"), self.spin_div_y)
        form.addRow(tr("box.ratios_y"), self.edit_ratio_y)

    def _build_engrave_section(self, form):
        # Décors : face, liste modifiable sur place, éditeur du décor choisi
        self.combo_face = QComboBox()
        for face in bg.FACE_NAMES:
            self.combo_face.addItem(tr(FACE_LABEL_KEYS[face]), face)
        self.combo_face.setCurrentIndex(self.combo_face.findData("front"))
        form.addRow(tr("box.decor_face"), _row(self.combo_face, _muted(tr("box.decor_face_hint"))))
        self.decor_list = QWidget()
        self.decor_rows = QVBoxLayout(self.decor_list)
        self.decor_rows.setContentsMargins(0, 0, 0, 0)
        self.decor_rows.setSpacing(2)
        form.addRow(self.decor_list)
        self.decor_editor = Section(tr("box.decor_editor"), True)
        editor = self.decor_editor.form
        self.combo_decor_font = FontComboBox()
        self.spin_decor_size = _spin(2, 300, 10.0)
        self.chk_decor_bold = QCheckBox(tr("vector.dlg.bold"))
        self.chk_decor_italic = QCheckBox(tr("vector.dlg.italic"))
        self.edit_decor_svg = QLineEdit()
        self.edit_decor_svg.setReadOnly(True)
        self.btn_browse = QPushButton(tr("box.decor_browse"))
        self.btn_browse.clicked.connect(self._browse_svg)
        self.spin_decor_width = _spin(0.0, 1000, 0.0)
        self.spin_decor_width.setSpecialValueText(tr("box.decor_width_original"))
        self.spin_decor_dx = _spin(-500, 500, 0.0)
        self.spin_decor_dy = _spin(-500, 500, 0.0)
        self.spin_decor_dx.setAccessibleName(tr("box.decor_dx"))
        self.spin_decor_dy.setAccessibleName(tr("box.decor_dy"))
        self.size_row = with_slider(self.spin_decor_size, 1)
        self.style_row = _row(self.chk_decor_bold, self.chk_decor_italic)
        self.decor_text_rows = (self.combo_decor_font, self.size_row, self.style_row)
        self.svg_row = _row(self.edit_decor_svg, self.btn_browse, stretch=False)
        editor.addRow(tr("vector.dlg.font"), self.combo_decor_font)
        editor.addRow(tr("vector.dlg.size_height"), self.size_row)
        editor.addRow(tr("vector.dlg.style"), self.style_row)
        editor.addRow(tr("box.decor_svg_file"), self.svg_row)
        editor.addRow(tr("box.decor_width"), self.spin_decor_width)
        editor.addRow(tr("box.decor_offset"), _row(QLabel("X"), self.spin_decor_dx, QLabel("Y"), self.spin_decor_dy))
        editor.addRow(_muted(tr("box.decor_drag_hint")))
        form.addRow(self.decor_editor)
        self.btn_add_text = QPushButton(tr("box.decor_add_text"))
        self.btn_add_text.clicked.connect(lambda: self.add_decor("text"))
        self.btn_add_svg = QPushButton(tr("box.decor_add_svg"))
        self.btn_add_svg.clicked.connect(lambda: self.add_decor("svg"))
        form.addRow(_row(self.btn_add_text, self.btn_add_svg))
        # Gravure automatique : motif sur le dessus, numéro de chaque pièce
        self.chk_motif = QCheckBox(tr("box.motif"))
        self.chk_motif.setToolTip(tr("box.motif_tip"))
        self.combo_motif = QComboBox()
        for shape in bg.MOTIF_SHAPES:
            self.combo_motif.addItem(tr(f"box.motif_{shape}"), shape)
        self.spin_motif = _spin(8.0, 300.0, 30.0, decimals=1, step=1.0)
        self.chk_index = QCheckBox(tr("box.index"))
        self.chk_index.setToolTip(tr("box.index_tip"))
        self.spin_index = _spin(2.0, 15.0, 4.0, decimals=1, step=0.5)
        form.addRow(self.chk_motif)
        form.addRow(tr("box.motif_shape"), self.combo_motif)
        form.addRow(tr("box.motif_size"), self.spin_motif)
        form.addRow(self.chk_index)
        form.addRow(tr("box.index_size"), self.spin_index)

    def _build_feet_section(self, form):
        self.chk_feet = QCheckBox(tr("box.feet"))
        self.chk_feet.setToolTip(tr("box.feet_tip"))
        self.spin_foot_size = _spin(8.0, 100.0, 15.0, decimals=1, step=1.0)
        self.spin_foot_layers = int_spin(1, 4, 2)
        form.addRow(self.chk_feet)
        form.addRow(tr("box.foot_size"), self.spin_foot_size)
        form.addRow(tr("box.foot_layers"), self.spin_foot_layers)

    def _build_layers_section(self, form, saved):
        self.combo_cut_layer = LayerPicker(self._layers, "cut", saved.get("cut_layer"))
        self.combo_engrave_layer = LayerPicker(self._layers, "engrave", saved.get("engrave_layer"))
        form.addRow(tr("box.cut_layer"), self.combo_cut_layer)
        form.addRow(tr("box.engrave_layer"), self.combo_engrave_layer)

    def _align_labels(self):
        """A single column of labels for all sections: the fields line up from one section to the next."""
        forms = [section.form for section in self.sections.values()] + [self.fine.form]
        labels = [form.itemAt(row, QFormLayout.ItemRole.LabelRole) for form in forms for row in range(form.rowCount())]
        labels = [item.widget() for item in labels if item is not None and item.widget() is not None]
        width = max(label.sizeHint().width() for label in labels)
        for label in labels:
            label.setMinimumWidth(width)

    def _build_preview_column(self):
        right = QVBoxLayout()
        self.preview = BoxPreview()
        self.pane = PreviewPane(self.preview, [(self.palette().windowText().color().name(), tr("box.legend_cut")),
                                               (ENGRAVE_COLOR, tr("box.legend_engrave"))],
                                tr("box.zoom_fit"), self)
        self.preview.face_clicked.connect(self._face_clicked)
        self.preview.decor_clicked.connect(self._select_decor)
        self.preview.decor_moved.connect(self._decor_moved)
        # Vue 3D : celle des plaques (rotation, molette, matière, export PNG), ordre de dessin de la boîte
        self.view3d = Plate3DView(order=box_3d.visible_faces, grain=box_3d.grain_lines)
        self.view3d.setToolTip(tr("plate3d.view3d_hint"))
        self.slider_open = QSlider(Qt.Orientation.Horizontal)
        self.slider_open.setRange(0, int(box_3d.MAX_OPEN_DEG))
        self.slider_open.setAccessibleName(tr("box.open_angle"))
        self.lbl_open = QLabel(tr("box.open_angle"))
        self.slider_explode = QSlider(Qt.Orientation.Horizontal)
        self.slider_explode.setRange(0, 100)
        self.slider_explode.setToolTip(tr("box.explode_tip"))
        self.slider_explode.setAccessibleName(tr("box.explode"))
        for slider in (self.slider_open, self.slider_explode):
            slider.valueChanged.connect(lambda _v: self._worker3d.run_now())
        self.combo_material = QComboBox()
        self.combo_material.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.combo_material.setMinimumContentsLength(6)
        for key in box_3d.MATERIALS:
            self.combo_material.addItem(tr(f"plate3d.material_{key}"), key)
        self.combo_material.setAccessibleName(tr("plate3d.material"))
        self.combo_material.currentIndexChanged.connect(
            lambda *_: self.view3d.set_material(self.combo_material.currentData()))
        self.btn_export_png = QToolButton()
        self.btn_export_png.setIcon(palette_icon("document-save", self.palette()))
        self.btn_export_png.setToolTip(tr("plate3d.export_png"))
        self.btn_export_png.setAccessibleName(tr("plate3d.export_png"))
        self.btn_export_png.clicked.connect(self._export_png)
        page_3d = QWidget()
        lay_3d = QVBoxLayout(page_3d)
        lay_3d.setContentsMargins(0, 0, 0, 0)
        lay_3d.addWidget(self.view3d, 1)
        controls = QHBoxLayout()
        controls.addWidget(self.lbl_open)
        controls.addWidget(self.slider_open, 1)
        controls.addWidget(QLabel(tr("box.explode")))
        controls.addWidget(self.slider_explode, 1)
        controls.addWidget(self.combo_material)
        controls.addWidget(self.btn_export_png)
        lay_3d.addLayout(controls)
        self.tabs_preview = PlanAnd3DTabs(self.pane, page_3d, lambda: self._worker3d.run_now())
        right.addWidget(self.tabs_preview, 1)
        self.lbl_provide = QLabel()                    # « À prévoir : 1 tige… »
        self.lbl_provide.setWordWrap(True)
        self.lbl_warning = QLabel()                    # planche trop grande, décor sur une face absente
        self.lbl_warning.setWordWrap(True)
        self.lbl_warning.setProperty("warning", True)   # ambre du thème
        right.addWidget(self.lbl_provide)
        right.addWidget(self.lbl_warning)
        return right

    def _connect_changes(self):
        for name in SPINS.values():
            getattr(self, name).valueChanged.connect(self._changed)
        for name in CHECKS.values():
            getattr(self, name).toggled.connect(self._changed)
        for name in ("combo_mode", "combo_lid", "combo_style", "combo_motif"):
            getattr(self, name).currentIndexChanged.connect(self._changed)
        for edit in (self.edit_ratio_x, self.edit_ratio_y):
            edit.textChanged.connect(self._changed)
        for picker in (self.combo_cut_layer, self.combo_engrave_layer):
            picker.currentIndexChanged.connect(lambda _i: self._refresh_titles())
        self.combo_face.currentIndexChanged.connect(self._face_chosen)
        for widget in (self.spin_decor_size, self.spin_decor_width, self.spin_decor_dx, self.spin_decor_dy):
            widget.valueChanged.connect(self._decor_edited)
        for widget in (self.chk_decor_bold, self.chk_decor_italic):
            widget.toggled.connect(self._decor_edited)
        self.combo_decor_font.currentFontChanged.connect(self._decor_edited)

    # ------------------------------------------------------------------
    # Réglages
    # ------------------------------------------------------------------
    def params(self):
        """Parameters of the box (BoxParams) read from the fields.

        Returns:
            A `BoxParams`.
        """
        values = {key: getattr(self, name).value() for key, name in SPINS.items()}
        values.update({key: getattr(self, name).isChecked() for key, name in CHECKS.items()})
        kind = self.combo_lid.currentData()
        values.update(
            dimensions=self.combo_mode.currentData(), lid=kind != "none",
            lid_type="finger" if kind == "none" else kind,       # valeur neutre pour une boîte ouverte
            hinge_style=self.combo_style.currentData(), motif_shape=self.combo_motif.currentData(),
            ratios_x=_parse_ratios(self.edit_ratio_x.text()), ratios_y=_parse_ratios(self.edit_ratio_y.text()),
            max_width=max(self._bed_w - 20.0, 0.0))
        values["handle"] = values["handle"] and kind in bg.HANDLE_LIDS
        values["engrave_motif"] = values["engrave_motif"] and kind != "none"
        values["magnets"] = values["magnets"] and kind in bg.MAGNET_LIDS
        return bg.BoxParams(**values)

    def settings(self):
        """Values to show again at the next opening (JSON): all the settings of the table, the layers, the
        decorations and the folded sections.

        Returns:
            A dictionary of JSON values: fields, `cut_layer`, `engrave_layer`, `decors`, `folded_sections`
            and `lid`.
        """
        out = {key: getattr(self, name).value() for key, name in SPINS.items()}
        out.update({key: getattr(self, name).isChecked() for key, name in CHECKS.items()})
        out.update({key: getattr(self, name).currentData() for key, name in CHOICES.items()})
        out.update({key: list(_parse_ratios(getattr(self, name).text())) for key, name in RATIOS.items()})
        out["lid"] = out["lid_type"] != "none"            # lu par les versions d'avant les types de couvercle
        out.update(cut_layer=self.cut_layer_id(), engrave_layer=self.engrave_layer_id(),
                   decors=[decor.to_dict() for decor in self._decors],
                   folded_sections=[key for key, section in self.sections.items() if not section.is_expanded()])
        return out

    def apply_settings(self, s):
        """Apply settings (saved, preset) to the fields; absent or unreadable keys keep the current value. The old
        settings only have a boolean "lid" (False: open box).

        Args:
            s: settings dictionary as given by `settings`, or None.
        """
        s = dict(s or {})
        if s.get("lid") is False:
            s["lid_type"] = "none"
        for key, name in SPINS.items():
            value = s.get(key)
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                widget = getattr(self, name)
                widget.setValue(int(round(value)) if isinstance(widget, QSpinBox) else float(value))
        for key, name in CHECKS.items():
            if isinstance(s.get(key), bool):
                getattr(self, name).setChecked(s[key])
        for key, name in CHOICES.items():
            widget = getattr(self, name)
            if key in s and widget.findData(s[key]) >= 0:
                widget.setCurrentIndex(widget.findData(s[key]))
        for key, name in RATIOS.items():
            if isinstance(s.get(key), (list, tuple)):
                getattr(self, name).setText(_ratio_text(r for r in s[key] if isinstance(r, (int, float))))

    def reset_settings(self):
        """"Reset" (footer of the generators window): the settings of a new box; the decorations, the layers and the
        material of the 3D preview stay.
        """
        self.apply_settings(DEFAULTS)
        self._worker.run_now()

    def cut_layer_id(self):
        """Identifier of the chosen cutting layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_cut_layer.currentData()

    def engrave_layer_id(self):
        """Identifier of the chosen engraving layer.

        Returns:
            The identifier of the layer chosen in the list.
        """
        return self.combo_engrave_layer.currentData()

    def decors(self):
        """Decorations to engrave (BoxDecor); an empty text engraves nothing.

        Returns:
            A copy of the list of `BoxDecor`.
        """
        return list(self._decors)

    # ------------------------------------------------------------------
    # Préréglages : appliqués dès qu'on les choisit ; « ⋯ » pour enregistrer ou supprimer les siens
    # ------------------------------------------------------------------
    def _fill_presets(self, select=None):
        self.combo_preset.clear()
        for key in box_presets.BUILTIN:
            self.combo_preset.addItem(tr(f"box.preset_{key}"), ("builtin", key))
        user = box_presets.load_user(self._preset_file)
        if user:
            self.combo_preset.insertSeparator(self.combo_preset.count())
        for name in user:
            self.combo_preset.addItem(name, ("user", name))
        self.combo_preset.setCurrentIndex(self.preset_index(select) if select is not None else -1)

    def preset_index(self, data):
        """Row of the preset ("builtin" | "user", key) in the list, or -1 (findData does not compare tuples).

        Args:
            data: pair ("builtin" or "user", key).

        Returns:
            The row, or -1.
        """
        return next((i for i in range(self.combo_preset.count()) if self.combo_preset.itemData(i) == data), -1)

    def _preset_chosen(self, index):
        data = self.combo_preset.itemData(index)
        if not data:
            return
        kind, key = data
        values = (box_presets.BUILTIN if kind == "builtin" else box_presets.load_user(self._preset_file)).get(key)
        if values is None:
            return
        base = {k: v for k, v in DEFAULTS.items() if k not in MATERIAL_KEYS}
        self.apply_settings({**base, **values})
        self._worker.run_now()

    def _refresh_preset_menu(self):
        data = self.combo_preset.currentData()
        mine = bool(data) and data[0] == "user"
        self.act_delete_preset.setEnabled(mine)
        self.act_delete_preset.setText(tr("box.preset_delete_named").format(name=data[1]) if mine
                                       else tr("box.preset_delete"))

    def _ask_save_preset(self):
        data = self.combo_preset.currentData()
        current = data[1] if data and data[0] == "user" else ""
        name, ok = QInputDialog.getText(self, tr("box.preset_save_as"), tr("box.preset_name"), text=current)
        if ok and name.strip():
            self.save_preset(name, confirm=self._confirm_replace)

    def _confirm_replace(self, name):
        answer = QMessageBox.question(self, tr("box.preset_save_as"), tr("box.preset_replace").format(name=name))
        return answer == QMessageBox.StandardButton.Yes

    def save_preset(self, name, confirm=None):
        """Save the settings under `name`; a preset of the same name is only replaced if `confirm(name)` accepts it.
        True if it is saved.

        Args:
            name: preset name, surrounding spaces removed.
            confirm: function called with the name before replacing a preset; None replaces without asking.

        Returns:
            True if the preset is saved.
        """
        name = name.strip()
        if name in box_presets.load_user(self._preset_file) and confirm is not None and not confirm(name):
            return False
        if not box_presets.save_user(name, self.settings(), self._preset_file):
            return False
        self._fill_presets(select=("user", name))
        return True

    def _delete_preset(self):
        data = self.combo_preset.currentData()
        if data and data[0] == "user" and box_presets.delete_user(data[1], self._preset_file):
            self._fill_presets()

    # ------------------------------------------------------------------
    # Un réglage a changé
    # ------------------------------------------------------------------
    def _changed(self, *_args):
        if self._loading:
            return
        self._sync_rows()
        self._refresh_titles()
        self._worker.schedule()

    def _sync_rows(self):
        """Only the settings of the chosen lid, and those of the ticked boxes, are shown (hidden, not greyed out)."""
        kind = self.combo_lid.currentData()
        lid = self.lid_form
        self.lbl_lid.setText(tr(f"box.lid_desc_{kind}"))
        lid.setRowVisible(self.spin_hinge, kind == "hinged")
        for widget in (self.spin_hinge_count, self.spin_hinge_plates, self.combo_style, self.spin_pin,
                       self.spin_plate_radius, self.chk_through, self.spin_fit):
            lid.setRowVisible(widget, kind == "pinned")
        lid.setRowVisible(self.chk_magnets, kind in bg.MAGNET_LIDS)
        lid.setRowVisible(self.magnet_row, kind in bg.MAGNET_LIDS and self.chk_magnets.isChecked())
        lid.setRowVisible(self.chk_handle, kind in bg.HANDLE_LIDS)
        lid.setRowVisible(self.spin_handle, kind in bg.HANDLE_LIDS and self.chk_handle.isChecked())
        engrave = self.sections["engrave"].form
        engrave.setRowVisible(self.chk_motif, kind != "none")
        for widget in (self.combo_motif, self.spin_motif):
            engrave.setRowVisible(widget, kind != "none" and self.chk_motif.isChecked())
        engrave.setRowVisible(self.spin_index, self.chk_index.isChecked())
        dividers = self.sections["dividers"].form
        dividers.setRowVisible(self.edit_ratio_x, self.spin_div_x.value() > 0)
        dividers.setRowVisible(self.edit_ratio_y, self.spin_div_y.value() > 0)
        feet = self.sections["feet"].form
        for widget in (self.spin_foot_size, self.spin_foot_layers):
            feet.setRowVisible(widget, self.chk_feet.isChecked())
        openable = kind in box_3d.OPENABLE_LIDS                       # le couvercle s'ouvre dans l'aperçu 3D
        self.slider_open.setVisible(openable)
        self.lbl_open.setVisible(openable)
        if hasattr(self, "scroll"):
            fit_scroll_width(self.scroll)                             # les réglages affichés changent de largeur

    def _section_summary(self, key):
        """Summary of a folded section, next to its title ("Compartments · 2 dividers")."""
        if key == "box":
            return " × ".join(mm(getattr(self, name).value(), 0) for name in ("spin_x", "spin_y", "spin_z"))
        if key == "material":
            return format_numbers(tr("box.summary_material"), t=self.spin_thickness.value(), k=self.spin_kerf.value())
        if key == "lid":
            return tr(f"box.lid_button_{self.combo_lid.currentData()}").replace("\n", " ").lower()
        if key == "dividers":
            n = self.spin_div_x.value() + self.spin_div_y.value()
            return tr("box.summary_dividers_n").format(n=n) if n else tr("box.summary_none")
        if key == "engrave":
            parts = [tr("box.summary_decors").format(n=len(self._decors))] if self._decors else []
            if self.chk_motif.isChecked() and self.combo_lid.currentData() != "none":
                parts.append(self.combo_motif.currentText().lower())
            if self.chk_index.isChecked():
                parts.append(tr("box.summary_index"))
            return " · ".join(parts) or tr("box.summary_nothing")
        if key == "feet":
            return tr("box.summary_yes") if self.chk_feet.isChecked() else tr("box.summary_no")
        return " · ".join(picker.currentText() for picker in (self.combo_cut_layer, self.combo_engrave_layer))

    def _refresh_titles(self):
        for key, section in self.sections.items():
            title = tr(f"box.section.{key}")
            section.header.setText(title if section.is_expanded() else f"{title}  ·  {self._section_summary(key)}")

    # ------------------------------------------------------------------
    # Aperçu, calculé dans un fil à part
    # ------------------------------------------------------------------
    def _prepare_preview(self):
        """Interface thread: read the settings and return the computation to run in the preview thread."""
        params = self.params()
        key, built = repr(params), self._built

        def job():
            if built.get("key") != key:
                built.update(key=key, result=bg.build_box(params))
            return key, built["result"]
        return job

    def _show_preview(self, res, error):
        """Result of the thread (key, box), or the error of the settings, given back to the interface thread."""
        if error is not None:
            if not isinstance(error, bg.BoxError):
                raise error                       # pas une erreur de saisie : un bogue
            self._shown = (None, None)
            self._error_text = error_message(error)
            self.preview.set_error(self._error_text)
            self.view3d.set_message(self._error_text)
            self._mark_error(error)
            self.page_state.update(ready=False, import_text="")
            self._refresh_status()
            return
        key, result = res
        self._shown = (key, result)
        self._error_text = ""
        self._mark_error(None)
        self.page_state.update(ready=True, import_text=tr("box.import_n").format(n=len(result.panels)))
        self.preview.set_result(result, self._decors, not fits_bed(result, self._bed_w, self._bed_h),
                                self._decor_index)
        self._refresh_status()
        self.tabs_preview.invalidate()

    def _prepare_3d(self):
        """The 3D view, only if its tab is shown: the faces in the preview thread; the extent (fixed view when
        opening or exploding) once per box.

        Returns:
            A function for the preview thread returning (cache key, extent, faces), or None if the 3D view
            is hidden or the box out of date.
        """
        key, result = self._shown
        if result is None or not self.tabs_preview.showing_3d():
            return None
        params, open_deg, explode = self.params(), self.slider_open.value(), self.slider_explode.value() / 100.0
        if repr(params) != key:
            return None                           # réglages changés : la boîte suivante relancera la vue
        extent_key, extent = self._extent

        def job():
            nonlocal extent
            if extent_key != key:
                lists = [box_3d.build_faces(params, result, 0.0, 1.0)]
                if bg.lid_kind(params) in box_3d.OPENABLE_LIDS:
                    lists.append(box_3d.build_faces(params, result, box_3d.MAX_OPEN_DEG, 1.0))
                extent = box_3d.extent([face for faces in lists for face in faces])
            return key, extent, box_3d.build_faces(params, result, open_deg, explode)
        return job

    def _show_3d(self, res, error):
        if error is not None:
            raise error
        key, extent, faces = res
        self._extent = (key, extent)
        self._faces_key = key
        self.view3d.set_material(self.combo_material.currentData())
        self.view3d.set_faces(faces, extent)

    def preview_busy(self):
        """True while a preview is being computed.

        Returns:
            True if the 2D or 3D thread is busy.
        """
        return self._worker.busy() or self._worker3d.busy()

    def preview_result(self):
        """The box of the preview if it matches the displayed settings, otherwise None: "Import" takes it as is
        instead of computing it again.

        Returns:
            The `BoxResult`, or None.
        """
        key, result = self._shown
        return result if result is not None and key == repr(self.params()) else None

    def _refresh_status(self):
        """Footer: the error, "Computing the preview…" or "Preview up to date". Under the preview: the status line,
        the hardware to provide and the warnings.
        """
        _key, result = self._shown
        if self._error_text:
            self.page_state.update(status=self._error_text, level="error")
        elif self.pane.busy:
            self.page_state.update(status=tr("box.computing"), level="busy")
        else:
            self.page_state.update(status=tr("box.status_ok") if result is not None else "", level="")
        if result is None:
            for label in (self.pane.size_label, self.lbl_provide, self.lbl_warning):
                label.setText("")
            self.lbl_provide.hide()
            return
        W, D, H = result.outer
        fits = fits_bed(result, self._bed_w, self._bed_h)
        self.pane.size_label.setText(tr("box.status_line").format(
            w=mm(W), d=mm(D), h=mm(H), n=len(result.panels), fw=mm(result.width, 0), fh=mm(result.height, 0),
            fit=tr("box.status_fits") if fits else tr("box.status_too_big").format(bw=mm(self._bed_w, 0),
                                                                                  bh=mm(self._bed_h, 0))))
        provide = []
        if result.pin:
            count, diameter, length = result.pin
            provide.append(tr("box.provide_pin").format(n=count, d=mm(diameter), l=mm(length, 0)))
        if result.magnets:
            provide.append(tr("box.provide_magnets").format(n=result.magnets[0], d=mm(result.magnets[1])))
        self.lbl_provide.setText(tr("box.provide").format(items=" · ".join(provide)) if provide else "")
        self.lbl_provide.setVisible(bool(provide))
        warnings = [] if fits else [format_numbers(tr("box.too_big_nest_before"), bed_w=self._bed_w,
                                                   bed_h=self._bed_h)]
        warnings += [tr("box.decor_missing_face").format(face=panel_label(decor.face))
                     for decor in missing_faces(result, self._decors)]
        self.lbl_warning.setText("\n".join(warnings))

    # ------------------------------------------------------------------
    # Erreur sous le champ en cause
    # ------------------------------------------------------------------
    def _mark_error(self, error):
        """Frame the field at fault in red, write the reason under it with "Set to …" when the fix is safe, and
        unfold its section; None: no more error.

        Args:
            error: `BoxError` to show on its field, or None.
        """
        field = None
        if error is not None:
            name = ERROR_FIELDS.get(error.code)
            name = name(error.info) if callable(name) else name
            field = getattr(self, name, None) if name else None
        if self._error_field is not None and self._error_field is not field:
            self._set_error_property(self._error_field, False)
        self._error_field = field
        self._place_error_box(field)
        if field is None:
            return
        self._set_error_property(field, True)
        self.lbl_field_error.setText(self._error_text)
        self._fix = self._fix_for(field, error)
        self.btn_fix.setVisible(self._fix is not None)
        if self._fix is not None:
            self.btn_fix.setText(tr("box.fix_value").format(value=field.textFromValue(self._fix[1])
                                                            + field.suffix()))
        parent = field.parentWidget()
        while parent is not None:
            if isinstance(parent, Section):
                parent.set_expanded(True)
            parent = parent.parentWidget()

    @staticmethod
    def _set_error_property(widget, on):
        widget.setProperty("error", on)
        widget.style().unpolish(widget)          # le thème relit la propriété
        widget.style().polish(widget)

    def _place_error_box(self, field):
        """Put the error row just under the row of the field (in its form), or remove it."""
        for form in [section.form for section in self.sections.values()] + [self.fine.form,
                                                                            self.decor_editor.form]:
            if form.indexOf(self.error_box) >= 0:
                form.takeRow(self.error_box)
        self.error_box.hide()
        if field is None:
            return
        for form in [section.form for section in self.sections.values()] + [self.fine.form]:
            for row in range(form.rowCount()):
                item = form.itemAt(row, QFormLayout.ItemRole.FieldRole) or form.itemAt(
                    row, QFormLayout.ItemRole.SpanningRole)
                widget = item.widget() if item is not None else None
                if widget is not None and (widget is field or widget.isAncestorOf(field)):
                    form.insertRow(row + 1, self.error_box)
                    self.error_box.show()
                    return

    def _fix_for(self, field, error):
        """(field, value) which fixes the error, or None: the value brought back to the minimum (or maximum) at
        fault, only proposed if the box is then valid.

        Args:
            field: spin box at fault.
            error: `BoxError`, whose `info` gives value, minimum or maximum.

        Returns:
            The pair (field, value), or None.
        """
        info = error.info
        if not hasattr(field, "decimals") or ("minimum" not in info and "maximum" not in info):
            return None
        step = 10 ** -field.decimals()
        value = field.value()
        if "minimum" in info and info.get("value", -math.inf) < info["minimum"]:
            target = value + info["minimum"] - info.get("value", value)
            target = math.ceil(target / step - 1e-6) * step
        elif "maximum" in info and info.get("value", math.inf) > info["maximum"]:
            target = value - (info.get("value", value) - info["maximum"])
            target = math.floor(target / step + 1e-6) * step
        else:
            return None
        if not field.minimum() <= target <= field.maximum() or abs(target - value) < step / 2:
            return None
        key = next(k for k, name in SPINS.items() if getattr(self, name) is field)
        try:
            bg.validate(dataclasses.replace(self.params(), **{key: target}))
        except bg.BoxError:
            return None
        return field, target

    def _apply_fix(self):
        if self._fix is not None:
            field, value = self._fix
            field.setValue(value)
            self._worker.run_now()

    # ------------------------------------------------------------------
    # Décors : liste modifiable, face choisie dans la liste ou dans l'aperçu
    # ------------------------------------------------------------------
    def add_decor(self, kind):
        """"+ Text" / "+ SVG image…": a decoration on the chosen face, at once in the list.

        Args:
            kind: "text" or "svg".
        """
        decor = BoxDecor(face=self.combo_face.currentData(), kind=kind,
                         font_family=self.combo_decor_font.currentFont().family(), size_mm=10.0)
        if kind == "svg":
            path, _ = QFileDialog.getOpenFileName(self, tr("box.decor_svg_file"), "", tr("box.svg_filter"))
            if not path:
                return
            decor.svg_path = path
        self._decors.append(decor)
        self._decor_index = len(self._decors) - 1
        self._rebuild_decor_rows()
        if kind == "text":
            self._decor_rows[-1][1].setFocus()

    def remove_decor(self, index):
        """Remove the decoration `index`.

        Args:
            index: position in the list of decorations.
        """
        del self._decors[index]
        self._decor_index = min(self._decor_index, len(self._decors) - 1)
        self._rebuild_decor_rows()

    def _set_decors(self, decors):
        self._decors = list(decors)
        self._decor_index = len(self._decors) - 1
        self._rebuild_decor_rows()

    def _rebuild_decor_rows(self):
        """One row per decoration: its face, its text editable in place (or the name of the SVG), its height, ×."""
        while self.decor_rows.count():
            item = self.decor_rows.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self._decor_rows = []
        for index, decor in enumerate(self._decors):
            frame = QFrame()
            frame.setFrameShape(QFrame.Shape.StyledPanel if index == self._decor_index else QFrame.Shape.NoFrame)
            row = QHBoxLayout(frame)
            row.setContentsMargins(4, 2, 2, 2)
            face = QLabel(panel_label(decor.face))
            edit = QLineEdit(decor.text if decor.kind == "text" else os.path.basename(decor.svg_path))
            edit.setReadOnly(decor.kind == "svg")
            edit.setPlaceholderText(tr("box.decor_text_placeholder"))
            edit.setAccessibleName(tr("box.decor_text_accessible").format(face=panel_label(decor.face)))
            edit.textEdited.connect(lambda text, i=index: self._decor_text(i, text))
            edit.installEventFilter(self)
            edit.setProperty("decor", index)
            size = QLabel(mm(decor.size_mm, 0) + " mm" if decor.kind == "text" else "SVG")
            remove = QToolButton()
            remove.setIcon(palette_icon("edit-delete", self.palette()))
            remove.setToolTip(tr("box.decor_remove"))
            remove.setAccessibleName(tr("box.decor_remove"))
            remove.setAutoRaise(True)
            remove.clicked.connect(lambda _c=False, i=index: self.remove_decor(i))
            for widget in (face, edit, size, remove):
                row.addWidget(widget, 1 if widget is edit else 0)
            self.decor_rows.addWidget(frame)
            self._decor_rows.append((frame, edit, size))
        self._show_decor_editor()
        self._decors_changed()

    def eventFilter(self, obj, event):
        """The text of a decoration takes the focus: this decoration becomes that of the editor.

        Args:
            obj: watched widget.
            event: Qt event.

        Returns:
            The result of the base class filter.
        """
        if event.type() == event.Type.FocusIn and obj.property("decor") is not None:
            index = obj.property("decor")
            if index != self._decor_index:
                self._select_decor(index)
        return super().eventFilter(obj, event)

    def _select_decor(self, index):
        self._decor_index = index
        for i, (frame, _edit, _size) in enumerate(self._decor_rows):
            frame.setFrameShape(QFrame.Shape.StyledPanel if i == index else QFrame.Shape.NoFrame)
        self._show_decor_editor()
        self.preview.set_decors(self._decors, index)

    def _show_decor_editor(self):
        """The editor shows the chosen decoration (font, height, style or SVG file, offset)."""
        decor = self._decors[self._decor_index] if 0 <= self._decor_index < len(self._decors) else None
        self.decor_editor.setVisible(decor is not None)
        if decor is None:
            return
        self.decor_editor.header.setText(tr("box.decor_editor").format(face=panel_label(decor.face)))
        form = self.decor_editor.form
        for widget in self.decor_text_rows:
            form.setRowVisible(widget, decor.kind == "text")
        for widget in (self.svg_row, self.spin_decor_width):
            form.setRowVisible(widget, decor.kind == "svg")
        self._editing = True
        try:
            self.combo_face.setCurrentIndex(self.combo_face.findData(decor.face))
            self.combo_decor_font.setCurrentFont(QFont(decor.font_family))
            self.spin_decor_size.setValue(decor.size_mm)
            self.chk_decor_bold.setChecked(decor.bold)
            self.chk_decor_italic.setChecked(decor.italic)
            self.edit_decor_svg.setText(decor.svg_path)
            self.spin_decor_width.setValue(decor.width_mm)
            self.spin_decor_dx.setValue(decor.dx)
            self.spin_decor_dy.setValue(decor.dy)
        finally:
            self._editing = False

    def _current_decor(self):
        if getattr(self, "_editing", False) or not 0 <= self._decor_index < len(self._decors):
            return None
        return self._decors[self._decor_index]

    def _decor_text(self, index, text):
        self._decors[index].text = text
        self._decors_changed()

    def _decor_edited(self, *_args):
        decor = self._current_decor()
        if decor is None:
            return
        decor.font_family = self.combo_decor_font.currentFont().family()
        decor.size_mm = self.spin_decor_size.value()
        decor.bold, decor.italic = self.chk_decor_bold.isChecked(), self.chk_decor_italic.isChecked()
        decor.width_mm = self.spin_decor_width.value()
        decor.dx, decor.dy = self.spin_decor_dx.value(), self.spin_decor_dy.value()
        if decor.kind == "text":
            self._decor_rows[self._decor_index][2].setText(mm(decor.size_mm, 0) + " mm")
        self._decors_changed()

    def _face_chosen(self, *_args):
        """Face chosen in the list: that of the chosen decoration (and of the following ones)."""
        decor = self._current_decor()
        if decor is None or decor.face == self.combo_face.currentData():
            return
        decor.face = self.combo_face.currentData()
        decor.dx = decor.dy = 0.0
        self._rebuild_decor_rows()

    def _face_clicked(self, face):
        self.combo_face.setCurrentIndex(self.combo_face.findData(face))

    def _decor_moved(self, index, dx, dy):
        """Decoration dragged in the preview: its offset follows the mouse (the X / Y fields too)."""
        if index != self._decor_index:
            self._select_decor(index)
        self.spin_decor_dx.setValue(dx)
        self.spin_decor_dy.setValue(dy)

    def _decors_changed(self):
        """The decorations do not change the geometry: the preview redraws, without computation."""
        self.preview.set_decors(self._decors, self._decor_index)
        self._refresh_titles()
        if self._shown[1] is not None:
            self._refresh_status()

    def _browse_svg(self):
        decor = self._current_decor()
        if decor is None:
            return
        path, _ = QFileDialog.getOpenFileName(self, tr("box.decor_svg_file"), "", tr("box.svg_filter"))
        if path:
            decor.svg_path = path
            self.edit_decor_svg.setText(path)
            self._rebuild_decor_rows()

    def _export_png(self):
        path, _ = QFileDialog.getSaveFileName(self, tr("plate3d.export_png"), tr("box.default_png"),
                                              tr("plate3d.png_filter"))
        if path:
            if not path.lower().endswith(".png"):
                path += ".png"
            self.view3d.save_png(path)
