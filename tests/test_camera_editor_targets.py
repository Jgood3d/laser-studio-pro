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


@unittest.skipIf(CameraController is None, "environnement : PyQt6 ou OpenCV absent")
class OverlayOffsetTests(unittest.TestCase):
    """Correction du décalage du fond caméra : appliquée au redressement et mémorisée."""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        import numpy as np
        memory_preferences(self)
        self.np = np
        self.controller = CameraController(QWidget(), bed_size=lambda: (100, 100), px_per_mm=1.0,
                                           dialogs=mock.Mock())
        self.profile = mock.Mock(is_ready=True)
        self.profile.alignment.tag_height_mm = 0.0
        self.profile.lens.new_camera_matrix.return_value = np.eye(3)
        self.controller._profile = self.profile
        self.controller.capture_frame = lambda: np.zeros((100, 100, 3), np.uint8)
        self.shown = []
        self.controller.overlay_ready.connect(lambda image, w, h: self.shown.append(image))

    def refresh(self, **kwargs):
        with mock.patch("laser_studio.controllers.camera.undistort", side_effect=lambda frame, _lens: frame), \
                mock.patch("laser_studio.controllers.camera.warp_to_bed") as warp:
            warp.return_value = self.np.zeros((100, 100, 3), self.np.uint8)
            self.assertTrue(self.controller.refresh_overlay(**kwargs))
        return warp.call_args.kwargs

    def test_offset_is_passed_to_the_warp_and_remembered(self):
        self.assertEqual(self.controller.overlay_offset_mm, (0.0, 0.0))
        self.assertEqual(self.refresh(offset_mm=(2.5, -1.0))["offset_mm"], (2.5, -1.0))
        self.assertEqual(self.controller.overlay_offset_mm, (2.5, -1.0))
        self.assertEqual(self.refresh()["offset_mm"], (2.5, -1.0))               # sans argument : la dernière
        self.assertEqual(self.refresh(offset_mm=(0.0, 0.0))["offset_mm"], (0.0, 0.0))

    def test_status_tells_when_an_offset_is_corrected(self):
        messages = []
        self.controller.status_changed.connect(messages.append)
        self.refresh(offset_mm=(2.0, 0.0))
        self.assertIn("2", messages[-1])
        self.refresh(offset_mm=(0.0, 0.0))
        self.assertNotEqual(messages[-1], messages[-2])


@unittest.skipIf(CameraController is None, "environnement : PyQt6 ou OpenCV absent")
class RefreshDialogTests(unittest.TestCase):
    """Actualiser le fond ne pose aucune question ; l'épaisseur et le décalage ont leur fenêtre de réglages."""

    def window(self, answer=None):
        from contextlib import nullcontext
        camera = mock.Mock(overlay_thickness_mm=3.0, overlay_offset_mm=(1.0, -2.0),
                           overlay_offset_presets=lambda: {3: (1.0, -2.0)},
                           overlay_summary=lambda: "3 mm · X +1 · Y -2", last_overlay_status="Image posée.")
        camera.profile.is_ready = True
        camera.profile.alignment.tag_height_mm = 3.0
        camera.refresh_overlay.return_value = True
        dialogs = mock.Mock()
        dialogs.ask_camera_background.return_value = answer
        fake = mock.Mock(dialogs=dialogs, forms=mock.Mock(busy=lambda: nullcontext()))
        fake.camera_controller.return_value = camera
        return fake, camera, dialogs

    def test_refresh_asks_nothing_and_uses_the_saved_settings(self):
        from laser_studio.controllers.window import WindowController
        fake, camera, dialogs = self.window()
        self.assertTrue(WindowController.refresh_camera_background(fake))
        dialogs.ask_camera_background.assert_not_called()
        dialogs.ask_number.assert_not_called()
        camera.refresh_overlay.assert_called_once_with()

    def test_settings_offer_the_saved_values_and_apply_the_answer(self):
        from laser_studio.controllers.window import WindowController
        fake, camera, dialogs = self.window([5.0, 0.5, 1.5, {5: (0.5, 1.5)}])
        self.assertTrue(WindowController.camera_background_settings(fake))
        self.assertEqual(dialogs.ask_camera_background.call_args.args,
                         (3.0, 3.0, (1.0, -2.0), {3: (1.0, -2.0)}))               # valeurs mémorisées proposées
        camera.set_overlay_offset_presets.assert_called_once_with({5: (0.5, 1.5)})
        camera.refresh_overlay.assert_called_once_with(thickness_mm=5.0, offset_mm=(0.5, 1.5))

    def test_the_applied_settings_are_shown_after_the_background_is_posed(self):
        """Le menu Affichage montre l'épaisseur et la correction en cours, et la barre d'état le message de la pose."""
        from laser_studio.controllers.window import WindowController
        fake, camera, dialogs = self.window([5.0, 0.5, 1.5, {}])
        fake._camera_background_posted = lambda cam, posted: WindowController._camera_background_posted(fake, cam,
                                                                                                         posted)
        WindowController.camera_background_settings(fake)
        fake.vector.tab.set_camera_correction.assert_called_once_with("3 mm · X +1 · Y -2")
        dialogs.notify.assert_called_once_with("Image posée.")
        fake.reset_mock()
        camera.refresh_overlay.return_value = False                       # image pas posée : rien à annoncer
        fake.vector.tab.set_camera_correction.reset_mock()
        dialogs.notify.reset_mock()
        WindowController.refresh_camera_background(fake)
        fake.vector.tab.set_camera_correction.assert_not_called()
        dialogs.notify.assert_not_called()

    def test_cancelled_settings_do_nothing(self):
        from laser_studio.controllers.window import WindowController
        fake, camera, _dialogs = self.window(None)
        self.assertFalse(WindowController.camera_background_settings(fake))
        camera.refresh_overlay.assert_not_called()
