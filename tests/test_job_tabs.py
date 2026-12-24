"""Onglets Aperçu 2D, Console et File d'attente : signaux et état."""

import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))

try:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QWheelEvent
    from PyQt6.QtWidgets import QApplication, QGroupBox, QLabel, QPlainTextEdit, QPushButton
    from laser_studio.i18n import tr
    from laser_studio.ui.tabs.console import ConsoleTab
    from laser_studio.ui.tabs.job_queue import JobQueueTab
    from laser_studio.ui.tabs.preview_2d import Preview2DTab
except ImportError:  # PyQt6, pyqtgraph... manquants
    ConsoleTab = None


def record(signal):
    received = []
    signal.connect(lambda *args: received.append(args))
    return received


class _TabTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self, cls, *args):
        tab = cls(*args)
        self.addCleanup(tab.deleteLater)
        return tab


@unittest.skipIf(ConsoleTab is None, "PyQt6 non importable ici")
class Preview2DTabTests(_TabTest):
    def test_display_options_ask_for_a_redraw(self):
        tab = self.make(Preview2DTab, QGroupBox("Position"))
        received = record(tab.display_options_changed)
        for check in (
            tab.flip_check,
            tab.negative_check,
            tab.hide_rapid_check,
        ):
            check.toggle()
        self.assertEqual(len(received), 3)
        tab.optimize_path_check.toggle()  # prochaine génération seulement
        self.assertEqual(len(received), 3)

    def test_empty_bed_says_what_to_do_in_the_theme_colour(self):
        """Plateau vide : le conseil au milieu du plateau (pas sous l'axe), dans la couleur des textes du canevas ;
        il revient quand le G-Code est effacé (« Nouveau »)."""
        from laser_studio.ui.app.theme import theme_color
        tab = self.make(Preview2DTab, QGroupBox("Position"))
        tab.set_bed(300, 200)
        color = theme_color("canvas_label", "#cccccc").name()
        self.assertIn(color, tab.info_text_item.toHtml())
        self.assertEqual((tab.info_text_item.pos().x(), tab.info_text_item.pos().y()), (150, 100))
        tab.show_gcode("G0 X0 Y0\nG1 X10 Y10 S100\n")
        self.assertNotIn(tab.info_text_item, tab.plot_widget.getPlotItem().items)
        self.assertFalse(tab.legend_label.isHidden())             # la légende, dans la colonne de droite
        tab.clear_gcode()
        self.assertTrue(tab.legend_label.isHidden())
        self.assertIn(tr("ui.plot_empty_state"), tab.info_text_item.toPlainText())
        self.assertIs(tab.info_text_item.getViewBox(), tab.plot_widget.getPlotItem().vb)
        self.assertEqual((tab.info_text_item.pos().x(), tab.info_text_item.pos().y()), (150, 100))

    def test_negative_preview_is_off_by_default(self):
        """Aperçu réaliste par défaut : le négatif inversait zones gravées et non gravées."""
        tab = self.make(Preview2DTab, QGroupBox("Position"))
        self.assertFalse(tab.negative_check.isChecked())
        self.assertTrue(tab.hide_rapid_check.isChecked())

    def test_click_is_emitted_in_bed_millimetres(self):
        tab = self.make(Preview2DTab, QGroupBox("Position"))
        tab.resize(400, 300)
        tab.show()
        view_box = tab.plot_widget.getPlotItem().vb
        view_box.setRange(xRange=(0, 100), yRange=(0, 100), padding=0)
        scene_pos = view_box.mapViewToScene(QPointF(40.0, 25.0))

        class Click:
            def scenePos(self):
                return scene_pos

        received = record(tab.plot_clicked)
        tab.plot_widget.scene().sigMouseClicked.emit(Click())
        ((x, y),) = received
        self.assertAlmostEqual(x, 40.0, places=3)
        self.assertAlmostEqual(y, 25.0, places=3)

    def test_no_toolbar_above_the_preview(self):
        # Plus de bandeau : une barre verticale (loupes) contre la colonne de droite, le plein écran dans la
        # barre principale ; la colonne de droite ne touche pas la poignée du séparateur.
        from PyQt6.QtWidgets import QToolBar
        from laser_studio.ui.tabs.preview_2d.tab import SIDE_PANEL_LEFT_MARGIN
        tab = self.make(Preview2DTab, QGroupBox("Position"))
        self.assertEqual(tab.findChildren(QToolBar), [tab.options_toolbar])
        self.assertEqual(tab.options_toolbar.orientation(), Qt.Orientation.Vertical)
        self.assertFalse(hasattr(tab, "fullscreen_requested"))
        self.assertGreater(SIDE_PANEL_LEFT_MARGIN, 0)
        self.assertEqual(tab.side_panel.layout().contentsMargins().left(), SIDE_PANEL_LEFT_MARGIN)


@unittest.skipIf(ConsoleTab is None, "PyQt6 non importable ici")
class ConsoleTabTests(_TabTest):
    def test_no_stats_nor_export_buttons_left(self):
        # Statistiques : panneau machine ; export : menu Fichier.
        tab = self.make(ConsoleTab)
        self.assertEqual(tab.findChildren(QPushButton), [])
        self.assertFalse(hasattr(tab, "set_stats"))

    def test_a_big_gcode_fills_the_console_in_the_background(self):
        # 500 000 lignes d'un coup figeaient l'interface près d'une seconde : paquets, lecture seule pendant ce
        # temps, et gcode() déjà complet (envoi, export, file d'attente).
        tab = self.make(ConsoleTab)
        text = "\n".join(f"G1 X{i} S10" for i in range(40_000)) + "\n"
        tab.show()
        tab.set_gcode(text)
        self.assertTrue(tab.is_filling() and tab.console_edit.isReadOnly())
        self.assertEqual(tab.gcode(), text)
        while tab.is_filling():
            QApplication.processEvents()
        self.assertEqual((tab.console_edit.toPlainText(), tab.console_edit.isReadOnly()), (text, False))
        tab.set_gcode("G0 X0")                                     # petit G-Code : tout de suite, modifiable
        self.assertEqual((tab.is_filling(), tab.gcode()), (False, "G0 X0"))

    def test_a_hidden_console_waits_to_be_shown(self):
        tab = self.make(ConsoleTab)
        text = "\n".join(f"G1 X{i} S10" for i in range(40_000))
        tab.set_gcode(text)
        for _ in range(5):
            QApplication.processEvents()
        self.assertEqual((tab.console_edit.toPlainText(), tab.gcode()), ("", text))
        tab.show()
        for _ in range(3):
            QApplication.processEvents()
        tab.hide()                                                 # masquée en route : elle s'arrête, puis reprend
        shown = len(tab.console_edit.toPlainText())
        for _ in range(5):
            QApplication.processEvents()
        self.assertEqual((len(tab.console_edit.toPlainText()), tab.gcode()), (shown, text))
        self.assertTrue(0 < shown < len(text))
        tab.show()
        while tab.is_filling():
            QApplication.processEvents()
        self.assertEqual(tab.gcode(), text)

    def test_the_gcode_sent_never_depends_on_the_display(self):
        """Octet pour octet : console pas encore remplie, en train, remplie, ou G-Code court affiché d'un coup."""
        from laser_studio.ui.tabs.console.tab import INSTANT_CHARS
        strange = ["; Début «\xa0été », 20\u202f°C\t", "G1 X1\r", "\r", "", "; \u2028a\u2029b\ufdd0c\ufdd1", "G1 X2 S0"]
        for count, end in ((1, ""), (1, "\n"), (12_000, ""), (12_000, "\n"), (12_000, "\n\n"), (12_000, "\r")):
            text = "\n".join(strange * count) + end
            self.assertEqual(len(text) > INSTANT_CHARS, count > 1)
            reference = self.make(QPlainTextEdit)
            reference.setPlainText(text)                           # ce que rendait la console une fois remplie
            expected = reference.toPlainText().encode("utf-8")
            tab = self.make(ConsoleTab)
            tab.set_gcode(text)
            self.assertEqual(tab.gcode().encode("utf-8"), expected)
            tab.show()
            while tab.is_filling():
                self.assertEqual(tab.gcode().encode("utf-8"), expected)
                QApplication.processEvents()
            self.assertEqual(tab.gcode().encode("utf-8"), expected)
            tab.hide()


@unittest.skipIf(ConsoleTab is None, "PyQt6 non importable ici")
class JobStatsPanelTests(_TabTest):
    def test_job_position_then_stats_on_the_right_of_the_2d_preview(self):
        box = QGroupBox("Position")
        tab = self.make(Preview2DTab, box)
        self.assertEqual(tab.splitter.orientation(), Qt.Orientation.Horizontal)
        self.assertIs(tab.splitter.widget(1), tab.side_drawer)                 # colonne repliable en tiroir
        self.assertIs(tab.side_scroll.widget(), tab.side_panel)
        self.assertTrue(tab.splitter.widget(0).isAncestorOf(tab.plot_widget))
        layout = tab.side_panel.layout()
        # Options d'affichage, puis position du job, génération (« Optimiser le chemin » change le G-Code, pas
        # l'affichage) et statistiques.
        display, generation = layout.itemAt(0).widget(), layout.itemAt(2).widget()
        self.assertTrue(display.isAncestorOf(tab.flip_check) and not display.isAncestorOf(tab.optimize_path_check))
        self.assertTrue(generation.isAncestorOf(tab.optimize_path_check))
        self.assertEqual([layout.itemAt(i).widget() for i in (1, 3)], [box, tab.job_stats_panel])

    def test_simulation_replays_the_burned_strokes(self):
        tab = self.make(Preview2DTab, QGroupBox("Position"))
        tab.show_gcode("M4 S0\nG0 X0 Y0\nG1 X10 Y0 S500 F1000\nG1 X10 Y10\nG1 X0 Y10\nM5\n")
        tab.simulate_action.setChecked(True)
        self.assertEqual(tab.burn.done, 0)
        tab.set_head_position(50, 50)                               # position réelle : ignorée pendant ce temps
        while tab.simulate_action.isChecked():
            QApplication.processEvents()
            tab._simulation_tick()
        self.assertEqual(tab.burn.done, 3)                          # tout le parcours, puis arrêt tout seul
        self.assertEqual(tab.position_marker.getData()[0][0], 0.0)  # tête au bout du dernier trait
        tab.simulate_action.setChecked(True)
        tab.show_gcode("G0 X1 Y1\n")                               # nouveau G-Code : simulation arrêtée
        self.assertFalse(tab.simulate_action.isChecked())

    def test_side_panel_scrolls_instead_of_crushing_its_boxes(self):
        from laser_studio.ui.machine.job_position.box import JobPositionBox
        from laser_studio.ui.wheel_guard import WheelGuard
        box = JobPositionBox()
        tab = self.make(Preview2DTab, box)
        guard = WheelGuard()
        self.app.installEventFilter(guard)
        self.addCleanup(self.app.removeEventFilter, guard)
        bar = tab.side_scroll.verticalScrollBar()
        for height, scrolls in ((300, True), (1000, False)):
            tab.resize(1000, height)
            tab.show()
            self.app.processEvents()
            self.assertEqual(bar.maximum() > 0, scrolls)
            self.assertEqual(tab.side_scroll.horizontalScrollBar().maximum(), 0)
            layout = tab.side_panel.layout()
            for group in (layout.itemAt(i).widget() for i in range(4)):
                self.assertGreaterEqual(group.height(), group.minimumSizeHint().height())
        tab.resize(1000, 300)
        tab.setFocus()
        self.app.processEvents()
        for field, value in ((box.offset_x_spin, box.offset_x_spin.value), (box.origin_combo,
                                                                          box.origin_combo.currentIndex)):
            bar.setValue(0)
            before = value()
            self.assertFalse(field.hasFocus())
            self.app.sendEvent(field, QWheelEvent(
                QPointF(5, 5), QPointF(field.mapToGlobal(QPoint(5, 5))), QPoint(0, 0), QPoint(0, -120),
                Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase, False))
            self.assertEqual(value(), before)                       # la colonne défile, la valeur ne bouge pas
            self.assertGreater(bar.value(), 0)

    def test_side_panel_is_as_narrow_as_possible(self):
        tab = self.make(Preview2DTab, QGroupBox("Position"))
        tab.resize(1400, 600)
        tab.show()
        self.app.processEvents()
        plot, side = tab.splitter.sizes()
        self.assertEqual(side, tab.side_scroll.minimumSizeHint().width())
        self.assertGreater(plot, side)

    def test_set_stats(self):
        from laser_studio.ui.tabs.preview_2d import JobStatsPanel
        panel = self.make(JobStatsPanel)
        self.assertEqual(panel.title(), tr("ui.job_stats_box"))
        panel.set_stats("Lignes : 4", "Puissance : 12 %", "Temps : 1 min")
        texts = [label.text() for label in panel.findChildren(QLabel)]
        self.assertEqual(texts, ["Lignes : 4", "Puissance : 12 %", "Temps : 1 min"])


@unittest.skipIf(ConsoleTab is None, "PyQt6 non importable ici")
class ConnectionPanelTests(_TabTest):
    def make_panel(self):
        from PyQt6.QtGui import QStandardItemModel
        from laser_studio.ui.machine.connection import ConnectionPanel
        model = QStandardItemModel()
        panel = ConnectionPanel(model)
        self.addCleanup(panel.deleteLater)
        return panel, model

    def test_ports_share_the_model(self):
        from PyQt6.QtWidgets import QComboBox
        panel, model = self.make_panel()
        other = QComboBox()
        other.setModel(model)
        other.addItems(["COM1", "COM2"])
        self.assertEqual(panel.ports_combo.count(), 2)

    def test_buttons_emit_their_signal(self):
        panel, _model = self.make_panel()
        refresh, connect = record(panel.refresh_requested), record(panel.connect_requested)
        panel.refresh_button.click()
        panel.connect_button.click()
        self.assertEqual((refresh, connect), ([()], [()]))
        self.assertEqual(panel.refresh_button.toolTip(), tr("usb.refresh_ports"))

    def test_connect_button_follows_the_state(self):
        panel, _model = self.make_panel()
        self.assertEqual(panel.title(), tr("ui.connection_box"))
        self.assertEqual(panel.connect_button.text(), tr("laser.connect"))
        panel.set_connected(True)
        self.assertEqual(panel.connect_button.text(), tr("laser.disconnect"))


@unittest.skipIf(ConsoleTab is None, "PyQt6 non importable ici")
class JobQueueTabTests(_TabTest):
    def test_buttons_emit_their_signal(self):
        tab = self.make(JobQueueTab)
        for key, signal in (
            ("ui.queue_add_current", tab.add_current_requested),
            ("ui.queue_remove_selected", tab.remove_selected_requested),
            ("ui.queue_clear", tab.clear_requested),
            ("ui.queue_run", tab.run_requested),
        ):
            received = record(signal)
            button = next(
                b for b in tab.findChildren(QPushButton) if b.text() == tr(key)
            )
            button.click()
            self.assertEqual(received, [()], key)

    def test_moving_a_job_emits_reordered(self):
        tab = self.make(JobQueueTab)
        tab.queue_list.addItems(["a", "b"])
        received = record(tab.reordered)
        model = tab.queue_list.model()
        root = model.index(0, 0).parent()
        model.moveRow(root, 0, root, 2)
        self.assertEqual(received, [()])
        self.assertEqual(
            [tab.queue_list.item(i).text() for i in range(2)], ["b", "a"]
        )


if __name__ == "__main__":
    unittest.main()
