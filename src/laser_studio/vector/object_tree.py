"""Tree of the drawing objects, without Qt: the objects at the top of the stack and, in each group (GroupObject,
`children` attribute), its objects, nested at will. Find the groups containing an object, recompute them after a
change to one of their objects, remove an object from its group.

    chain = ancestors(document.objects, obj)       # [top group, …, direct group of obj]
    top = refresh_ancestors(document.objects, obj)  # object at the top of the stack to redraw
    remove_from_group(document.objects, obj)        # (modified top object, or emptied object to remove)
"""


def ancestors(objects, target):
    """Groups containing `target`, from the top of the stack down to its direct group; [] if `target` is itself at
    the top of the stack (or absent).

    Args:
        objects: objects of the document.
        target: object sought.

    Returns:
        The list of groups.
    """
    def search(level, chain):
        for obj in level:
            if obj is target:
                return chain
            children = getattr(obj, "children", None)
            if children is not None:
                found = search(children, chain + [obj])
                if found is not None:
                    return found
        return None
    return search(objects, []) or []


def refresh_ancestors(objects, obj):
    """Recompute the groups containing `obj` (layer, path, ignored objects), from the closest to the highest; return
    the object at the top of the stack containing it (itself if it is at the top).

    Args:
        objects: objects of the document.
        obj: modified object.

    Returns:
        The top object.
    """
    chain = ancestors(objects, obj)
    for group in reversed(chain):
        group.child_ignored_changed()
    return chain[0] if chain else obj


def remove_from_group(objects, obj):
    """Remove `obj` from its group; an emptied group is in turn removed from its own group. Return (modified object
    at the top of the stack, None), or (None, top object to remove from the document) when the whole top group
    has emptied. `obj` must be in a group (see ancestors).

    Args:
        objects: objects of the document.
        obj: object in a group.

    Returns:
        (top object, None) or (None, object to remove).
    """
    chain = ancestors(objects, obj)
    target = obj
    for level in range(len(chain) - 1, -1, -1):
        parent = chain[level]
        parent.children = [child for child in parent.children if child is not target]
        parent.child_ignored_changed()
        if parent.children:
            for upper in reversed(chain[:level]):
                upper.child_ignored_changed()
            return chain[0], None
        target = parent
    return None, target
