"""Import SVG qui garde la structure du fichier (bouton « Importer » de l'éditeur vectoriel), d'après la
spécification SVG du W3C (SVG 1.1, et SVG 2 quand il précise) : chaque groupe (<g>, <a>, <svg> imbriqué,
contenu d'un <use>) devient un groupe de l'éditeur (GroupObject), chaque forme ou texte un objet.

Rendu (ce que l'afficheur dessinerait) :
- display:none retire l'élément et tout son contenu ; visibility (hidden, collapse) s'hérite, mais un
  enfant peut repasser en visible ; une opacité nulle (cumulée le long des groupes) cache aussi ;
- styles en cascade et héritage (vector/svg_style.py) : attributs de présentation, feuille <style>,
  attribut style ; fill (noir par défaut), stroke (aucun par défaut), fill-opacity, stroke-opacity ;
- fill-rule : la règle « nonzero » (par défaut) est convertie en un contour lisible en pair-impair, la
  règle de remplissage de l'éditeur ;
- <use> (href ou xlink:href, x, y, contenu d'un <symbol>), <switch> (premier enfant dessinable), <svg>
  imbriqué (x, y, width, height, viewBox, preserveAspectRatio) ; <defs>, <symbol>, <clipPath>… ne se
  dessinent pas par eux-mêmes.

Ce que devient chaque élément dans l'éditeur :
- son calque vient de sa couleur (remplissage, sinon trait), avec une tolérance sur la teinte : noir ou
  gris foncé -> gravure, rouge -> découpe, vert -> marquage ; une autre couleur va sur le calque SVG par
  défaut ;
- le blanc (et les couleurs très claires) n'est pas une couleur de laser : posé sur une gravure, il la creuse
  (les deux objets forment une Différence, que l'utilisateur peut dégrouper) ; ailleurs, l'objet arrive sur le
  calque « Ignoré » (ni gravé ni découpé) ;
- un texte devient un texte modifiable ;
- ce que l'afficheur ne dessinerait pas (caché) est importé sur le calque « Ignoré » : ni affiché ni
  gravé, avec son calque retenu ; la tête laser de la liste des objets le fait réapparaître ;
- son nom : inkscape:label (le nom donné dans Inkscape), sinon le premier <title> de l'élément.

    objects = import_svg_tree("dessin.svg", lambda role: layers.layer_for_role(role).id, bed_h_mm=300)

Repère : SVG en Y vers le bas ; éditeur en Y vers le haut (origine en bas à gauche). L'appelant place
ensuite le dessin (VectorEditorController.import_objects).
"""
import colorsys
import io
import math
import re
import xml.etree.ElementTree as ET
from collections import Counter

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPainterPath, QTransform

from laser_studio.models.vector_document import clone_object
from laser_studio.models.vector_objects import GroupObject, SvgPathObject, TextObject
from laser_studio.vector.boolean_ops import BOOLEAN_SCALE, DIFFERENCE, paint_region, stencil_bridges
from laser_studio.vector.fill_rule import even_odd_equivalent
from laser_studio.vector.library_weld import BAR_DEFAULT_MIN_MM, BarSpec, weld_names
from laser_studio.vector.path_ops import world_path_to_svg_object
from laser_studio.vector.svg_import import (
    NON_RENDERED, ROLE_CUT, ROLE_ENGRAVE, ROLE_MARK, _attr, _document_transform, _fit_rotated_text, _length_mm, _local,
    _numbers, _parse, _shape_path, _stroke_outline, _text_glyphs, _text_object, parse_transform, svg_preview,
    viewbox_transform,
)
from laser_studio.vector.svg_geometry import (
    clip_area, clip_lines, css_transform, dash_pattern, dashed, outside_area, transform_origin, user_length,
)
from laser_studio.vector.svg_style import StyleSheet, computed_style, paint_alpha, parse_color

# Couleur claire (blanc) : pas une couleur de laser, elle creuse la gravure qu'elle recouvre.
LIGHT = "light"
# Texte « soudé » d'un modèle de la bibliothèque : écrit en bleu, il reste de la matière dans les ouvertures qu'il
# recouvre (vector/library_weld.py). Teinte de référence et tolérance, en degrés.
WELD_HUE = 240.0
WELD_HUE_TOLERANCE = 20.0
# Teintes de référence (degrés) -> rôle, et écart toléré autour de chacune.
HUE_ROLES = ((0.0, ROLE_CUT), (120.0, ROLE_MARK))
HUE_TOLERANCE = 30.0
# En dessous de cette saturation ou de cette luminosité, la couleur compte comme du noir (ou du gris).
DARK_SATURATION = 0.35
DARK_VALUE = 0.25
# Au-dessus de cette luminance (0 à 1), la couleur est claire (blanc).
LIGHT_LUMINANCE = 0.8
# Éléments de forme (SVG 1.1 § 9).
SHAPES = {"path", "rect", "circle", "ellipse", "line", "polyline", "polygon"}
# Éléments qui regroupent leur contenu.
CONTAINERS = {"g", "a", "svg"}
# Un blanc plus transparent que cela est un reflet : il ne creuse pas la gravure.
HOLLOW_MIN_ALPHA = 0.5
# Pont de pochoir minimal (mm) quand un texte de découpe n'en donne pas : au moins deux fois le trait du laser.
STENCIL_BRIDGE_MIN_MM = 1.2
# Ce que l'éditeur ne sait pas lire, compté dans `skipped` (voir import_svg_tree).
SKIPPED_IMAGE, SKIPPED_HTML, SKIPPED_GRADIENT, SKIPPED_MARKER, SKIPPED_TEXT_PATH = (
    "image", "html", "gradient", "marker", "text_path")


def color_role(color, current_color=None):
    """Rôle d'une couleur SVG : ROLE_ENGRAVE (noir, gris foncé), ROLE_CUT (rouge), ROLE_MARK (vert), LIGHT
    (blanc, très clair), ou None (pas de couleur, transparente, dégradé, autre teinte)."""
    parsed = parse_color(color, current_color)
    if parsed is None or parsed[3] <= 0:
        return None
    r, g, b = (v / 255 for v in parsed[:3])
    if 0.2126 * r + 0.7152 * g + 0.0722 * b >= LIGHT_LUMINANCE:
        return LIGHT
    hue, saturation, value = colorsys.rgb_to_hsv(r, g, b)
    if saturation < DARK_SATURATION or value < DARK_VALUE:
        return ROLE_ENGRAVE
    hue *= 360.0
    for reference, role in HUE_ROLES:
        distance = min(abs(hue - reference), 360.0 - abs(hue - reference))
        if distance <= HUE_TOLERANCE:
            return role
    return None


def is_weld_color(color, current_color=None):
    """Vrai pour un bleu franc, la couleur d'un texte soudé (voir WELD_HUE)."""
    parsed = parse_color(color, current_color)
    if parsed is None or parsed[3] <= 0:
        return False
    hue, saturation, value = colorsys.rgb_to_hsv(*(v / 255 for v in parsed[:3]))
    distance = abs(hue * 360.0 - WELD_HUE)
    return saturation >= 0.5 and value >= 0.4 and min(distance, 360.0 - distance) <= WELD_HUE_TOLERANCE


def element_name(elem):
    """Nom lisible : inkscape:label, sinon le texte du premier <title> enfant, sinon l'id s'il a été donné
    par quelqu'un (« CUT », « Coeur », « LAYER_1 ») ; « » pour un id généré par un logiciel (path42, g5,
    layer1 : des lettres minuscules suivies de chiffres), qui n'apprend rien."""
    label = (_attr(elem, "label") or "").strip()
    if label:
        return label
    for child in elem:
        if _local(child.tag) == "title" and child.text and child.text.strip():
            return child.text.strip()
    ident = (elem.attrib.get("id") or "").strip()
    return "" if re.fullmatch(r"[a-z]+\d+", ident) else ident


class _TreeImport:
    """Parcours du document : `layer_for(rôle)` donne l'identifiant du calque d'un rôle (None : calque SVG par
    défaut)."""

    MAX_USE_DEPTH = 16          # <use> imbriqués : au-delà, référence circulaire

    def __init__(self, root, layer_for, bed_h_mm, welds=None, skipped=None):
        self.layer_for = layer_for
        self.skipped = Counter() if skipped is None else skipped
        self.opacity = 1.0                  # opacité cumulée de l'élément en cours
        # Textes soudés (liste donnée par import_library_svg) : retirés du dessin et rangés ici ; None : un texte
        # bleu est un texte comme un autre.
        self.welds = welds
        self.bed_h_mm = bed_h_mm
        self.sheet = StyleSheet.from_root(root)
        self.ids = {elem.attrib["id"]: elem for elem in root.iter() if "id" in elem.attrib}
        # mm du document (Y vers le bas) -> repère de l'éditeur (Y vers le haut).
        self.flip = QTransform(1, 0, 0, -1, 0, bed_h_mm)
        self._use_depth = 0
        self.viewport = (100.0, 100.0)      # taille de la zone d'affichage, en unités utilisateur
        # Tracés qui sont des contours (pas des surfaces), par id() ; l'objet est gardé pour que Python ne
        # redonne pas son id() à un autre objet si celui-ci est jeté (détourage).
        self._outlines = {}

    # -- objets

    def _place(self, obj, role, hidden, name, alpha=1.0):
        """Calque d'après le rôle ; caché ou blanc : calque « Ignoré » (le blanc retient le calque SVG par
        défaut). `alpha` : opacité de sa peinture."""
        obj.layer_id = self.layer_for(None if role == LIGHT else role)
        if name:
            obj.name = name
        if hidden or role == LIGHT:
            obj.set_ignored(True)
        if not hidden and (role == ROLE_ENGRAVE or (role == LIGHT and alpha * self.opacity >= HOLLOW_MIN_ALPHA)):
            obj._paint = role               # pour hollow(), qui le retire
        return obj

    @staticmethod
    def _make_path(world):
        """Tracé de l'éditeur (SvgPathObject) d'un tracé monde (repère éditeur), ou None s'il est vide."""
        box = world.boundingRect()
        if world.isEmpty() or (box.width() <= 0 and box.height() <= 0):
            return None
        local = QTransform(1, 0, 0, -1, -box.left(), box.top()).map(world)
        return SvgPathObject(local_path_data=local, source_tag="svg", x_mm=box.left(), y_mm=box.top())

    def _path_object(self, path_mm, role, hidden, name, area=True, alpha=1.0):
        """Objet d'un tracé en mm du document ; `area` : surface remplie (sinon contour)."""
        obj = self._make_path(self.flip.map(path_mm))
        if obj is None:
            return None
        if not area:
            self._outlines[id(obj)] = obj
        return self._place(obj, role, hidden, name, alpha)

    def _group(self, children, name):
        group = GroupObject(children, name=name)
        group.child_ignored_changed()       # calque du premier objet visible (« Ignoré » s'il n'y en a aucun)
        return group

    # -- rendu

    @staticmethod
    def _invisible(style, opacity):
        return style.get("visibility", "visible").strip().lower() in ("hidden", "collapse") or opacity <= 0

    # -- longueurs, zone d'affichage

    def _font_size(self, style):
        return user_length(style.get("font-size"), "diag", self.viewport, 16.0, default=16.0)

    def _length_getter(self, elem, style):
        """`length(nom, défaut)` pour _shape_path : attribut de longueur en unités utilisateur."""
        font = self._font_size(style)

        def length(name, default=0.0):
            axis = "x" if name in ("x", "width", "rx", "cx", "x1", "x2") else \
                "y" if name in ("y", "height", "ry", "cy", "y1", "y2") else "diag"
            return user_length(elem.attrib.get(name), axis, self.viewport, font, default)
        return length

    def _normalized(self, style, parent_style):
        """Style dont font-size est en unités utilisateur (em et % : de la police du parent)."""
        size = style.get("font-size")
        if size is None:
            return style
        parent_size = user_length(parent_style.get("font-size"), "diag", self.viewport, 16.0, default=16.0)
        text = str(size).strip()
        if text.endswith("%"):
            value = parent_size * float(text[:-1] or 0) / 100.0
        else:
            value = user_length(text, "diag", self.viewport, parent_size, default=parent_size)
        return {**style, "font-size": f"{value:g}"}

    def _own_transform(self, elem, style):
        """Transformation propre de l'élément : propriété CSS transform (SVG 2, prioritaire), sinon
        l'attribut transform ; transform-origin pris en compte pour la propriété CSS."""
        css = style.get("transform")
        if css and css.strip().lower() != "none":
            origin = transform_origin(style.get("transform-origin") or elem.attrib.get("transform-origin"),
                                      self.viewport, self._font_size(style))
            return css_transform(css, self.viewport, self._font_size(style), origin)
        return parse_transform(elem.attrib.get("transform"))

    # -- formes et textes

    def _shape(self, elem, tag, ctm, style, hidden, name):
        """Objets d'une forme : son remplissage, puis son trait s'il est visible (contour de découpe ou de
        marquage tel quel, en tirets si stroke-dasharray ; trait foncé ou blanc épaissi comme à l'écran, sur
        la gravure)."""
        geometry = _shape_path(elem, tag, self._length_getter(elem, style))
        if geometry is None or geometry.isEmpty():
            return []
        current = style.get("color")
        font = self._font_size(style)
        objects = []
        if not hidden:
            self._count_skipped_paint(style)
            if tag not in ("rect", "circle", "ellipse") and any(
                    style.get(name, "none").strip().lower() != "none"
                    for name in ("marker", "marker-start", "marker-mid", "marker-end")):
                self.skipped[SKIPPED_MARKER] += 1
        if paint_alpha(style, "fill") > 0 and tag != "line":
            role = color_role(style.get("fill", "black"), current)
            path = ctm.map(geometry)
            if role in (ROLE_ENGRAVE, LIGHT):
                # Surface remplie : convertie en règle pair-impair, celle du remplissage de l'éditeur.
                path = even_odd_equivalent(path, style.get("fill-rule"))
            objects.append(self._path_object(path, role, hidden, name, area=role in (ROLE_ENGRAVE, LIGHT),
                                             alpha=paint_alpha(style, "fill")))
        width = user_length(style.get("stroke-width"), "diag", self.viewport, font, default=1.0)
        if paint_alpha(style, "stroke") > 0 and width > 0:
            role = color_role(style.get("stroke"), current)
            dashes = dash_pattern(style, self.viewport, font)
            if role in (ROLE_ENGRAVE, LIGHT):
                outline = _stroke_outline(geometry, style, width=width, dashes=dashes,
                                          unit_mm=math.sqrt(abs(ctm.determinant())))
                path = ctm.map(outline) if outline is not None else None
                area = True
            else:
                path = ctm.map(dashed(geometry, *dashes) if dashes else geometry)
                area = False
            if path is not None and not path.isEmpty():
                objects.append(self._path_object(path, role, hidden, name, area=area,
                                                 alpha=paint_alpha(style, "stroke")))
        return [obj for obj in objects if obj is not None]

    def _count_skipped_paint(self, style):
        if any(style.get(which, "").strip().lower().startswith("url(") for which in ("fill", "stroke")):
            self.skipped[SKIPPED_GRADIENT] += 1

    def _text(self, elem, ctm, style, hidden, name):
        """Un texte modifiable par ligne (groupés s'il y en a plusieurs). Sa couleur : celle du remplissage,
        ou du trait pour un texte en contour seul (lettres à découper) ; caché si aucun des deux ne se voit."""
        if not hidden:
            self._count_skipped_paint(style)
            self.skipped[SKIPPED_TEXT_PATH] += sum(1 for child in elem.iter() if _local(child.tag) == "textPath")
        paint = "fill" if paint_alpha(style, "fill") > 0 else "stroke" if paint_alpha(style, "stroke") > 0 else None
        if paint is None:
            hidden = True
        role = color_role(style.get(paint or "fill", "black"), style.get("color"))
        if style.get("transform") and style["transform"].strip().lower() != "none":
            # Propriété CSS transform : remplace l'attribut, que _text_glyphs appliquerait.
            ctm = self._own_transform(elem, style) * ctm
            elem = _without_transform(elem)
        objects = []
        weld = self.welds is not None and not hidden and is_weld_color(style.get(paint or "fill", "black"),
                                                                      style.get("color"))
        bar = self._weld_bar(elem) if weld else None
        bridge = self._stencil_bridge(elem) if role == ROLE_CUT and not hidden and not weld else None
        for run in _text_glyphs(elem, ctm, style):
            obj = _text_object(run)
            _fit_rotated_text(obj, run, self.bed_h_mm)
            if weld:
                if bar is not None and not run.angle_deg:
                    obj.weld_bar = BarSpec(bar[0], bar[1], self.bed_h_mm - run.baseline_mm, run.size_mm)
                self.welds.append(obj)
                continue
            placed = self._place(obj, role, hidden, name, paint_alpha(style, paint or "fill"))
            if bridge is not None:
                placed = self._bridged(placed, max(bridge[1], bridge[0] * run.size_mm), name)
            objects.append(placed)
        if len(objects) > 1:
            return [self._group(objects, name)]
        return objects

    @staticmethod
    def _stencil_bridge(elem):
        """(fraction de la taille, minimum en mm) des ponts de pochoir demandés par `data-stencil-bridge` sur un
        texte de découpe, ou None. Le minimum (`data-stencil-bridge-min`) garde un pont solide à petite taille."""
        ratio = (_numbers(elem.attrib.get("data-stencil-bridge")) or [0.0])[0]
        if ratio <= 0:
            return None
        minimum = (_numbers(elem.attrib.get("data-stencil-bridge-min")) or [STENCIL_BRIDGE_MIN_MM])[0]
        return ratio, max(0.0, minimum)

    @staticmethod
    def _bridged(obj, width, name):
        """Texte de découpe en pochoir : l'intérieur des lettres fermées (a, e, o, p, 0…) tomberait à la découpe,
        il reste relié à la matière par un pont de `width` mm (même calcul que « Ponts de pochoir » de l'éditeur).
        Le texte devient alors un tracé ; sans lettre fermée, il reste un texte modifiable."""
        bridged = stencil_bridges(obj.world_path(), width)
        if bridged is None:
            return obj
        path = world_path_to_svg_object(bridged, obj.layer_id, source_tag="path")
        if path is None:
            return obj
        if name:
            path.name = name
        return path

    @staticmethod
    def _weld_bar(elem):
        """(fraction de la taille, minimum en mm) de la barre demandée par `data-weld-bar` sur un texte soudé,
        ou None (voir library_weld.BarSpec)."""
        ratio = (_numbers(elem.attrib.get("data-weld-bar")) or [0.0])[0]
        if ratio <= 0:
            return None
        minimum = (_numbers(elem.attrib.get("data-weld-bar-min")) or [BAR_DEFAULT_MIN_MM])[0]
        return ratio, max(0.0, minimum)

    def _children(self, elem, ctm, style, depth, hidden, opacity):
        return [obj for child in elem for obj in self.walk(child, ctm, style, depth + 1, hidden, opacity)]

    def _number(self, elem, name, axis="diag"):
        return user_length(elem.attrib.get(name), axis, self.viewport)

    def _viewport_of(self, elem, width, height):
        vb = _numbers(elem.attrib.get("viewBox"))
        return (vb[2], vb[3]) if len(vb) == 4 and vb[2] > 0 and vb[3] > 0 else (width or self.viewport[0],
                                                                                  height or self.viewport[1])

    def _nested_svg(self, elem, ctm):
        """Repère du contenu d'un <svg> imbriqué : décalé de x, y (unités du parent), puis viewBox dans
        width × height selon preserveAspectRatio. Renvoie (repère, zone d'affichage du contenu)."""
        t = QTransform()
        t.translate(self._number(elem, "x", "x"), self._number(elem, "y", "y"))
        vb = _numbers(elem.attrib.get("viewBox"))
        width = user_length(elem.attrib.get("width", "100%"), "x", self.viewport)
        height = user_length(elem.attrib.get("height", "100%"), "y", self.viewport)
        if len(vb) == 4 and vb[2] > 0 and vb[3] > 0 and width > 0 and height > 0:
            t = viewbox_transform(vb, width, height, elem.attrib.get("preserveAspectRatio")) * t
        return t * ctm, self._viewport_of(elem, width, height)

    def _use(self, elem, ctm, style, depth, hidden, opacity, name):
        """Contenu d'un <use> : l'élément référencé, placé en x, y, héritant du style du <use>."""
        href = (_attr(elem, "href") or "").strip()
        target = self.ids.get(href[1:]) if href.startswith("#") else None
        if target is None or self._use_depth >= self.MAX_USE_DEPTH:
            return []
        shift = QTransform()
        shift.translate(self._number(elem, "x", "x"), self._number(elem, "y", "y"))
        ctm = shift * ctm
        self._use_depth += 1
        saved_viewport = self.viewport
        try:
            if _local(target.tag) == "symbol":
                symbol_style = self._normalized(computed_style(target, style, self.sheet), style)
                vb = _numbers(target.attrib.get("viewBox"))
                width = user_length(elem.attrib.get("width", "100%"), "x", self.viewport)
                height = user_length(elem.attrib.get("height", "100%"), "y", self.viewport)
                if len(vb) == 4 and vb[2] > 0 and vb[3] > 0 and width > 0 and height > 0:
                    ctm = viewbox_transform(vb, width, height, target.attrib.get("preserveAspectRatio")) * ctm
                self.viewport = self._viewport_of(target, width, height)
                children = self._children(target, ctm, symbol_style, depth, hidden, opacity)
            else:
                children = self.walk(target, ctm, style, depth + 1, hidden, opacity)
        finally:
            self._use_depth -= 1
            self.viewport = saved_viewport
        if not children:
            return []
        return [self._group(children, name or element_name(target))]

    # -- clipPath, mask

    def _reference(self, value, tag):
        """Élément <tag> désigné par « url(#id) », ou None."""
        match = re.fullmatch(r"\s*url\(\s*['\"]?#([^'\")]+)['\"]?\s*\)\s*", value or "")
        target = self.ids.get(match.group(1)) if match else None
        return target if target is not None and _local(target.tag) == tag else None

    def _zone_shapes(self, container, ctm, parent_style, mask=False):
        """[(tracé en mm du document, clair)] des formes et textes d'un <clipPath> ou d'un <mask>, en
        respectant display, visibility, transform, clip-rule (clipPath) et fill-rule (mask)."""
        result = []
        for child in container:
            tag = _local(child.tag)
            style = self._normalized(computed_style(child, parent_style, self.sheet), parent_style)
            if style.get("display", "inline").strip().lower() == "none" or self._invisible(style, 1.0):
                continue
            own = self._own_transform(child, style) * ctm
            if tag == "use":
                href = (_attr(child, "href") or "").strip()
                target = self.ids.get(href[1:]) if href.startswith("#") else None
                if target is not None:
                    shift = QTransform()
                    shift.translate(self._number(child, "x", "x"), self._number(child, "y", "y"))
                    wrapper = [target]
                    result += self._zone_shapes(wrapper, shift * own, style, mask)
                continue
            if tag == "g" and mask:
                result += self._zone_shapes(child, own, style, mask)
                continue
            if tag == "text":
                path = QPainterPath()
                for run in _text_glyphs(child, ctm, style):
                    path.addPath(run.path)
            elif tag in SHAPES:
                geometry = _shape_path(child, tag, self._length_getter(child, style))
                if geometry is None:
                    continue
                path = own.map(geometry)
            else:
                continue
            rule = style.get("fill-rule" if mask else "clip-rule")
            light = True
            if mask:
                color = parse_color(style.get("fill", "black"), style.get("color"))
                if color is None or paint_alpha(style, "fill") <= 0:
                    continue
                r, g, b = (v / 255 for v in color[:3])
                light = (0.2126 * r + 0.7152 * g + 0.0722 * b) * paint_alpha(style, "fill") >= 0.5
            result.append((even_odd_equivalent(path, rule), light))
        return result

    def _zone(self, style, own, objects):
        """Zone visible (mm du document, Y vers le bas) d'après clip-path et mask, ou None sans eux. Unités
        objectBoundingBox : rapportées à l'encombrement des objets produits par l'élément."""
        zone = None
        for prop, tag in (("clip-path", "clipPath"), ("mask", "mask")):
            target = self._reference(style.get(prop), tag)
            if target is None:
                continue
            units_attr = "clipPathUnits" if tag == "clipPath" else "maskContentUnits"
            default_units = "userSpaceOnUse"
            base = own
            if (target.attrib.get(units_attr) or default_units) == "objectBoundingBox":
                box = self._objects_box_user(objects, own)
                if box is None:
                    return QPainterPath()
                base = QTransform(box.width(), 0, 0, box.height(), box.left(), box.top()) * own
            if tag == "clipPath":
                base = parse_transform(target.attrib.get("transform")) * base
            container_style = computed_style(target, {}, self.sheet)
            shapes = self._zone_shapes(target, base, container_style, mask=tag == "mask")
            if tag == "clipPath":
                region = QPainterPath()
                region.setFillRule(Qt.FillRule.WindingFill)
                for path, _light in shapes:
                    region.addPath(even_odd_equivalent(path, "evenodd"))
                region = even_odd_equivalent(region, "nonzero")
            else:
                # Masque : visible là où son contenu est clair (luminance), dans l'ordre du dessin.
                region = paint_region([(path, not light) for path, light in shapes])
            zone = region if zone is None else clip_area(zone, region)
        return zone

    def _objects_box_user(self, objects, own):
        """Encombrement des objets (repère éditeur) ramené dans le repère utilisateur de l'élément."""
        box = None
        for obj in objects:
            rect = full_world_path(obj).boundingRect()
            if rect.isNull():
                continue
            box = rect if box is None else box.united(rect)
        if box is None:
            return None
        inverse, ok = own.inverted()
        if not ok:
            return None
        return inverse.map(self.flip.map(QPainterPath(_rect_path(box)))).boundingRect()

    def _clip(self, obj, zone):
        """L'objet restreint à la zone (repère éditeur), ou None s'il n'en reste rien. Une surface est
        découpée ; un contour (découpe, marquage) garde ses parties dans la zone ; un texte reste modifiable
        s'il est entièrement dans la zone, sinon il devient un tracé."""
        if isinstance(obj, GroupObject):
            children = [c for c in (self._clip(child, zone) for child in obj.children) if c is not None]
            if not children:
                return None
            obj.children = children
            obj.child_ignored_changed()
            return obj
        world = obj.world_path()
        if isinstance(obj, TextObject):
            if outside_area(world, zone).isEmpty():
                return obj
            world = clip_area(world, zone)
            if world.isEmpty():
                return None
            replacement = self._make_path(world)
            for attr in ("layer_id", "saved_layer_id", "name", "hidden", "_paint"):
                if hasattr(obj, attr):
                    setattr(replacement, attr, getattr(obj, attr))
            return replacement
        clipped = clip_lines(world, zone) if id(obj) in self._outlines else clip_area(world, zone)
        if clipped.isEmpty():
            return None
        fresh = self._make_path(clipped)
        obj._local_path_data, obj.x_mm, obj.y_mm = fresh._local_path_data, fresh.x_mm, fresh.y_mm
        return obj

    # -- parcours

    def walk(self, elem, ctm, parent_style, depth, hidden, opacity):
        """Objets de `elem` et de son contenu, dans l'ordre du dessin (du dessous vers le dessus).
        `hidden` : un ancêtre ne se dessine pas (display:none) ; `opacity` : opacité cumulée des ancêtres."""
        tag = _local(elem.tag)
        if tag in NON_RENDERED:
            return []
        style = self._normalized(computed_style(elem, parent_style, self.sheet), parent_style)
        if style.get("display", "inline").strip().lower() == "none":
            hidden = True
        try:
            opacity *= max(0.0, min(1.0, float(style.get("opacity", "1"))))
        except ValueError:
            pass
        if tag in ("image", "foreignObject"):
            if not hidden and not self._invisible(style, opacity):
                self.skipped[SKIPPED_IMAGE if tag == "image" else SKIPPED_HTML] += 1
            return []
        self.opacity = opacity
        name = element_name(elem)
        own = self._own_transform(elem, style) * ctm
        saved_viewport = self.viewport
        try:
            objects = self._render(elem, tag, ctm, own, style, depth, hidden, opacity, name)
        finally:
            self.viewport = saved_viewport
        if objects and (style.get("clip-path") or style.get("mask")):
            zone = self._zone(style, own, objects)
            if zone is not None:
                zone_editor = self.flip.map(zone)
                objects = [o for o in (self._clip(obj, zone_editor) for obj in objects) if o is not None]
        return objects

    def _render(self, elem, tag, ctm, own, style, depth, hidden, opacity, name):
        if tag == "text":
            return self._text(elem, ctm, style, hidden or self._invisible(style, opacity), name)
        if tag == "use":
            return self._use(elem, own, style, depth, hidden, opacity, name)
        if tag == "switch":
            for child in elem:
                # foreignObject : données propres à Illustrator, suivies du vrai dessin.
                if _local(child.tag) not in NON_RENDERED and _local(child.tag) != "foreignObject":
                    return self.walk(child, own, style, depth + 1, hidden, opacity)
            return []
        if tag in CONTAINERS:
            if tag == "svg" and depth > 0:
                own, self.viewport = self._nested_svg(elem, own)
            children = self._children(elem, own, style, depth, hidden, opacity)
            if depth == 0 or not children:
                return children
            return [self._group(children, name)]
        if tag in SHAPES:
            return self._shape(elem, tag, own, style, hidden or self._invisible(style, opacity), name)
        return []


def hollow(objects):
    """Les objets d'un import (du dessous vers le dessus, groupes compris), où chaque gravure recouverte par du
    blanc devient une Différence : elle, moins les objets blancs posés dessus. Un blanc qui creuse quitte le
    calque « Ignoré » pour cette Différence (une copie par gravure s'il en recouvre plusieurs) ; une gravure
    entièrement recouverte passe sur « Ignoré », comme tout ce qui ne se voit pas."""
    leaves, paints = [], []

    def collect(siblings):
        for obj in siblings:
            if isinstance(obj, GroupObject):
                collect(obj.children)
            elif hasattr(obj, "_paint"):
                leaves.append(obj)
                paints.append(vars(obj).pop("_paint"))

    collect(objects)
    if LIGHT not in paints:
        return objects
    up = QTransform.fromScale(BOOLEAN_SCALE, BOOLEAN_SCALE)
    paths = [up.map(obj.world_path()) for obj in leaves]
    boxes = [path.boundingRect() for path in paths]
    lights = [i for i, paint in enumerate(paints) if paint == LIGHT]
    replaced, used = {}, set()
    for i, obj in enumerate(leaves):
        if paints[i] == LIGHT:
            continue
        cutters = []
        for j in lights:
            if j > i and boxes[i].intersects(boxes[j]) and paths[i].intersects(paths[j]):
                cutter = leaves[j] if j not in used else clone_object(leaves[j], 0.0)
                used.add(j)
                cutter.set_ignored(False)
                cutter.layer_id = obj.layer_id
                cutters.append(cutter)
        if cutters:
            group = GroupObject([obj, *cutters], operation=DIFFERENCE, name=getattr(obj, "name", ""))
            if group.combined_path().isEmpty():
                group.set_ignored(True)
            replaced[id(obj)] = group
    gone = {id(leaves[j]) for j in used}

    def rebuild(siblings):
        result = []
        for obj in siblings:
            if id(obj) in gone:
                continue
            if isinstance(obj, GroupObject):
                obj.children = rebuild(obj.children)
                if not obj.children:
                    continue
                obj.child_ignored_changed()
            result.append(replaced.get(id(obj), obj))
        return result

    return rebuild(objects)


def _rect_path(rect):
    path = QPainterPath()
    path.addRect(rect)
    return path


def full_world_path(obj):
    """Tracé monde de l'objet, objets ignorés d'un groupe compris (encombrement pour objectBoundingBox)."""
    if isinstance(obj, GroupObject):
        return obj.world_transform().map(obj.full_local_path())
    return obj.world_path()


def _without_transform(elem):
    """Copie de l'élément sans son attribut transform (remplacé par la propriété CSS transform)."""
    copy = ET.Element(elem.tag, {k: v for k, v in elem.attrib.items() if k != "transform"})
    copy.text, copy.tail = elem.text, elem.tail
    copy.extend(list(elem))
    return copy


# Logiciels dont le « px » n'est pas celui de CSS (96 par pouce) : (repère dans le fichier, px par pouce).
LEGACY_PX = 90.0          # Inkscape avant 0.92
ILLUSTRATOR_PX = 72.0     # Adobe Illustrator


def document_px_mm(path, root):
    """Taille d'un px du document en mm : 25,4 / 96 (CSS, la règle), sauf pour les fichiers d'Inkscape
    antérieurs à 0.92 (90 px par pouce) et d'Adobe Illustrator (72 px par pouce), qui ne la suivaient pas.
    Ne compte que pour un document dont la taille est en px ou sans unité."""
    inkscape = next((v for k, v in root.attrib.items() if k.endswith("}version") and "inkscape" in k), "")
    match = re.match(r"\s*(\d+)\.(\d+)", inkscape or "")
    if match and (int(match.group(1)), int(match.group(2))) < (0, 92):
        return 25.4 / LEGACY_PX
    head = ""
    if isinstance(path, str):                       # pas pour un fichier déjà ouvert (octets de svg_preview)
        try:
            with open(path, encoding="utf-8", errors="ignore") as f:
                head = f.read(2048)
        except OSError:
            pass
    if "Adobe Illustrator" in head:
        return 25.4 / ILLUSTRATOR_PX
    return 25.4 / 96.0


def import_svg_tree(path, layer_for, bed_h_mm, welds=None, skipped=None):
    """Objets du SVG `path`, du dessous vers le dessus : un groupe par groupe du fichier. `layer_for(rôle)` :
    identifiant du calque d'un rôle (ROLE_ENGRAVE, ROLE_CUT, ROLE_MARK) ou, pour None, du calque SVG par
    défaut. Lève SvgImportError si le fichier est illisible. `welds` : liste qui reçoit les textes bleus (non
    importés), pour que l'appelant les soude aux découpes (import_library_svg) ; None : ils sont importés
    comme les autres textes. `skipped` : Counter qui reçoit ce que l'éditeur ne sait pas lire et qui se voyait
    dans le fichier (SKIPPED_IMAGE…)."""
    root = _parse(path)
    walker = _TreeImport(root, layer_for, bed_h_mm, welds, skipped)
    px_mm = document_px_mm(path, root)
    vb = _numbers(root.attrib.get("viewBox"))
    if len(vb) == 4 and vb[2] > 0 and vb[3] > 0:
        walker.viewport = (vb[2], vb[3])
    else:
        width = _length_mm(root.attrib.get("width"), px_mm=px_mm)
        height = _length_mm(root.attrib.get("height"), px_mm=px_mm)
        walker.viewport = ((width or 0) / px_mm or 100.0, (height or 0) / px_mm or 100.0)
    return hollow(walker.walk(root, _document_transform(root, px_mm), {}, 0, False, 1.0))


def svg_tree_counts(objects, layers):
    """{"count": objets importés, "hidden": dont cachés ou blancs (calque « Ignoré »), "layers": calques utilisés}
    pour le message de fin d'import ; `layers` : LayersModel."""
    leaves = []

    def collect(obj):
        children = getattr(obj, "children", None)
        if children:
            for child in children:
                collect(child)
        else:
            leaves.append(obj)

    for obj in objects:
        collect(obj)
    names = []
    for obj in leaves:
        layer = layers.get(obj.layer_id) if not obj.is_ignored() else None
        if layer is not None and layer.name not in names:
            names.append(layer.name)
    return {"count": len(leaves), "hidden": sum(1 for o in leaves if o.is_ignored()),
            "layers": ", ".join(names) or "—"}


def import_library_svg(path, layer_for, bed_h_mm, variants=None, texts=None, images=None, raster_algo=""):
    """Modèle de la bibliothèque : les options choisies (`variants`) et les textes saisis (`texts`) sont
    appliqués au fichier (svg_import.svg_preview), qui est ensuite lu comme un SVG ordinaire. Ce qui est caché
    (options non choisies) en est retiré avant : rien n'arrive sur le calque « Ignoré ». `images` : {zone image:
    fichier} (library_image.py), des images gravées en plus du dessin, sur le calque de la gravure, avec le
    tramage `raster_algo`."""
    data = svg_preview(path, variants, texts, drop_hidden=True)
    welds = []
    objects = import_svg_tree(io.BytesIO(data), layer_for, bed_h_mm, welds=welds)
    if welds:
        weld_names(objects, welds, layer_for(ROLE_CUT))
    if images:
        from laser_studio.vector.library_image import slot_rasters   # PIL et numpy : seulement avec une image
        objects.extend(slot_rasters(path, variants, images, layer_for(ROLE_ENGRAVE), bed_h_mm, raster_algo))
    return objects
