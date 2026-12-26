"""Aides communes de la zone d'aperçu des outils (ui/widgets/preview_pane.py) : ZoomablePreview et PreviewPane."""
import unittest

import support  # noqa: F401

try:
    from PyQt6.QtCore import QObject, QPointF, pyqtSignal
    from PyQt6.QtGui import QShortcut
    from PyQt6.QtWidgets import QCheckBox, QToolButton, QWidget
    from laser_studio.ui.widgets import preview_pane
    from laser_studio.ui.widgets.preview_pane import PreviewPane, ZoomablePreview
except ImportError:  # PyQt6 missing
    preview_pane = None


@unittest.skipIf(preview_pane is None, "PyQt6 non importable ici")
class ZoomablePreviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        self.preview = ZoomablePreview()
        self.preview.resize(200, 100)
        self.addCleanup(self.preview.deleteLater)
        self.changes = []
        self.preview.view_changed.connect(lambda: self.changes.append(1))

    def test_zoom_is_bounded_and_fit_comes_back(self):
        self.preview.zoom_out()                                  # never smaller than the framed piece
        self.assertEqual(self.preview.zoom, 1.0)
        for _ in range(30):
            self.preview.zoom_in()
        self.assertEqual(self.preview.zoom, preview_pane.ZOOM_MAX)
        self.preview.pan = QPointF(40, 0)
        self.preview.fit()
        self.assertEqual(self.preview.zoom, 1.0)
        self.assertTrue(self.preview.pan.isNull())
        self.assertTrue(self.changes)

    def test_the_point_under_the_mouse_stays_in_place(self):
        anchor = QPointF(150, 50)                                # 50 px to the right of the centre
        self.preview.set_zoom(2.0, anchor)
        # The piece point that was under the mouse (50 px from centre at zoom 1) is still there: 2 × 50 + pan = 50
        self.assertAlmostEqual(2.0 * 50 + self.preview.pan.x(), 50)
        self.preview.set_zoom(1.0)
        self.assertTrue(self.preview.pan.isNull())


class FakeWorker(QObject):
    busy_changed = pyqtSignal(bool)


@unittest.skipIf(preview_pane is None, "PyQt6 non importable ici")
class PreviewPaneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def make(self, **kwargs):
        pane = PreviewPane(ZoomablePreview(), **kwargs)
        self.addCleanup(pane.deleteLater)
        return pane

    def test_legend_tools_and_zoom_buttons_in_the_header(self):
        pane = self.make(legend=[("#ff0000", "Découpe")], fit_tip="Cadrer")
        self.assertIn("#ff0000", pane.legend.text())
        self.assertIn("Découpe", pane.legend.text())
        check = QCheckBox("Image dessous")
        pane.add_tool(check)
        head = [pane._head.itemAt(i).widget() for i in range(pane._head.count())]
        self.assertIs(head[0], pane.legend)
        self.assertIs(head[1], check)                            # between the legend and the zoom
        buttons = [w for w in head if isinstance(w, QToolButton)]
        self.assertEqual(len(buttons), 3)
        self.assertEqual(buttons[2].toolTip(), "Cadrer")
        buttons[1].click()
        self.assertGreater(pane.preview.zoom, 1.0)
        buttons[2].click()
        self.assertEqual(pane.preview.zoom, 1.0)
        pane.set_legend([])
        self.assertEqual(pane.legend.text(), "")

    def test_zoom_shortcuts_go_to_the_given_widget(self):
        page = QWidget()
        self.addCleanup(page.deleteLater)
        self.make(shortcuts=page)
        self.assertEqual(len(page.findChildren(QShortcut)), 3)  # Ctrl++, Ctrl+=, Ctrl+-

    def test_busy_is_shown_only_when_the_computation_lasts(self):
        pane = self.make()
        worker = FakeWorker()
        pane.follow(worker)
        shown = []
        pane.busy_shown.connect(shown.append)
        worker.busy_changed.emit(True)
        worker.busy_changed.emit(False)                          # finished before the delay: "Computing…" never shown
        self.assertEqual(shown, [False])
        self.assertFalse(pane._busy_timer.isActive())
        shown.clear()
        worker.busy_changed.emit(True)
        self.assertTrue(pane._busy_timer.isActive())
        self.assertFalse(pane.busy)
        pane._busy_timer.timeout.emit()                          # the computation lasts
        self.assertTrue(pane.busy)
        worker.busy_changed.emit(False)
        self.assertEqual((shown, pane.busy), ([True, False], False))


if __name__ == "__main__":
    unittest.main()
