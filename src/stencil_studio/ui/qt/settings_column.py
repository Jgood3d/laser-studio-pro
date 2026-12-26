"""Settings column of the Qt page of Stencil Studio, built on the standard of the tools.

It uses the bricks of `plugin_ui` (`Section`, `ChoiceButtons`, `with_slider`, `Alert`): few sections open, the
others folded, and a single "Advanced settings" section gathering the advanced settings (`ADV` of the web
page) of the displayed sections.

The settings come from `spec.py` (`settings_spec.py`): one row per setting, the widget according to its type
(range: slider and field; number: field; select: choice buttons for at most 3 short options, else a list;
check: check box; text: field; color: colour button). The sections and the order of the rows are those of
`RUBRICS`.

    column = SettingsColumn(spec.load(), tr)
    column.changed.connect(lambda key, value: ...)
    column.show_mode("halftone", state)      # rows of this mode, greyed / hidden according to the other settings
    column.set_value("rot", 15)              # without emitting changed
    column.set_filter("pont")                # search: matching rows only, their sections unfolded

A modified setting shows ↺ on the right of its field (puts it back to its starting value) and its section a
"•", as in the web page (`markModified`).
"""
import unicodedata

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (QCheckBox, QColorDialog, QComboBox, QDoubleSpinBox, QHBoxLayout, QLineEdit,
                             QPushButton, QSpinBox, QToolButton, QVBoxLayout, QWidget)

from laser_studio.plugin_ui import Alert, ChoiceButtons, Section, with_slider

from ...spec import decimals

# Rubriques : (clé, titre (catalogue de la page), groupes de réglages de la page, ouverte au départ). « render »
# porte les boutons du rendu et du style (posés par la page) ; « solidity » porte aussi « thicken_necks » ; « box »
# garde tous ses réglages, avancés compris (sa rubrique est déjà repliée), et ses boutons d'import posés par la page.
RUBRICS = (
    ("image", "Image", (), True),
    ("render", "Rendering", (), True),
    ("shape", "Shape and size", ("Frame",), True),
    ("details", "Details", ("Tones", "Halftone dots", "Lines", "Low poly", "QR code", "Layers",
                            "Cut sizes and tones"), True),
    ("solidity", "Solidity", ("Cleanup and bridges",), True),
    ("subject", "Subject", ("Subject",), False),
    ("hang", "Hanging loop", ("Hanging loop",), False),
    ("text", "Text on the ring", ("Text on the ring",), False),
    ("box", "Lightbox", ("Lightbox",), False),
    ("advanced", "Advanced settings", ("Contours", "Preview and export"), False),
)
# Réglages de la page web absents de la colonne : le rendu et le style sont des boutons ; les résolutions sont
# automatiques ; l'aperçu avant export n'a plus lieu d'être (« Importer » s'annule) ; matière et rétroéclairage sont
# dans l'en-tête de l'onglet Rendu.
SKIPPED = {"output", "preset", "previewRes", "exportRes", "exp_preview", "material", "backlight", "lightcolor"}
# Réglages du cadre que la page web montre d'office et qui vont ici dans les avancés (la souris les règle sur la photo).
MORE_ADVANCED = {"free", "rot", "img_mm", "zoom"}
# Réglages propres à la version Qt (pas dans la page web) : (clé, type, libellé, défaut, rubrique, bulle d'aide).
QT_ITEMS = (
    {"k": "thicken_necks", "t": "check", "label": "Widen material links thinner than the smallest detail",
     "def": True, "rubric": "solidity",
     "tip": "Thin links of material break in the wood: they are widened to the smallest cuttable detail."},
)
SHORT_CHOICE = 14            # au-delà (caractères), un choix à 2 ou 3 options reste une liste


def normalize(text):
    """Text made comparable for the search: lower case, without accents (`norm` of the web page).

    Args:
        text: Text, or None.

    Returns:
        The normalised text.
    """
    decomposed = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


class SettingsColumn(QWidget):
    """Column of the settings, by section.

    `spec` is a `spec.Spec`; `tr(text)` translates with the catalogue of the page. Emits `changed(key, value)`.
    """

    changed = pyqtSignal(str, object)

    def __init__(self, spec, tr, parent=None):
        super().__init__(parent)
        self.spec = spec
        self.tr = tr
        self.widgets = {}                 # clé -> widget du réglage
        self.items = {}                   # clé -> description du réglage (spec ou QT_ITEMS)
        self._rows = {}                   # clé -> (formulaire, widget de la ligne)
        self._group = {}                  # clé -> groupe de la page (None : réglage de la version Qt)
        self._rubric = {}                 # clé -> rubrique
        self.resets = {}                  # clé -> bouton ↺, visible quand le réglage est modifié
        self._search_text = {}            # clé -> libellé, bulle et rubrique, normalisés pour la recherche
        self.query = ""
        self._mode, self._state = "stencil", {}
        self._expanded_before_search = None     # rubriques dépliées avant la recherche, rendues quand elle est vidée
        self._titles = {}
        self.sections = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 6, 0)
        layout.setSpacing(2)
        advanced = set(spec.advanced) | MORE_ADVANCED
        for key, title, _groups, expanded in RUBRICS:
            section = Section(tr(title), expanded)
            self.sections[key] = section
            self._titles[key] = tr(title)
            layout.addWidget(section)
        # Alertes en tête de leur rubrique : visibles sans défiler ; celle du rendu est posée par la page.
        self.alerts = {key: Alert(self.sections[key].form) for key in ("details", "solidity")}
        rubric_of = {g: key for key, _t, groups, _e in RUBRICS for g in groups}
        for group in spec.groups:
            for item in group["items"]:
                rubric = rubric_of.get(group["g"])
                if rubric is None or item["k"] in SKIPPED:
                    continue
                target = "advanced" if item["k"] in advanced and rubric != "box" else rubric
                self._add(item, target, group["g"])
        for item in QT_ITEMS:
            self._add(item, item["rubric"], None)
        layout.addStretch(1)

    # -- valeurs

    def value(self, key):
        """Value shown by a setting.

        Args:
            key: Key of the setting.

        Returns:
            The value in the unit of the computation (percentages as fractions); its type depends on the setting.
        """
        widget, item = self.widgets[key], self.items[key]
        kind = item["t"]
        if kind in ("range", "number"):
            factor = 100 if item.get("fmt") == "pct" else 1
            value = widget.value() / factor
            # champ entier d'un pourcentage (marge…) : 3 % vaut 0,03, pas 0
            return int(value) if isinstance(widget, QSpinBox) and factor == 1 else round(value, 6)
        if kind == "select":
            return widget.currentData()
        if kind == "check":
            return widget.isChecked()
        if kind == "color":
            return widget.property("color")
        return widget.text()

    def set_value(self, key, value):
        """Change the value shown by a setting without emitting `changed` (style applied, frame adjusted…).

        Args:
            key: Key of the setting; an unknown one is ignored.
            value: Value in the unit of the computation.
        """
        widget = self.widgets.get(key)
        if widget is None:
            return
        item = self.items[key]
        kind = item["t"]
        blocked = widget.blockSignals(True)
        try:
            if kind in ("range", "number"):
                factor = 100 if item.get("fmt") == "pct" else 1
                number = float(value or 0) * factor
                widget.setValue(number if isinstance(widget, QDoubleSpinBox) else round(number))
            elif kind == "select":
                widget.setCurrentIndex(max(0, widget.findData(value)))
            elif kind == "check":
                widget.setChecked(bool(value))
            elif kind == "color":
                self._set_color(widget, value or "#000000")
            else:
                widget.setText(str(value or ""))
        finally:
            widget.blockSignals(blocked)

    def show_mode(self, mode, state):
        """Show the rows of a mode, greyed or hidden according to the other settings (`spec.row_states`).

        A section without visible row disappears (except Image and Rendering, outside a search). With a search
        (`set_filter`), only the matching rows stay, and their sections unfold.

        Args:
            mode: Output mode (stencil, halftone, lines…).
            state: Settings of the page.
        """
        self._mode, self._state = mode, state
        query = normalize(self.query.strip())
        shown_groups = {g["g"] for g in self.spec.groups_for(mode)}
        disabled, hidden = self.spec.row_states(state)
        custom = state.get("aspect") == "custom" and state.get("shape") != "circle"
        visible = {key: False for key in self.sections}
        modified = {key: False for key in self.sections}
        for key, (form, row) in self._rows.items():
            group = self._group[key]
            show = (group is None or (group in shown_groups and self.spec.row_shown(key, mode))) and key not in hidden
            if key in ("custom_w", "custom_h"):
                show = show and custom                     # format personnalisé seulement
            if key == "thicken_necks":
                show = mode in ("stencil", "lowpoly")
            show = show and query in self._search_text[key]
            form.setRowVisible(row, show)
            self.widgets[key].setEnabled(key not in disabled)
            if show:
                visible[self._rubric[key]] = True
            if key in self.resets:
                changed = self.is_modified(key, state.get(key, self.items[key].get("def")))
                self.resets[key].setVisible(changed)
                self.resets[key].setEnabled(key not in disabled)     # réglage grisé : son ↺ aussi
                modified[self._rubric[key]] |= changed and show
        if query and self._expanded_before_search is None:
            self._expanded_before_search = self.expanded()
        elif not query and self._expanded_before_search is not None:
            self.set_expanded(self._expanded_before_search)
            self._expanded_before_search = None
        for key, section in self.sections.items():
            section.setVisible(visible[key] or (key in ("image", "render") and not query))
            section.set_modified(modified[key])
            if query and visible[key]:
                section.set_expanded(True)
        if "zoom" in self.widgets:                         # au-delà de 1 : seulement en placement libre ou tourné
            free = bool(state.get("free")) or float(state.get("rot") or 0) != 0
            factor = 100 if self.items["zoom"].get("fmt") == "pct" else 1
            self.widgets["zoom"].setMaximum(round((10 if free else 1) * factor))

    def set_filter(self, query):
        """Search in the settings (label, tooltip and section, case and accents ignored).

        Only the matching rows stay and their sections unfold; an empty query folds the sections back as they were
        before the search.

        Args:
            query: Searched text, "" or None to end the search.
        """
        self.query = query or ""
        self.show_mode(self._mode, self._state)

    def expanded(self):
        """Unfolded state of the sections, kept in the settings of the page.

        Returns:
            `{section key: unfolded}`; during a search, the state from before it.
        """
        if self._expanded_before_search is not None:
            return dict(self._expanded_before_search)
        return {key: section.is_expanded() for key, section in self.sections.items()}

    def set_expanded(self, states):
        """Fold or unfold the sections.

        Args:
            states: `{section key: unfolded}`, or None; unknown keys are ignored.
        """
        for key, on in (states or {}).items():
            if key in self.sections and isinstance(on, bool):
                self.sections[key].set_expanded(on)

    # -- construction

    def _add(self, item, rubric, group):
        key = item["k"]
        self.items[key] = item
        self._group[key] = group
        self._rubric[key] = rubric
        form = self.sections[rubric].form
        widget = self._widget(item)
        tip = item.get("tip") or self.spec.tips.get(key)
        field = with_slider(widget, self._scale(item)) if item["t"] == "range" else widget
        row = QWidget()                          # le champ et son ↺ (réglage modifié : le remettre)
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.setSpacing(2)
        line.addWidget(field, 1)
        reset = self._reset_button(key)
        if reset is not None:
            line.addWidget(reset)
        if item["t"] == "check":
            widget.setText(self.tr(item.get("label", key)))
            form.addRow(row)
        else:
            form.addRow(self.tr(item.get("label", key)), row)
            label = form.labelForField(row)
            if label is not None:
                label.setWordWrap(True)
                if tip:
                    label.setToolTip(self.tr(tip))
        if tip:
            widget.setToolTip(self.tr(tip))
        self._search_text[key] = normalize(" ".join((self.tr(item.get("label", key)), self.tr(tip or ""),
                                                     self._titles[rubric])))
        self.widgets[key] = widget
        self._rows[key] = (form, row)

    def _reset_button(self, key):
        """↺ of the setting `key` (none for `no_reset`): shown only when the setting is modified."""
        if key in self.spec.no_reset:
            return None
        button = QToolButton()
        button.setText("\u21BA")
        button.setAutoRaise(True)
        button.setToolTip(self.tr("Reset this setting"))
        button.setAccessibleName(button.toolTip())
        policy = button.sizePolicy()
        policy.setRetainSizeWhenHidden(True)        # la ligne ne bouge pas quand ↺ apparaît
        button.setSizePolicy(policy)
        button.setVisible(False)
        button.clicked.connect(lambda _c=False, k=key: self._reset(k))
        self.resets[key] = button
        return button

    def _reset(self, key):
        self.set_value(key, self.items[key].get("def"))
        self.changed.emit(key, self.value(key))

    def is_modified(self, key, value):
        """Tell whether a setting differs from its starting value (`isMod` of the web page).

        Args:
            key: Key of the setting.
            value: Current value.

        Returns:
            True if modified.
        """
        if self._group[key] is not None:
            return self.spec.is_modified(key, value)
        return value != self.items[key].get("def")              # réglage propre à la version Qt

    @staticmethod
    def _scale(item):
        """Slider steps per unit of the field."""
        step = float(item.get("step", 1) or 1) * (100 if item.get("fmt") == "pct" else 1)
        return max(1, round(1 / step)) if step < 1 else 1

    def _widget(self, item):
        kind, key = item["t"], item["k"]
        if kind in ("range", "number"):
            factor = 100 if item.get("fmt") == "pct" else 1
            step = float(item.get("step", 1) or 1) * factor
            places = decimals(step) if kind == "range" else max(decimals(step), 1)
            if places == 0 and kind == "range":
                widget = QSpinBox()
                widget.setRange(round(float(item.get("min", 0)) * factor), round(float(item.get("max", 100)) * factor))
                widget.setSingleStep(max(1, round(step)))
            else:
                widget = QDoubleSpinBox()
                widget.setDecimals(places)
                widget.setRange(float(item.get("min", -1e9)) * factor, float(item.get("max", 1e9)) * factor)
                widget.setSingleStep(step)
            unit = {"mm": "mm", "pct": "%"}.get(item.get("fmt"), item.get("unit", ""))
            if unit:
                widget.setSuffix(f" {unit}")
            self.items[key] = item
            self.set_value_widget(widget, item)
            widget.valueChanged.connect(lambda _v, k=key: self.changed.emit(k, self.value(k)))
        elif kind == "select":
            opts = item.get("opts", [])
            labels = [self.tr(label) for _value, label in opts]
            if len(opts) <= 3 and max(map(len, labels or [""])) <= SHORT_CHOICE:
                widget = ChoiceButtons(columns=len(opts))
            else:
                widget = QComboBox()
                widget.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
                widget.setMinimumContentsLength(8)
            for (value, _label), text in zip(opts, labels):
                widget.addItem(text, value)
            widget.setCurrentIndex(max(0, widget.findData(item.get("def"))))
            widget.currentIndexChanged.connect(lambda _i, k=key: self.changed.emit(k, self.value(k)))
        elif kind == "check":
            widget = QCheckBox()
            widget.setChecked(bool(item.get("def")))
            widget.toggled.connect(lambda v, k=key: self.changed.emit(k, v))
        elif kind == "color":
            widget = QPushButton()
            self._set_color(widget, item.get("def") or "#000000")
            widget.clicked.connect(lambda _c=False, k=key, w=widget: self._pick_color(k, w))
        else:
            widget = QLineEdit(str(item.get("def") or ""))
            if item.get("maxlen"):
                widget.setMaxLength(int(item["maxlen"]))
            widget.editingFinished.connect(lambda k=key, w=widget: self.changed.emit(k, w.text()))
        return widget

    @staticmethod
    def set_value_widget(widget, item):
        """Put a numeric field on the default value of its setting.

        Args:
            widget: `QSpinBox` or `QDoubleSpinBox`.
            item: Description of the setting (`def`, `fmt`).
        """
        factor = 100 if item.get("fmt") == "pct" else 1
        number = float(item.get("def") or 0) * factor
        widget.setValue(number if isinstance(widget, QDoubleSpinBox) else round(number))

    @staticmethod
    def _set_color(button, color):
        button.setProperty("color", color)
        button.setText(color)
        button.setStyleSheet(f"background-color: {color};")

    def _pick_color(self, key, button):
        color = QColorDialog.getColor(QColor(button.property("color")), self)
        if color.isValid():
            self._set_color(button, color.name())
            self.changed.emit(key, color.name())
