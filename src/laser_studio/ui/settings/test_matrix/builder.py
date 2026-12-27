""""Test matrix" page and its logic of test from an image, connected.

page, matrix_image = build_test_matrix_page(lines_mm, generate=..., loaded_image=..., image_settings=...)
"""
from laser_studio.controllers.matrix_image import MatrixImageController
from laser_studio.ui.settings.test_matrix.page import TestMatrixPage
from laser_studio.ui.user_dialogs import UserDialogs


def build_test_matrix_page(lines_mm, *, generate, loaded_image, image_settings):
    """Page at `lines_mm` lines/mm; `generate()`: "Generate" button; test from an image: `loaded_image()` -> (image,
    width mm) or None, `image_settings()`: dithering settings. Returns (page, MatrixImageController).

    Args:
        lines_mm: engraving resolution in lines/mm.
        generate: function called by "Generate".
        loaded_image: function returning (image, width in mm) or None.
        image_settings: function returning the dithering settings.

    Returns:
        The pair (TestMatrixPage, MatrixImageController).
    """
    page = TestMatrixPage(lines_mm)
    page.generate_requested.connect(generate)
    # Test from an image: chosen file, or image of "Graver une
    # image" (engrave an image) with its dithering settings.
    matrix_image = MatrixImageController(
        page,
        loaded_image=loaded_image,
        image_settings=image_settings,
        dialogs=UserDialogs(page),          # centred on the matrix window
    )
    page.choose_image_requested.connect(matrix_image.choose_image)
    page.use_loaded_image_requested.connect(matrix_image.use_loaded_image)
    page.image_test_toggled.connect(matrix_image.on_image_test_toggled)
    return page, matrix_image
