"""Files exported by Stencil Studio: arrangement of the objects into the LSP layers according to the original DXF
layer / SVG group.

    stats = route_objects(objects, layers_model, default_id, focal=machine.focal)
    status.emit(import_summary("motif.svg", stats))

Routing (name of the DXF layer or SVG group, in `obj.source_tag`):
  CUT      -> layer in Cutting mode
  FRAME    -> layer in Marking mode (preferably a name containing "cadr")
  ENGRAVE  -> layer in Filled engraving mode
  LAYER_n  -> LSP layer dedicated to the plate n (created if needed), Cutting mode

The import itself (reading the file, adding to the editor, fallback) is done by
VectorImporter.import_stencil_export.
"""
import os
import re
import tempfile
import unicodedata

from laser_studio.i18n import tr
from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL, MODE_MARK
from laser_studio.models.layers import DEFAULT_LAYER_COLORS, LaserLayer

_LAYER_N_RE = re.compile(r"^layer[_\s-]*(\d+)$", re.IGNORECASE)
_MODE_OF_KIND = {"cut": MODE_CUT, "mark": MODE_MARK, "engrave": MODE_FILL}
_LABEL_OF_KIND = {"cut": "layers.mode.cut", "mark": "layers.mode.mark", "engrave": "layers.mode.fill"}
# Groupe d'une plaque dans l'export SVG de Stencil : <g id="LAYER_n" … stroke="#rrggbb" …>.
_LAYER_COLOR = re.compile(r'<g\s[^>]*?id="LAYER_(\d+)"[^>]*?\sstroke="(#[0-9a-fA-F]{6})"')
_LAYER_STROKE = re.compile(r'(<g\s[^>]*?id="LAYER_\d+"[^>]*?\sstroke=")#[0-9a-fA-F]{6}')
# Réglages d'une plaque créée sans calque Découpe à imiter : valeurs « découpe » de LayersModel.
DEFAULT_CUT_SETTINGS = (90.0, 250, 1)
# Pas de remplissage d'une plaque sans focale connue ni calque lié à la focale.
DEFAULT_LINE_INTERVAL = 0.10


def _norm(s):
    return unicodedata.normalize("NFD", str(s or "").lower()).encode("ascii", "ignore").decode()


def kind_for_layer_name(name):
    """('cut' | 'mark' | 'engrave' | 'multi', detail): detail = plate number for 'multi', otherwise None.

    Args:
        name: name of the layer in the file.

    Returns:
        The pair (kind, plate number or None).
    """
    n = _norm(name).strip()
    if not n:
        return "cut", None
    if n in ("frame", "cadrage", "mark", "marquage", "contour"):
        return "mark", None
    if n in ("engrave", "gravure", "fill", "rempli"):
        return "engrave", None
    m = _LAYER_N_RE.match(n.replace(" ", ""))
    if m:
        return "multi", int(m.group(1))
    if n.startswith("layer"):
        digits = "".join(ch for ch in n if ch.isdigit())
        if digits:
            return "multi", int(digits)
    return "cut", None


def pick_layer(layers, kind):
    """First LSP layer matching `kind` ('cut' | 'mark' | 'engrave'), or None.

    Args:
        layers: layers of the application.
        kind: "cut", "mark" or "engrave".

    Returns:
        The layer, or None.
    """
    cands = [layer for layer in layers if layer.mode == _MODE_OF_KIND[kind]]
    if kind == "mark":
        named = [layer for layer in cands if "cadr" in _norm(layer.name)]
        cands = named or cands
    return cands[0] if cands else None


def layer_key_from_source_tag(tag):
    """Logical layer name from source_tag (dxf:CUT, svg:FRAME, CUT…).

    Args:
        tag: source tag of an imported object.

    Returns:
        The layer name.
    """
    tag = str(tag or "")
    if ":" in tag:
        prefix, name = tag.split(":", 1)
        if prefix.lower() in ("dxf", "svg", "g"):
            return name.strip() or tag
    return tag.strip()


def ensure_multi_layer(layers_model, index, focal=None, color=None):
    """LSP layer of the plate `index` of a multilayer (LAYER_n), created if missing.

    Power, speed and passes: those of the first Cutting layer (typical cutting values otherwise). No fill: the
    focal of the machine, link to the focal enabled (like "+ Layer"); failing that that of a layer already linked
    to the focal, otherwise 0.10 mm. Colour: `color` (that of the plate in Stencil), otherwise a colour of the
    palette. The created layer is ephemeral (never remembered in the machine profile).

    Args:
        layers_model: layer model.
        index: number of the plate.
        focal: focal of the machine, or None.
        color: colour of the layer, None for one of the palette.

    Returns:
        The layer.
    """
    name = f"LAYER_{index}"
    for layer in layers_model.layers:
        if _norm(layer.name) == _norm(name):
            return layer
    ref = pick_layer(layers_model.layers, "cut")
    power, speed, passes = (ref.power, ref.speed, ref.passes) if ref is not None else DEFAULT_CUT_SETTINGS
    if focal is not None and focal > 0:
        line_interval, linked = focal, True
    else:
        source = next((layer for layer in layers_model.layers
                       if layer.line_interval_linked and layer.line_interval > 0), None)
        line_interval, linked = (source.line_interval, True) if source else (DEFAULT_LINE_INTERVAL, False)
    layer = LaserLayer(name=name, color=color or DEFAULT_LAYER_COLORS[(index - 1) % len(DEFAULT_LAYER_COLORS)],
                       mode=MODE_CUT, power=power, speed=speed, passes=passes,
                       line_interval=line_interval, line_interval_linked=linked, ephemeral=True)
    return layers_model.append_layer(layer)


def route_tree(objects, layers_model, default_id, focal=None, colors=None):
    """Like route_objects, for the tree of an imported SVG (vector/svg_tree_import.py): each path is stored
    according to the name of its closest group (CUT, FRAME, ENGRAVE, LAYER_n), then each group takes the layer of
    its objects. Objects hidden in the file ("Ignored" layer) stay there.

    Args:
        objects: tree of imported objects.
        layers_model: layer model.
        default_id: identifier of the default layer.
        focal: focal of the machine, or None.
        colors: colours of the plates by number, or None.

    Returns:
        The statistics, as returned by route_objects().
    """
    leaves, groups = [], []

    def collect(obj, group_name):
        children = getattr(obj, "children", None)
        if children is None:
            if not obj.is_ignored():
                obj.source_tag = f"svg:{group_name}"
                leaves.append(obj)
            return
        groups.append(obj)
        # Une Différence (gravure creusée par du blanc) porte le nom de sa forme, pas celui d'un calque.
        name = group_name if obj.is_boolean() else (getattr(obj, "name", "") or "").strip() or group_name
        for child in children:
            collect(child, name)

    for obj in objects:
        collect(obj, "")
    stats = route_objects(leaves, layers_model, default_id, focal, colors)
    for group in reversed(groups):          # les sous-groupes d'abord, puis ceux qui les contiennent
        group.child_ignored_changed()
    return stats


def route_objects(objects, layers_model, default_id, focal=None, colors=None):
    """Set obj.layer_id according to obj.source_tag (`colors`: {n: colour} of the LAYER_n plates, see
    svg_layer_colors). Return the statistics: {"counts": {cut, mark, engrave, multi}, "missing_modes": [...],
    "multi_created": [names]}.

    Args:
        objects: imported objects.
        layers_model: layer model.
        default_id: identifier of the default layer.
        focal: focal of the machine, or None.
        colors: colours of the plates by number, or None.

    Returns:
        The statistics with `counts`, `missing_modes` and `multi_created`.
    """
    counts = {"cut": 0, "mark": 0, "engrave": 0, "multi": 0}
    missing = set()
    multi_created = []
    cache = {}
    for obj in objects:
        kind, detail = kind_for_layer_name(layer_key_from_source_tag(getattr(obj, "source_tag", "")))
        if kind == "multi":
            key = ("multi", detail)
            if key not in cache:
                before = {layer.id for layer in layers_model.layers}
                cache[key] = ensure_multi_layer(layers_model, detail or 1, focal, (colors or {}).get(detail or 1))
                if cache[key].id not in before:
                    multi_created.append(cache[key].name)
            obj.layer_id = cache[key].id
            counts["multi"] += 1
            continue
        if kind not in cache:
            cache[kind] = pick_layer(layers_model.layers, kind)
            if cache[kind] is None:
                missing.add(kind)
        obj.layer_id = cache[kind].id if cache[kind] is not None else default_id
        counts[kind] += 1
    return {"counts": counts, "missing_modes": sorted(missing), "multi_created": multi_created}


def svg_layer_colors(path):
    """Colour of each plate of an SVG export of Stencil Studio: {n: "#rrggbb"} read on the groups <g id="LAYER_n"
    stroke="…">. Empty if the file is unreadable or has none.

    Args:
        path: path of the SVG export.

    Returns:
        Colour by plate number.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return {}
    return {int(n): color.lower() for n, color in _LAYER_COLOR.findall(text)}


def neutral_plate_strokes(path):
    """Temporary copy of the SVG export `path` where the LAYER_n plates have a black stroke, or None if it has none.
    Their colour (Stencil eyedropper) is used for the layer (svg_layer_colors); read as is, a light plate (beige,
    white, yellow) would be taken for white, which hollows out the engraving, and would disappear.

    Args:
        path: path of the SVG export.

    Returns:
        The path of the copy, or None.
    """
    try:
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
    except (OSError, UnicodeDecodeError):
        return None
    neutral, count = _LAYER_STROKE.subn(r"\g<1>#000000", text)
    if not count:
        return None
    handle, copy = tempfile.mkstemp(prefix="stencil_plates_", suffix=".svg")
    with os.fdopen(handle, "w", encoding="utf-8") as out:
        out.write(neutral)
    return copy


def import_summary(path, stats):
    """Status bar message after the import of `path` (stats of route_objects, or None).

    Args:
        path: imported file.
        stats: routing statistics, or None.

    Returns:
        The message.
    """
    name = os.path.basename(path)
    if not stats:
        return tr("stencil.imported").format(name=name)
    counts = stats.get("counts") or {}
    parts = [tr(f"stencil.count_{kind}").format(n=counts[kind])
             for kind in ("cut", "mark", "engrave", "multi") if counts.get(kind)]
    message = tr("stencil.imported_detail").format(detail=", ".join(parts) or tr("stencil.objects"), name=name)
    missing = stats.get("missing_modes") or []
    if missing:
        message += tr("stencil.missing_layers").format(modes=", ".join(tr(_LABEL_OF_KIND[m]) for m in missing))
    created = stats.get("multi_created") or []
    if created:
        message += tr("stencil.created_layers").format(names=", ".join(created))
    return message


def remove_temporary_export(path):
    """Delete the exported file if it is in a temporary folder (download from the Studio page).

    Args:
        path: path of the exported file.
    """
    norm = path.replace("\\", "/").lower()
    if ("/tmp" in norm or "temp" in norm or "stencil" in norm) and os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass
