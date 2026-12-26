"""Binding of an interface field to a setting of a model (models/settings.py), in both directions.

    bind(page.focal_spin, machine, "focal")

- input in the field -> `model.update(focal=...)`;
- setting modified in the model (profile, project, code) -> field updated.

No endless loop: the model only emits if the value really changes, and the field is only rewritten if it shows
something else. The signals of the field itself (valueChanged, toggled…) are still emitted, for those subscribed
to them.
"""
from PyQt6.QtGui import QAction
from PyQt6.QtWidgets import (QAbstractSlider, QAbstractSpinBox, QCheckBox, QComboBox,
                             QDoubleSpinBox, QLineEdit, QPlainTextEdit, QSpinBox, QTextEdit)

from laser_studio.ui.widgets.form_controls import ChoiceButtons


def _accessors(widget):
    """(read, write, change signal) according to the type of the field."""
    if isinstance(widget, (QSpinBox, QDoubleSpinBox)):
        return widget.value, widget.setValue, widget.valueChanged
    if isinstance(widget, QAbstractSlider):
        return widget.value, widget.setValue, widget.valueChanged
    if isinstance(widget, (QCheckBox, QAction)):
        return widget.isChecked, widget.setChecked, widget.toggled
    if isinstance(widget, (QComboBox, ChoiceButtons)):
        return widget.currentIndex, widget.setCurrentIndex, widget.currentIndexChanged
    if isinstance(widget, QLineEdit):
        return widget.text, widget.setText, widget.textChanged
    if isinstance(widget, (QTextEdit, QPlainTextEdit)):
        return widget.toPlainText, widget.setPlainText, widget.textChanged
    raise TypeError(f"Champ non pris en charge : {type(widget).__name__}")


def bind(widget, model, field, to_widget=None, from_widget=None):
    """Bind `widget` to the setting `field` of `model`.

    `to_widget(model value)` / `from_widget(field value)`: optional conversions (e.g. code "M4" <-> list index).
    The field takes the value of the model at once.

    Args:
        widget: input widget to keep in step with the setting.
        model: settings model with get(), update() and a `changed` signal.
        field: name of the setting.
        to_widget: converts a model value to a widget value, None for no conversion.
        from_widget: converts a widget value to a model value, None for no conversion.
    """
    read, write, signal = _accessors(widget)
    to_widget = to_widget or (lambda v: v)
    from_widget = from_widget or (lambda v: v)

    def push_to_model(*_args):
        model.update(**{field: from_widget(read())})

    def pull_from_model(changes):
        if field in changes:
            value = to_widget(changes[field])
            if read() != value:
                write(value)

    signal.connect(push_to_model)
    model.changed.connect(pull_from_model)
    value = to_widget(model.get(field))
    if read() != value:
        write(value)
    # Une valeur que le champ ne peut pas afficher (hors bornes, trop de
    # décimales) : le modèle reprend celle que le champ affiche vraiment.
    if isinstance(widget, QAbstractSpinBox) and from_widget(read()) != model.get(field):
        push_to_model()
