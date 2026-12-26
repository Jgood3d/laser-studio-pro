"""Porte-clés à partir d'une image : silhouette, bordure, îlots, anneau, gravure vectorielle (sans Qt)."""
import os
import sys
import tempfile
import unittest

import cv2
import numpy as np
from PIL import Image, ImageDraw

import support  # noqa: F401

from laser_studio.vector import image_masks  # noqa: E402
from laser_studio_plugins.tools.keychain import image as ki  # noqa: E402


def area(poly):
    return abs(ki._area(poly))


def bbox(polys):
    xs = [x for p in polys for x, _ in p]
    ys = [y for p in polys for _, y in p]
    return min(xs), min(ys), max(xs), max(ys)


def contains(poly, x, y):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, y1, x2, y2 = *poly[i], *poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside


class ImageKeychainTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def make(self, name, draw, size=(300, 200), alpha=False):
        img = Image.new("RGBA", size, (0, 0, 0, 0) if alpha else (255, 255, 255, 255))
        draw(ImageDraw.Draw(img))
        path = os.path.join(self.tmp.name, name)
        img.save(path)
        return path

    def params(self, path, **kw):
        base = dict(image_path=path, height_mm=30.0, margin_mm=3.0, ring_position="Gauche", engrave="none")
        base.update(kw)
        return ki.ImageKeychainParams(**base)

    # -- silhouette -----------------------------------------------------------------------------------------
    def test_disc_on_white_background(self):
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun"))
        x0, y0, x1, y1 = bbox(g.base_contours)
        self.assertAlmostEqual(x0, 0.0, places=6)
        self.assertAlmostEqual(y0, 0.0, places=6)
        # 300x200 px image -> 45 x 30 mm; the disc (180 px wide = 27 mm) + 2 x 3 mm of border
        self.assertAlmostEqual(x1 - x0, 27.0 + 6.0, delta=0.5)
        self.assertEqual(len(g.base_contours), 1)

    def test_transparent_png_uses_alpha(self):
        path = self.make("alpha.png", lambda d: d.rectangle((100, 50, 200, 150), fill=(200, 30, 30, 255)), alpha=True)
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun"))
        x0, _, x1, _ = bbox(g.base_contours)
        self.assertAlmostEqual(x1 - x0, 100 / 300 * 45.0 + 6.0, delta=0.6)

    def test_light_logo_on_dark_background(self):
        def draw(d):
            d.rectangle((0, 0, 300, 200), fill=(10, 10, 10, 255))
            d.ellipse((100, 50, 200, 150), fill=(250, 250, 250, 255))
        path = self.make("dark.png", draw)
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun"))
        x0, _, x1, _ = bbox(g.base_contours)
        self.assertAlmostEqual(x1 - x0, 100 / 300 * 45.0 + 6.0, delta=0.6)

    def test_interior_void_is_filled(self):
        def draw(d):
            d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255))
            d.ellipse((120, 70, 180, 130), fill=(255, 255, 255, 255))   # hole in the middle
        path = self.make("ring.png", draw)
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun"))
        self.assertEqual(len(g.base_contours), 1)                       # no hole: solid plate

    def test_isolated_island_bridged_or_not(self):
        def draw(d):
            d.rectangle((20, 70, 90, 130), fill=(0, 0, 0, 255))
            d.rectangle((210, 70, 280, 130), fill=(0, 0, 0, 255))      # 120 px = 18 mm apart > 2 x margin
        path = self.make("two.png", draw)
        free = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", bridge_isolated=False))
        self.assertEqual(len(free.base_contours), 2)
        joined = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", bridge_isolated=True))
        self.assertEqual(len(joined.base_contours), 1)

    def test_envelope_is_one_convex_outline(self):
        def draw(d):
            d.rectangle((20, 70, 90, 130), fill=(0, 0, 0, 255))
            d.rectangle((210, 20, 280, 80), fill=(0, 0, 0, 255))
        path = self.make("env.png", draw)
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", shape="envelope",
                                                   bridge_isolated=False))
        self.assertEqual(len(g.base_contours), 1)

    # -- outline shapes ----------------------------------------------------------------------------------
    def test_frame_shapes_follow_the_image_frame_not_the_content(self):
        # Full-page image without a usable silhouette: the outline follows the image frame (45 x 30 mm) + border
        path = self.make("photo.png", lambda d: d.rectangle((0, 0, 300, 200), fill=(60, 70, 90, 255)))
        for shape in ("rectangle", "rounded"):
            g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", shape=shape, corner_mm=6.0))
            x0, y0, x1, y1 = bbox(g.base_contours)
            self.assertAlmostEqual(x1 - x0, 45.0 + 6.0, delta=0.2, msg=shape)
            self.assertAlmostEqual(y1 - y0, 30.0 + 6.0, delta=0.2, msg=shape)
        sharp = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", shape="rectangle"))
        round_ = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", shape="rounded", corner_mm=6.0))
        self.assertLess(area(round_.base_contours[0]), area(sharp.base_contours[0]) - 5.0)   # cut corners
        self.assertLessEqual(len(sharp.base_contours[0]), 8)                                 # 4 corners
        self.assertGreater(len(round_.base_contours[0]), 12)

    def test_ellipse_contains_the_whole_image_frame(self):
        path = self.make("photo.png", lambda d: d.rectangle((0, 0, 300, 200), fill=(60, 70, 90, 255)))
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", shape="ellipse"))
        outer = g.base_contours[0]
        x0, y0, x1, y1 = bbox(g.base_contours)
        pad_x, pad_y = (x1 - x0 - 45.0) / 2.0, (y1 - y0 - 30.0) / 2.0
        for cx, cy in ((pad_x, pad_y), (pad_x + 45.0, pad_y), (pad_x, pad_y + 30.0), (pad_x + 45.0, pad_y + 30.0)):
            self.assertTrue(contains(outer, cx, cy))                 # the 4 corners of the image are inside the ellipse

    def test_frame_shape_needs_no_object_in_the_image(self):
        path = self.make("blank.png", lambda d: None)                    # plain white background: no silhouette
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", shape="rounded"))
        self.assertEqual(len(g.base_contours), 1)

    def test_threshold_changes_what_counts_as_object(self):
        def draw(d):
            d.rectangle((0, 0, 300, 200), fill=(255, 255, 255, 255))
            d.rectangle((20, 40, 100, 160), fill=(0, 0, 0, 255))         # dark object
            d.rectangle((200, 40, 280, 160), fill=(170, 170, 170, 255))  # light grey object (15 mm further)
        path = self.make("two_greys.png", draw)
        both = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", threshold=200,
                                                      bridge_isolated=False))
        dark_only = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", threshold=100,
                                                           bridge_isolated=False))
        self.assertEqual(len(both.base_contours), 2)
        self.assertEqual(len(dark_only.base_contours), 1)

    def test_smoothing_rounds_the_silhouette(self):
        def draw(d):
            d.rectangle((60, 50, 240, 150), fill=(0, 0, 0, 255))
            d.polygon([(150, 50), (155, 10), (160, 50)], fill=(0, 0, 0, 255))   # thin tip
        path = self.make("spike.png", draw)
        raw = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", margin_mm=1.0, smooth_mm=0.0))
        soft = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", margin_mm=1.0, smooth_mm=3.0))
        self.assertLess(bbox(soft.base_contours)[3], bbox(raw.base_contours)[3] - 0.5)   # the tip is shaved off
        self.assertLess(area(soft.base_contours[0]), area(raw.base_contours[0]))

    # -- offset of the image within the cut ----------------------------------------------------------------
    def test_offset_moves_the_vector_art_but_not_the_cut(self):
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        base = ki.image_keychain_geometry(self.params(path, engrave="vector"))
        moved = ki.image_keychain_geometry(self.params(path, engrave="vector", offset_x_mm=2.0, offset_y_mm=-1.5))
        self.assertEqual(moved.base_contours, base.base_contours)               # the cut does not move
        b0, b1 = bbox(base.art_contours), bbox(moved.art_contours)
        self.assertAlmostEqual(b1[0] - b0[0], 2.0, delta=0.05)
        self.assertAlmostEqual(b1[2] - b0[2], 2.0, delta=0.05)
        self.assertAlmostEqual(b1[1] - b0[1], -1.5, delta=0.05)
        self.assertAlmostEqual(b1[3] - b0[3], -1.5, delta=0.05)

    def test_offset_moves_the_raster_crop_the_other_way(self):
        # Image slid by +2 mm to the right and +1 mm upwards: the piece area covers pixels further left
        # and lower in the source image (6.67 px/mm: 2 mm = 13 px, 1 mm = 7 px); the frame does not change.
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        a = ki.image_keychain_geometry(self.params(path, engrave="raster"))
        b = ki.image_keychain_geometry(self.params(path, engrave="raster", offset_x_mm=2.0, offset_y_mm=1.0))
        self.assertEqual(b.base_contours, a.base_contours)
        self.assertAlmostEqual(b.crop_px[0] - a.crop_px[0], -13, delta=1)
        self.assertAlmostEqual(b.crop_px[2] - a.crop_px[2], -13, delta=1)
        self.assertAlmostEqual(b.crop_px[1] - a.crop_px[1], 7, delta=1)
        self.assertAlmostEqual(b.crop_px[3] - a.crop_px[3], 7, delta=1)
        for u, v in zip(a.image_box, b.image_box):
            self.assertAlmostEqual(u, v, delta=0.15)

    def test_offset_raster_and_vector_agree(self):
        # Same image, same offset: the disc engraved as vector and the disc the raster would put in the
        # frame (left edge of the disc = column 60 of the source image) land at the same place.
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        kw = dict(offset_x_mm=2.0, offset_y_mm=1.0)
        vec = ki.image_keychain_geometry(self.params(path, engrave="vector", **kw))
        ras = ki.image_keychain_geometry(self.params(path, engrave="raster", **kw))
        k = 300 / 45.0
        left, top, right, bottom = ras.crop_px
        bx, by, bw, bh = ras.image_box
        disc_left_raster = bx + (60 - left) / k
        disc_top_raster = by + (bottom - 20) / k            # top of the disc: row 20 of the source image
        v = bbox(vec.art_contours)
        self.assertAlmostEqual(v[0], disc_left_raster, delta=0.2)
        self.assertAlmostEqual(v[3], disc_top_raster, delta=0.2)

    # -- AI cut-out ---------------------------------------------------------------------------------------
    def test_ai_mask_unavailable_is_a_clear_error(self):
        import types
        fake = types.ModuleType("stencil_studio.subject_ai")
        fake.has_runtime = lambda: False
        fake.mask = lambda rgb, valid=None: None
        pkg = types.ModuleType("stencil_studio")
        pkg.subject_ai = fake
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        saved = {k: sys.modules.get(k) for k in ("stencil_studio", "stencil_studio.subject_ai")}
        sys.modules["stencil_studio"], sys.modules["stencil_studio.subject_ai"] = pkg, fake
        try:
            with self.assertRaises(ki.KeychainImageError) as ctx:
                ki.image_keychain_geometry(self.params(path, mask_source="ai"))
            self.assertEqual(ctx.exception.code, "ai_unavailable")
            fake.has_runtime = lambda: True                              # model present but subject not found
            with self.assertRaises(ki.KeychainImageError) as ctx:
                ki.image_keychain_geometry(self.params(path, mask_source="ai"))
            self.assertEqual(ctx.exception.code, "ai_failed")
            fake.mask = lambda rgb, valid=None: (np.arange(rgb.shape[1])[None, :] < rgb.shape[1] // 2).repeat(
                rgb.shape[0], 0).astype(np.uint8)                        # subject = left half
            g = ki.image_keychain_geometry(self.params(path, mask_source="ai", ring_position="Aucun"))
            x0, _, x1, _ = bbox(g.base_contours)
            # 22.5 mm subject + 3 mm border on each side
            self.assertAlmostEqual(x1 - x0, 22.5 + 2 * 3.0, delta=0.6)
        finally:
            for k, v in saved.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v

    def test_ai_text_mask_keeps_thin_text_the_ai_misses(self):
        import types
        fake = types.ModuleType("stencil_studio.subject_ai")
        fake.has_runtime = lambda: True
        def only_disc(rgb, valid=None):                                   # the AI only sees the disc, not the slogan
            m = np.zeros(rgb.shape[:2], np.uint8)
            cv2.circle(m, (rgb.shape[1] // 2, rgb.shape[0] // 3), rgb.shape[0] // 4, 1, -1)
            return m
        fake.mask = only_disc
        pkg = types.ModuleType("stencil_studio")
        pkg.subject_ai = fake

        def draw(d):
            d.ellipse((100, 10, 200, 90), fill=(0, 0, 0, 255))
            d.line((40, 150, 260, 150), fill=(60, 60, 200, 255), width=3)     # thin slogan, at the bottom
        path = self.make("tagline.png", draw)
        saved = {k: sys.modules.get(k) for k in ("stencil_studio", "stencil_studio.subject_ai")}
        sys.modules["stencil_studio"], sys.modules["stencil_studio.subject_ai"] = pkg, fake
        try:
            ai = ki.image_keychain_geometry(self.params(path, mask_source="ai", ring_position="Aucun"))
            both = ki.image_keychain_geometry(self.params(path, mask_source="ai_text", ring_position="Aucun"))
        finally:
            for k, v in saved.items():
                if v is None:
                    sys.modules.pop(k, None)
                else:
                    sys.modules[k] = v
        self.assertGreater(both.height, ai.height + 3.0)                  # the cut goes down to the slogan
        self.assertGreater(both.width, ai.width)

    # -- cache of the image and the mask ----------------------------------------------------------------------
    def counted(self, name, calls):
        original = getattr(ki, name)

        def wrapper(*args, **kw):
            calls.append(name)
            return original(*args, **kw)
        setattr(ki, name, wrapper)
        self.addCleanup(setattr, ki, name, original)

    def test_image_and_ai_mask_are_kept_between_steps(self):
        calls = []
        self.counted("_load_rgba", calls)
        def fake_ai(rgba):                                                # AI cut-out: the dark one
            calls.append("ai")
            return np.where(rgba[:, :, 0] < 128, 255, 0).astype(np.uint8)
        self.addCleanup(setattr, ki, "ai_mask", ki.ai_mask)
        ki.ai_mask = fake_ai
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        first = ki.image_keychain_geometry(self.params(path, mask_source="ai"))
        self.assertEqual(calls, ["_load_rgba", "ai"])
        # Ring, border, offset, smoothing: neither rereading nor cut-out
        for kw in ({"ring_position": "Droite"}, {"margin_mm": 5.0}, {"offset_x_mm": 2.0}, {"smooth_mm": 1.0},
                   {"threshold": 90}):
            ki.image_keychain_geometry(self.params(path, mask_source="ai", **kw))
        self.assertEqual(calls, ["_load_rgba", "ai"])
        # The threshold changes the "AI + text" mask: it is redone, but the AI cut-out and the image are reused
        ki.image_keychain_geometry(self.params(path, mask_source="ai_text", threshold=60))
        self.assertEqual(calls, ["_load_rgba", "ai"])
        again = ki.image_keychain_geometry(self.params(path, mask_source="ai"))
        self.assertEqual(again.base_contours, first.base_contours)
        # Image modified on disk: reread
        Image.new("RGBA", (300, 200), (0, 0, 0, 255)).save(path)
        os.utime(path, ns=(1, 1))
        ki.image_keychain_geometry(self.params(path, mask_source="ai"))
        self.assertEqual(calls, ["_load_rgba", "ai", "_load_rgba", "ai"])

    def test_cache_keeps_four_images_at_most(self):
        paths = [self.make(f"disc{i}.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
                 for i in range(5)]
        for path in paths:
            ki.image_keychain_geometry(self.params(path))
        self.assertLessEqual(len(ki._MASK_CACHE), ki.MASK_CACHE_MAX)
        cached = {key[0][0] for key in ki._MASK_CACHE}
        self.assertNotIn(os.path.abspath(paths[0]), cached)                  # the oldest one is out
        self.assertIn(os.path.abspath(paths[-1]), cached)

    # -- ring ---------------------------------------------------------------------------------------------
    def test_ring_adds_a_hole_inside_the_outer_contour(self):
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        without = ki.image_keychain_geometry(self.params(path, ring_position="Aucun"))
        for position in ("Gauche", "Droite", "Haut"):
            g = ki.image_keychain_geometry(self.params(path, ring_position=position))
            self.assertEqual(len(g.base_contours), 2, position)         # outer + hole
            outer, hole = g.base_contours
            self.assertGreater(area(outer), area(without.base_contours[0]))
            self.assertAlmostEqual(area(hole), np.pi * 2.0 ** 2, delta=0.8)   # 4 mm diameter hole
            cx = sum(x for x, _ in hole) / len(hole)
            cy = sum(y for _, y in hole) / len(hole)
            self.assertTrue(contains(outer, cx, cy), position)          # the hole is in the material
        left = ki.image_keychain_geometry(self.params(path, ring_position="Gauche"))
        right = ki.image_keychain_geometry(self.params(path, ring_position="Droite"))
        hx = lambda g: sum(x for x, _ in g.base_contours[1]) / len(g.base_contours[1])   # noqa: E731
        self.assertLess(hx(left), left.width / 2)
        self.assertGreater(hx(right), right.width / 2)
        top = ki.image_keychain_geometry(self.params(path, ring_position="Haut"))
        hy = sum(y for _, y in top.base_contours[1]) / len(top.base_contours[1])
        self.assertGreater(hy, top.height / 2)                           # "Top" = at the top (Y upwards)

    # -- engraving --------------------------------------------------------------------------------------------
    def test_vector_engraving_sits_inside_the_cut(self):
        def draw(d):
            d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255))
            d.ellipse((120, 70, 180, 130), fill=(255, 255, 255, 255))
        path = self.make("art.png", draw)
        g = ki.image_keychain_geometry(self.params(path, engrave="vector"))
        self.assertGreaterEqual(len(g.art_contours), 2)                 # disc + hole (even-odd)
        outer = g.base_contours[0]
        ax0, ay0, ax1, ay1 = bbox(g.art_contours)
        bx0, by0, bx1, by1 = bbox([outer])
        self.assertGreaterEqual(ax0, bx0 - 0.1)
        self.assertLessEqual(ax1, bx1 + 0.1)
        self.assertGreaterEqual(ay0, by0 - 0.1)
        self.assertLessEqual(ay1, by1 + 0.1)
        # the image is centred in the 3 mm border (full-frame drawing: 27 mm wide)
        self.assertAlmostEqual(ax1 - ax0, 27.0, delta=0.6)

    def test_vector_art_is_not_mirrored(self):
        # A square at the top left of the image must stay at the top left of the piece (Y upwards)
        path = self.make("corner.png", lambda d: d.rectangle((0, 0, 100, 60), fill=(0, 0, 0, 255)))
        g = ki.image_keychain_geometry(self.params(path, ring_position="Aucun", engrave="vector", margin_mm=1.0))
        ax0, ay0, ax1, ay1 = bbox(g.art_contours)
        bx0, by0, bx1, by1 = bbox(g.base_contours)
        self.assertAlmostEqual(ax0, 1.0, delta=0.2)                     # stuck to the left (1 mm border)
        self.assertAlmostEqual(ay1, by1 - 1.0, delta=0.2)               # stuck to the top

    def test_raster_mode_gives_the_image_box(self):
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        g = ki.image_keychain_geometry(self.params(path, engrave="raster"))
        self.assertEqual(g.art_contours, [])
        # The raster image covers the whole piece (border and ring included), to within a fraction of a pixel
        x, y, w, h = g.image_box
        self.assertAlmostEqual(x, 0.0, delta=0.1)
        self.assertAlmostEqual(y, 0.0, delta=0.1)
        self.assertAlmostEqual(w, g.width, delta=0.15)
        self.assertAlmostEqual(h, g.height, delta=0.15)
        # Crop in source pixels (300 x 200 px = 45 x 30 mm, 6.67 px/mm): overflows on the left (ring) and around
        left, top, right, bottom = g.crop_px
        self.assertLess(left, 60)
        self.assertGreater(right, 240)
        self.assertLess(top, 20)
        self.assertGreater(bottom, 180)
        self.assertAlmostEqual((right - left) / (300 / 45.0), w, delta=0.01)   # same scale as the frame
        self.assertAlmostEqual((bottom - top) / (200 / 30.0), h, delta=0.01)
        # The disc (60..240 px) is indeed in its place: its right edge is 3 mm (the border) from the piece edge,
        # and its bottom / top edge too (24 mm high + 2 x 3 mm = 30 mm... minus the image height)
        k = 300 / 45.0
        bx0, by0, bx1, by1 = bbox(g.base_contours)
        self.assertAlmostEqual(bx1 - (x + (240 - left) / k), 3.0, delta=0.15)
        self.assertAlmostEqual(by1 - (y + (bottom - 20) / k), 3.0, delta=0.15)   # top of the disc: row 20 of the image

    def test_centerline_setting_is_reported(self):
        from laser_studio.image.vectorize import ConversionSettings
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        g = ki.image_keychain_geometry(self.params(path, engrave="vector",
                                                   vectorize=ConversionSettings(centerline=True)))
        self.assertIn("centerline_ignored", g.warnings)

    # -- errors --------------------------------------------------------------------------------------------
    def test_errors_carry_a_code(self):
        def code(**kw):
            with self.assertRaises(ki.KeychainImageError) as ctx:
                ki.image_keychain_geometry(ki.ImageKeychainParams(**kw))
            return ctx.exception.code
        self.assertEqual(code(), "no_image")
        self.assertEqual(code(image_path="/nulle/part.png"), "image_missing")
        path = self.make("blank.png", lambda d: None)
        self.assertEqual(code(image_path=path), "image_empty")
        self.assertEqual(code(image_path=path, height_mm=2.0), "image_height")
        self.assertEqual(code(image_path=path, margin_mm=0.1), "margin")
        self.assertEqual(code(image_path=path, ring_hole_d=8.5), "ring_hole")
        self.assertEqual(code(image_path=path, engrave="autre"), "image_engrave")
        self.assertEqual(code(image_path=path, shape="triangle"), "shape")
        self.assertEqual(code(image_path=path, threshold=300), "threshold")
        self.assertEqual(code(image_path=path, smooth_mm=-1.0), "smooth")
        self.assertEqual(code(image_path=path, corner_mm=500.0), "corner")
        self.assertEqual(code(image_path=path, mask_source="x"), "mask_source")
        self.assertEqual(code(image_path=path, offset_x_mm=500.0), "offset")

    def test_piece_mask_keeps_only_the_material(self):
        """Le raster couvre le rectangle de la pièce : le masque blanchit ce qui est hors découpe (coins, trou)."""
        path = self.make("disc.png", lambda d: d.ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255)))
        g = ki.image_keychain_geometry(self.params(path, engrave="raster"))
        bx, by, bw, bh = g.image_box
        size = (g.crop_px[2] - g.crop_px[0], g.crop_px[3] - g.crop_px[1])
        mask = image_masks.piece_mask(g.base_contours, g.image_box, size)
        self.assertEqual(mask.shape, (size[1], size[0]))
        self.assertEqual(mask[0, 0], 0)                              # corner of the image: outside the silhouette
        self.assertEqual(mask[0, -1], 0)
        self.assertEqual(mask[-1, 0], 0)
        self.assertEqual(mask[-1, -1], 0)
        self.assertEqual(mask[size[1] // 2, size[0] // 2], 255)      # centre of the object: in the material
        # the ring hole (smallest outline) is not material
        hole = min(g.base_contours, key=area)
        cx = sum(x for x, _ in hole) / len(hole)
        cy = sum(y for _, y in hole) / len(hole)
        px, py = int((cx - bx) / bw * size[0]), int((by + bh - cy) / bh * size[1])
        self.assertEqual(mask[py, px], 0)
        # the share of material matches the area of the cut (outer area - hole)
        expected = (area(g.base_contours[0]) - area(hole)) / (bw * bh)
        self.assertAlmostEqual((mask > 0).mean(), expected, delta=0.02)


if __name__ == "__main__":
    unittest.main()
