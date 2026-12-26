"""SVG import that keeps the structure of the file ("Importer" (import) button of the vector editor), according to
the W3C SVG specification (SVG 1.1, and SVG 2 where it is more precise): each group (<g>, <a>, nested <svg>,
content of a <use>) becomes a group of the editor (GroupObject), each shape or text an object.

Rendering (what the viewer would draw):
- display:none removes the element and all its content; visibility (hidden, collapse) is inherited, but a child
  may switch back to visible; a zero opacity (accumulated along the groups) hides too;
- cascading styles and inheritance (vector/svg_style.py): presentation attributes, <style> sheet, style
  attribute; fill (black by default), stroke (none by default), fill-opacity, stroke-opacity;
- fill-rule: the "nonzero" rule (default) is converted into a contour readable even-odd, the fill rule of the
  editor;
- <use> (href or xlink:href, x, y, content of a <symbol>), <switch> (first drawable child), nested <svg> (x, y,
  width, height, viewBox, preserveAspectRatio); <defs>, <symbol>, <clipPath>… are not drawn by themselves.

What each element becomes in the editor:
- its layer comes from its color (fill, otherwise stroke), with a tolerance on the hue: black or dark gray ->
  engraving, red -> cut, green -> marking; another color goes to the default SVG layer;
- white (and very light colors) is not a laser color: placed on an engraving, it hollows it (the two objects form
  a Difference, which the user can ungroup); elsewhere, the object arrives on the "Ignoré" (ignored) layer
  (neither engraved nor cut);
- a text becomes an editable text;
- what the viewer would not draw (hidden) is imported onto the "Ignoré" (ignored) layer: neither displayed nor
  engraved, with its layer remembered; the laser head of the object list makes it reappear;
- its name: inkscape:label (the name given in Inkscape), otherwise the first <title> of the element.

    objects = import_svg_tree("drawing.svg", lambda role: layers.layer_for_role(role).id, bed_h_mm=300)

Coordinates: SVG with Y downwards; editor with Y upwards (origin at the bottom left). The caller then places the
drawing (VectorEditorController.import_objects).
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
    """Role of an SVG color: ROLE_ENGRAVE (black, dark gray), ROLE_CUT (red), ROLE_MARK (green), LIGHT (white, very
    light), or None (no color, transparent, gradient, another hue).

    Args:
        color: SVG color.
        current_color: value of the `color` property.

    Returns:
        The role, `LIGHT` or None.
    """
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
    """True for a pure blue, the color of a welded text (see WELD_HUE).

    Args:
        color: SVG color.
        current_color: value of the `color` property.

    Returns:
        True for pure blue.
    """
    parsed = parse_color(color, current_color)
    if parsed is None or parsed[3] <= 0:
        return False
    hue, saturation, value = colorsys.rgb_to_hsv(*(v / 255 for v in parsed[:3]))
    distance = abs(hue * 360.0 - WELD_HUE)
    return saturation >= 0.5 and value >= 0.4 and min(distance, 360.0 - distance) <= WELD_HUE_TOLERANCE


def element_name(elem):
    """Readable name: inkscape:label, otherwise the text of the first child <title>, otherwise the id if someone
    gave it ("CUT", "Coeur", "LAYER_1"); "" for an id generated by software (path42, g5, layer1: lowercase
    letters followed by digits), which teaches nothing.

    Args:
        elem: XML element.

    Returns:
        The name, possibly "".
    """
    label = (_attr(elem, "label") or "").strip()
    if label:
        return label
    for child in elem:
        if _local(child.tag) == "title" and child.text and child.text.strip():
            return child.text.strip()
    ident = (elem.attrib.get("id") or "").strip()
    return "" if re.fullmatch(r"[a-z]+\d+", ident) else ident


class _TreeImport:
    """Walk of the document: `layer_for(role)` gives the identifier of the layer of a role (None: default SVG
    layer).
    """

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
        """Layer according to the role; hidden or white: "Ignoré" (ignored) layer (white remembers the default SVG
        layer). `alpha`: opacity of its paint.

        Args:
            obj: imported object.
            role: role of its paint.
            hidden: not drawn.
            name: its name.
            alpha: opacity of its paint.

        Returns:
            `obj`.
        """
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
        """Editor path (SvgPathObject) of a world path (editor coordinates), or None if it is empty."""
        box = world.boundingRect()
        if world.isEmpty() or (box.width() <= 0 and box.height() <= 0):
            return None
        local = QTransform(1, 0, 0, -1, -box.left(), box.top()).map(world)
        return SvgPathObject(local_path_data=local, source_tag="svg", x_mm=box.left(), y_mm=box.top())

    def _path_object(self, path_mm, role, hidden, name, area=True, alpha=1.0):
        """Object of a path in document mm; `area`: filled area (otherwise contour)."""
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
        """`length(name, default)` for _shape_path: length attribute in user units."""
        font = self._font_size(style)

        def length(name, default=0.0):
            axis = "x" if name in ("x", "width", "rx", "cx", "x1", "x2") else \
                "y" if name in ("y", "height", "ry", "cy", "y1", "y2") else "diag"
            return user_length(elem.attrib.get(name), axis, self.viewport, font, default)
        return length

    def _normalized(self, style, parent_style):
        """Style whose font-size is in user units (em and %: of the parent font)."""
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
        """Own transformation of the element: CSS transform property (SVG 2, takes priority), otherwise the
        transform attribute; transform-origin taken into account for the CSS property.

        Args:
            elem: XML element.
            style: computed style.

        Returns:
            The `QTransform`.
        """
        css = style.get("transform")
        if css and css.strip().lower() != "none":
            origin = transform_origin(style.get("transform-origin") or elem.attrib.get("transform-origin"),
                                      self.viewport, self._font_size(style))
            return css_transform(css, self.viewport, self._font_size(style), origin)
        return parse_transform(elem.attrib.get("transform"))

    # -- formes et textes

    def _shape(self, elem, tag, ctm, style, hidden, name):
        """Objects of a shape: its fill, then its stroke if it is visible (cutting or marking contour as is, dashed
        if stroke-dasharray; dark or white stroke thickened as on screen, on the engraving).

        Args:
            elem: XML element.
            tag: its local name.
            ctm: transformation to mm.
            style: computed style.
            hidden: not drawn.
            name: its name.

        Returns:
            The objects.
        """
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
        """One editable text per line (grouped if there are several). Its color: that of the fill, or of the stroke
        for an outline only text (letters to cut); hidden if neither is visible.

        Args:
            elem: `<text>` element.
            ctm: transformation to mm.
            style: computed style.
            hidden: not drawn.
            name: its name.

        Returns:
            The objects.
        """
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
        """(fraction of the size, minimum in mm) of the stencil bridges requested by `data-stencil-bridge` on a
        cutting text, or None. The minimum (`data-stencil-bridge-min`) keeps a bridge solid at small size.

        Args:
            elem: XML element.

        Returns:
            (ratio, minimum in mm), or None.
        """
        ratio = (_numbers(elem.attrib.get("data-stencil-bridge")) or [0.0])[0]
        if ratio <= 0:
            return None
        minimum = (_numbers(elem.attrib.get("data-stencil-bridge-min")) or [STENCIL_BRIDGE_MIN_MM])[0]
        return ratio, max(0.0, minimum)

    @staticmethod
    def _bridged(obj, width, name):
        """Cutting text as a stencil: the inside of closed letters (a, e, o, p, 0…) would fall off when cutting, it
        stays attached to the material by a bridge of `width` mm (same computation as the "Ponts de pochoir"
        (stencil bridges) of the editor). The text then becomes a path; without closed letters, it remains an
        editable text.

        Args:
            obj: cutting text.
            width: bridge width in mm.
            name: object name.

        Returns:
            A path, or `obj`.
        """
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
        """(fraction of the size, minimum in mm) of the bar requested by `data-weld-bar` on a welded text, or None
        (see library_weld.BarSpec).

        Args:
            elem: XML element.

        Returns:
            (ratio, minimum in mm), or None.
        """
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
        """Coordinates of the content of a nested <svg>: shifted by x, y (parent units), then viewBox within width ×
        height according to preserveAspectRatio. Return (coordinates, viewport of the content).

        Args:
            elem: nested `<svg>`.
            ctm: transformation of the parent.

        Returns:
            (transformation, viewport).
        """
        t = QTransform()
        t.translate(self._number(elem, "x", "x"), self._number(elem, "y", "y"))
        vb = _numbers(elem.attrib.get("viewBox"))
        width = user_length(elem.attrib.get("width", "100%"), "x", self.viewport)
        height = user_length(elem.attrib.get("height", "100%"), "y", self.viewport)
        if len(vb) == 4 and vb[2] > 0 and vb[3] > 0 and width > 0 and height > 0:
            t = viewbox_transform(vb, width, height, elem.attrib.get("preserveAspectRatio")) * t
        return t * ctm, self._viewport_of(elem, width, height)

    def _use(self, elem, ctm, style, depth, hidden, opacity, name):
        """Content of a <use>: the referenced element, placed at x, y, inheriting the style of the <use>."""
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
        """<tag> element designated by "url(#id)", or None."""
        match = re.fullmatch(r"\s*url\(\s*['\"]?#([^'\")]+)['\"]?\s*\)\s*", value or "")
        target = self.ids.get(match.group(1)) if match else None
        return target if target is not None and _local(target.tag) == tag else None

    def _zone_shapes(self, container, ctm, parent_style, mask=False):
        """[(path in document mm, light)] of the shapes and texts of a <clipPath> or <mask>, respecting display,
        visibility, transform, clip-rule (clipPath) and fill-rule (mask).

        Args:
            container: `<clipPath>` or `<mask>`.
            ctm: transformation to mm.
            parent_style: style of the parent.
            mask: the container is a mask.

        Returns:
            [(path, light), …].
        """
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
        """Visible area (document mm, Y downwards) according to clip-path and mask, or None without them.
        objectBoundingBox units: relative to the bounding box of the objects produced by the element.

        Args:
            style: computed style.
            own: transformation of the element.
            objects: objects it produced.

        Returns:
            The visible area, or None.
        """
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
        """Bounding box of the objects (editor coordinates) brought back into the user coordinates of the element."""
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
        """The object restricted to the area (editor coordinates), or None if nothing remains. A surface is cut; a
        contour (cutting, marking) keeps its parts inside the area; a text remains editable if it is entirely
        inside the area, otherwise it becomes a path.

        Args:
            obj: imported object.
            zone: visible area.

        Returns:
            The object, its replacement, or None.
        """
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
        """Objects of `elem` and of its content, in drawing order (from bottom to top). `hidden`: an ancestor is not
        drawn (display:none); `opacity`: accumulated opacity of the ancestors.

        Args:
            elem: XML element.
            ctm: transformation to mm.
            parent_style: style of the parent.
            depth: depth in the tree.
            hidden: an ancestor is not drawn.
            opacity: accumulated opacity.

        Returns:
            The objects, from bottom to top.
        """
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
    """The objects of an import (from bottom to top, groups included), where each engraving covered by white becomes
    a Difference: it, minus the white objects placed on top. A white that hollows leaves the "Ignoré" (ignored)
    layer for this Difference (one copy per engraving if it covers several); an entirely covered engraving moves
    to "Ignoré", like everything that is not seen.

    Args:
        objects: imported objects, from bottom to top.

    Returns:
        The new list.
    """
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
    """World path of the object, ignored objects of a group included (bounding box for objectBoundingBox).

    Args:
        obj: drawing object.

    Returns:
        The `QPainterPath`.
    """
    if isinstance(obj, GroupObject):
        return obj.world_transform().map(obj.full_local_path())
    return obj.world_path()


def _without_transform(elem):
    """Copy of the element without its transform attribute (replaced by the CSS transform property)."""
    copy = ET.Element(elem.tag, {k: v for k, v in elem.attrib.items() if k != "transform"})
    copy.text, copy.tail = elem.text, elem.tail
    copy.extend(list(elem))
    return copy


# Logiciels dont le « px » n'est pas celui de CSS (96 par pouce) : (repère dans le fichier, px par pouce).
LEGACY_PX = 90.0          # Inkscape avant 0.92
ILLUSTRATOR_PX = 72.0     # Adobe Illustrator


def document_px_mm(path, root):
    """Size of a px of the document in mm: 25.4 / 96 (CSS, the rule), except for Inkscape files older than 0.92 (90
    px per inch) and Adobe Illustrator ones (72 px per inch), which did not follow it. Only counts for a document
    whose size is in px or without unit.

    Args:
        path: SVG file, or an open file.
        root: root element.

    Returns:
        Size of a px in mm.
    """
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
    """Objects of the SVG `path`, from bottom to top: one group per group of the file. `layer_for(role)`: identifier
    of the layer of a role (ROLE_ENGRAVE, ROLE_CUT, ROLE_MARK) or, for None, of the default SVG layer. Raise
    SvgImportError if the file is unreadable. `welds`: list receiving the blue texts (not imported), so that the
    caller welds them to the cuts (import_library_svg); None: they are imported like the other texts. `skipped`:
    Counter receiving what the editor cannot read and that was visible in the file (SKIPPED_IMAGE…).

    Args:
        path: SVG file or file object.
        layer_for: function giving the layer of a role.
        bed_h_mm: bed height.
        welds: list receiving the blue texts, or None.
        skipped: `Counter` of unread elements, or None.

    Returns:
        The objects, from bottom to top.

    Raises:
        SvgImportError: unreadable file.
    """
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
    """{"count": imported objects, "hidden": of which hidden or white ("Ignoré" (ignored) layer), "layers": layers
    used} for the end of import message; `layers`: LayersModel.

    Args:
        objects: imported objects.
        layers: the `LayersModel`.

    Returns:
        Dictionary with `count`, `hidden` and `layers`.
    """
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
    """Library model: the chosen options (`variants`) and the entered texts (`texts`) are applied to the file
    (svg_import.svg_preview), which is then read like an ordinary SVG. What is hidden (unchosen options) is
    removed from it beforehand: nothing arrives on the "Ignoré" (ignored) layer. `images`: {image area: file}
    (library_image.py), engraved images in addition to the drawing, on the engraving layer, with the
    `raster_algo` dithering.

    Args:
        path: model file.
        layer_for: function giving the layer of a role.
        bed_h_mm: bed height.
        variants: chosen options.
        texts: entered texts.
        images: {image area: file}.
        raster_algo: dithering.

    Returns:
        The objects.
    """
    data = svg_preview(path, variants, texts, drop_hidden=True)
    welds = []
    objects = import_svg_tree(io.BytesIO(data), layer_for, bed_h_mm, welds=welds)
    if welds:
        weld_names(objects, welds, layer_for(ROLE_CUT))
    if images:
        from laser_studio.vector.library_image import slot_rasters   # PIL et numpy : seulement avec une image
        objects.extend(slot_rasters(path, variants, images, layer_for(ROLE_ENGRAVE), bed_h_mm, raster_algo))
    return objects
