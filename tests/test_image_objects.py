"""Images du canevas, avec les réglages et les boutons de l'ancien onglet « Graver une image »
(controllers/image_object_actions.py, panneau et barre de l'image dans ui/vector_editor), et leur gravure
(gcode/raster_objects.py)."""
import os
import tempfile
import unittest

import numpy as np

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.gcode.raster_objects import RasterItem, preview_bgra, render_item
    from laser_studio.image.dithering import THRESHOLD
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import RasterObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.vector.layer_data import extract_raster_items
    from job_fakes import FakeDialogs, memory_preferences
except ImportError:  # PyQt6 manquant
    VectorEditorController = None


def picture(width=40, height=20):
    """Image 40 × 20 px : moitié gauche noire, moitié droite blanche ; 2 mm par pixel."""
    gray = np.full((height, width), 255, np.uint8)
    gray[:, : width // 2] = 0
    raster = RasterObject(width_mm=width * 2.0, height_mm=height * 2.0, algo="Floyd-Steinberg", layer_id="L1",
                          x_mm=10.0, y_mm=10.0)
    raster.set_image(gray)
    return raster


class FakeForms:
    def __init__(self):
        self.compared = None

    def dither_comparison(self, thumbnails, on_choose):
        self.compared = [name for name, _array in thumbnails]
        on_choose("Atkinson")


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class ImageObjectActionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.preferences = memory_preferences(self)          # l'algorithme choisi n'est pas écrit chez l'utilisateur
        self.layers = LayersModel()
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.forms = FakeForms()
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(),
                                             FakeDialogs(), forms=self.forms)
        self.image = self.canvas.add_object(picture()).obj
        self.canvas.select_objects([self.image])
        self.images = self.editor.images

    def frame(self):
        r = self.image.world_path().boundingRect()
        return [round(v, 6) for v in (r.left(), r.top(), r.width(), r.height())]

    def test_mirror_keeps_the_frame_and_is_one_undo_step(self):
        before = self.frame()
        self.editor.commands()["image_mirror_h"]()
        self.assertTrue(self.image.mirror_h)
        self.assertEqual(self.frame(), before)
        self.document.undo()
        self.assertFalse(self.document.objects[0].mirror_h)

    def test_rotate_keeps_the_centre(self):
        centre = self.image.world_path().boundingRect().center()
        self.images.rotate(True)
        self.assertEqual(self.image.rotation_deg, 270.0)
        after = self.image.world_path().boundingRect().center()
        self.assertAlmostEqual((after - centre).manhattanLength(), 0.0, places=6)

    def test_crop_keeps_the_kept_pixels_in_place(self):
        self.images.crop((10, 5, 30, 20))                 # 20 × 15 px gardés, toujours 2 mm par pixel
        self.assertEqual(self.image.settings["crop"], [10, 5, 30, 20])
        self.assertEqual((self.image.width_mm, self.image.height_mm), (40.0, 30.0))
        self.assertEqual((self.image.x_mm, self.image.y_mm), (30.0, 10.0))   # 10 px à droite, bas inchangé
        gray, _alpha = self.image.cropped_arrays()
        self.assertEqual(gray.shape, (15, 20))
        self.images.crop(None)                            # image entière à nouveau
        self.assertNotIn("crop", self.image.settings)
        self.assertEqual((self.image.width_mm, self.image.x_mm), (80.0, 10.0))

    def test_reset_keeps_crop_resolution_and_algorithm(self):
        self.image.settings = {"brightness": 20, "crop": [0, 0, 20, 20], "lines_mm": 8.0}
        self.image.mirror_v = True
        self.images.reset()
        self.assertEqual(self.image.settings, {"crop": [0, 0, 20, 20], "lines_mm": 8.0})
        self.assertFalse(self.image.mirror_v)
        self.assertEqual(self.image.algo, "Floyd-Steinberg")

    def test_project_material_reaches_only_images_never_adjusted(self):
        """Matériau du projet : les images jamais réglées le prennent (y compris dans un groupe), puis le suivent ;
        une image réglée à la main garde ses réglages ; une image importée ensuite le reçoit."""
        from laser_studio.models.image_materials import BUILTIN
        from laser_studio.models.vector_objects import GroupObject
        tuned = self.canvas.add_object(picture()).obj
        tuned.settings = {"brightness": 25}                                   # réglée à la main
        grouped = picture()
        self.canvas.add_object(GroupObject([grouped]))
        changed = self.images.apply_project_material("light", "slate")
        self.assertEqual(len(changed), 2)
        for image in (self.image, grouped):
            self.assertEqual(image.settings["material"], "slate")
            self.assertTrue(image.settings["invert"])                       # fond noir : le laser éclaircit
            self.assertEqual(image.algo, BUILTIN["slate"]["algorithm"])
        self.assertEqual(tuned.settings, {"brightness": 25})
        self.images.apply_project_material("slate", "wood")                 # elles suivent le matériau
        self.assertEqual(self.image.settings["material"], "wood")
        self.assertNotIn("invert", self.image.settings)                     # neutre : rien d'enregistré
        self.images.set_properties(contrast=40)                             # puis réglée à la main
        self.images.apply_project_material("wood", "light")
        self.assertEqual((self.image.settings["material"], self.image.settings["contrast"]), ("wood", 40))
        self.assertEqual(grouped.settings.get("material", ""), "")          # retour au fond clair
        self.assertEqual(self.images.follow_material("slate", retune=False), [])   # projet ouvert : retenu seulement
        self.assertEqual(self.image.settings["material"], "wood")
        from PIL import Image
        imported, _dpi, _shrunk = self.editor.importer._image_object(Image.new("L", (40, 20), 128), 96, "photo")
        self.assertEqual((imported.settings["material"], imported.algo), ("slate", BUILTIN["slate"]["algorithm"]))

    def test_photo_on_black_acrylic_is_engraved_and_previewed_in_positive(self):
        """Acrylique 3mm (le laser blanchit), même recoloré : la photo importée prend le négatif, le G-Code brûle
        où la photo est claire, et l'aperçu de « Graver » y montre la brûlure claire (photo à l'endroit)."""
        from PIL import Image
        from laser_studio.controllers.materials import image_preset, material_look
        from laser_studio.core.constants import ORIGIN_BOTTOM_LEFT
        from laser_studio.gcode import JobParams, build_job_gcode
        from laser_studio.gcode.preview import parse_preview, raster_image
        self.images.follow_material(image_preset("Acrylique 3mm", {"material_color": "#202020"}))
        photo, _dpi, _shrunk = self.editor.importer._image_object(Image.fromarray(picture().image_arrays()[0]), 96,
                                                                   "photo")      # gauche noire, droite blanche
        self.assertTrue(photo.settings["invert"])
        params = JobParams(width_mm=10, height_mm=10, origin_pos=ORIGIN_BOTTOM_LEFT, offset_x=0.0, offset_y=0.0,
                           speed_engrave=1000, power_engrave=40.0, laser_cmd="M4", s_max=1000, algo="Floyd-Steinberg")
        (group,) = parse_preview(build_job_gcode(None, params, raster_items=extract_raster_items([photo])).gcode).groups
        strokes = np.asarray(group.strokes).reshape(-1, 5)
        burned = strokes[strokes[:, 4] > 0]
        self.assertGreater(burned[:, [0, 2]].min(), photo.width_mm / 2 - 0.5)   # rien de gravé sur la moitié noire
        look = material_look("Acrylique 3mm", {})
        # L'image de l'aperçu ne couvre que la zone gravée : la moitié blanche, montrée claire (brûlure blanche).
        pixels, (x, _y, _w, _h) = raster_image(strokes, look["material_rgb"], look["burn_rgb"])
        self.assertGreater(x, photo.width_mm / 2 - 0.5)
        self.assertGreater(pixels.mean(), 200)

    def test_compare_chooses_the_algorithm(self):
        self.images.compare()
        self.assertIn("Atkinson", self.forms.compared)
        self.assertEqual(self.image.algo, "Atkinson")
        self.assertEqual(self.preferences["UIConfig"].values.get("image_algorithm"), "Atkinson")

    def test_matrix_test_uses_the_canvas_image_and_its_settings(self):
        self.images.set_properties(contrast=30, algorithm="Stucki")
        image, width_mm = self.images.matrix_image()
        self.assertEqual((image.size, width_mm), ((40, 20), 80.0))
        params = self.images.matrix_settings()
        self.assertEqual((params["contrast"], params["algo"]), (30, "Stucki"))
        self.canvas.select_objects([])                       # seule image du dessin : reprise quand même
        self.assertIsNotNone(self.images.matrix_image())
        self.canvas.add_object(picture())                    # deux images, aucune choisie : rien
        self.assertIsNone(self.images.matrix_image())
        self.assertEqual(self.images.matrix_settings()["contrast"], 0)   # réglages neutres

    def test_as_is_warns_when_the_image_is_not_black_and_white(self):
        messages = []
        self.editor.status.connect(messages.append)
        self.images.set_properties(as_is=True)               # noir et blanc : rien à dire
        self.assertEqual(messages, [])
        self.images.set_properties(as_is=False)
        gray = np.tile(np.arange(40, dtype=np.uint8) * 6, (20, 1))   # dégradé
        self.image.set_image(gray)
        self.images.set_properties(as_is=True)
        self.assertEqual(len(messages), 1)

    def test_tools_default_to_the_last_chosen_algorithm(self):
        from types import SimpleNamespace
        from laser_studio.plugin_api import raster_algo
        self.assertEqual(raster_algo(SimpleNamespace(raster_algo="")), "Floyd-Steinberg")
        self.images.choose_algorithm("Atkinson")
        self.assertEqual(raster_algo(SimpleNamespace(raster_algo="")), "Atkinson")
        self.assertEqual(raster_algo(SimpleNamespace(raster_algo="Stucki")), "Stucki")

    def test_pixel_resolution_for_an_image_engraved_as_is(self):
        self.assertAlmostEqual(self.images.pixel_resolution(), 0.5)    # 40 px sur 80 mm

    def test_toolbar_follows_the_selection(self):
        from laser_studio.ui.vector_editor.builder import _connect_image_panel
        from laser_studio.ui.vector_editor.properties_panel import VectorPropertiesPanel
        from laser_studio.ui.vector_editor.tab import VectorEditorTab
        from laser_studio.models.image_materials import ImageMaterials
        tab = VectorEditorTab(self.canvas)
        self.addCleanup(tab.deleteLater)
        properties = VectorPropertiesPanel(tab.properties_widgets, self.layers, self.canvas, self.editor)
        materials = ImageMaterials(os.path.join(tempfile.mkdtemp(), "matieres.json"))
        _connect_image_panel(tab, properties, self.editor, MachineConfig(), FakeDialogs(), None, None, materials)
        self.image.mirror_h = True
        self.canvas.select_objects([self.image])
        self.assertTrue(tab.image_actions["image_crop"].isVisible())         # dans la barre d'édition
        self.assertFalse(tab.edit_actions["rotate"].isVisible())            # ses propres pivotements
        self.assertTrue(tab.image_actions["image_mirror_h"].isChecked())
        self.canvas.select_objects([])
        self.assertFalse(tab.image_actions["image_crop"].isVisible())

    def test_show_original_ignores_the_negative(self):
        from laser_studio.gcode.preview import PREVIEW_MATERIALS

        def rgb(image):
            color = image.pixelColor(0, 0)
            return (color.red(), color.green(), color.blue())

        self.image.settings = {"invert": True}
        self.canvas.show_original_images(True)
        item = self.canvas.item_for(self.image)
        image = item._images[0][0]
        self.assertEqual(rgb(image), PREVIEW_MATERIALS["light"]["burn_rgb"])        # le noir de l'originale brûle
        self.canvas.show_original_images(False)
        image = item._images[0][0]
        # en négatif, il ne brûle plus : le fond de la matière sombre, aux couleurs échangées (voir _preview_colors)
        self.assertEqual(rgb(image), PREVIEW_MATERIALS["acrylic_black"]["burn_rgb"])

    def test_show_original_keeps_the_photo_adjustments_and_the_filter(self):
        """L'originale montre l'effet des tons et du filtre (sans négatif ni tramage), pour les régler à l'œil."""
        gradient = np.tile(np.linspace(40, 215, 40).astype(np.uint8), (20, 1))   # des gris, que les réglages bougent
        gradient[5:15, 15:25] = 20                                               # un motif sombre : des contours
        self.image.set_image(gradient)

        def picture(settings):
            self.image.settings = settings
            self.canvas.show_original_images(True)
            image = self.canvas.item_for(self.image)._images[0][0]
            self.canvas.show_original_images(False)
            return hash(image.constBits().asstring(image.sizeInBytes()))

        plain = picture({})
        self.assertNotEqual(plain, picture({"brightness": 60}))
        self.assertNotEqual(plain, picture({"charcoal_radius": 10, "charcoal_black": 60, "charcoal_smudge": 0}))
        self.assertNotEqual(plain, picture({"cartoon_radius": 50, "cartoon_black": 40}))
        self.assertEqual(plain, picture({"invert": True}))              # le négatif n'y est pas

    def test_negative_shows_an_inverted_picture_whatever_the_material(self):
        """Le négatif se voit : l'image est inversée par rapport à la photo, sur une matière claire comme sur une
        matière sombre (dont les couleurs sont échangées)."""
        def luminance(settings):
            self.image.settings = settings
            self.canvas.show_original_images(True)
            self.canvas.show_original_images(False)
            color = self.canvas.item_for(self.image)._images[0][0].pixelColor(0, 0)       # pixel noir de la photo
            return color.red() + color.green() + color.blue()
        for material, negative_material in (("wood", "glass_painted_black"), ("wood", "slate")):
            positive = luminance({"material": material, "material_bg": "light", "invert": False})
            negative = luminance({"material": negative_material, "material_bg": "dark", "invert": True})
            self.assertLess(positive, negative, negative_material)       # foncé sur la photo, clair en négatif


@unittest.skipIf(VectorEditorController is None, "PyQt6 non importable ici")
class EngravingTests(unittest.TestCase):
    def test_job_uses_the_image_resolution_and_crop(self):
        raster = picture()
        raster.settings = {"lines_mm": 2.0, "crop": [0, 0, 20, 20]}
        raster.width_mm = 40.0                           # 20 px gardés, 2 mm par pixel
        (item,) = extract_raster_items([raster])
        self.assertEqual((item.lines_mm, item.gray.shape), (2.0, (20, 20)))
        arr, _x, _y, w_mm, _h = render_item(item, lines_mm=10.0, algo="Floyd-Steinberg")
        self.assertEqual(arr.shape[1], 80)               # 40 mm à 2 lignes/mm, pas 10
        self.assertEqual(w_mm, 40.0)
        self.assertGreater((arr == 0).mean(), 0.95)       # la moitié noire seulement (bords lissés)

    def test_as_is_engraves_a_threshold_without_smoothing(self):
        raster = picture()
        raster.settings = {"as_is": True, "brightness": 80}
        (item,) = extract_raster_items([raster])
        self.assertTrue(item.as_is)
        self.assertEqual(item.algo, THRESHOLD)
        self.assertTrue((item.gray[:, :20] == 0).all())  # les tons sont ignorés

    def test_preview_is_dithered_with_the_image_algorithm(self):
        gray = np.full((50, 50), 128, np.uint8)
        alpha = np.full((50, 50), 255, np.uint8)
        dithered = preview_bgra(gray, alpha, algo="Floyd-Steinberg")[..., 3]
        self.assertEqual(set(np.unique(dithered)) - {0, 230}, set())   # des points pleins ou vides
        tones = preview_bgra(gray, alpha)[..., 3]
        self.assertEqual(len(np.unique(tones)), 1)                      # un gris uniforme
        item = RasterItem(gray, alpha, 5.0, 5.0)
        self.assertEqual(item.lines_mm, 0.0)


if __name__ == "__main__":
    unittest.main()
