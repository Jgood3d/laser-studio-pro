"""« Hauteur du texte » = hauteur des majuscules dans les quatre outils à texte (dessous de verre, boule de Noël,
guirlande, porte-clés), et conversion unique des réglages enregistrés avant cette règle : la pièce garde la même
taille de texte, et une 2e lecture ne convertit pas de nouveau."""
import os
import subprocess
import sys
import tempfile
import unittest

import support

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
        self.assertLess(rect.top(), -5.0)              # 2nd line below the baseline of the 1st (Y upwards)
        self.assertAlmostEqual(rect.center().x(), 0.0, delta=0.5)

    def test_returned_paths_are_copies(self):
        path = text_path("Léa", FONT, 10.0)
        path.translate(100.0, 0.0)
        self.assertLess(text_path("Léa", FONT, 10.0).boundingRect().left(), 50.0)

    def test_emoji_is_reported(self):
        self.assertEqual(missing_glyphs("Léo 🎄", FONT), "🎄")
        self.assertEqual(missing_glyphs("Léo Ελλάδα", FONT), "")
        self.assertEqual(missing_glyphs("Le\u0301o", FONT), "")             # accent typed apart from its letter

    @unittest.skipUnless(sys.platform.startswith("linux"), "fontconfig")
    def test_emoji_is_reported_and_not_engraved_without_an_emoji_font(self):
        """Without an emoji font, Qt draws an empty box: it must not pass for the character."""
        fonts = os.path.join(os.path.dirname(support.TESTS), "src", "laser_studio", "resources", "fonts")
        script = ("import support; support.qapp()\n"
                  "from laser_studio.plugin_api import missing_glyphs, text_path\n"
                  "from laser_studio_plugins.tools.garland.generator import _letter_body\n"
                  "print(ascii(missing_glyphs('L\u00e9o \U0001f384', 'Rubik')),\n"
                  "      text_path('\U0001f384', 'Rubik', 10.0).isEmpty(), text_path('L', 'Rubik', 10.0).isEmpty(),\n"
                  "      _letter_body('\U0001f384', 'Rubik', False, False, 40.0, 0.0, False)[0])")
        with tempfile.TemporaryDirectory() as folder:
            config = os.path.join(folder, "fonts.conf")
            with open(config, "w", encoding="utf-8") as handle:
                handle.write(f"<fontconfig><dir>{fonts}</dir><cachedir>{folder}/cache</cachedir></fontconfig>")
            done = subprocess.run([sys.executable, "-c", script], cwd=support.TESTS, capture_output=True, text=True,
                                  timeout=60, env={**os.environ, "FONTCONFIG_FILE": config})
        self.assertEqual(done.stdout.strip(), "'\\U0001f384' True False None", done.stderr)


class CoasterConversionTest(unittest.TestCase):
    def test_coaster_text_is_measured_on_capitals(self):
        from laser_studio_plugins.tools.coaster.generator import CoasterParams, build_coaster
        r = build_coaster(CoasterParams(text="H", text_height_mm=12.0), FONT, True, False)
        self.assertAlmostEqual(_height(r.text_contours), 12.0, delta=0.05)

    def test_saved_coaster_keeps_its_engraving_size(self):
        from laser_studio_plugins.tools.coaster.generator import SETTINGS_VERSION, migrate_settings
        old = {"text_height_mm": 12.0, "font": FONT, "bold": True, "italic": False, "text": "H"}
        new = migrate_settings(old, FONT)
        # Before: 12 mm font, so an "H" of 12 × (H height / font size)
        self.assertAlmostEqual(new["text_height_mm"], 12.0 * cap_height_ratio(FONT, True, False), delta=0.06)
        self.assertEqual(new["settings_version"], SETTINGS_VERSION)
        self.assertEqual(migrate_settings(new, FONT), new)                 # only once
        self.assertEqual(migrate_settings({}, FONT), {})                   # new page: nothing to convert


class KeychainConversionTest(unittest.TestCase):
    def test_saved_keychain_keeps_its_text_size(self):
        """Avant, la hauteur réglée était celle du prénom entier ; après conversion, le même prénom a la même
        hauteur."""
        from laser_studio_plugins.tools.keychain.generator import KeychainParams, build_keychain, migrate_settings
        old = {"names": [["Hugo", 1], ["Léa", 2]], "text": "Hugo\nLéa", "text_height_mm": 14.0, "font": FONT,
               "bold": True, "italic": False, "letter_spacing": 100.0}
        new = migrate_settings(old, FONT)
        self.assertNotEqual(new["text_height_mm"], 14.0)             # "g": capitals smaller than the first name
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
