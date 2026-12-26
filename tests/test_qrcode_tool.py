"""QR code tool: page (defaults, Wi-Fi fields, preview and warnings) and placement in the editor, undoable."""
import time
import unittest
from types import SimpleNamespace
from unittest import mock

import support  # noqa: F401

try:
    from laser_studio.controllers.generators import GeneratorsController
    from laser_studio.controllers.layout import LayoutController
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.plugin_api import tr
    from laser_studio.plugin_loader import tool_plugins
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio_plugins.tools.qrcode import build as qr_build
    from laser_studio_plugins.tools.qrcode import geometry as qr_geometry
    from laser_studio_plugins.tools.qrcode.dialog import DEFAULTS, QrCodeDialog
    from job_fakes import FakeDialogs, memory_preferences
except ImportError:  # PyQt6 missing
    QrCodeDialog = None


class FakeForms:
    """Answers the generators window with a prepared choice."""

    def __init__(self, answer):
        self.answer = answer

    def generators(self, *_args, **_kwargs):
        return self.answer


@unittest.skipIf(QrCodeDialog is None, "PyQt6 non importable ici")
class QrCodePageTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        tool_plugins()                  # adds the texts of the tool

    def page(self, saved=None):
        memory_preferences(self)
        layers = LayersModel()
        page = QrCodeDialog(layers=layers.layers, saved_settings=saved)
        self.addCleanup(page.deleteLater)
        return page

    def wait(self, page):
        deadline = time.monotonic() + 10
        while page.preview_busy() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(0.01)

    def test_defaults_are_those_of_a_new_page(self):
        settings = self.page().settings()
        self.assertEqual({key: settings[key] for key in DEFAULTS}, DEFAULTS)

    def test_preview_ready_with_its_size(self):
        page = self.page({"text": "https://exemple.fr"})
        self.wait(page)
        self.assertTrue(page.page_state.ready)
        self.assertIn("25 × 25", page.pane.size_label.text())
        self.assertTrue(page.warning.isHidden())

    def test_small_modules_warn(self):
        page = self.page({"text": "https://exemple.fr", "size_mm": 10.0})
        self.wait(page)
        self.assertFalse(page.warning.isHidden())
        self.assertRegex(page.warning.text(), r"0[,.]8")

    def test_small_quiet_zone_warns(self):
        page = self.page({"text": "https://exemple.fr", "size_mm": 40.0, "quiet": 1})
        self.wait(page)
        self.assertFalse(page.warning.isHidden())
        self.assertIn("4", page.warning.text())

    def test_encoder_errors_give_their_cause(self):
        self.assertEqual(qr_build.error_text(ValueError("text too long for a QR code")), tr("qrcode.too_long"))
        failure = ValueError("OpenCV too old (QRCodeEncoder)")
        self.assertIn("OpenCV too old", qr_build.error_text(failure))
        self.assertNotEqual(qr_build.error_text(failure), tr("qrcode.too_long"))
        with mock.patch.object(qr_geometry, "build_qr", side_effect=ImportError("No module named 'cv2'")):
            page = self.page({"text": "https://exemple.fr"})
            self.wait(page)
        self.assertFalse(page.page_state.ready)
        self.assertIn("cv2", page.page_state.status)

    def test_empty_content_blocks_import(self):
        page = self.page({"text": ""})
        self.wait(page)
        self.assertFalse(page.page_state.ready)

    def test_wifi_fields_and_password_not_remembered(self):
        page = self.page({"kind": "wifi", "ssid": "Maison"})
        page.edit_password.setText("secret")
        self.assertTrue(page.text().startswith("WIFI:T:WPA;S:Maison;P:secret;"))
        self.assertNotIn("secret", repr(page.settings()))
        self.assertTrue(page.edit_text.isHidden())


@unittest.skipIf(QrCodeDialog is None, "PyQt6 non importable ici")
class QrCodePlacementTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def test_code_is_one_object_and_undoable(self):
        memory_preferences(self)
        layers = LayersModel()
        document = VectorDocument()
        canvas = VectorCanvasView(layers, document=document)
        self.addCleanup(canvas.deleteLater)
        dialogs = FakeDialogs()
        layer = layers.layers[0].id
        params = {"text": "https://exemple.fr", "ec": "Q", "size_mm": 30.0, "quiet": 4, "invert": False}
        forms = FakeForms(("qrcode", SimpleNamespace(params=params, cut_layer=layer, settings={})))
        editor = VectorEditorController(document, canvas, layers, MachineConfig(), dialogs, forms=forms)
        GeneratorsController(editor, LayoutController(editor, forms), forms).open_generators("qrcode")
        self.assertEqual(len(document.objects), 1)
        obj = document.objects[0]
        self.assertEqual(obj.layer_id, layer)
        self.assertEqual(dialogs.kinds(), ["notify"])
        document.undo()
        self.assertEqual(document.objects, [])


if __name__ == "__main__":
    unittest.main()
