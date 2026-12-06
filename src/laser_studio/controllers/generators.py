"""Générateurs de l'éditeur vectoriel : boîte à encoches, puzzle, boules de Noël, porte-clés prénom et gabarit
de placement. Les quatre premiers partagent une fenêtre (EditorForms.generators), le gabarit a la sienne.
Le contrôleur calcule les pièces (vector/) et les ajoute à l'éditeur par VectorEditorController.import_objects
(placement : marge de surbalayage, ou à côté des objets présents).
Garde les derniers réglages de chaque fenêtre.

    generators = GeneratorsController(editor, layout, forms, image_frame=..., busy=busy_cursor)
    actions.generator_requested.connect(generators.open_generators)        # « box », « puzzle »…
"""
from contextlib import nullcontext

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.i18n.errors import coaster_warning_text, garland_warning_text, generator_error_text
from laser_studio.plugin_loader import tool_plugins
from laser_studio.vector import box_generator, puzzle_generator
from laser_studio.vector import jig as jig_geometry
from laser_studio.vector import serial_duplicate as serial_dup
from laser_studio.vector.importers import (
    box_to_objects, decor_to_objects, index_to_objects, jig_to_objects, keychain_to_objects, motif_to_objects,
    ornament_to_objects, puzzle_to_objects, coaster_to_objects, garland_to_objects,
)
from laser_studio.vector.serial_apply import object_bounds

log = get_logger()

# Les générateurs fabriquent leurs pièces à l'origine ; import_objects les place ensuite (marge de
# surbalayage, ou à côté des objets présents).
GENERATOR_OFFSET_MM = 0.0


class GeneratorsController:
    """`editor` : VectorEditorController (calques, machine, messages, sélection, ajout des objets) ;
    `layout` : LayoutController (taille de feuille, imbrication proposée après les boules) ; `forms` :
    EditorForms. État de l'interface lu à chaque usage : `image_frame()` (x, y, largeur, hauteur) en mm de
    l'image à graver, pour caler le puzzle, ou None ; `busy()` : curseur d'attente pendant un calcul long."""

    def __init__(self, editor, layout, forms, image_frame=lambda: None, busy=nullcontext, library=None,
                 place_image=None, job_offset=None, set_job_offset=None):
        self.editor = editor
        self.canvas = editor.canvas
        self.layers = editor.layers
        self.machine = editor.machine
        self.dialogs = editor.dialogs
        self.layout = layout
        self.forms = forms
        self._image_frame = image_frame
        self._place_image = place_image      # porte-clés raster : (chemin, recadrage, l, h) -> cadre de l'image
        self._job_offset = job_offset        # porte-clés : () -> (X, Y) de « Position du job », en mm
        self._set_job_offset = set_job_offset  # (X, Y) -> change « Position du job »
        self._busy = busy
        self.library = library               # LibraryController : page « Bibliothèque » (None : sans)
        # Derniers réglages de chaque fenêtre, repris à sa prochaine ouverture.
        self.box_settings = None
        self.puzzle_settings = None
        self.ornament_settings = None
        self.keychain_settings = None
        self.coaster_settings = None
        self.garland_settings = None
        self.jig_settings = None
        self.last_generator = "box"          # la fenêtre des générateurs rouvre sur le dernier utilisé

    def commands(self):
        """Commandes de l'onglet (VectorEditorTab.command) que ce contrôleur traite."""
        return {"generators": self.open_generators, "jig": self.open_jig_generator,
                **{kind: (lambda kind=kind: self.open_generators(kind))
                   for kind in ("library", *(tool.key for tool in tool_plugins()))}}

    def open_generators(self, kind=None):
        """Fenêtre des générateurs, ouverte sur `kind` (« library », « box », « puzzle », « ornament »,
        « keychain », « coaster », « garland » ; par défaut le dernier utilisé) ; le générateur validé fabrique ses
        pièces (ou le modèle de la bibliothèque) et les ajoute à l'éditeur."""
        if not self.editor.require_layers():
            return
        try:
            target_rect = self._image_frame()
        except Exception:
            log.warning("Puzzle : cadre de l'image illisible, puzzle non calé", exc_info=True)
            target_rect = None
        layers, bed_w, bed_h = self.layers.layers, self.machine.bed_w, self.machine.bed_h
        requests = {
            "box": (layers, bed_w, bed_h, self.box_settings),
            "puzzle": (layers, bed_w, bed_h, self.puzzle_settings, target_rect),
            # Taille de la feuille de matière : à choisir dans la fenêtre (dernière saisie, sinon le plateau).
            "ornament": (layers, self.ornament_settings, self.layout.sheet_default()),
            "keychain": (layers, self.keychain_settings, self._current_job_offset()),
            "coaster": (layers, self.coaster_settings, self._current_job_offset()),
            "garland": (layers, self.garland_settings),
        }
        library = self.library.generator_request() if self.library is not None else None
        if library is not None:
            requests["library"] = library
        elif kind == "library":
            self.dialogs.info(tr("library.title"), tr("library.empty"))
            return
        picked = self.forms.generators(kind or self.last_generator, requests)
        if picked is None:
            return
        kind, choice = picked
        self.last_generator = kind
        if kind == "library":
            self.library.import_choice(choice)
            return
        {"box": self._make_box, "puzzle": self._make_puzzle, "ornament": self._make_ornament,
         "keychain": self._make_keychain, "coaster": self._make_coaster,
         "garland": self._make_garland}[kind](choice)

    def _current_job_offset(self):
        """(X, Y) de « Position du job », ou None quand l'application ne les donne pas (la fenêtre du porte-clés
        n'affiche alors pas le champ)."""
        if self._job_offset is None or self._set_job_offset is None:
            return None
        x, y = self._job_offset()
        return float(x), float(y)

    def open_jig_generator(self):
        """Gabarit de placement : une plaque à découper avec une poche par objet (dimensions de la sélection, plus
        un jeu), pour poser les porte-clés, décapsuleurs, stylos... toujours au même endroit avant de les graver.
        Avec les mêmes colonnes et espacements que « Dupliquer en série », chaque exemplaire tombe dans sa poche."""
        if not self.editor.require_layers():
            return
        objects = self.editor.selected_objects()
        box = serial_dup.union_bounds([object_bounds(o) for o in objects]) if objects else None
        choice = self.forms.jig(self.layers.layers, (box[2] - box[0]) if box else 0.0,
                                (box[3] - box[1]) if box else 0.0, box is not None,
                                self.machine.bed_w, self.machine.bed_h, self.jig_settings)
        if choice is None:
            return
        self.jig_settings = choice.settings
        try:
            jig = jig_geometry.build_jig(choice.params)
        except jig_geometry.JigError as e:
            self.dialogs.warning(tr("jig.title"), generator_error_text("jig", e, generic_key=f"jig.err.{e.code}"))
            return
        mode = choice.position_mode
        if mode == "around" and box:
            origin_x, origin_y = jig_geometry.plate_origin_around(jig, box[0], box[1])
        elif mode == "beside" and box:
            origin_x, origin_y = box[2] + 10.0, box[1]
        else:
            origin_x, origin_y = choice.position_xy
        new_objects = jig_to_objects(jig, choice.cut_layer, origin_x, origin_y, choice.with_base)
        self.editor.add_objects(new_objects, show=False)
        message = tr("jig.done").format(count=jig.count, pw=f"{jig.pocket_w:.1f}", ph=f"{jig.pocket_h:.1f}",
                                        w=f"{jig.plate_w:.1f}", h=f"{jig.plate_h:.1f}")
        total_w = jig.plate_w * (2 if choice.with_base else 1) + (10.0 if choice.with_base else 0.0)
        if (origin_x < 0 or origin_y < 0 or origin_x + total_w > self.machine.bed_w
                or origin_y + jig.plate_h > self.machine.bed_h):
            message += "\n\n" + tr("jig.out_of_bed").format(bed_w=f"{self.machine.bed_w:.0f}",
                                                           bed_h=f"{self.machine.bed_h:.0f}")
        self.dialogs.info(tr("jig.title"), message)

    def _make_box(self, choice):
        """Boîte à encoches : les panneaux (calque de découpe) et le décor texte/SVG (calque de gravure)."""
        self.box_settings = choice.settings
        try:
            result = box_generator.build_box(choice.params)
        except box_generator.BoxError as e:
            self.dialogs.warning(tr("box.title"), generator_error_text("box", e, generic_key="box.err.generic"))
            return
        offset = GENERATOR_OFFSET_MM
        panels = box_to_objects(result, choice.cut_layer, offset, offset)
        by_name = result.face_panels()          # y compris le couvercle d'une charnière (porté par l'arrière)
        decor_objects = []
        bed_h = self.machine.bed_h
        for decor in choice.decors:
            panel = by_name.get(decor.face)
            if panel is None:
                continue                       # face absente (ex. dessus d'une boîte ouverte)
            try:
                decor_objects += decor_to_objects(decor, panel, choice.engrave_layer, bed_h, offset, offset)
            except Exception as e:
                self.dialogs.warning(tr("box.title"), tr("box.decor_error").format(error=e))
        decor_objects += motif_to_objects(result, choice.engrave_layer, offset, offset)
        decor_objects += index_to_objects(result, choice.engrave_layer, offset, offset)
        if not self.editor.import_objects([obj for _, obj in panels] + decor_objects):
            return
        message = tr("box.done").format(count=len(result.panels), decor=len(decor_objects),
                                        w=result.width, h=result.height)
        if result.width > self.machine.bed_w or result.height > self.machine.bed_h:
            message += "\n\n" + tr("box.too_big").format(bed_w=self.machine.bed_w, bed_h=self.machine.bed_h)
        self.dialogs.info(tr("box.title"), message)

    def _make_puzzle(self, choice):
        """Puzzle : les pièces sur le calque de découpe, calées sur l'image s'il y en a une."""
        self.puzzle_settings = choice.settings
        params = choice.params
        try:
            result = puzzle_generator.build_puzzle(params)
        except puzzle_generator.PuzzleError as e:
            self.dialogs.warning(tr("puzzle.title"), generator_error_text("puzzle", e))
            return
        except Exception as e:
            self.dialogs.warning(tr("puzzle.error"), str(e))
            return
        objects = puzzle_to_objects(
            result, choice.cut_layer,
            offset_x_mm=GENERATOR_OFFSET_MM, offset_y_mm=GENERATOR_OFFSET_MM)
        if not objects:
            self.dialogs.warning(tr("puzzle.title"), tr("puzzle.empty"))
            return
        # Position choisie dans la fenêtre du puzzle (par défaut calée sur l'image) : gardée, sauf si
        # l'utilisateur le place à côté des objets présents.
        if not self.editor.import_objects(objects, keep_position=True):
            return
        self.dialogs.notify(tr("puzzle.done").format(
            nx=params.nx, ny=params.ny, w=params.width, h=params.height, count=len(result.pieces)))

    def _make_ornament(self, choice):
        """Boules de Noël : contours soudés (découpe) et prénom gravé ; un prénom par ligne donne une boule par
        prénom, rangées en grille, avec proposition d'imbrication."""
        self.ornament_settings = choice.settings
        sheet_w, sheet_h = choice.sheet
        # L'imbrication reprendra cette taille de feuille.
        self.layout.remember_sheet(sheet_w, sheet_h)
        from laser_studio.vector import ornament_batch, ornament_generator
        from laser_studio.vector.importers import ornament_engrave_to_objects
        from laser_studio.vector.ornament_region import build_ornament_parts
        family, bold, italic = choice.font
        built, failed, single_error = [], [], None
        with self._busy():                     # une série de boules peut prendre un moment
            for name, params in choice.balls:
                try:
                    built.append((name, build_ornament_parts(params, family, bold, italic)))
                except ornament_generator.OrnamentError as e:
                    if len(choice.balls) == 1:
                        single_error = e
                        break
                    failed.append(name)
        if single_error is not None:
            self.dialogs.warning(tr("ornament.title"), generator_error_text("ornament", single_error))
            return
        # Rangement en grille d'après la boîte réelle de chaque boule (découpe + gravure du prénom et du filet).
        boxes = []
        for _name, parts in built:
            box = ornament_batch.contours_bounds(list(parts.cut) + list(parts.name) + list(parts.frame))
            boxes.append(box or (0.0, 0.0, 0.0, 0.0))
        # Colonnes : autant que la largeur du matériau le permet (10 mm de marge de chaque côté).
        widest = max((b[2] - b[0] for b in boxes), default=0.0)
        cols = ornament_batch.columns_for_width(len(boxes), widest, sheet_w - 2 * ornament_batch.SHEET_MARGIN_MM)
        offsets, extent = ornament_batch.grid_offsets(boxes, max_cols=cols)
        objects, ball_count = [], 0
        for (_name, parts), (dx, dy) in zip(built, offsets):
            ox, oy = GENERATOR_OFFSET_MM + dx, GENERATOR_OFFSET_MM + dy
            ball = ornament_to_objects(parts.cut, choice.cut_layer, offset_x_mm=ox, offset_y_mm=oy)
            # Prénom gravé sur la bande : le prénom et le filet vont sur le calque de gravure, au même repère.
            ball += ornament_engrave_to_objects(parts.name, parts.frame, choice.engrave_layer,
                                                offset_x_mm=ox, offset_y_mm=oy)
            if ball:
                objects += ball
                ball_count += 1
        if not objects:
            self.dialogs.warning(tr("ornament.title"), tr("ornament.empty"))
            return
        new_items = self.editor.import_objects(objects)
        if not new_items:
            return
        if ball_count == 1:
            geometry, contours = built[0][1].geometry, built[0][1].cut
            self.dialogs.notify(tr("ornament.done").format(
                w=geometry.width, h=geometry.height, count=len(contours)))
            return
        message = tr("ornament.done_batch").format(n=ball_count, w=extent[0], h=extent[1])
        if failed:
            message += "\n\n" + tr("ornament.batch_failed").format(names=", ".join(failed))
        if (extent[0] + 2 * ornament_batch.SHEET_MARGIN_MM > sheet_w
                or extent[1] + 2 * ornament_batch.SHEET_MARGIN_MM > sheet_h):
            message += "\n\n" + tr("ornament.batch_overflow").format(w=sheet_w, h=sheet_h)
        message += "\n\n" + tr("ornament.batch_nest_ask")
        if self.dialogs.confirm_yes_no(tr("ornament.title"), message):
            # Les boules créées sont sélectionnées : l'imbrication s'ouvre avec « sélection » comme périmètre.
            self.canvas.scene_obj.clearSelection()
            for item in new_items:
                item.setSelected(True)
            self.layout.open_nesting()

    def _make_keychain(self, choice):
        """Porte-clés prénom ou image : la base découpée et la gravure. Avec une planche (`choice.sheet_entries` : les
        modèles ajoutés dans la fenêtre, ou le modèle affiché en plusieurs exemplaires), tous les modèles sont rangés
        ensemble sur la feuille (voir `_sheet_place`)."""
        # Importé ici, comme avant : chargé à la première utilisation.
        from laser_studio.vector import keychain_generator

        self.keychain_settings = choice.settings
        entries = getattr(choice, "sheet_entries", None)
        if entries:
            self._sheet_place(entries, choice)
            return
        try:
            family, bold, italic = choice.font
            result = keychain_generator.build_keychain(choice.params, family, bold, italic)
        except keychain_generator.KeychainError as e:
            self.dialogs.warning(tr("keychain.title"), generator_error_text("keychain", e))
            return
        self._apply_job_offset_and_place(result, choice)

    def _apply_job_offset_and_place(self, result, choice):
        """Le décalage du job (raster et vectoriel d'un bloc) se règle avant la pose : l'image raster et la découpe
        en tiennent compte. Annulé ou refusé plus loin, « Position du job » retrouve sa valeur d'avant."""
        previous = self._current_job_offset()
        wanted = getattr(choice, "job_offset", None)
        shifted = previous is not None and wanted is not None and any(
            abs(a - b) > 1e-9 for a, b in zip(wanted, previous))
        if shifted:
            self._set_job_offset(*wanted)
        placed = self._place_keychain(result, choice)
        if not placed and shifted:
            self._set_job_offset(*previous)
        return placed

    # -- planche de porte-clés ----------------------------------------------------------------------------------

    def _sheet_place(self, entries, choice):
        """Range tous les modèles de la planche sur la feuille (imbrication) et les pose : découpes, gravures
        vectorielles et, s'il y a des images raster, UNE image composite pour « Graver une image »."""
        from laser_studio.vector import keychain_sheet

        sheet_w, sheet_h = self.layout.sheet_default()
        try:
            with self._busy():
                plan = keychain_sheet.build_sheet(entries, sheet_w, sheet_h,
                                                  float(getattr(choice, "gap", keychain_sheet.DEFAULT_GAP_MM)))
                keychain_sheet.save_image(plan)
        except keychain_sheet.SheetError as e:
            self.dialogs.warning(tr("keychain.title"), tr(f"keychain.sheet.err.{e.code}").format(**e.info))
            return
        if not self._apply_job_offset_and_place(plan.result, choice):
            return
        if plan.unplaced:
            self.dialogs.warning(tr("keychain.title"), tr("keychain.sheet.unplaced").format(
                n=len(plan.unplaced), w=sheet_w, h=sheet_h, names=", ".join(sorted(set(plan.unplaced)))))
        if plan.image is not None:
            self.dialogs.notify(tr("keychain.sheet.raster_note"))

    # -- image raster liée à sa pièce ---------------------------------------------------------------------------

    def _raster_algo(self, choice):
        """Algorithme de tramage choisi dans le générateur (porte-clés, dessous de verre, guirlande).
        "" = celui de l'onglet « Graver une image ». Lu sur `choice.raster_algo`, sinon `choice.params.raster_algo`
        ou `choice.settings["raster_algo"]`."""
        algo = getattr(choice, "raster_algo", None)
        if algo is None and getattr(choice, "params", None) is not None:
            algo = getattr(choice.params, "raster_algo", None)
        if algo is None and isinstance(getattr(choice, "settings", None), dict):
            algo = choice.settings.get("raster_algo")
        return (algo or "").strip()

    def _piece_images(self, path, crop_px, box, layer_id, algo="", brightness=0, contrast=0):
        """Fabrique d'images liées aux pièces : renvoie `raster_for(res, offset_x, offset_y)` -> RasterObject ou
        None, qui découpe dans l'image `path` (zone `crop_px`, posée dans le cadre `box` = x, y, largeur, hauteur
        en mm, repère des contours) la part de la pièce `res` : son cadre, blanchi hors de sa découpe. Une seule
        image sert une pièce seule comme chaque pièce d'une planche ou d'un lot. None si l'image est illisible.
        `algo` : tramage propre à chaque RasterObject ("" = celui de l'onglet « Graver une image »).
        `brightness` / `contrast` (−100…+100) : tons appliqués à la source avant découpe par pièce."""
        import math

        import numpy as np
        from PIL import Image

        from laser_studio.controllers.image import open_grayscale_image
        from laser_studio.models.vector_objects import RasterObject
        from laser_studio.vector.keychain_image import piece_mask

        try:
            image, _dpi = open_grayscale_image(path)
        except Exception as e:
            self.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return None
        if brightness or contrast:
            from laser_studio.image.dithering import apply_tone
            image = apply_tone(image, brightness, contrast)
        left, top, right, bottom = crop_px
        if right - left >= 1 and bottom - top >= 1:
            sheet = Image.new("L", (right - left, bottom - top), 255)
            sheet.paste(image, (-left, -top))
            image = sheet
        pixels = np.array(image.convert("L"))
        box_x, box_y, box_w, box_h = box
        height_px, width_px = pixels.shape
        ppm_x, ppm_y = width_px / box_w, height_px / box_h

        def raster_for(res, offset_x, offset_y):
            contours = getattr(res, "base_contours", None)
            if not contours:
                return None
            xs = [p[0] for poly in contours for p in poly]
            ys = [p[1] for poly in contours for p in poly]
            px0 = max(int(math.floor((min(xs) - box_x) * ppm_x)), 0)
            px1 = min(int(math.ceil((max(xs) - box_x) * ppm_x)), width_px)
            py0 = max(int(math.floor((box_y + box_h - max(ys)) * ppm_y)), 0)
            py1 = min(int(math.ceil((box_y + box_h - min(ys)) * ppm_y)), height_px)
            if px1 - px0 < 1 or py1 - py0 < 1:
                return None
            zone = (box_x + px0 / ppm_x, box_y + box_h - py1 / ppm_y, (px1 - px0) / ppm_x, (py1 - py0) / ppm_y)
            gray = pixels[py0:py1, px0:px1].copy()
            mask = piece_mask(contours, zone, (px1 - px0, py1 - py0))
            gray[mask == 0] = 255
            if not (gray < 255).any():
                return None                 # rien à graver sur cette pièce
            raster = RasterObject(width_mm=zone[2], height_mm=zone[3], x_mm=zone[0] + offset_x,
                                  y_mm=zone[1] + offset_y, layer_id=layer_id, algo=algo)
            raster.set_image(gray, mask)
            return raster

        return raster_for

    def _place_keychain(self, result, choice):
        """Pose le porte-clés fabriqué : image raster, objets vectoriels, message final. Faux si rien n'a été posé
        (image refusée, fenêtre de placement annulée)."""
        # Image gravée en raster : « Graver une image » reçoit l'image recadrée, et la découpe est posée pour que
        # l'objet tombe pile dessus (l'image est ancrée dans le repère du job, pas la découpe).
        raster = getattr(result, "engrave", "") == "raster" and bool(getattr(result, "image_box", None))
        raster_for = None
        if raster:
            # Chaque pièce (porte-clés seul, de lot ou de planche) porte son image : elle la suit partout.
            raster_for = self._piece_images(
                result.image_path, result.crop_px, result.image_box, choice.engrave_layer,
                algo=self._raster_algo(choice),
                brightness=getattr(result, "brightness", 0),
                contrast=getattr(result, "contrast", 0))
            if raster_for is None:
                return False
        objects = keychain_to_objects(
            result,
            cut_layer_id=choice.cut_layer,
            engrave_layer_id=choice.engrave_layer,
            offset_x_mm=GENERATOR_OFFSET_MM,
            offset_y_mm=GENERATOR_OFFSET_MM,
            raster_for=raster_for,
        )
        if not objects:
            return False
        if not self.editor.import_objects(objects):
            return False
        if getattr(result, "glue_letters", False):
            done_key = "keychain.done_glue"
        elif getattr(result, "two_layers", False):
            done_key = "keychain.done_two_layers"
        else:
            done_key = "keychain.done"
        self.dialogs.notify(tr(done_key).format(w=result.width, h=result.height))
        return True


    def _make_coaster(self, choice):
        """Dessous de verre : texte, image ou les deux. Avec `choice.sheet_entries`, planche multi-modèles."""
        from laser_studio.vector import coaster_generator

        self.coaster_settings = choice.settings
        entries = getattr(choice, "sheet_entries", None)
        if entries:
            self._coaster_sheet_place(entries, choice)
            return
        try:
            family, bold, italic = choice.font
            result = coaster_generator.build_coaster(choice.params, family, bold, italic)
        except coaster_generator.CoasterError as e:
            self.dialogs.warning(tr("coaster.title"), generator_error_text("coaster", e))
            return
        self._apply_job_offset_and_place_coaster(result, choice)

    def _apply_job_offset_and_place_coaster(self, result, choice):
        previous = self._current_job_offset()
        wanted = getattr(choice, "job_offset", None)
        shifted = previous is not None and wanted is not None and any(
            abs(a - b) > 1e-9 for a, b in zip(wanted, previous))
        if shifted:
            self._set_job_offset(*wanted)
        placed = self._place_coaster(result, choice)
        if not placed and shifted:
            self._set_job_offset(*previous)
        if placed:
            self._show_coaster_warnings(result)
        return placed

    def _show_coaster_warnings(self, result):
        """Avertissements non bloquants du dessous posé (texte qui dépasse, vectorisation échouée...)."""
        from laser_studio.vector.coaster_generator import collect_warnings

        warnings = collect_warnings(result)
        if warnings:
            self.dialogs.warning(tr("coaster.title"), "\n".join(coaster_warning_text(w) for w in warnings))

    def _coaster_sheet_place(self, entries, choice):
        """Planche de dessous de verre : imbrication + pose (raster composite éventuel)."""
        from laser_studio.vector import coaster_sheet

        sheet_w, sheet_h = self.layout.sheet_default()
        try:
            with self._busy():
                plan = coaster_sheet.build_sheet(
                    entries, sheet_w, sheet_h,
                    float(getattr(choice, "gap", coaster_sheet.DEFAULT_GAP_MM)),
                )
                coaster_sheet.save_image(plan)
        except coaster_sheet.SheetError as e:
            self.dialogs.warning(tr("coaster.title"), tr(f"coaster.sheet.err.{e.code}").format(**e.info))
            return
        if not self._apply_job_offset_and_place_coaster(plan.result, choice):
            return
        if plan.unplaced:
            self.dialogs.warning(tr("coaster.title"), tr("coaster.sheet.unplaced").format(
                n=len(plan.unplaced), w=sheet_w, h=sheet_h, names=", ".join(sorted(set(plan.unplaced)))))
        if plan.image is not None:
            self.dialogs.notify(tr("coaster.sheet.raster_note"))

    def _place_coaster(self, result, choice):
        """Pose découpe + gravures ; raster via le même hook que le porte-clés."""
        pieces = getattr(result, "pieces", None) or []
        unplaced = []
        sheet_w = sheet_h = 0.0
        # Lot (un dessous par prénom) : rangé comme une planche, donc écart et plateau respectés, et raster
        # assemblé en une seule image. Une planche déjà rangée (`is_sheet`) ne l'est pas une 2e fois.
        if pieces and not getattr(result, "is_sheet", False):
            from laser_studio.vector.coaster_sheet import SheetEntry, build_sheet, save_image, SheetError
            sheet_w, sheet_h = self.layout.sheet_default()
            # pièces de l'aperçu (grille) → une entrée chacune, remise à l'origine pour l'imbrication
            entries = []
            for i, piece in enumerate(pieces):
                # remettre chaque pièce à l'origine pour le nesting
                def unmove(res):
                    xs = [x for poly in (res.base_contours or []) for x, _ in poly]
                    ys = [y for poly in (res.base_contours or []) for _, y in poly]
                    if not xs:
                        return res
                    mx, my = min(xs), min(ys)
                    def sh(polys):
                        return [[(x - mx, y - my) for x, y in poly] for poly in (polys or [])]
                    from laser_studio.vector.coaster_generator import CoasterResult
                    box = getattr(res, "image_box", None)
                    nbox = None
                    if box:
                        nbox = (box[0] - mx, box[1] - my, box[2], box[3])
                    return CoasterResult(
                        base_contours=sh(res.base_contours),
                        text_contours=sh(res.text_contours),
                        art_contours=sh(getattr(res, "art_contours", None)),
                        width=res.width, height=res.height,
                        image_box=nbox, crop_px=getattr(res, "crop_px", (0, 0, 0, 0)),
                        image_path=getattr(res, "image_path", ""),
                        engrave=getattr(res, "engrave", "none"),
                        warnings=list(getattr(res, "warnings", None) or []),
                    )
                entries.append(SheetEntry(f"#{i+1}", unmove(piece), 1))
            try:
                with self._busy():
                    plan = build_sheet(entries, sheet_w, sheet_h, float(getattr(choice, "gap", 2.0)))
                    save_image(plan)
                result = plan.result
                unplaced = plan.unplaced
            except SheetError as e:
                self.dialogs.warning(tr("coaster.title"), tr(f"coaster.sheet.err.{e.code}").format(**e.info))
                return False

        raster = getattr(result, "engrave", "") == "raster" and bool(
            getattr(result, "image_box", None) and getattr(result, "image_path", ""))
        raster_for = None
        if raster:
            # Image plein format de la pièce (ou de la planche) : logo placé dans image_box, hors découpe blanchi.
            # Chaque pièce en reçoit sa part, liée à elle.
            bx, by, bw, bh = result.image_box
            already_full = (
                abs(bx) < 0.05 and abs(by) < 0.05
                and abs(bw - result.width) < 1.0 and abs(bh - result.height) < 1.0
            )
            try:
                if already_full:
                    img_path, full_box, full_crop = (
                        result.image_path, result.image_box, result.crop_px)
                else:
                    img_path, full_box, full_crop = self._compose_coaster_raster(result)
            except Exception as e:
                self.dialogs.warning(tr("coaster.title"), str(e))
                return False
            # compose_piece_raster a déjà appliqué les tons ; sur l'image source, on les applique ici
            tone_b = getattr(result, "brightness", 0) if already_full else 0
            tone_c = getattr(result, "contrast", 0) if already_full else 0
            raster_for = self._piece_images(
                img_path, full_crop, full_box, choice.engrave_layer,
                algo=self._raster_algo(choice),
                brightness=tone_b, contrast=tone_c)
            if raster_for is None:
                return False
        objects = coaster_to_objects(
            result,
            cut_layer_id=choice.cut_layer,
            engrave_layer_id=choice.engrave_layer,
            offset_x_mm=GENERATOR_OFFSET_MM,
            offset_y_mm=GENERATOR_OFFSET_MM,
            raster_for=raster_for,
        )
        if not objects:
            return False
        if not self.editor.import_objects(objects):
            return False
        self.dialogs.notify(tr("coaster.done"))
        if unplaced:
            self.dialogs.warning(tr("coaster.title"), tr("coaster.sheet.unplaced").format(
                n=len(unplaced), w=sheet_w, h=sheet_h, names=", ".join(sorted(set(unplaced)))))
        return True

    def _compose_coaster_raster(self, result):
        """Délègue à coaster_image.compose_piece_raster (même rendu que l'aperçu)."""
        import tempfile
        from laser_studio.vector.coaster_image import compose_piece_raster
        from laser_studio.vector.coaster_sheet import register_temp

        composed = compose_piece_raster(result)
        if composed is None:
            raise RuntimeError("impossible de composer l'image raster du dessous")
        img, w_mm, h_mm = composed
        with tempfile.NamedTemporaryFile(suffix="_coaster_raster.png", delete=False) as tmp:
            path = tmp.name
        register_temp(path)
        img.save(path)
        W, H = img.size
        return path, (0.0, 0.0, float(w_mm), float(h_mm)), (0, 0, W, H)

    def _garland_rasters(self, result, params):
        """Image de la guirlande en raster : compose UNE image au format de l'ensemble (hors des lettres : blanc) puis
        la découpe par pièce : {indice de la pièce: image} (vector.garland_raster.piece_rasters). Chaque image est
        liée à sa pièce (RasterObject), donc suit ses déplacements, rotations et imbrications. None : impossible."""
        from laser_studio.vector import garland_raster

        try:
            with self._busy():
                composed = garland_raster.compose_raster(
                    result, params.decor_image, params.decor_zoom_pct, params.decor_scope, params.decor_dx_pct,
                    params.decor_dy_pct, params.decor_margin_mm, params.decor_invert,
                    brightness=getattr(params, "decor_brightness", 0),
                    contrast=getattr(params, "decor_contrast", 0))
                if composed is None:
                    return None
                image, w_mm, h_mm = composed
                return garland_raster.piece_rasters(result, image, w_mm, h_mm)
        except garland_raster.gl.GarlandError as e:
            self.dialogs.warning(tr("garland.title"), generator_error_text("garland", e))
            return None

    def _make_garland(self, choice):
        """Guirlande de lettres ou prénom à poser : une pièce par lettre (ou mot), avec ses pieds ou son socle."""
        # Importé ici, comme les autres : chargé à la première utilisation (polices, Qt).
        from laser_studio.vector import garland_generator

        self.garland_settings = choice.settings
        try:
            family, bold, italic = choice.font
            with self._busy():
                result = garland_generator.build_garland(choice.params, family, bold, italic)
        except garland_generator.GarlandError as e:
            self.dialogs.warning(tr("garland.title"), generator_error_text("garland", e))
            return
        raster = bool(choice.params.decor_raster)
        rasters = None
        if raster:
            rasters = self._garland_rasters(result, choice.params)
            if rasters is None:
                return
        objects = garland_to_objects(result, cut_layer_id=choice.cut_layer, engrave_layer_id=choice.engrave_layer,
                                     offset_x_mm=GENERATOR_OFFSET_MM, offset_y_mm=GENERATOR_OFFSET_MM,
                                     rasters=rasters, algo=self._raster_algo(choice))
        if not objects or not self.editor.import_objects(objects):
            return
        if raster:
            self.dialogs.notify(tr("garland.raster_note"))
        done_key = "garland.done_garland" if choice.params.mode == "garland" else "garland.done_stand"
        self.dialogs.notify(tr(done_key).format(n=len(result.pieces), w=result.width, h=result.height))
        if result.warnings:
            self.dialogs.warning(tr("garland.title"), "\n".join(garland_warning_text(w) for w in result.warnings))
