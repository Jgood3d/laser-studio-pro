"""Champs numériques réglés en un appel : bornes, décimales, pas et unité posés avant la valeur, pour qu'elle ne
soit ni bornée ni arrondie par les réglages par défaut de Qt (0..99, 2 décimales)."""
from PyQt6.QtWidgets import QDoubleSpinBox, QSpinBox


def double_spin(minimum, maximum, value, decimals=None, step=None, suffix=""):
    """QDoubleSpinBox ; `decimals` et `step` : ceux de Qt s'ils ne sont pas donnés."""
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
    """Longueur en millimètres, une décimale par défaut."""
    return double_spin(minimum, maximum, value, decimals, step, " mm")


def int_spin(minimum, maximum, value, suffix=""):
    spin = QSpinBox()
    spin.setRange(minimum, maximum)
    spin.setSuffix(suffix)
    spin.setValue(int(value))
    return spin
