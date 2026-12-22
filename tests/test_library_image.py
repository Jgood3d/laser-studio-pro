"""Image à graver d'un modèle de la bibliothèque : zone `data-image`, fiche, import et aperçu."""
import os
import sys
import tempfile
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
CLOCK = os.path.join(REPO, "src", "laser_studio", "resources", "library", "maison",
                     "horloge-personnalisable", "horloge-personnalisable.svg")

try:
    from PIL import Image, ImageDraw
    from PyQt6.QtWidgets import QApplication
    from laser_studio.ui.fonts import load_bundled_fonts
    from laser_studio.vector.library_image import ImageChoice, crop_window
    from laser_studio.vector.svg_import import SvgImportError, find_image_slots, svg_preview
    from laser_studio.vector.svg_tree_import import import_library_svg
    from laser_studio_plugins.tools.library import thumbnails
    from laser_studio_plugins.tools.library.catalog import library_roots, load_catalog
    from laser_studio_plugins.tools.library.dialog import LibraryItemDialog
except ImportError:  # PyQt6 ou PIL manquant
    import_library_svg = None

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" xmlns:inkscape="http://www.inkscape.org/namespaces/inkscape" '
        'width="100mm" height="60mm" viewBox="0 0 100 60">')
RED = "fill:none;stroke:#ff0000;stroke-width:0.2"


def leaves(objects):
    for obj in objects:
        children = getattr(obj, "children", None)
        if children:
            yield from leaves(children)
        else:
            yield obj


@unittest.skipIf(import_library_svg is None, "PyQt6 ou PIL manquant")
class LibraryImage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        load_bundled_fonts()

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        # Image 400 x 300 asymétrique : moitié gauche noire, et un « F » noir en haut à droite.
        picture = Image.new("L", (400, 300), 255)
        draw = ImageDraw.Draw(picture)
        draw.rectangle([0, 0, 199, 299], fill=0)
        draw.rectangle([250, 20, 270, 120], fill=0)
        draw.rectangle([250, 20, 350, 40], fill=0)
        self.picture = self.file("photo.png")
        picture.save(self.picture)

    def file(self, name):
        return os.path.join(self.dir.name, name)

    def model(self, slot='<circle data-image="Photo" cx="50" cy="30" r="20" style="fill:none;stroke:#888"/>'):
        path = self.file("modele.svg")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(HEAD + f'<g inkscape:groupmode="layer" inkscape:label="Cut"><path style="{RED}" '
                         f'd="M0 0 L100 0 L100 60 L0 60 Z"/></g>'
                         f'<g inkscape:groupmode="layer" inkscape:label="Engrave">{slot}</g></svg>')
        return path

    def test_slot_is_found_and_never_imported(self):
        path = self.model()
        slots = find_image_slots(path)
        self.assertEqual([s.key for s in slots], ["Photo"])
        self.assertEqual(slots[0].path.boundingRect().getRect(), (30.0, 10.0, 40.0, 40.0))
        self.assertNotIn(b"data-image", svg_preview(path, drop_hidden=True))
        plain = self.model(slot="")
        def count(p):
            return len(list(leaves(import_library_svg(p, lambda role: role, 60.0))))

        self.assertEqual(count(path), count(plain))

    def test_image_fills_the_slot_upright_and_only_inside_its_shape(self):
        objects = list(leaves(import_library_svg(self.model(), lambda role: role, 60.0,
                                                 images={"Photo": self.picture})))
        rasters = [o for o in objects if o.kind == "raster"]
        self.assertEqual(len(rasters), 1)
        raster = rasters[0]
        self.assertEqual(raster.layer_id, "engrave")
        box = raster.world_path().boundingRect()
        # zone : x 30..70 ; y du document 10..50 -> éditeur (hauteur 60) 10..50
        self.assertEqual((box.x(), box.y(), box.width(), box.height()), (30.0, 10.0, 40.0, 40.0))
        gray, alpha = raster.image_arrays()
        height, width = gray.shape
        self.assertEqual((width, height), (400, 400))
        self.assertEqual(alpha[0, 0], 0)                              # coin : hors du cercle
        self.assertEqual(alpha[height // 2, width // 2], 255)
        middle = height // 2
        self.assertEqual(gray[middle, 5:width // 4].max(), 0)         # moitié gauche de la photo : noire
        self.assertEqual(gray[middle, width * 3 // 4:width - 5].min(), 255)
        # « F » en haut à droite de la photo, pas en bas : l'image est à l'endroit
        band_top = gray[height // 3:height // 2, width * 5 // 8:width * 3 // 4]
        band_bottom = gray[height // 2 + height // 4:height - 5, width * 5 // 8:width * 3 // 4]
        self.assertEqual(band_top.min(), 0)
        self.assertEqual(band_bottom.min(), 255)

    def test_unreadable_image_is_an_import_error(self):
        broken = self.file("cassee.png")
        with open(broken, "wb") as handle:
            handle.write(b"pas une image")
        with self.assertRaises(SvgImportError):
            import_library_svg(self.model(), lambda role: role, 60.0, images={"Photo": broken})

    def test_image_for_an_unknown_zone_is_ignored(self):
        objects = list(leaves(import_library_svg(self.model(), lambda role: role, 60.0,
                                                 images={"Autre": self.picture})))
        self.assertFalse([o for o in objects if o.kind == "raster"])

    def test_preview_draws_the_image(self):
        objects = import_library_svg(self.model(), lambda role: role, 0.0, images={"Photo": self.picture})
        image = thumbnails.render_artwork(objects, 400)
        center = image.pixelColor(image.width() // 2 - 60, image.height() // 2)      # moitié gauche : noire
        right = image.pixelColor(image.width() // 2 + 60, image.height() // 2)       # moitié droite : blanche
        self.assertLess(center.red(), 120)
        self.assertGreater(right.red(), 180)

    def test_clock_has_a_150_mm_image_zone(self):
        slots = find_image_slots(CLOCK)
        self.assertEqual([s.key for s in slots], ["Image"])
        self.assertEqual(slots[0].path.boundingRect().getRect(), (50.0, 50.0, 150.0, 150.0))
        objects = list(leaves(import_library_svg(CLOCK, lambda role: role, 250.0, images={"Image": self.picture})))
        self.assertEqual(len([o for o in objects if o.kind == "raster"]), 1)

    def test_details_dialog_offers_the_image_and_returns_it(self):
        items = [item for category in load_catalog(library_roots(), "fr") for item in category.items]
        item = next(i for i in items if i.key.endswith("horloge-personnalisable"))
        details = LibraryItemDialog(None, item)
        self.assertFalse(details.images_box.isHidden())
        self.assertEqual(details.images(), {})
        with mock.patch("laser_studio_plugins.tools.library.dialog.QFileDialog.getOpenFileName",
                        return_value=(self.picture, "")):
            details._choose_image("Image")
        self.assertEqual({k: v.path for k, v in details.images().items()}, {"Image": self.picture})
        details._remove_image("Image")
        self.assertEqual(details.images(), {})

    def test_image_survives_a_change_of_the_hole_diameter(self):
        items = [item for category in load_catalog(library_roots(), "fr") for item in category.items]
        item = next(i for i in items if i.key.endswith("horloge-personnalisable"))
        details = LibraryItemDialog(None, item)
        with mock.patch("laser_studio_plugins.tools.library.dialog.QFileDialog.getOpenFileName",
                        return_value=(self.picture, "")):
            details._choose_image("Image")
        details._param_spins["hole"].setValue(12.0)
        self.assertEqual(details.params(), {"diameter": 250.0, "hole": 12.0})
        self.assertEqual({k: v.path for k, v in details.images().items()}, {"Image": self.picture})
        self.assertFalse(details.images_box.isHidden())

    # -- cadrage : glisser, zoomer
    def test_crop_window(self):
        self.assertEqual(crop_window(400, 300, 1.0), (50.0, 0.0, 300.0, 300.0))                 # remplit la zone
        self.assertEqual(crop_window(400, 300, 1.0, 2.0), (125.0, 75.0, 150.0, 150.0))
        self.assertEqual(crop_window(400, 300, 1.0, 1.0, 0.0, 0.0), (0.0, 0.0, 300.0, 300.0))   # contre le bord
        self.assertEqual(crop_window(400, 300, 1.0, 2.0, 1.0, 1.0), (250.0, 150.0, 150.0, 150.0))
        self.assertEqual(crop_window(400, 300, 1.0, 0.5), (-100.0, -150.0, 600.0, 600.0))       # image entière
        self.assertEqual(crop_window(400, 300, 1.0, 99.0)[2], 300.0 / 8.0)                       # zoom plafonné

    def import_gray(self, choice):
        objects = list(leaves(import_library_svg(self.model(), lambda role: role, 60.0, images={"Photo": choice})))
        return next(o for o in objects if o.kind == "raster").image_arrays()

    def test_zoom_and_position_choose_the_part_that_is_engraved(self):
        middle = 200
        gray, _alpha = self.import_gray(ImageChoice(self.picture, 2.0, 0.25, 0.5))     # zoom sur la moitié noire
        self.assertEqual(gray[middle, 20:380].max(), 0)
        gray, _alpha = self.import_gray(ImageChoice(self.picture, 2.0, 0.75, 0.5))     # zoom sur la moitié blanche
        self.assertEqual(gray[middle, 20:380].min(), 255)
        gray, _alpha = self.import_gray(ImageChoice(self.picture, 1.0, 0.0, 0.5))      # contre le bord gauche
        self.assertEqual(gray[middle, 20:130].max(), 0)

    def test_zoom_out_leaves_white_margins(self):
        gray, alpha = self.import_gray(ImageChoice(self.picture, 0.5))
        # la photo 400 x 300 tient dans la zone carrée : bandes vides en haut et en bas (hors image : blanc)
        self.assertEqual(gray[60:100, 150:250].min(), 255)
        self.assertEqual(gray[300:340, 150:250].min(), 255)
        self.assertEqual(gray[200, 90:190].max(), 0)                                   # moitié noire de la photo

    def test_framing_widget_drags_and_zooms(self):
        from PyQt6.QtCore import QPoint, Qt
        from PyQt6.QtGui import QPainterPath
        from PyQt6.QtTest import QTest
        from laser_studio_plugins.tools.library.image_view import ImageFraming
        framing = ImageFraming()
        framing.set_slot(QPainterPath(), 1.0)
        framing.set_image(self.picture)
        framing.resize(300, 340)
        framing.show()
        self.assertEqual(framing.view(), (1.0, 0.5, 0.5))
        centre = framing.canvas.rect().center()
        committed = []
        framing.committed.connect(lambda: committed.append(True))
        framing.canvas.zoom_at(2.0)                                                    # zoom : l'image reste centrée
        self.assertEqual(framing.view()[0], 2.0)
        self.assertEqual(framing.slider.value(), 100)                                  # 2 puissance 1
        QTest.mousePress(framing.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, centre)
        QTest.mouseMove(framing.canvas, centre + QPoint(-40, 0))
        QTest.mouseRelease(framing.canvas, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                           centre + QPoint(-40, 0))
        zoom, cx, cy = framing.view()
        self.assertGreater(cx, 0.5)                                                    # image glissée à gauche
        self.assertAlmostEqual(cy, 0.5, places=3)
        self.assertTrue(committed)
        framing.slider.setValue(200)                                                   # 4x, par le curseur
        self.assertAlmostEqual(framing.view()[0], 4.0, places=3)
        framing.reset.click()
        self.assertEqual(framing.view(), (1.0, 0.5, 0.5))
        framing.close()

    def test_details_dialog_keeps_the_framing(self):
        items = [item for category in load_catalog(library_roots(), "fr") for item in category.items]
        item = next(i for i in items if i.key.endswith("horloge-personnalisable"))
        details = LibraryItemDialog(None, item)
        with mock.patch("laser_studio_plugins.tools.library.dialog.QFileDialog.getOpenFileName",
                        return_value=(self.picture, "")):
            details._choose_image("Image")
        self.assertEqual(details.images()["Image"], ImageChoice(self.picture, 1.0, 0.5, 0.5))
        framing = details._image_rows["Image"][2]
        framing.canvas.zoom_at(3.0)                                                    # geste : le choix suit
        self.assertAlmostEqual(details.images()["Image"].zoom, 3.0)
        details._param_spins["hole"].setValue(10.0)                                    # la fiche se reconstruit
        self.assertAlmostEqual(details.images()["Image"].zoom, 3.0)
        self.assertAlmostEqual(details._image_rows["Image"][2].view()[0], 3.0)
        with mock.patch("laser_studio_plugins.tools.library.dialog.QFileDialog.getOpenFileName",
                        return_value=(self.picture, "")):
            details._choose_image("Image")                                             # autre image : cadrage remis
        self.assertEqual(details.images()["Image"].zoom, 1.0)

    def test_details_dialog_scrolls_and_goes_full_screen(self):
        from PyQt6.QtWidgets import QScrollArea
        items = [item for category in load_catalog(library_roots(), "fr") for item in category.items]
        item = next(i for i in items if i.key.endswith("horloge-personnalisable"))
        details = LibraryItemDialog(None, item)
        self.assertIsInstance(details._scroll, QScrollArea)                            # réglages défilants
        room = QApplication.primaryScreen().availableGeometry()
        self.assertLessEqual(details.height(), room.height())                          # jamais plus haute que l'écran
        details.show()
        self.assertFalse(details.isFullScreen())
        before = details.fullscreen_button.text()
        details.fullscreen_button.click()
        self.assertTrue(details.isFullScreen())
        self.assertNotEqual(details.fullscreen_button.text(), before)                  # « Quitter le plein écran »
        from PyQt6.QtCore import Qt
        from PyQt6.QtTest import QTest
        QTest.keyClick(details, Qt.Key.Key_Escape)                                     # Échap : sort du plein écran
        self.assertFalse(details.isFullScreen())
        self.assertTrue(details.isVisible())                                           # sans fermer la fiche
        details.close()

    def test_model_without_zone_has_no_images_group(self):
        items = [item for category in load_catalog(library_roots(), "fr") for item in category.items]
        item = next(i for i in items if i.key.endswith("support-telephone"))
        self.assertTrue(LibraryItemDialog(None, item).images_box.isHidden())


if __name__ == "__main__":
    unittest.main()
