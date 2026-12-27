"""G-Code generation, without Qt: pure functions, testable without window or machine. The threads of
controllers/workers.py only call them.

- job.build_job_gcode: a complete job (image, vector layers), according to params.JobParams;
- raster: engraving of a dithered image;
- vector: vector layers (filled engraving, cutting, marking);
- test_matrix.build_test_matrix_gcode: speed x power / passes test matrix (engraving, relief, cutting);
- relief.relief_gcode: relief engraving, layer by layer (one pass per layer);
- calibration.bidir_test_gcode: calibration pattern for the back and forth shift.

No module of this package imports PyQt6 (checked by tests/test_gcode_package.py).
"""
from laser_studio.gcode.calibration import BIDIR_TEST_DEFAULT_OFFSETS, bidir_test_gcode
from laser_studio.gcode.common import GcodeResult
from laser_studio.gcode.job import build_job_gcode
from laser_studio.gcode.params import JobParams
from laser_studio.gcode.raster import image_origin
from laser_studio.gcode.relief import relief_gcode
from laser_studio.gcode.test_matrix import MATRIX_CUT, MATRIX_ENGRAVE, MATRIX_RELIEF, build_test_matrix_gcode
from laser_studio.gcode.vector import build_vector_layers_gcode

__all__ = [
    "BIDIR_TEST_DEFAULT_OFFSETS",
    "GcodeResult",
    "JobParams",
    "MATRIX_CUT",
    "MATRIX_ENGRAVE",
    "MATRIX_RELIEF",
    "bidir_test_gcode",
    "build_job_gcode",
    "build_test_matrix_gcode",
    "build_vector_layers_gcode",
    "image_origin",
    "relief_gcode",
]
