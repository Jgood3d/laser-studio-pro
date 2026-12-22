"""Onglet « Calques » (LayersTab) : relais du signal et accès aux calques."""
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))

try:
    from PyQt6.QtWidgets import QApplication, QLineEdit
    from laser_studio.ui.tabs.layers import LayersTab
    from laser_studio.models.layers import LayersModel
except ImportError:  # PyQt6 manquant
    LayersTab = None


@unittest.skipIf(LayersTab is None, "PyQt6 non importable ici")
class LayersTabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        manager = LayersModel()
        tab = LayersTab(manager, focal_getter=lambda: 0.1)
        self.addCleanup(tab.deleteLater)
        return tab, manager

    def test_editing_a_layer_emits_layers_changed(self):
        tab, manager = self.make()
        manager.add_layer()                            # calque ajouté : nom modifiable
        tab.refresh()
        received = []
        tab.layers_changed.connect(lambda: received.append(manager.layers[3].name))
        edit = tab.layer_widget.table.cellWidget(3, 1)
        edit.setText("Mon calque")
        edit.textEdited.emit("Mon calque")
        edit.editingFinished.emit()
        self.assertIn("Mon calque", received)

    def test_layer_buttons_sit_between_the_table_and_the_panel(self):
        tab, _manager = self.make()
        tab.resize(1366, 600)
        tab.show()
        self.addCleanup(tab.hide)
        self.app.processEvents()
        widget = tab.layer_widget
        table, bar, panel = widget.table.geometry(), tab.actions_toolbar.geometry(), widget.details.geometry()
        self.assertIs(tab.actions_toolbar.parentWidget(), widget)
        self.assertLess(bar.left() - table.right(), 12)
        self.assertLessEqual(bar.right(), panel.left())
        self.assertLess(bar.top() - table.top(), 12)                    # en haut, à côté des premières lignes

    def test_focal_getter_is_shared_with_the_layer_list(self):
        tab, _ = self.make()
        self.assertEqual(tab.focal_getter(), 0.1)
        self.assertIs(tab.layer_widget.focal_getter, tab.focal_getter)

    def test_refresh_follows_the_layer_manager(self):
        tab, manager = self.make()
        count = len(tab.layer_widget.findChildren(QLineEdit))
        manager.add_layer()
        tab.refresh()
        self.app.processEvents()
        self.assertGreater(len(tab.layer_widget.findChildren(QLineEdit)), count)


if __name__ == "__main__":
    unittest.main()
