"""Gravure en relief : image source, carte des couches et génération du G-Code. Sans widget : l'onglet
(ui/tabs/relief/tab.py) émet des signaux, le contrôleur agit et prévient par les siens.

Principe : l'image en niveaux de gris devient une carte de profondeur découpée en couches (image/relief.py) ; la
génération (JobController.generate_relief) grave une passe par couche. L'aperçu de l'onglet est calculé ici, sur
une grille réduite (PREVIEW_MAX_PX) pour rester fluide ; le G-Code est calculé à la vraie résolution de gravure.

    relief = ReliefController(settings, job, machine, dialogs, keep_ratio=tab.keep_ratio_check.isChecked,
                              tab_title=tr("relief.tab_title"))
    relief.source_changed.connect(tab.show_source)
    relief.preview_ready.connect(tab.show_relief)
    relief.load_path("visage.png")
    relief.generate()
"""
import os

from PyQt6.QtCore import QObject, QTimer, pyqtSignal

from laser_studio.controllers.image import open_grayscale_image
from laser_studio.gcode.relief import CUT_SILHOUETTE, relief_estimate
from laser_studio.i18n import tr
from laser_studio.image import relief as engine
from laser_studio.image.size import natural_size_mm

# Taille maximale (px, côté le plus long) de la grille de l'aperçu : au-delà, inutile et lent.
PREVIEW_MAX_PX = 1200
# Délai (ms) avant le calcul de l'aperçu : plusieurs changements rapprochés, un seul calcul.
PREVIEW_DELAY_MS = 150


class ReliefController(QObject):
    """Image source (`source`, PIL en niveaux de gris) et carte des couches de la gravure en relief.

    `settings` : ReliefSettings ; tout changement de réglage relance l'aperçu. `job` : JobController, qui
    génère le G-Code (generate_relief) et prévient d'un clic sur une case de la matrice de test en relief
    (relief_cell_applied). `machine` : MachineConfig (taille du plateau). `dialogs` : UserDialogs. `keep_ratio()` :
    les proportions de l'image sont conservées quand on change une dimension. `tab_title` : nom de l'onglet,
    cité dans les messages.

    Signaux :
    - source_changed(image ou None) : image chargée, pivotée ou retirée ;
    - preview_ready(image de relief, couches utilisées, passes, secondes) : aperçu à afficher (clair = surface,
      sombre = profond) et ce qu'il faudra graver, avec une estimation du temps de gravure (-1 si elle est
      impossible) ;
    - status(texte, infobulle) : message pour la barre d'état.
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
        return self.source is not None

    # -- image source

    def open_image(self):
        """Demande une image et la charge (load_path)."""
        path = self.dialogs.open_file(tr("image.open_title"), tr("image.file_filter"))
        if path:
            self.load_path(path)

    def load_path(self, path):
        """Charge `path` à sa taille d'origine (d'après sa résolution enregistrée, 96 DPI à défaut), réduite si
        besoin pour tenir sur le plateau. Message d'erreur si le fichier est illisible. Renvoie True si l'image
        est chargée."""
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
        """Pivote l'image de `angle` degrés (positif = antihoraire, comme PIL) ; largeur et hauteur du relief
        s'échangent, l'échelle reste la même."""
        if self.source is None:
            return
        size = (self.settings.height_mm, self.settings.width_mm)
        self._set_source(self.source.rotate(angle, expand=True), size)

    def clear(self):
        """Retire l'image (la confirmation est demandée par l'appelant)."""
        if self.source is not None:
            self._set_source(None)
            self.status.emit(tr("image.deleted"), "")

    def _set_source(self, image, size_mm=None):
        """Nouvelle image (ou None), puis sa taille si `size_mm` est donnée : l'image est déjà en place quand
        les champs de taille changent."""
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
        """Largeur (`axis` "w") ou hauteur ("h") saisie : l'autre dimension suit les proportions de l'image si
        elles sont conservées."""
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
        """Recalcule l'aperçu peu après le dernier changement."""
        self._timer.start(PREVIEW_DELAY_MS)

    def level_map(self, max_px=None):
        """Carte des couches de l'image aux réglages actuels (image.relief.to_levels), à la résolution de
        gravure, ou réduite pour tenir dans `max_px` de côté (aperçu). Lève ValueError si la taille ou la
        résolution est invalide ou la grille trop grande."""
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
        """Sujet de l'image (image.relief.subject_mask), calculé une fois par image."""
        if self._subject is None or self._subject[0] is not self.source:
            self._subject = (self.source, engine.subject_mask(self.source))
        return self._subject[1]

    def refresh_preview(self):
        """Calcule l'aperçu du relief et le publie (preview_ready) ; sans image, ou en cas de taille invalide,
        rien n'est publié."""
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
        """Temps de gravure estimé (gcode.relief.relief_estimate) aux réglages actuels, -1 s'il n'est pas calculable."""
        try:
            params = self.job.relief_params(self.settings)
            return relief_estimate(level_map, params, self.settings.passes_per_level)[1]
        except Exception:  # réglages pas encore calculables : le temps estimé n'est alors pas affiché
            return -1.0

    # -- G-Code

    def generate(self):
        """Calcule le relief à la vraie résolution et lance la génération de son G-Code (JobController). Message
        s'il n'y a pas d'image, si le calcul est impossible ou s'il n'y a rien à graver. Renvoie True si la
        génération a démarré ; l'aperçu 2D s'affiche alors à la fin (JobDisplay.show_generated)."""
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
        """Vitesse (mm/min) et puissance (%) d'une case de la matrice de test en relief cliquée dans l'aperçu 2D."""
        self.settings.update(speed=speed, power=power)
        self.status.emit(tr("relief.cell_applied").format(speed=speed, power=power), "")
