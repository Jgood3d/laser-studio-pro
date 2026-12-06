"""Pièce par pièce : chaque pièce (contour découpé et ce qu'il contient) gravée puis découpée avant la suivante
(vector/order.split_into_pieces, gcode/job.py), réglage enregistré dans le projet et proposé par « Dupliquer en
série »."""
import math
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from laser_studio.vector import order as vo  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gcode_reader import burn_paths  # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.controllers.layout import LayoutController
    from laser_studio.gcode.job import build_job_gcode
    from laser_studio.gcode.params import JobParams
    from laser_studio.models.grbl import GrblConfig
    from laser_studio.ui.dialogs.serial_duplicate import SerialDuplicateDialog
except ImportError:  # PyQt6 ou numpy manquant
    build_job_gcode = None


def circle(cx, cy, r, n=48):
    pts = [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    return pts + [pts[0]]


def square(cx, cy, half):
    pts = [(cx - half, cy - half), (cx + half, cy - half), (cx + half, cy + half), (cx - half, cy + half)]
    return pts + [pts[0]]


def layer(name, mode):
    return {"name": name, "mode": mode, "power": 50.0, "speed": 1000, "passes": 1, "line_interval": 0.5}


def medals(centres_y):
    """Médailles en colonne : contour et trou d'accroche découpés, motif gravé (rempli), texte marqué."""
    cut, fill, mark = [], [], []
    for y in centres_y:
        cut += [circle(50, y, 20), circle(50, y + 15, 2)]
        fill.append([square(50, y, 8)])
        mark.append(square(50, y - 12, 3))
    return {"G": {"layer": layer("Gravure", "engrave_fill"), "polygons": [p for g in fill for p in g],
                  "polygon_groups": fill},
            "M": {"layer": layer("Texte", "mark"), "polygons": mark, "polygon_groups": [[p] for p in mark]},
            "C": {"layer": layer("Découpe", "cut"), "polygons": cut, "polygon_groups": [[p] for p in cut]}}


class SplitTests(unittest.TestCase):
    def test_each_medal_becomes_a_piece_from_bottom_to_top(self):
        data = medals([150, 50, 100])                          # ordre de création : pas l'ordre de passage
        pieces = vo.split_into_pieces(data)
        self.assertEqual(len(pieces), 3)
        for piece, y in zip(pieces, (50, 100, 150)):
            self.assertEqual(len(piece["C"]["polygons"]), 2)  # contour et trou de CETTE médaille
            self.assertEqual(len(piece["G"]["polygon_groups"]), 1)
            self.assertEqual(len(piece["G"]["polygons"]), 1)
            self.assertEqual(len(piece["M"]["polygons"]), 1)
            ys = [p[1] for poly in piece["C"]["polygons"] + piece["G"]["polygons"] for p in poly]
            self.assertTrue(all(y - 21 <= v <= y + 21 for v in ys))
            self.assertIs(piece["G"]["layer"], data["G"]["layer"])     # réglages du calque gardés

    def test_what_is_in_no_piece_goes_last(self):
        data = medals([50, 100])
        stray = square(200, 200, 5)
        data["M"]["polygons"].append(stray)
        pieces = vo.split_into_pieces(data)
        self.assertEqual(len(pieces), 3)
        self.assertEqual(pieces[-1]["M"]["polygons"], [stray])
        self.assertEqual(pieces[-1]["C"]["polygons"], [])

    def test_a_single_piece_or_no_cut_keeps_the_job_as_it_is(self):
        one = medals([50])
        self.assertEqual(vo.split_into_pieces(one), [one])
        no_cut = {"M": {"layer": layer("Texte", "mark"), "polygons": [square(0, 0, 2), square(50, 0, 2)]}}
        self.assertEqual(vo.split_into_pieces(no_cut), [no_cut])


@unittest.skipIf(build_job_gcode is None, "environnement : PyQt6 ou numpy absent")
class GcodeTests(unittest.TestCase):
    def build(self, piece_by_piece):
        params = JobParams(width_mm=10.0, height_mm=10.0, origin_pos="bottom_left", offset_x=0.0, offset_y=0.0,
                           speed_engrave=1000, power_engrave=50.0, laser_cmd="M4", s_max=1000,
                           piece_by_piece=piece_by_piece)
        return build_job_gcode(None, params, medals([50, 100, 150])).gcode

    @staticmethod
    def layer_names(text):
        return [line.split("'")[1] for line in text.splitlines() if line.startswith("; --- CALQUE")]

    def test_each_piece_is_engraved_then_cut_before_the_next(self):
        parts = self.build(True).split("; --- PIÈCE ")[1:]
        self.assertEqual([p.split(" ---")[0] for p in parts], ["1/3", "2/3", "3/3"])
        for part in parts:
            self.assertEqual(self.layer_names(part), ["Gravure", "Texte", "Découpe"])   # gravure, puis découpe

    def test_off_by_default_all_engraving_runs_before_cutting(self):
        text = self.build(False)
        self.assertNotIn("PIÈCE", text)
        self.assertEqual(self.layer_names(text), ["Gravure", "Texte", "Découpe"])

    def test_same_burned_paths_either_way(self):
        def burns(text):
            return sorted(map(tuple, burn_paths(text.splitlines())))
        self.assertEqual(burns(self.build(True)), burns(self.build(False)))


@unittest.skipIf(build_job_gcode is None, "environnement : PyQt6 ou numpy absent")
class ProjectAndDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_saved_in_the_project_and_off_for_an_old_project(self):
        grbl = GrblConfig()
        grbl.update(piece_by_piece=True)
        self.assertEqual(grbl.to_project(), {"safe_cut_order": True, "piece_by_piece": True,
                                              "merge_edges": False})
        grbl.load_project({"safe_cut_order": True})                 # ancien projet : toute la gravure d'abord
        self.assertFalse(grbl.piece_by_piece)
        grbl.load_project({"piece_by_piece": True})
        self.assertTrue(grbl.piece_by_piece)

    def test_dialog_offers_the_choice(self):
        dialog = SerialDuplicateDialog(None, [], 3, 40.0, 40.0, 400.0, 400.0, {"piece_by_piece": True})
        self.addCleanup(dialog.deleteLater)
        self.assertTrue(dialog.params()["piece_by_piece"])
        dialog.check_piece_by_piece.setChecked(False)
        self.assertFalse(dialog.params()["piece_by_piece"])

    def test_serial_duplicate_sets_the_project_option(self):
        grbl = GrblConfig()
        editor = mock.Mock()
        editor.selected_objects.return_value = [mock.Mock()]
        editor.canvas.objects = editor.selected_objects.return_value
        editor.layers.layers = []                                    # pas de calque de découpe : pas de kerf
        forms = mock.Mock()
        forms.serial.return_value = mock.Mock(params={"piece_by_piece": True, "merge_edges": False, "names": []},
                                              settings={"count": 3})
        layout = LayoutController(editor, forms, grbl=grbl)
        layout.serial_settings = {"count": 2}
        result = mock.Mock(n_copies=3, extent=(40, 120), unplaced=0, overflow=[])
        with mock.patch("laser_studio.controllers.layout.object_bounds", return_value=(0, 0, 40, 40)), \
                mock.patch.object(layout, "_run_serial_duplicate", return_value=result):
            layout.open_serial_duplicate()
        # Valeurs du projet, pas celles de la dernière fenêtre.
        self.assertEqual(forms.serial.call_args[0][-1],
                         {"count": 2, "piece_by_piece": False, "merge_edges": False, "kerf_gap": 0.0})
        self.assertTrue(grbl.piece_by_piece)
        self.assertNotIn("piece_by_piece", layout.serial_settings)     # réglage du projet, pas de la fenêtre


if __name__ == "__main__":
    unittest.main()
