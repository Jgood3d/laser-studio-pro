"""Stencil Studio en widgets Qt (ui/qt/page.py) : contrat de page des générateurs, parcours principal (image, style
choisi d'office, aperçu en arrière-plan, alertes de solidité, import), rubriques selon le rendu, réglages gardés,
cadre et sujet sur la photo, annuler, place dans la fenêtre des générateurs. La page web reste à côté
(test_stencil_import, test_main_window)."""
import os
import shutil
import sys
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    import cv2  # noqa: F401
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QMouseEvent, QWheelEvent
    from PyQt6.QtWidgets import QApplication, QDialogButtonBox

    from stencil_studio.ui.qt import DEFAULT_SETTINGS, StencilPage
except ImportError:          # OpenCV ou PyQt6 absents
    StencilPage = None

IMAGE = os.path.join(REPO, "src", "stencil_studio", "exemple", "girl1.png")


@unittest.skipIf(StencilPage is None, "environnement : OpenCV ou PyQt6 non importables ici")
class StencilPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def page(self, saved=None):
        page = StencilPage(saved=saved, language="fr")
        page.resize(1100, 620)
        page.show()
        self.addCleanup(page.deleteLater)
        return page

    def wait_preview(self, page, timeout=120):
        end = time.time() + timeout
        while time.time() < end and (page.worker.busy() or page.stencil_view.image is None):
            self.app.processEvents()
            time.sleep(0.02)
        self.assertIsNotNone(page.stencil_view.image)

    def test_page_contract(self):
        page = self.page()
        self.assertEqual(page.findChildren(QDialogButtonBox), [])         # ni OK ni Annuler dans la page
        self.assertFalse(page.page_state.ready)                            # sans image : Importer grisé
        self.assertEqual(page.settings()["values"], DEFAULT_SETTINGS)      # « Réinitialiser » revient à une page neuve
        self.assertTrue(callable(page.reset_settings))

    def test_open_style_preview_quality_and_import(self):
        page = self.page()
        page.open_path(IMAGE)
        self.wait_preview(page)
        self.assertEqual(page.state["style"], "portrait")                  # photo : style Portrait d'office
        self.assertTrue(page.page_state.ready)
        self.assertIn("Contours", page.page_state.status)
        alert = page.column.alerts["solidity"]
        self.assertFalse(alert.isHidden())                                 # détails retirés, montrés et nommés
        self.assertIn("orange", alert.label.text())
        alert.button.click()                                               # « Les garder avec des ponts »
        self.assertEqual(page.state["min_island_mm2"], 0.0)
        accepted = []
        page.accepted.connect(lambda: accepted.append(page.export_path))
        page.accept()
        self.assertEqual(len(accepted), 1)
        with open(accepted[0], encoding="utf-8") as f:
            self.assertIn("<svg", f.read())

    def test_rubrics_follow_the_rendering(self):
        page = self.page()
        page.open_path(IMAGE)
        sections = page.column.sections
        self.assertFalse(sections["solidity"].isHidden())
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("halftone"))
        self.assertEqual(page.state["output"], "halftone")
        self.assertTrue(sections["solidity"].isHidden())                   # pas de ponts dans une trame
        self.assertFalse(sections["details"].isHidden())
        self.assertFalse(page.column.sections["render"].form.isRowVisible(page.style_buttons))
        self.wait_preview(page)
        self.assertFalse(page.column.alerts["details"].isHidden())         # 0,5 mm entre trous : sur une chute
        self.assertIn("Trous", page.page_state.status)

    def test_column_is_short(self):
        page = self.page()
        self.app.processEvents()
        self.assertLess(page.column.sizeHint().height(), 1000)            # page web : 2 714 px

    def test_saved_settings_come_back_and_bad_values_are_ignored(self):
        page = self.page()
        page.open_path(IMAGE)
        page.column.widgets["size_mm"].setValue(150)
        page.column.sections["hang"].set_expanded(True)
        saved = page.settings()
        saved["values"]["ring_mm"] = "large"                                # valeur d'une autre version : ignorée
        again = self.page(saved)
        self.assertEqual(again.state["size_mm"], 150)
        self.assertEqual(again.state["ring_mm"], DEFAULT_SETTINGS["ring_mm"])
        self.assertTrue(again.column.sections["hang"].is_expanded())
        self.assertEqual(again.image_path, IMAGE)                          # l'image revient aussi
        self.page({"values": {"output": "engrave"}, "image": 3})           # rendu absent de la page : pochoir

    def test_reset_keeps_the_image(self):
        page = self.page()
        page.open_path(IMAGE)
        page.column.widgets["size_mm"].setValue(150)
        page.reset_settings()
        self.assertEqual(page.state["size_mm"], DEFAULT_SETTINGS["size_mm"])
        self.assertTrue(page.service.session.has_image())

    def test_frame_wheel_subject_box_and_undo(self):
        page = self.page()
        page.open_path(IMAGE)
        page.tabs.setCurrentIndex(0)
        view = page.source_view
        view.wheelEvent(QWheelEvent(QPointF(10, 10), QPointF(10, 10), QPoint(0, 0), QPoint(0, 600),
                                    Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                    Qt.ScrollPhase.NoScrollPhase, False))
        self.assertLess(view.frame()["w"], 1.0)                            # molette : cadre plus petit
        self.assertEqual(page.state["zoom"], round(view.frame()["w"], 2))
        paint = [page.tool_buttons.button(i) for i in (2, 3, 4)]
        self.assertTrue(all(b.isHidden() for b in paint))                  # repères : seulement en isolant le sujet
        page.tool_buttons.setCurrentIndex(1)                               # rectangle du sujet
        scale, ox, oy = view._view()
        for handler, (fx, fy) in ((view.mousePressEvent, (0.3, 0.15)), (view.mouseMoveEvent, (0.7, 0.6)),
                                  (view.mouseReleaseEvent, (0.7, 0.6))):
            point = QPointF(ox + fx * view.iw * scale, oy + fy * view.ih * scale)
            handler(QMouseEvent(QMouseEvent.Type.MouseMove, point, point, Qt.MouseButton.LeftButton,
                                Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        self.assertTrue(page.state["isolate"])
        self.assertFalse(any(b.isHidden() for b in paint))
        page._commit_history()
        page.column.widgets["size_mm"].setValue(150)
        page._commit_history()
        page.undo()
        self.assertEqual((page.state["size_mm"], page.column.value("size_mm")), (100, 100))
        page.redo()
        self.assertEqual(page.state["size_mm"], 150)

    def test_in_the_generators_window_with_the_other_tools(self):
        """L'outil « stencil » : sa page dans la liste de la fenêtre des générateurs, « Importer » du pied commun ;
        le choix rend le SVG exporté et les réglages."""
        from PyQt6.QtCore import QTimer
        from laser_studio.plugin_loader import tool_plugins
        from laser_studio.ui.dialogs.generators import GeneratorsDialog
        from laser_studio.ui.vector_editor.forms import EditorForms

        self.assertIn("stencil", [tool.key for tool in tool_plugins()])
        seen = {}

        def drive():
            dialog = next(w for w in QApplication.topLevelWidgets() if isinstance(w, GeneratorsDialog))
            seen["listed"] = not dialog.list.isHidden()
            page = dialog.page("stencil")
            page.open_path(IMAGE)
            self.wait_preview(page)
            seen["auto"] = page.style_auto.isVisible()                   # « Style choisi d'après l'image »
            dialog.import_button.click()
        QTimer.singleShot(0, drive)
        key, choice = EditorForms(None).generators("stencil", {"stencil": (None,)})
        self.assertEqual(key, "stencil")
        self.assertTrue(seen["listed"] and seen["auto"])
        self.addCleanup(shutil.rmtree, os.path.dirname(choice.path), True)
        self.assertTrue(choice.path.endswith("_cut.svg"))
        self.assertEqual(choice.settings["image"], IMAGE)

    def test_settings_of_the_trial_entry_are_taken_back(self):
        """Réglages de l'ancienne entrée « nouvelle version, essai » (stencil_qt/settings) : repris tant que l'outil
        n'a pas les siens ; illisibles : ignorés."""
        from laser_studio.core import preferences
        from laser_studio.plugin_loader import tool_plugin
        request = tool_plugin("stencil").request
        with preferences.in_memory():
            self.assertEqual(request(None, None), (None,))
            preferences.ui_preferences().set("stencil_qt/settings", '{"values": {"size_mm": 150}}')
            self.assertEqual(request(None, None), ({"values": {"size_mm": 150}},))
            self.assertEqual(request(None, {"image": ""}), ({"image": ""},))      # les siens d'abord
            preferences.ui_preferences().set("stencil_qt/settings", "{pas du json")
            self.assertEqual(request(None, None), (None,))

    def test_qr_code_needs_no_photo(self):
        page = self.page()
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("qr"))
        self.assertTrue(page.service.session.has_image())                  # page blanche, comme la page web
        self.wait_preview(page)


if __name__ == "__main__":
    unittest.main()
