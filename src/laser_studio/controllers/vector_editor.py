"""Éditeur vectoriel, côté logique : insérer et modifier des objets, placer un dessin importé, transformer la
sélection (pivoter, aligner, répartir, déplacer, redimensionner, calque), dupliquer, copier, coller, supprimer.

Il compose des actions spécialisées, qui le reçoivent comme contexte (document, canevas, calques, boîtes de
dialogue, signaux) :
- importer (vector_import.py) : SVG, DXF, export de Stencil Studio ;
- exporter (vector_export.py) : le dessin en SVG ou en DXF ;
- grouping (grouping_actions.py) : grouper, combiner, dégrouper, éclater ;
- text_follow (text_follow_actions.py) : texte sur contour, texte de médaille ;
- object_list (object_list_actions.py) : liste des objets (ordre, nom, œil, ignorer, supprimer dans un groupe) ;
- images (image_object_actions.py) : réglages et boutons d'une image du canevas.
Les générateurs sont dans controllers/generators.py, l'imbrication et la série dans controllers/layout.py.

Il modifie le document (VectorDocument) et s'appuie sur le canevas pour la sélection et le cadrage. Il ne
construit aucune fenêtre : les boîtes de saisie passent par EditorForms (ui/vector_editor/forms.py), les
questions par UserDialogs ; il prévient la fenêtre par signaux.

    editor = VectorEditorController(document, canvas, layers, machine, UserDialogs(window), EditorForms(window))
    editor.show_editor.connect(lambda: tabs.setCurrentWidget(vector_tab))
    with editor.changing(objects):          # une étape d'annulation, vues et panneau prévenus
        ...
"""
import time
from contextlib import contextmanager

from PyQt6.QtCore import QBuffer, QByteArray, QIODevice, QMimeData, QObject, pyqtSignal
from PyQt6.QtGui import QGuiApplication, QImage

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.controllers.grouping_actions import GroupingActions
from laser_studio.controllers.selection_actions import SIMILAR, SelectionActions
from laser_studio.controllers.image_object_actions import ImageObjectActions
from laser_studio.controllers.object_list_actions import ObjectListActions
from laser_studio.controllers.path_actions import OUTLINE_STEP_MM, PathActions
from laser_studio.controllers.shape_actions import ShapeActions
from laser_studio.controllers.sketch_actions import SketchActions
from laser_studio.controllers.transform_actions import TransformActions
from laser_studio.controllers.text_follow_actions import TextFollowActions
from laser_studio.controllers.vector_export import VectorExporter
from laser_studio.controllers.vector_import import VectorImporter
from laser_studio.models.vector_document import PASTE_OFFSET_MM

from laser_studio.models.vector_objects import (
    IGNORED_LAYER_ID, GroupObject, RasterObject, ShapeObject, SketchObject, SvgPathObject, TextObject)
from laser_studio.vector import arrange, bezier_nodes, bezier_path, boolean_ops, group_transform, path_ops, placement
from laser_studio.vector.nudge import NUDGE_UNDO_WINDOW_S, nudge_step
from laser_studio.vector.serial_apply import object_bounds
from laser_studio.vector.serial_duplicate import union_bounds

log = get_logger()
# Pas de rotation de [ et ] (degrés).
ROTATE_STEP_DEG = 15.0
# Marque posée dans le presse-papiers du système par Ctrl+C dans l'éditeur.
CLIPBOARD_MARK = "application/x-laser-studio-objects"


class VectorEditorController(QObject):
    """Logique de l'éditeur vectoriel.

    `document` : VectorDocument. `canvas` : VectorCanvasView (sélection,
    cadrage, aperçu des boîtes de saisie). `layers` : LayersModel.
    `machine` : MachineConfig (taille du plateau). `dialogs` : UserDialogs.
    `forms` : EditorForms (boîtes de saisie du texte, des formes, de la
    médaille).

    État de l'interface, lu à chaque usage :
    - overscan_margin(largeur_mm) : marge à gauche (mm) laissée au
      surbalayage devant un dessin importé de cette largeur (0 s'il est
      désactivé).

    Signaux :
    - show_editor() : afficher l'onglet de l'éditeur (après un import, un
      générateur) ;
    - properties_changed(objet ou None) : la sélection a changé de forme,
      de place ou de calque (panneau des propriétés à remettre à jour) ;
    - status(texte) : message pour la barre d'état ;
    - draw_tool_changed(outil ou None) : outil de la souris actif (boutons
      de l'onglet à cocher).
    """

    show_editor = pyqtSignal()
    properties_changed = pyqtSignal(object)
    status = pyqtSignal(str)
    draw_tool_changed = pyqtSignal(object)

    def __init__(self, document, canvas, layers, machine, dialogs, parent=None, *, forms=None,
                 overscan_margin=lambda width_mm: 0.0):
        super().__init__(parent)
        self.document = document
        self.canvas = canvas
        self.layers = layers
        self.machine = machine
        self.dialogs = dialogs
        self.forms = forms
        self._overscan_margin = overscan_margin
        self._last_nudge_time = -1e9          # flèches : pressions rapprochées = une seule étape d'annulation
        self._last_text_edit = (None, None, -1e9)   # (texte, réglages, heure) de la dernière saisie (set_text_…)
        self.importer = VectorImporter(self)
        self.exporter = VectorExporter(self)
        self.grouping = GroupingActions(self)
        self.selection = SelectionActions(self)
        self.paths = PathActions(self)
        self.transforms = TransformActions(self)
        self.shapes = ShapeActions(self)
        self.sketches = SketchActions(self)
        self.align_reference = "selection"
        self._distribute_gap = 5.0
        self.text_follow = TextFollowActions(self)
        self.object_list = ObjectListActions(self)
        self.images = ImageObjectActions(self)

    @contextmanager
    def changing(self, objects, show=True):
        """Modification de `objects` dans le bloc : une étape d'annulation prise avant ; après, les vues sont
        prévenues (notify_changed) et, avec `show`, le panneau des propriétés montre le premier objet."""
        self.canvas.push_undo_snapshot()
        yield objects
        self.document.notify_changed(objects)
        if show and objects:
            self.properties_changed.emit(objects[0])

    # -- outils

    def commands(self):
        """Action des commandes de l'onglet (VectorEditorTab.command) propres à l'éditeur ; les générateurs,
        la mise en page et la bibliothèque ont les leurs."""
        canvas = self.canvas
        commands = {
            "import": self.importer.open_dialog, "edit": self.edit_selected, "rotate": self.rotate_selected,
            "duplicate": self.duplicate_selected, "delete": self.delete_selected, "delete_all": self.delete_all,
            "explode": self.grouping.explode_selection, "offset": self.paths.offset_selection,
            "cut_around": self.paths.cut_around_selection,
            "nodes": canvas.nodes.enter,
            "copy": self.copy_selected, "cut": self.cut_selected, "paste": self.paste_clipboard,
            "group": self.grouping.group_selection,
            "ungroup": self.grouping.ungroup_selection, "resize": self.resize_group,
            "close_path": self.close_selected_path,
            "text_follow": self.text_follow.follow_selection, "medal": self.text_follow.medal,
            "text_resync": self.text_follow.resync_selected,
            "undo": canvas.document.undo, "redo": canvas.document.redo, "zoom_in": canvas.navigation.zoom_in,
            "zoom_out": canvas.navigation.zoom_out,
            # Le cadre de la sélection garde sa taille à l'écran : il suit le nouveau zoom.
            "zoom_plate": lambda: (canvas.navigation.show_plate(), canvas.frame.sync()),
            "zoom_fit": lambda: (canvas.navigation.show_all(canvas.items.all()), canvas.frame.sync()),
            "to_path": self.paths.to_path_selection,
            "outline_grow": lambda: self.paths.outline_step(OUTLINE_STEP_MM),
            "outline_shrink": lambda: self.paths.outline_step(-OUTLINE_STEP_MM),
            "text": lambda: self.choose_draw_tool("text"),             # T : taper sur le canevas
            "distribute_h": lambda: self.distribute("h"), "distribute_v": lambda: self.distribute("v"),
            "distribute_gap_h": lambda: self.distribute_with_gap("h"),
            "distribute_gap_v": lambda: self.distribute_with_gap("v"),
            "align_ref_selection": lambda: self.set_align_reference("selection"),
            "align_ref_first": lambda: self.set_align_reference("first"),
            "align_ref_bed": lambda: self.set_align_reference("bed"),
            "mirror_h": lambda: self.mirror_selected("h"), "mirror_v": lambda: self.mirror_selected("v"),
            "rotate_step_ccw": lambda: self.rotate_selection(ROTATE_STEP_DEG),
            "rotate_step_cw": lambda: self.rotate_selection(-ROTATE_STEP_DEG),
            "lock": lambda: self.set_selection_locked(True), "unlock_all": self.unlock_all,
            "construction": self.toggle_construction,
            "divide": self.grouping.divide_selection, "flatten": self.grouping.flatten_selection,
            "weld": self.grouping.weld_selection, "punch": self.grouping.punch_selection,
            "cut_with_line": self.grouping.cut_with_line_selection, "close_group": self.grouping.close_group,
            "simplify": self.paths.simplify_selection, "smooth": self.paths.smooth_selection,
            "reverse": self.paths.reverse_selection, "close_gaps": self.paths.close_gaps_selection,
            "stroke_outline": self.paths.stroke_outline_selection,
            "stencil_bridges": self.paths.stencil_bridges_selection,
            "concentric": self.shapes.concentric_selection, "notches": self.shapes.notch_selection,
            "transform": self.transforms.transform_dialog, "scale_by_measure": self.transforms.scale_by_measure,
            "node_start": lambda: self.on_node(canvas.nodes.set_start, None),
            "segment_delete": canvas.nodes.delete_selected_segments,
            "segment_dissolve": canvas.nodes.dissolve_selected_segments, "segment_split": canvas.nodes.start_split,
            "node_cut": canvas.nodes.delete_chosen, "node_dissolve": canvas.nodes.dissolve_chosen,
            "node_link": canvas.nodes.link_ends, "node_separate": canvas.nodes.separate,
            "nodes_exit": canvas.nodes.exit,
        }
        for where in ("center", "first", "last"):
            commands[f"node_merge_{where}"] = lambda where=where: canvas.nodes.merge(where)
        selection = self.selection
        commands.update({
            "paste_in_place": lambda: self.paste_clipboard(in_place=True),
            "select_invert": selection.select_invert, "select_open": selection.select_open,
            "select_next": lambda: selection.cycle(1), "select_previous": lambda: selection.cycle(-1),
            "raise": lambda: selection.restack(1), "lower": lambda: selection.restack(-1),
            "raise_top": lambda: selection.restack(1, to_end=True),
            "lower_bottom": lambda: selection.restack(-1, to_end=True),
            "align_center": lambda: (self.align("center_h"), self.align("middle_v")),
        })
        for criterion in SIMILAR:
            commands[f"select_same_{criterion}"] = lambda criterion=criterion: selection.select_similar(criterion)
        for operation in boolean_ops.BOOLEAN_OPERATIONS:               # boutons et Alt++, Alt+-… : un seul tracé
            commands[operation] = lambda operation=operation: self.grouping.fuse_selection(operation)
            # Maj + bouton : groupe combiné, modifiable (objets d'origine gardés)
            commands[f"{operation}_group"] = lambda operation=operation: self.grouping.group_selection(operation)
        for edge in ("left", "center_h", "right", "top", "middle_v", "bottom"):
            commands[f"align_{edge}"] = lambda edge=edge: self.align(edge)
        for kind in ("cusp", "smooth", "symmetric", "auto"):
            commands[f"node_{kind}"] = lambda kind=kind: self.on_node(canvas.nodes.set_node_kind, kind)
        commands["segment_line"] = lambda: self.on_node(canvas.nodes.set_segments, False)
        commands["segment_curve"] = lambda: self.on_node(canvas.nodes.set_segments, True)
        commands.update(self.images.commands())
        commands.update(self.sketches.commands())
        return commands

    def on_node(self, action, value):
        """Bouton de la barre des nœuds : agit sur le nœud choisi, ou dit d'en choisir un."""
        if not action(value):
            self.status.emit(tr("vector.nodes_pick_node"))

    def choose_draw_tool(self, tool):
        """Outil de dessin à la souris sur le canevas.

        tool: None/'select', 'rect', 'circle', 'ellipse', 'polyline', 'bezier', 'measure'. Rectangle : 3 points.
        Cercle (du centre vers le rayon) et ellipse (d'un coin du cadre à l'autre) : un seul clic-glisser. Échap
        ou clic droit annule l'outil. Sans calque, l'outil n'est pas activé (message)."""
        if tool == "nodes":
            self.canvas.sketch.exit()
            self.choose_nodes_tool()
            return
        self.canvas.nodes.waiting = False
        if self.canvas.nodes.active:
            self.canvas.nodes.exit()
        if self.canvas.sketch.active and not self.canvas.sketch.accepts(tool):
            self.canvas.sketch.exit()                   # outil qui ne dessine pas en croquis : on en sort
        resolved = None if tool in (None, "select") else tool
        if resolved and not self.require_layers():
            resolved = None
        layer = self.layers.default_svg_layer() if self.layers.layers else None
        self.canvas.set_draw_tool(resolved, layer_id=layer.id if layer else None)
        self.draw_tool_changed.emit(resolved)

    def close_selected_path(self):
        """Clic droit > « Fermer la forme » : le dernier point de chaque tracé ouvert de l'objet sélectionné est
        relié au premier (une étape d'annulation)."""
        selected = self.selected_objects()
        if len(selected) != 1 or not isinstance(selected[0], SvgPathObject):
            return
        obj = selected[0]
        subpaths = bezier_path.path_to_subpaths(obj._local_path_data)
        if not any(bezier_nodes.can_close(sub) for sub in subpaths):
            return
        self.canvas.push_undo_snapshot()
        bezier_nodes.close_subpaths(subpaths)
        obj._local_path_data = bezier_path.subpaths_to_path(subpaths)
        self.canvas.document.notify_changed([obj])

    def choose_nodes_tool(self):
        """Bouton « Nœuds » (comme dans Inkscape) : le tracé ou la forme sélectionnée passe en édition de ses nœuds ;
        sinon l'outil attend qu'on choisisse un tracé, ou qu'on clique un objet d'un groupe, édité sur place. Une
        forme cliquée ou un texte n'est pas converti (le menu « Éditer les nœuds » le fait, à la demande)."""
        self.canvas.set_draw_tool(None)
        selected = self.canvas.selected_items_vector()
        self.canvas.nodes.waiting = False            # la conversion change la sélection : pas d'attente à ce moment-là
        if len(selected) == 1 and path_ops.opens_directly(selected[0].obj) and self.canvas.nodes.enter(selected[0]):
            self.status.emit(tr("vector.nodes_hint"))
            return
        self.canvas.nodes.waiting = True
        self.draw_tool_changed.emit("nodes")
        self.status.emit(tr("vector.nodes_pick"))

    def on_selection_for_nodes(self, obj):
        """Sélection changée : l'outil « Nœuds » en attente prend le tracé choisi."""
        if self.canvas.nodes.waiting and not self.canvas.nodes.active and isinstance(obj, SvgPathObject):
            self.edit_object(obj)

    def on_nodes_mode_changed(self, active):
        """Le bouton « Nœuds » suit l'édition des nœuds, quelle que soit la façon d'y entrer ou d'en sortir."""
        self.canvas.nodes.waiting = active
        self.draw_tool_changed.emit("nodes" if active else None)
        if not active:
            self.grouping.finish_direct_edit()

    def require_layers(self):
        """Vrai s'il existe au moins un calque ; sinon, le dit."""
        if self.layers.layers:
            return True
        self.dialogs.warning(tr("vector.no_layer_title"), tr("vector.no_layer_body"))
        return False

    def selected_objects(self):
        return [item.obj for item in self.canvas.selected_items_vector()]

    def add_objects(self, objects, show=True, snapshot=True, select=False):
        """Ajoute `objects` (une étape d'annulation, sauf `snapshot` faux : déjà prise), les sélectionne seuls
        si `select`, affiche l'éditeur si `show` et cadre la vue dessus. Renvoie leurs éléments graphiques."""
        if snapshot:
            self.canvas.push_undo_snapshot()
        items = [self.canvas.add_object(obj) for obj in objects]
        if select:
            self.canvas.scene_obj.clearSelection()
            for item in items:
                item.setSelected(True)
        if show:
            self.show_editor.emit()
        self.canvas.navigation.request_recenter(items)
        return items

    def import_objects(self, objects, show=True, keep_position=False):
        """Ajoute un dessin importé (fichier, bibliothèque, générateur, Stencil Studio, vectorisation) en le
        plaçant (vector/placement.py) : coin bas-gauche à la marge du surbalayage ; si l'éditeur contient
        déjà des objets, l'utilisateur choisit d'ajouter sans y toucher, de les remplacer, ou de placer le
        dessin à leur droite ou au-dessus. `keep_position` : le dessin a déjà sa place (puzzle calé sur
        l'image) ; « ajouter » et « remplacer » ne le déplacent pas. Une seule étape d'annulation. Renvoie
        les éléments ajoutés (liste vide si l'utilisateur annule)."""
        new_bounds = union_bounds([object_bounds(o) for o in objects])
        if new_bounds is None:
            return self.add_objects(objects, show)
        existing = self.canvas.objects
        mode = placement.ADD
        if existing:
            mode = self.dialogs.choose(tr("vector.place_title"), tr("vector.place_question").format(
                count=len(existing)), [(key, tr(f"vector.place_{key}")) for key in placement.MODES])
            if mode is None:
                return []
        existing_bounds = union_bounds([object_bounds(o) for o in existing]) if existing else None
        if keep_position and (existing_bounds is None or mode in (placement.ADD, placement.REPLACE)):
            dx = dy = 0.0
        else:
            margin_x = self._overscan_margin(new_bounds[2] - new_bounds[0])
            dx, dy = placement.placement_offset(new_bounds, existing_bounds, mode, margin_x=margin_x)
        for obj in objects:
            obj.x_mm += dx
            obj.y_mm += dy
        self.canvas.push_undo_snapshot()
        if mode == placement.REPLACE:
            self.canvas.nodes.exit()
            self.canvas.document.load([])
            self.properties_changed.emit(None)
        return self.add_objects(objects, show, snapshot=False)

    # -- insérer, modifier

    def insert_text(self, x_mm=None, y_mm=None):
        """Insère un texte. Si x_mm/y_mm sont donnés (clic droit sur le canevas),
        la boîte de dialogue est pré-remplie avec cette position."""
        if not self.require_layers():
            return
        # Aperçu en direct : le texte est posé sur le canevas avant d'ouvrir la boîte, et retiré si on annule.
        engrave = self.layers.engrave_layer()
        layer = engrave if engrave is not None else self.layers.layers[0]
        obj = TextObject(text=tr("vector.dlg.text_default"), layer_id=layer.id,
                         x_mm=10.0 if x_mm is None else x_mm, y_mm=10.0 if y_mm is None else y_mm)
        canvas = self.canvas
        canvas.push_undo_snapshot()
        item = canvas.add_object(obj)
        if self.forms.text(self.layers, obj, on_preview=lambda: (item.refresh(), canvas.follow_handle.sync()),
                           is_new=True):
            item.refresh()
            canvas.select_objects([obj])
        else:
            # Annulé : l'objet de l'aperçu et l'étape d'annulation prise juste avant disparaissent.
            self.document.remove(obj)
            self.document.drop_last_snapshot()
            canvas.follow_handle.sync()

    def add_typed_text(self, text, x_mm, y_mm):
        """Outil Texte : le texte tapé sur le canevas devient un objet texte, sur le calque de gravure, coin
        bas-gauche au point cliqué ; une étape d'annulation. Ses réglages : double-clic (fenêtre Texte)."""
        engrave = self.layers.engrave_layer()
        layer = engrave if engrave is not None else self.layers.layers[0]
        obj = TextObject(text=text, layer_id=layer.id, x_mm=x_mm, y_mm=y_mm)
        self.canvas.push_undo_snapshot()
        self.canvas.add_object(obj)
        self.canvas.select_objects([obj])
        self.status.emit(tr("vector.text_typed_hint"))
        return obj

    def edit_selected(self):
        item, obj = self.canvas.items.selected_object()
        if obj is None:
            self.dialogs.info(tr("vector.selection_title"), tr("vector.no_selection"))
            return
        self.edit_dialog(item, obj)

    def edit_object(self, obj):
        """Double-clic sur un objet du canevas : un tracé passe en édition des nœuds (Entrée ou Échap pour en
        sortir ; ses propriétés restent dans « Modifier ») ; un texte ouvre sa boîte."""
        item = self.canvas.item_for(obj)
        if isinstance(obj, SketchObject):
            self.canvas.sketch.enter(obj)               # croquis : contraintes et cotes (Échap ou Entrée pour sortir)
            return
        if isinstance(obj, SvgPathObject):
            nodes = self.canvas.nodes
            # Déjà en édition de ce tracé : le double-clic sur un sommet ne la relance pas.
            if not (nodes.active and nodes.target_item is item) and nodes.enter(item):
                self.status.emit(tr("vector.nodes_hint"))
            return
        self.edit_dialog(item, obj)

    def edit_dialog(self, item, obj):
        """Boîte de modification de l'objet : texte ou tracé importé ; une forme se règle dans les propriétés."""
        canvas = self.canvas
        if isinstance(obj, TextObject):
            # La boîte remet le texte dans son état d'origine avant d'appliquer : l'annulation est prise entre les deux.
            if self.forms.text(self.layers, obj, on_preview=lambda: (item.refresh(), canvas.follow_handle.sync()),
                               before_apply=canvas.push_undo_snapshot):
                item.refresh()
                self.properties_changed.emit(obj)
            canvas.follow_handle.sync()
        elif isinstance(obj, GroupObject):
            # Un groupe n'a pas de boîte : il s'ouvre, ses objets se modifient un par un (Échap le referme).
            self.grouping.enter_group(obj)
        elif isinstance(obj, RasterObject):
            # Une image liée n'a pas de boîte : elle se place avec sa pièce.
            self.status.emit(tr("objects.raster_edit_hint"))
        elif isinstance(obj, SvgPathObject):
            if self.forms.svg_properties(self.layers, obj, tr("vector.svg_properties"),
                                         before_apply=canvas.push_undo_snapshot):
                item.refresh()
                self.properties_changed.emit(obj)
        else:
            self.status.emit(tr("objects.shape_edit_hint"))

    # -- sélection

    def rotate_selected(self):
        """Pivote chaque objet sélectionné de 90° sur lui-même (bouton, clic droit). Annulable."""
        objects = self.selected_objects()
        if not objects:
            self.dialogs.info(tr("vector.selection_title"), tr("vector.no_selection"))
            return
        with self.changing(objects):
            group_transform.rotate_quarter(objects)

    def transformable(self):
        """Objets sélectionnés que le clavier et le menu transforment : pas les verrouillés."""
        return [obj for obj in self.selected_objects() if not obj.is_locked()]

    def rotate_selection(self, angle_deg):
        """[ et ] : la sélection tourne d'un pas, d'un bloc, autour de son centre. Annulable."""
        objects = self.transformable()
        if objects:
            with self.changing(objects):
                group_transform.rotate_group(objects, angle_deg, group_transform.group_center(objects))

    def mirror_selected(self, axis):
        """Miroir de la sélection d'un bloc autour de son centre (Maj+H : gauche-droite, Maj+V : haut-bas).
        Annulable."""
        objects = self.transformable()
        if objects:
            with self.changing(objects):
                group_transform.mirror_group(objects, axis, group_transform.group_center(objects))

    def toggle_construction(self):
        """X : la sélection devient des lignes de construction (pointillées, jamais gravées), ou le redevient
        normale si elle l'était toute. Annulable."""
        objects = self.selected_objects()
        if objects:
            on = not all(obj.is_construction() for obj in objects)
            with self.changing(objects):
                for obj in objects:
                    obj.construction = on

    def set_selection_locked(self, locked):
        """Clic droit > Verrouiller : les objets choisis ne se cliquent ni ne se transforment plus sur le canevas
        (ils se choisissent dans la liste). Annulable."""
        objects = self.selected_objects()
        if objects:
            self.object_list.set_locked_objects(objects, locked)

    def unlock_all(self):
        """Clic droit > Tout déverrouiller."""
        locked = [obj for obj in self.document.objects if obj.is_locked()]
        if locked:
            self.object_list.set_locked_objects(locked, False)

    def duplicate_selected(self):
        """Copie décalée de chaque objet sélectionné (Ctrl+D). Annulable. Renvoie les copies."""
        objects = self.selected_objects()
        if not objects:
            return []
        self.canvas.push_undo_snapshot()
        return self.document.duplicate(objects)

    def delete_selected(self):
        """Supprime les objets sélectionnés (Suppr). Annulable."""
        objects = self.selected_objects()
        if objects:
            self.canvas.push_undo_snapshot()
        self.document.remove_all(objects)
        self.canvas.nodes.exit()                # après : sortir referme le groupe de l'objet édité
        if not objects:
            return
        self.properties_changed.emit(None)

    def copy_selected(self):
        """Ctrl+C : copie les objets sélectionnés dans le presse-papiers de l'éditeur, et pose une marque dans
        celui du système : un Ctrl+V qui la retrouve colle ces objets plutôt qu'une image copiée avant."""
        objects = self.selected_objects()
        self.document.copy(objects)
        if objects:
            mime = QMimeData()
            mime.setData(CLIPBOARD_MARK, b"1")
            QGuiApplication.clipboard().setMimeData(mime)

    def cut_selected(self):
        """Ctrl+X : copie les objets sélectionnés, puis les supprime. Annulable."""
        self.copy_selected()
        self.delete_selected()

    def paste_clipboard(self, in_place=False):
        """Ctrl+V : colle les objets copiés, décalés pour rester distincts de l'original, et les sélectionne ;
        Ctrl+Maj+V (`in_place`) : à la même place. Une image copiée ailleurs depuis (capture d'écran,
        navigateur…) est collée à sa place, au centre de la vue."""
        mime = QGuiApplication.clipboard().mimeData()
        if mime is not None and mime.hasImage() and not mime.hasFormat(CLIPBOARD_MARK):
            data = QByteArray()
            buffer = QBuffer(data)
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            QImage(mime.imageData()).save(buffer, "PNG")
            center = self.canvas.scene_to_mm(self.canvas.mapToScene(self.canvas.viewport().rect().center()))
            obj = self.importer.paste_image(bytes(data), center)
            return [obj] if obj else []
        if not self.document.has_clipboard():
            return []
        self.canvas.push_undo_snapshot()
        pasted = self.document.paste(offset_mm=0 if in_place else PASTE_OFFSET_MM)
        self.canvas.select_objects(pasted)
        return pasted

    def nudge_selection(self, dir_x, dir_y, shift=False, alt=False):
        """Flèches du clavier : déplace la sélection de 1 mm (Maj : 10 mm ; Alt : 0,1 mm). Les pressions
        rapprochées (touche maintenue) ne comptent que pour UN « Annuler »."""
        objects = self.selected_objects()
        if not objects:
            return False
        step = nudge_step(shift=shift, alt=alt)
        now = time.monotonic()
        if now - self._last_nudge_time > NUDGE_UNDO_WINDOW_S:
            self.canvas.push_undo_snapshot()
        self._last_nudge_time = now
        for obj in objects:
            obj.x_mm += dir_x * step
            obj.y_mm += dir_y * step
        self.document.notify_changed(objects)
        return True

    def assign_layer(self, layer_id):
        """Clic droit › Assigner au calque : la sélection (et tous les objets de ses groupes). Annulable."""
        objects = self.selected_objects()
        if not objects:
            return
        with self.changing(objects):
            group_transform.assign_layer(objects, layer_id)

    def resize_group(self):
        """Redimensionne toute la sélection comme un groupe, en mm : proportions et positions relatives
        conservées, coin bas-gauche fixe. Taille demandée par une fenêtre (EditorForms.group_resize)."""
        objects = self.selected_objects()
        if not objects:
            return
        _x, _y, width, height = group_transform.group_bounds(objects)
        size = self.forms.group_resize(max(width, 1e-6), max(height, 1e-6))
        if size is None:
            return
        with self.changing(objects):
            group_transform.resize_group(objects, *size)

    def add_basic_shape(self, kind, cx_mm, cy_mm, size_mm=20.0):
        """Clic droit › Ajouter : un carré ou un cercle centré sur (cx_mm, cy_mm), sur le calque SVG par
        défaut, sélectionné ; un point ou un trou de vis (ShapeActions). Renvoie l'objet, ou None sans calque."""
        if kind in ("Point", "Vis"):
            return (self.shapes.add_point if kind == "Point" else self.shapes.add_screw_hole)(cx_mm, cy_mm)
        if not self.require_layers():
            return None
        layer_id = self.layers.default_svg_layer().id
        shape_type = "Ellipse" if kind == "Cercle" else "Rectangle"
        obj = ShapeObject(shape_type=shape_type, width_mm=size_mm, height_mm=size_mm,
                          layer_id=layer_id, x_mm=cx_mm - size_mm / 2.0, y_mm=cy_mm - size_mm / 2.0)
        self.canvas.push_undo_snapshot()
        self.document.add(obj)
        self.canvas.select_objects([obj])
        return obj

    def delete_all(self):
        """« Tout supprimer » : vide l'éditeur, après confirmation. Annulable d'un coup."""
        canvas = self.canvas
        if not canvas.objects:
            return
        if not self.dialogs.confirm_default_no(
                tr("vector.delete_all_title"), tr("vector.delete_all_question").format(count=len(canvas.objects))):
            return
        canvas.nodes.exit()
        canvas.push_undo_snapshot()
        canvas.document.load([])
        self.properties_changed.emit(None)

    def set_selected_layer(self, layer_id):
        """Calque choisi dans le panneau des propriétés, pour l'objet sélectionné."""
        item, obj = self.canvas.items.selected_object()
        if obj is None:
            return
        if not layer_id or layer_id == obj.layer_id:
            return
        with self.changing([obj], show=False):
            if layer_id == IGNORED_LAYER_ID:
                obj.set_ignored(True)
            else:
                obj.set_layer(layer_id)        # un groupe passe tous ses objets sur ce calque

    def move_selection_to(self, left_mm, bottom_mm, rotation_deg):
        """Déplace l'objet ou le groupe sélectionné : coin bas-gauche de
        l'ensemble en (left_mm, bottom_mm) ; un objet seul prend aussi
        `rotation_deg` (la rotation d'un groupe n'est pas modifiée)."""
        objects = self.selected_objects()
        if not objects:
            return
        current_left, current_bottom, _right, _top = arrange.group_bounds(objects)
        delta_x = left_mm - current_left
        delta_y = bottom_mm - current_bottom
        with self.changing(objects, show=False):
            for obj in objects:
                obj.x_mm += delta_x
                obj.y_mm += delta_y
            if len(objects) == 1:
                objects[0].rotation_deg = rotation_deg

    def resize_selected_shape(self, width_mm, height_mm, anchor_id=None):
        """Change la taille de la forme sélectionnée (seule) ; avec `anchor_id`,
        ce coin (ou l'origine = 1er point) reste fixe. Renvoie la forme
        modifiée, ou None si rien n'a changé."""
        objects = self.selected_objects()
        if len(objects) != 1:
            return None
        obj = objects[0]
        if getattr(obj, "kind", None) != "shape":
            return None
        if not hasattr(obj, "width_mm") or not hasattr(obj, "height_mm"):
            return None
        if abs(width_mm - obj.width_mm) < 1e-9 and abs(height_mm - obj.height_mm) < 1e-9:
            return None
        with self.changing([obj], show=False):
            arrange.resize_shape(obj, width_mm, height_mm, anchor_id)
        return obj

    def set_selected_sides(self, sides):
        """Nombre de côtés du polygone régulier sélectionné seul (panneau des propriétés). Des clics rapprochés
        sur le champ forment une seule étape d'annulation."""
        objects = self.selected_objects()
        if len(objects) != 1 or getattr(objects[0], "shape_type", None) not in ShapeObject.COUNTED:
            return
        self.set_selected_shape_value("sides", int(sides))

    def set_selected_shape_value(self, name, value):
        """Réglage `name` (« sides », « inner_ratio », « corner_radius_mm ») de la forme sélectionnée seule
        (panneau des propriétés). Des clics rapprochés sur le champ forment une seule étape d'annulation."""
        objects = self.selected_objects()
        if len(objects) != 1 or getattr(objects[0], "shape_type", None) not in ShapeObject.ROUNDABLE + (
                ShapeObject.SPIRAL,):
            return
        obj = objects[0]
        if getattr(obj, name, None) == value:
            return
        self.undo_step(obj, {name})
        setattr(obj, name, value)
        self.document.notify_changed([obj])

    def resize_selection(self, width_mm, height_mm, anchor_id=None):
        """Largeur / hauteur saisies dans le panneau des propriétés. Une forme seule change sa propre taille
        (resize_selected_shape, avec son ancrage) ; sinon toute la sélection est mise à l'échelle comme un
        groupe, coin bas-gauche de son encombrement fixe (positions relatives conservées). Renvoie les objets
        modifiés, ou [] si rien n'a changé."""
        objects = self.selected_objects()
        if not objects or any(obj.is_ignored() for obj in objects):
            return []
        if len(objects) == 1 and getattr(objects[0], "kind", None) == "shape":
            shape = self.resize_selected_shape(width_mm, height_mm, anchor_id)
            return [shape] if shape is not None else []
        left, bottom, right, top = arrange.group_bounds(objects)
        # Un côté nul (trait horizontal ou vertical) ne s'étire pas : facteur 1.
        factor_x = width_mm / (right - left) if right - left > 1e-6 else 1.0
        factor_y = height_mm / (top - bottom) if top - bottom > 1e-6 else 1.0
        if abs(factor_x - 1.0) < 1e-9 and abs(factor_y - 1.0) < 1e-9:
            return []
        with self.changing(objects, show=False):
            group_transform.scale_group(objects, factor_x, factor_y, (left, bottom))
        return objects

    TEXT_FIELDS = ("text", "font_family", "bold", "italic", "size_mm", "letter_spacing_mm", "stretch_x")

    def set_text_properties(self, keep_step=False, **values):
        """Réglages du texte sélectionné (seul), saisis dans le panneau des propriétés : texte, police, gras,
        italique, taille, espacement des lettres, étirement ; appliqués tout de suite, frappe par frappe. Les
        frappes d'un même réglage forment une seule étape d'annulation : rapprochées (comme les flèches,
        NUDGE_UNDO_WINDOW_S), ou toute une saisie avec `keep_step` (le texte, jusqu'à Entrée). Un texte vide est
        refusé. Renvoie le texte modifié, ou None si rien n'a changé."""
        objects = self.selected_objects()
        if len(objects) != 1 or not isinstance(objects[0], TextObject):
            return None
        obj = objects[0]
        changes = {k: v for k, v in values.items() if k in self.TEXT_FIELDS and getattr(obj, k, None) != v}
        if not changes or changes.get("text", "x") == "":
            return None
        self.undo_step(obj, changes, keep_step)
        for key, value in changes.items():
            setattr(obj, key, value)
        self.document.notify_changed([obj])
        self.canvas.follow_handle.sync()
        return obj

    def undo_step(self, obj, changes, keep_step=False):
        """Étape d'annulation avant de changer `changes` (noms des réglages) de `obj`, sauf si elle continue la
        précédente (même objet, mêmes réglages, rapprochée ou `keep_step`) : un curseur glissé est une seule
        étape."""
        now = time.monotonic()
        last_obj, last_keys, last_time = self._last_text_edit
        same = last_obj is obj and last_keys == set(changes)
        if not (same and (keep_step or now - last_time <= NUDGE_UNDO_WINDOW_S)):
            self.canvas.push_undo_snapshot()
        self._last_text_edit = (obj, set(changes), now)

    def align(self, mode):
        """Aligne les objets sélectionnés (au moins 2) sur leur ensemble ou sur le premier choisi, selon
        `align_reference` ; sur le plateau, un seul suffit."""
        objects = self.selected_objects()
        bounds = None
        if self.align_reference == "bed":
            bounds = (0.0, 0.0, self.canvas.work_w_mm, self.canvas.work_h_mm)
        elif len(objects) < 2:
            return
        elif self.align_reference == "first" and self.canvas.first_selected() in objects:
            bounds = arrange.group_bounds([self.canvas.first_selected()])
        if not objects:
            return
        offsets = arrange.align_offsets(objects, mode, bounds)
        with self.changing(objects):
            for obj, (dx, dy) in zip(objects, offsets):
                obj.x_mm += dx
                obj.y_mm += dy

    def distribute_with_gap(self, axis):
        """Répartir avec un écart tapé (mm) entre deux objets voisins."""
        if len(self.selected_objects()) < 2:
            self.status.emit(tr("vector.distribute_gap_hint"))
            return
        values = self.dialogs.ask_values(tr("vector.distribute_gap"), [
            (tr("vector.distribute_gap_label"), self._distribute_gap, -1000.0, 1000.0, 2)])
        if values is None:
            return
        self._distribute_gap = values[0]
        self.distribute(axis, values[0])

    def set_align_reference(self, reference):
        """Référence de l'alignement : "selection" (l'ensemble), "first" (le premier objet choisi), "bed"."""
        self.align_reference = reference

    def distribute(self, axis, gap=None):
        """Répartit les objets sélectionnés à espacement égal (au moins 3), ou à l'écart `gap` en mm (au moins
        2, le plus à gauche ou le plus bas restant en place)."""
        objects = self.selected_objects()
        if len(objects) < (3 if gap is None else 2):
            return
        moves = arrange.distribute_offsets(objects, axis, gap)
        with self.changing(objects):
            for obj, delta in moves:
                if axis == "h":
                    obj.x_mm += delta
                else:
                    obj.y_mm += delta
