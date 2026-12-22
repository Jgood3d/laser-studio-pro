"""Champs et libellés calés par le style du thème (ui/app/theme.py, _ThemeStyle.polish) : le libellé d'un formulaire
se centre sur son champ, les chiffres d'un champ numérique ont la même marge que le texte des autres champs."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    from PyQt6.QtWidgets import QApplication, QComboBox, QDoubleSpinBox, QFormLayout, QLineEdit, QWidget
    from laser_studio.ui.app.theme import SPIN_TEXT_MARGIN, apply_app_theme
except ImportError:  # PyQt6 manquant
    QApplication = None


@unittest.skipIf(QApplication is None, "PyQt6 non importable ici")
class FormAlignmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        apply_app_theme(cls.app, "clair")

    def test_form_labels_are_centred_on_their_field(self):
        window = QWidget()
        self.addCleanup(window.deleteLater)
        form = QFormLayout(window)
        spin, combo = QDoubleSpinBox(), QComboBox()
        form.addRow("Vitesse :", spin)
        form.addRow("Calque :", combo)
        window.show()
        self.app.processEvents()
        for row, field in enumerate((spin, combo)):
            label = form.itemAt(row, QFormLayout.ItemRole.LabelRole).widget()
            self.assertEqual(label.geometry().center().y(), field.geometry().center().y(), label.text())
        self.assertEqual(spin.findChild(QLineEdit).textMargins().left(), SPIN_TEXT_MARGIN)


if __name__ == "__main__":
    unittest.main()
