"""Géométrie pure de la guirlande et du prénom à poser (plugin garland, layout.py), sans Qt."""
import math
import os
import sys
import unittest

import numpy as np

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

from laser_studio_plugins.tools.garland import layout as gl  # noqa: E402


def area(poly):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1])) / 2.0


class ValidationTests(unittest.TestCase):
    def code(self, **changes):
        with self.assertRaises(gl.GarlandError) as caught:
            gl.validate(gl.GarlandParams(**changes))
        return caught.exception.code

    def test_defaults_are_valid(self):
        gl.validate(gl.GarlandParams())
        gl.validate(gl.GarlandParams(mode="stand"))
        gl.validate(gl.GarlandParams(mode="stand", socle="base"))

    def test_text_limits(self):
        self.assertEqual(self.code(text="  \n "), "empty_text")
        self.assertEqual(self.code(text="\n".join("a" * 3 for _ in range(gl.MAX_LINES + 1))), "too_many_lines")
        self.assertEqual(self.code(text="a" * (gl.MAX_CHARS + 1)), "too_long")

    def test_garland_pieces_never_touch(self):
        self.assertEqual(self.code(letter_gap_mm=0.0), "letter_gap")
        gl.validate(gl.GarlandParams(mode="stand", letter_gap_mm=0.0))      # un mot d'un bloc peut se toucher

    def test_holes(self):
        self.assertEqual(self.code(holes=3), "holes")
        self.assertEqual(self.code(hole_d_mm=1.0), "hole_d")

    def test_notch_stays_inside_the_plinth(self):
        self.assertEqual(self.code(mode="stand", plinth_h_mm=6.0, notch_depth_mm=5.0), "notch_depth")
        self.assertEqual(self.code(mode="stand", foot_height_mm=6.0, notch_depth_mm=5.0), "foot_height")

    def test_svg_decor_needs_a_file(self):
        self.assertEqual(self.code(decor="svg"), "svg_missing")

    def test_image_decor_needs_a_file(self):
        self.assertEqual(self.code(decor="image"), "image_missing")

    def test_hole_style(self):
        self.assertEqual(self.code(hole_style="ring"), "hole_style")
        gl.validate(gl.GarlandParams(hole_style="inside"))

    def test_slot_is_plywood_plus_clearance(self):
        self.assertAlmostEqual(gl.GarlandParams(thickness_mm=3.0, clearance_mm=0.1).slot_w_mm, 3.1)


class PolygonTests(unittest.TestCase):
    def test_foot_has_a_centred_slot_of_the_right_size(self):
        foot = gl.foot_polygon(40.0, 14.0, 3.1, 5.0, corner_r=0.0)
        self.assertEqual(gl.bounds_of([foot]), (0.0, 0.0, 40.0, 14.0))
        self.assertAlmostEqual(area(foot), 40.0 * 14.0 - 3.1 * 5.0)       # le sens est trigonométrique : aire > 0
        slot_x = sorted(x for x, y in foot if y == 14.0 - 5.0)
        self.assertAlmostEqual(slot_x[0], (40.0 - 3.1) / 2.0)
        self.assertAlmostEqual(slot_x[-1], (40.0 + 3.1) / 2.0)

    def test_rounded_foot_keeps_its_box(self):
        foot = gl.foot_polygon(40.0, 14.0, 3.1, 5.0)
        x0, y0, x1, y1 = gl.bounds_of([foot])
        self.assertAlmostEqual(x1 - x0, 40.0)
        self.assertAlmostEqual(y1 - y0, 14.0)
        self.assertGreater(area(foot), 0)

    def test_rounded_rect_box(self):
        self.assertEqual(gl.bounds_of([gl.rounded_rect_poly(0, 0, 30, 10, 3)]), (0, 0, 30, 10))


class PositionTests(unittest.TestCase):
    def test_two_holes_near_the_edges(self):
        left, right = gl.hole_xs(0.0, 40.0, 2, 4.5)
        self.assertAlmostEqual(left, 8.0)
        self.assertAlmostEqual(right, 32.0)

    def test_narrow_letter_gets_a_single_central_hole(self):
        self.assertEqual(gl.hole_xs(0.0, 8.0, 2, 4.5), [4.0])
        self.assertEqual(gl.hole_xs(0.0, 8.0, 0, 4.5), [])

    def test_feet_are_in_the_piece_and_apart(self):
        xs = gl.attach_points(0.0, 100.0, 2, 3.1, 80.0)
        self.assertGreaterEqual(len(xs), 2)
        self.assertGreater(min(xs), 1.6)
        self.assertLess(max(xs), 100.0 - 1.6)
        self.assertTrue(all(b - a > 3.1 + 2 * gl.MIN_WALL_MM for a, b in zip(xs, xs[1:])))

    def test_long_word_gets_more_feet(self):
        self.assertGreater(len(gl.attach_points(0.0, 250.0, 2, 3.1, 80.0)), 2)

    def test_too_narrow_for_two_feet_gets_one(self):
        self.assertEqual(gl.attach_points(0.0, 10.0, 2, 3.1, 80.0), [5.0])
        self.assertEqual(gl.attach_points(0.0, 60.0, 1, 3.1, 80.0), [30.0])


class ContourTests(unittest.TestCase):
    square = gl.rect_poly(0, 0, 10, 10)
    hole = gl.rect_poly(3, 3, 7, 7)
    dot = gl.rect_poly(20, 0, 22, 2)

    def test_hole_and_detached_part_are_told_apart(self):
        outers, inners = gl.classify_contours([self.square, self.hole, self.dot])
        self.assertEqual(outers, [self.square, self.dot])
        self.assertEqual(inners, [self.hole])

    def test_island_in_a_hole_is_an_outer_contour(self):
        island = gl.rect_poly(4, 4, 6, 6)
        outers, inners = gl.classify_contours([self.square, self.hole, island])
        self.assertIn(island, outers)
        self.assertEqual(inners, [self.hole])

    def test_top_of_letter(self):
        self.assertEqual(gl.top_y_at([self.square], 5.0), 10.0)
        self.assertIsNone(gl.top_y_at([self.square], 15.0))

    def test_attach_point_finds_the_nearest_material(self):
        self.assertEqual(gl.attach_point([self.square, self.dot], 15.0, 12.0, 22.0), (20.0, 2.0))
        self.assertEqual(gl.attach_point([self.square], 5.0, 0.0, 10.0), (5.0, 10.0))

    def test_pole_of_a_ring_is_in_the_material(self):
        x, y, dist = gl.pole_of_inaccessibility([gl.rect_poly(0, 0, 30, 30), gl.rect_poly(10, 10, 20, 20)])
        self.assertFalse(10 < x < 20 and 10 < y < 20)                      # pas dans le vide central
        self.assertGreaterEqual(dist, 5.0 - 0.3)                            # la bande fait 10 mm de large
        self.assertLess(dist, 6.5)                                          # un peu plus dans l'angle

    def test_pole_of_a_bar(self):
        x, y, dist = gl.pole_of_inaccessibility([gl.rect_poly(0, 0, 30, 10)])
        self.assertAlmostEqual(y, 5.0, delta=0.3)
        self.assertAlmostEqual(dist, 5.0, delta=0.3)


class InsideHoleTests(unittest.TestCase):
    # Un U : deux montants de 10 mm et un fond, sans matière au centre en haut (comme le U ou le J d'une police).
    U = [(0, 0), (30, 0), (30, 40), (20, 40), (20, 10), (10, 10), (10, 40), (0, 40)]

    def test_two_holes_land_in_the_stems_with_wall_all_around(self):
        spots = gl.hole_spots([self.U], 2, 2.0, 2.5, 36.0)
        self.assertEqual(len(spots), 2)
        segs = gl._segments([self.U])
        for x, y in spots:
            self.assertTrue(gl.point_in_polygon(x, y, self.U))
            depth = gl.depth_at(segs, np.array([x]), np.array([y]))[0]
            self.assertGreaterEqual(depth, 2.0 + 2.5 - 1e-6)                # le trou et sa matière tiennent
        self.assertLess(spots[0][0], 15.0)
        self.assertGreater(spots[1][0], 15.0)

    def test_single_hole_in_a_letter_with_no_material_at_the_centre(self):
        (x, y), = gl.hole_spots([self.U], 1, 2.0, 2.5, 36.0)
        self.assertFalse(10.0 < x < 20.0 and y > 10.0)                       # pas dans le vide entre les montants

    def test_narrow_letter_keeps_one_hole_and_a_thin_one_none(self):
        self.assertEqual(len(gl.hole_spots([gl.rect_poly(0, 0, 8, 40)], 2, 2.0, 2.5, 36.0)), 1)
        self.assertEqual(gl.hole_spots([gl.rect_poly(0, 0, 3, 40)], 1, 2.0, 2.5, 36.0), [])

    def test_inside_hole_never_has_less_than_min_wall(self):
        # 6 mm de large, trou de 4 mm : 1 mm de paroi au mieux, sous MIN_WALL_MM : pas de trou (avant : 1 mm accepté).
        self.assertEqual(gl.hole_spots([gl.rect_poly(0, 0, 6, 40)], 1, 2.0, 2.5, 36.0), [])
        letter = [gl.rect_poly(0, 0, 8, 40)]
        (x, y), = gl.hole_spots(letter, 1, 2.0, 1.5, 36.0)         # paroi demandée 1,5 : relevée à 1,6
        depth = gl.depth_at(gl._segments(letter), np.array([x]), np.array([y]))[0]
        self.assertGreaterEqual(depth, 2.0 + gl.MIN_WALL_MM - 1e-6)

    def test_hole_sits_near_the_requested_height(self):
        (x, y), = gl.hole_spots([gl.rect_poly(0, 0, 30, 60)], 1, 2.0, 2.5, 50.0)
        self.assertAlmostEqual(y, 50.0, delta=1.0)
        self.assertAlmostEqual(x, 15.0, delta=1.0)


class MotifTests(unittest.TestCase):
    def test_motif_size_is_its_diameter(self):
        for kind in ("stars", "dots", "hearts", "snowflakes"):
            x0, y0, x1, y1 = gl.bounds_of(gl.motif_polygons(kind, 50.0, 20.0, 10.0))
            self.assertLessEqual(max(x1 - x0, y1 - y0), 10.0 + 1e-6, msg=kind)
            self.assertGreater(max(x1 - x0, y1 - y0), 8.0, msg=kind)
            self.assertAlmostEqual((x0 + x1) / 2.0, 50.0, delta=0.6, msg=kind)

    def test_unknown_motif(self):
        with self.assertRaises(gl.GarlandError):
            gl.motif_polygons("dragon", 0, 0, 5)

    def test_tiles_cover_the_box_without_crowding(self):
        centers = gl.tile_centers((0, 0, 40, 40), 8.0)
        self.assertGreater(len(centers), 10)
        for i, a in enumerate(centers):
            for b in centers[i + 1:]:
                self.assertGreaterEqual(math.dist(a, b), 8.0 * 0.86)


class SplitSuggestionTests(unittest.TestCase):
    def test_longest_line_is_cut_near_its_middle(self):
        self.assertEqual(gl.split_suggestion("Joyeux Noël"), (0, 6))
        self.assertEqual(gl.split_suggestion("Léa\nBonne et heureuse année"), (1, 8))

    def test_nothing_to_cut(self):
        self.assertIsNone(gl.split_suggestion("Maximilien"))
        self.assertIsNone(gl.split_suggestion(" Noël "))                 # blancs du bord : pas une coupure
        self.assertIsNone(gl.split_suggestion("\n".join(["a b"] * gl.MAX_LINES)))


if __name__ == "__main__":
    unittest.main()


def test_fill_layout_validation():
    base = dict(text="A", decor="image", decor_layout="fill", decor_mode="engrave", decor_image=__file__)
    gl.validate(gl.GarlandParams(**base))
    for bad, code in ((dict(decor="stars"), "fill_needs_image"), (dict(decor_mode="cut"), "fill_engrave"),
                      (dict(decor_zoom_pct=5.0), "decor_zoom"), (dict(decor_dx_pct=300.0), "decor_offset")):
        try:
            gl.validate(gl.GarlandParams(**{**base, **bad}))
        except gl.GarlandError as e:
            assert e.code == code
        else:
            raise AssertionError(code)


def test_raster_needs_fill_image():
    for changes in (dict(decor="stars", decor_raster=True),
                    dict(decor="image", decor_image=__file__, decor_layout="single", decor_raster=True)):
        try:
            gl.validate(gl.GarlandParams(text="A", **changes))
        except gl.GarlandError as e:
            assert e.code == "raster_needs_fill"
        else:
            raise AssertionError(changes)


class RasterComposeTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        from PIL import Image
        from laser_studio_plugins.tools.garland import raster as garland_raster
        self.gr = garland_raster

        def sq(x0, y0, x1, y1):
            return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        self.result = gl.GarlandResult(
            pieces=[gl.GarlandPiece("letter", "A", [sq(0, 0, 30, 40), sq(10, 10, 20, 20)], []),
                    gl.GarlandPiece("letter", "B", [sq(40, 0, 70, 40)], []),
                    gl.GarlandPiece("foot", "f", [sq(0, 0, 5, 5)], [])], width=70, height=40)
        self.folder = tempfile.mkdtemp()
        self.path = os.path.join(self.folder, "i.png")
        Image.fromarray(np.zeros((50, 100), np.uint8)).save(self.path)       # tout noir

    def test_only_letters_are_engraved_and_holes_stay_white(self):
        for zoom in (50.0, 100.0, 300.0):
            for scope in ("letter", "line"):
                image, w, h = self.gr.compose_raster(self.result, self.path, zoom, scope)
                self.assertEqual((w, h), (70.0, 40.0))
                a = np.asarray(image)
                ppm = image.size[0] / 70.0
                self.assertEqual(a[int(25 * ppm), int(15 * ppm)], 255)             # trou
                self.assertTrue((a[:, int(31 * ppm):int(39 * ppm)] == 255).all())  # entre les lettres
                self.assertGreater((a < 255).sum(), 0)

    def test_zoom_above_100_still_covers_the_letter(self):
        image, _w, _h = self.gr.compose_raster(self.result, self.path, 300.0, "letter")
        a = np.asarray(image)
        ppm = image.size[0] / 70.0
        self.assertEqual(a[int(5 * ppm), int(5 * ppm)], 0)
        self.assertEqual(a[int(5 * ppm), int(65 * ppm)], 0)

    def test_margin_keeps_the_edge_white(self):
        image, _w, _h = self.gr.compose_raster(self.result, self.path, 100.0, "letter", margin_mm=2.0)
        a = np.asarray(image)
        ppm = image.size[0] / 70.0
        self.assertEqual(a[int(20 * ppm), int(1 * ppm)], 255)
        self.assertEqual(a[int(5 * ppm), int(5 * ppm)], 0)

    def test_unreadable_image(self):
        with self.assertRaises(gl.GarlandError):
            self.gr.compose_raster(self.result, os.path.join(self.folder, "nope.png"))


class NotchTests(unittest.TestCase):
    def test_validation(self):
        gl.validate(gl.GarlandParams(mode="stand", socle="notch", joined=False))
        with self.assertRaises(gl.GarlandError) as ctx:
            gl.validate(gl.GarlandParams(mode="stand", socle="notch", joined=True))
        self.assertEqual(ctx.exception.code, "notch_joined")
        with self.assertRaises(gl.GarlandError) as ctx:
            gl.validate(gl.GarlandParams(mode="stand", socle="notch", joined=False, notch_depth_mm=60.0))
        self.assertEqual(ctx.exception.code, "notch_depth")

    def test_notch_spots_on_a_solid_letter(self):
        def solid(x, y):
            return 0.0 <= x <= 30.0 and 0.0 <= y <= 40.0
        one = gl.notch_spots(solid, 0.0, 30.0, 0.0, 8.0, 3.1, 1)
        self.assertEqual(len(one), 1)
        self.assertAlmostEqual(one[0], 15.0, delta=0.6)
        two = gl.notch_spots(solid, 0.0, 30.0, 0.0, 8.0, 3.1, 2)
        self.assertEqual(len(two), 2)
        self.assertLess(two[0], 10.0)
        self.assertGreater(two[1], 20.0)

    def test_notch_avoids_the_void_between_legs(self):
        """Un A ou un H : rien au milieu, l'encoche se pose dans un jambage."""
        def solid(x, y):
            return 0.0 <= y <= 40.0 and (0.0 <= x <= 10.0 or 20.0 <= x <= 30.0 or (15.0 <= y <= 20.0 and 0 <= x <= 30))
        spots = gl.notch_spots(solid, 0.0, 30.0, 0.0, 8.0, 3.1, 1)
        self.assertEqual(len(spots), 1)
        self.assertTrue(spots[0] < 10.0 or spots[0] > 20.0)

    def test_no_room_for_a_notch(self):
        def point(x, y):                       # pointe d'un V : matière seulement au centre, très étroite
            return abs(x - 15.0) <= 1.0 and 0.0 <= y <= 40.0
        self.assertEqual(gl.notch_spots(point, 0.0, 30.0, 0.0, 8.0, 3.1, 1), [])


class Faces3DTests(unittest.TestCase):
    def test_garland_faces_extrudes_every_piece(self):
        from laser_studio.vector import plate_3d
        sq = lambda x0, y0, x1, y1: [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]  # noqa: E731
        result = gl.GarlandResult(
            pieces=[gl.GarlandPiece("letter", "A", [sq(0, 0, 10, 10)], [sq(2, 2, 4, 4)]),
                    gl.GarlandPiece("foot", "pied", [sq(0, -20, 20, -10)])], width=20, height=30)
        faces = plate_3d.garland_faces(result, 3.0)
        self.assertTrue(faces)
        self.assertEqual({f.kind for f in faces}, {"body", "engrave"})
        top = max(q[2] for f in faces for q in f.points)
        self.assertGreater(top, 3.0 - 1e-6)


class NoBarTests(unittest.TestCase):
    def test_base_without_bar_needs_separate_letters(self):
        gl.validate(gl.GarlandParams(mode="stand", socle="base", plinth_bar=False, joined=False))
        with self.assertRaises(gl.GarlandError) as ctx:
            gl.validate(gl.GarlandParams(mode="stand", socle="base", plinth_bar=False, joined=True))
        self.assertEqual(ctx.exception.code, "bar_joined")
        gl.validate(gl.GarlandParams(mode="stand", socle="base", plinth_bar=True, joined=True))
