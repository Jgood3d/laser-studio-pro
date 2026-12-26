"""Import d'un dessin dans l'éditeur vectoriel : SVG ou DXF choisi ou déposé, image (un objet image du canevas,
avec ses propres réglages), export de Stencil Studio (objets rangés dans les calques d'après leur calque
d'origine). La lecture est dans vector/ (svg_tree_import, dxf,
importers), le placement du dessin par VectorEditorController.import_objects.

    importer = VectorImporter(editor)        # editor.importer
    importer.open_dialog()                   # « Importer SVG / DXF »
    importer.import_file(path)               # glisser-déposer
    importer.import_stencil_export(path)     # signal export_ready de Stencil Studio
"""
import io
import os
from collections import Counter

import numpy as np

from laser_studio.image.size import open_grayscale_image
from laser_studio.controllers.image_object_actions import remembered_algorithm
from laser_studio.controllers.stencil_import import (
    import_summary, neutral_plate_strokes, remove_temporary_export, route_objects, route_tree, svg_layer_colors,
)
from laser_studio.gcode.raster_objects import encode_image
from laser_studio.i18n import tr
from laser_studio.image.resolution import focal_to_lmm
from laser_studio.image.size import natural_size_mm
from laser_studio.models.image_materials import NEUTRAL, project_material_fields
from laser_studio.models.vector_objects import RasterObject
from laser_studio.vector import dxf as dxf_import
from laser_studio.vector.importers import dxf_to_objects
from laser_studio.vector.svg_tree_import import import_svg_tree, svg_tree_counts

# Images ouvertes comme objet image du canevas (les autres fichiers : SVG ou DXF).
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff")


class VectorImporter:
    """`editor` : VectorEditorController (calques, machine, boîtes de dialogue, placement, barre d'état)."""

    def __init__(self, editor):
        self.editor = editor

    def open_dialog(self):
        """Importe un SVG ou un DXF choisi par l'utilisateur. Le dessin arrive groupé (un objet, ou un par calque
        DXF) : on le manipule d'un bloc ; clic droit › Dégrouper pour séparer les tracés."""
        editor = self.editor
        if not editor.require_layers():
            return
        path = editor.dialogs.open_file(tr("vector.import_title"), tr("vector.import_filter"))
        if path:
            self.import_file(path)

    def import_file(self, path):
        """Importe le fichier SVG, DXF ou image `path` (aussi appelé par le glisser-déposer)."""
        editor = self.editor
        if not editor.require_layers():
            return
        if path.lower().endswith(IMAGE_EXTENSIONS):
            self.import_image(path)
            return
        layers = editor.layers
        default_layer = layers.default_svg_layer()
        if path.lower().endswith(".dxf"):
            self._import_dxf(path, default_layer)
            return
        skipped = Counter()
        try:
            # Calques et groupes du fichier gardés ; calque de chaque objet d'après sa couleur ; ce qui est
            # masqué dans le fichier arrive sur le calque « Ignoré » (vector/svg_tree_import.py).
            objects = import_svg_tree(path, lambda role: layers.layer_for_role(role).id if role
                                      else default_layer.id, editor.machine.bed_h, skipped=skipped)
        except Exception as e:
            editor.dialogs.error(tr("vector.svg_error_title"), tr("vector.svg_error").format(error=e))
            return
        left_out = ", ".join(tr(f"vector.svg_skip.{kind}").format(n=n) for kind, n in sorted(skipped.items()) if n)
        warning = tr("vector.svg_skipped").format(skipped=left_out) if left_out else ""
        if not objects or all(obj.is_ignored() for obj in objects):
            editor.dialogs.info(tr("vector.svg_empty_title"), "\n\n".join(filter(None, (tr("vector.svg_empty"),
                                                                                       warning))))
            return
        if not editor.import_objects(objects):
            return
        counts = svg_tree_counts(objects, layers)
        message = tr("vector.svg_tree_success").format(**counts)
        if counts["hidden"]:
            message += "\n" + tr("vector.svg_tree_hidden").format(**counts)
        editor.dialogs.notify(message)
        if warning:
            # Une partie du dessin manque : une fenêtre, pas seulement la barre d'état.
            editor.dialogs.warning(tr("vector.svg_empty_title"), warning)

    def import_image(self, path):
        """Image `path` comme objet image du canevas : à sa taille d'origine (d'après sa résolution, 96 DPI à
        défaut), réduite pour tenir sur le plateau, sur le calque de gravure, réglages photo neutres. Renvoie
        l'objet, ou None (fichier illisible, ou placement annulé)."""
        editor = self.editor
        try:
            gray, dpi = open_grayscale_image(path)
        except Exception as e:
            editor.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return None
        obj, used_dpi, shrunk = self._image_object(gray, dpi, os.path.basename(path))
        w_mm, h_mm = obj.width_mm, obj.height_mm
        if not editor.import_objects([obj]):
            return None
        # Barre d'état : nom du fichier, taille d'origine (et si elle a été réduite au plateau).
        if shrunk:
            full_w, full_h, _, _ = natural_size_mm(*gray.size, dpi)
            size = tr("image.natural_size_fit").format(w=w_mm, h=h_mm, ow=full_w, oh=full_h, dpi=used_dpi)
        else:
            size = tr("image.natural_size").format(w=w_mm, h=h_mm, dpi=used_dpi)
        editor.status.emit(f"{tr('image.loaded').format(path=os.path.basename(path))} — {size}")
        return obj

    def image_file_object(self, path):
        """Objet image du fichier `path`, fait comme import_image mais pas encore posé (un outil le pose avec ses
        pièces : ToolContext.image_object). None si le fichier est illisible (l'erreur est affichée)."""
        try:
            gray, dpi = open_grayscale_image(path)
        except Exception as e:
            self.editor.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return None
        return self._image_object(gray, dpi, os.path.basename(path))[0]

    def _image_object(self, gray, dpi, name):
        """Objet image d'une image en niveaux de gris (PIL) : taille d'origine réduite au plateau, calque de
        gravure, dernier algorithme choisi, résolution calée sur la focale, préréglage proposé par le matériau
        du projet (ImageObjectActions.material). Renvoie (objet, dpi, réduite)."""
        editor = self.editor
        w_mm, h_mm, used_dpi, shrunk = natural_size_mm(*gray.size, dpi, editor.machine.bed_w, editor.machine.bed_h)
        fields = project_material_fields(editor.images.material)
        settings = {name: value for name, value in fields.items() if name in NEUTRAL and value != NEUTRAL[name]}
        obj = RasterObject(image_b64=encode_image(np.asarray(gray, dtype=np.uint8)), width_mm=w_mm,
                           height_mm=h_mm, algo=fields.get("algorithm") or remembered_algorithm(),
                           name=name, settings={"lines_mm": focal_to_lmm(editor.machine.focal), **settings},
                           layer_id=editor.layers.layer_for_role("engrave").id, x_mm=0.0, y_mm=0.0)
        return obj, used_dpi, shrunk

    def paste_image(self, data, center_mm):
        """Ctrl+V d'une image copiée ailleurs (capture, navigateur…) : `data`, ses octets (PNG), devient un
        objet image centré sur `center_mm`, sans question de placement. Renvoie l'objet, ou None."""
        editor = self.editor
        try:
            gray, dpi = open_grayscale_image(io.BytesIO(data))
        except Exception as e:
            editor.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
            return None
        obj, used_dpi, shrunk = self._image_object(gray, dpi, tr("vector.pasted_image"))
        obj.x_mm = center_mm[0] - obj.width_mm / 2
        obj.y_mm = center_mm[1] - obj.height_mm / 2
        editor.add_objects([obj], select=True)
        if shrunk:
            full_w, full_h, _, _ = natural_size_mm(*gray.size, dpi)
            editor.status.emit(tr("image.natural_size_fit").format(w=obj.width_mm, h=obj.height_mm, ow=full_w,
                                                                   oh=full_h, dpi=used_dpi))
        else:
            editor.status.emit(tr("image.natural_size").format(w=obj.width_mm, h=obj.height_mm, dpi=used_dpi))
        return obj

    def stencil_objects(self, path):
        """SVG ou DXF exporté par Stencil Studio : (objets, statistiques de route_objects), objets rangés dans les
        calques d'après leur calque d'origine (calques LAYER_n créés au besoin), pas encore posés. Lève une erreur
        si le fichier est illisible ou vide. Sert à import_stencil_export et à l'outil Stencil Studio
        (plugin_api.stencil_export_objects)."""
        editor = self.editor
        default_layer = editor.layers.default_svg_layer()
        if path.lower().endswith(".dxf"):
            objects = dxf_to_objects(dxf_import.read_dxf(path), default_layer.id)
            route = route_objects
        else:
            # Même lecture que « Importer » ; les groupes de l'export (CUT, ENGRAVE…) sont gardés. Les plaques
            # sont lues avec un trait neutre : leur couleur ne sert qu'à leur calque (neutral_plate_strokes).
            neutral = neutral_plate_strokes(path)
            try:
                objects = import_svg_tree(neutral or path, lambda _role: default_layer.id, editor.machine.bed_h)
            finally:
                if neutral:
                    os.remove(neutral)
            route = route_tree
        if not objects:
            raise ValueError(tr("vector.svg_empty"))
        colors = {} if route is route_objects else svg_layer_colors(path)
        return objects, route(objects, editor.layers, default_layer.id, focal=editor.machine.focal, colors=colors)

    def import_stencil_export(self, path):
        """Fichier SVG ou DXF exporté par Stencil Studio : objets rangés dans les calques de LSP d'après leur
        calque d'origine (controllers/stencil_import.py), en une étape d'annulation. En cas d'échec, import
        standard (import_file), qui explique le problème. Le fichier temporaire est ensuite supprimé."""
        editor = self.editor
        try:
            stats = None
            if path.lower().endswith((".dxf", ".svg")) and editor.layers.layers:
                objects, stats = self.stencil_objects(path)
                if not editor.import_objects(objects):
                    return
            else:
                self.import_file(path)
            editor.status.emit(import_summary(path, stats))
        except Exception as e:  # fichier illisible ou vide : l'import standard affiche l'erreur
            editor.status.emit(tr("stencil.import_fallback").format(error=e))
            self.import_file(path)
        finally:
            remove_temporary_export(path)

    def _import_dxf(self, path, default_layer):
        """Import d'un DXF (texte ASCII) : tracés regroupés par calque DXF, calque LSP par défaut."""
        dialogs = self.editor.dialogs
        try:
            drawing = dxf_import.read_dxf(path)
        except dxf_import.DxfError as e:
            key = f"vector.dxf_err.{e.code}"
            text = tr(key)
            if text == key:
                text = tr("vector.dxf_error").format(error=e)
            else:
                text = text.format(**e.info) if e.info else text
            dialogs.error(tr("vector.dxf_title"), text)
            return
        except Exception as e:
            dialogs.error(tr("vector.dxf_title"), tr("vector.dxf_error").format(error=e))
            return
        skipped = ", ".join(f"{kind} x{count}" for kind, count in sorted(drawing.skipped.items()))
        objects = dxf_to_objects(drawing, default_layer.id)
        if not objects:
            message = tr("vector.dxf_empty")
            if skipped:
                message += "\n\n" + tr("vector.dxf_skipped").format(skipped=skipped)
            dialogs.info(tr("vector.dxf_title"), message)
            return
        if not self.editor.import_objects(objects):
            return
        message = tr("vector.dxf_success").format(
            count=len(objects), layer=default_layer.name, unit=dxf_import.units_label(drawing))
        if skipped:
            message += "\n\n" + tr("vector.dxf_skipped").format(skipped=skipped)
        dialogs.notify(message)
