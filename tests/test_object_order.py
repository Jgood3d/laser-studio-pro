"""Ordre de la liste « Objets » (vector/object_order.py, gcode/job.py, GrblConfig.object_order) : chaque objet est
fait entièrement avant le suivant, de haut en bas de la liste ; trous, ponts et arcs restent ceux du calque entier."""
import unittest

import support  # noqa: F401

from gcode_reader import burn_paths  # noqa: E402

try:
    import numpy as np
    from laser_studio.gcode.job import build_job_gcode
    from laser_studio.gcode.params import JobParams
    from laser_studio.gcode.raster_objects import RasterItem
    from laser_studio.models.grbl import GrblConfig
    from laser_studio.vector.object_order import loose_objects, object_steps
    from laser_studio.vector.path_checks import remove_duplicates
except ImportError:  # PyQt6 or numpy missing
    build_job_gcode = None

FILL, MARK, CUT = "engrave_fill", "mark", "cut"


def square(cx, cy, half):
    pts = [(cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half), (cx - half, cy + half)]
    return pts + [pts[0]]


def drawing(*objects, **cut_settings):
    """Dessin de bas en haut de la liste : [(mode, contours…)] ; un calque par mode, dans l'ordre gravure, marquage,
    découpe."""
    data = {}
    for mode in (FILL, MARK, CUT):
        layer = {"name": mode, "mode": mode, "power": 50.0, "speed": 1000, "passes": 1, "line_interval": 0.5}
        if mode == CUT:
            layer.update(cut_settings)
        data[mode] = {"layer": layer, "polygons": [], "polygon_groups": [], "group_objects": [], "tab_points": []}
    for number, parts in enumerate(objects):
        for mode, *contours in parts:
            data[mode]["polygons"] += contours
            data[mode]["polygon_groups"].append(contours)
            data[mode]["group_objects"].append(number)
    return data


def params(**values):
    return JobParams(**{**dict(width_mm=10.0, height_mm=10.0, origin_pos="bottom_left", offset_x=0.0, offset_y=0.0,
                               speed_engrave=1000, power_engrave=50.0, laser_cmd="M4", s_max=1000,
                               object_order=True), **values})


def done(text):
    """Ce que fait le G-Code, dans l'ordre : mode de chaque calque, « image » pour une image."""
    names = []
    for line in text.splitlines():
        if line.startswith("; --- CALQUE"):
            names.append(line.split("'")[1])
        elif line.startswith("; image liée"):
            names.append("image")
    return names


def burns(text):
    return sorted(tuple((round(x, 3), round(y, 3)) for x, y, *_ in path) for path in burn_paths(text.splitlines()))


@unittest.skipIf(build_job_gcode is None, "environnement : PyQt6 ou numpy absent")
class OrderTests(unittest.TestCase):
    def test_the_job_follows_the_list_from_top_to_bottom(self):
        cut, fill, mark = (CUT, square(50, 50, 20)), (FILL, square(50, 50, 5)), (MARK, square(120, 50, 5))
        self.assertEqual(done(build_job_gcode(None, params(), drawing([cut], [fill], [mark])).gcode),
                         [MARK, FILL, CUT])
        # The user puts the cut at the top: it comes first, even with the safe cutting order.
        self.assertEqual(done(build_job_gcode(None, params(safe_cut_order=True),
                                              drawing([fill], [mark], [cut])).gcode), [CUT, MARK, FILL])

    def test_off_by_default_the_order_of_the_layers_applies(self):
        self.assertFalse(JobParams.__dataclass_fields__["object_order"].default)
        data = drawing([(FILL, square(50, 50, 5))], [(CUT, square(50, 50, 20))])
        self.assertEqual(done(build_job_gcode(None, params(object_order=False), data).gcode), [FILL, CUT])

    def test_same_layer_objects_follow_the_list_too(self):
        data = drawing(*[[(MARK, square(x, 50, 5))] for x in (100, 20, 60)])
        xs = [path[0][0] for path in burn_paths(build_job_gcode(None, params(), data).gcode.splitlines())]
        self.assertEqual(xs, [55, 15, 95])

    def test_a_group_is_one_object_engraved_then_cut(self):
        group = [(CUT, square(50, 50, 20)), (FILL, square(50, 50, 5))]
        data = drawing([(MARK, square(120, 50, 5))], group)
        self.assertEqual(done(build_job_gcode(None, params(), data).gcode), [FILL, CUT, MARK])

    def test_images_take_their_place_in_the_list(self):
        image = RasterItem(gray=np.zeros((8, 8), np.uint8), alpha=np.full((8, 8), 255, np.uint8), w_mm=4, h_mm=4,
                           affine=(1, 0, 0, 1, 20, 20), algo="Seuil", object_number=1)
        data = drawing([(CUT, square(50, 50, 20))], [], [(FILL, square(50, 50, 5))])
        result = build_job_gcode(None, params(), data, raster_items=[image])
        self.assertEqual(done(result.gcode), [FILL, "image", CUT])
        # Without the option: images first, as before.
        result = build_job_gcode(None, params(object_order=False), data, raster_items=[image])
        self.assertEqual(done(result.gcode), ["image", FILL, CUT])

    def test_neighbouring_fills_which_overlap_are_burnt_once(self):
        data = drawing([(FILL, square(50, 50, 5))], [(FILL, square(53, 50, 5))], [(FILL, square(90, 50, 5))])
        steps = object_steps(data)
        self.assertEqual([len(s.layers_data[FILL]["polygon_groups"]) for s in steps], [1, 2])
        together = build_job_gcode(None, params(object_order=False), data).gcode
        length = sum(abs(p[-1][0] - p[0][0]) for p in burn_paths(together.splitlines()))
        apart = build_job_gcode(None, params(), data).gcode
        self.assertAlmostEqual(sum(abs(p[-1][0] - p[0][0]) for p in burn_paths(apart.splitlines())), length, places=1)

    def test_holes_drawn_as_separate_objects_keep_their_kerf_and_tabs(self):
        """Le trou est un autre objet que la pièce : seul, il serait pris pour un contour extérieur."""
        objects = [(CUT, square(50, 50, 20))], [(CUT, square(50, 50, 6))], [(CUT, square(120, 50, 10))]
        for settings in ({"kerf": True, "kerf_width": 0.4}, {"tabs": True, "tab_count": 2, "tab_width": 1.0},
                         {"lead": True, "lead_radius": 1.0},
                         {"kerf": True, "kerf_width": 0.4, "tabs": True, "tab_count": 2, "tab_width": 1.0},
                         {"kerf": True, "kerf_width": 0.4, "lead": True, "lead_radius": 1.0, "passes": 2}):
            with self.subTest(settings=settings):
                data = drawing(*objects, **settings)
                self.assertEqual(burns(build_job_gcode(None, params(), data).gcode),
                                 burns(build_job_gcode(None, params(object_order=False), data).gcode))

    def test_removed_duplicates_keep_the_objects_in_step(self):
        data = drawing([(MARK, square(20, 20, 5))], [(MARK, square(20, 20, 5))], [(MARK, square(60, 20, 5))])
        self.assertEqual(remove_duplicates(data), 1)
        self.assertEqual(data[MARK]["group_objects"], [0, 2])
        self.assertEqual(len(object_steps(data)), 2)

    def test_objects_done_after_the_cut_around_them_are_reported(self):
        cut, fill, away = (CUT, square(50, 50, 20)), (FILL, square(50, 50, 5)), (FILL, square(120, 50, 5))
        self.assertEqual(loose_objects(drawing([cut], [fill], [away])), set())
        self.assertEqual(loose_objects(drawing([away], [fill], [cut])), {1})
        self.assertEqual(loose_objects(drawing([], [cut]), [(0, (50, 50))]), {0})          # an image
        self.assertEqual(loose_objects(drawing([cut, fill])), set())                        # same group


@unittest.skipIf(build_job_gcode is None, "environnement : PyQt6 ou numpy absent")
class SettingTests(unittest.TestCase):
    def test_saved_in_the_project_and_excludes_piece_by_piece(self):
        grbl = GrblConfig()
        self.assertFalse(grbl.object_order)
        grbl.update(piece_by_piece=True)
        self.assertEqual(grbl.update(object_order=True), {"object_order": True, "piece_by_piece": False})
        self.assertTrue(grbl.to_project()["object_order"])
        grbl.update(piece_by_piece=True)
        self.assertFalse(grbl.object_order)
        grbl.load_project({"object_order": True})
        self.assertEqual((grbl.object_order, grbl.piece_by_piece), (True, False))
        grbl.load_project({})                                   # old project
        self.assertFalse(grbl.object_order)


if __name__ == "__main__":
    unittest.main()
