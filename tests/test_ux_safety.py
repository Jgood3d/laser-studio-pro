"""Sécurité et erreurs silencieuses dans l'interface : arrêt d'urgence toujours accessible pendant un travail,
G-Code périmé signalé et confirmé avant l'envoi, molette sans effet sur un champ qui n'a pas le focus."""
import os
import sys
import unittest
from unittest import mock


sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QWheelEvent
    from PyQt6.QtWidgets import QApplication, QDoubleSpinBox, QScrollArea, QVBoxLayout, QWidget
    from job_fakes import FakeDialogs, make_drawn_job
    from laser_studio.controllers import job as job_module
    from laser_studio.models import machine_state as ms
    from laser_studio.ui.app.menu import AppActions
    from laser_studio.ui.wheel_guard import install_wheel_guard
    from test_engraver_controller import make_engraver
except ImportError:  # PyQt6 manquant
    AppActions = None


@unittest.skipIf(AppActions is None, "PyQt6 non importable ici")
class EmergencyStopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_header_button_shows_while_an_engraver_can_be_stopped(self):
        """Bouton rouge de l'en-tête : visible tant que F9 est actif (graveur connecté ou gravure suivie), avec un
        texte et son raccourci dans l'infobulle ; un clic déclenche l'action F9, une seule fois."""
        from laser_studio.ui.app.header import AppHeader
        actions = AppActions()
        header = AppHeader()
        self.addCleanup(header.deleteLater)
        header.set_emergency_stop(actions.emergency_stop)
        button = header.emergency_button
        self.assertEqual(actions.emergency_stop.shortcut().toString(), "F9")
        self.assertIn("F9", button.toolTip())
        self.assertTrue(button.text().strip())
        self.assertFalse(actions.emergency_stop.isEnabled())             # déconnecté
        self.assertTrue(button.isHidden())
        actions.set_machine_state(can_realtime=True)                       # connecté, au repos ou en gravure
        self.assertFalse(button.isHidden())
        stops = []
        actions.emergency_stop_requested.connect(lambda: stops.append(True))
        button.click()
        self.assertEqual(stops, [True])
        actions.set_machine_state(can_realtime=False)
        self.assertTrue(button.isHidden())

    def test_header_pause_button_follows_the_launch_step(self):
        """Gravure suivie dans « Graver » : Pause, puis Reprendre, en un clic depuis l'en-tête, sur toutes les
        pages ; caché hors gravure."""
        from laser_studio.i18n import tr
        from laser_studio.models import launch_step as ls
        from laser_studio.ui.app.header import AppHeader
        header = AppHeader()
        self.addCleanup(header.deleteLater)
        button = header.pause_button
        clicks = []
        header.pause_clicked.connect(lambda: clicks.append(True))
        for step, shown in ((ls.LAUNCH, False), (ls.PAUSE, True), (ls.RESUME, True), (ls.CONNECT, False)):
            header.set_pause_action(step)
            self.assertEqual(not button.isHidden(), shown, step)
            if shown:
                self.assertEqual(button.text(), tr(f"launch.{step}"))
        header.set_pause_action(ls.PAUSE)
        button.click()
        self.assertEqual(clicks, [True])

    def test_emergency_stop_resets_only_a_connected_engraver(self):
        engraver, connection, _dialogs, _events = make_engraver(connected=False)
        engraver.emergency_stop()
        connection.soft_reset.assert_not_called()
        engraver, connection, _dialogs, _events = make_engraver(state=ms.STREAMING)
        engraver.emergency_stop()
        connection.soft_reset.assert_called_once()


@unittest.skipIf(AppActions is None, "PyQt6 non importable ici")
class StaleGcodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def generated_job(self, gcode="G1 X1 S100"):
        """JobController qui vient de générer `gcode` (thread de génération simulé)."""
        worker = mock.Mock()
        with mock.patch.object(job_module, "AdvancedGCodeWorker", return_value=worker):
            job, _dialogs = make_drawn_job()
            self.assertTrue(job.generate())
        worker.finished.connect.call_args[0][0](gcode, 1, 0.0, 0.0)         # le thread a fini
        return job

    def test_a_setting_changed_after_generation_makes_it_stale(self):
        job = self.generated_job()
        changes = []
        job.gcode_stale_changed.connect(changes.append)
        self.assertFalse(job.is_stale("G1 X1 S100"))
        job.grbl.update(frame_power_pct=2.0, countdown_s=9)              # sans effet sur le G-Code
        self.assertEqual(changes, [])
        job.layers.update(job.layers.layers[0].id, power=12.0)
        self.assertEqual(changes, [True])
        self.assertTrue(job.is_stale("G1 X1 S100"))
        self.assertFalse(job.is_stale("G1 X9 S5"))                         # autre G-Code (importé, retouché)
        job.generated.emit("G1 X2", 1, 0.0, 0.0)                          # nouvelle génération : plus périmé
        self.assertEqual(changes, [True, False])

    def test_imported_gcode_is_never_stale(self):
        job = self.generated_job()
        job.imported.emit("G1 X5", "fichier.gcode")
        job.layers.update(job.layers.layers[0].id, power=12.0)
        self.assertFalse(job.is_stale("G1 X5"))

    def test_sending_a_stale_gcode_is_refused(self):
        engraver, connection, dialogs, _events = make_engraver(gcode="G1 X1 S100", dialogs=FakeDialogs(answer=True),
                                                               gcode_stale=lambda text: True)
        self.assertFalse(engraver.send_job())
        self.assertEqual(dialogs.kinds(), ["warning"])
        connection.start_stream.assert_not_called()


@unittest.skipIf(AppActions is None, "PyQt6 non importable ici")
class WheelGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.guard = install_wheel_guard(cls.app)

    @classmethod
    def tearDownClass(cls):
        # Le filtre est installé sur toute l'application : retiré après ces tests, pour ne pas intercepter les
        # événements de toute la suite (plantage de Python 3.14 sur Copr, juste après cette classe).
        cls.app.removeEventFilter(cls.guard)
        cls.guard.deleteLater()

    def wheel(self, widget):
        event = QWheelEvent(QPointF(5, 5), QPointF(widget.mapToGlobal(QPoint(5, 5))), QPoint(0, 0), QPoint(0, -120),
                            Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier, Qt.ScrollPhase.NoScrollPhase,
                            False)
        QApplication.sendEvent(widget, event)

    def test_wheel_scrolls_the_panel_instead_of_changing_an_unfocused_value(self):
        area = QScrollArea()
        self.addCleanup(area.deleteLater)
        content = QWidget()
        layout = QVBoxLayout(content)
        spin = QDoubleSpinBox()
        spin.setRange(0, 100)
        spin.setValue(50)
        layout.addWidget(spin)
        layout.addSpacing(2000)                                          # panneau plus haut que la fenêtre
        area.setWidget(content)
        area.resize(200, 200)
        area.show()
        area.setFocus()                                                  # le champ n'a pas été choisi
        self.app.processEvents()
        self.assertFalse(spin.hasFocus())
        self.wheel(spin)
        self.assertEqual(spin.value(), 50)                               # valeur intacte
        self.assertGreater(area.verticalScrollBar().value(), 0)          # le panneau a défilé
        spin.setFocus()
        self.app.processEvents()
        if spin.hasFocus():                                              # focus réel (plateforme sans écran)
            self.wheel(spin)
            self.assertNotEqual(spin.value(), 50)                        # champ choisi : la molette le règle


if __name__ == "__main__":
    unittest.main()
