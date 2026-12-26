"""Fenêtre du porte-clés rangée en sections : repli mémorisé, sections du mode prénom / image, curseurs liés aux
champs, boutons côte à côte, « Poser 10 porte-clés » dans la fenêtre des générateurs, largeur qui tient sur un écran de
1366 × 768 dans les quatre langues."""
import json
import os
import subprocess
import sys
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

try:
    from PyQt6 import sip
    from PyQt6.QtGui import QIcon
    from PyQt6.QtWidgets import QApplication, QSlider

    from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
    from laser_studio.models.layers import LaserLayer
    from laser_studio.i18n import tr
    from laser_studio.ui.dialogs.generators.dialog import GeneratorsDialog
    from laser_studio_plugins.tools.keychain import PLUGIN
    HAS_QT = True
except ImportError:  # pragma: no cover - sans Qt
    HAS_QT = False


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class KeychainSectionsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()  # polices embarquées d'abord : le Rubik du système peut être illisible (Fedora)
        from laser_studio import plugin_loader
        plugin_loader.tool_plugins()                           # textes du porte-clés (texts.py du plugin)

    def open(self, **saved):
        layers = [LaserLayer("Découpe", mode=MODE_CUT), LaserLayer("Gravure", mode=MODE_FILL)]
        dialog = PLUGIN.dialog(None, layers, {"text": "Emma", **saved}, (0.0, 0.0))
        self.addCleanup(lambda: sip.isdeleted(dialog) or dialog.deleteLater())
        return dialog

    def test_rare_sections_start_folded_and_the_fold_is_remembered(self):
        dialog = self.open()
        self.assertEqual(sorted(dialog.settings()["folded_sections"]), ["layers", "sheet"])
        dialog.sections["ring"].header.click()                 # replier « Anneau »
        dialog.sections["sheet"].header.click()                # déplier « Planche »
        saved = dialog.settings()
        self.assertEqual(sorted(saved["folded_sections"]), ["layers", "ring"])
        again = self.open(**saved)
        self.assertFalse(again.sections["ring"].is_expanded())
        self.assertTrue(again.sections["sheet"].is_expanded())
        self.assertTrue(again.sections["ring"].body.isHidden())

    def test_sections_follow_the_source(self):
        dialog = self.open(source="text")
        dialog._show_source_rows()
        self.assertFalse(dialog.sections["text"].isHidden())
        self.assertTrue(dialog.sections["image"].isHidden())
        self.assertTrue(dialog.sections["engraving"].isHidden())
        dialog.combo_source.setCurrentIndex(dialog.combo_source.findData("image"))
        dialog._show_source_rows()
        self.assertTrue(dialog.sections["text"].isHidden())
        self.assertFalse(dialog.sections["image"].isHidden())
        self.assertTrue(dialog.combo_mode.isHidden())          # « Mode » (façon du prénom) : pas pour une image

    def test_hidden_row_hides_its_label(self):
        dialog = self.open(source="image", image_engrave="vector")
        dialog._show_source_rows()
        form = dialog.sections["engraving"].form
        row = dialog.combo_algo                                # tramage : seulement en gravure raster
        self.assertTrue(row.isHidden())
        self.assertTrue(form.labelForField(row).isHidden())

    def test_slider_and_field_follow_each_other(self):
        dialog = self.open(margin_mm=3.0)
        slider = dialog.spin_margin.parentWidget().findChild(QSlider)
        slider.setValue(55)                                    # dixièmes de mm
        self.assertAlmostEqual(dialog.spin_margin.value(), 5.5)
        dialog.spin_margin.setValue(2.0)
        self.assertEqual(slider.value(), 20)
        self.assertAlmostEqual(dialog.params().margin_mm, 2.0)

    def test_ring_diameters_side_by_side(self):
        dialog = self.open()
        self.assertIs(dialog.spin_ring_d.parentWidget(), dialog.spin_hole_d.parentWidget())

    def test_mode_and_ring_are_side_by_side_buttons(self):
        dialog = self.open(two_layers=True, ring_position="Haut")
        self.assertEqual(dialog.combo_mode.currentData(), "two_layers")
        self.assertEqual(dialog.combo_ring.currentData(), "Haut")
        seen = []
        dialog.combo_mode.currentIndexChanged.connect(seen.append)
        dialog.combo_mode._group.button(dialog.combo_mode.findData("glue")).click()
        self.assertEqual(seen, [dialog.combo_mode.findData("glue")])
        self.assertTrue(dialog.params().glue_letters)
        dialog.reset_settings()                                # « Réinitialiser » : retour au mode classique
        self.assertEqual(dialog.combo_mode.currentData(), "classic")

    def test_bold_and_italic(self):
        dialog = self.open(font="DejaVu Sans", bold=True, italic=False)
        if dialog.font_row.combo.currentFont().family() != "DejaVu Sans":
            self.skipTest("environnement : DejaVu Sans absente")
        self.assertEqual(dialog.font_options(), ("DejaVu Sans", True, False))
        dialog.font_row.italic.click()
        self.assertEqual(dialog.font_options(), ("DejaVu Sans", True, True))
        self.assertEqual(dialog.settings()["italic"], True)

    def test_no_text_speaks_of_ok(self):
        # Les outils s'ouvrent dans la fenêtre des générateurs, dont le bouton s'appelle « Importer » : pas « OK »
        from laser_studio import plugin_loader
        for tool in plugin_loader.tool_plugins():
            for key, texts in (tool.texts or {}).items():
                for lang, text in texts.items():
                    self.assertNotRegex(text, r"\bOK\b|Aceptar", f"{key} ({lang})")

    def test_import_button_says_how_many_keychains(self):
        page = ("keychain", "Porte-clés", QIcon(),
                lambda parent: PLUGIN.dialog(parent, [], {"text": "Emma"}, (0.0, 0.0)))
        other = ("other", "Autre", QIcon(), lambda parent: PLUGIN.dialog(parent, [], {"text": "Léo"}, (0.0, 0.0)))
        window = GeneratorsDialog(None, [page, other], "keychain")
        self.addCleanup(window.deleteLater)
        keychain = window.page("keychain")
        self.assertEqual(window.import_button.text(), tr("library.import"))
        keychain.rows.add(["Léo"], 9)                          # Emma + Léo × 9
        keychain._worker.run_now()
        self.assertEqual(window.import_button.text(), tr("keychain.list.ok_place").format(n=10))
        window.list.setCurrentRow(1)                           # autre page : son OK n'a pas changé
        self.assertEqual(window.import_button.text(), tr("library.import"))
        window.list.setCurrentRow(0)
        self.assertEqual(window.import_button.text(), tr("keychain.list.ok_place").format(n=10))
        keychain.rows.remove([1])
        keychain._worker.run_now()
        self.assertEqual(window.import_button.text(), tr("library.import"))
        self.wait(keychain)

    def wait(self, dialog, timeout=10.0):
        end = time.monotonic() + timeout
        while dialog.preview_busy() and time.monotonic() < end:
            self.app.processEvents()
            time.sleep(0.002)
        self.app.processEvents()

    def test_error_frames_the_field_and_keeps_the_last_piece(self):
        dialog = self.open(ring_outer_d=9.0, ring_hole_d=4.0, folded_sections=["ring", "sheet", "layers"])
        self.wait(dialog)
        valid = dialog.preview.result
        self.assertIsNotNone(valid)
        dialog.spin_hole_d.setValue(9.0)                       # trou aussi grand que l'anneau
        self.wait(dialog)
        self.assertIsNone(dialog.preview.result)               # « Importer » ne reprend rien
        self.assertIs(dialog.preview.ghost, valid)             # la dernière pièce reste, estompée
        self.assertTrue(dialog.preview.message)
        self.assertTrue(dialog.spin_hole_d.property("error"))
        self.assertFalse(dialog.spin_ring_d.property("error"))
        self.assertTrue(dialog.sections["ring"].is_expanded())  # section dépliée pour montrer le champ
        dialog.spin_hole_d.setValue(4.0)                       # valeur redevenue bonne : plus d'encadré
        self.wait(dialog)
        self.assertIsNotNone(dialog.preview.result)
        self.assertFalse(dialog.spin_hole_d.property("error"))

    def test_image_error_frames_the_file(self):
        dialog = self.open(source="image", image_path="/chemin/absent.png")
        self.wait(dialog)
        self.assertTrue(dialog.table.property("error"))
        self.assertIsNone(dialog.preview.ghost)                # aucune pièce valide avant : rien à estomper

    def test_legend_status_and_size_under_the_preview(self):
        dialog = self.open(two_layers=True)
        self.wait(dialog)
        self.assertIn(tr("keychain.legend.letters"), dialog.pane.legend.text())
        self.assertIn(tr("keychain.legend.outline"), dialog.pane.legend.text())
        self.assertEqual((dialog.page_state.status, dialog.page_state.level), (tr("keychain.status_ok"), ""))
        self.assertRegex(dialog.pane.size_label.text(), r"^\d+[,.]\d × \d+[,.]\d mm$")
        dialog.combo_mode.setCurrentIndex(dialog.combo_mode.findData("classic"))
        self.wait(dialog)
        self.assertNotIn(tr("keychain.legend.letters"), dialog.pane.legend.text())
        dialog.spin_hole_d.setValue(dialog.spin_ring_d.value())     # erreur : dans le pied, plus de dimensions
        self.wait(dialog)
        self.assertEqual((dialog.page_state.status, dialog.page_state.level), (dialog.preview.message, "error"))
        self.assertFalse(dialog.page_state.ready)
        self.assertEqual(dialog.pane.size_label.text(), "")

    def test_preview_zoom_and_fit(self):
        dialog = self.open()
        preview = dialog.preview
        preview.zoom_out()                                     # jamais plus petit que la pièce cadrée
        self.assertEqual(preview.zoom, 1.0)
        preview.zoom_in()
        preview.zoom_in()
        self.assertGreater(preview.zoom, 1.0)
        preview.fit()
        self.assertEqual(preview.zoom, 1.0)
        self.assertTrue(preview.pan.isNull())

    def test_missing_image_message_names_only_the_file(self):
        dialog = self.open(source="image", image_path="/chemin/vers/absent.png")
        self.wait(dialog)
        self.assertEqual(dialog.preview.message, tr("keychain.err.image_missing").format(name="absent.png"))

    def test_every_error_names_an_existing_field(self):
        from laser_studio_plugins.tools.keychain.dialog import ERROR_FIELDS
        dialog = self.open()
        for code, names in ERROR_FIELDS.items():
            for name in names:
                self.assertTrue(hasattr(dialog, name), f"{code} : {name}")

    def test_fits_a_1366_screen(self):
        page = ("keychain", "Porte-clés", QIcon(),
                lambda parent: PLUGIN.dialog(parent, [], {"text": "Emma"}, (0.0, 0.0)))
        dialog = GeneratorsDialog(None, [page], "keychain")
        self.addCleanup(dialog.deleteLater)
        # La fenêtre des générateurs s'ouvre à 90 % de la largeur utile : sa largeur minimale ne doit pas la dépasser
        self.assertLessEqual(dialog.minimumSizeHint().width(), int(1366 * 0.9))


# Mesure dans un processus à part : le thème de l'application (polices, marges) change tout le processus.
WIDTH_SCRIPT = r"""
import json, sys
sys.path.insert(0, {src!r})
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication
app = QApplication([])
from laser_studio.ui.fonts import load_bundled_fonts
load_bundled_fonts()
from laser_studio import plugin_loader
from laser_studio.i18n import language
from laser_studio.ui.app.theme import apply_app_theme
from laser_studio.ui.dialogs.generators.dialog import GeneratorsDialog
keychain = plugin_loader.tool_plugin("keychain")
widths = {{}}
for theme in ("new_dusk", "new_dawn"):
    apply_app_theme(app, theme)
    for lang in ("fr", "en", "de", "es"):
        language._current_lang = lang          # sans l'écrire dans les préférences
        for saved in ({{"source": "text", "folded_sections": []}}, {{"source": "image", "folded_sections": []}}):
            page = ("keychain", "", QIcon(), lambda parent: keychain.dialog(parent, [], saved, (0.0, 0.0)))
            window = GeneratorsDialog(None, [page], "keychain")
            window.show()
            app.processEvents()
            widths[f"{{theme}} {{lang}} {{saved['source']}}"] = window.minimumSizeHint().width()
            window.close()
            window.deleteLater()
print(json.dumps(widths))
"""


@unittest.skipUnless(HAS_QT, "PyQt6 absent")
class KeychainWidthTest(unittest.TestCase):
    def test_fits_a_1366_screen_in_four_languages(self):
        src = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
        result = subprocess.run([sys.executable, "-c", WIDTH_SCRIPT.format(src=src)], capture_output=True, text=True,
                                timeout=300, env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
        self.assertEqual(result.returncode, 0, result.stderr[-2000:])
        widths = json.loads(result.stdout.strip().splitlines()[-1])
        # 90 % de la largeur utile d'un écran de 1366 px : la taille d'ouverture de la fenêtre des générateurs
        too_wide = {case: width for case, width in widths.items() if width > int(1366 * 0.9)}
        self.assertEqual(too_wide, {})


if __name__ == "__main__":
    unittest.main()
