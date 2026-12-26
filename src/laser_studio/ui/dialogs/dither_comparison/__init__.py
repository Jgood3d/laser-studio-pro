"""Window comparing the dithering algorithms.

Usage:

    from laser_studio.ui.dialogs.dither_comparison import DitherComparisonDialog

    dialog = DitherComparisonDialog(self, [("Stucki", array), ...])
    dialog.algorithm_chosen.connect(images.choose_algorithm)
"""

from laser_studio.ui.dialogs.dither_comparison.dialog import DitherComparisonDialog

__all__ = ["DitherComparisonDialog"]
