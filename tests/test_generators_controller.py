"""Générateurs et mise en page de l'éditeur vectoriel (controllers/generators.py, controllers/layout.py),
pilotés sans aucune fenêtre : un faux EditorForms répond à la place de l'utilisateur."""
import os
import re
import unittest
from types import SimpleNamespace

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import support  # noqa: F401

try:
    from laser_studio.controllers.generators import GeneratorsController
    from laser_studio.plugin_api import piece_images
    from laser_studio.controllers.layout import LayoutController
    from laser_studio.controllers.vector_editor import VectorEditorController
    from laser_studio.models.layers import LayersModel
    from laser_studio.models.machine import MachineConfig
    from laser_studio.models.vector_document import VectorDocument
    from laser_studio.models.vector_objects import GroupObject, ShapeObject, TextObject
    from laser_studio.ui.vector_editor.canvas import VectorCanvasView
    from laser_studio.vector import jig
    from laser_studio_plugins.tools.box import geometry as box_generator
    from laser_studio_plugins.tools.keychain import generator as keychain_generator
    from laser_studio_plugins.tools.keychain import image as keychain_image
    from job_fakes import FakeDialogs, memory_preferences
except ImportError:  # PyQt6 missing
    GeneratorsController = None

ROOT = os.path.join(REPO, "src", "laser_studio")


class FakeForms:
    """Même interface qu'EditorForms : renvoie la réponse préparée pour chaque fenêtre (None = annulé) et
    note les fenêtres ouvertes."""

    def __init__(self, **answers):
        self.answers = answers
        self.opened = []

    def __getattr__(self, name):
        def form(*args, **kwargs):
            self.opened.append(name)
            return self.answers.get(name)
        return form


@unittest.skipIf(GeneratorsController is None, "PyQt6 non importable ici")
class GeneratorsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def setUp(self):
        # Layers created before make(): the tests read self.cut / self.layers there to prepare their answer.
        self.layers = LayersModel()
        self.cut = self.layers.layers[0].id

    def test_preload_thread_is_waited_for_before_the_app_quits(self):
        """Un fil « daemon » tué en plein calcul Qt à la sortie faisait avorter Python (build RPM EL10)."""
        import threading
        from unittest import mock
        from laser_studio.controllers import generators as module
        release = threading.Event()
        tool = SimpleNamespace(key="slow", preload=lambda: [release.wait(5)])
        with mock.patch.object(module, "_preloaded", False), \
                mock.patch.object(module, "tool_plugins", return_value=[tool]):
            self.make()
            thread = self.generators.preload()
        self.assertFalse(thread.daemon)                  # Python waits for it before finishing
        threading.Timer(0.2, release.set).start()
        self.app.aboutToQuit.emit()                      # QApplication waits for it before disappearing
        self.assertFalse(thread.is_alive())

    def test_closing_stops_the_preload_after_the_current_step(self):
        import threading
        from unittest import mock
        from laser_studio.controllers import generators as module
        started, go_on, done = threading.Event(), threading.Event(), []

        def steps():
            for number in range(1000):
                done.append(number)
                started.set()
                go_on.wait(5)
                yield

        tool = SimpleNamespace(key="long", preload=steps)
        with mock.patch.object(module, "_preloaded", False), \
                mock.patch.object(module, "tool_plugins", return_value=[tool]):
            self.make()
            thread = self.generators.preload()
        self.assertTrue(started.wait(5))
        threading.Timer(0.2, go_on.set).start()          # the step under way ends after the request to close
        self.app.aboutToQuit.emit()
        self.assertFalse(thread.is_alive())
        self.assertEqual(done, [0])

    def make(self, **answers):
        # The controller saves settings, last tool and window size: never at the user's place.
        self.prefs = memory_preferences(self)["UIConfig"].values
        if getattr(self, "layers", None) is None:      # LayoutTests borrows make() without going through setUp
            self.layers = LayersModel()
            self.cut = self.layers.layers[0].id
        self.document = VectorDocument()
        self.canvas = VectorCanvasView(self.layers, document=self.document)
        self.addCleanup(self.canvas.deleteLater)
        self.dialogs = FakeDialogs()
        self.forms = FakeForms(**answers)
        self.editor = VectorEditorController(self.document, self.canvas, self.layers, MachineConfig(), self.dialogs,
                                             forms=self.forms)
        self.layout = LayoutController(self.editor, self.forms)
        self.generators = GeneratorsController(self.editor, self.layout, self.forms)

    def test_cancelled_window_changes_nothing(self):
        self.make()
        for kind in ("box", "puzzle", "ornament", "keychain", "garland"):
            self.generators.open_generators(kind)
        self.generators.open_jig_generator()
        self.assertEqual(self.forms.opened, ["generators"] * 5 + ["jig"])
        self.assertEqual(self.document.objects, [])
        self.assertEqual(self.dialogs.calls, [])

    def test_box_is_built_placed_and_settings_remembered(self):
        params = box_generator.BoxParams(width=60, depth=40, height=30, lid=False)
        box = SimpleNamespace(params=params, cut_layer=None, engrave_layer=None, decors=[], settings={"w": 60})
        self.make(generators=("box", box))
        box.cut_layer = self.cut
        self.generators.open_generators("box")
        self.assertEqual(len(self.document.objects), 5)                 # open box: 5 faces
        self.assertEqual(self.generators.settings["box"], {"w": 60})
        self.assertEqual(self.dialogs.kinds(), ["notify"])               # end message without a window to close

    def test_box_error_is_translated(self):
        params = box_generator.BoxParams(width=60, depth=40, height=30, thickness=-1)
        self.make(generators=("box", SimpleNamespace(params=params, cut_layer="x", engrave_layer="x", decors=[],
                                                     settings={})))
        self.generators.open_generators("box")
        kind, _title, text = self.dialogs.calls[0]
        self.assertEqual(kind, "warning")
        self.assertNotIn("box.err.", text)                               # a real message, not the key

    def _keychain_png(self):
        import tempfile
        from PIL import Image, ImageDraw
        folder = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(folder, ignore_errors=True))
        img = Image.new("RGBA", (300, 200), (255, 255, 255, 255))
        ImageDraw.Draw(img).ellipse((60, 20, 240, 180), fill=(0, 0, 0, 255))
        path = os.path.join(folder, "disc.png")
        img.save(path)
        return path

    def test_keychain_raster_image_is_linked_to_its_plate(self):
        path = self._keychain_png()
        params = keychain_generator.KeychainParams(
            image=keychain_image.ImageKeychainParams(image_path=path, engrave="raster"))
        choice = SimpleNamespace(params=params, font=("Sans Serif", True, False), cut_layer=self.cut,
                                 engrave_layer=self.cut, settings={"source": "image"})
        self.make(generators=("keychain", choice))
        self.generators.open_generators("keychain")
        self.assertEqual(len(self.document.objects), 1)                  # a group: cut + linked image
        group = self.document.objects[0]
        self.assertEqual(group.kind, "group")
        rasters = [r for r, _t in group.raster_parts()]
        self.assertEqual(len(rasters), 1)
        self.assertGreaterEqual(group.x_mm, -0.1)  # pixel rounding of the linked image (area/ppm)

    def test_piece_images_cut_one_image_per_piece(self):
        self.make()
        raster_for = piece_images(self.generators.context(), self._keychain_png(), (0, 0, 300, 200),
                                  (0.0, 0.0, 30.0, 20.0), self.cut)
        left = SimpleNamespace(base_contours=[[(0, 0), (15, 0), (15, 20), (0, 20)]])
        right = SimpleNamespace(base_contours=[[(15, 0), (30, 0), (30, 20), (15, 20)]])
        a, b = raster_for(left, 10.0, 10.0), raster_for(right, 10.0, 10.0)
        self.assertAlmostEqual(a.width_mm, 15.0, places=1)
        self.assertAlmostEqual(a.x_mm, 10.0, places=1)
        self.assertAlmostEqual(b.x_mm, 25.0, places=1)           # each half of the image in its place
        self.assertIsNone(raster_for(SimpleNamespace(base_contours=[]), 0.0, 0.0))

    def test_keychain_vector_image_engraves_on_the_engrave_layer(self):
        path = self._keychain_png()
        params = keychain_generator.KeychainParams(
            image=keychain_image.ImageKeychainParams(image_path=path, engrave="vector"))
        engrave = self.layers.layers[-1].id
        choice = SimpleNamespace(params=params, font=("Sans Serif", True, False), cut_layer=self.cut,
                                 engrave_layer=engrave, settings={})
        self.make(generators=("keychain", choice))
        self.generators.open_generators("keychain")
        tags = sorted(o.source_tag for o in self.document.objects)
        self.assertEqual(tags, ["keychain:plate", "keychain:text"])      # cut + engraving of the image

    def test_garland_is_built_and_placed_one_object_per_letter(self):
        from laser_studio_plugins.tools.garland import layout as garland_layout
        params = garland_layout.GarlandParams(text="EMA", text_height_mm=30)
        choice = SimpleNamespace(params=params, font=("Sans Serif", True, False), cut_layer=self.cut,
                                 engrave_layer=self.cut, settings={"mode": "garland"})
        self.make(generators=("garland", choice))
        self.generators.open_generators("garland")
        self.assertEqual([o.source_tag for o in self.document.objects], ["garland:letter"] * 3)
        self.assertEqual(self.generators.settings["garland"], {"mode": "garland"})
        self.assertEqual(self.dialogs.kinds(), ["notify"])

    def test_garland_raster_image_is_linked_to_each_letter(self):
        from laser_studio_plugins.tools.garland import layout as garland_layout
        params = garland_layout.GarlandParams(
            text="EMA", text_height_mm=30, holes=0, decor="image", decor_image=self._keychain_png(),
            decor_layout="fill", decor_mode="engrave", decor_raster=True)
        choice = SimpleNamespace(params=params, font=("Sans Serif", True, False), cut_layer=self.cut,
                                 engrave_layer=self.cut, settings={})
        self.make(generators=("garland", choice))
        self.generators.open_generators("garland")
        objects = self.document.objects
        self.assertTrue(objects)
        rasters = [r for o in objects for r, _t in o.raster_parts()]
        self.assertTrue(rasters)                                       # the image follows the letters
        self.assertTrue(all(o.kind == "group" for o in objects if o.raster_parts()))

    def test_garland_error_is_translated_and_imports_nothing(self):
        from laser_studio_plugins.tools.garland import layout as garland_layout
        choice = SimpleNamespace(params=garland_layout.GarlandParams(text=" "), font=("Sans Serif", True, False),
                                 cut_layer=self.cut, engrave_layer=self.cut, settings={})
        self.make(generators=("garland", choice))
        self.generators.open_generators("garland")
        kind, _title, text = self.dialogs.calls[0]
        self.assertEqual(kind, "warning")
        self.assertNotIn("garland.err.", text)
        self.assertEqual(self.document.objects, [])

    def _job_offset_state(self, x=0.0, y=0.0):
        """« Position du job » factice : lue et changée par le contrôleur, comme dans l'application."""
        state = {"offset": (x, y), "history": []}

        def set_offset(new_x, new_y):
            state["offset"] = (new_x, new_y)
            state["history"].append((new_x, new_y))
        self.generators._job_offset = lambda: state["offset"]
        self.generators._set_job_offset = set_offset
        return state

    def _keychain_choice(self, engrave, job_offset, layer=None):
        params = keychain_generator.KeychainParams(
            image=keychain_image.ImageKeychainParams(image_path=self._keychain_png(), engrave=engrave))
        return SimpleNamespace(params=params, font=("Sans Serif", True, False), cut_layer=self.cut,
                               engrave_layer=layer or self.cut, settings={}, job_offset=job_offset)

    def test_keychain_window_receives_the_current_job_offset(self):
        seen = {}

        class Forms(FakeForms):
            def generators(self, start, requests, **_close):
                seen.update(requests)
                return
        self.make()
        self.forms = Forms()
        self.generators.forms = self.forms
        self._job_offset_state(3.0, 4.0)
        self.generators.open_generators("keychain")
        self.assertEqual(seen["keychain"][2], (3.0, 4.0))

    def test_keychain_window_receives_the_sheet_and_places_the_previewed_plan(self):
        from unittest import mock
        from laser_studio_plugins.tools.keychain import build as keychain_build
        from laser_studio_plugins.tools.keychain import sheet as keychain_sheet
        seen = {}

        class Forms(FakeForms):
            def generators(self, start, requests, **_close):
                seen.update(requests)
                return
        self.make()
        self.generators.forms = Forms()
        self.layout.remember_sheet(300.0, 200.0)
        self.generators.open_generators("keychain")
        self.assertEqual(seen["keychain"][3], (300.0, 200.0))          # the preview arranges on this sheet
        # The preview sheet is placed as is: no second arrangement
        params = keychain_generator.KeychainParams(text="")
        plan = keychain_build.plan_sheet(params, ("Sans Serif", True, False), [("Emma", 2), ("Léo", 1)], 300, 200, 2)
        choice = SimpleNamespace(params=params, font=("Sans Serif", True, False), cut_layer=self.cut,
                                 engrave_layer=self.cut, settings={}, job_offset=None, sheet_entries=plan.entries,
                                 plan=plan, gap=2.0)
        self.make(generators=("keychain", choice))
        with mock.patch.object(keychain_sheet, "build_sheet", side_effect=AssertionError("rangée deux fois")):
            self.generators.open_generators("keychain")
        self.assertEqual(len(self.document.objects), 6)                 # 3 keychains: cut + engraving

    def test_keychain_without_job_position_gets_no_offset_field(self):
        seen = {}

        class Forms(FakeForms):
            def generators(self, start, requests, **_close):
                seen.update(requests)
                return
        self.make()
        self.generators.forms = Forms()
        self.generators.open_generators("keychain")                      # controller without "Job position"
        self.assertIsNone(seen["keychain"][2])

    def test_keychain_vector_applies_the_job_offset(self):
        choice = self._keychain_choice("vector", (12.0, 7.0), layer=self.layers.layers[-1].id)
        self.make(generators=("keychain", choice))
        state = self._job_offset_state(0.0, 0.0)
        self.generators.open_generators("keychain")
        self.assertEqual(state["offset"], (12.0, 7.0))
        self.assertEqual(len(self.document.objects), 2)                  # cut + vector engraving

    def test_keychain_raster_applies_the_job_offset(self):
        choice = self._keychain_choice("raster", (12.0, 7.0))
        self.make(generators=("keychain", choice))
        state = self._job_offset_state(0.0, 0.0)
        self.generators.open_generators("keychain")
        self.assertEqual(state["offset"], (12.0, 7.0))
        self.assertEqual(len(self.document.objects), 1)

    def test_keychain_unchanged_offset_leaves_the_job_position_alone(self):
        choice = self._keychain_choice("vector", (2.0, 3.0))
        self.make(generators=("keychain", choice))
        state = self._job_offset_state(2.0, 3.0)
        self.generators.open_generators("keychain")
        self.assertEqual(state["history"], [])

    def test_one_window_for_the_four_generators_reopens_on_the_last_one(self):
        class Forms(FakeForms):
            def generators(self, start, requests, **_close):
                self.opened.append((start, sorted(requests)))
                return self.answers.get("generators")
        params = box_generator.BoxParams(width=60, depth=40, height=30, lid=False)
        self.make()
        self.forms = Forms(generators=None)
        self.generators.forms = self.forms
        self.generators.open_generators("puzzle")                         # Tools menu › Puzzle: its page
        self.generators.open_generators()                               # toolbar: the default page
        self.forms.answers["generators"] = ("box", SimpleNamespace(params=params, cut_layer=self.cut,
                                                                   engrave_layer=None, decors=[], settings={}))
        self.generators.open_generators("puzzle")                       # the user confirms the box
        self.generators.open_generators()                               # reopens on the box
        kinds = ["box", "coaster", "garland", "keychain", "library", "ornament", "puzzle", "qrcode", "stencil"]
        self.assertEqual(self.forms.opened, [("puzzle", kinds), ("box", kinds), ("puzzle", kinds), ("box", kinds)])
        self.assertEqual(len(self.document.objects), 10)                # two boxes of 5 faces

    def _closing_forms(self, current, page_settings, geometry=b"geo", answer=None):
        """Fenêtre fermée par l'utilisateur sur `current` (Annuler, Échap, croix si `answer` est None)."""
        class Forms(FakeForms):
            def generators(self, start, requests, geometry=None, on_close=None, fresh=None):
                self.opened.append((start, requests, geometry))
                self.fresh = fresh
                on_close(current, page_settings, closing_geometry)
                return answer
        closing_geometry = geometry
        self.forms = Forms()
        self.generators.forms = self.forms
        return self.forms

    def test_cancelled_window_keeps_every_setting_until_the_next_launch(self):
        self.make()
        self._closing_forms("keychain", {"keychain": {"text": "Emma"}, "puzzle": {"cols": 7}})
        self.generators.open_generators("puzzle")                       # looks at the keychain, then Cancel
        self.assertEqual(self.document.objects, [])
        # New launch: new controller, same preferences.
        self.generators = GeneratorsController(self.editor, self.layout, self.forms)
        forms = self._closing_forms("keychain", {})
        self.generators.open_generators()
        start, requests, geometry = forms.opened[0]
        self.assertEqual(start, "keychain")                             # last tool shown, without import
        self.assertEqual(geometry, b"geo")                              # window size and position
        self.assertEqual(requests["keychain"][1], {"text": "Emma"})
        self.assertEqual(requests["puzzle"][3], {"cols": 7})

    def test_imported_settings_are_kept_too(self):
        params = box_generator.BoxParams(width=60, depth=40, height=30, lid=False)
        self.make()
        choice = SimpleNamespace(params=params, cut_layer=self.cut, engrave_layer=None, decors=[],
                                 settings={"w": 60})
        self._closing_forms("box", {}, answer=("box", choice))
        self.generators.open_generators("box")
        self.assertEqual(len(self.document.objects), 5)
        self.assertEqual(self.prefs["generators/settings/box"], '{"w": 60}')

    def test_unreadable_or_old_preferences_are_ignored(self):
        self.make()
        self.prefs.update({"generators/settings/box": "{pas du json", "generators/settings/puzzle": "[1, 2]",
                           "generators/settings/garland": 3, "generators/last": "outil-disparu"})
        self.generators = GeneratorsController(self.editor, self.layout, self.forms)
        forms = self._closing_forms("box", {"garland": {"bad": {1, 2}}}, geometry=None)
        self.generators.open_generators()
        start, requests, _geometry = forms.opened[0]
        self.assertNotEqual(start, "outil-disparu")
        self.assertIsNone(requests["box"][3])
        self.assertIsNone(requests["puzzle"][3])
        self.assertIsNone(requests["garland"][1])
        # Settings that cannot be written as JSON (a set): kept for the session, nothing written.
        self.assertEqual(self.generators.saved_settings("garland"), {"bad": {1, 2}})
        self.assertEqual(self.prefs["generators/settings/garland"], 3)
        self.assertNotIn("generators/geometry", self.prefs)

    def test_page_refused_saved_settings_gets_fresh_arguments(self):
        self.make()
        self.prefs["generators/settings/garland"] = '{"text": "Emma"}'
        forms = self._closing_forms("garland", {})
        self.generators.open_generators("garland")
        self.assertEqual(forms.opened[0][1]["garland"][1], {"text": "Emma"})
        self.assertIsNone(forms.fresh("garland")[1])                   # same arguments, without the settings
        self.assertIsNone(self.generators.saved_settings("garland"))

    def test_tool_without_request_has_no_page_and_says_why(self):
        """Bibliothèque vide : pas de page ; demandée directement, son message `unavailable`, sans fenêtre."""
        from unittest import mock
        from laser_studio_plugins.tools.library import build as library_build
        self.make()
        with mock.patch.object(library_build, "load_catalog", return_value=[]):
            self.generators.open_generators("library")
            self.assertEqual(self.forms.opened, [])
            self.assertEqual([kind for kind, _title, _text in self.dialogs.calls], ["info"])
            self.generators.open_generators()
        self.assertEqual(self.forms.opened, ["generators"])

    def test_jig_beside_the_selection(self):
        self.make()
        part = ShapeObject("Rectangle", 20, 10, layer_id=self.cut, x_mm=30, y_mm=5)
        self.canvas.add_object(part)
        self.canvas.item_for(part).setSelected(True)
        self.forms.answers["jig"] = SimpleNamespace(
            params=jig.JigParams(obj_w=20, obj_h=10), position_mode="beside", position_xy=(0, 0), with_base=False,
            cut_layer=self.cut, settings={})
        self.generators.open_jig_generator()
        self.assertGreater(len(self.document.objects), 1)
        self.assertEqual(self.dialogs.kinds(), ["info"])


@unittest.skipIf(GeneratorsController is None, "PyQt6 non importable ici")
class LayoutTests(GeneratorsTests.__base__):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    make = GeneratorsTests.make

    def test_nesting_without_objects_says_so(self):
        self.make()
        self.layout.open_nesting()
        self.assertEqual(self.dialogs.kinds(), ["info"])
        self.assertEqual(self.forms.opened, [])

    def test_serial_duplicate_adds_copies_in_one_undoable_step(self):
        self.make()
        part = ShapeObject("Rectangle", 20, 10, layer_id=self.cut, x_mm=5, y_mm=5)
        self.canvas.add_object(part)
        self.canvas.item_for(part).setSelected(True)
        params = {"count": 3, "layout": "grid", "cols": 3, "gap_x": 2.0, "gap_y": 2.0, "names": [],
                  "text_index": None}
        self.forms.answers["serial"] = SimpleNamespace(params=params, settings={})
        self.layout.open_serial_duplicate()
        self.assertEqual(len(self.document.objects), 3)
        self.assertEqual(len({o.x_mm for o in self.document.objects}), 3)        # arranged side by side
        self.assertEqual(len(self.canvas.selected_items_vector()), 3)
        self.canvas.document.undo()                                              # undo recreates the objects
        self.assertEqual([o.id for o in self.document.objects], [part.id])

    def test_serial_duplicate_finds_the_name_inside_a_group(self):
        # A library model arrives as "Cut" and "Engrave" groups: the first name is inside.
        self.make()
        cut = GroupObject([ShapeObject("Rectangle", 20, 50, layer_id=self.cut, x_mm=5, y_mm=5)], name="Cut")
        name = TextObject("Prénom", size_mm=5, layer_id=self.cut, x_mm=8, y_mm=20)
        engrave = GroupObject([name], name="Engrave")
        for obj in (cut, engrave):
            self.canvas.add_object(obj)
            self.canvas.item_for(obj).setSelected(True)
        offered = []

        def serial(texts, *args):
            offered.extend(texts)
            params = {"count": 2, "layout": "grid", "cols": 2, "gap_x": 2.0, "gap_y": 2.0,
                      "names": ["Léa", "Tom"], "text_index": texts[0][1], "keep_center": True}
            return SimpleNamespace(params=params, settings={})
        self.forms.serial = serial
        self.layout.open_serial_duplicate()
        self.assertEqual(offered, [("Prénom", (1, 0))])
        names = [g.children[0].text for g in self.document.objects if g.name == "Engrave"]
        self.assertEqual(sorted(names), ["Léa", "Tom"])

    def test_failed_serial_duplicate_leaves_the_canvas_unchanged(self):
        self.make()
        part = ShapeObject("Rectangle", 20, 10, layer_id=self.cut, x_mm=5, y_mm=5)
        self.canvas.add_object(part)
        self.canvas.item_for(part).setSelected(True)
        self.forms.answers["serial"] = SimpleNamespace(params={"count": 3, "layout": "grid"}, settings={})  # incomplete
        self.layout.open_serial_duplicate()
        self.assertEqual(self.dialogs.kinds(), ["warning"])
        self.assertEqual([o.id for o in self.document.objects], [part.id])

    def test_nesting_moves_the_pieces_onto_the_sheet(self):
        self.make()
        parts = [ShapeObject("Rectangle", 20, 10, layer_id=self.cut, x_mm=500 + 30 * i, y_mm=500) for i in range(3)]
        for part in parts:
            self.canvas.add_object(part)
        options = {"sheet_w": 100.0, "sheet_h": 100.0, "spacing": 2.0, "margin": 2.0, "angles": (0.0,),
                   "cell": 1.0, "origin": (0.0, 0.0), "fill_voids": False, "min_void": 0.0, "touch": False,
                   "touch_gap": 0.0, "merge_edges": False}
        self.forms.answers["nesting"] = SimpleNamespace(scope="all", options=options, settings={})
        self.layout.open_nesting()
        for part in parts:
            self.assertLess(part.x_mm, 100)
            self.assertLess(part.y_mm, 100)
            self.assertEqual(self.canvas.item_for(part).obj, part)
        self.canvas.document.undo()
        self.assertEqual(sorted(o.x_mm for o in self.document.objects), [500, 530, 560])

    def test_sheet_size_is_shared_with_the_ornaments(self):
        self.make()
        self.assertEqual(self.layout.sheet_default(), (self.editor.machine.bed_w, self.editor.machine.bed_h))
        self.layout.remember_sheet(300.0, 200.0)
        self.assertEqual(self.layout.sheet_default(), (300.0, 200.0))
        self.generators.open_generators("ornament")                       # cancelled: the sheet is offered
        self.assertEqual(self.forms.opened, ["generators"])


class NoWindowInControllersTests(unittest.TestCase):
    """Les contrôleurs ne construisent pas de fenêtre : ils passent par EditorForms ou UserDialogs."""

    def test_controllers_import_no_dialog_module(self):
        pattern = re.compile(r"from laser_studio\.ui\.(dialogs|vector_editor)\b|QDialog")
        offenders = []
        for name in sorted(os.listdir(os.path.join(ROOT, "controllers"))):
            if not name.endswith(".py"):
                continue
            with open(os.path.join(ROOT, "controllers", name), encoding="utf-8") as f:
                if pattern.search(f.read()):
                    offenders.append(name)
        self.assertEqual(offenders, [])


if __name__ == "__main__":
    unittest.main()
