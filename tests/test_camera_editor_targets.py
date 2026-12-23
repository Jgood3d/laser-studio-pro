"""Tags et gabarit de pose ajoutés à l'éditeur vectoriel par le contrôleur Caméra (et non plus par les fenêtres,
qui cherchaient la fenêtre principale pour toucher à son canevas)."""
import os
import sys
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PyQt6.QtWidgets import QApplication, QWidget
    from job_fakes import memory_preferences
    from laser_studio.camera.workspace_alignment import generate_apriltag_targets
    from laser_studio.controllers.camera import CameraController
except ImportError:  # PyQt6 ou OpenCV absent
    CameraController = None


@unittest.skipIf(CameraController is None, "environnement : PyQt6 ou OpenCV absent")
class EditorTargetsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        memory_preferences(self)
        self.editor = mock.Mock()
        self.editor.layers.engrave_layer.return_value = mock.Mock(id="l1")
        self.dialogs = mock.Mock()
        self.controller = CameraController(QWidget(), bed_size=lambda: (400, 300), dialogs=self.dialogs,
                                           editor=self.editor)
        self.targets = generate_apriltag_targets(400, 300)

    def test_tags_and_template_go_to_the_engrave_layer_selected(self):
        for template in (False, True):
            self.editor.add_objects.reset_mock()
            self.assertTrue(self.controller.add_targets_to_editor(self.targets, template=template))
            objects = self.editor.add_objects.call_args.args[0]
            self.assertTrue(objects)
            self.assertEqual({o.layer_id for o in objects}, {"l1"})
            self.assertEqual(self.editor.add_objects.call_args.kwargs, {"show": False, "select": True})

    def test_outline_mode_engraves_a_bigger_pattern_than_the_tag_itself(self):
        def width(negative):
            self.editor.add_objects.reset_mock()
            self.assertTrue(self.controller.add_targets_to_editor(self.targets[:1], negative=negative))
            return self.editor.add_objects.call_args.args[0][0].world_path().boundingRect().width()

        self.assertAlmostEqual(width(False), self.targets[0].size_mm, delta=0.01)
        self.assertAlmostEqual(width(True), self.targets[0].size_mm * 1.25, delta=0.01)       # tag + anneau
        negative_text = self.dialogs.info.call_args.args[1]
        width(False)
        self.assertNotEqual(self.dialogs.info.call_args.args[1], negative_text)          # message propre au contour

    def test_nothing_added_without_targets_editor_or_layer(self):
        self.assertFalse(self.controller.add_targets_to_editor([]))
        self.editor.require_layers.return_value = False
        self.assertFalse(self.controller.add_targets_to_editor(self.targets))
        alone = CameraController(QWidget(), bed_size=lambda: (400, 300), dialogs=self.dialogs)
        self.assertFalse(alone.add_targets_to_editor(self.targets))
        self.editor.add_objects.assert_not_called()


if __name__ == "__main__":
    unittest.main()
