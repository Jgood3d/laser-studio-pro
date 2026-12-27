"""Texts of the vector editor that stayed in French in an English interface: object names, selection description,
origin label, quotes around a text, "&" of a button."""
import unittest

import support  # noqa: F401

try:
    from PyQt6.QtWidgets import QPushButton
    from laser_studio.i18n import get_current_language, set_language, tr
    from laser_studio.models.vector_objects import ShapeObject, TextObject
    from laser_studio.ui.vector_editor.objects_panel import object_label, shape_label
except ImportError:  # PyQt6 missing
    QPushButton = None


@unittest.skipIf(QPushButton is None, "PyQt6 non importable ici")
class EnglishLabelsTests(unittest.TestCase):
    def setUp(self):
        self.app = support.qapp()
        previous = get_current_language()
        set_language("en")
        self.addCleanup(set_language, previous)

    def test_shapes_and_texts_are_named_in_english(self):
        self.assertEqual(object_label(ShapeObject(shape_type=ShapeObject.POLYGON)), "Regular polygon")
        self.assertEqual(object_label(ShapeObject(shape_type=ShapeObject.STAR)), "Star")
        self.assertEqual(object_label(TextObject(text="Workshop")), "“Workshop”")
        self.assertEqual(shape_label("Unknown"), "Unknown")       # unknown stored type: shown as stored

    def test_descriptions_and_origin_are_in_english(self):
        self.assertEqual(tr("objects.selection_desc").format(n=2, w=10, h=5),
                         "2 objects selected — Area: 10.00 × 5.00 mm")
        self.assertEqual(tr("vector.origin_label"), "0,0 (origin)")

    def test_drag_and_drop_ampersand_is_shown(self):
        button = QPushButton(tr("ui.vector_import_drop"))
        self.assertIn("drag & drop", button.text().replace("&&", "&"))
        self.assertNotIn("& d", tr("ui.vector_import_drop").replace("&&", ""))   # no lone "&" left: no mnemonic


if __name__ == "__main__":
    unittest.main()
