"""Contrat des plugins de Laser Studio Pro : ce qu'un plugin déclare pour que l'application l'affiche et s'en serve,
sans que l'application le cite par son nom.

Un seul type pour l'instant : l'outil de l'éditeur vectoriel (boîte, puzzle, boules de Noël…), décrit par
ToolPlugin. L'application en tire sa page dans la fenêtre des générateurs, son entrée du menu Outils et son
bouton proposé dans la barre d'outils. Les outils sont dans laser_studio_plugins/tools/ (un dossier chacun),
trouvés au démarrage par plugin_loader.py.

Un plugin reçoit un ToolContext (ce que l'application lui prête : calques, plateau, messages, pose des objets…)
et trouve ici les helpers communs à plusieurs outils. Avec plugin_ui.py (aides Qt pour ses fenêtres), c'est le
seul module de laser_studio qu'il importe : tests/test_tool_plugins.py le vérifie.

Sans Qt à l'import : la fenêtre d'un outil n'est construite (et son module importé) qu'à sa première ouverture,
et les helpers qui ont besoin de numpy, PIL ou des modèles les importent à l'usage.
"""
import importlib
from collections.abc import Callable
from contextlib import nullcontext
from dataclasses import dataclass
from types import SimpleNamespace

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n import get_current_language, tr
from laser_studio.i18n.errors import format_numbers, generator_error_text
from laser_studio.models.layer_modes import MODE_CUT, MODE_FILL

# Modules de l'application prêtés aux plugins, importés à la première demande (Qt, numpy, OpenCV…) :
#     from laser_studio.plugin_api import nesting
# Dans un plugin, les demander là où ils servent (dans la fonction), pas en tête d'un module chargé au démarrage.
LENT_MODULES = {
    "boolean_ops": "laser_studio.vector.boolean_ops",          # union, intersection de tracés
    "dithering": "laser_studio.image.dithering",               # tramages (ALGORITHMS, algorithm_label), tons
    "library_image": "laser_studio.vector.library_image",      # image à graver d'un modèle de la bibliothèque
    "image_masks": "laser_studio.vector.image_masks",          # masque d'un objet, d'une pièce ; polygones d'un SVG
    "nesting": "laser_studio.vector.nesting",                  # imbrication des pièces d'une planche
    "paths": "laser_studio.core.paths",                        # dossiers des ressources (resource_candidates)
    "plate_3d": "laser_studio.vector.plate_3d",                # aperçu 3D des plaques
    "plate_shapes": "laser_studio.vector.plate_shapes",        # cercle, étoile
    "plate_texture": "laser_studio.vector.plate_texture",      # image raster sur le dessus d'une plaque en 3D
    "sheet_raster": "laser_studio.vector.sheet_raster",        # image raster d'une planche (une image, pièces tournées)
    "svg_import": "laser_studio.vector.svg_import",
    "svg_tree_import": "laser_studio.vector.svg_tree_import",  # lecture d'un SVG comme le bouton « Importer »
    "vector_objects": "laser_studio.models.vector_objects",    # objets de l'éditeur (GroupObject, RasterObject…)
    "vectorize": "laser_studio.image.vectorize",               # conversion PNG -> SVG
    "view_3d": "laser_studio.vector.view_3d",                  # projection, matières des aperçus 3D
}

__all__ = [
    "GENERATOR_OFFSET_MM", "MODE_CUT", "MODE_FILL", "ToolContext", "ToolPlugin", "bridge_islands", "center_group",
    "compound_path_object", "font_choice", "format_numbers", "generator_error_text", "get_current_language",
    "get_logger",
    "group_piece_image", "image_file_filter", "image_file_preview", "merge_path_objects", "path_object",
    "piece_images", "place_at_job_offset", "polygon_path", "raster_algo", "sheet_choice", "subject_mask",
    "stencil_export_objects", "svg_file_objects",
    "text_object", "tr", "ui_preferences", "user_data_dir", *LENT_MODULES,
    "cap_height_ratio", "missing_glyphs", "parse_names", "text_path",
]


def __getattr__(name):
    """Module prêté (LENT_MODULES), importé à sa première demande."""
    if name in LENT_MODULES:
        return importlib.import_module(LENT_MODULES[name])
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

log = get_logger()

# Les outils fabriquent leurs pièces à l'origine ; ToolContext.import_objects les place ensuite (marge de
# surbalayage, ou à côté des objets présents).
GENERATOR_OFFSET_MM = 0.0


@dataclass(frozen=True)
class ToolPlugin:
    """Un outil de l'éditeur vectoriel.

    - `key` : identifiant stable (commande « box », bouton « generator_box » de la barre enregistrée) ;
    - `title` : clé de traduction du nom dans la fenêtre des générateurs ;
    - `menu_title` : clé de traduction de l'entrée du menu Outils (et du bouton de la barre) ;
    - `icon` : nom de l'icône Breeze embarquée ;
    - `dialog(parent, *arguments)` : fenêtre de réglages ;
    - `choice(fenêtre)` : ce que la fenêtre validée renvoie (avec au moins `settings`, gardés pour la prochaine
      ouverture) ;
    - `request(ctx, saved)` : les arguments de la fenêtre (tuple), `saved` étant les derniers réglages validés
      ou None ;
    - `build(ctx, choix)` : fabrique les pièces et les pose dans l'éditeur (ctx.import_objects) ;
    - `texts` : ses traductions ({clé: {langue: texte}}), ajoutées à celles de l'application quand il est
      découvert ; ses clés commencent par sa clé (« puzzle.… ») ;
    - `order` : place dans la fenêtre des générateurs et le menu Outils (du plus petit au plus grand) ;
    - `toolbar` : proposé dans la liste des boutons de la barre d'outils ;
    - `toolbar_key` : identifiant du bouton déjà enregistré sous un autre nom que `generator_<key>` (bibliothèque :
      « library »), ou None ;
    - `unavailable` : clé du message affiché quand `request` renvoie None (l'outil n'a alors pas de page) ;
    - `start` : clé du libellé d'un bouton « pour commencer » (premier groupe de l'accueil du canevas vide, barre
      « Créer » de l'onglet), au lieu d'un bouton parmi les générateurs ; `tip` : son infobulle ;
    - `preload()` : travail fait d'avance, dans un fil d'exécution à part, peu après le démarrage (vignettes de
      la bibliothèque), pour que la fenêtre s'ouvre vite ; sans Qt graphique hors QImage / QPainterPath / QFont ;
    - `short_title` : clé du nom court dans la liste et l'en-tête de la fenêtre des générateurs (« Boîte »), ou None
      pour `title` ; `description` : clé de la ligne qui le décrit sous ce nom (« Boîte à encoches sur mesure ») ;
    - `help_page` : lien relatif de sa page sur le site de la documentation (« aide/outil-boite/ » pour
      documentation/aide/outil-boite.md), ouverte dans le navigateur par le bouton d'aide et F1 de la fenêtre des
      générateurs, ou None.
    """
    key: str
    title: str
    menu_title: str
    icon: str
    dialog: Callable
    choice: Callable
    request: Callable
    build: Callable
    order: int = 100
    toolbar: bool = True
    texts: dict | None = None
    toolbar_key: str | None = None
    unavailable: str | None = None
    start: str | None = None
    tip: str | None = None
    preload: Callable | None = None
    short_title: str | None = None
    description: str | None = None
    help_page: str | None = None

    @property
    def toolbar_id(self):
        """Identifiant du bouton dans la barre d'outils, enregistré dans les préférences : ne pas le changer."""
        return self.toolbar_key or f"generator_{self.key}"


class ToolContext:
    """Ce que l'application prête à un outil, construit par GeneratorsController à chaque ouverture.

    - `layers` (liste des calques), `bed_w`, `bed_h` (plateau, mm) ;
    - `dialogs` : messages (warning, info, notify, error, confirm_yes_no) ;
    - `import_objects(objets, keep_position=False)` : pose les pièces (une étape d'annulation) ; renvoie les
      éléments créés, vide si l'utilisateur a renoncé ;
    - `busy()` : curseur d'attente pendant un calcul long (gestionnaire de contexte) ;
    - `image_frame()` : (x, y, largeur, hauteur) en mm de l'image du canevas (sélectionnée, ou la seule), ou None ;
    - `image_picture(max_px=1024)` : cette image, en lecture seule (une copie QImage, au plus `max_px` px de côté),
      posée dans ce cadre comme sur le canevas (haut de l'image = haut du cadre), ou None ; à demander seulement
      quand l'outil la montre (la copie coûte) ;
    - `image_object(chemin)` : objet image (RasterObject) du fichier, fait comme l'import d'image de l'éditeur
      (taille d'après sa résolution, réduite au plateau ; calque de gravure ; réglages par défaut), posé en (0, 0)
      et pas encore ajouté : l'outil le passe à `import_objects` avec ses pièces. None si le fichier est illisible
      (l'erreur est affichée). Pour le montrer avant, dans un fil à part : `image_file_preview` ;
    - `sheet_default()`, `remember_sheet(l, h)` : taille de la feuille de matière, partagée avec l'imbrication ;
    - `job_offset()` : (X, Y) de « Position du job », ou None quand l'application ne les donne pas ;
      `set_job_offset(x, y)` les change ;
    - `select(éléments)` : sélectionne les éléments posés (prêts pour l'imbrication) ;
    - `nest(éléments)` : sélectionne les éléments posés et ouvre l'imbrication ;
    - `layer_for_role(rôle)` : identifiant du calque de ce rôle (« cut », « engrave », « mark »), sinon du calque
      SVG par défaut.
    """

    def __init__(self, editor, layout, busy=nullcontext, image_frame=lambda: None, job_offset=None,
                 set_job_offset=None):
        self.editor = editor
        self.layout = layout
        self.layers = editor.layers.layers
        self.bed_w, self.bed_h = editor.machine.bed_w, editor.machine.bed_h
        self.dialogs = editor.dialogs
        self.busy = busy
        self._image_frame = image_frame
        self._job_offset = job_offset
        self._set_job_offset = set_job_offset

    def import_objects(self, objects, keep_position=False):
        """Pose les pièces dans l'éditeur en une étape d'annulation et renvoie les éléments créés (liste vide si
        l'utilisateur renonce). `keep_position` : elles ont déjà leur place, ne pas les déplacer."""
        return self.editor.import_objects(objects, keep_position=keep_position)

    def image_frame(self):
        """(x, y, largeur, hauteur) en mm de l'image du canevas (sélectionnée, ou la seule) ; None s'il n'y en a pas
        ou si elle est illisible (journalisé)."""
        try:
            return self._image_frame()
        except Exception:
            log.warning("Cadre de l'image illisible, outil non calé dessus", exc_info=True)
            return None

    def image_picture(self, max_px=1024):
        """Copie (QImage, au plus `max_px` px de côté) de l'image de image_frame(), ou None (pas d'image, ou
        illisible : journalisé)."""
        try:
            return self.editor.images.picture(max_px)
        except Exception:
            log.warning("Image du canevas illisible, outil sans image", exc_info=True)
            return None

    def image_object(self, path):
        """Objet image (RasterObject) du fichier `path`, pas encore posé : le passer à import_objects. None si le
        fichier est illisible (l'erreur est affichée)."""
        return self.editor.importer.image_file_object(path)

    def sheet_default(self):
        """(largeur, hauteur) en mm de la feuille proposée : la dernière saisie, sinon le plateau."""
        return self.layout.sheet_default()

    def remember_sheet(self, width, height):
        """Garde la taille de feuille (mm) pour les prochaines fenêtres, imbrication comprise."""
        self.layout.remember_sheet(width, height)

    def job_offset(self):
        """(X, Y) de « Position du job » en mm, ou None quand l'application ne permet pas de la lire et de la
        changer."""
        if self._job_offset is None or self._set_job_offset is None:
            return None
        x, y = self._job_offset()
        return float(x), float(y)

    def set_job_offset(self, x, y):
        """Change « Position du job » (mm). À n'appeler que si job_offset() ne renvoie pas None."""
        self._set_job_offset(x, y)

    def select(self, items):
        """Sélectionne ces éléments du canevas, et eux seuls."""
        self.editor.canvas.scene_obj.clearSelection()
        for item in items:
            item.setSelected(True)

    def nest(self, items):
        """Sélectionne les éléments et ouvre la fenêtre d'imbrication."""
        self.select(items)
        self.layout.open_nesting()

    def layer_for_role(self, role):
        """Identifiant du calque de rôle `role` (« cut », « engrave », « mark »), sinon du calque SVG par défaut."""
        return self.editor.layers.layer_for_role(role).id


# -- helpers communs aux outils


def font_choice(dialog):
    """Choix d'une fenêtre avec texte : réglages, police et calques (porte-clés, dessous de verre, guirlande)."""
    return SimpleNamespace(params=dialog.params(), font=dialog.font_options(), cut_layer=dialog.cut_layer_id(),
                           engrave_layer=dialog.engrave_layer_id(), settings=dialog.settings())


def sheet_choice(dialog):
    """Comme font_choice, plus la position du job et la planche (porte-clés, dessous de verre)."""
    choice = font_choice(dialog)
    choice.job_offset, choice.sheet_entries, choice.gap = (dialog.job_offset(), dialog.sheet_entries(),
                                                           dialog.sheet_gap())
    return choice


def place_at_job_offset(ctx, choice, place):
    """Appelle `place()` (vrai si la pose a eu lieu) avec « Position du job » réglée sur `choice.job_offset` :
    l'image raster et la découpe en tiennent compte. Annulée ou refusée, la position retrouve sa valeur."""
    previous = ctx.job_offset()
    wanted = getattr(choice, "job_offset", None)
    shifted = previous is not None and wanted is not None and any(
        abs(a - b) > 1e-9 for a, b in zip(wanted, previous))
    if shifted:
        ctx.set_job_offset(*wanted)
    placed = place()
    if not placed and shifted:
        ctx.set_job_offset(*previous)
    return placed


def raster_algo(choice):
    """Algorithme de tramage choisi dans l'outil ; « Par défaut » ("") : le dernier choisi par l'utilisateur,
    comme pour une image importée. Lu sur `choice.raster_algo`, sinon `choice.params.raster_algo` ou
    `choice.settings["raster_algo"]`."""
    # Import ici : comme les autres aides de ce module, rien n'est chargé avant le premier outil.
    from laser_studio.controllers.image_object_actions import remembered_algorithm
    algo = getattr(choice, "raster_algo", None)
    if algo is None and getattr(choice, "params", None) is not None:
        algo = getattr(choice.params, "raster_algo", None)
    if algo is None and isinstance(getattr(choice, "settings", None), dict):
        algo = choice.settings.get("raster_algo")
    return (algo or "").strip() or remembered_algorithm()


def piece_images(ctx, path, crop_px, box, layer_id, algo="", brightness=0, contrast=0):
    """Fabrique d'images liées aux pièces : renvoie `raster_for(res, offset_x, offset_y)` -> RasterObject ou
    None, qui découpe dans l'image `path` (zone `crop_px`, posée dans le cadre `box` = x, y, largeur, hauteur
    en mm, repère des contours) la part de la pièce `res` : son cadre, blanchi hors de sa découpe. Une seule
    image sert une pièce seule comme chaque pièce d'une planche ou d'un lot. None si l'image est illisible
    (l'erreur est affichée). `algo` : tramage propre à chaque RasterObject (voir raster_algo). `brightness` /
    `contrast` (−100…+100) : tons appliqués à la source avant découpe par pièce."""
    # Importés ici : numpy, PIL et les modèles ne sont chargés qu'au premier outil qui grave une image.
    import math

    import numpy as np
    from PIL import Image

    from laser_studio.image.size import open_grayscale_image
    from laser_studio.models.vector_objects import RasterObject
    from laser_studio.vector.image_masks import piece_mask

    try:
        image, _dpi = open_grayscale_image(path)
    except Exception as e:
        ctx.dialogs.error(tr("image.error_title"), tr("image.load_error").format(error=e))
        return None
    if brightness or contrast:
        from laser_studio.image.dithering import apply_tone
        image = apply_tone(image, brightness, contrast)
    left, top, right, bottom = crop_px
    if right - left >= 1 and bottom - top >= 1:
        sheet = Image.new("L", (right - left, bottom - top), 255)
        sheet.paste(image, (-left, -top))
        image = sheet
    pixels = np.array(image.convert("L"))
    box_x, box_y, box_w, box_h = box
    height_px, width_px = pixels.shape
    ppm_x, ppm_y = width_px / box_w, height_px / box_h

    def raster_for(res, offset_x, offset_y):
        contours = getattr(res, "base_contours", None)
        if not contours:
            return None
        xs = [p[0] for poly in contours for p in poly]
        ys = [p[1] for poly in contours for p in poly]
        px0 = max(int(math.floor((min(xs) - box_x) * ppm_x)), 0)
        px1 = min(int(math.ceil((max(xs) - box_x) * ppm_x)), width_px)
        py0 = max(int(math.floor((box_y + box_h - max(ys)) * ppm_y)), 0)
        py1 = min(int(math.ceil((box_y + box_h - min(ys)) * ppm_y)), height_px)
        if px1 - px0 < 1 or py1 - py0 < 1:
            return None
        zone = (box_x + px0 / ppm_x, box_y + box_h - py1 / ppm_y, (px1 - px0) / ppm_x, (py1 - py0) / ppm_y)
        gray = pixels[py0:py1, px0:px1].copy()
        mask = piece_mask(contours, zone, (px1 - px0, py1 - py0))
        gray[mask == 0] = 255
        if not (gray < 255).any():
            return None                 # rien à graver sur cette pièce
        raster = RasterObject(width_mm=zone[2], height_mm=zone[3], x_mm=zone[0] + offset_x,
                              y_mm=zone[1] + offset_y, layer_id=layer_id, algo=algo)
        raster.set_image(gray, mask)
        return raster

    return raster_for


def subject_mask(rgb):
    """Détourage IA d'une image RGB (tableau numpy h × w × 3) : (masque 0/1 du sujet ou None, raison si l'IA
    manque, "" sinon). Modèle U2-Net de Stencil Studio, onnxruntime facultatif ; masque None : sujet introuvable."""
    try:
        from stencil_studio import subject_ai       # charge onnxruntime à la première demande
    except Exception as e:                           # paquet absent (installation partielle)
        return None, str(e)
    if not subject_ai.has_runtime():
        return None, "onnxruntime"
    return subject_ai.mask(rgb), ""


def image_file_filter():
    """Filtre de la fenêtre de choix de fichier : les images que l'import de l'éditeur sait ouvrir."""
    # Import ici : le contrôleur d'import charge numpy ; rien n'est chargé avant le premier outil
    from laser_studio.controllers.vector_import import IMAGE_EXTENSIONS
    return tr("image.files_filter").format(patterns=" ".join(f"*{ext}" for ext in IMAGE_EXTENSIONS))


def image_file_preview(path, bed_w, bed_h, max_px=1024):
    """(QImage en niveaux de gris d'au plus `max_px` px de côté, (largeur, hauteur) en mm) du fichier image `path`,
    à la taille que lui donnera ToolContext.image_object (l'import d'image de l'éditeur) sur un plateau de
    `bed_w` × `bed_h` mm. Faite pour un fil à part (une grosse photo se lit en quelques dixièmes de seconde) :
    QImage seulement, aucun widget. Lève une exception si le fichier est illisible."""
    # Importés ici : PIL et QtGui ne sont chargés qu'au premier outil qui montre une image
    from PyQt6.QtGui import QImage

    from laser_studio.image.size import natural_size_mm, open_grayscale_image
    gray, dpi = open_grayscale_image(path)
    w_mm, h_mm, _dpi, _shrunk = natural_size_mm(*gray.size, dpi, bed_w, bed_h)
    gray.thumbnail((max_px, max_px))
    data = gray.tobytes()
    image = QImage(data, gray.width, gray.height, gray.width, QImage.Format.Format_Grayscale8).copy()
    return image, (w_mm, h_mm)


def path_object(points, closed, tag, layer_id, shift_x=0.0, shift_y=0.0):
    """Un tracé (points en mm, Y vers le haut) -> objet de l'éditeur, décalé de (shift_x, shift_y) ; None s'il
    est réduit à un point. `tag` : origine de l'objet (« puzzle:edge »…)."""
    from laser_studio.vector.importers import _path_object   # Qt : chargé à la première pièce
    return _path_object(points, closed, tag, layer_id, shift_x, shift_y)


def merge_path_objects(objects, tag):
    """Un seul objet qui regroupe les tracés de `objects` (même calque), ou None."""
    from laser_studio.vector.svg_extract import _merge_path_objects   # Qt : chargé à la première pièce
    return _merge_path_objects(objects, source_tag=tag)


def text_object(text, layer_id, font_family="Arial", size_mm=5.0, bold=False, italic=False):
    """Un texte modifiable de l'éditeur, posé à l'origine (le placer ensuite, par exemple avec center_group)."""
    from laser_studio.models.vector_objects import TextObject   # Qt : chargé à la première pièce
    return TextObject(text=text, font_family=font_family, size_mm=size_mm, bold=bold, italic=italic,
                      layer_id=layer_id, x_mm=0.0, y_mm=0.0)


def center_group(objects, cx, cy, width_mm=0.0):
    """Met éventuellement les objets à la largeur `width_mm` (proportions gardées), puis centre leur cadre sur
    (cx, cy), en mm. Les objets sont modifiés sur place et renvoyés."""
    from laser_studio.vector.importers import center_group as center   # Qt : chargé à la première pièce
    return center(objects, cx, cy, width_mm)


def svg_file_objects(path, layer_id, bed_h_mm):
    """Le fichier SVG `path` lu comme le bouton « Importer », sa partie visible fusionnée en un tracé sur
    `layer_id` : [objet], ou [] s'il est vide."""
    from laser_studio.vector.importers import svg_file_objects as read   # Qt : chargé à la première pièce
    return read(path, layer_id, bed_h_mm)


def stencil_export_objects(ctx, path):
    """Le SVG ou DXF exporté par Stencil Studio en objets de l'éditeur, rangés dans les calques comme un export de la
    page web (CUT, FRAME, ENGRAVE ; LAYER_n : calque créé au besoin), pas encore posés : (objets, message de
    résumé). Les passer à `ctx.import_objects`. Lève une erreur si le fichier est illisible ou vide."""
    from laser_studio.controllers.stencil_import import import_summary   # Qt : chargé à la première pose
    objects, stats = ctx.editor.importer.stencil_objects(path)
    return objects, import_summary(path, stats)


def user_data_dir():
    """Dossier de données de l'utilisateur, pour les fichiers d'un outil (préréglages…)."""
    from laser_studio.core.paths import get_autosave_dir
    return get_autosave_dir()


def compound_path_object(polygons, tag, layer_id, shift_x=0.0, shift_y=0.0, closed=True):
    """Plusieurs contours fermés (mm, Y vers le haut) -> UN objet de l'éditeur (remplissage pair-impair : un
    contour dans un autre est un trou), ou None. `closed=False` : tracés ouverts, laissés tels quels."""
    from laser_studio.vector.importers import _compound_path_object   # Qt : chargé à la première pièce
    return _compound_path_object(polygons, tag, layer_id, shift_x, shift_y, closed)


def group_piece_image(objects, start, raster, only_plate=False):
    """Regroupe les objets d'une pièce (objects[start:], modifié sur place) avec son image raster : la pièce, sa
    gravure et son image bougent ensemble. `only_plate` : seule la première plaque prend l'image."""
    from laser_studio.vector.importers import group_piece_image as group   # Qt : chargé à la première pièce
    group(objects, start, raster, only_plate)


def bridge_islands(path, width):
    """Relie au reste de la pièce (QPainterPath) chaque morceau détaché (point d'un i, accent, trait d'union…) par
    le trait le plus court, de largeur `width` dans l'unité du chemin : rien ne tombe à la découpe. À appeler sur la
    pièce entière, avant les oreilles, trous et encoches."""
    from laser_studio.vector.path_ops import bridge_islands as bridge   # Qt : chargé au premier usage
    return bridge(path, width)


def polygon_path(points):
    """QPainterPath fermé du polygone, toujours dans le sens trigonométrique (remplissage « winding »)."""
    from laser_studio.vector.path_ops import polygon_path as path   # Qt : chargé au premier usage
    return path(points)


def text_path(text, family, cap_height_mm, bold=False, italic=False, letter_spacing=100.0, line_spacing=1.15):
    """Contour du texte en mm (QPainterPath, Y vers le haut, lignes centrées sur x = 0, ligne de base de la première
    à y = 0) dont le « H » mesure `cap_height_mm` : la règle commune de la « Hauteur du texte ». Gardé en cache."""
    from laser_studio.vector.text_outline import text_path as path   # Qt : chargé au premier usage
    return path(text, family, cap_height_mm, bold, italic, letter_spacing, line_spacing)


def cap_height_ratio(family, bold=False, italic=False):
    """Hauteur du « H » de la police rapportée à sa taille (environ 0,7) : sert à convertir une ancienne hauteur."""
    from laser_studio.vector.text_outline import cap_height_ratio as ratio   # Qt : chargé au premier usage
    return ratio(family, bold, italic)


def parse_names(text):
    """Une ligne = un exemplaire (un prénom) : lignes vides ignorées, espaces de début et de fin retirés."""
    from laser_studio.vector.serial_duplicate import parse_names as parse   # chargé au premier usage
    return parse(text)


def missing_glyphs(text, family, bold=False, italic=False):
    """Caractères du texte que la police ne sait pas dessiner (émoji…) : ils manqueront à la gravure."""
    from laser_studio.vector.text_outline import missing_glyphs as missing   # Qt : chargé au premier usage
    return missing(text, family, bold, italic)


def ui_preferences():
    """Préférences de l'interface (get_int, set…), pour un réglage d'outil gardé d'une session à l'autre."""
    from laser_studio.core.preferences import ui_preferences as preferences   # Qt : chargé au premier usage
    return preferences()
