"""Export du dessin de l'éditeur vectoriel en SVG ou en DXF (Fichier › Exporter le dessin vectoriel).

La mise en forme des fichiers est dans vector/export.py (sans Qt) ; ici on rassemble ce qui sera gravé ou
découpé, on demande où l'enregistrer et on écrit :

    exporter = VectorExporter(editor)        # editor.exporter
    exporter.export("svg")                   # ou "dxf" ; renvoie le chemin enregistré, ou "" si rien n'a été écrit

Ce qui part dans le fichier est ce que le G-Code gravera : les objets des calques actifs, chacun sur son calque
(un groupe booléen donne son tracé résultant). Les objets sur le calque « Ignoré » et ceux d'un calque
désactivé n'y sont pas ; un objet masqué par l'œil, lui, y est (il reste gravé). Les images gravées (raster)
ne sont pas exportées : le fichier est vectoriel, et l'utilisateur en est prévenu.
"""
import os

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import tr
from laser_studio.models.layers import MODE_CUT, MODE_FILL, MODE_MARK, MODE_PERF
from laser_studio.vector import export
from laser_studio.vector.svg_import import ROLE_CUT, ROLE_ENGRAVE, ROLE_MARK
from laser_studio.vector.svg_tree_import import color_role

log = get_logger()

# Format -> (fonction d'écriture, filtre de la boîte d'enregistrement).
FORMATS = {
    "svg": (export.svg_text, "SVG (*.svg)"),
    "dxf": (export.dxf_text, "DXF (*.dxf)"),
}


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


class VectorExporter:
    """`editor` : VectorEditorController (document, calques, machine, boîtes de dialogue)."""

    def __init__(self, editor):
        self.editor = editor

    def export(self, kind):
        """Enregistre le dessin en `kind` (« svg » ou « dxf ») dans un fichier choisi par l'utilisateur."""
        editor = self.editor
        write, file_filter = FORMATS[kind]
        layers, skipped_rasters = collect_layers(editor.document.closed_objects(), editor.layers)
        if not layers:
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
            text = write(layers, editor.machine.bed_w, editor.machine.bed_h, **title)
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
