"""Objets du dessin vectoriel : texte, forme, tracé SVG (VectorObject et
ses sous-classes). Position en mm, rotation, miroirs, calque ; leur tracé
est un QPainterPath (QtGui), sans widget."""
import math
import uuid
from PyQt6.QtCore import QPointF
from PyQt6.QtGui import QFont, QFontMetricsF, QPainterPath, QTransform, QPolygonF
from laser_studio.vector import bezier_nodes, bezier_path, boolean_ops, fill_rule, sketch as sketch_model, text_fields
from laser_studio.vector.text_on_arc import arc_placements
from laser_studio.vector.text_on_path import path_placements, anchor_offset_mm

# Calque « Ignoré » : l'objet n'est ni affiché ni gravé ni découpé. Ce n'est pas un calque du modèle des
# calques (models/layers.py) : la génération, qui ne prend que les calques actifs, le saute d'elle-même.
# L'objet garde son calque d'avant (saved_layer_id) pour le retrouver.
IGNORED_LAYER_ID = "__ignored__"


class VectorObject:
    """Classe de base : position (mm), rotation, miroirs, calque associé.
    Position dans le repère machine : origine en bas à gauche de la zone de travail, Y vers le haut. Le tracé
    local (local_path), lui, a son Y vers le bas (convention Qt) ; world_transform() le retourne.
    """
    kind = "generic"
    # Objet sans géométrie propre (une image liée à sa pièce) : il suit son groupe sans compter dans son contour.
    is_attachment = False

    def __init__(self, x_mm=10.0, y_mm=10.0, rotation_deg=0.0,
                 mirror_h=False, mirror_v=False, layer_id=None, obj_id=None):
        self.id = obj_id or uuid.uuid4().hex[:8]
        self.x_mm = x_mm
        self.y_mm = y_mm
        self.rotation_deg = rotation_deg
        self.mirror_h = mirror_h
        self.mirror_v = mirror_v
        self.layer_id = layer_id

    def local_path(self) -> QPainterPath:
        """Doit renvoyer un QPainterPath en mm, centré sur l'origine locale (0,0)."""
        raise NotImplementedError

    def world_transform(self) -> QTransform:
        """Repère 'monde' = origine en BAS-GAUCHE de la zone de travail, Y croissant
        vers le HAUT (comme le repère machine / GRBL), directement exploitable pour
        le G-Code sans inversion supplémentaire. Les tracés locaux (police de
        caractères, formes) sont eux nativement en Y descendant (convention Qt) :
        on applique donc par défaut une inversion verticale (sy=-1) pour les faire
        correspondre au repère monde Y-haut, ce qui replace aussi correctement
        l'ancre du texte (le haut du texte reste 'en haut'). Cocher 'Miroir
        Vertical' annule cette inversion, produisant un miroir par rapport au
        rendu normal, comme attendu.
        """
        t = QTransform()
        t.translate(self.x_mm, self.y_mm)
        t.rotate(self.rotation_deg)
        sx = -1.0 if self.mirror_h else 1.0
        sy = 1.0 if self.mirror_v else -1.0
        t.scale(sx, sy)
        return t

    def world_path(self) -> QPainterPath:
        return self.world_transform().map(self.local_path())

    # Ponts de maintien posés à la souris (outil Modifier › Pont) : gardés en fractions de la boîte du tracé local,
    # pour suivre l'objet quand il bouge, tourne ou change de taille ; relus par vector/layer_data.py.
    def world_tab_points(self):
        """Ponts posés à la souris, en mm (repère monde)."""
        fractions = getattr(self, "tab_points", None)
        if not fractions:
            return []
        box, transform = self.local_path().boundingRect(), self.world_transform()
        points = (transform.map(QPointF(box.left() + u * box.width(), box.top() + v * box.height()))
                  for u, v in fractions)
        return [(p.x(), p.y()) for p in points]

    def set_world_tab_points(self, points):
        """Remplace les ponts posés à la souris par `points` ((x, y) en mm, repère monde)."""
        inverse, ok = self.world_transform().inverted()
        box = self.local_path().boundingRect()
        if not ok or box.width() <= 0 or box.height() <= 0:
            self.tab_points = []
            return
        local = (inverse.map(QPointF(*point)) for point in points)
        self.tab_points = [[(p.x() - box.left()) / box.width(), (p.y() - box.top()) / box.height()] for p in local]

    def engraving_parts(self):
        """[(calque, tracé monde)] à graver : l'objet entier sur son calque. Un simple groupe donne ceux de
        ses objets (chacun sur son calque, avec son remplissage). Rien pour une ligne de construction."""
        return [] if self.is_construction() else [(self.layer_id, self.world_path())]

    def raster_parts(self):
        """[(objet raster, transformation)] : les images liées à cet objet, avec la transformation qui mène leur
        repère local (voir RasterObject) au repère LOCAL de cet objet. Vide pour un objet sans image."""
        return []

    def display_world_path(self):
        """Tracé monde affiché : celui de l'objet (un groupe n'y met pas ses objets masqués)."""
        return self.world_path()

    def display_parts(self):
        """[(calque, tracé monde)] affichés : rien pour un objet masqué (œil), sinon engraving_parts."""
        return [] if self.is_hidden() else [(self.layer_id, self.display_world_path())]

    def set_layer(self, layer_id):
        """Change le calque de l'objet (et de tous ceux d'un groupe)."""
        self.layer_id = layer_id

    # -- masquer, ignorer

    def is_hidden(self):
        """Masqué à l'affichage (œil de la liste des objets) ; il reste gravé."""
        return bool(getattr(self, "hidden", False))

    def is_construction(self):
        """Ligne de construction (touche X) : dessinée en pointillés, accroche le dessin, jamais gravée."""
        return bool(getattr(self, "construction", False))

    def is_locked(self):
        """Verrouillé (cadenas de la liste des objets) : ni cliqué ni transformé sur le canevas ; il reste gravé
        et se choisit dans la liste."""
        return bool(getattr(self, "locked", False))

    def is_ignored(self):
        """Sur le calque « Ignoré » : ni affiché, ni gravé, ni découpé."""
        return self.layer_id == IGNORED_LAYER_ID

    def set_ignored(self, ignored, fallback_layer_id=None):
        """Met l'objet sur le calque « Ignoré » en retenant son calque, ou le lui rend (à défaut
        `fallback_layer_id`, si le calque retenu n'existe plus ou n'a jamais été noté)."""
        if ignored and not self.is_ignored():
            self.saved_layer_id = self.layer_id
            self.layer_id = IGNORED_LAYER_ID
        elif not ignored and self.is_ignored():
            self.layer_id = getattr(self, "saved_layer_id", None) or fallback_layer_id

    def to_dict(self):
        d = dict(self.__dict__)
        d["kind"] = self.kind
        return d

    def deferred_dict(self):
        """to_dict() pour la sauvegarde automatique : mêmes clés, mais une valeur longue à calculer est une
        fonction sans argument, à appeler dans un autre thread (laser_common.files.json_pieces)."""
        return self.to_dict()

    @staticmethod
    def from_dict(d):
        kind = d.get("kind")
        if kind == "group":
            return GroupObject.from_dict(d)
        if kind == "raster":
            return RasterObject.from_dict(d)
        if kind == "text":
            obj = TextObject.__new__(TextObject)
            obj.__dict__.update({k: v for k, v in d.items() if k != "kind"})
        elif kind == "shape":
            obj = ShapeObject.__new__(ShapeObject)
            obj.__dict__.update({k: v for k, v in d.items() if k != "kind"})
        elif kind == "svg_path":
            obj = SvgPathObject.from_dict(d)
        elif kind == "sketch":
            obj = SketchObject.__new__(SketchObject)
            obj.__dict__.update({k: v for k, v in d.items() if k != "kind"})
            obj.sketch = sketch_model.copy_sketch(obj.sketch)
        else:
            raise ValueError(f"Type d'objet vectoriel inconnu : {kind}")
        return obj


# Champs qui placent un objet sans changer son tracé local : hors de la clé du cache des textes soudés, et gardés
# quand une forme devient un tracé (path_ops.as_path).
PLACEMENT_FIELDS = {"id", "x_mm", "y_mm", "rotation_deg", "mirror_h", "mirror_v", "layer_id", "saved_layer_id",
                    "hidden", "locked", "name", "construction", "tab_points"}
# Tracés des textes soudés, par réglages du texte ; les plus anciens partent au-delà de _WELDED_TEXT_MAX.
_WELDED_TEXT = {}
_WELDED_TEXT_MAX = 256


class TextObject(VectorObject):
    """Texte vectoriel basé sur une vraie police système (contours réels, pas de
    police 5x7). Prend en charge miroir H/V et orientation horizontale/verticale."""
    kind = "text"
    _REF_PT = 200.0  # taille de référence (grande) pour un rendu de courbes précis

    def __init__(self, text="TEXTE", font_family="Arial", size_mm=10.0,
                 bold=False, italic=False, vertical=False,
                 letter_spacing_mm=0.0, arc_radius_mm=0.0, arc_inside=False,
                 arc_center_deg=None, follow_points=None, follow_closed=False, follow_center=0.5,
                 follow_reverse=False, follow_gap_mm=0.0, text_anchor="above", follow_guide_id=None,
                 stretch_x=1.0, **kwargs):
        super().__init__(**kwargs)
        self.text = text
        self.font_family = font_family
        self.size_mm = size_mm
        self.bold = bold
        self.italic = italic
        self.vertical = vertical
        self.letter_spacing_mm = letter_spacing_mm
        # Étirement horizontal du texte droit (1 = largeur naturelle des lettres) ; sans effet sur un cercle ou
        # un tracé.
        self.stretch_x = stretch_x
        # Texte sur un cercle : rayon de la ligne de base (0 = texte droit), côté (extérieur / intérieur)
        # et angle où le texte est centré (None = en haut pour l'extérieur, en bas pour l'intérieur).
        self.arc_radius_mm = arc_radius_mm
        self.arc_inside = arc_inside
        self.arc_center_deg = arc_center_deg
        # Texte le long d'un objet existant : copie du tracé (mm, relative à l'origine de l'objet, Y vers
        # le haut ; None = texte droit), position du centre du texte sur ce tracé (0 à 1), sens inversé et
        # décalage de la ligne de base. Prioritaire sur le texte sur un cercle.
        self.follow_points = follow_points
        self.follow_closed = follow_closed
        self.follow_center = follow_center
        self.follow_reverse = follow_reverse
        self.follow_gap_mm = follow_gap_mm
        # Position des lettres par rapport au trait (cercle ou contour) : "above" (posées sur le trait),
        # "center" (centrées sur le trait) ou "below" (accrochées sous le trait). Voir
        # vector.text_on_path.anchor_offset_mm.
        self.text_anchor = text_anchor
        # Identifiant de l'objet dont le contour a été copié : permet de resynchroniser le texte si cet objet
        # change (TextFollowActions.resync).
        self.follow_guide_id = follow_guide_id

    def _font(self):
        font = QFont(self.font_family)
        font.setPointSizeF(self._REF_PT)
        font.setBold(self.bold)
        font.setItalic(self.italic)
        return font

    def _font_metrics_scale(self):
        font = self._font()
        metrics = QFontMetricsF(font)
        ref_height = metrics.ascent() if metrics.ascent() > 0 else self._REF_PT
        return font, metrics, self.size_mm / ref_height

    def text_advances_mm(self):
        """Largeur de chaque lettre, en mm (sans espacement)."""
        _font, metrics, scale = self._font_metrics_scale()
        return [metrics.horizontalAdvance(ch) * scale for ch in self.shown_text]

    def _anchor_shift_mm(self, metrics, scale):
        """Décalage de la ligne de base selon `text_anchor`, le long du haut des lettres."""
        cap = metrics.capHeight() if metrics.capHeight() > 0 else metrics.ascent() * 0.7
        return anchor_offset_mm(getattr(self, "text_anchor", "above"), cap * scale)

    def arc_baseline_radius_mm(self):
        """Rayon réel de la ligne de base d'un texte sur un cercle : le rayon réglé, corrigé de l'ancrage
        (le haut des lettres vise l'extérieur, ou le centre pour un texte à l'intérieur)."""
        _font, metrics, scale = self._font_metrics_scale()
        shift = self._anchor_shift_mm(metrics, scale)
        radius = self.arc_radius_mm - shift if getattr(self, "arc_inside", False) else self.arc_radius_mm + shift
        return max(radius, 0.1)

    @property
    def shown_text(self):
        """Le texte dessiné et gravé : ses champs ({date}, {n}…) remplacés (vector/text_fields.py)."""
        return text_fields.expand(self.text)

    def local_path(self) -> QPainterPath:
        """Lettres soudées : là où deux lettres se touchent (espacement serré, police manuscrite), la règle
        pair-impair de l'éditeur laisserait un trou non gravé (vector.fill_rule). Mis en cache : le canevas
        redemande le tracé à chaque affichage, et la soudure compare deux images."""
        key = tuple((name, repr(value)) for name, value in sorted(self.__dict__.items())
                    if name not in PLACEMENT_FIELDS) + (self.shown_text,)      # {date} change avec le jour
        path = _WELDED_TEXT.get(key)
        if path is None:
            if len(_WELDED_TEXT) >= _WELDED_TEXT_MAX:
                _WELDED_TEXT.pop(next(iter(_WELDED_TEXT)))
            path = _WELDED_TEXT[key] = fill_rule.welded(self._glyph_path())
        return QPainterPath(path)

    def _glyph_path(self) -> QPainterPath:
        font, metrics, scale = self._font_metrics_scale()

        # getattr : un projet enregistré avant le texte sur arc / sur tracé n'a pas ces champs.
        if not self.vertical and getattr(self, "follow_points", None):
            return self._follow_path(font, metrics, scale)
        if not self.vertical and getattr(self, "arc_radius_mm", 0.0) > 0:
            return self._arc_path(font, metrics, scale)

        # getattr : un projet enregistré avant l'étirement n'a pas ce champ.
        stretch = max(getattr(self, "stretch_x", 1.0), 1e-3)
        raw_path = QPainterPath()
        if not self.vertical:
            raw_path.addText(0, 0, font, self.shown_text)
            if self.letter_spacing_mm:
                # Espacement additionnel : reconstruit lettre par lettre
                raw_path = QPainterPath()
                cursor_x = 0.0
                extra_advance = self.letter_spacing_mm / max(scale * stretch, 1e-6)   # mm réels, après étirement
                for ch in self.shown_text:
                    p = QPainterPath()
                    p.addText(cursor_x, 0, font, ch)
                    raw_path.addPath(p)
                    cursor_x += metrics.horizontalAdvance(ch) + extra_advance
        else:
            # Orientation verticale : une lettre sous l'autre
            line_height = metrics.ascent() + metrics.descent()
            extra = self.letter_spacing_mm / max(scale, 1e-6)
            cursor_y = 0.0
            for ch in self.shown_text:
                if ch == " ":
                    cursor_y += line_height + extra
                    continue
                p = QPainterPath()
                p.addText(0, cursor_y, font, ch)
                raw_path.addPath(p)
                cursor_y += line_height + extra

        # Réancre l'origine locale (0,0) sur le coin BAS-GAUCHE du texte
        # (cohérent avec les formes et le repère machine bas-gauche/Y-haut) :
        # X/Y désignent le coin bas-gauche du bloc de texte, pas son centre.
        bbox = raw_path.boundingRect()
        reanchor = QTransform()
        reanchor.translate(-bbox.left(), -bbox.bottom())
        path = reanchor.map(raw_path)
        return QTransform().scale(scale * stretch, scale).map(path)


    def _arc_path(self, font, metrics, scale) -> QPainterPath:
        """Texte posé sur un cercle : chaque lettre reste rigide, placée et tournée selon
        `vector.text_on_arc.arc_placements` (le calcul pur est testé sans Qt). Le chemin est construit
        en Y vers le haut, comme le repère monde, puis remis en Y vers le bas (repère local Qt)."""
        chars = list(self.shown_text)
        advances = [metrics.horizontalAdvance(ch) * scale for ch in chars]
        spots = arc_placements(advances, self.arc_baseline_radius_mm(),
                               getattr(self, "arc_center_deg", None),
                               bool(getattr(self, "arc_inside", False)),
                               self.letter_spacing_mm)
        out = QPainterPath()
        for ch, advance, (px, py, rotation) in zip(chars, advances, spots):
            if ch.isspace():
                continue
            glyph = QPainterPath()
            glyph.addText(0, 0, font, ch)
            t = QTransform()
            t.translate(px, py)
            t.rotate(rotation)
            t.translate(-advance / 2.0, 0)
            t.scale(scale, -scale)
            out.addPath(t.map(glyph))
        out = QTransform().scale(1, -1).map(out)
        bbox = out.boundingRect()
        reanchor = QTransform()
        reanchor.translate(-bbox.left(), -bbox.bottom())
        return reanchor.map(out)

    def _follow_path(self, font, metrics, scale) -> QPainterPath:
        """Texte posé le long d'un tracé quelconque (copie du contour d'un autre objet) : chaque lettre reste
        rigide, placée et tournée selon `vector.text_on_path.path_placements` (calcul pur, testé sans Qt).
        Pas de réancrage : l'origine de l'objet reste celle du tracé, donc modifier le texte ne le décale pas."""
        chars = list(self.shown_text)
        advances = [metrics.horizontalAdvance(ch) * scale for ch in chars]
        try:
            spots = path_placements(advances, self.follow_points,
                                    getattr(self, "follow_center", None),
                                    self.letter_spacing_mm,
                                    bool(getattr(self, "follow_reverse", False)),
                                    getattr(self, "follow_gap_mm", 0.0) + self._anchor_shift_mm(metrics, scale))
        except ValueError:      # tracé inutilisable (un seul point, longueur nulle)
            return QPainterPath()
        out = QPainterPath()
        for ch, advance, (px, py, rotation) in zip(chars, advances, spots):
            if ch.isspace():
                continue
            glyph = QPainterPath()
            glyph.addText(0, 0, font, ch)
            t = QTransform()
            t.translate(px, py)
            t.rotate(rotation)
            t.translate(-advance / 2.0, 0)
            t.scale(scale, -scale)
            out.addPath(t.map(glyph))
        return QTransform().scale(1, -1).map(out)


SPIRAL_POINTS_PER_TURN = 36


class ShapeObject(VectorObject):
    """Formes géométriques simples : rectangle (coins arrondis possibles), ellipse, polygone régulier, étoile."""
    kind = "shape"
    # Types : "Rectangle", "Ellipse", POLYGON, STAR ; "Ligne" ne se crée plus (outil Trait retiré), relue dans les
    # anciens projets.
    POLYGON = "Polygone Régulier"
    STAR = "Étoile"
    SPIRAL = "Spirale"          # spirale d'Archimède ouverte : `sides` est son nombre de tours
    # Formes dont le nombre (côtés, branches, tours) se règle dans les propriétés.
    COUNTED = (POLYGON, STAR, SPIRAL)
    # Formes dont les coins peuvent s'arrondir (corner_radius_mm).
    ROUNDABLE = ("Rectangle", POLYGON, STAR)

    def __init__(self, shape_type="Rectangle", width_mm=20.0, height_mm=15.0,
                 sides=6, corner_radius_mm=0.0, inner_ratio=0.5, **kwargs):
        super().__init__(**kwargs)
        self.shape_type = shape_type
        self.width_mm = width_mm
        self.height_mm = height_mm
        self.sides = sides  # polygone régulier : côtés ; étoile : branches
        self.corner_radius_mm = corner_radius_mm
        self.inner_ratio = inner_ratio      # étoile : rayon intérieur / rayon extérieur

    def local_path(self) -> QPainterPath:
        path = QPainterPath()
        w, h = self.width_mm, self.height_mm
        radius = max(0.0, float(getattr(self, "corner_radius_mm", 0.0) or 0.0))
        if self.shape_type == "Rectangle":
            radius = min(radius, w / 2, h / 2)
            if radius > 1e-6:
                path.addRoundedRect(0, 0, w, h, radius, radius)
            else:
                path.addRect(0, 0, w, h)
        elif self.shape_type == "Ellipse":
            path.addEllipse(0, 0, w, h)
        elif self.shape_type == "Ligne":
            path.moveTo(0, 0)
            path.lineTo(w, 0)
        elif self.shape_type in (self.POLYGON, self.STAR):
            path = rounded_polygon_path(self.vertices(), radius)
        elif self.shape_type == self.SPIRAL:
            points = self.vertices()
            path.moveTo(*points[0])
            for x, y in points[1:]:
                path.lineTo(x, y)

        # Réancre l'origine locale (0,0) sur le coin BAS-GAUCHE du bounding
        # box de la forme (cohérent avec le repère machine bas-gauche/Y-haut).
        # X/Y désignent ainsi le COIN de la forme, pas son centre — c'est ce
        # qui manquait : avec un centrage, taper X=10 plaçait le CENTRE à
        # 10mm, donc le bord gauche réel à 10 - largeur/2, ce qui donnait
        # l'impression que la position tapée n'était jamais respectée.
        bbox = path.boundingRect()
        reanchor = QTransform()
        reanchor.translate(-bbox.left(), -bbox.bottom())
        return reanchor.map(path)

    def vertices(self):
        """Sommets (x, y) d'un polygone régulier ou d'une étoile autour de (0, 0), un sommet en haut (Y vers le
        bas, repère local)."""
        r = min(self.width_mm, self.height_mm) / 2.0
        if self.shape_type == self.SPIRAL:
            # Du centre vers l'extérieur, le rayon croît d'un pas égal à chaque tour ; un point tous les 10°.
            count = max(1, int(self.sides)) * SPIRAL_POINTS_PER_TURN
            return [(r * k / count * math.cos(-math.pi / 2 + 2 * math.pi * k / SPIRAL_POINTS_PER_TURN),
                     r * k / count * math.sin(-math.pi / 2 + 2 * math.pi * k / SPIRAL_POINTS_PER_TURN))
                    for k in range(count + 1)]
        n = max(3, int(self.sides))
        if self.shape_type == self.STAR:
            inner = r * min(max(float(getattr(self, "inner_ratio", 0.5)), 0.05), 0.95)
            return [((r if i % 2 == 0 else inner) * math.cos(-math.pi / 2 + math.pi * i / n),
                     (r if i % 2 == 0 else inner) * math.sin(-math.pi / 2 + math.pi * i / n)) for i in range(2 * n)]
        return [(r * math.cos(-math.pi / 2 + 2 * math.pi * i / n), r * math.sin(-math.pi / 2 + 2 * math.pi * i / n))
                for i in range(n)]


def rounded_polygon_path(points, radius):
    """Polygone fermé de `points` [(x, y)], chaque coin arrondi d'un arc de `radius` (borné pour ne pas dépasser
    la moitié des côtés voisins) ; sans rayon, le polygone tel quel."""
    path = QPainterPath()
    n = len(points)
    if radius <= 1e-6 or n < 3:
        path.addPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
        path.closeSubpath()
        return path
    cuts = []
    for i in range(n):
        (px, py), (x, y), (qx, qy) = points[i - 1], points[i], points[(i + 1) % n]
        a, b = (px - x, py - y), (qx - x, qy - y)
        la, lb = math.hypot(*a), math.hypot(*b)
        if la < 1e-9 or lb < 1e-9:
            cuts.append(((x, y), (x, y), (x, y)))
            continue
        cos = max(-1.0, min(1.0, (a[0] * b[0] + a[1] * b[1]) / (la * lb)))
        half = math.acos(cos) / 2
        d = min(radius / max(math.tan(half), 1e-6), la / 2, lb / 2)
        cuts.append(((x + a[0] / la * d, y + a[1] / la * d), (x, y), (x + b[0] / lb * d, y + b[1] / lb * d)))
    path.moveTo(*cuts[0][2])
    for i in range(1, n + 1):
        start, corner, end = cuts[i % n]
        path.lineTo(*start)
        path.quadTo(QPointF(*corner), QPointF(*end))
    path.closeSubpath()
    return path


class RasterObject(VectorObject):
    """Image gravée en raster, liée à sa pièce : elle se déplace, pivote, se retourne et s'imbrique avec le groupe
    qui la contient, et se grave avec le moteur raster (gcode/raster_objects.py), pas comme un tracé.

    L'image (niveaux de gris, 255 = blanc, intact) et son masque (la pièce : hors masque, rien n'est gravé) sont
    enregistrés ensemble en PNG base64 (`image_b64`, voir gcode.raster_objects.encode_image). `width_mm` et
    `height_mm` sont la taille de gravure ; `algo` le tramage propre à l'image ("" : le dernier
    choisi) ; `settings` ses réglages, aux noms de models/image_settings.ImageSettings : réglages
    photo (image.dithering.IMAGE_SETTINGS, dont l'effet bande dessinée et « telle quelle »), matière, recadrage
    `crop` et résolution `lines_mm` ; vide : image neutre. Ils s'appliquent à l'aperçu et à la gravure sans
    toucher à l'image enregistrée ; les miroirs sont ceux de l'objet (mirror_h, mirror_v).
    Comme une forme, son repère local a l'origine en bas à gauche (X/Y = ce coin).

        group = GroupObject([RasterObject(image_b64=..., width_mm=30, height_mm=20), outline_object])
    """
    kind = "raster"
    is_attachment = True

    def __init__(self, image_b64="", width_mm=20.0, height_mm=15.0, algo="", name="", settings=None, **kwargs):
        super().__init__(**kwargs)
        self.image_b64 = image_b64
        self.width_mm = float(width_mm)
        self.height_mm = float(height_mm)
        self.algo = algo
        self.name = name
        self.settings = dict(settings or {})

    def local_path(self) -> QPainterPath:
        """Le cadre de l'image (origine locale en bas à gauche, comme un rectangle)."""
        path = QPainterPath()
        path.addRect(0.0, -self.height_mm, self.width_mm, self.height_mm)
        return path

    def engraving_parts(self):
        """Rien : une image ne se grave pas comme un tracé (voir raster_parts)."""
        return []

    def display_parts(self):
        return []

    def raster_parts(self):
        return [] if self.is_ignored() else [(self, QTransform())]

    def image_arrays(self):
        """(gris, masque) uint8 de l'image ; décodés une fois (cache)."""
        from laser_studio.gcode.raster_objects import decode_image
        cache = self.__dict__.get("_arrays")
        if cache is None or cache[0] != self.image_b64:
            cache = (self.image_b64,) + decode_image(self.image_b64)
            self.__dict__["_arrays"] = cache
        return cache[1], cache[2]

    def cropped_arrays(self):
        """(gris, masque) de la partie gardée de l'image : son recadrage `settings["crop"]` (gauche, haut, droite,
        bas, en pixels de l'image enregistrée, qui reste entière pour pouvoir élargir le cadre ensuite)."""
        gray, alpha = self.image_arrays()
        crop = self.settings.get("crop")
        if crop:
            left, top, right, bottom = (int(v) for v in crop)
            gray, alpha = gray[top:bottom, left:right], alpha[top:bottom, left:right]
        return gray, alpha

    def engraving_gray(self):
        """Image à graver : la partie gardée avec ses réglages photo (`settings`), à sa résolution ; en cache."""
        # import ici : le modèle reste chargeable sans PIL ni numba (tests, démarrage)
        from laser_studio.image.dithering import apply_settings
        gray, _alpha = self.cropped_arrays()
        key = (self.image_b64, repr(sorted(self.settings.items())))
        cache = self.__dict__.get("_engraving")
        if cache is None or cache[0] != key:
            cache = (key, apply_settings(gray, self.settings, gray.shape[1] / max(self.width_mm, 1e-6)))
            self.__dict__["_engraving"] = cache
        return cache[1]

    def lines_mm(self):
        """Résolution de gravure propre à l'image (lignes/mm), ou 0 : celle du job."""
        return float(self.settings.get("lines_mm") or 0.0)

    def set_image(self, gray, alpha=None, encoded=None):
        """Remplace l'image (tableaux uint8). `encoded` : encode_image(gray, alpha) déjà fait (dans un fil à part,
        par la Séparation) ; les tableaux sont alors gardés tels quels, sans les relire du PNG."""
        from laser_studio.gcode.raster_objects import encode_image
        self.image_b64 = encoded or encode_image(gray, alpha)
        self.__dict__.pop("_arrays", None)
        self.__dict__.pop("_preview", None)
        if encoded:
            import numpy as np      # import ici : comme encode_image, seulement quand une image change
            gray = np.array(gray, dtype=np.uint8)
            alpha = np.full(gray.shape, 255, np.uint8) if alpha is None else np.array(alpha, dtype=np.uint8)
            self.__dict__["_arrays"] = (self.image_b64, gray, alpha)

    def place_like(self, world):
        """Reprend, à partir de `world` (QTransform du repère local -> plateau, miroir compris), la position, la
        rotation et les miroirs de l'objet : pour libérer l'image d'un groupe retourné."""
        angle = math.atan2(world.m12(), world.m11())
        det = world.m11() * world.m22() - world.m12() * world.m21()
        self.rotation_deg = math.degrees(angle) % 360.0
        self.mirror_h = False
        self.mirror_v = det > 0         # sans miroir, la matrice locale -> plateau a son déterminant négatif
        self.x_mm, self.y_mm = world.dx(), world.dy()

    def to_dict(self):
        d = {k: v for k, v in self.__dict__.items() if not k.startswith("_")}
        d["kind"] = self.kind
        return d

    @staticmethod
    def from_dict(d):
        obj = RasterObject.__new__(RasterObject)
        obj.__dict__.update({k: v for k, v in d.items() if k != "kind"})
        obj.__dict__.setdefault("image_b64", "")
        obj.__dict__.setdefault("algo", "")
        obj.__dict__.setdefault("name", "")
        obj.__dict__["settings"] = dict(d.get("settings") or {})
        return obj


class SvgPathObject(VectorObject):
    """Objet issu d'un import SVG « dégroupé » : un tracé FIXE (contrairement
    au texte ou aux formes simples, il n'est pas régénéré à partir de
    paramètres — c'est la géométrie exacte extraite du fichier SVG source).
    Redimensionnable via scale_x/scale_y (voir AssignLayerDialog)."""
    kind = "svg_path"

    def __init__(self, local_path_data=None, source_tag="", scale_x=1.0, scale_y=1.0, **kwargs):
        super().__init__(**kwargs)
        self._local_path_data = local_path_data if local_path_data is not None else QPainterPath()
        self.source_tag = source_tag  # ex: "path", "rect"... juste informatif
        self.scale_x = scale_x
        self.scale_y = scale_y

    def local_path(self) -> QPainterPath:
        sx = getattr(self, "scale_x", 1.0)
        sy = getattr(self, "scale_y", 1.0)
        if sx == 1.0 and sy == 1.0:
            return QPainterPath(self._local_path_data)
        t = QTransform()
        t.scale(sx, sy)
        return t.map(self._local_path_data)

    def to_dict(self):
        return {key: value() if callable(value) else value for key, value in self.deferred_dict().items()}

    def deferred_dict(self):
        d = dict(self.__dict__)
        path = QPainterPath(d.pop("_local_path_data"))      # copie (partagée par Qt) : l'objet peut changer ensuite
        d["kind"] = self.kind
        # Le QPainterPath ne se sérialise pas tel quel : ses nœuds, courbes comprises (`_local_nodes`), et
        # aussi ses polygones (`_local_polys`, courbes aplaties), seuls lus par Laser Studio 3.0.3 et avant.
        d["_local_nodes"] = lambda: bezier_nodes.to_data(bezier_path.path_to_subpaths(path, kinds=False))
        d["_local_polys"] = lambda: [[(p.x(), p.y()) for p in poly] for poly in path.toSubpathPolygons(QTransform())]
        return d

    @staticmethod
    def from_dict(d):
        obj = SvgPathObject.__new__(SvgPathObject)
        data = dict(d)
        polys = data.pop("_local_polys", [])
        nodes = data.pop("_local_nodes", None)
        data.pop("kind", None)
        if nodes is not None:
            path = bezier_path.subpaths_to_path(bezier_nodes.from_data(nodes))
        else:                                       # projet d'avant les nœuds : courbes déjà aplaties
            path = QPainterPath()
            for poly in polys:
                if not poly:
                    continue
                path.moveTo(poly[0][0], poly[0][1])
                for (x, y) in poly[1:]:
                    path.lineTo(x, y)
        obj.__dict__.update(data)
        obj._local_path_data = path
        obj.scale_x = data.get("scale_x", 1.0)
        obj.scale_y = data.get("scale_y", 1.0)
        return obj


class SketchObject(VectorObject):
    """Croquis paramétrique (vector/sketch.py) : points, segments et cercles liés par des contraintes et des cotes.
    `sketch` : le dict du croquis, points en mm dans le repère de l'objet (Y vers le haut, comme le plateau) ; le
    tracé met bout à bout les segments qui se touchent. Toute modification remplace `sketch` (jamais modifié en
    place : les instantanés d'annulation le partagent)."""
    kind = "sketch"

    def __init__(self, sketch=None, **kwargs):
        kwargs.setdefault("x_mm", 0.0)
        kwargs.setdefault("y_mm", 0.0)
        super().__init__(**kwargs)
        self.sketch = sketch if sketch is not None else sketch_model.empty()

    def local_path(self) -> QPainterPath:
        # Repère local en Y vers le bas (convention des objets, retournée par world_transform) : y changé de signe.
        path = QPainterPath()
        points = self.sketch["points"]
        for chain, closed in sketch_model.chains(self.sketch):
            path.moveTo(points[chain[0]][0], -points[chain[0]][1])
            for i in chain[1:]:
                path.lineTo(points[i][0], -points[i][1])
            if closed:
                path.closeSubpath()
        for center, radius in self.sketch["circles"]:
            x, y = points[center]
            path.addEllipse(QPointF(x, -y), radius, radius)
        return path

    def sketch_to_world(self, x, y):
        """Point du croquis (mm) -> plateau (mm)."""
        p = self.world_transform().map(QPointF(x, -y))
        return p.x(), p.y()

    def world_to_sketch(self, x, y):
        inverse, _ok = self.world_transform().inverted()
        p = inverse.map(QPointF(x, y))
        return p.x(), -p.y()

    def to_dict(self):
        d = dict(self.__dict__)
        d["sketch"] = sketch_model.copy_sketch(self.sketch)
        d["kind"] = self.kind
        return d


class GroupObject(VectorObject):
    """Groupe d'objets qui restent entiers (un texte reste un texte, modifiable une fois dégroupé), avec
    une opération (vector/boolean_ops.py) :

    - GROUP : simple groupe, déplacé d'un bloc ; chaque objet garde son calque et son remplissage ;
    - UNION, DIFFERENCE, INTERSECTION, EXCLUSION : les objets, du dessous (`children[0]`) vers le dessus,
      ne forment plus qu'un tracé, rempli et gravé sur le calque du groupe (celui de l'objet du dessous).

    Les objets gardent leur place au moment du groupement (repère monde) ; `origin` est le coin bas-gauche
    de leur ensemble à ce moment-là. Le groupe se déplace, pivote ou se retourne comme un objet : son
    repère local est celui d'un tracé SVG (ancré sur `origin`, Y vers le bas), et placement() ramène les
    objets à leur place actuelle.

        group = GroupObject([dessous, dessus], operation=boolean_ops.DIFFERENCE)
    """
    kind = "group"

    def __init__(self, children=(), operation=boolean_ops.GROUP, origin=None, name="", **kwargs):
        children = list(children)
        if operation not in boolean_ops.OPERATIONS:
            raise ValueError(f"opération inconnue : {operation!r}")
        if origin is None:
            box = QPainterPath()
            for child in children:
                box.addPath(child.world_path())
            rect = box.boundingRect()
            origin = (rect.left(), rect.top())
        kwargs.setdefault("x_mm", origin[0])
        kwargs.setdefault("y_mm", origin[1])
        kwargs.setdefault("layer_id", children[0].layer_id if children else None)
        super().__init__(**kwargs)
        self.children = children
        self.operation = operation
        self.origin = (float(origin[0]), float(origin[1]))
        self.name = name
        self._combined = None

    # -- géométrie

    def is_boolean(self):
        return self.operation != boolean_ops.GROUP

    def invalidate(self):
        """À appeler après avoir changé les objets ou l'opération du groupe."""
        self._combined = None

    def set_operation(self, operation):
        if operation not in boolean_ops.OPERATIONS:
            raise ValueError(f"opération inconnue : {operation!r}")
        self.operation = operation
        if self.is_boolean() and self.children:
            active = self._active_children()
            self.layer_id = active[0].layer_id if active else IGNORED_LAYER_ID
        self.invalidate()

    def move_child(self, child, step):
        """Monte (`step` > 0) ou descend un objet du groupe ; True s'il a bougé."""
        index = next((i for i, c in enumerate(self.children) if c is child), None)
        if index is None:
            return False
        target = max(0, min(len(self.children) - 1, index + step))
        if target == index:
            return False
        self.children.insert(target, self.children.pop(index))
        if self.is_boolean():
            active = self._active_children()
            self.layer_id = active[0].layer_id if active else IGNORED_LAYER_ID
        self.invalidate()
        return True

    def _to_local(self):
        return QTransform(1, 0, 0, -1, -self.origin[0], self.origin[1])

    def raster_parts(self):
        """Les images des objets du groupe (sous-groupes compris), vers le repère local du groupe."""
        to_local = self._to_local()
        parts = []
        for child in self.children:
            if child.is_ignored():
                continue
            parts.extend((raster, transform * child.world_transform() * to_local)
                         for raster, transform in child.raster_parts())
        return parts

    def placement(self):
        """Transformation qui mène les objets de leur place au groupement à leur place actuelle."""
        return self._to_local() * self.world_transform()

    def combined_path(self):
        """Tracé des objets à leur place au groupement, combinés selon l'opération (gardé en cache)."""
        if self._combined is None:
            # Un objet ignoré ne compte pas dans l'opération (ni à l'affichage, ni à la gravure).
            self._combined = boolean_ops.combine([c.world_path() for c in self._active_children()], self.operation)
        return QPainterPath(self._combined)

    def local_path(self) -> QPainterPath:
        return self._to_local().map(self.combined_path())

    def full_local_path(self):
        """Contour de tous les objets du groupe, ignorés compris (repère local) : pour montrer un groupe
        ignoré qu'on vient de choisir dans la liste."""
        def gather(group):
            path = QPainterPath()
            for child in group.children:
                if isinstance(child, GroupObject):
                    path.addPath(child.placement().map(gather(child)))
                else:
                    path.addPath(child.world_path())
            return path
        return self._to_local().map(gather(self))

    def display_local_path(self):
        """Tracé affiché (repère local) : comme local_path, sans les objets masqués d'un œil (ils restent
        gravés)."""
        if not self._has_hidden():
            return self.local_path()
        visible = [c for c in self._active_children() if not c.is_hidden()]
        combined = boolean_ops.combine([c.display_world_path() for c in visible], self.operation)
        return self._to_local().map(combined)

    def _has_hidden(self):
        """Vrai si un objet du groupe (ou d'un sous-groupe) est masqué d'un œil."""
        return any(c.is_hidden() or (isinstance(c, GroupObject) and c._has_hidden()) for c in self.children)

    def display_world_path(self):
        return self.world_transform().map(self.display_local_path())

    def display_parts(self):
        if self.is_hidden():
            return []
        if self.is_boolean():
            return [(self.layer_id, self.display_world_path())]
        placement = self.placement()
        return [(layer, placement.map(path)) for child in self.children for layer, path in child.display_parts()]

    def local_parts(self):
        """[(calque, tracé local)] affichés de chaque objet d'un simple groupe (chacun dans la couleur de son
        calque, sans les objets masqués ni ignorés) ; [] pour une opération booléenne."""
        if self.is_boolean():
            return []
        to_local = self._to_local()
        return [(layer, to_local.map(path)) for child in self.children
                for layer, path in child.display_parts() if layer != IGNORED_LAYER_ID]

    def engraving_parts(self):
        if self.is_construction():
            return []
        if self.is_boolean():
            return [(self.layer_id, self.world_path())]
        placement = self.placement()
        return [(layer, placement.map(path)) for child in self.children for layer, path in child.engraving_parts()]

    def set_layer(self, layer_id):
        self.layer_id = layer_id
        for child in self.children:
            child.set_layer(layer_id)
        self.invalidate()

    def is_ignored(self):
        """Ignoré quand tous ses objets le sont (ou le groupe lui-même, groupe vide)."""
        if not self.children:
            return self.layer_id == IGNORED_LAYER_ID
        return all(child.is_ignored() for child in self.children)

    def set_ignored(self, ignored, fallback_layer_id=None):
        """Ignore (ou rend) tout le groupe : chaque objet retient et retrouve son propre calque."""
        for child in self.children:
            child.set_ignored(ignored, fallback_layer_id)
        self.child_ignored_changed()

    def child_ignored_changed(self):
        """À appeler après avoir ignoré (ou rendu) un objet du groupe : le groupe prend le calque de son premier
        objet non ignoré (« Ignoré » s'il n'en reste aucun), son tracé est recalculé."""
        active = self._active_children()
        self.layer_id = active[0].layer_id if active else IGNORED_LAYER_ID
        self.invalidate()

    def _active_children(self):
        """Objets du groupe qui ne sont pas sur le calque « Ignoré » et qui ont une géométrie : une image liée
        ne compte pas dans le contour du groupe (sauf s'il n'a qu'elle), pour que les pièces s'imbriquent."""
        active = [child for child in self.children if not child.is_ignored()]
        shaped = [child for child in active if not child.is_attachment]
        return shaped or active

    def released_children(self):
        """Les objets du groupe, chacun à sa place actuelle (dégrouper). Un groupe retourné (miroir) donne
        des tracés figés ; sinon chaque objet garde sa nature (texte, forme…), déplacé et pivoté."""
        placement = self.placement()
        mirrored = placement.determinant() < 0
        angle = math.degrees(math.atan2(placement.m12(), placement.m11()))
        released = []
        for child in self.children:
            if mirrored and isinstance(child, RasterObject):
                # Une image se retourne avec le groupe : elle garde son image, avec le miroir dans sa matrice.
                child.place_like(child.world_transform() * placement)
                released.append(child)
                continue
            if mirrored:
                world = placement.map(child.world_path())
                rect = world.boundingRect()
                local = QTransform(1, 0, 0, -1, -rect.left(), rect.top()).map(world)
                released.append(SvgPathObject(local_path_data=local, source_tag=child.kind,
                                              layer_id=child.layer_id, x_mm=rect.left(), y_mm=rect.top()))
                continue
            position = placement.map(QPointF(child.x_mm, child.y_mm))
            child.x_mm, child.y_mm = position.x(), position.y()
            child.rotation_deg = (child.rotation_deg + angle) % 360.0
            released.append(child)
        return released

    # -- enregistrement

    def to_dict(self):
        return {**self.deferred_dict(), "children": [child.to_dict() for child in self.children]}

    def deferred_dict(self):
        d = {k: v for k, v in self.__dict__.items() if not k.startswith("_")}
        d["kind"] = self.kind
        d["children"] = [child.deferred_dict() for child in self.children]
        d["origin"] = list(self.origin)
        return d

    @staticmethod
    def from_dict(d):
        obj = GroupObject.__new__(GroupObject)
        data = {k: v for k, v in d.items() if k not in ("kind", "children")}
        obj.__dict__.update(data)
        obj.children = [VectorObject.from_dict(child) for child in d.get("children") or []]
        obj.operation = data.get("operation", boolean_ops.GROUP)
        obj.origin = tuple(data.get("origin") or (obj.x_mm, obj.y_mm))
        obj.name = data.get("name", "")
        obj._combined = None
        return obj
