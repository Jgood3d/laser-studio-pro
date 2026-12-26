"""Moteur de la séparation couleur / verre (image/separation.py), seul, sans Qt : engraissement du point, calque
couleur, cadrage, tonalité de la plaque, calque d'impression et PDF A4 (portrait, paysage, trop grand)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    import numpy as np
    from PIL import Image
    from laser_studio.image import separation as engine
except ImportError:  # numpy, Pillow manquants
    engine = None


@unittest.skipIf(engine is None, "numpy / Pillow non importables ici")
class SeparationEngineTests(unittest.TestCase):
    def test_no_module_of_qt_is_needed(self):
        with open(engine.__file__, encoding="utf-8") as f:
            self.assertNotIn("PyQt6", f.read())

    def test_dot_gain_compensation(self):
        tone = np.linspace(0, 1, 11, dtype=np.float32)
        np.testing.assert_array_equal(engine.compenser_gain_point(tone, 0.0), tone)
        out = engine.compenser_gain_point(tone, 0.1)
        self.assertAlmostEqual(float(out[0]), 0.0, places=4)          # extrémités gardées
        self.assertAlmostEqual(float(out[-1]), 1.0, places=4)
        self.assertTrue((out[1:-1] < tone[1:-1]).all())               # tons moyens assombris : moins de verre dégagé
        self.assertTrue((np.diff(out) > 0).all())                     # l'ordre des tons est gardé

    def test_colour_layer_keeps_the_hue_at_full_lightness(self):
        pixels = np.array([[[128, 128, 128], [200, 0, 0], [0, 0, 0]]], dtype=np.uint8)
        layer = engine.calculer_calque_couleur(pixels, saturation=1.0, clarte=1.0)
        np.testing.assert_allclose(layer[0, 0], (1, 1, 1), atol=1e-6)  # gris : blanc (la tonalité est gravée)
        np.testing.assert_allclose(layer[0, 1], (1, 0, 0), atol=1e-6)  # rouge sombre : rouge pur
        darker = engine.calculer_calque_couleur(pixels, saturation=1.0, clarte=0.5)
        np.testing.assert_allclose(darker[0, 0], (0.5, 0.5, 0.5), atol=1e-6)
        self.assertAlmostEqual(float(engine.tonalite_v(pixels)[0, 1]), 200 / 255, places=5)

    def test_framing(self):
        self.assertEqual(engine.boite_recadrage(300, 200, 1.0), (50.0, 0.0, 250.0, 200.0))
        self.assertEqual(engine.boite_recadrage(300, 200, 1.0, zoom=2.0, ox=0.0, oy=0.0), (0.0, 0.0, 100.0, 100.0))
        image = Image.new("RGB", (300, 200), "red")
        self.assertEqual(engine.cadrer(image, 50, 80).size, (50, 80))
        self.assertEqual(engine.cadrer(image, 50, 80, cadrage=1).size, (50, 80))

    def test_plate_tone_density(self):
        image = Image.new("RGB", (300, 200), (255, 0, 0))
        tone = engine.tonalite_plaque(image, 150.0, 100.0, 10.0)
        self.assertEqual((tone.mode, tone.size), ("L", (2000, 1333)))   # au moins 2000 px sur le grand côté
        big = engine.tonalite_plaque(image, 1000.0, 500.0, 10.0)
        self.assertEqual(big.size, (6000, 3000))                        # au plus 6000 px

    def test_print_layer_size_and_mirror(self):
        image = Image.new("RGB", (300, 200), (255, 0, 0))
        image.paste((0, 0, 255), (0, 0, 150, 200))
        layer = engine.calque_impression(image, 25.4, 12.7, 100, cadrage=(1, 1.0, 0.5, 0.5), saturation=1.0)
        self.assertEqual(layer.size, (100, 50))
        self.assertEqual(layer.getpixel((5, 25)), (0, 0, 255))
        mirrored = engine.calque_impression(image, 25.4, 12.7, 100, cadrage=(1, 1.0, 0.5, 0.5), saturation=1.0,
                                            miroir=True)
        self.assertEqual(mirrored.getpixel((5, 25)), (255, 0, 0))

    def test_a4(self):
        self.assertTrue(engine.tient_sur_a4(210, 297))
        self.assertTrue(engine.tient_sur_a4(297, 210))                  # paysage
        self.assertFalse(engine.tient_sur_a4(320, 150))
        w, h = engine.ramener_a4(320, 150)
        self.assertTrue(engine.tient_sur_a4(w, h))
        self.assertAlmostEqual(w / h, 320 / 150, places=2)
        self.assertEqual(engine.ramener_a4(100, 50), (100, 50))          # déjà sur A4 : inchangée

    def test_pdf_on_a4_portrait_landscape_or_not_at_all(self):
        layer = Image.new("RGB", (100, 50), "blue")
        with tempfile.TemporaryDirectory() as folder:
            pdf = os.path.join(folder, "p.pdf")
            self.assertTrue(engine.generer_pdf_impression(layer, 50, pdf, 150, 100))
            self.assertGreater(os.path.getsize(pdf), 0)
            self.assertTrue(engine.generer_pdf_impression(layer, 50, pdf, 280, 200))     # paysage
            missing = os.path.join(folder, "trop_grand.pdf")
            self.assertFalse(engine.generer_pdf_impression(layer, 50, missing, 320, 150))
            self.assertFalse(os.path.exists(missing))


if __name__ == "__main__":
    unittest.main()
