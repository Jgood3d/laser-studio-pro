"""Barre d'état (StatusBar) : messages d'information et progression."""
import os
import sys
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.statusbar import StatusBar
except ImportError:  # PyQt6 manquant
    StatusBar = None


@unittest.skipIf(StatusBar is None, "PyQt6 non importable ici")
class StatusBarTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def make(self):
        status_bar = StatusBar()
        self.addCleanup(status_bar.deleteLater)
        return status_bar

    def wait(self, seconds, until=None):
        """Laisse tourner Qt `seconds` secondes, ou jusqu'à `until()` vrai (2 s au plus : machine chargée)."""
        end = time.monotonic() + (2.0 if until else seconds)
        while time.monotonic() < end and not (until and until()):
            self.app.processEvents()
            time.sleep(0.01)

    def test_progress_is_hidden_after_the_delay(self):
        status_bar = self.make()
        status_bar.show_progress(100, "Terminé")
        status_bar.hide_progress(delay_ms=50)
        self.assertFalse(status_bar.progress_bar.isHidden())   # pas tout de suite
        self.wait(0.2, until=status_bar.progress_bar.isHidden)
        self.assertTrue(status_bar.progress_bar.isHidden())
        self.assertEqual(status_bar.progress_label.text(), "")

    def test_new_progress_cancels_a_pending_hide(self):
        # Une génération relancée pendant le délai ne doit pas être masquée
        # par la fin de la précédente.
        status_bar = self.make()
        status_bar.show_progress(100, "Terminé")
        status_bar.hide_progress(delay_ms=50)
        status_bar.show_progress(10, "Génération en cours… 10%")
        self.wait(0.2)
        self.assertFalse(status_bar.progress_bar.isHidden())
        self.assertEqual(status_bar.progress_bar.value(), 10)
        self.assertEqual(status_bar.progress_label.text(), "Génération en cours… 10%")

    def test_busy_text_stays_until_cleared_even_after_a_pending_hide(self):
        # « Lecture du G-Code… » juste après une génération : la fin de celle-ci ne l'efface pas.
        status_bar = self.make()
        status_bar.show_progress(100, "Terminé")
        status_bar.hide_progress(delay_ms=50)
        status_bar.show_busy("Lecture du G-Code…")
        self.wait(0.2)
        self.assertTrue(status_bar.progress_bar.isHidden())       # pas de pourcentage
        self.assertEqual(status_bar.progress_label.text(), "Lecture du G-Code…")
        status_bar.show_busy("")
        self.assertEqual(status_bar.progress_label.text(), "")

    def test_immediate_hide(self):
        status_bar = self.make()
        status_bar.show_progress(30, "En cours")
        status_bar.hide_progress()
        self.assertTrue(status_bar.progress_bar.isHidden())

    def test_engravings_in_their_tabs_replace_disconnected(self):
        """Panneau libre pendant des gravures en onglets : « N gravures en cours », pas « Graveur déconnecté » ;
        connecté à une autre graveuse : son état, plus les gravures en cours."""
        from laser_studio.i18n import tr
        status_bar = self.make()
        label = status_bar.machine_label
        self.assertIn(tr("status.disconnected"), label.text())
        status_bar.set_engravings(1)
        self.assertIn(tr("status.engravings_one"), label.text())
        self.assertNotIn(tr("status.disconnected"), label.text())
        status_bar.set_engravings(3)
        self.assertIn(tr("status.engravings_many").format(count=3), label.text())
        status_bar.set_machine("Idle", 1.0, 2.0)                           # le panneau tient une autre graveuse
        self.assertIn("X 1.00", label.text())
        self.assertIn(tr("status.engravings_many").format(count=3), label.text())
        status_bar.set_engravings(0)
        status_bar.set_machine(None)
        self.assertIn(tr("status.disconnected"), label.text())


if __name__ == "__main__":
    unittest.main()
