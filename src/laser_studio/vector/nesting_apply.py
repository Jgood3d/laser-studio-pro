"""Objets de l'éditeur vectoriel <-> algorithme d'imbrication (vector/nesting.py) : extrait les contours des
objets, regroupe ceux qui vont ensemble (un trou ou un détail gravé suit sa pièce), puis reporte sur les
objets les positions et rotations calculées en gardant chaque groupe rigide. Sans canevas : le contrôleur
(controllers/layout.py) met ensuite la vue à jour."""
from PyQt6.QtGui import QTransform

from laser_studio.vector import nesting as ng
from laser_studio.vector import order as vo


def object_polygons(obj):
    """Contours de l'objet en mm, repère monde (origine en bas à gauche, Y vers le haut)."""
    return [[(pt.x(), pt.y()) for pt in poly] for poly in obj.world_path().toSubpathPolygons(QTransform())]


def build_pieces(objects):
    """(pièces, membres) : `pièces[i]` = tous les contours du groupe i, `membres[i]` = ses objets."""
    pieces, members, _ = build_pieces_with_flags(objects)
    return pieces, members


def build_pieces_with_flags(objects, is_cut=None):
    """(pièces, membres, drapeaux) : comme `build_pieces`, avec pour chaque contour de chaque pièce un booléen,
    vrai si l'objet qui le porte est de découpe (`is_cut(objet)` ; None : tous). Seuls ces contours font des
    creux pour l'imbrication : une gravure sur la pièce n'en fait pas.

    Une image liée (`is_attachment`) suit la pièce de découpe sur laquelle elle est posée, même si son cadre
    dépasse du contour (une photo plus large que le dossier) : elle bouge et tourne avec elle sans compter dans
    son emprise (hors de la pièce, rien n'est gravé). Posée sur aucun contour de découpe, elle garde son
    ancien rôle : son cadre est une pièce qui reçoit les objets qu'il contient."""
    hosts = [o for o in objects if not _is_attachment(o)]
    loose = [o for o in objects if _is_attachment(o)]
    shapes = [object_polygons(o) for o in hosts]
    groups = ng.group_by_containment(shapes)
    pieces = [[poly for idx in group for poly in shapes[idx]] for group in groups]
    members = [[hosts[idx] for idx in group] for group in groups]
    flags = [[True if is_cut is None else bool(is_cut(hosts[idx])) for idx in group for _ in shapes[idx]]
             for group in groups]
    orphans = []
    for obj in loose:
        frame = object_polygons(obj)
        owner = _owner_piece(frame, pieces, flags)
        if owner is None:
            orphans.append((obj, frame))
        else:
            members[owner].append(obj)                    # suit sa pièce ; ses contours ne comptent pas dans l'emprise
    absorbed = set()
    for obj, frame in orphans:
        mine = [k for k in range(len(pieces)) if k not in absorbed and _inside_frame(pieces[k], frame)]
        absorbed.update(mine)
        # La pièce de l'image, avec les pièces (un texte gravé...) que son cadre contient.
        piece = list(frame) + [poly for k in mine for poly in pieces[k]]
        flag = [bool(is_cut(obj)) if is_cut is not None else True] * len(frame) + [f for k in mine for f in flags[k]]
        pieces.append(piece)
        members.append([obj] + [m for k in mine for m in members[k]])
        flags.append(flag)
    keep = [k for k in range(len(pieces)) if k not in absorbed]
    return [pieces[k] for k in keep], [members[k] for k in keep], [flags[k] for k in keep]


def _is_attachment(obj):
    return bool(getattr(obj, "is_attachment", False))


def _frame_samples(frame, count=9):
    """Points répartis dans le cadre (polygone le plus grand de `frame`) : une grille `count` x `count` de son
    rectangle englobant, réduite à ce qui est dans le cadre (il peut être tourné)."""
    polys = [p for p in frame if len(p) >= 3]
    if not polys:
        return [], None
    outline = max(polys, key=vo.polygon_area)
    x0, y0, x1, y1 = ng.bounds_of([outline])
    points = [(x0 + (x1 - x0) * (i + 0.5) / count, y0 + (y1 - y0) * (j + 0.5) / count)
              for i in range(count) for j in range(count)]
    return [pt for pt in points if vo.point_in_polygon(pt[0], pt[1], outline)], outline


def _owner_piece(frame, pieces, flags):
    """Indice de la pièce de découpe qui porte l'image dont le cadre est `frame`, ou None : celle dont la matière
    (ses contours de découpe, règle pair-impair : un trou n'en est pas) couvre le plus de points du cadre."""
    samples, _ = _frame_samples(frame)
    if not samples:
        return None
    best, best_hits = None, 0
    for k, (piece, piece_flags) in enumerate(zip(pieces, flags)):
        cut = [p for p, f in zip(piece, piece_flags) if f and len(p) >= 3]
        if not cut:
            continue
        x0, y0, x1, y1 = ng.bounds_of(cut)
        hits = sum(1 for x, y in samples if x0 <= x <= x1 and y0 <= y <= y1
                   and sum(1 for poly in cut if vo.point_in_polygon(x, y, poly)) % 2 == 1)
        if hits > best_hits:
            best, best_hits = k, hits
    return best


def _inside_frame(polys, frame):
    """Vrai si tous les points d'échantillon de `polys` sont dans le cadre de l'image."""
    _, outline = _frame_samples(frame)
    if outline is None:
        return False
    points = [pt for poly in polys for pt in vo._samples(poly, 4)][:12]
    return bool(points) and all(vo.point_in_polygon(x, y, outline) for x, y in points)


def apply_result(members, result):
    """Déplace et tourne chaque groupe placé, d'un seul bloc (positions écrites dans les objets).

    La transformation d'un objet est : translation (x, y), puis rotation, puis échelle. Tourner un groupe de
    `angle` autour de son pivot revient donc à tourner la position de chaque objet autour du pivot, et à
    ajouter `angle` à sa propre rotation. Renvoie la liste des objets déplacés."""
    moved = []
    for placement in result.placements:
        for obj in members[placement.index]:
            x, y = placement.apply((obj.x_mm, obj.y_mm))
            obj.x_mm, obj.y_mm = x, y
            obj.rotation_deg = (obj.rotation_deg + placement.angle) % 360.0
            moved.append(obj)
    return moved
