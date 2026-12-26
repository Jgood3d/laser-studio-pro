"""Relief engraving: source image, map of the layers and generation of the G-Code. Without widget: the tab
(ui/tabs/relief/tab.py) emits signals, the controller acts and notifies with its own.

Principle: the grayscale image becomes a depth map cut into layers (image/relief.py); the generation
(JobController.generate_relief) engraves one pass per layer. The preview of the tab is computed here, on a
reduced grid (PREVIEW_MAX_PX) to stay fluid; the G-Code is computed at the real engraving resolution.

    relief = ReliefController(settings, job, machine, dialogs, keep_ratio=tab.keep_ratio_check.isChecked,
                              tab_title=tr("relief.tab_title"))
    relief.source_changed.connect(tab.show_source)
    relief.preview_ready.connect(tab.show_relief)
    relief.load_path("visage.png")
    relief.generate()
"""
import os

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from laser_studio.image.size import open_grayscale_image
from laser_studio.gcode.relief import CUT_SILHOUETTE, relief_estimate
from laser_studio.i18n import tr
from laser_studio.image import relief as engine
from laser_studio.image.size import natural_size_mm

# Taille maximale (px, côté le plus long) de la grille de l'aperçu : au-delà, inutile et lent.
PREVIEW_MAX_PX = 1200
# Délai (ms) avant le calcul de l'aperçu : plusieurs changements rapprochés, un seul calcul.
PREVIEW_DELAY_MS = 150


class ReliefController(QObject):
    """Source image (`source`, grayscale PIL) and map of the layers of the relief engraving.

    `settings`: ReliefSettings; any setting change restarts the preview. `job`: JobController, which generates
    the G-Code (generate_relief) and reports a click on a cell of the relief test matrix (relief_cell_applied).
    `machine`: MachineConfig (bed size). `dialogs`: UserDialogs. `keep_ratio()`: the proportions of the image are
    kept when one dimension is changed. `tab_title`: name of the tab, quoted in the messages.

    Signals:
    - source_changed(image or None): image loaded, rotated or removed;
    - preview_ready(relief image, layers used, passes, seconds): preview to show (light = surface, dark = deep)
      and what will have to be engraved, with an estimate of the engraving time (-1 if impossible);
    - status(text, tooltip): message for the status bar.
    """

    source_changed = pyqtSignal(object)
    preview_ready = pyqtSignal(object, int, int, float)
    status = pyqtSignal(str, str)

    def __init__(self, settings, job, machine, dialogs, *, keep_ratio, tab_title, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.job = job
        self.machine = machine
        self.dialogs = dialogs
        self._keep_ratio = keep_ratio
        self._tab_title = tab_title
        self.source = None
        self._subject = None                # (image, masque du sujet) : voir _subject_mask
        # Vrai pendant que le contrôleur pose lui-même la taille : la règle des proportions ne doit pas la corriger.
        self._applying_size = False
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(PREVIEW_DELAY_MS)
        self._timer.timeout.connect(self.refresh_preview)
        settings.changed.connect(self._settings_changed)
        job.relief_cell_applied.connect(self.apply_cell)

    # -- état

    def has_image(self):
        """True if a source image is loaded.

        Returns:
            True when an image is loaded.
        """
        return self.source is not None

    # -- image source

    def open_image(self):
        """Ask for an image and load it (load_path)."""
        path = self.dialogs.open_file(tr("image.open_title"), tr("image.file_filter"))
        if path:
            self.load_path(path)

    def load_path(self, path):
        """Load `path` at its original size (according to its stored resolution, 96 DPI by default), reduced if
        needed to fit on the bed. Error message if the file is unreadable. Return True if the image is loaded.

        Args:
            path: path of the image.

        Returns:
            True if the image is loaded.
        """
        try:
            image, file_dpi = open_grayscale_image(path)
        except Exception as e:
            self.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return False
        w_mm, h_mm, used_dpi, shrunk = natural_size_mm(image.width, image.height, file_dpi,
                                                       self.machine.bed_w, self.machine.bed_h)
        self._set_source(image, (w_mm, h_mm))
        if shrunk:
            full_w, full_h, _, _ = natural_size_mm(image.width, image.height, file_dpi)
            size_msg = tr("image.natural_size_fit").format(w=w_mm, h=h_mm, ow=full_w, oh=full_h, dpi=used_dpi)
        else:
            size_msg = tr("image.natural_size").format(w=w_mm, h=h_mm, dpi=used_dpi)
        self.status.emit(f"{tr('image.loaded').format(path=os.path.basename(path))} — {size_msg}",
                         f"{tr('image.loaded').format(path=path)}\n{size_msg}")
        return True

    def rotate_image(self, angle):
        """Rotate the image by `angle` degrees (positive = counterclockwise, as PIL); width and height of the relief
        are swapped, the scale stays the same.

        Args:
            angle: angle in degrees, positive counterclockwise.
        """
        if self.source is None:
            return
        size = (self.settings.height_mm, self.settings.width_mm)
        self._set_source(self.source.rotate(angle, expand=True), size)

    def clear(self):
        """Remove the image (the confirmation is asked by the caller)."""
        if self.source is not None:
            self._set_source(None)
            self.status.emit(tr("image.deleted"), "")

    def _set_source(self, image, size_mm=None):
        """New image (or None), then its size if `size_mm` is given: the image is already in place when the size
        fields change.

        Args:
            image: PIL image in grayscale, or None.
            size_mm: (width, height) in mm, None to keep the size.
        """
        self.source = image
        if size_mm is not None:
            self._apply_size(*size_mm)
        self.source_changed.emit(image)
        self.schedule_preview()

    def _apply_size(self, w_mm, h_mm):
        self._applying_size = True
        try:
            self.settings.update(width_mm=w_mm, height_mm=h_mm)
        finally:
            self._applying_size = False

    def dimension_changed(self, axis, value):
        """Width (`axis` "w") or height ("h") entered: the other dimension follows the proportions of the image if
        they are kept.

        Args:
            axis: "w" or "h".
            value: new dimension in mm.
        """
        if self._applying_size or not self._keep_ratio() or self.source is None:
            return
        aspect = self.source.height / self.source.width
        if axis == "w":
            self._apply_size(value, value * aspect)
        else:
            self._apply_size(value / aspect, value)

    # -- aperçu

    def _settings_changed(self, _changes):
        self.schedule_preview()

    def schedule_preview(self, *_args):
        """Compute the preview again shortly after the last change.

        Args:
            _args: arguments of the signal, ignored.
        """
        self._timer.start(PREVIEW_DELAY_MS)

    def level_map(self, max_px=None):
        """Map of the layers of the image with the current settings (image.relief.to_levels), at the engraving
        resolution, or reduced to fit within `max_px` per side (preview). Raises ValueError if the size or the
        resolution is invalid or the grid too large.

        Args:
            max_px: maximum size per side in pixels for a preview, None for the engraving resolution.

        Returns:
            The map of levels.

        Raises:
            ValueError: invalid size or resolution, or grid too large.
        """
        s = self.settings
        lines_mm = s.lines_mm
        if max_px is not None:
            lines_mm = min(lines_mm, max_px / max(s.width_mm, s.height_mm))
        grid = engine.resample(self.source, s.width_mm, s.height_mm, lines_mm)
        keep = None                                     # points à graver (le sujet et sa marge), None : tous
        if s.ignore_background:
            keep = engine.fit_mask(self._subject_mask(), grid.size, s.background_margin_mm * lines_mm)
        black, white = s.black_point, s.white_point
        if s.auto_levels:
            black, white = engine.auto_points(grid, keep)
        grid = engine.stretch_levels(grid, black, white)
        depths = s.depth_values
        if depths:
            levels = engine.to_levels_measured(grid, depths, invert=s.invert, smoothing_px=s.smoothing_mm * lines_mm)
        else:
            levels = engine.to_levels(grid, s.levels, invert=s.invert, gamma=s.gamma,
                                      smoothing_px=s.smoothing_mm * lines_mm)
        if keep is not None:
            levels[~keep] = 0                           # le fond reste à la surface
        return levels

    def _subject_mask(self):
        """Subject of the image (image.relief.subject_mask), computed once per image."""
        if self._subject is None or self._subject[0] is not self.source:
            self._subject = (self.source, engine.subject_mask(self.source))
        return self._subject[1]

    def refresh_preview(self):
        """Compute the preview of the relief and publish it (preview_ready); without image, or with an invalid size,
        nothing is published.
        """
        if self.source is None:
            return
        try:
            level_map = self.level_map(PREVIEW_MAX_PX)
        except ValueError:
            return
        used = engine.max_level(level_map)
        self.preview_ready.emit(engine.depth_preview(level_map, self.settings.levels), used,
                                used * self.settings.passes_per_level, self._estimated_seconds(level_map))

    def _estimated_seconds(self, level_map):
        """Estimated engraving time (gcode.relief.relief_estimate) with the current settings, -1 if it cannot be
        computed.

        Args:
            level_map: map of levels.

        Returns:
            The duration in seconds, or -1.
        """
        try:
            params = self.job.relief_params(self.settings)
            return relief_estimate(level_map, params, self.settings.passes_per_level)[1]
        except Exception:  # réglages pas encore calculables : le temps estimé n'est alors pas affiché
            return -1.0

    # -- G-Code

    def generate(self):
        """Compute the relief at the real resolution and launch the generation of its G-Code (JobController).
        Message if there is no image, if the computation is impossible or if there is nothing to engrave. Return
        True if the generation started; the 2D preview then shows at the end (JobDisplay.show_generated).

        Returns:
            True if the generation started.
        """
        if self.source is None:
            self.dialogs.warning(tr("relief.no_image_title"), tr("relief.no_image_body"))
            return False
        try:
            level_map = self.level_map()
        except ValueError as e:
            self.dialogs.warning(tr("relief.no_image_title"), tr("relief.error_body").format(error=e))
            return False
        used = engine.max_level(level_map)
        if used == 0:
            self.dialogs.warning(tr("relief.no_image_title"), tr("relief.nothing_body"))
            return False
        silhouette = None
        if self.settings.cut and self.settings.cut_shape == CUT_SILHOUETTE:
            silhouette = engine.silhouette_outline(self.source, self.settings.width_mm, self.settings.height_mm,
                                                   self.settings.cut_margin_mm)
        if not self.job.generate_relief(level_map, self.settings, self._tab_title, silhouette):
            return False
        s = self.settings
        self.status.emit(tr("relief.started").format(passes=used * s.passes_per_level, used=used,
                                                     width=s.width_mm, height=s.height_mm), "")
        return True

    # -- matrice de test en relief

    def apply_cell(self, speed, power):
        """Speed (mm/min) and power (%) of a cell of the relief test matrix clicked in the 2D preview.

        Args:
            speed: speed in mm/min.
            power: power in percent.
        """
        self.settings.update(speed=speed, power=power)
        self.status.emit(tr("relief.cell_applied").format(speed=speed, power=power), "")
