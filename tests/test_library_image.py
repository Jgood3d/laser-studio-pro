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
        self.assertEqual(details.images(), {"Image": self.picture})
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
        self.assertEqual(details.params(), {"hole": 12.0})
        self.assertEqual(details.images(), {"Image": self.picture})
        self.assertFalse(details.images_box.isHidden())

    def test_model_without_zone_has_no_images_group(self):
        items = [item for category in load_catalog(library_roots(), "fr") for item in category.items]
        item = next(i for i in items if i.key.endswith("support-telephone"))
        self.assertTrue(LibraryItemDialog(None, item).images_box.isHidden())


if __name__ == "__main__":
    unittest.main()
