"""Actions de la liste des objets de l'éditeur vectoriel (ObjectsPanel) : monter ou descendre, renommer,
masquer d'un œil, verrouiller d'un cadenas, ignorer, supprimer, y compris un objet à l'intérieur d'un groupe.
Chacune est une étape d'annulation. L'arbre des groupes est parcouru par vector/object_tree.py.

    object_list = ObjectListActions(editor)        # editor.object_list
    panel.visibility_requested.connect(object_list.set_visible)
"""
from laser_studio.vector import object_tree


class ObjectListActions:
    """`editor` : VectorEditorController (document, canevas, calques, signal properties_changed)."""

    def __init__(self, editor):
        self.editor = editor

    def move(self, entries, step):
        """Monte (`step` > 0) ou descend des objets : [(groupe ou None, objet)]. Un objet du dessus de la pile
        change de place dans le document ; un objet d'un groupe, dans son groupe (l'ordre compte pour une
        différence). Renvoie True si quelque chose a bougé (sinon, pas d'étape d'annulation)."""
        editor, document = self.editor, self.editor.document
        top = [obj for parent, obj in entries if parent is None]
        inside = [(parent, obj) for parent, obj in entries if parent is not None]
        editor.canvas.push_undo_snapshot()
        changed = document.move(top, step) if top else False
        tops = []
        # Du plus haut au plus bas en montant (et l'inverse), pour qu'un objet ne bloque pas son voisin.
        for parent, obj in sorted(inside, key=lambda entry: entry[0].children.index(entry[1]), reverse=step > 0):
            if parent.move_child(obj, step):
                changed = True
                container = object_tree.refresh_ancestors(document.objects, obj)
                if container not in tops:
                    tops.append(container)
        if tops:
            document.notify_changed(tops)
            editor.properties_changed.emit(tops[0])
        if not changed:
            document.drop_last_snapshot()
        return changed

    def rename(self, obj, name):
        """Nom donné dans la liste (vide : nom par défaut)."""
        name = name.strip()
        if name == (getattr(obj, "name", "") or ""):
            return
        with self.editor.changing([obj], show=False):
            obj.name = name

    def set_visible(self, obj, visible):
        """Œil : masque l'objet à l'affichage (il reste gravé), en haut de la pile ou dans un groupe (le groupe
        est redessiné sans lui)."""
        if obj.is_hidden() == (not visible):
            return
        editor = self.editor
        editor.canvas.push_undo_snapshot()
        obj.hidden = not visible
        editor.document.notify_changed([object_tree.refresh_ancestors(editor.document.objects, obj)])

    def toggle_locked(self, obj):
        """Cadenas : verrouille l'objet (ni cliqué ni transformé sur le canevas) ou le déverrouille."""
        self.set_locked_objects([obj], not obj.is_locked())

    def set_locked_objects(self, objects, locked):
        """Verrouille ou déverrouille `objects` (une étape d'annulation) ; un objet verrouillé quitte la sélection
        du canevas, pour ne plus avoir de cadre de transformation."""
        objects = [obj for obj in objects if obj.is_locked() != locked]
        if not objects:
            return
        editor = self.editor
        editor.canvas.push_undo_snapshot()
        for obj in objects:
            obj.locked = locked
        editor.document.notify_changed([object_tree.refresh_ancestors(editor.document.objects, obj)
                                        for obj in objects])

    def toggle_ignored(self, obj):
        """Tête laser : met l'objet sur le calque « Ignoré » (ni affiché, ni gravé, ni découpé) en retenant son
        calque, ou le lui rend. Un groupe ignore ou rend tous ses objets ; les groupes qui contiennent l'objet
        sont recalculés."""
        editor = self.editor
        editor.canvas.push_undo_snapshot()
        fallback = editor.layers.layers[0].id if editor.layers.layers else None
        obj.set_ignored(not obj.is_ignored(), fallback)
        editor.document.notify_changed([object_tree.refresh_ancestors(editor.document.objects, obj)])

    def delete(self, group, obj):
        """Poubelle : supprime `obj` du dessin (`group` None), ou le retire de son groupe (un groupe vidé
        disparaît à son tour)."""
        self._delete([(group, obj)])

    def delete_rows(self, entries):
        """Suppr dans la liste : [(groupe ou None, objet)], comme la poubelle de chaque ligne, en une étape
        d'annulation. Un objet dont un groupe est choisi aussi part avec lui. Plus rien n'est choisi ensuite : un
        second appui n'emporte pas le groupe."""
        chosen, objects = {id(obj) for _group, obj in entries}, self.editor.document.objects
        self._delete([(group, obj) for group, obj in entries
                      if not any(id(level) in chosen for level in object_tree.ancestors(objects, obj))])
        self.editor.canvas.select_objects([])

    def _delete(self, entries):
        editor, document = self.editor, self.editor.document
        editor.canvas.push_undo_snapshot()
        changed = []
        for group, obj in entries:
            top, removed = (None, obj) if group is None else object_tree.remove_from_group(document.objects, obj)
            if removed is not None:
                document.remove(removed)
            elif top not in changed:
                changed.append(top)
        changed = [top for top in changed if any(obj is top for obj in document.objects)]    # vidé ensuite
        document.notify_changed(changed)
        editor.properties_changed.emit(changed[0] if changed else None)
        editor.canvas.nodes.exit()              # après : sortir referme le groupe de l'objet édité
