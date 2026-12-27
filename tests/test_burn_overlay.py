"""Gravure en temps réel sur l'aperçu 2D : les traits gravés passent en rouge (Preview2DTab.update_burn)."""
import os
import tempfile
import unittest

import support  # noqa: F401

# Isolated application preferences and data: the test does not touch the user's ones.
_TMP = tempfile.mkdtemp()
os.environ.setdefault("XDG_CONFIG_HOME", _TMP)
os.environ.setdefault("XDG_DATA_HOME", _TMP)

try:
    from laser_studio.ui.app import main_window
except ImportError:  # PyQt6, pyqtgraph... missing
    main_window = None

# Three lines engraved on a Y=0 row (lines no. 4, 5, 6 of the send), after a travel move.
GCODE = "\n".join([
    "; --- PHASE 1 : GRAVURE IMAGE ---",
    "G21", "G90", "M4 S0",              # lines 0, 1, 2
    "G0 X0 Y0",                         # line 3: move, not engraved
    "G1 X10 S500 F1000",                # line 4: stroke 0
    "G1 X20 S800",                      # line 5: stroke 1
    "G1 X30 S200",                      # line 6: stroke 2
    "M5",
])


@unittest.skipIf(main_window is None, "main_window non importable ici")
class BurnOverlayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()
        from job_fakes import start_memory_preferences
        start_memory_preferences(cls)           # nothing written to the user's settings
        cls.win = main_window.FullLaserStudio()

    def setUp(self):
        self.win.job_display.plot(GCODE)
        self.tab = self.win.tab_vector_2d

    def red_points(self):
        xs, _ys = self.tab.burn_overlay.getData()
        return [] if xs is None else [round(float(v), 3) for v in xs if v == v]

    def test_segments_are_mapped_to_streamed_lines(self):
        self.assertEqual(list(self.tab.burn.line_idx), [4, 5, 6])
        self.assertEqual(len(self.tab.burn.segments), 3)

    def test_head_in_the_middle_of_the_second_stroke(self):
        self.tab.set_lines_acked(7)                     # GRBL accepted everything
        self.tab.update_burn(15.0, 0.0)        # head in the middle of stroke 1
        self.assertEqual(self.tab.burn.done, 1)       # stroke 0 engraved
        self.assertEqual(self.red_points(), [0.0, 10.0, 10.0, 15.0])   # + stroke 1 up to the head

    def test_nothing_is_red_before_grbl_accepts_the_lines(self):
        self.tab.set_lines_acked(4)                     # no engraved stroke accepted yet
        self.tab.update_burn(15.0, 0.0)
        self.assertEqual(self.tab.burn.done, 0)
        self.assertEqual(self.red_points(), [])

    def test_never_goes_back_and_finishes_all_red(self):
        self.tab.set_lines_acked(7)
        self.tab.update_burn(25.0, 0.0)
        self.tab.update_burn(5.0, 0.0)          # late report: we do not go back
        self.assertEqual(self.tab.burn.done, 2)
        self.tab.finish_burn(True)
        self.assertEqual(self.tab.burn.done, 3)

    def test_interrupted_job_keeps_what_was_engraved(self):
        self.tab.set_lines_acked(7)
        self.tab.update_burn(12.0, 0.0)
        self.tab.finish_burn(False)
        self.assertEqual(self.tab.burn.done, 1)

    def test_new_job_on_the_same_gcode_starts_from_zero(self):
        self.tab.set_lines_acked(7)
        self.tab.update_burn(25.0, 0.0)
        self.win.engraver.stream_starting.emit(GCODE)  # send of the same G-Code: simple reset
        self.assertEqual((self.tab.burn.done, self.red_points()), (0, []))


if __name__ == "__main__":
    unittest.main()
