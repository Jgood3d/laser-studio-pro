"""Numeric fields set up in one call: bounds, decimals, step and unit set before the value, so that it is neither
clamped nor rounded by the default settings of Qt (0..99, 2 decimals).
"""
from PyQt6.QtWidgets import QDoubleSpinBox, QSpinBox


def double_spin(minimum, maximum, value, decimals=None, step=None, suffix=""):
    """QDoubleSpinBox; `decimals` and `step`: those of Qt if not given.

    Args:
        minimum: smallest value.
        maximum: largest value.
        value: initial value.
        decimals: number of decimals, None for the Qt default.
        step: increment, None for the Qt default.
        suffix: unit shown after the value.

    Returns:
        The QDoubleSpinBox.
    """
    spin = QDoubleSpinBox()
    spin.setRange(minimum, maximum)
    if decimals is not None:
        spin.setDecimals(decimals)
    if step is not None:
        spin.setSingleStep(step)
    spin.setSuffix(suffix)
    spin.setValue(value)
    return spin


def mm_spin(minimum, maximum, value, decimals=1, step=1.0):
    """Length in millimetres, one decimal by default.

    Args:
        minimum: smallest length in mm.
        maximum: largest length in mm.
        value: initial length in mm.
        decimals: number of decimals.
        step: increment in mm.

    Returns:
        The QDoubleSpinBox.
    """
    return double_spin(minimum, maximum, value, decimals, step, " mm")


def int_spin(minimum, maximum, value, suffix=""):
    """QSpinBox with its bounds, value and unit.

    Args:
        minimum: smallest value.
        maximum: largest value.
        value: initial value, truncated to an int.
        suffix: unit shown after the value.

    Returns:
        The QSpinBox.
    """
    spin = QSpinBox()
    spin.setRange(minimum, maximum)
    spin.setSuffix(suffix)
    spin.setValue(int(value))
    return spin
