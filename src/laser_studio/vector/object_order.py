"""Engraving in the order of the "Objets" list of the editor (GrblConfig.object_order), without Qt: the object at the
top of the list is done first, whatever its layer.

    layers_data = extract_vector_layer_data(objects, layers, by_object=True)
    for step in object_steps(layers_data, {0, 4}):          # objects 0 and 4 carry images
        step.images, step.layers_data                       # images of the step, then its layers

Objects are numbered from the bottom of the list (order of the document): the highest number goes first. A group is
one object: inside it, the usual order applies (order of the layers, safe cutting order).

A contour is a hole or a part according to the contours around it, which may belong to other objects: kerf, tabs and
lead arcs are therefore computed on the whole layer (LayerContours), shared by the steps.
"""
from dataclasses import dataclass, field

from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL
from laser_studio.vector.contour import is_closed
from laser_studio.vector.kerf import compensate_kerf
from laser_studio.vector.lead import lead_context
from laser_studio.vector.order import groups_overlap, nesting_depths
from laser_studio.vector.plate_shapes import point_in_polygon


class LayerContours:
    """All the contours of a layer, for the steps which each cut a part of them."""

    def __init__(self, polygons):
        self.polygons = list(polygons)
        self._shifted = None
        self._depths = None
        self._leads = None

    def compensated(self, polygons, kerf_mm):
        """Kerf compensation of some contours of the layer, holes recognised on the whole layer.

        Args:
            polygons: contours of the step, taken from `self.polygons`.
            kerf_mm: kerf width in mm, the same for every step of the layer.

        Returns:
            (paths, offset contours, contours left unchanged for lack of room), as vector.kerf.compensate_kerf.
        """
        if self._shifted is None:
            before = self.polygons
            self.polygons = compensate_kerf(before, kerf_mm)[0]
            # `before` is kept with its contours: their identifiers stay valid.
            self._shifted = (before, {id(old): new for old, new in zip(before, self.polygons)})
        paths = [self._shifted[1][id(poly)] for poly in polygons]
        done = sum(new is not old for old, new in zip(polygons, paths))
        return paths, done, sum(is_closed(poly) for poly in polygons) - done

    def depths(self, polygons):
        """Nesting depths of some contours, among all those of the layer.

        Args:
            polygons: contours taken from `self.polygons` (compensated or not).

        Returns:
            One depth per contour.
        """
        if self._depths is None:
            self._depths = {id(p): depth for p, depth in zip(self.polygons, nesting_depths(self.polygons))}
        return [self._depths[id(poly)] for poly in polygons]

    def leads(self):
        """Context of the lead arcs (vector.lead.lead_context) on the whole layer."""
        if self._leads is None:
            self._leads = lead_context(self.polygons)
        return self._leads


@dataclass
class Step:
    """One step of the job: `images` (numbers of the objects whose images are engraved first), then `layers_data`
    (see gcode.vector), empty for an image alone."""
    images: list = field(default_factory=list)
    layers_data: dict = field(default_factory=dict)


def _joins(previous, layers_data):
    """True if two neighbouring steps are filled engravings of the same layer which overlap: engraved together, their
    overlap is burnt only once."""
    if len(previous.layers_data) != 1 or previous.layers_data.keys() != layers_data.keys():
        return False
    (one,), (other,) = previous.layers_data.values(), layers_data.values()
    if one["layer"]["mode"] != MODE_FILL:
        return False
    return any(groups_overlap(a, b) for a in one["polygon_groups"] for b in other["polygon_groups"])


def object_steps(layers_data, images=()):
    """Steps of the job, from the top of the list to the bottom.

    Args:
        layers_data: {id: {"layer", "polygons", "polygon_groups", "group_objects"}}, extracted with `by_object=True`.
        images: numbers of the objects which carry images.

    Returns:
        The `Step` list, in execution order.
    """
    by_object = {number: {} for number in images}
    for layer_id, data in layers_data.items():
        whole = LayerContours(data["polygons"]) if data["layer"]["mode"] == MODE_CUT else None
        owner = {id(poly): number for group, number in zip(data["polygon_groups"], data["group_objects"])
                 for poly in group}

        def layer_of(number, _id=layer_id, _data=data, _whole=whole):
            return by_object.setdefault(number, {}).setdefault(
                _id, {**_data, "polygons": [], "polygon_groups": [], "whole_layer": _whole})

        for group, number in zip(data["polygon_groups"], data["group_objects"]):
            layer_of(number)["polygon_groups"].append(group)
        for poly in data["polygons"]:                       # order already shortened, kept inside each object
            layer_of(owner[id(poly)])["polygons"].append(poly)
    steps = []
    for number in sorted(by_object, reverse=True):
        # Layers in their usual order, whatever the object met first.
        own = {layer_id: by_object[number][layer_id] for layer_id in layers_data if layer_id in by_object[number]}
        if number not in images and steps and _joins(steps[-1], own):
            (into,), (added,) = steps[-1].layers_data.values(), own.values()
            into["polygons"] += added["polygons"]
            into["polygon_groups"] += added["polygon_groups"]
            continue
        steps.append(Step([number] if number in images else [], own))
    return steps


def loose_objects(layers_data, images=()):
    """Objects done after the part around them has been cut: the part may have moved or dropped meanwhile.

    Args:
        layers_data: layers extracted with `by_object=True`.
        images: [(object number, (x, y) centre of the image in mm)].

    Returns:
        Set of the numbers of these objects.
    """
    parts, items = [], [(number, centre) for number, centre in images]
    for data in layers_data.values():
        for group, number in zip(data["polygon_groups"], data["group_objects"]):
            for poly in group:
                items.append((number, poly[0]))
                if data["layer"]["mode"] == MODE_CUT and len(poly) >= 3 and is_closed(poly):
                    xs, ys = zip(*poly)
                    parts.append((number, min(xs), min(ys), max(xs), max(ys), poly))
    # Highest number first: what is inside a part and has a lower number comes after its cut.
    return {number for number, (x, y) in items
            if any(cut > number and x0 < x < x1 and y0 < y < y1 and point_in_polygon(x, y, poly)
                   for cut, x0, y0, x1, y1, poly in parts)}
