"""Séparation couleur / verre : image source, tonalité envoyée au canevas, aperçus (original, gravure,
impression, simulation) et export. Sans fenêtre : la vue s'abonne aux signaux et affiche ; les questions passent
par `dialogs` (UserDialogs).

Principe : l'image couleur est chargée ici ; sa tonalité (canal V, cadrée sur la plaque, engraissement du point
compensé) devient une image du canevas (signal tone_ready, controllers/separation_image.py), dont les réglages
(luminosité, contraste, gamma, tramage, résolution) donnent le calque noir (0 = gravé). Le calque couleur est
calculé ici à la MÊME taille physique ; le DPI de gravure est celui de l'image (lignes/mm × 25,4).

Chargement, tonalité, aperçus et export se calculent chacun dans un fil à part (BackgroundPreview) : l'interface
ne fige pas. Les calculs ne lisent qu'un instantané pris dans le fil de l'interface (_snapshot).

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
    """Image couleur (RGB), orientée d'après l'EXIF ; la transparence est
    aplatie sur du blanc. Lève une exception si le fichier est illisible."""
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
    """Fichiers écrits par l'export de l'image `path` dans `folder` : (gravure PNG, couleur PNG, couleur PDF)."""
    base = os.path.join(folder, os.path.splitext(os.path.basename(path))[0])
    return f"{base}_gravure.png", f"{base}_couleur.png", f"{base}_couleur.pdf"


class SeparationController(QObject):
    """État et logique de l'onglet Séparation.

    `settings` : SeparationSettings (plaque, cadrage, engraissement, couleur, simulation).
    `engraving` : l'image du canevas qui reçoit la tonalité (SeparationImage) : ses miroirs (`mirror_h`,
    `mirror_v`) et son algorithme (`algorithm`) sont lus.
    `engrave_lmm()` : résolution de gravure de cette image.
    `dialogs` : UserDialogs (choix du fichier et du dossier, questions, messages).

    État de l'interface, lu à chaque usage :
    - engraved_task() : fonction qui rend le calque noir de l'image du canevas (tableau numpy, 0 = gravé), à
      appeler dans un fil, ou None sans image (SeparationImage.engraved_task) ;
    - image_busy() : vrai pendant un traitement (le calque noir n'est pas encore à jour) ;
    - current_preview() : aperçu affiché (voir PREVIEWS) ;
    - is_visible() : l'onglet est affiché (sinon les aperçus attendent) ;
    - current_gcode() : G-Code affiché dans « Graver » (remplacé par la grille de test après une question).

    Signaux :
    - tone_ready(image L, largeur_mm, hauteur_mm, PNG base64) : tonalité à graver, déjà encodée (encode_image) ;
    - source_changed(proportions ou None, nom du fichier, (largeur, hauteur) en px ou None) : image chargée,
      pivotée ou retirée ;
    - preview_ready(index, image PIL) : aperçu à afficher ;
    - engrave_dpi_changed(dpi) : résolution de gravure de l'image ;
    - busy_changed(bool) : un calcul tourne (chargement, tonalité, aperçu ou export).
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
        return (self._load_worker, self._tone_worker, self._preview_worker, self._export_worker)

    def busy(self):
        """Vrai tant qu'un calcul attend ou tourne (chargement, tonalité, aperçu, export)."""
        return any(worker.busy() for worker in self.workers())

    def _worker_busy(self, worker, busy):
        before = bool(self._running)
        (self._running.add if busy else self._running.discard)(worker)
        if bool(self._running) != before:
            self.busy_changed.emit(bool(self._running))

    # -- réglages

    def keep_settings(self, preferences):
        """Relit les réglages gardés dans `preferences` (ui_preferences), puis les y enregistre peu après chaque
        changement. Illisibles : valeurs par défaut."""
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
        self._save_timer.stop()
        if self._preferences is not None:
            self._preferences.set(SETTINGS_KEY, json.dumps(self.settings.to_dict()))

    def reset_settings(self):
        """« Réinitialiser » : tous les réglages reviennent à leurs valeurs par défaut (l'image reste)."""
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
        """Réglages liés : préréglage du support (ou « Personnalisé »), hauteur ↔ largeur de la plaque."""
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
        """Proportions de l'image gardées : la hauteur suit la largeur (driver « w »), ou l'inverse (« h »)."""
        ratio = self._ratio()
        if ratio is None or not self.settings.keep_ratio:
            return
        if driver == "w":
            self.settings.update(plate_h=round(self.settings.plate_w / ratio, 2))
        else:
            self.settings.update(plate_w=round(self.settings.plate_h * ratio, 2))

    def fit_a4(self):
        """Plaque ramenée à la plus grande taille de mêmes proportions qui tient sur une feuille A4."""
        w, h = engine.ramener_a4(self.settings.plate_w, self.settings.plate_h)
        self._linking = True             # les deux côtés d'un coup : pas de recalcul par les proportions
        try:
            self.settings.update(plate_w=w, plate_h=h)
        finally:
            self._linking = False

    # -- image source

    def has_image(self):
        return self.source is not None

    def _set_source(self, image, small=None):
        self.source = image
        self.source_small = small if small is not None else _reduced(image)
        self._version += 1
        self._color_cache = None

    def _emit_source(self):
        self.source_changed.emit(self._ratio(), os.path.basename(self.path), self.source.size)

    def load(self, path):
        """Charge l'image couleur `path`, tout de suite. Lève une exception si le fichier est illisible (rien
        n'est alors changé). La tonalité est envoyée par l'appelant (push_tone)."""
        image = open_color_image(path)
        self._set_source(image)
        self.path = path
        self._emit_source()

    def rotate(self, angle):
        """Pivote l'image de `angle` degrés (positif = antihoraire, comme PIL).
        Faux s'il n'y a pas d'image."""
        if self.source is None:
            return False
        self._set_source(self.source.rotate(angle, expand=True))
        self._emit_source()
        return True

    def open_image(self):
        """Demande une image couleur et la charge (load_path)."""
        path = self.dialogs.open_file(tr("image.open_title"), tr("image.file_filter"))
        if path:
            self.load_path(path)

    def load_path(self, path):
        """Charge `path` dans un fil à part ; une fois lue, la plaque prend ses proportions et la tonalité part
        au canevas (message si le fichier est illisible)."""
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
        """Pivote l'image de `angle` degrés (positif = antihoraire, comme PIL), échange la largeur et la
        hauteur de la plaque et renvoie la tonalité."""
        if self.rotate(angle):
            self.settings.update(plate_w=self.settings.plate_h, plate_h=self.settings.plate_w)
            self.push_tone()

    def clear(self):
        """Retire l'image source. L'image déjà envoyée au canevas
        y reste (elle s'y supprime)."""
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
        """Plaque, cadrage ou engraissement changé : tonalité renvoyée peu après."""
        if self.source is not None:
            self._tone_worker.schedule()

    def push_tone(self):
        """Tonalité (canal V, cadrée sur la plaque, engraissement compensé) calculée tout de suite dans un fil,
        puis envoyée : signal tone_ready."""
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
        return round(lmm_to_dpi(self._engrave_lmm()))

    def resolution_changed(self):
        """La résolution de gravure de l'image du canevas a changé : elle est
        réaffichée, et la tonalité renvoyée si une image est chargée (sa
        densité de pixels en dépend)."""
        self.engrave_dpi_changed.emit(self.engrave_dpi())
        self.schedule_push()

    # -- aperçus

    def engraved_changed(self):
        """L'image du canevas a changé (réglages, tramage) : résolution réaffichée, aperçus recalculés."""
        self.engrave_dpi_changed.emit(self.engrave_dpi())
        if self.has_image():
            self.refresh_previews()

    def schedule_previews(self, *_args):
        """Réglage de couleur ou de simulation changé : aperçus recalculés peu après."""
        self.refresh_previews()

    def refresh_previews(self, *_args):
        """Invalide les aperçus ; seul l'aperçu affiché est recalculé (peu après), les autres le seront quand on
        les affichera."""
        if self.source_small is None:
            return
        self.invalidate_previews()
        self._preview_worker.schedule()

    def render_current(self, *_args):
        """Recalcule tout de suite l'aperçu affiché s'il est à refaire (preview_ready). Onglet masqué : attend
        qu'il soit affiché (refresh_if_dirty)."""
        self._preview_worker.run_now()

    def refresh_if_dirty(self):
        """L'onglet vient d'être affiché : aperçu recalculé s'il a été invalidé
        pendant qu'il était masqué."""
        if self._dirty:
            self.render_current()

    def invalidate_previews(self):
        """Le calque noir a changé : tous les aperçus sont à recalculer."""
        self._stale = set(PREVIEWS)

    def needs_render(self, index):
        return index in self._stale

    def _snapshot(self):
        """Ce que lisent les calculs dans leur fil : réglages, cadrage, miroirs de l'image du canevas, images."""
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
        """Image de l'aperçu `index` (voir PREVIEWS) d'après le calque noir `engraved` (0 = gravé) et l'instantané
        `state` (_snapshot, pris maintenant s'il manque), ou None s'il n'y a rien à montrer. Sans Qt : appelée
        dans le fil des aperçus."""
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
        """Rétroéclairage : fraction de verre dégagé (0 = gravé = la lumière
        passe), dans le sens de lecture."""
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
        """Image source entière ; hors de la zone gravée, elle est assombrie
        et la zone est cernée d'un cadre rouge."""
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
        """Calque couleur de l'aperçu, mis en cache : il ne dépend ni du
        tramage ni des réglages de l'image du canevas, seulement de
        l'image, du cadrage, de la saturation et de la clarté."""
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
        """Grille de test de l'engraissement : `start()` la génère dans « Graver ». Un G-Code y est déjà
        affiché : on demande d'abord s'il faut le remplacer. Renvoie ce que rend `start`, ou False."""
        if self._current_gcode().strip() and not self.dialogs.confirm(tr("sep.gain_test_title"),
                                                                       tr("sep.gain_test_replace")):
            return False
        return start()

    # -- export

    def export_files(self):
        """Demande un dossier, puis (après accord si des fichiers d'un export précédent y sont) y exporte les
        calques dans un fil à part, avec un message à la fin. Rien n'est fait tant que le calque noir n'est pas
        prêt."""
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
        """Écrit dans `folder` le calque noir (tel que reçu par le laser), le
        calque couleur (PNG à la résolution d'impression) et son PDF à
        l'échelle 1:1. Renvoie (fichiers écrits, PDF écrit ?). Lève une
        exception en cas d'erreur d'écriture. Sans Qt : appelée dans le fil de l'export."""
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
