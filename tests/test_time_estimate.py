"""Estimation rapide du temps de gravure (JobController.estimate) d'une image du canevas : lignes vides sautées et
surbalayage comptés comme à la génération (désactivé, distance fixe ou pourcentage de la vitesse)."""
import unittest

import numpy as np

import support  # noqa: F401


try:
    from laser_studio.controllers.job import estimate_duration_text
    from laser_studio.models.vector_objects import RasterObject
    from job_fakes import make_job
except ImportError:  # PyQt6 missing
    make_job = None


@unittest.skipIf(make_job is None, "PyQt6 non importable ici")
class TimeEstimateOverscanTests(unittest.TestCase):
    def estimate(self, enabled, mode_index=0, dist=2.5, pct=5.0, array=None):
        arr = np.zeros((10, 100), np.uint8) if array is None else array
        # 10 lines of 100 mm at 600 mm/min: 100 s without overscan. Image already dithered, 1 line/mm: 1 px = 1 mm.
        job, dialogs = make_job()
        layer = job.layers.engrave_layer()
        image = RasterObject(width_mm=100.0, height_mm=10.0, layer_id=layer.id,
                             settings={"lines_mm": 1.0, "as_is": True})
        image.set_image(arr)
        job.holder["objects"].append(image)
        job.layers.update(layer.id, speed=600)
        job.grbl.update(overscan_enabled=enabled, overscan_mode=mode_index,   # 0: fixed distance, 1: %
                        overscan_dist_mm=dist, overscan_pct=pct)
        job.estimate()
        return dialogs.last_text("info")

    def test_overscan_disabled(self):
        self.assertIn(estimate_duration_text(100.0), self.estimate(False))

    def test_fixed_distance_overscan_is_counted(self):
        msg = self.estimate(True, 0, dist=5.0)              # 10 x (100 + 2 x 5) mm = 110 s
        self.assertIn(estimate_duration_text(110.0), msg)

    def test_percentage_overscan_is_counted(self):
        msg = self.estimate(True, 1, pct=50.0)              # 50 % of 10 mm/s: 5 mm on each side, 110 s
        self.assertIn(estimate_duration_text(110.0), msg)

    def test_overscan_is_added_to_trimmed_rows_only(self):
        arr = np.full((10, 100), 255, np.uint8)
        arr[[2, 7], 20:50] = 0                                     # 2 lines of 30 mm, 8 empty lines
        msg = self.estimate(True, 0, dist=5.0, array=arr)         # 2 x (30 + 2 x 5) mm = 8 s
        self.assertIn(estimate_duration_text(8.0), msg)

    def test_nothing_to_estimate(self):
        job, dialogs = make_job()
        job.estimate()
        self.assertEqual(dialogs.kinds(), ["info"])


if __name__ == "__main__":
    unittest.main()
