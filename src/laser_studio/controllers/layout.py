"""Mise en page dans l'éditeur vectoriel : imbrication automatique des pièces sur une feuille et duplication
en série de la sélection. Garde les derniers réglages de chaque fenêtre et la taille de feuille choisie.

    layout = LayoutController(editor, forms, busy=busy_cursor)
    canvas.serial_duplicate_requested.connect(layout.open_serial_duplicate)
"""
from contextlib import nullcontext

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import GroupObject, TextObject
from laser_studio.vector import nesting
from laser_studio.vector.circular_apply import circular_copies
from laser_studio.vector import serial_duplicate as serial_dup
from laser_studio.models.layer_modes import MODE_CUT
from laser_studio.vector.nesting_apply import apply_result, build_pieces_with_flags, object_polygons
from laser_studio.vector.serial_apply import object_bounds, plan_serial_duplicate


class LayoutController:
    """`editor` : VectorEditorController (canevas, calques, machine, messages, sélection) ; `forms` :
    EditorForms ; `busy()` : gestionnaire de contexte pendant un calcul long (curseur d'attente) ; `grbl` :
    GrblConfig, dont la duplication en série règle le travail pièce par pièce (None : pas proposé)."""

    def __init__(self, editor, forms, busy=nullcontext, grbl=None):
        self.editor = editor
        self.canvas = editor.canvas
        self.layers = editor.layers
        self.machine = editor.machine
        self.dialogs = editor.dialogs
        self.forms = forms
        self._busy = busy
        self.grbl = grbl
        # Derniers réglages de chaque fenêtre, repris à sa prochaine ouverture.
        self.nesting_settings = None
        self.serial_settings = None
        self.circular_settings = None

    def commands(self):
        """Commandes de l'onglet (VectorEditorTab.command) que ce contrôleur traite."""
        return {"nesting": self.open_nesting, "serial": self.open_serial_duplicate,
                "circular": self.open_circular_array}

    def _cut_test(self):
        """`est_decoupe(objet)` : vrai pour un objet d'un calque de découpe (seuls ses contours font des creux)."""
        cut_ids = {layer.id for layer in self.layers.layers if layer.mode == MODE_CUT}
        return lambda obj: obj.layer_id in cut_ids

    def _kerf_gap(self):
        """Écart (mm) des pièces jointives : le kerf du calque de découpe actif qui le compense, sinon 0."""
        kerfs = [layer.kerf_width for layer in self.layers.layers
                 if layer.enabled and layer.mode == MODE_CUT and layer.kerf]
        return max(kerfs, default=0.0)

    # -- réseau circulaire

    def open_circular_array(self):
        """« Réseau circulaire… » : copie la sélection sur un cercle (vector/circular_array.py). Une seule étape
        d'annulation ; les copies sont sélectionnées avec l'original. Renvoie les copies."""
        objects = self.editor.selected_objects()
        if not objects:
            self.dialogs.info(tr("vector.selection_title"), tr("vector.no_selection"))
            return []
        settings = self.forms.circular_array(self.circular_settings)
        if settings is None:
            return []
        self.circular_settings = settings
        copies = circular_copies(objects, settings["count"], settings["radius_mm"], settings["sweep_deg"],
                                 settings["rotate_copies"])
        if not copies:
            self.dialogs.warning(tr("vector.circular_title"), tr("vector.circular_empty"))
            return []
        self.canvas.push_undo_snapshot()
        for copy in copies:
            self.canvas.add_object(copy)
        self.canvas.scene_obj.clearSelection()
        for item in (self.canvas.item_for(obj) for obj in (*objects, *copies)):   # l'original reste choisi
            if item is not None:
                item.setSelected(True)
        return copies

    # -- taille de feuille

    def sheet_default(self):
        """Taille de feuille proposée : la dernière saisie (boules ou imbrication), sinon le plateau de la machine."""
        prev = self.nesting_settings or {}
        return prev.get("sheet_w", self.machine.bed_w), prev.get("sheet_h", self.machine.bed_h)

    def remember_sheet(self, width, height):
        """Garde la taille de feuille choisie pour les prochaines fenêtres (boules de Noël, imbrication).
        Elle ne dépend pas du matériau choisi : c'est l'utilisateur qui la fixe à chaque fois."""
        self.nesting_settings = {**(self.nesting_settings or {}), "sheet_w": width, "sheet_h": height}

    # -- imbrication

    def open_nesting(self):
        """Placement automatique : range les pièces sélectionnées (ou toutes) sur la feuille pour
        gaspiller le moins de matière possible. Un trou ou un détail gravé reste avec sa pièce."""
        canvas = self.canvas
        enabled_ids = {layer.id for layer in self.layers.layers if layer.enabled}
        candidates = [o for o in canvas.objects if o.layer_id in enabled_ids]
        selected = [item.obj for item in canvas.selected_items_vector() if item.obj in candidates]
        if not candidates:
            self.dialogs.info(tr("nest.title"), tr("nest.no_objects"))
            return
        sheet_w, sheet_h = self.sheet_default()
        init = {**(self.nesting_settings or {}), "sheet_w": sheet_w, "sheet_h": sheet_h,
                "kerf_gap": self._kerf_gap()}
        if self.grbl is not None:
            init["merge_edges"] = self.grbl.merge_edges                    # réglage du projet, pas de la fenêtre
        choice = self.forms.nesting(self.machine.bed_w, self.machine.bed_h, len(selected), len(candidates), init)
        if choice is None:
            return
        self.nesting_settings = choice.settings
        options = choice.options
        if self.grbl is not None:
            self.grbl.update(merge_edges=options["merge_edges"])
        self.remember_sheet(options["sheet_w"], options["sheet_h"])
        objects = selected if choice.scope == "selection" and selected else candidates
        pieces, members, flags = build_pieces_with_flags(objects, self._cut_test())
        with self._busy():
            result = nesting.nest(pieces, options["sheet_w"], options["sheet_h"], spacing=options["spacing"],
                                  margin=options["margin"], angles=options["angles"], cell=options["cell"],
                                  origin=options["origin"], fill_voids=options["fill_voids"], cut_flags=flags,
                                  min_void=options["min_void"], touch=options["touch"],
                                  touch_gap=options["touch_gap"])
        if not result.placements:
            self.dialogs.warning(tr("nest.title"), tr("nest.nothing_placed"))
            return
        canvas.push_undo_snapshot()
        moved = apply_result(members, result)
        self._show_positions(moved)
        items = [item for item in map(canvas.item_for, moved) if item is not None]
        if items:
            canvas.navigation.request_recenter(items)
        message = tr("nest.done").format(
            placed=len(result.placements), sheet_w=options["sheet_w"], sheet_h=options["sheet_h"],
            percent=result.utilization * 100.0, ext_w=result.extent[0], ext_h=result.extent[1])
        if result.unplaced:
            message += "\n\n" + tr("nest.unplaced").format(count=len(result.unplaced))
        self.dialogs.info(tr("nest.title"), message)

    # -- duplication en série

    def open_serial_duplicate(self):
        """Duplication en série : fabrique N exemplaires de la sélection (découpe + gravure + texte), avec un
        texte (prénom) par exemplaire si on le souhaite, rangés en grille ou par imbrication automatique."""
        canvas = self.canvas
        objects = self.editor.selected_objects()
        if not objects:
            self.dialogs.info(tr("serial.title"), tr("serial.no_selection"))
            return
        order = {id(o): i for i, o in enumerate(canvas.objects)}
        objects.sort(key=lambda o: order.get(id(o), 0))
        texts = list(_texts(objects))
        box = serial_dup.union_bounds([object_bounds(o) for o in objects]) or (0.0, 0.0, 0.0, 0.0)
        saved = dict(self.serial_settings or {})
        if self.grbl is not None:
            saved["piece_by_piece"] = self.grbl.piece_by_piece          # réglages du projet, pas de la fenêtre
            saved["merge_edges"] = self.grbl.merge_edges
        saved["kerf_gap"] = self._kerf_gap()
        choice = self.forms.serial(texts, len(objects), box[2] - box[0], box[3] - box[1],
                                   self.machine.bed_w, self.machine.bed_h, saved)
        if choice is None:
            return
        self.serial_settings = choice.settings
        params = choice.params
        if self.grbl is not None:
            self.grbl.update(piece_by_piece=params["piece_by_piece"], merge_edges=params["merge_edges"])
        try:
            with self._busy():
                result = self._run_serial_duplicate(objects, params)
        except Exception as e:
            self.dialogs.warning(tr("serial.title"), tr("serial.error").format(error=e))
            return
        message = tr("serial.done").format(count=result.n_copies, w=f"{result.extent[0]:.0f}",
                                           h=f"{result.extent[1]:.0f}")
        if result.unplaced:
            message += "\n\n" + tr("serial.unplaced").format(count=result.unplaced)
        if result.overflow:
            names = params["names"]
            labels = [names[i] if i < len(names) else str(i + 1) for i in result.overflow]
            shown = ", ".join(labels[:8]) + (", …" if len(labels) > 8 else "")
            message += "\n\n" + tr("serial.overflow").format(names=shown)
        self.dialogs.info(tr("serial.title"), message)

    def _run_serial_duplicate(self, objects, params):
        """Place les exemplaires (vector/serial_apply.py) et les ajoute au canevas, en une action annulable ;
        tout est annulé si le calcul échoue (l'exception est relancée)."""
        canvas = self.canvas
        canvas.push_undo_snapshot()
        try:
            obstacles = None
            if params["layout"] == "nest" and params.get("avoid_existing", True):
                obstacles = self._existing_polygons(objects)
            result = plan_serial_duplicate(objects, params, obstacles, is_cut=self._cut_test())
            for copy in result.copies[1:]:
                for obj in copy:
                    canvas.add_object(obj)
            self._show_positions(result.copies[0])                       # texte et position modifiés en place
        except Exception:
            canvas.document.undo()
            raise
        canvas.select_objects([obj for copy in result.copies for obj in copy])
        canvas.navigation.request_recenter(canvas.selected_items_vector())
        return result

    def _existing_polygons(self, template):
        """Contours des objets déjà sur le canevas (calques actifs) hors du motif dupliqué : obstacles pour
        l'imbrication (par exemple un lot dupliqué juste avant)."""
        enabled = {layer.id for layer in self.layers.layers if layer.enabled}
        skip = {id(o) for o in template}
        return [poly for obj in self.canvas.objects if id(obj) not in skip and obj.layer_id in enabled
                for poly in object_polygons(obj)]

    def _show_positions(self, objects):
        """Placement écrit directement dans les objets : le document prévient les vues."""
        self.canvas.document.notify_changed(objects)


def _texts(objects, path=()):
    """(texte, place) de chaque texte de `objects`, y compris dans les groupes (un modèle de la bibliothèque
    arrive en groupes « Cut » et « Engrave ») : place = indice, ou chemin d'indices dans les groupes."""
    for i, obj in enumerate(objects):
        here = path + (i,)
        if isinstance(obj, TextObject):
            yield obj.text, here if path else i
        elif isinstance(obj, GroupObject) and not obj.is_boolean():
            yield from _texts(obj.children, here)
