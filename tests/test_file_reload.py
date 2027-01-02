"""Fichier › Ouvrir, Ajouter et Recharger le dernier fichier (controllers/vector_import.py, file_reload.py)."""
import os
import tempfile
import unittest

import support

try:
    from PIL import Image
    from job_fakes import memory_preferences
    from laser_studio.controllers.vector_import import ADD, OPEN
    from laser_studio.vector.group_transform import rotate_group, scale_group
    import test_vector_editor_controller as editor_tests
except ImportError:  # PyQt6 or Pillow missing
    editor_tests = None


def box(obj):
    r = obj.world_path().boundingRect()
    return [round(v, 2) for v in (r.left(), r.top(), r.width(), r.height())]


@unittest.skipIf(editor_tests is None, "PyQt6 / Pillow non importables ici")
class FileReloadTests(unittest.TestCase):
    def setUp(self):
        support.qapp()
        memory_preferences(self)
        editor_tests.EditorTests.setUp(self)
        self.importer = self.editor.importer
        self.folder = tempfile.mkdtemp()
        self.editor.machine.update(bed_w=300.0, bed_h=300.0)

    def svg(self, *rects, name="dessin.svg", color="red"):
        """SVG de 200 × 200 mm ; rects : (x, y, largeur, hauteur), Y vers le bas."""
        path = os.path.join(self.folder, name)
        body = "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="none" stroke="{color}"/>'
                       for x, y, w, h in rects)
        with open(path, "w", encoding="utf-8") as file:
            file.write(f'<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="200mm" '
                       f'viewBox="0 0 200 200">{body}</svg>')
        return path

    def dxf(self, *points, name="dessin.dxf"):
        path = os.path.join(self.folder, name)
        pairs = [(0, "SECTION"), (2, "HEADER"), (9, "$INSUNITS"), (70, 4), (0, "ENDSEC"),
                 (0, "SECTION"), (2, "ENTITIES")]
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            pairs += [(0, "LINE"), (8, "0"), (10, x1), (20, y1), (11, x2), (21, y2)]
        pairs += [(0, "ENDSEC"), (0, "EOF")]
        with open(path, "w") as file:
            file.write("".join(f"{code}\n{value}\n" for code, value in pairs))
        return path

    def image(self, size, mark, name="photo.png", dpi=254):
        """Page blanche de `size` px avec un rectangle noir `mark` (gauche, haut, droite, bas)."""
        path = os.path.join(self.folder, name)
        page = Image.new("L", size, 255)
        page.paste(0, mark)
        page.save(path, dpi=(dpi, dpi))
        return path

    # -- open, add

    def test_open_replaces_the_drawing_after_a_confirmation(self):
        self.importer.import_file(self.svg((0, 0, 20, 10)), OPEN)
        self.assertNotIn("confirm", self.dialogs.kinds())                # empty canvas: nothing to ask
        other = self.svg((0, 0, 50, 50), name="autre.svg")
        self.dialogs.answer = False
        self.importer.import_file(other, OPEN)
        self.assertEqual(box(self.document.objects[0])[2:], [20, 10])
        self.dialogs.answer = True
        self.importer.import_file(other, OPEN)
        self.assertEqual([box(o)[2:] for o in self.document.objects], [[50, 50]])
        self.assertNotIn("choose", self.dialogs.kinds())
        self.document.undo()
        self.assertEqual(box(self.document.objects[0])[2:], [20, 10])

    def test_add_never_offers_to_delete(self):
        offered = []
        self.dialogs.choose = lambda _title, _text, choices: offered.extend(key for key, _ in choices) or "add"
        self.importer.import_file(self.svg((0, 0, 20, 10)), ADD)
        self.importer.import_file(self.svg((0, 0, 50, 50), name="autre.svg"), ADD)
        self.assertEqual(offered, ["add", "right", "above"])
        self.assertEqual(len(self.document.objects), 2)

    # -- reload

    def test_reload_keeps_the_place_in_the_page(self):
        """Ce qui n'a pas changé dans le fichier ne bouge pas, même si le dessin s'est agrandi vers la gauche."""
        path = self.svg((50, 50, 20, 10))
        self.importer.import_file(path)
        x, y, *_ = box(self.document.objects[0])
        self.svg((50, 50, 20, 10), (30, 80, 5, 5))
        self.importer.reload_last()
        self.assertEqual([box(o) for o in self.document.objects], [[x, y, 20, 10], [x - 20, y - 25, 5, 5]])
        self.importer.reload_last()                                       # again: nothing drifts
        self.assertEqual([box(o) for o in self.document.objects], [[x, y, 20, 10], [x - 20, y - 25, 5, 5]])
        self.document.undo()
        self.document.undo()
        self.assertEqual([box(o) for o in self.document.objects], [[x, y, 20, 10]])

    def test_reload_keeps_move_rotation_size_layer_and_rank(self):
        path = self.svg((50, 50, 20, 10))
        self.importer.import_file(path)
        self.importer.import_file(self.svg((0, 0, 5, 5), name="autre.svg"), ADD)
        self.importer.import_file(path, ADD)                              # the last file: its copy is reloaded
        first, other, obj = self.document.objects
        self.document.restore_order([first, obj, other])
        scale_group([obj], 2.0, 3.0, (obj.x_mm, obj.y_mm))
        obj.x_mm += 40
        rotate_group([obj], 90, (100, 100))
        mark = self.layers.layer_for_role("mark").id
        obj.set_layer(mark)
        before = box(obj)
        for _ in range(2):
            self.importer.reload_last()
            reloaded = self.document.objects[1]
            self.assertEqual(box(reloaded), before)
            self.assertEqual((reloaded.layer_id, self.document.objects[0], self.document.objects[2]),
                             (mark, first, other))
        self.svg((50, 50, 20, 20))                                        # twice as high, downwards in the page
        self.importer.reload_last()
        x, y, w, h = box(self.document.objects[1])
        self.assertEqual((w, h), (before[2] * 2, before[3]))

    def test_reload_follows_the_layer_of_the_file(self):
        """Sans choix de l'utilisateur, un trait passé du rouge au vert dans le fichier change de calque."""
        path = self.svg((50, 50, 20, 10), color="red")
        self.importer.import_file(path)
        red = self.document.objects[0].layer_id
        self.svg((50, 50, 20, 10), color="lime")
        fresh = self.svg((50, 50, 20, 10), color="lime", name="vert.svg")
        self.importer.reload_last()
        green = self.document.objects[0].layer_id
        self.importer.import_file(fresh, OPEN)
        self.assertEqual(green, self.document.objects[0].layer_id)
        self.assertNotEqual(red, green)

    def test_reload_a_dxf(self):
        path = self.dxf((10, 10), (40, 10), (40, 30))
        self.importer.import_file(path)
        x, y, w, h = box(self.document.objects[0])
        self.assertEqual((w, h), (30, 20))
        self.dxf((0, 5), (40, 10), (40, 30))                              # grown by 10 to the left, 5 downwards
        self.importer.reload_last()
        self.assertEqual(box(self.document.objects[0]), [x - 10, y - 5, 40, 25])

    def test_reload_an_image_keeps_settings_scale_and_trim(self):
        path = self.image((1000, 1000), (400, 400, 600, 500))              # 20 × 10 mm at 254 DPI
        self.importer.import_file(path)
        (obj,) = self.document.objects
        x, y, w, h = box(obj)
        self.assertEqual((w, h), (20, 10))
        obj.settings = {**obj.settings, "brightness": 12}
        self.image((1000, 1000), (300, 400, 600, 500))                     # 10 mm more on the left
        self.importer.reload_last()
        (obj,) = self.document.objects
        self.assertEqual(box(obj), [x - 10, y, 30, 10])
        self.assertEqual((obj.settings["brightness"], obj.settings["crop"]), (12, [300, 400, 600, 500]))
        obj.width_mm, obj.height_mm = 60.0, 20.0                            # doubled by the user
        self.image((2000, 2000), (600, 800, 1200, 1000), dpi=508)           # same page, twice as fine
        self.importer.reload_last()
        self.assertEqual(box(self.document.objects[0]), [x - 10, y, 60, 20])
        self.document.undo()
        self.assertEqual(self.document.objects[0].image_arrays()[0].shape, (1000, 1000))

    def test_reload_when_the_object_is_gone_imports_it_again(self):
        self.importer.import_file(self.svg((0, 0, 20, 10)))
        self.document.load([])
        self.importer.reload_last()
        self.assertEqual(len(self.document.objects), 1)

    def test_reload_after_a_restart_takes_the_recent_file(self):
        shown = []
        self.importer.show_recent_files = shown.append
        self.importer.import_file(self.svg((0, 0, 20, 10)))
        self.importer._trace = None
        self.document.load([])
        self.importer.reload_last()
        self.assertEqual(len(self.document.objects), 1)

    def test_reload_a_missing_or_broken_file_changes_nothing(self):
        path = self.svg((0, 0, 20, 10))
        self.importer.import_file(path)
        (obj,) = self.document.objects
        with open(path, "w") as file:
            file.write("<svg")
        self.importer.reload_last()
        os.remove(path)
        self.importer.reload_last()
        self.assertEqual(self.dialogs.kinds()[-2:], ["error", "error"])
        self.assertIs(self.document.objects[0], obj)


if __name__ == "__main__":
    unittest.main()
