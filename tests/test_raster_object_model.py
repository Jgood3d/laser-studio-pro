"""RasterObject : image liée à sa pièce dans le modèle vectoriel (groupes, sérialisation, extraction pour le job)."""
import unittest

import numpy as np

from laser_studio.models.vector_objects import GroupObject, RasterObject, ShapeObject, VectorObject
from laser_studio.vector.layer_data import extract_raster_items


def make_raster(**kwargs):
    gray = np.full((20, 40), 255, np.uint8)
    gray[:10] = 0
    raster = RasterObject(width_mm=20.0, height_mm=10.0, **kwargs)
    raster.set_image(gray)
    return raster


class RasterObjectModelTests(unittest.TestCase):
    def test_serialisation_round_trip_keeps_image(self):
        raster = make_raster(x_mm=3.0, y_mm=4.0, layer_id=2)
        copy = VectorObject.from_dict(raster.to_dict())
        self.assertIsInstance(copy, RasterObject)
        self.assertEqual((copy.x_mm, copy.y_mm, copy.width_mm), (3.0, 4.0, 20.0))
        self.assertTrue((copy.image_arrays()[0] == raster.image_arrays()[0]).all())
        self.assertNotIn("_arrays", raster.to_dict())

    def test_raster_is_not_engraved_as_a_vector(self):
        self.assertEqual(make_raster().engraving_parts(), [])

    def test_group_outline_ignores_the_image(self):
        shape = ShapeObject(width_mm=10.0, height_mm=10.0, x_mm=0, y_mm=0)
        raster = make_raster(x_mm=-5.0, y_mm=-5.0)
        group = GroupObject([shape, raster])
        box = group.world_path().boundingRect()
        self.assertAlmostEqual(box.width(), 10.0, places=3)

    def test_image_follows_a_moved_group(self):
        shape = ShapeObject(width_mm=10.0, height_mm=10.0, x_mm=0, y_mm=0)
        raster = make_raster(x_mm=0.0, y_mm=0.0)
        group = GroupObject([shape, raster])
        group.x_mm += 50.0
        items = extract_raster_items([group])
        self.assertEqual(len(items), 1)
        x_min = min(items[0].affine[4], items[0].affine[4] + items[0].affine[0] * items[0].w_mm)
        self.assertAlmostEqual(x_min, group.world_path().boundingRect().left(), places=3)


if __name__ == "__main__":
    unittest.main()
