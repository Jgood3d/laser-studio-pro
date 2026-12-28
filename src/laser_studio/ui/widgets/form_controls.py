"""Bricks of the settings windows (generators): foldable section, choice as buttons side by side, slider linked to a
numeric field, alert under a heading, font + Bold + Italic row, Plan / 3D tabs. Lent to plugins by plugin_ui.
"""
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import (QButtonGroup, QCheckBox, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel,
                             QPushButton, QSlider, QSpinBox, QTabWidget, QToolButton, QVBoxLayout, QWidget)

from laser_studio.i18n import tr
from laser_studio.ui.fonts import TEXT_FONT
from laser_studio.ui.widgets.font_combo import FontComboBox

SPIN_WIDTH = 104             # field to the right of a slider (px)
MODIFIED_MARK = "  \u2022"   # after the title of a section with a modified setting


class Section(QWidget):
    """Clickable title (arrow) above a form `form`; folded, only the title row remains."""

    toggled = pyqtSignal(bool)                  # True: unfolded

    def __init__(self, title, expanded=True, parent=None):
        super().__init__(parent)
        self.header = QToolButton()
        self.header.setText(title)
        self.header.setAutoRaise(True)
        self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        font = self.header.font()
        font.setBold(True)
        self.header.setFont(font)
        self.body = QWidget()
        self.form = QFormLayout(self.body)
        self.form.setContentsMargins(18, 0, 0, 2)
        self.form.setVerticalSpacing(3)
        col = QVBoxLayout(self)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        col.addWidget(self.header)
        col.addWidget(self.body)
        self._expanded = None
        self.header.clicked.connect(lambda: self.set_expanded(not self._expanded))
        self.set_expanded(expanded)

    def is_expanded(self) -> bool:
        """True if the section is unfolded.

        Returns:
            True if the section is unfolded.
        """
        return self._expanded

    def set_expanded(self, expanded):
        """Fold or unfold the section.

        Args:
            expanded: True to unfold, `toggled` being emitted only on a change.
        """
        if expanded == self._expanded:
            return
        self._expanded = expanded
        self.header.setArrowType(Qt.ArrowType.DownArrow if expanded else Qt.ArrowType.RightArrow)
        self.body.setVisible(expanded)
        self.toggled.emit(expanded)

    def set_modified(self, modified):
        """Adds « • » after the title when one of the section's settings differs from its starting value, removes it
        otherwise (optional: a tool that never calls it keeps a plain title).

        Args:
            modified: True if a setting of the section differs from its starting value.
        """
        title = self.header.text().removesuffix(MODIFIED_MARK)
        self.header.setText(title + MODIFIED_MARK if modified else title)


class ChoiceButtons(QWidget):
    """Exclusive choice as buttons side by side (instead of a drop-down list), read like a QComboBox: `addItem(text,
    data, tooltip)`, `currentData()`, `findData()`, `setCurrentIndex()`, `currentIndexChanged`. `columns`:
    buttons in a grid of this width, which take the whole row (lids of the box); 0: a single row, on the left.
    """

    currentIndexChanged = pyqtSignal(int)

    def __init__(self, parent=None, columns=0):
        super().__init__(parent)
        self._data = []
        self._columns = columns
        self._group = QButtonGroup(self)
        self._group.idToggled.connect(lambda index, checked: checked and self.currentIndexChanged.emit(index))
        if columns:
            self._row = QGridLayout(self)
            self._row.setSpacing(4)
        else:
            self._row = QHBoxLayout(self)
            self._row.setSpacing(0)
            self._row.addStretch(1)
        self._row.setContentsMargins(0, 0, 0, 0)

    def addItem(self, text, data, tip=""):
        """Add a choice.

        Args:
            text: label of the button.
            data: value returned by currentData().
            tip: tooltip.
        """
        button = QPushButton()                  # QPushButton: the theme colours the checked one
        button.setText(text)
        button.setToolTip(tip)
        button.setCheckable(True)
        self._group.addButton(button, len(self._data))
        if self._columns:
            self._row.addWidget(button, len(self._data) // self._columns, len(self._data) % self._columns)
        else:
            self._row.insertWidget(len(self._data), button)
        self._data.append(data)
        if len(self._data) == 1:
            button.setChecked(True)

    def set_columns(self, columns):
        """Rearrange the buttons of a grid (`columns` given at creation) on another number of columns.

        Args:
            columns: buttons per row, at least 1.
        """
        if columns == self._columns or not self._columns:
            return
        self._columns = columns
        for index in range(len(self._data)):
            button = self._group.button(index)
            self._row.removeWidget(button)
            self._row.addWidget(button, index // columns, index % columns)

    def natural_width(self):
        """Width of the buttons side by side on one row, whole labels.

        Returns:
            The width in px.
        """
        return (sum(button.sizeHint().width() for button in self._group.buttons())
                + self._row.spacing() * max(0, len(self._data) - 1))

    def count(self):
        """Number of choices.

        Returns:
            The number of choices.
        """
        return len(self._data)

    def currentIndex(self):
        """Index of the checked choice.

        Returns:
            The index of the checked choice, -1 if there is none.
        """
        return self._group.checkedId()

    def currentData(self):
        """Data of the checked choice, or None.

        Returns:
            The data of the checked choice, or None.
        """
        index = self.currentIndex()
        return self._data[index] if 0 <= index < len(self._data) else None

    def findData(self, data):
        """Index of the choice holding `data`, or -1.

        Args:
            data: value to look for.

        Returns:
            The index of the choice, or -1.
        """
        return self._data.index(data) if data in self._data else -1

    def setCurrentIndex(self, index):
        """Check the choice `index`.

        Args:
            index: index of the choice, ignored if it does not exist.
        """
        button = self._group.button(index)
        if button is not None:
            button.setChecked(True)

    def button(self, index):
        """Button number `index` (tooltip, accessible name…), or None.

        Args:
            index: index of the choice.

        Returns:
            The button, or None.
        """
        return self._group.button(index)


def with_slider(spin, scale=10):
    """Slider + field on one row, for a setting adjusted by eye. The field remains the value read (the slider
    follows and sets it); `scale`: notches of the slider per unit of the field (10 for one decimal).

    Args:
        spin: spin box whose value remains the one read.
        scale: slider notches per unit of the field.

    Returns:
        The row widget holding the slider and the field.
    """
    slider = QSlider(Qt.Orientation.Horizontal)
    slider.setRange(round(spin.minimum() * scale), round(spin.maximum() * scale))
    slider.setValue(round(spin.value() * scale))
    slider.setMinimumWidth(80)
    # No loop: a setValue to the same value emits nothing. A QSpinBox (integers) refuses a float.
    integer = isinstance(spin, QSpinBox)
    slider.valueChanged.connect(lambda v: spin.setValue(round(v / scale) if integer else v / scale))
    spin.valueChanged.connect(lambda v: slider.setValue(round(v * scale)))
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(slider, 1)
    layout.addWidget(spin)
    spin.setFixedWidth(SPIN_WIDTH)              # sliders of the same length from one row to the next
    return row


class Alert(QFrame):
    """Alert under a heading: what is wrong (theme amber) and, when the fix is simple, the button which does it.
    Full width row of the form `form`, hidden without alert.
    """

    def __init__(self, form):
        super().__init__()
        self.setFrameShape(QFrame.Shape.StyledPanel)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 4, 6, 4)
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.label.setProperty("warning", True)
        self.button = QPushButton()
        self._fix = None
        self.button.clicked.connect(lambda: self._fix and self._fix())
        layout.addWidget(self.label)
        layout.addWidget(self.button, 0, Qt.AlignmentFlag.AlignRight)
        self._form = form
        form.addRow(self)
        self.show_alert([])

    def show_alert(self, lines, fix=None):
        """`lines`: texts of the alert ([]: hidden); `fix`: (button text, function) or None.

        Args:
            lines: texts of the alert, empty to hide it.
            fix: (button text, function) offering a correction, or None.
        """
        self.label.setText("\n".join(lines))
        self._fix = fix[1] if fix else None
        self.button.setText(fix[0] if fix else "")
        self.button.setVisible(fix is not None)
        self._form.setRowVisible(self, bool(lines))


def has_italic(family):
    """True if the font has an italic (or oblique) style: otherwise Qt would slant the letters by hand.

    Args:
        family: font family name.

    Returns:
        True if the family has an italic or oblique style.
    """
    return any("italic" in style.lower() or "oblique" in style.lower() for style in QFontDatabase.styles(family))


class FontRow(QWidget):
    """Font + "Bold" + "Italic" on one form row. Settings kept under the keys "font", "bold" and "italic"
    (`settings()`, `set_settings()`). "Italic" is greyed out when the font has no italic: it remains ticked in
    the settings, but `value()` no longer gives it. `changed`: one of the three has changed.
    """

    changed = pyqtSignal()

    def __init__(self, saved=None, parent=None):
        super().__init__(parent)
        self.combo = FontComboBox()
        self.bold = QCheckBox(tr("vector.dlg.bold"))
        self.italic = QCheckBox(tr("vector.dlg.italic"))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self.combo, 1)
        row.addWidget(self.bold)
        row.addWidget(self.italic)
        self.set_settings(saved or {})
        self.combo.currentFontChanged.connect(self._update_italic)
        self.combo.currentFontChanged.connect(self.changed)
        self.bold.toggled.connect(self.changed)
        self.italic.toggled.connect(self.changed)

    def value(self):
        """(family, bold, italic) to draw the text.

        Returns:
            The tuple (family, bold, italic), italic False if the font has none.
        """
        return (self.combo.currentFont().family(), self.bold.isChecked(),
                self.italic.isChecked() and self.italic.isEnabled())

    def settings(self):
        """Settings of the row, to remember.

        Returns:
            Dictionary with "font", "bold" and "italic".
        """
        return {"font": self.combo.currentFont().family(), "bold": self.bold.isChecked(),
                "italic": self.italic.isChecked()}

    def set_settings(self, saved):
        """Copy the settings (missing keys: font of the project, bold, no italic), without emitting `changed` for
        each field: a single `changed` at the end.

        Args:
            saved: dictionary written by settings(), missing keys taking their default.
        """
        for widget in (self.combo, self.bold, self.italic):
            widget.blockSignals(True)
        self.combo.setCurrentFont(QFont(saved.get("font") or TEXT_FONT))
        self.bold.setChecked(bool(saved.get("bold", True)))
        self.italic.setChecked(bool(saved.get("italic", False)))
        for widget in (self.combo, self.bold, self.italic):
            widget.blockSignals(False)
        self._update_italic()
        self.changed.emit()

    def _update_italic(self, *_args):
        available = has_italic(self.combo.currentFont().family())
        self.italic.setEnabled(available)
        self.italic.setToolTip("" if available else tr("vector.dlg.italic_none"))


class PlanAnd3DTabs(QTabWidget):
    """"Plan" and "3D" tabs of a preview. The 3D view is only built (`build_3d()`) when its tab is shown: after
    `invalidate()` (the plan has changed), it is rebuilt at once if it is being looked at, otherwise when the tab
    is opened. Other tabs may follow (`addTab`).
    """

    def __init__(self, plan, view_3d, build_3d, parent=None):
        super().__init__(parent)
        self.plan, self.view_3d = plan, view_3d
        self._build_3d = build_3d
        self._dirty = True
        self.addTab(plan, tr("plate3d.tab_plan"))
        self.addTab(view_3d, tr("plate3d.tab_3d"))
        self.currentChanged.connect(self._build_if_needed)

    def showing_3d(self):
        """True if the 3D tab is shown.

        Returns:
            True if the 3D tab is shown.
        """
        return self.currentWidget() is self.view_3d

    def invalidate(self):
        """The plan has changed: the 3D view must be rebuilt."""
        self._dirty = True
        self._build_if_needed()

    def _build_if_needed(self, *_args):
        if self._dirty and self.showing_3d():
            self._dirty = False
            self._build_3d()
