""""Test matrix" page: settings of the calibration grid.

Usage:

    from laser_studio.ui.settings.test_matrix import TestMatrixPage

    page = TestMatrixPage(lines_mm=10.0)
    page.generate_requested.connect(self.generate_test_matrix)
    params = page.matrix_params()
"""

from laser_studio.ui.settings.test_matrix.page import TestMatrixPage

__all__ = ["TestMatrixPage"]
