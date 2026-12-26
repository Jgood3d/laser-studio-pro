"""Test matrix from an image: source image and engraved area."""

from PIL import Image

from laser_studio.i18n import tr
from laser_studio.image import matrix as matrix_image

# Résolutions d'image plausibles, en DPI : en dehors, la taille réelle de
# l'image n'est pas déduite de sa résolution.
PLAUSIBLE_DPI = (20.0, 2400.0)


class MatrixImageController:
    """Load the image of the test (file, or canvas image) and prepare the image area engraved in each cell.

        matrix_image = MatrixImageController(
            page, loaded_image=images.matrix_image, image_settings=images.matrix_settings
        )
        page.choose_image_requested.connect(matrix_image.choose_image)

    `page`: the "Test Matrix" page (TestMatrixPage). `loaded_image()`: (PIL image, width in mm) of the canvas
    image, or None if there is none. `image_settings()`: dithering settings (see
    models/image_settings.processing_params).
    """

    def __init__(self, page, loaded_image, image_settings, dialogs=None):
        self._page = page
        # Boîtes de dialogue (UserDialogs) : centrées sur la page de la matrice
        # par défaut, ou un objet qui répond à la place de l'utilisateur.
        if dialogs is None:
            from laser_studio.ui.user_dialogs import UserDialogs
            dialogs = UserDialogs(page)
        self._dialogs = dialogs
        self._loaded_image = loaded_image
        self._image_settings = image_settings

    def choose_image(self):
        """Choice of an image file for the test, at its real size if its resolution is plausible."""
        page = self._page
        path = self._dialogs.open_file(tr("ui.mat_image_file_title"), tr("ui.mat_image_file_filter"))
        if not path:
            return
        try:
            with Image.open(path) as img:
                img.load()
                dpi = img.info.get("dpi")
                gray = matrix_image.to_gray(img)
        except Exception as e:
            self._dialogs.warning(tr("ui.mat_image_group"), tr("ui.mat_image_open_error").format(error=e))
            return
        name = path.replace("\\", "/").rsplit("/", 1)[-1]
        page.set_source_image(gray, name, self._real_width_mm(gray, dpi))
        page.set_image_test_checked(True)

    @staticmethod
    def _real_width_mm(image, dpi):
        """Real width according to the resolution of the image if it is plausible, otherwise None (the entered width
        is kept).

        Args:
            image: PIL image.
            dpi: resolution of the file, a number or an (x, y) pair.

        Returns:
            The width in mm, or None.
        """
        try:
            dpi_x = float(dpi[0] if isinstance(dpi, (tuple, list)) else dpi)
        except (TypeError, ValueError, IndexError):
            return None
        low, high = PLAUSIBLE_DPI
        if low <= dpi_x <= high:
            return image.width / dpi_x * 25.4
        return None

    def use_loaded_image(self):
        """Take the canvas image, at its width on the canvas."""
        loaded = self._loaded_image()
        if loaded is None:
            self._dialogs.info(tr("ui.mat_image_group"), tr("ui.mat_image_loaded_none"))
            return
        image, width_mm = loaded
        self._page.set_source_image(
            matrix_image.to_gray(image),
            tr("ui.mat_image_use_loaded"),
            width_mm,
        )

    def on_image_test_toggled(self, checked):
        """Test from an image ticked with no chosen image: take that of the canvas, if there is one.

        Args:
            checked: state of the box.
        """
        if (
            checked
            and self._page.source_image is None
            and self._loaded_image() is not None
        ):
            self.use_loaded_image()

    def build_tile(self, lines_mm):
        """Image area to engrave in each cell.

        Cropped then processed like an image engraving (settings of the canvas image), at `lines_mm` lines/mm.
        Return {arr, w_mm, h_mm, grayscale}, or None (message shown). Short computation (a few hundred pixels per
        side): done here, without thread.

        Args:
            lines_mm: resolution in lines per mm.

        Returns:
            The tile with `arr`, `w_mm`, `h_mm` and `grayscale`, or None.
        """
        # Import tardif : controllers/workers dépend de Qt et de numba.
        from laser_studio.controllers.workers import ImageProcessingWorker

        page = self._page
        if page.source_image is None and self._loaded_image() is not None:
            self.use_loaded_image()
        src = page.source_image
        if src is None:
            self._dialogs.warning(tr("ui.mat_image_missing_title"), tr("ui.mat_image_missing_body"))
            return None
        try:
            box, w_mm, h_mm = matrix_image.crop_box_px(
                src.width, src.height, *page.tile_settings()
            )
        except ValueError as e:
            self._dialogs.warning(tr("ui.mat_image_group"), str(e))
            return None
        if int(w_mm * lines_mm) < 1 or int(h_mm * lines_mm) < 1:
            self._dialogs.warning(tr("ui.mat_image_group"), tr("ui.mat_tile_too_small"))
            return None
        params = {
            "w_mm": w_mm,
            "h_mm": h_mm,
            "lmm": lines_mm,
            **self._image_settings(),
            # Ni miroir ni effet BD : la case de la matrice montre l'image elle-même.
            "mirror_h": False,
            "mirror_v": False,
            "cartoon_r": 0,
        }
        # Négatif propre à la matrice (case dans le cadre « Test à partir
        # d'une image »), prioritaire sur celui de l'image du canevas.
        # hasattr : fakes de tests / anciennes pages sans la méthode gardent
        # le négatif des réglages image.
        if hasattr(page, "image_test_invert"):
            params["invert"] = page.image_test_invert()
        result = {}
        worker = ImageProcessingWorker(src.crop(box), params)
        worker.finished.connect(lambda arr, _img: result.update(arr=arr))
        # Appel direct (et non start()) : synchrone, résultat prêt au retour.
        worker.run()
        if "arr" not in result:
            self._dialogs.warning(tr("ui.mat_image_group"), tr("ui.mat_tile_too_small"))
            return None
        return {
            "arr": result["arr"],
            "w_mm": w_mm,
            "h_mm": h_mm,
            "grayscale": params["algo"] == "Niveaux de Gris",
        }
