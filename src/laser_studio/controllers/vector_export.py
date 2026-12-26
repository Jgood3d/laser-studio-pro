"""Export of the drawing of the vector editor as SVG or DXF (File › Export the vector drawing).

The formatting of the files is in vector/export.py (without Qt); here what will be engraved or cut is gathered,
where to save it is asked and it is written:

    exporter = VectorExporter(editor)        # editor.exporter
    exporter.export("svg")                   # or "dxf"; returns the saved path, or "" if nothing was written

What goes into the file is what the G-Code will engrave: the objects of the active layers, each in the colour of
its layer (a boolean group gives its resulting path). The SVG keeps the tree of the drawing (groups, names,
order); the DXF sorts paths by layer. Objects on the "Ignored" layer and those of a disabled layer are not there;
an object hidden with the eye is (it is still engraved). Engraved images (raster) are not exported: the file is
vector, and the user is warned.
"""
import os

from PyQt6.QtGui import QTransform

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.models.layers import MODE_CUT, MODE_FILL, MODE_MARK, MODE_PERF
from laser_studio.models.vector_objects import GroupObject
from laser_studio.vector import export
from laser_studio.vector.svg_import import ROLE_CUT, ROLE_ENGRAVE, ROLE_MARK
from laser_studio.vector.svg_tree_import import color_role

log = get_logger()



# Mode du calque -> (rôle que l'import SVG de LSP relit d'une couleur, couleur conventionnelle de ce rôle :
# noir = gravure, rouge = découpe, vert = marquage, comme dans la plupart des logiciels de laser).
MODE_COLORS = {
    MODE_FILL: (ROLE_ENGRAVE, "#000000"),
    MODE_CUT: (ROLE_CUT, "#ff0000"),
    MODE_MARK: (ROLE_MARK, "#00ff00"),
    MODE_PERF: (ROLE_CUT, "#ff0000"),
}


def export_color(layer):
    """Colour of a layer in the file: its own if LSP reads it back as the same role (red for cutting, green for
    marking), otherwise the conventional colour of its mode. The blue of the Engraving layer, for instance, would
    be imported back as cutting (an unknown hue goes to the default layer): it comes out black.

    Args:
        layer: layer to export.

    Returns:
        The colour as a hexadecimal string.
    """
    role, conventional = MODE_COLORS.get(layer.mode, (None, "#000000"))
    return layer.color if color_role(layer.color) == role else conventional


def path_to_subpaths(path):
    """Subpaths of a QPainterPath, as neutral segments ("M", x, y) / ("L", x, y) / ("C", x1, y1, x2, y2, x, y).
    Bézier curves stay curves; a subpath reduced to a point is discarded.

    Args:
        path: QPainterPath to convert.

    Returns:
        The subpaths, each a list of segments.
    """
    subpaths, current = [], None
    index, count = 0, path.elementCount()
    while index < count:
        element = path.elementAt(index)
        if element.isMoveTo():
            current = [("M", element.x, element.y)]
            subpaths.append(current)
        elif element.isLineTo() and current is not None:
            current.append(("L", element.x, element.y))
        elif element.isCurveTo() and current is not None and index + 2 < count:
            # Un CurveTo est suivi de deux éléments de données : le second point de contrôle, puis l'arrivée.
            control, end = path.elementAt(index + 1), path.elementAt(index + 2)
            current.append(("C", element.x, element.y, control.x, control.y, end.x, end.y))
            index += 2
        index += 1
    return [subpath for subpath in subpaths if len(subpath) >= 2]


def collect_layers(objects, layers):
    """(layers to export, number of raster images left aside). A layer keeps its place and name, its colour if it
    has one which LSP reads back (see export_color); disabled or empty layers are not in the result.

    Args:
        objects: objects of the drawing.
        layers: layer model.

    Returns:
        The pair (layers with shapes, number of raster images skipped).
    """
    by_id = {layer.id: export.ExportLayer(layer.name, export_color(layer), layer.mode == MODE_FILL)
             for layer in layers.layers if layer.enabled}
    skipped_rasters = 0
    for obj in objects:
        if obj.is_ignored():
            continue
        skipped_rasters += len(obj.raster_parts())
        for layer_id, path in obj.engraving_parts():
            target = by_id.get(layer_id)
            subpaths = path_to_subpaths(path) if target is not None else []
            if subpaths:
                target.shapes.append(subpaths)
    ordered = [by_id[layer.id] for layer in layers.layers if layer.id in by_id]
    return [layer for layer in ordered if layer.shapes], skipped_rasters


def collect_tree(objects, layers):
    """(tree of the drawing for the SVG: ExportShape and ExportGroup in the order of the objects, number of raster
    images left aside). Same paths as collect_layers; a plain group stays a group (empty: omitted), a boolean
    group gives its resulting path.

    Args:
        objects: objects of the drawing.
        layers: layer model.

    Returns:
        The pair (tree of shapes and groups, number of raster images skipped).
    """
    paints = {layer.id: (export_color(layer), layer.mode == MODE_FILL) for layer in layers.layers if layer.enabled}

    def items(obj, outer):
        if obj.is_ignored():
            return []
        if isinstance(obj, GroupObject) and not obj.is_boolean() and not obj.is_construction():
            # Les objets d'un groupe sont gardés à leur place du groupement : placement() les y ramène.
            inner = obj.placement() * outer
            content = [item for child in obj.children for item in items(child, inner)]
            return [export.ExportGroup(obj.name, content)] if content else []
        shapes = []
        for layer_id, path in obj.engraving_parts():
            subpaths = path_to_subpaths(outer.map(path)) if layer_id in paints else []
            if subpaths:
                shapes.append(export.ExportShape(*paints[layer_id], subpaths))
        return shapes

    tree, skipped_rasters = [], 0
    for obj in objects:
        if not obj.is_ignored():
            skipped_rasters += len(obj.raster_parts())
        tree.extend(items(obj, QTransform()))
    return tree, skipped_rasters


# Format -> (contenu du dessin, fonction d'écriture, filtre de la boîte d'enregistrement).
FORMATS = {
    "svg": (collect_tree, export.svg_text, "SVG (*.svg)"),
    "dxf": (collect_layers, export.dxf_text, "DXF (*.dxf)"),
}


class VectorExporter:
    """`editor`: VectorEditorController (document, layers, machine, dialog boxes)."""

    def __init__(self, editor):
        self.editor = editor

    def export(self, kind):
        """Save the drawing as `kind` ("svg" or "dxf") into a file chosen by the user.

        Args:
            kind: "svg" or "dxf".

        Returns:
            The path of the file, empty if nothing was written.
        """
        editor = self.editor
        collect, write, file_filter = FORMATS[kind]
        content, skipped_rasters = collect(editor.document.closed_objects(), editor.layers)
        if not content:
            editor.dialogs.info(tr("vector.export_empty_title"), tr("vector.export_empty"))
            return ""
        path = editor.dialogs.save_file(
            tr("vector.export_title").format(format=kind.upper()), f"{tr('vector.export_default_name')}.{kind}",
            file_filter)
        if not path:
            return ""
        if not path.lower().endswith(f".{kind}"):
            path += f".{kind}"
        try:
            # SVG : le nom du fichier devient le titre du document (<title>) ; le DXF R12 n'en a pas.
            title = {"title": os.path.splitext(os.path.basename(path))[0]} if kind == "svg" else {}
            text = write(content, editor.machine.bed_w, editor.machine.bed_h, **title)
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
        except Exception as e:  # disque plein, dossier protégé… : on le dit, le dessin n'est pas touché
            log.exception("export du dessin vectoriel")
            editor.dialogs.error(tr("vector.export_error_title"), tr("vector.export_error").format(error=e))
            return ""
        message = tr("vector.export_success").format(path=path)
        if skipped_rasters:
            message += "\n\n" + tr("vector.export_rasters_skipped").format(n=skipped_rasters)
        editor.dialogs.notify(message)
        return path
