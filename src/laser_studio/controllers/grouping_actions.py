"""Groupes de l'éditeur vectoriel : grouper (chaque objet reste entier), combiner (union, différence…),
changer l'opération d'un groupe, aplatir un groupe combiné, souder un tracé, diviser en régions, dégrouper, éclater en
segments.
Chacune est une étape d'annulation ; les opérations géométriques sont dans vector/boolean_ops.py et vector/path_ops.py.

    grouping = GroupingActions(editor)        # editor.grouping
    grouping.group_selection(boolean_ops.UNION)
"""
from PyQt6.QtCore import QTimer
from PyQt6.QtGui import QPainterPath

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import GroupObject, SvgPathObject
from laser_studio.vector import boolean_ops, fill_rule, path_ops

# Aperçu d'une opération au survol : la souris s'arrête sur le bouton ce temps-là (ms) avant le calcul, pour que
# traverser la barre ne coûte rien.
PREVIEW_DELAY_MS = 150
# Pas d'aperçu au-delà de ce travail, qui bloquerait un simple survol : environ 0,1 s sur un poste rapide, 0,4 s sur
# un petit PC (mesures du 2026-12-16). Union, différence, intersection : le temps suit les éléments des tracés.
# Exclusion et division reprennent tout à chaque objet : il suit les éléments fois les objets.
PREVIEW_ELEMENTS = 2000
PREVIEW_ELEMENTS_BY_OBJECTS = 30000


def _too_long_to_preview(paths, operation):
    elements = sum(path.elementCount() for path in paths)
    if operation in ("divide", boolean_ops.EXCLUSION):
        return elements * len(paths) > PREVIEW_ELEMENTS_BY_OBJECTS
    return elements > PREVIEW_ELEMENTS


class GroupingActions:
    """`editor` : VectorEditorController (sélection, document, canevas, signal properties_changed)."""

    def __init__(self, editor):
        self.editor = editor
        self._hovered = ""                             # opération du bouton survolé
        self.preview_timer = QTimer()
        self.preview_timer.setSingleShot(True)
        self.preview_timer.setInterval(PREVIEW_DELAY_MS)
        self.preview_timer.timeout.connect(self._show_preview)

    def group_selection(self, operation=boolean_ops.GROUP):
        """Groupe la sélection (simple groupe) ou la combine (union, différence…) ; un groupe seul change
        d'opération. Renvoie le groupe, ou None."""
        objects = self.editor.selected_objects()
        if len(objects) == 1 and isinstance(objects[0], GroupObject):
            group = objects[0]
            self.set_operation(group, operation)
        else:
            group = self.group(objects, operation)
        if group is not None:
            self.editor.properties_changed.emit(group)
        return group

    def group(self, objects, operation=boolean_ops.GROUP):
        """Groupe `objects` (au moins 2) : chaque objet reste entier (un texte redevient un texte modifiable au
        dégroupage) et le groupe se manipule d'un bloc. Avec une opération booléenne, les objets ne forment
        plus qu'un tracé, sur le calque de celui du dessous. Le groupe prend la place du plus haut des objets
        dans l'empilement. Renvoie le groupe, ou None."""
        if len(objects) < 2:
            return None
        editor = self.editor
        objects = self._stacked(objects)
        group = GroupObject(objects, operation=operation)
        editor.canvas.push_undo_snapshot()
        self._replace_in_place(objects, group)
        return group

    def _replace_in_place(self, objects, new):
        """Remplace `objects` par `new`, à la place du plus haut d'entre eux dans l'empilement, et le choisit."""
        document = self.editor.document
        order = {id(obj): index for index, obj in enumerate(document.objects)}
        top = max(order[id(obj)] for obj in objects)
        document.replace(objects, [new])
        above = sum(1 for obj in document.objects[:-1] if order.get(id(obj), -1) > top)
        for _ in range(above):
            document.move([new], -1)
        self.editor.canvas.select_objects([new])

    def fuse_selection(self, operation):
        """Boutons booléens (Union, Différence…) : les objets choisis deviennent un seul tracé, comme « Chemin ›
        Union » d'Inkscape, sur le calque de l'objet du dessous ; une étape d'annulation. Un groupe combiné choisi
        seul est aplati avec cette opération. Le groupe modifiable reste sur Maj (group_selection). Renvoie le
        tracé, ou None (moins de deux objets, ou résultat vide : rien ne change)."""
        objects = self._stacked(self.editor.selected_objects())
        if len(objects) == 1 and isinstance(objects[0], GroupObject):
            group = objects[0]
            previous = group.operation
            group.set_operation(operation)
            baked = path_ops.bake_object(group)
            group.set_operation(previous)
        elif len(objects) >= 2:
            baked = path_ops.bake_object(GroupObject(objects, operation=operation))
        else:
            return None
        if baked is None or baked.world_path().isEmpty():
            self.editor.status.emit(tr("vector.fuse_empty"))
            return None
        self.editor.canvas.push_undo_snapshot()
        self._replace_in_place(objects, baked)
        self.editor.properties_changed.emit(baked)
        return baked

    def set_operation(self, group, operation):
        """Change l'opération d'un groupe (simple groupe, union, différence…). True si elle a changé."""
        if not isinstance(group, GroupObject) or group.operation == operation:
            return False
        with self.editor.changing([group], show=False):
            group.set_operation(operation)
        return True

    def flatten_selection(self):
        """« Aplatir » : chaque groupe combiné (union…) choisi devient un simple tracé, à sa place ; ses objets
        ne se retrouvent plus. Renvoie les tracés."""
        editor, document = self.editor, self.editor.document
        groups = [obj for obj in editor.selected_objects() if isinstance(obj, GroupObject) and obj.is_boolean()]
        flat = [(group, path_ops.bake_object(group)) for group in groups]
        flat = [(group, baked) for group, baked in flat if baked is not None]
        if not flat:
            return []
        editor.canvas.push_undo_snapshot()
        for group, baked in flat:
            document.replace([group], [baked])
        editor.canvas.select_objects([baked for _group, baked in flat])
        return [baked for _group, baked in flat]

    def weld_selection(self):
        """« Souder » : les parties qui se recouvrent dans un même tracé (plume qui se recoupe, morceaux joints)
        deviennent une seule surface, gravée sans trou. Renvoie les tracés changés (aucun si rien à souder)."""
        paths = [obj for obj in self.editor.selected_objects()
                 if isinstance(obj, SvgPathObject) and fill_rule.rules_differ(obj._local_path_data)]
        if not paths:
            return []
        self.editor.canvas.push_undo_snapshot()
        for obj in paths:
            obj._local_path_data = fill_rule.welded(obj._local_path_data)
        self.editor.document.notify_changed(paths)
        return paths

    def preview_operation(self, operation):
        """Bouton booléen survolé : le résultat dessiné en bleu sur le canevas avant de cliquer, si la
        souris s'y arrête ; "" l'efface."""
        self._hovered = operation
        self.editor.canvas.show_overlay(None)
        if operation:
            self.preview_timer.start()
        else:
            self.preview_timer.stop()

    def _show_preview(self):
        objects = self._stacked(self.editor.selected_objects())
        if len(objects) < 2:
            return
        paths = [obj.world_path() for obj in objects]
        if _too_long_to_preview(paths, self._hovered):
            self.editor.status.emit(tr("vector.preview_too_long"))
            return
        if self._hovered == "divide":
            result = QPainterPath()
            for region in boolean_ops.divide(paths, curves=False):
                result.addPath(region)
        else:
            result = boolean_ops.combine(paths, self._hovered, curves=False)
        self.editor.canvas.show_overlay(result)

    def _stacked(self, objects):
        order = {id(obj): index for index, obj in enumerate(self.editor.document.objects)}
        return sorted(objects, key=lambda obj: order.get(id(obj), 0))

    def punch_selection(self):
        """« Percer avec » : l'objet choisi le plus haut découpe sa forme dans chacun des autres objets choisis,
        qui restent séparés (chacun sur son calque), puis disparaît. Renvoie les objets percés."""
        objects = self._stacked([obj for obj in self.editor.selected_objects() if path_ops.can_offset(obj)])
        if len(objects) < 2:
            return []
        *targets, tool = objects
        results = []
        for obj in targets:
            pierced = boolean_ops.combine([obj.world_path(), tool.world_path()], boolean_ops.DIFFERENCE)
            results.append(None if pierced.isEmpty() else
                           path_ops.world_path_to_svg_object(pierced, obj.layer_id, source_tag="path"))
        self.editor.canvas.push_undo_snapshot()
        self.editor.document.replace(objects, [new for new in results if new is not None])
        kept = [new for new in results if new is not None]
        self.editor.canvas.select_objects(kept)
        return kept

    def cut_with_line_selection(self):
        """« Couper avec le trait » : les traits ouverts choisis coupent les formes choisies qu'ils traversent,
        chaque morceau devenant un objet (les traits restent, pour recommencer). Renvoie les morceaux."""
        selected = self.editor.selected_objects()
        lines = [obj for obj in selected if path_ops.can_retouch(obj) and not path_ops.can_offset(obj)]
        shapes = [obj for obj in selected if path_ops.can_offset(obj)]
        if not lines or not shapes:
            self.editor.status.emit(tr("vector.cut_with_line_hint"))
            return []
        knives = [line.world_path() for line in lines]
        cut = [(obj, boolean_ops.cut_with_lines(obj.world_path(), knives)) for obj in shapes]
        cut = [(obj, pieces) for obj, pieces in cut if pieces]
        if not cut:
            self.editor.status.emit(tr("vector.cut_with_line_none"))
            return []
        self.editor.canvas.push_undo_snapshot()
        created = []
        for obj, pieces in cut:
            new = [path_ops.world_path_to_svg_object(piece, obj.layer_id, source_tag="path") for piece in pieces]
            new = [piece for piece in new if piece is not None]
            self.editor.document.replace([obj], new)
            created += new
        self.editor.canvas.select_objects(created)
        return created

    def enter_group(self, group):
        """Ouvre un groupe (double-clic) pour modifier ses objets un par un : ils reprennent leur place dans le
        dessin, sélectionnés, et le reste est estompé ; Échap sans sélection (close_group) le referme. Un groupe
        dans le groupe ouvert s'ouvre à son tour."""
        editor, document = self.editor, self.editor.document
        if not isinstance(group, GroupObject) or not group.children or not any(o is group for o in document.objects):
            return []
        while document.is_outside(group):                 # choisi dans la liste, hors du groupe ouvert
            self.close_group()
        editor.canvas.push_undo_snapshot()
        children = document.open_group(group)
        editor.canvas.select_objects(children)
        editor.status.emit(tr("vector.group_open_hint"))
        return children

    def close_group(self):
        """Referme le groupe ouvert avec ses objets (même opération, même nom), ceux dessinés entre-temps compris.
        Renvoie le groupe, ou None (aucun groupe ouvert, ou moins de deux objets restants : ils restent libres)."""
        editor, document = self.editor, self.editor.document
        if not document.open_groups:
            return None
        editor.canvas.push_undo_snapshot()
        group = document.close_group()
        if group is not None:
            editor.canvas.select_objects([group])
        if document.open_groups:
            editor.status.emit(tr("vector.group_open_hint"))
        return group

    def edit_nodes_at(self, group, x_mm, y_mm):
        """Outil Nœuds, clic sur un groupe : l'objet du groupe dont le trait est le plus près passe en édition des
        nœuds, sur place ; le groupe se referme en sortant (finish_direct_edit). Renvoie True si l'édition commence ;
        un texte n'est pas converti."""
        editor, document, nodes = self.editor, self.editor.document, self.editor.canvas.nodes
        found = path_ops.nearest_in_group(group, x_mm, y_mm)
        if found is None or not path_ops.opens_directly(found[-1]) or found[-1].is_locked():
            editor.canvas.select_objects([group])
            editor.status.emit(tr("vector.nodes_pick"))
            return False
        obj = group
        for index in found[:-1]:
            obj = document.open_group(obj, direct=True)[index]
        if not nodes.enter(editor.canvas.item_for(obj)):
            self.finish_direct_edit()
            return False
        editor.status.emit(tr("vector.nodes_hint"))
        return True

    def finish_direct_edit(self):
        """Édition des nœuds finie, ou Annuler : le groupe ouvert par edit_nodes_at se referme, recalculé. Sans
        étape d'annulation : celles de l'édition suffisent."""
        document = self.editor.document
        if self.editor.canvas.nodes.active or not document.in_direct_edit():
            return
        group_id = next(level["fields"]["id"] for level in document.open_groups if level["direct"])
        if not document.cancel_direct_edit():
            while document.in_direct_edit():
                document.close_group()
        self.editor.canvas.select_objects([obj for obj in document.objects if obj.id == group_id])

    def divide_selection(self):
        """« Diviser » : les objets choisis (au moins 2) qui se chevauchent sont remplacés par toutes les régions
        qu'ils découpent, une par objet, sur le calque de celui du dessous. Renvoie les régions."""
        editor, document = self.editor, self.editor.document
        objects = [obj for obj in editor.selected_objects() if path_ops.can_offset(obj)]
        if len(objects) < 2:
            return []
        order = {id(obj): index for index, obj in enumerate(document.objects)}
        objects.sort(key=lambda obj: order.get(id(obj), 0))
        layer_id = objects[0].layer_id
        regions = [path_ops.world_path_to_svg_object(region, layer_id, source_tag="path")
                   for region in boolean_ops.divide([obj.world_path() for obj in objects])]
        regions = [region for region in regions if region is not None]
        if not regions:
            return []
        editor.canvas.push_undo_snapshot()
        document.replace(objects, regions)
        editor.canvas.select_objects(regions)
        return regions

    def ungroup_selection(self):
        """Dégroupe la sélection : un groupe rend ses objets, à leur place dans l'empilement (un texte redevient
        un texte) ; un tracé importé est séparé en sous-tracés. Renvoie les nouveaux objets."""
        editor, document = self.editor, self.editor.document
        targets = [obj for obj in editor.selected_objects()
                   if isinstance(obj, GroupObject) or path_ops.can_ungroup(obj)]
        if not targets:
            return []
        editor.canvas.push_undo_snapshot()
        released = []
        for obj in targets:
            if isinstance(obj, GroupObject):
                index = document.objects.index(obj)
                children = obj.released_children()
                document.replace([obj], children)
                for _ in range(len(document.objects) - len(children) - index):
                    document.move(children, -1)
            else:
                children = path_ops.ungroup_object(obj)
                if not children:
                    continue                      # rien d'utile à séparer : l'objet reste tel quel
                document.replace([obj], children)
            released += children
        editor.canvas.select_objects(released)
        editor.properties_changed.emit(released[0] if released else None)
        return released

    def explode_selection(self):
        """Découpe chaque objet sélectionné en segments indépendants (une ligne = un objet) : supprimer une
        seule encoche ou un seul trait, puis le redessiner. Renvoie les segments."""
        editor = self.editor
        editor.canvas.nodes.exit()
        targets = [obj for obj in editor.selected_objects() if path_ops.can_explode(obj)]
        if not targets:
            return []
        editor.canvas.push_undo_snapshot()
        segments = []
        for obj in targets:
            parts = path_ops.explode_object(obj)
            if parts:
                editor.document.replace([obj], parts)
                segments += parts
        editor.canvas.select_objects(segments)
        return segments
