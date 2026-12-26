"""Colour / glass separation: source image, tone sent to the canvas, previews (original, engraving, print,
simulation) and export. Without window: the view subscribes to the signals and displays; questions go through
`dialogs` (UserDialogs).

Principle: the colour image is loaded here; its tone (V channel, framed on the plate, dot gain compensated)
becomes a canvas image (tone_ready signal, controllers/separation_image.py), whose settings (brightness,
contrast, gamma, dithering, resolution) give the black layer (0 = engraved). The colour layer is computed here at
the SAME physical size; the engraving DPI is that of the image (lines/mm × 25.4).

Loading, tone, previews and export are each computed in a separate thread (BackgroundPreview): the interface does
not freeze. The computations only read a snapshot taken in the interface thread (_snapshot).

    separation = SeparationController(settings, image, engrave_lmm=image.lines_mm, dialogs=window.dialogs,
                                      engraved_task=image.engraved_task, current_preview=tab.current_preview,
                                      is_visible=tab.isVisible)
    separation.tone_ready.connect(image.show)
    separation.preview_ready.connect(tab.show_preview)
    separation.load_path("vitrail.jpg")
"""
import json
import os
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from PyQt6.QtCore import QCoreApplication, QObject, QTimer, pyqtSignal

from laser_studio.core.debug_log import get_logger
from laser_studio.gcode.raster_objects import encode_image
from laser_studio.i18n import tr
from laser_studio.image import separation as engine
from laser_studio.image.resolution import lmm_to_dpi
from laser_studio.models.separation import FRAMING_CROP, SeparationSettings
from laser_studio.ui.widgets.background_preview import BackgroundPreview

log = get_logger()

# Aperçus, dans l'ordre des boutons de SeparationTab.
PREVIEW_ORIGINAL, PREVIEW_ENGRAVE, PREVIEW_PRINT, PREVIEW_SIMULATION = range(4)
PREVIEWS = (PREVIEW_ORIGINAL, PREVIEW_ENGRAVE, PREVIEW_PRINT, PREVIEW_SIMULATION)
# Taille maxi (px) des aperçus : au-delà, inutile et lent.
PREVIEW_MAX = 1200
# Image source réduite pour les aperçus.
SOURCE_PREVIEW_MAX = 2500
# Réglages qui changent la tonalité envoyée au canevas, et ceux qui changent les aperçus.
TONE_FIELDS = frozenset({"keep_ratio", "plate_w", "plate_h", "framing", "crop_zoom", "crop_x", "crop_y", "gain"})
PREVIEW_FIELDS = TONE_FIELDS | {"saturation", "lightness", "mirror_print", "diffusion", "intensity"}
# Réglages gardés dans les préférences (JSON), relus au lancement suivant.
SETTINGS_KEY = "separation/settings"
SAVE_DELAY_MS = 500


def open_color_image(path):
    """Colour image (RGB), oriented according to EXIF; transparency is flattened on white. Raises an exception if
    the file is unreadable.

    Args:
        path: path of the image.

    Returns:
        The PIL image in RGB.
    """
    im = ImageOps.exif_transpose(Image.open(path))
    if im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info):
        im = im.convert("RGBA")
        background = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(background, im)
    return im.convert("RGB")


def _reduced(image):
    small = image.copy()
    small.thumbnail((SOURCE_PREVIEW_MAX, SOURCE_PREVIEW_MAX))
    return small


def export_paths(folder, path):
    """Files written by the export of the image `path` into `folder`: (engraving PNG, colour PNG, colour PDF).

    Args:
        folder: export folder.
        path: source image.

    Returns:
        The paths (engraving PNG, colour PNG, colour PDF).
    """
    base = os.path.join(folder, os.path.splitext(os.path.basename(path))[0])
    return f"{base}_gravure.png", f"{base}_couleur.png", f"{base}_couleur.pdf"


class SeparationController(QObject):
    """State and logic of the Separation tab.

    `settings`: SeparationSettings (plate, framing, dot gain, colour, simulation). `engraving`: the canvas image
    which receives the tone (SeparationImage): its mirrors (`mirror_h`, `mirror_v`) and its algorithm
    (`algorithm`) are read. `engrave_lmm()`: engraving resolution of this image. `dialogs`: UserDialogs (choice
    of file and folder, questions, messages).

    State of the interface, read at each use:
    - engraved_task(): function which returns the black layer of the canvas image (numpy array, 0 = engraved), to
      be called in a thread, or None without image (SeparationImage.engraved_task);
    - image_busy(): true during a processing (the black layer is not up to date yet);
    - current_preview(): displayed preview (see PREVIEWS);
    - is_visible(): the tab is shown (otherwise the previews wait);
    - current_gcode(): G-Code shown in "Graver" (replaced by the test grid after a question).

    Signals:
    - tone_ready(L image, width_mm, height_mm, base64 PNG): tone to engrave, already encoded (encode_image);
    - source_changed(proportions or None, file name, (width, height) in px or None): image loaded, rotated or
      removed;
    - preview_ready(index, PIL image): preview to show;
    - engrave_dpi_changed(dpi): engraving resolution of the image;
    - busy_changed(bool): a computation is running (loading, tone, preview or export).
    """

    tone_ready = pyqtSignal(object, float, float, object)
    source_changed = pyqtSignal(object, str, object)
    preview_ready = pyqtSignal(int, object)
    engrave_dpi_changed = pyqtSignal(int)
    busy_changed = pyqtSignal(bool)

    def __init__(self, settings, engraving, engrave_lmm, *, dialogs, engraved_task=lambda: None,
                 image_busy=lambda: False, current_preview=lambda: PREVIEW_SIMULATION, is_visible=lambda: True,
                 current_gcode=lambda: "", parent=None):
        super().__init__(parent)
        self.settings = settings
        self.engraving = engraving
        self.dialogs = dialogs
        self._engrave_lmm = engrave_lmm
        self._engraved_task = engraved_task
        self._image_busy = image_busy
        self._current_preview = current_preview
        self._is_visible = is_visible
        self._current_gcode = current_gcode
        self._dirty = False          # aperçu à recalculer quand l'onglet sera affiché
        self.source = None           # image couleur complète (RGB)
        self.source_small = None     # réduite, pour les aperçus
        self.path = ""
        self._version = 0            # change à chaque nouvelle image (invalide le cache)
        self._color_cache = None     # lu et écrit dans le fil des aperçus seulement (un seul à la fois)
        self._stale = set()          # aperçus à recalculer
        self._linking = False        # réglages liés en cours de mise à jour (largeur ↔ hauteur, support)
        self._preferences = None
        self._running = set()        # calculs en cours (busy_changed)

        self._load_worker = BackgroundPreview(self._prepare_load, self._loaded, 0, self)
        self._tone_worker = BackgroundPreview(self._prepare_tone, self._tone_computed, 300, self)
        self._preview_worker = BackgroundPreview(self._prepare_preview, self._preview_computed, 150, self)
        self._export_worker = BackgroundPreview(self._prepare_export, self._exported, 0, self)
        self._load_request = None
        self._export_request = None
        for worker in self.workers():
            worker.busy_changed.connect(lambda busy, worker=worker: self._worker_busy(worker, busy))
        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(SAVE_DELAY_MS)
        self._save_timer.timeout.connect(self.save_settings)
        settings.changed.connect(self._settings_changed)

    def workers(self):
        """The background workers of the controller (load, tone, preview, export).

        Returns:
            The four workers.
        """
        return (self._load_worker, self._tone_worker, self._preview_worker, self._export_worker)

    def busy(self):
        """True while a computation is waiting or running (loading, tone, preview, export).

        Returns:
            True if busy.
        """
        return any(worker.busy() for worker in self.workers())

    def _worker_busy(self, worker, busy):
        before = bool(self._running)
        (self._running.add if busy else self._running.discard)(worker)
        if bool(self._running) != before:
            self.busy_changed.emit(bool(self._running))

    # -- réglages

    def keep_settings(self, preferences):
        """Read again the settings kept in `preferences` (ui_preferences), then save them there shortly after each
        change. Unreadable: default values.

        Args:
            preferences: preferences holding the settings.
        """
        self._preferences = preferences
        raw = preferences.get(SETTINGS_KEY)
        if isinstance(raw, str) and raw:
            try:
                self.settings.load(json.loads(raw))
            except ValueError:
                log.warning("Réglages enregistrés de la Séparation illisibles : ignorés")
        self._save_timer.stop()
        app = QCoreApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.save_settings)     # un changement des dernières 500 ms n'est pas perdu

    def save_settings(self):
        """Save the settings into the preferences right away."""
        self._save_timer.stop()
        if self._preferences is not None:
            self._preferences.set(SETTINGS_KEY, json.dumps(self.settings.to_dict()))

    def reset_settings(self):
        """"Réinitialiser" (reset): all settings go back to their default values (the image remains)."""
        self.settings.update(**SeparationSettings.defaults())
        self._fit_plate()

    def _settings_changed(self, changes):
        if not self._linking:
            self._linking = True
            try:
                self._link(changes)
            finally:
                self._linking = False
        if changes.keys() & TONE_FIELDS:
            self.schedule_push()
        if changes.keys() & PREVIEW_FIELDS:
            self.schedule_previews()
        if self._preferences is not None:
            self._save_timer.start()

    def _link(self, changes):
        """Linked settings: preset of the support (or "Custom"), height ↔ width of the plate."""
        preset = self.settings.preset_changes(changes)
        if preset:
            self.settings.update(**preset)
        if "plate_h" in changes and "plate_w" not in changes:
            self._fit_plate("h")
        elif changes.keys() & {"plate_w", "keep_ratio"}:
            self._fit_plate("w")

    def _ratio(self):
        return None if self.source is None else self.source.width / self.source.height

    def _fit_plate(self, driver="w"):
        """Proportions of the image kept: the height follows the width (driver "w"), or the reverse ("h")."""
        ratio = self._ratio()
        if ratio is None or not self.settings.keep_ratio:
            return
        if driver == "w":
            self.settings.update(plate_h=round(self.settings.plate_w / ratio, 2))
        else:
            self.settings.update(plate_w=round(self.settings.plate_h * ratio, 2))

    def fit_a4(self):
        """Plate brought back to the largest size of same proportions which fits on an A4 sheet."""
        w, h = engine.ramener_a4(self.settings.plate_w, self.settings.plate_h)
        self._linking = True             # les deux côtés d'un coup : pas de recalcul par les proportions
        try:
            self.settings.update(plate_w=w, plate_h=h)
        finally:
            self._linking = False

    # -- image source

    def has_image(self):
        """True if a source image is loaded.

        Returns:
            True when an image is loaded.
        """
        return self.source is not None

    def _set_source(self, image, small=None):
        self.source = image
        self.source_small = small if small is not None else _reduced(image)
        self._version += 1
        self._color_cache = None

    def _emit_source(self):
        self.source_changed.emit(self._ratio(), os.path.basename(self.path), self.source.size)

    def load(self, path):
        """Load the colour image `path`, right away. Raises an exception if the file is unreadable (nothing is then
        changed). The tone is sent by the caller (push_tone).

        Args:
            path: path of the image.
        """
        image = open_color_image(path)
        self._set_source(image)
        self.path = path
        self._emit_source()

    def rotate(self, angle):
        """Rotate the image by `angle` degrees (positive = counterclockwise, as PIL). False if there is no image.

        Args:
            angle: angle in degrees, positive counterclockwise.

        Returns:
            False if there is no image.
        """
        if self.source is None:
            return False
        self._set_source(self.source.rotate(angle, expand=True))
        self._emit_source()
        return True

    def open_image(self):
        """Ask for a colour image and load it (load_path)."""
        path = self.dialogs.open_file(tr("image.open_title"), tr("image.file_filter"))
        if path:
            self.load_path(path)

    def load_path(self, path):
        """Load `path` in a separate thread; once read, the plate takes its proportions and the tone is sent to the
        canvas (message if the file is unreadable).

        Args:
            path: path of the image.
        """
        self._load_request = path
        self._load_worker.run_now()

    def _prepare_load(self):
        path, self._load_request = self._load_request, None
        if not path:
            return None

        def job():
            image = open_color_image(path)
            return path, image, _reduced(image)
        return job

    def _loaded(self, result, error):
        if error is not None:
            self.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=error))
            return
        path, image, small = result
        self._set_source(image, small)
        self.path = path
        self._emit_source()
        self._fit_plate()
        self.push_tone()

    def rotate_image(self, angle):
        """Rotate the image by `angle` degrees (positive = counterclockwise, as PIL), swap the width and height of
        the plate and send the tone again.

        Args:
            angle: angle in degrees, positive counterclockwise.
        """
        if self.rotate(angle):
            self.settings.update(plate_w=self.settings.plate_h, plate_h=self.settings.plate_w)
            self.push_tone()

    def clear(self):
        """Remove the source image. The image already sent to the canvas stays there (it is deleted there)."""
        for worker in self.workers():
            worker.cancel()
        self.source = None
        self.source_small = None
        self.path = ""
        self._version += 1
        self._color_cache = None
        self._stale = set()
        self._dirty = False
        self.source_changed.emit(None, "", None)

    # -- tonalité envoyée au canevas

    def schedule_push(self, *_args):
        """Plate, framing or dot gain changed: tone sent again shortly after.

        Args:
            _args: arguments of the signal, ignored.
        """
        if self.source is not None:
            self._tone_worker.schedule()

    def push_tone(self):
        """Tone (V channel, framed on the plate, gain compensated) computed right away in a thread, then sent:
        tone_ready signal.
        """
        self._tone_worker.run_now()

    def _prepare_tone(self):
        if self.source is None:
            return None
        source, s = self.source, self.settings
        w_mm, h_mm, px_mm, frame, gain = s.plate_w, s.plate_h, self._engrave_lmm(), s.frame_args(), s.gain / 100.0

        def job():
            tone = engine.tonalite_plaque(source, w_mm, h_mm, px_mm, frame, gain)
            return tone, w_mm, h_mm, encode_image(np.asarray(tone))     # le PNG du canevas, fait ici
        return job

    def _tone_computed(self, result, error):
        if error is not None:
            log.error("Tonalité de la Séparation : %s", error)
            return
        if self.source is not None:
            self.tone_ready.emit(*result)

    def engrave_dpi(self):
        """Engraving resolution of the canvas image, in DPI.

        Returns:
            The rounded resolution.
        """
        return round(lmm_to_dpi(self._engrave_lmm()))

    def resolution_changed(self):
        """The engraving resolution of the canvas image changed: it is displayed again, and the tone sent again if
        an image is loaded (its pixel density depends on it).
        """
        self.engrave_dpi_changed.emit(self.engrave_dpi())
        self.schedule_push()

    # -- aperçus

    def engraved_changed(self):
        """The canvas image changed (settings, dithering): resolution displayed again, previews recomputed."""
        self.engrave_dpi_changed.emit(self.engrave_dpi())
        if self.has_image():
            self.refresh_previews()

    def schedule_previews(self, *_args):
        """Colour or simulation setting changed: previews recomputed shortly after.

        Args:
            _args: arguments of the signal, ignored.
        """
        self.refresh_previews()

    def refresh_previews(self, *_args):
        """Invalidate the previews; only the shown preview is recomputed (shortly after), the others will be when
        they are shown.

        Args:
            _args: arguments of the signal, ignored.
        """
        if self.source_small is None:
            return
        self.invalidate_previews()
        self._preview_worker.schedule()

    def render_current(self, *_args):
        """Recompute the shown preview right away if it needs it (preview_ready). Hidden tab: waits until it is
        shown (refresh_if_dirty).

        Args:
            _args: arguments of the signal, ignored.
        """
        self._preview_worker.run_now()

    def refresh_if_dirty(self):
        """The tab has just been shown: preview recomputed if it was invalidated while hidden."""
        if self._dirty:
            self.render_current()

    def invalidate_previews(self):
        """The black layer changed: all previews are to be recomputed."""
        self._stale = set(PREVIEWS)

    def needs_render(self, index):
        """True if the preview `index` is to be recomputed.

        Args:
            index: index in `PREVIEWS`.

        Returns:
            True if it is stale.
        """
        return index in self._stale

    def _snapshot(self):
        """What the computations read in their thread: settings, framing, mirrors of the canvas image, images."""
        return SimpleNamespace(**self.settings.to_dict(), frame=self.settings.frame_args(),
                               mirror_h=self.engraving.mirror_h, mirror_v=self.engraving.mirror_v,
                               algorithm=self.engraving.algorithm, source=self.source,
                               source_small=self.source_small, version=self._version, path=self.path,
                               engrave_dpi=self.engrave_dpi())

    def _prepare_preview(self):
        if self.source_small is None:
            return None
        if not self._is_visible():
            self._dirty = True
            return None
        self._dirty = False
        index = self._current_preview()
        if not self.needs_render(index):
            return None
        task = self._engraved_task() if index != PREVIEW_ORIGINAL else (lambda: None)
        if task is None:
            return None
        state = self._snapshot()
        return lambda: (index, state.version, self.render_preview(index, task(), state))

    def _preview_computed(self, result, error):
        if error is not None:
            log.error("Aperçu de la Séparation : %s", error)
            return
        index, version, image = result
        if version != self._version or image is None:
            return
        self._stale.discard(index)
        self.preview_ready.emit(index, image)

    def render_preview(self, index, engraved, state=None):
        """Image of the preview `index` (see PREVIEWS) from the black layer `engraved` (0 = engraved) and the
        snapshot `state` (_snapshot, taken now if missing), or None if there is nothing to show. Without Qt:
        called in the preview thread.

        Args:
            index: index in `PREVIEWS`.
            engraved: black layer as an array, or None.
            state: snapshot of the settings, None to take it now.

        Returns:
            The PIL image, or None.
        """
        state = state or self._snapshot()
        if state.source_small is None:
            return None
        if index == PREVIEW_ORIGINAL:
            return self._original_with_crop(state)
        if engraved is None:
            return None
        h, w = engraved.shape
        f = min(1.0, PREVIEW_MAX / max(w, h))
        pw, ph = max(1, round(w * f)), max(1, round(h * f))

        if index == PREVIEW_ENGRAVE:  # fichier gravure : tel que reçu par le laser
            image = Image.fromarray(engraved)
            return image if f == 1.0 else image.resize((pw, ph), Image.NEAREST)
        color = self._color_data(pw, ph, state)
        if index == PREVIEW_PRINT:
            image = engine.array_vers_image(color["couleur"])
            return ImageOps.mirror(image) if state.mirror_print else image
        return self._simulation(engraved, color, pw, ph, state)

    @staticmethod
    def _simulation(engraved, color, pw, ph, state):
        """Backlighting: fraction of cleared glass (0 = engraved = light passes), in reading direction."""
        grav = Image.fromarray(engraved).resize((pw, ph), Image.BOX)
        lum = (255.0 - np.asarray(grav, dtype=np.float32)) / 255.0
        if state.mirror_h:
            lum = lum[:, ::-1]
        if state.mirror_v:
            lum = lum[::-1, :]
        lum = np.ascontiguousarray(lum)
        dpi_prev = pw / (state.plate_w / 25.4)
        radius = state.diffusion / 100.0 / 25.4 * dpi_prev
        if radius > 0.3:
            blurred = Image.fromarray((lum * 255 + 0.5).astype(np.uint8)).filter(
                ImageFilter.GaussianBlur(radius))
            lum = np.asarray(blurred, dtype=np.float32) / 255.0
        return engine.simuler_vers_image(lum[..., None], color["lin"], state.intensity / 100.0)

    @staticmethod
    def _original_with_crop(state):
        """Whole source image; outside the engraved area, it is darkened and the area is surrounded by a red frame."""
        prev = state.source_small.copy()
        prev.thumbnail((PREVIEW_MAX, PREVIEW_MAX))
        framing, zoom, ox, oy = state.frame
        if framing != FRAMING_CROP:
            return prev
        box = engine.boite_recadrage(prev.width, prev.height, state.plate_w / state.plate_h, zoom, ox, oy)
        b = tuple(int(round(v)) for v in box)
        if b[2] - b[0] >= prev.width - 1 and b[3] - b[1] >= prev.height - 1:
            return prev  # toute l'image est utilisée
        dark = Image.blend(prev, Image.new("RGB", prev.size, (0, 0, 0)), 0.6)
        dark.paste(prev.crop(b), b[:2])
        ImageDraw.Draw(dark).rectangle([b[0], b[1], b[2] - 1, b[3] - 1], outline=(255, 60, 60), width=2)
        return dark

    def _color_data(self, pw, ph, state):
        """Colour layer of the preview, cached: it depends neither on the dithering nor on the settings of the
        canvas image, only on the image, framing, saturation and lightness.

        Args:
            pw: preview width in pixels.
            ph: preview height in pixels.
            state: snapshot of the settings.

        Returns:
            The cache with the colour layer `couleur` and its linear form `lin`.
        """
        key = (state.version, pw, ph, state.frame, state.saturation, state.lightness)
        cache = self._color_cache
        if cache is None or cache["key"] != key:
            img = engine.cadrer(state.source_small, pw, ph, *state.frame)
            color = engine.calculer_calque_couleur(np.asarray(img), state.saturation / 100.0, state.lightness / 100.0)
            cache = {"key": key, "couleur": color, "lin": engine.vers_lineaire(color)}
            self._color_cache = cache
        return cache

    # -- grille de test de l'engraissement

    def request_gain_test(self, start):
        """Dot gain test grid: `start()` generates it in "Graver". A G-Code is already shown there: ask first
        whether it must be replaced. Return what `start` returns, or False.

        Args:
            start: function that generates the grid.

        Returns:
            What `start` returns, or False.
        """
        if self._current_gcode().strip() and not self.dialogs.confirm(tr("sep.gain_test_title"),
                                                                       tr("sep.gain_test_replace")):
            return False
        return start()

    # -- export

    def export_files(self):
        """Ask for a folder, then (after agreement if files of a previous export are there) export the layers into
        it in a separate thread, with a message at the end. Nothing is done as long as the black layer is not
        ready.
        """
        if self._export_worker.busy():
            return
        task = self._engraved_task()
        if not self.has_image() or task is None:
            self.dialogs.info(tr("sep.tab_title"), tr("sep.no_image_loaded"))
            return
        if self._image_busy():
            self.dialogs.info(tr("sep.tab_title"), tr("sep.not_ready"))
            return
        folder = self.dialogs.open_folder(tr("sep.export_folder"))
        if not folder:
            return
        existing = [os.path.basename(p) for p in export_paths(folder, self.path) if os.path.exists(p)]
        if existing and not self.dialogs.confirm(tr("sep.export_overwrite_title"),
                                                 tr("sep.export_overwrite").format(files="\n".join(existing))):
            return
        self._export_request = (folder, task, self._snapshot())
        self._export_worker.run_now()

    def _prepare_export(self):
        request, self._export_request = self._export_request, None
        if request is None:
            return None
        folder, task, state = request
        return lambda: self.export(folder, task(), state)

    def _exported(self, result, error):
        if error is not None:
            self.dialogs.error(tr("laser.error"), str(error))
            return
        files, pdf_ok = result
        msg = tr("sep.files_created") + "\n" + "\n".join(os.path.basename(p) for p in files)
        if not pdf_ok:
            msg += "\n\n" + tr("sep.pdf_too_large")
        self.dialogs.info(tr("sep.export_complete"), msg)

    def export(self, folder, engraved, state=None):
        """Write into `folder` the black layer (as received by the laser), the colour layer (PNG at print
        resolution) and its PDF at 1:1 scale. Return (files written, PDF written?). Raises an exception on a
        write error. Without Qt: called in the export thread.

        Args:
            folder: export folder.
            engraved: black layer as an array.
            state: snapshot of the settings, None to take it now.

        Returns:
            The pair (files written, True if the PDF was written).
        """
        state = state or self._snapshot()
        f_engrave, f_color, f_pdf = export_paths(folder, state.path)
        w_mm, h_mm = state.plate_w, state.plate_h
        dpi_engrave = state.engrave_dpi
        dpi_print = state.print_dpi

        engrave = Image.fromarray(engraved)
        if state.algorithm != "Niveaux de Gris":
            engrave = engrave.point(lambda x: 255 if x > 127 else 0, mode="1")
        engrave.save(f_engrave, dpi=(dpi_engrave, dpi_engrave))

        # Calque couleur : même taille physique, à la résolution d'impression.
        color = engine.calque_impression(state.source, w_mm, h_mm, dpi_print, state.frame, state.saturation / 100.0,
                                         state.lightness / 100.0, state.mirror_print)
        color.save(f_color, dpi=(dpi_print, dpi_print))
        pdf_ok = engine.generer_pdf_impression(color, dpi_print, f_pdf, w_mm, h_mm)
        return [f_engrave, f_color] + ([f_pdf] if pdf_ok else []), pdf_ok
