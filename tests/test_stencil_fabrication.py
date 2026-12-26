"""Stencil Studio : ce qui sort de la découpe. Rien ne tombe, la taille demandée est tenue, les ponts relient les
îlots (core/plate.add_bridges, distance d'OpenCV), les attaches trop fines se voient et s'élargissent
(core/quality.py), la copie de travail d'une grande photo ne change pas le cadre (models/session.py)."""
import io
import os
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))

try:
    import cv2
    import numpy as np
    from PIL import Image

    from stencil_studio import core, spec
    from stencil_studio.controllers.service import StudioService
    from stencil_studio.core import quality
    from stencil_studio.core.plate import add_bridges
    from stencil_studio.models import frame as fm
    from stencil_studio.models.session import StudioSession
except ImportError:          # OpenCV, SciPy absents
    StudioService = None

IMAGE = os.path.join(REPO, "src", "stencil_studio", "exemple", "girl1.png")


def compute(service, style, work=600, **extra):
    """Résultat (core.Result) et réglages du style `style` (« » : réglages de départ) sur toute la photo."""
    s = spec.load()
    state = s.defaults()
    state.update(s.presets.get(style, {}))
    params = dict(s.request_params(state), ai_subject=False, **extra)
    iw, ih = service.session.img.size
    frame = fm.request_frame(state, iw, ih, fm.centered_frame(state, iw, ih))
    service.preview_result({"seq": 1, "params": params, "frame": frame, "work": work})
    return service.cache.result, core.Params.from_dict(params)


@unittest.skipIf(StudioService is None, "environnement : OpenCV / SciPy non importables ici")
class FabricationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.service = StudioService(StudioSession())
        with open(IMAGE, "rb") as f:
            cls.service.load_image(f.read(), "girl1.png")

    def test_nothing_falls_and_the_size_is_kept(self):
        for style in ("", "portrait", "silhouette", "halftone", "lowpoly"):
            with self.subTest(style=style):
                res, p = compute(self.service, style)
                self.assertEqual(quality.report(res, p)["falling"], 0)
                pts = np.vstack(res.polys_mm)
                side = max(np.ptp(pts[:, 0]), np.ptp(pts[:, 1]))
                self.assertAlmostEqual(side, p.size_mm, delta=1.0)

    def test_removed_details_are_shown(self):
        res, p = compute(self.service, "portrait")
        report = quality.report(res, p)
        self.assertGreater(report["removed"], 0)
        self.assertGreater(report["removed_mm2"], 0)
        image = quality.paint(core.render_view(res, "result"), res, p)
        self.assertTrue((image == quality.REMOVED_RGB).all(axis=2).any())

    def test_thin_necks_are_found_then_widened(self):
        res, p = compute(self.service, "portrait", work=1200)
        self.assertGreater(quality.report(res, p)["thin_mm"], 0)
        res, p = compute(self.service, "portrait", work=1200, thicken_necks=True)
        report = quality.report(res, p)
        self.assertEqual((report["thin_mm"], report["falling"]), (0.0, 0))


@unittest.skipIf(StudioService is None, "environnement : OpenCV / SciPy non importables ici")
class BridgeTests(unittest.TestCase):
    def test_islands_are_linked_or_dropped(self):
        mat = np.zeros((200, 200), np.uint8)
        cv2.rectangle(mat, (0, 0), (199, 199), 1, 10)               # anneau = pièce principale
        cv2.circle(mat, (100, 100), 30, 1, -1)                       # îlot : relié
        cv2.circle(mat, (40, 40), 2, 1, -1)                          # miette : retirée
        out, bridges, linked, dropped = add_bridges(mat, None, 1.5, 4.0, min_island_mm2=3.0, max_bridge_mm=20.0)
        self.assertEqual((linked, dropped), (1, 1))
        self.assertEqual(cv2.connectedComponents(out, connectivity=8)[0], 2)
        self.assertTrue(bridges.any())

    def test_far_islands_are_dropped(self):
        mat = np.zeros((400, 400), np.uint8)
        cv2.rectangle(mat, (0, 0), (399, 399), 1, 6)
        cv2.circle(mat, (200, 200), 40, 1, -1)                       # à 39 mm : trop loin pour un pont de 8 mm
        _out, _bridges, linked, dropped = add_bridges(mat, None, 1.5, 4.0)
        self.assertEqual((linked, dropped), (0, 1))


@unittest.skipIf(StudioService is None, "environnement : OpenCV / SciPy non importables ici")
class StyleGuessTests(unittest.TestCase):
    def test_photo_drawing_and_logo(self):
        from stencil_studio.core.colors import guess_style
        photo = np.array(Image.open(IMAGE).convert("RGB"))
        drawing = np.full((600, 600, 3), 255, np.uint8)
        for r in range(40, 280, 40):
            cv2.circle(drawing, (300, 300), r, (0, 0, 0), 2)                    # traits fins
        logo = np.full((600, 600, 3), 255, np.uint8)
        cv2.circle(logo, (300, 300), 220, (20, 20, 20), -1)                    # aplat
        self.assertEqual([guess_style(i) for i in (photo, drawing, logo)], ["portrait", "lineart", "silhouette"])


@unittest.skipIf(StudioService is None, "environnement : OpenCV / SciPy non importables ici")
class WorkingCopyTests(unittest.TestCase):
    def test_large_photo_is_reduced_once_and_frames_stay_the_same(self):
        big = Image.open(IMAGE).convert("RGB").resize((3600, 3600))
        buf = io.BytesIO()
        big.save(buf, "PNG")
        session = StudioSession()
        session.load_image(buf.getvalue(), "big.png")
        self.assertEqual(session.work.size, (2400, 2400))
        self.assertEqual(session.img.size, (3600, 3600))              # l'original reste, pour les cadres serrés
        wide = session.crop((0, 0, 3600, 3600), 600)
        self.assertEqual(wide.shape, (600, 600, 3))
        tight = session.crop((1000, 1000, 1500, 1500), 600)          # 333 px dans la copie : l'original sert
        self.assertEqual(tight.shape, (600, 600, 3))
        self.assertTrue(session.disp_jpeg.startswith(b"\xff\xd8"))    # JPEG de la page, fait à la demande


if __name__ == "__main__":
    unittest.main()
