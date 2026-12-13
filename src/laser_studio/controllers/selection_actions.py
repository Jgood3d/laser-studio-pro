"""Sélection et empilement de l'éditeur vectoriel : choisir les objets semblables (même calque, même type, même
taille), inverser la sélection, choisir les tracés ouverts (à vérifier avant une découpe), passer d'un objet au
suivant, et changer l'ordre d'empilement (tout dessus, tout dessous, d'un cran).

    selection = SelectionActions(editor)        # editor.selection
    selection.select_similar("layer")
"""
from laser_studio.i18n import tr
from laser_studio.vector import group_transform, path_ops

SIZE_TOLERANCE_MM = 0.1
SIMILAR = ("layer", "kind", "size")


def _kind(obj):
    return obj.kind, getattr(obj, "shape_type", None)


def _size(obj):
    try:
        return group_transform.group_bounds([obj])[2:]           # (largeur, hauteur)
    except Exception:   # objet sans tracé calculable
        return None


def similar(obj, models, criterion):
    """Vrai si `obj` ressemble à l'un des `models` selon `criterion` (SIMILAR)."""
    if criterion == "layer":
        return obj.layer_id in {model.layer_id for model in models}
    if criterion == "kind":
        return _kind(obj) in {_kind(model) for model in models}
    size = _size(obj)
    return size is not None and any(
        (other := _size(model)) is not None and abs(size[0] - other[0]) <= SIZE_TOLERANCE_MM
        and abs(size[1] - other[1]) <= SIZE_TOLERANCE_MM for model in models)


def is_open(obj):
    """Vrai si l'objet a au moins un contour ouvert (un trait, un contour mal fermé d'un DXF)."""
    try:
        return any(not sub.closed for sub in path_ops.world_subpaths(obj))
    except Exception:   # objet sans tracé (image) : pas un contour
        return False


class SelectionActions:
    """`editor` : VectorEditorController (sélection, document, canevas)."""

    def __init__(self, editor):
        self.editor = editor

    def _choosable(self):
        """Objets qu'un clic pourrait choisir : affichés, actifs, non verrouillés, dans l'ordre du document."""
        return [item.obj for item in self.editor.canvas.items.all() if not item.inactive and not item.locked]

    def _select(self, objects):
        self.editor.canvas.select_objects(objects)
        return objects

    def select_similar(self, criterion):
        """Ajoute à la sélection les objets semblables à ceux choisis. Renvoie la nouvelle sélection."""
        models = self.editor.selected_objects()
        if not models:
            return []
        return self._select([obj for obj in self._choosable() if obj in models or similar(obj, models, criterion)])

    def select_invert(self):
        """Choisit les objets qui ne l'étaient pas (Ctrl+I)."""
        chosen = {id(obj) for obj in self.editor.selected_objects()}
        return self._select([obj for obj in self._choosable() if id(obj) not in chosen])

    def select_open(self):
        """Choisit les objets à contour ouvert ; dit combien il y en a."""
        found = self._select([obj for obj in self._choosable() if is_open(obj)])
        self.editor.status.emit(tr("vector.open_paths_found").format(count=len(found)))
        return found

    def cycle(self, step):
        """Tab / Maj+Tab : l'objet suivant (ou précédent) dans l'ordre du document, seul choisi."""
        objects = self._choosable()
        if not objects:
            return None
        selected = self.editor.selected_objects()
        index = objects.index(selected[0]) if selected and selected[0] in objects else (-1 if step > 0 else 0)
        target = objects[(index + step) % len(objects)]
        self._select([target])
        return target

    def restack(self, step, to_end=False):
        """Monte (`step` > 0) ou descend la sélection d'un cran, ou tout dessus / tout dessous avec `to_end`.
        Une étape d'annulation, aucune si rien ne bouge."""
        objects = self.editor.selected_objects()
        document = self.editor.document
        if not objects:
            return False
        self.editor.canvas.push_undo_snapshot()
        changed = document.move(objects, step)
        while to_end and changed and document.move(objects, step):
            pass
        if not changed:
            document.drop_last_snapshot()
        return changed
