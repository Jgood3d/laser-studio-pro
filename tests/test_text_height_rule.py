"""« Hauteur du texte » = hauteur des majuscules dans les quatre outils à texte (dessous de verre, boule de Noël,
guirlande, porte-clés), et conversion unique des réglages enregistrés avant cette règle : la pièce garde la même
taille de texte, et une 2e lecture ne convertit pas de nouveau."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from PyQt6.QtWidgets import QApplication

from laser_studio.plugin_api import cap_height_ratio, missing_glyphs, text_path

_app = QApplication.instance() or QApplication([])
FONT = "Sans Serif"


def _height(polys):
    ys = [y for poly in polys for _, y in poly]
    return max(ys) - min(ys)


class CommonRuleTest(unittest.TestCase):
    def test_capital_h_has_the_requested_height(self):
        """12 mm demandés donnent un « H » de 12 mm (l'ancien dessous de verre en donnait 8,4)."""
        for height in (4.0, 12.0, 40.0):
            self.assertAlmostEqual(text_path("H", FONT, height, True).boundingRect().height(), height, delta=0.05)

    def test_lines_go_down_and_are_centered(self):
        rect = text_path("Hé\nH", FONT, 10.0).boundingRect()
        self.assertLess(rect.top(), -5.0)              # 2e ligne sous la ligne de base de la 1re (Y vers le haut)
        self.assertAlmostEqual(rect.center().x(), 0.0, delta=0.5)

    def test_returned_paths_are_copies(self):
        path = text_path("Léa", FONT, 10.0)
        path.translate(100.0, 0.0)
        self.assertLess(text_path("Léa", FONT, 10.0).boundingRect().left(), 50.0)

    def test_emoji_is_reported(self):
        self.assertEqual(missing_glyphs("Léo 🎄", FONT), "🎄")
        self.assertEqual(missing_glyphs("Léo Ελλάδα", FONT), "")


class CoasterConversionTest(unittest.TestCase):
    def test_coaster_text_is_measured_on_capitals(self):
        from laser_studio_plugins.tools.coaster.generator import CoasterParams, build_coaster
        r = build_coaster(CoasterParams(text="H", text_height_mm=12.0), FONT, True, False)
        self.assertAlmostEqual(_height(r.text_contours), 12.0, delta=0.05)

    def test_saved_coaster_keeps_its_engraving_size(self):
        from laser_studio_plugins.tools.coaster.generator import SETTINGS_VERSION, migrate_settings
        old = {"text_height_mm": 12.0, "font": FONT, "bold": True, "italic": False, "text": "H"}
        new = migrate_settings(old, FONT)
        # Avant : police de 12 mm, donc un « H » de 12 × (hauteur du H / taille de police)
        self.assertAlmostEqual(new["text_height_mm"], 12.0 * cap_height_ratio(FONT, True, False), delta=0.06)
        self.assertEqual(new["settings_version"], SETTINGS_VERSION)
        self.assertEqual(migrate_settings(new, FONT), new)                 # une seule fois
        self.assertEqual(migrate_settings({}, FONT), {})                   # page neuve : rien à convertir


class KeychainConversionTest(unittest.TestCase):
    def test_saved_keychain_keeps_its_text_size(self):
        """Avant, la hauteur réglée était celle du prénom entier ; après conversion, le même prénom a la même
        hauteur."""
        from laser_studio_plugins.tools.keychain.generator import KeychainParams, build_keychain, migrate_settings
        old = {"names": [["Hugo", 1], ["Léa", 2]], "text": "Hugo\nLéa", "text_height_mm": 14.0, "font": FONT,
               "bold": True, "italic": False, "letter_spacing": 100.0}
        new = migrate_settings(old, FONT)
        self.assertNotEqual(new["text_height_mm"], 14.0)             # « g » : majuscules plus petites que le prénom
        r = build_keychain(KeychainParams(text="Hugo", text_height_mm=new["text_height_mm"]), FONT, True, False)
        self.assertAlmostEqual(_height(r.text_contours), 14.0, delta=0.1)
        self.assertEqual(migrate_settings(new, FONT), new)

    def test_keychain_capitals(self):
        from laser_studio_plugins.tools.keychain.generator import KeychainParams, build_keychain
        r = build_keychain(KeychainParams(text="H", text_height_mm=12.0), FONT, True, False)
        self.assertAlmostEqual(_height(r.text_contours), 12.0, delta=0.1)


class OrnamentConversionTest(unittest.TestCase):
    def test_saved_ornament_keeps_its_name_size(self):
        from laser_studio_plugins.tools.ornament.geometry import OrnamentParams
        from laser_studio_plugins.tools.ornament.region import build_ornament_parts, migrate_settings
        old = {"name": "Léonie\nHugo", "name_size": 20.0, "font": FONT, "bold": True, "italic": False}
        new = migrate_settings(old, FONT)
        parts = build_ornament_parts(OrnamentParams(diameter=200.0, name="Léonie", name_size=new["name_size"]),
                                     FONT, True, False)
        self.assertAlmostEqual(parts.geometry.text.height, 20.0, delta=0.1)
        self.assertEqual(migrate_settings(new, FONT), new)

    def test_auto_size_is_not_converted(self):
        from laser_studio_plugins.tools.ornament.region import migrate_settings
        self.assertEqual(migrate_settings({"name": "Emma", "name_size": 0.0}, FONT)["name_size"], 0.0)


class GarlandRuleTest(unittest.TestCase):
    def test_garland_already_measured_capitals(self):
        """La guirlande mesurait déjà le « H » : la règle commune donne la même échelle, rien à convertir."""
        from laser_studio_plugins.tools.garland.generator import TEXT_REF_PX, _font, _glyph
        old = _glyph("H", _font(FONT, True, False)).boundingRect().height()
        self.assertAlmostEqual(cap_height_ratio(FONT, True, False) * TEXT_REF_PX, old, delta=0.5)


if __name__ == "__main__":
    unittest.main()
