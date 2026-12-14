"""Loupes « + » et « − » de la « Visualisation 2D G-Code » (boutons et Ctrl++ / Ctrl+-), icônes des
actions d'image."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.machine.job_position import JobPositionBox
    from laser_studio.ui.tabs.preview_2d import Preview2DTab
except ImportError:  # PyQt6 / pyqtgraph manquants
    Preview2DTab = None


@unittest.skipIf(Preview2DTab is None, "PyQt6 non importable ici")
class ZoomButtonsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_preview_zooms_the_plot(self):
        tab = Preview2DTab(JobPositionBox())
        self.addCleanup(tab.deleteLater)
        box = tab.plot_widget.getViewBox()
        box.setRange(xRange=(0, 100), yRange=(0, 100), padding=0)
        width = box.viewRange()[0][1] - box.viewRange()[0][0]
        # Loupes dans la barre verticale contre la colonne de droite, puis « Simuler » après un séparateur.
        actions = tab.options_toolbar.actions()
        self.assertEqual(actions[:2], [tab.zoom_in_action, tab.zoom_out_action])
        self.assertTrue(actions[2].isSeparator())
        self.assertIs(actions[3], tab.simulate_action)
        tab.zoom_in_action.trigger()
        self.assertLess(box.viewRange()[0][1] - box.viewRange()[0][0], width)
        tab.zoom_out_action.trigger()
        self.assertAlmostEqual(box.viewRange()[0][1] - box.viewRange()[0][0], width, places=3)


@unittest.skipIf(Preview2DTab is None, "PyQt6 non importable ici")
class ImageActionIconsTests(unittest.TestCase):
    """Actions d'image : mêmes icônes que l'éditeur vectoriel (Breeze dans la couleur du thème)."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    @staticmethod
    def _pixels(icon):
        return icon.pixmap(22, 22).toImage()

    def test_image_actions_use_the_theme_icons(self):
        from laser_studio.ui.app.menu.actions import AppActions
        from laser_studio.ui.utils import palette_icon
        actions = AppActions()
        for action, name in ((actions.image_delete, "edit-delete"),
                             (actions.image_rotate_right, "object-rotate-right")):
            self.assertEqual(self._pixels(action.icon()), self._pixels(palette_icon(name, QApplication.palette())),
                             name)


if __name__ == "__main__":
    unittest.main()
