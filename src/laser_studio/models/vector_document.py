"""Document de l'éditeur vectoriel : la liste des objets, l'historique
d'annulation et le presse-papiers. Sans widget : le canevas
(ui/vector_editor/canvas.py) en est une vue, qui crée ou retire ses éléments
graphiques quand le document le signale.

    document = VectorDocument()
    document.object_added.connect(view.on_object_added)
    document.push_snapshot()                 # avant une modification annulable
    document.add(ShapeObject("Rectangle", 30, 20))
    document.undo()

Les opérations de géométrie (grouper, dégrouper, exploser…) sont dans
vector/path_ops.py : elles fabriquent les nouveaux objets, le document les
remplace (replace).
"""
import uuid

from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.models.vector_objects import PLACEMENT_FIELDS, GroupObject, VectorObject
from laser_studio.vector import guide_lines
from laser_studio.core.debug_log import get_logger

log = get_logger()

# Nombre d'étapes gardées pour Annuler et pour Refaire.
MAX_UNDO = 30
# Ce qu'un groupe ouvert retrouve tel quel en se refermant (ses ponts de maintien à part : leur place est en mm).
_GROUP_FIELDS = ("id", "name", "hidden", "locked", "construction")
# Décalage (mm) d'une copie collée ou dupliquée, pour la distinguer de l'original.
PASTE_OFFSET_MM = 5


def clone_object(obj_or_dict, offset_mm=PASTE_OFFSET_MM):
    """Copie d'un objet (ou d'un dictionnaire to_dict), avec un nouvel
    identifiant, décalée de `offset_mm` en X et en Y."""
    data = obj_or_dict.to_dict() if isinstance(obj_or_dict, VectorObject) else obj_or_dict
    clone = VectorObject.from_dict(data)
    clone.id = uuid.uuid4().hex[:8]
    clone.x_mm += offset_mm
    clone.y_mm += offset_mm
    return clone


def _regrouped(objects, level):
    """(objets, groupe) : `objects` une fois refermé le groupe ouvert `level`, à la place du plus bas de ses objets.
    Moins de deux objets : ils restent libres, groupe None."""
    members = [obj for obj in objects if obj.id not in level["outside"]]
    if len(members) < 2:
        return list(objects), None
    group = GroupObject(members, operation=level["operation"])
    group.__dict__.update(level["fields"])
    if level["tabs"]:
        group.set_world_tab_points(level["tabs"])
    index = next(i for i, obj in enumerate(objects) if obj is members[0])
    outside = [obj for obj in objects if obj.id in level["outside"]]
    return outside[:index] + [group] + outside[index:], group


class VectorDocument(QObject):
    """Objets du dessin, dans l'ordre (l'ordre de la liste est l'ordre de
    création ; le calque du plus ancien l'emporte quand on groupe).

    Signaux, émis après la modification :
    - object_added(obj) ;
    - object_removed(obj) ;
    - objects_leaving(liste) : plusieurs objets vont être retirés (émis avant, une fois) ;
    - objects_changed(liste) : ces objets ont changé (position, calque, taille…) :
      les vues les redessinent ;
    - objects_reset() : toute la liste a changé (annuler, refaire, charger) ;
    - order_changed() : l'ordre a changé (monter, descendre) : du dessous (début de
      la liste) vers le dessus ;
    - guides_changed() : les guides ont changé ;
    - open_groups_changed() : un groupe s'est ouvert ou refermé (is_outside a changé).

    `open_groups` : groupes ouverts, du plus grand au plus imbriqué. Ouvrir un groupe pose ses objets dans la liste ;
    le document retient les identifiants des objets EXTÉRIEURS. Tous les autres sont donc du groupe, même convertis,
    dessinés ou collés entre-temps, ou recréés par Annuler. Un groupe ouvert est enregistré et gravé refermé
    (closed_objects). `direct` : ouvert le temps d'éditer les nœuds d'un de ses objets.

    `guides` : lignes d'aide tirées des règles du canevas, [("v", x mm) ou ("h", y mm)] ; enregistrées dans le
    projet, jamais gravées, hors annuler / refaire.

    `objects` se lit librement ; pour le modifier, passer par add, remove,
    replace ou load, pour que les vues suivent.
    """

    object_added = pyqtSignal(object)
    object_removed = pyqtSignal(object)
    objects_leaving = pyqtSignal(list)
    objects_changed = pyqtSignal(list)
    objects_reset = pyqtSignal()
    order_changed = pyqtSignal()
    guides_changed = pyqtSignal()
    open_groups_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.objects = []
        self._undo_stack = []
        self._redo_stack = []
        self.max_undo = MAX_UNDO
        # Objets copiés (Ctrl+C), en dictionnaires : propres à l'éditeur, pas le presse-papiers système.
        self.clipboard = None
        self.guides = []
        self.open_groups = []
        self._before_direct = None        # état d'avant une ouverture directe, tant que rien n'a été modifié
        self._converted = None            # (objet, son tracé, _before_direct pris pour lui ?) : voir convert
        # Vrai pendant que les nœuds s'ouvrent ou se referment sans rien modifier : le G-Code reste à jour.
        self.unchanged = False
        # Paramètres nommés des croquis (vector/sketch.py) : {nom: expression}, enregistrés avec le projet.
        # shortcut: hors de l'annulation (un paramètre changé reste changé), à y mettre si on le demande.
        self.parameters = {}

    # -- liste

    def add(self, obj):
        self.objects.append(obj)
        self.object_added.emit(obj)
        return obj

    def remove(self, obj):
        """Retire `obj`. False s'il n'était pas dans le document."""
        try:
            self.objects.remove(obj)
        except ValueError:
            return False
        self.object_removed.emit(obj)
        return True

    def remove_all(self, objects):
        """Retire `objects`, annoncés d'abord tous ensemble (objects_leaving)."""
        objects = list(objects)
        if len(objects) > 1:
            self.objects_leaving.emit(objects)
        for obj in objects:
            self.remove(obj)

    def replace(self, old_objects, new_objects):
        """Retire `old_objects` puis ajoute `new_objects` (grouper, exploser…). Des objets extérieurs au groupe
        ouvert le restent."""
        for level in self.open_groups:
            if old_objects and all(obj.id in level["outside"] for obj in old_objects):
                level["outside"] |= {obj.id for obj in new_objects}
        self.remove_all(old_objects)
        for obj in new_objects:
            self.add(obj)

    def move(self, objects, step):
        """Monte (`step` > 0, vers le dessus) ou descend `objects` d'un cran, en gardant leur ordre entre
        eux ; un objet déjà tout en haut (ou en bas) reste où il est. True si l'ordre a changé."""
        moving = {id(o) for o in objects}
        order = list(self.objects)
        indices = range(len(order) - 1, -1, -1) if step > 0 else range(len(order))
        changed = False
        for index in indices:
            target = index + (1 if step > 0 else -1)
            if id(order[index]) not in moving or not 0 <= target < len(order) or id(order[target]) in moving:
                continue
            order[index], order[target] = order[target], order[index]
            changed = True
        if changed:
            self.objects[:] = order
            self.order_changed.emit()
        return changed

    # -- groupe ouvert

    def is_outside(self, obj):
        """Vrai si un groupe est ouvert et que `obj` n'en fait pas partie."""
        return bool(self.open_groups) and obj.id in self.open_groups[-1]["outside"]

    def open_group(self, group, direct=False):
        """Remplace `group` (de la liste) par ses objets, à sa place, jusqu'à close_group. Renvoie ses objets."""
        if direct and self._before_direct is None and not self.in_direct_edit():
            self._before_direct = self._state()
        self.unchanged = direct
        index = next(i for i, obj in enumerate(self.objects) if obj is group)
        level = {"operation": group.operation, "direct": direct, "tabs": group.world_tab_points(),
                 "fields": {name: group.__dict__[name] for name in _GROUP_FIELDS if name in group.__dict__},
                 "outside": frozenset(obj.id for obj in self.objects if obj is not group)}
        children = group.released_children()
        for child in children:
            if child.id in level["outside"]:            # copie d'un groupe : ses objets ont les mêmes identifiants
                child.id = uuid.uuid4().hex[:8]
        order = self.objects[:index] + children + self.objects[index + 1:]
        self.replace([group], children)
        self.open_groups.append(level)
        self._reorder(order)
        self.unchanged = False
        return children

    def close_group(self):
        """Referme le groupe ouvert le plus imbriqué. Renvoie le groupe, ou None (moins de deux objets restants)."""
        level = self.open_groups.pop()
        order, group = _regrouped(self.objects, level)
        if group is not None:
            self.replace(group.children, [group])
        self._reorder(order)
        return group

    def _reorder(self, order):
        self.objects[:] = order
        self.order_changed.emit()
        self.open_groups_changed.emit()

    def in_direct_edit(self):
        return bool(self.open_groups) and self.open_groups[-1]["direct"]

    def cancel_direct_edit(self):
        """Ouverture directe sans modification : tout revient comme avant (une forme reste une forme). False si
        quelque chose a été modifié : c'est à refermer."""
        if self._before_direct is None:
            return False
        self.unchanged = True
        self._restore(self._before_direct)
        self.unchanged = False
        return True

    # -- objet changé en tracé le temps d'éditer ses nœuds

    @property
    def converted(self):
        """L'objet d'origine dont on édite les nœuds, tant que son tracé n'est pas modifié ; sinon None."""
        if self._converted is None:
            return None
        obj, path, _alone = self._converted
        if not any(current is path for current in self.objects):        # supprimé, groupé
            return None
        # Sans étape d'annulation, rien n'a changé. Sinon c'est peut-être un autre objet, ou son calque : le tracé
        # tranche.
        return obj if self._before_direct is not None or path.local_path() == obj.local_path() else None

    def _with_original(self):
        """Les objets, celui dont on édite les nœuds comme avant l'édition s'il n'est pas modifié."""
        original = self.converted
        if original is None:
            return list(self.objects)
        path = self._converted[1]
        # Son calque, son nom… ont pu changer pendant l'édition.
        original.__dict__.update({name: path.__dict__[name] for name in PLACEMENT_FIELDS if name in path.__dict__})
        return [original if obj is path else obj for obj in self.objects]

    def convert(self, obj, path):
        """`obj` laisse sa place à son tracé `path`, pour éditer ses nœuds. La première étape d'annulation garde
        l'objet d'origine ; sans modification, restore_converted le remet."""
        alone = self._before_direct is None
        if alone:
            self._before_direct = self._state()
        self._converted = (obj, path, alone)
        self._swap(obj, path)

    def restore_converted(self):
        """Nœuds quittés : l'objet d'origine reprend sa place si rien n'a été modifié. Le renvoie, ou None."""
        obj = self.converted
        if obj is not None:
            _obj, path, alone = self._converted
            self._with_original()               # reprend le calque, le nom… changés pendant l'édition
            self._swap(path, obj)
            if alone:
                self._before_direct = None
        self._converted = None
        return obj

    def _swap(self, old, new):
        order = [new if obj is old else obj for obj in self.objects]
        self.unchanged = True
        self.replace([old], [new])
        self.objects[:] = order
        self.order_changed.emit()
        self.unchanged = False

    def closed_objects(self):
        """Les objets comme si tout groupe ouvert était refermé : ce qui s'enregistre, se grave et s'exporte."""
        objects = self._with_original()
        for level in reversed(self.open_groups):
            objects, _group = _regrouped(objects, level)
        return objects

    def set_parameters(self, parameters):
        """Remplace les paramètres nommés (projet ouvert) ; une entrée qui n'est pas « nom: texte » est ignorée."""
        self.parameters = {str(k): str(v) for k, v in dict(parameters or {}).items() if str(k).isidentifier()}

    # -- guides

    def set_guides(self, guides):
        """Remplace les guides (projet ouvert) ; une entrée illisible est ignorée (vector/guide_lines.py)."""
        self.guides = [guide for guide in map(guide_lines.normalized, guides or []) if guide is not None]
        self.guides_changed.emit()

    def add_guide(self, orientation, value_mm):
        self.guides.append((orientation, float(value_mm)))
        self.guides_changed.emit()

    def set_guide(self, index, guide):
        """Remplace le guide `index` (-1 : en ajoute un) par `guide`, ("h", y), ("v", x) ou ("a", x, y, angle)."""
        guide = guide_lines.normalized(guide)
        if guide is None:
            return
        if index < 0:
            self.guides.append(guide)
        else:
            self.guides[index] = guide
        self.guides_changed.emit()

    def move_guide(self, index, value_mm):
        """Déplace un guide parallèlement : `value_mm` est sa nouvelle position (x ou y), ou un point (x, y)."""
        guide = self.guides[index]
        if isinstance(value_mm, tuple):
            self.guides[index] = guide_lines.moved_to(guide, value_mm)
        else:
            self.guides[index] = (guide[0], float(value_mm))
        self.guides_changed.emit()

    def remove_guide(self, index):
        del self.guides[index]
        self.guides_changed.emit()

    def notify_changed(self, objects):
        """Signale que `objects` ont été modifiés (les vues les redessinent)."""
        objects = list(objects)
        if objects:
            self.objects_changed.emit(objects)

    def object_by_id(self, obj_id):
        for obj in self.objects:
            if obj.id == obj_id:
                return obj
        return None

    # -- enregistrement

    def serialize(self, deferred=False):
        """Objets à enregistrer ; `deferred` : les longs calculs sont laissés au thread qui écrit
        (VectorObject.deferred_dict)."""
        return [o.deferred_dict() if deferred else o.to_dict() for o in self.closed_objects()]

    def _state(self):
        """Instantané pour Annuler : les objets et les groupes ouverts."""
        return [o.to_dict() for o in self._with_original()], [dict(level) for level in self.open_groups]

    def _take_state(self):
        """Instantané à ranger dans l'historique : pendant une ouverture directe, la première étape est l'état
        d'avant l'ouverture."""
        state, self._before_direct = self._before_direct or self._state(), None
        return state

    def load(self, data):
        """Remplace tous les objets (projet ouvert, « Tout supprimer »). Un objet
        illisible : l'erreur remonte, et le dessin en cours n'a pas changé."""
        objects = [VectorObject.from_dict(d) for d in (data or [])]
        self.objects, self.open_groups, self._before_direct, self._converted = objects, [], None, None
        self.objects_reset.emit()

    def _restore(self, snapshot):
        """Remplace tous les objets par un instantané ; un objet illisible est ignoré."""
        dicts, levels = snapshot
        self.objects, self.open_groups, self._before_direct = [], [dict(level) for level in levels], None
        self._converted = None
        for d in dicts:
            try:
                self.objects.append(VectorObject.from_dict(d))
            except Exception:
                log.warning("Annuler / refaire : objet illisible ignoré : %r", d, exc_info=True)
                continue
        self.objects_reset.emit()

    # -- annuler / refaire

    def push_snapshot(self):
        """À appeler AVANT toute action qui modifie les objets (ajout,
        suppression, déplacement, redimensionnement...), pour pouvoir revenir
        en arrière avec Annuler. Toute nouvelle action vide Refaire."""
        try:
            snapshot = self._take_state()
        except Exception:
            log.exception("Annuler : instantané impossible, étape non mémorisée")
            return
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > self.max_undo:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def drop_last_snapshot(self):
        """Oublie la dernière étape d'annulation (action abandonnée, ex. boîte
        de dialogue annulée après un aperçu)."""
        if self._undo_stack:
            self._undo_stack.pop()

    def clear_history(self):
        """Autre projet (ouvert, ou « Nouveau ») : Annuler ne ramène pas le dessin du précédent."""
        self._undo_stack.clear()
        self._redo_stack.clear()

    def can_undo(self):
        return bool(self._undo_stack)

    def can_redo(self):
        return bool(self._redo_stack)

    def undo(self):
        if not self._undo_stack:
            return False
        current = self._take_state()
        snapshot = self._undo_stack.pop()
        self._redo_stack.append(current)
        if len(self._redo_stack) > self.max_undo:
            self._redo_stack.pop(0)
        self._restore(snapshot)
        return True

    def redo(self):
        if not self._redo_stack:
            return False
        current = self._take_state()
        snapshot = self._redo_stack.pop()
        self._undo_stack.append(current)
        if len(self._undo_stack) > self.max_undo:
            self._undo_stack.pop(0)
        self._restore(snapshot)
        return True

    # -- copier / coller / dupliquer

    def copy(self, objects):
        """Copie les objets dans le presse-papiers de l'éditeur (rien si vide)."""
        if objects:
            self.clipboard = [o.to_dict() for o in objects]

    def has_clipboard(self):
        return bool(self.clipboard)

    def paste(self, offset_mm=PASTE_OFFSET_MM):
        """Ajoute une copie de chaque objet copié, décalée de `offset_mm` (0 : sur place) ; renvoie les objets
        ajoutés (un objet illisible est ignoré)."""
        pasted = []
        for d in self.clipboard or []:
            try:
                clone = clone_object(d, offset_mm)
            except Exception:
                log.warning("Coller : objet illisible ignoré : %r", d, exc_info=True)
                continue
            pasted.append(self.add(clone))
        return pasted

    def duplicate(self, objects):
        """Ajoute une copie décalée de chaque objet ; renvoie les copies."""
        return [self.add(clone_object(obj)) for obj in objects]
