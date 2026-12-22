"""Export du dessin de l'éditeur vectoriel en SVG ou en DXF (Fichier › Exporter le dessin vectoriel).

La mise en forme des fichiers est dans vector/export.py (sans Qt) ; ici on rassemble ce qui sera gravé ou
découpé, on demande où l'enregistrer et on écrit :

    exporter = VectorExporter(editor)        # editor.exporter
    exporter.export("svg")                   # ou "dxf" ; renvoie le chemin enregistré, ou "" si rien n'a été écrit

Ce qui part dans le fichier est ce que le G-Code gravera : les objets des calques actifs, chacun dans la couleur de
son calque (un groupe booléen donne son tracé résultant). Le SVG garde l'arbre du dessin (groupes, noms, ordre) ;
le DXF range les tracés par calque. Les objets sur le calque « Ignoré » et ceux d'un calque
désactivé n'y sont pas ; un objet masqué par l'œil, lui, y est (il reste gravé). Les images gravées (raster)
ne sont pas exportées : le fichier est vectoriel, et l'utilisateur en est prévenu.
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
    """Couleur d'un calque dans le fichier : la sienne si LSP la relit comme le même rôle (le rouge de la découpe,
    le vert du marquage), sinon la couleur conventionnelle de son mode. Le bleu du calque Gravure, par exemple,
    serait réimporté en découpe (une teinte inconnue va au calque par défaut) : il sort en noir."""
    role, conventional = MODE_COLORS.get(layer.mode, (None, "#000000"))
    return layer.color if color_role(layer.color) == role else conventional


def path_to_subpaths(path):
    """Sous-tracés d'un QPainterPath, en segments neutres ("M", x, y) / ("L", x, y) / ("C", x1, y1, x2, y2, x, y).
    Les courbes de Bézier restent des courbes ; un sous-tracé réduit à un point est écarté."""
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
    """(calques à exporter, nombre d'images raster laissées de côté). Un calque garde sa place et son nom, sa
    couleur s'il en a une que LSP relit (voir export_color) ; les calques désactivés ou vides ne sont pas dans
    le résultat."""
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
    """(arbre du dessin pour le SVG : ExportShape et ExportGroup dans l'ordre des objets, nombre d'images raster
    laissées de côté). Mêmes tracés que collect_layers ; un simple groupe reste un groupe (vide : omis), un groupe
    booléen donne son tracé résultant."""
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
    """`editor` : VectorEditorController (document, calques, machine, boîtes de dialogue)."""

    def __init__(self, editor):
        self.editor = editor

    def export(self, kind):
        """Enregistre le dessin en `kind` (« svg » ou « dxf ») dans un fichier choisi par l'utilisateur."""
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
