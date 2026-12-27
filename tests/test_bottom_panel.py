"""Panneau du bas (ui/app/bottom_panel.py) : onglets, repli et dépliage, hauteur rendue ; replié à
chaque démarrage (graveur pas encore connecté), rien de mémorisé."""
import unittest

import support  # noqa: F401

try:
    from PyQt6.QtCore import Qt
    from PyQt6.QtWidgets import QLabel, QSplitter
    from job_fakes import memory_preferences
    from laser_studio.ui.app.bottom_panel import BottomPanel
except ImportError:  # PyQt6 missing
    BottomPanel = None


@unittest.skipIf(BottomPanel is None, "PyQt6 non importable ici")
class BottomPanelTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.stored = memory_preferences(self)["UIConfig"].values
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.addCleanup(self.splitter.deleteLater)
        self.splitter.addWidget(QLabel("onglets"))
        self.panel = BottomPanel([("machine", "Graveur", QLabel("m")), ("gcode", "G-code", QLabel("g"))],
                                 self.splitter)
        self.splitter.addWidget(self.panel)
        self.splitter.resize(400, 600)
        self.splitter.show()

    def test_collapsed_at_start_and_tabs_open_their_page(self):
        self.assertTrue(self.panel.is_collapsed())
        self.assertTrue(self.panel.stack.isHidden())
        self.assertEqual(self.stored, {})                                 # nothing written at start
        self.panel.show_page("gcode")
        self.assertFalse(self.panel.is_collapsed())
        self.assertEqual(self.panel.stack.currentIndex(), 1)
        self.assertEqual(self.stored, {})                                 # at the next start: folded

    def test_collapsed_before_the_window_is_shown_leaves_the_tabs_visible(self):
        # Bug: folded at construction, when the splitter has no size yet, the panel set the
        # tabs to 0, and a QSplitter keeps an area at 0 folded: empty window at startup.
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.addCleanup(splitter.deleteLater)
        splitter.addWidget(QLabel("onglets"))
        panel = BottomPanel([("machine", "Graveur", QLabel("m"))], splitter)
        splitter.addWidget(panel)
        self.app.processEvents()                                          # folding before showing
        splitter.resize(400, 600)
        splitter.show()
        self.app.processEvents()
        self.assertTrue(panel.is_collapsed())
        self.assertGreater(splitter.sizes()[0], 500)
        self.assertFalse(splitter.isCollapsible(0))

    def test_expanding_gives_back_the_height_it_had(self):
        self.panel.set_collapsed(False)
        self.splitter.setSizes([350, 250])
        self.app.processEvents()
        expanded = self.splitter.sizes()
        self.panel.toggle()                                               # folded: its tab bar alone
        self.assertLessEqual(self.panel.maximumHeight(), self.panel.header.sizeHint().height())
        self.assertEqual(self.panel.expanded_sizes, expanded)
        self.app.processEvents()
        self.assertEqual(self.splitter.sizes()[1], self.panel.header.sizeHint().height())   # space given back
        self.panel.toggle()
        self.app.processEvents()
        self.assertEqual(self.splitter.sizes(), expanded)


if __name__ == "__main__":
    unittest.main()
