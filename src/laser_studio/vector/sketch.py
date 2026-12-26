"""Croquis paramétrique, sans Qt : des points, des segments et des cercles liés par des contraintes (horizontal,
parallèle, même longueur…), des cotes qui pilotent (« 80 », « 2 * epaisseur + 1 ») et des paramètres nommés.

    sketch = from_geometry([[(0, 0), (80, 0), (80, 40), (0, 40)]], [True], [])      # rectangle : H et V posés
    sketch["constraints"].append({"type": "length", "refs": [["l", 0]], "value": "100"})
    result = solve(sketch, {"epaisseur": "3"})       # result.ok, result.sketch (points recalculés)
    state = analyse(result.sketch, {})               # degrés de liberté restants, points et cercles fixés

Un croquis est un dict prêt pour le JSON :
- "points" : [[x, y]] en mm ; "lines" : [[i, j]] (indices de points) ; "circles" : [[centre, rayon]] ;
- "constraints" : [{"type", "refs", "value"}] ; une référence est ["p" | "l" | "c", indice] ; "value" : expression
  d'une cote (texte), ou pour "fix" la position tenue.

Types : horizontal, vertical (un segment) ; parallel, perpendicular, equal (deux segments, ou equal sur deux
cercles) ; length (un segment), distance (deux points), diameter (un cercle) : cotes ; midpoint (un point, un
segment) ; fix (un point).

Résolution : Gauss-Newton au plus petit déplacement (moindres carrés de norme minimale), Jacobienne par
différences finies — assez rapide pour les quelques dizaines de traits d'une pièce. Les degrés de liberté se lisent
sur le noyau de la Jacobienne : une coordonnée qui n'y figure pas ne peut plus bouger (dessinée en noir).
"""
import ast
import math
import operator
import re
from dataclasses import dataclass, field

import numpy as np

TYPES = ("horizontal", "vertical", "parallel", "perpendicular", "equal", "length", "distance", "diameter",
         "midpoint", "fix")
DIMENSIONS = ("length", "distance", "diameter")
MERGE_TOL_MM = 0.01            # deux bouts plus proches que cela deviennent un seul point
AXIS_TOL_DEG = 0.5             # segment presque horizontal / vertical : contrainte posée à la conversion
DRAWN_AXIS_TOL_DEG = 3.0       # … et dessiné à la main dans le croquis (comme Fusion : presque à plat, c'est à plat)
SOLVED_TOL = 1e-6              # résidu maximal d'un croquis résolu (mm)


class ExpressionError(ValueError):
    """Cote ou paramètre illisible (texte du message : la raison, pour l'utilisateur)."""


# -- paramètres et expressions

_OPERATORS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
              ast.Pow: operator.pow, ast.Mod: operator.mod}


def evaluate(expr, params, _seen=()):
    """Valeur de `expr` (« 80 », « 2 * epaisseur + 0,1 ») avec les paramètres `params` {nom: expression}. Seuls les
    nombres, + - * / ** %, les parenthèses et les noms des paramètres sont permis."""
    text = re.sub(r"(\d),(\d)", r"\1.\2", str(expr).strip())       # 0,1 comme 0.1
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        raise ExpressionError(expr) from None

    def walk(node):
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            try:
                return _OPERATORS[type(node.op)](walk(node.left), walk(node.right))
            except (ZeroDivisionError, OverflowError):
                raise ExpressionError(expr) from None
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
            value = walk(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.Name):
            if node.id not in params or node.id in _seen:
                raise ExpressionError(node.id)
            return evaluate(params[node.id], params, _seen + (node.id,))
        raise ExpressionError(expr)

    return walk(tree)


def parse_parameters(text):
    """« nom = expression », une par ligne → ({nom: expression}, [lignes illisibles]). Une ligne vide ou qui
    commence par # est ignorée ; chaque expression doit se calculer."""
    params, bad = {}, []
    for line in str(text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        name, sep, expr = line.partition("=")
        name = name.strip()
        if not sep or not name.isidentifier() or not expr.strip():
            bad.append(line)
            continue
        params[name] = expr.strip()
    for name in list(params):
        try:
            evaluate(params[name], params)
        except ExpressionError:
            bad.append(f"{name} = {params.pop(name)}")
    return params, bad


def format_parameters(params):
    """Les paramètres en texte, un « nom = expression » par ligne."""
    return "\n".join(f"{name} = {expr}" for name, expr in params.items())


# -- construction

def empty():
    """Un croquis vide."""
    return {"points": [], "lines": [], "circles": [], "constraints": []}


def from_geometry(polylines, closed, circles, tol=MERGE_TOL_MM):
    """Croquis d'après des contours droits (`polylines` [[(x, y)]], `closed` [bool]) et des cercles [(cx, cy, r)] :
    les bouts confondus ne font qu'un point, les segments presque horizontaux ou verticaux le deviennent, et deux
    segments qui se suivent presque d'équerre (hors axes) reçoivent « perpendiculaire »."""
    return merge(empty(), polylines, closed, circles, tol)


def merge(sketch, polylines, closed, circles, tol=MERGE_TOL_MM, angle_tol=AXIS_TOL_DEG):
    """Copie de `sketch` avec ces contours et cercles en plus (dessinés dans le croquis ouvert), mêmes règles que
    from_geometry : un bout posé sur un point du croquis s'y raccroche ; `angle_tol` (degrés) : écart toléré pour
    poser horizontal, vertical et perpendiculaire."""
    sketch = copy_sketch(sketch)

    def point(x, y):
        for i, (px, py) in enumerate(sketch["points"]):
            if abs(px - x) <= tol and abs(py - y) <= tol:
                return i
        sketch["points"].append([float(x), float(y)])
        return len(sketch["points"]) - 1

    for poly, is_closed in zip(polylines, closed):
        indices = [point(x, y) for x, y in poly]
        if is_closed and len(indices) > 2 and indices[0] == indices[-1]:
            indices.pop()
        pairs = list(zip(indices, indices[1:]))
        if is_closed and len(indices) > 2:
            pairs.append((indices[-1], indices[0]))
        first = len(sketch["lines"])
        for i, j in pairs:
            if i != j:
                sketch["lines"].append([i, j])
        lines = list(range(first, len(sketch["lines"])))
        axis = {}
        for k in lines:
            angle = _line_angle(sketch, k) % 180.0
            if min(angle, 180.0 - angle) <= angle_tol:
                axis[k] = "horizontal"
            elif abs(angle - 90.0) <= angle_tol:
                axis[k] = "vertical"
            if k in axis:
                sketch["constraints"].append({"type": axis[k], "refs": [["l", k]]})
        neighbours = list(zip(lines, lines[1:])) + ([(lines[-1], lines[0])] if is_closed and len(lines) > 2 else [])
        for a, b in neighbours:
            turn = abs((_line_angle(sketch, a) - _line_angle(sketch, b)) % 180.0 - 90.0)
            if turn <= angle_tol and not (a in axis and b in axis):
                sketch["constraints"].append({"type": "perpendicular", "refs": [["l", a], ["l", b]]})
    for cx, cy, r in circles:
        sketch["circles"].append([point(cx, cy), float(r)])
    return sketch


def _line_angle(sketch, k):
    (x1, y1), (x2, y2) = (sketch["points"][i] for i in sketch["lines"][k])
    return math.degrees(math.atan2(y2 - y1, x2 - x1))


def chains(sketch):
    """Contours à tracer : [(indices de points, fermé)], les segments mis bout à bout là où ils se touchent."""
    unused = set(range(len(sketch["lines"])))
    by_point = {}
    for k, (i, j) in enumerate(sketch["lines"]):
        by_point.setdefault(i, []).append(k)
        by_point.setdefault(j, []).append(k)

    def extend(chain):
        while True:
            options = [k for k in by_point.get(chain[-1], []) if k in unused]
            if not options:
                return
            k = options[0]
            unused.discard(k)
            i, j = sketch["lines"][k]
            chain.append(j if i == chain[-1] else i)
            if chain[-1] == chain[0]:
                return

    result = []
    # D'abord depuis les bouts libres (contours ouverts), puis les boucles.
    starts = sorted(by_point, key=lambda p: len(by_point[p]) % 2 == 0)
    for start in starts:
        while any(k in unused for k in by_point[start]):
            chain = [start]
            extend(chain)
            if chain[-1] != chain[0] and len(by_point[start]) > 1:
                # Reparti dans l'autre sens depuis le début, pour un contour ouvert qui ne commence pas à un bout.
                chain.reverse()
                extend(chain)
            closed = len(chain) > 2 and chain[-1] == chain[0]
            result.append((chain[:-1] if closed else chain, closed))
    return result


# -- résolution

def _fixed_points(sketch):
    return {c["refs"][0][1]: c.get("value") for c in sketch["constraints"] if c["type"] == "fix"}


def _layout(sketch):
    """Variables du calcul : [(genre, indice, composante)] ; les points fixés n'en sont pas."""
    fixed = _fixed_points(sketch)
    variables = [("p", i, axis) for i in range(len(sketch["points"])) if i not in fixed for axis in (0, 1)]
    variables += [("c", k, 1) for k in range(len(sketch["circles"]))]
    return variables


def _state(sketch, variables, x):
    points = np.array(sketch["points"], dtype=float).reshape(-1, 2)
    for i, value in _fixed_points(sketch).items():
        if value is not None:
            points[i] = value
    radii = np.array([c[1] for c in sketch["circles"]], dtype=float)
    for (kind, index, axis), value in zip(variables, x):
        if kind == "p":
            points[index, axis] = value
        else:
            radii[index] = value
    return points, radii


def _residuals(sketch, values, points, radii):
    out = []
    for n, c in enumerate(sketch["constraints"]):
        kind, refs = c["type"], c["refs"]

        def vec(ref):
            i, j = sketch["lines"][ref[1]]
            return points[j] - points[i]

        if kind in ("horizontal", "vertical"):
            d = vec(refs[0])
            out.append(d[1] if kind == "horizontal" else d[0])
        elif kind in ("parallel", "perpendicular"):
            a, b = vec(refs[0]), vec(refs[1])
            scale = max(np.linalg.norm(a) * np.linalg.norm(b), 1e-9)
            cross, dot = a[0] * b[1] - a[1] * b[0], a @ b
            # Unités de longueur : × la longueur moyenne, pour peser comme les autres contraintes.
            mean = (np.linalg.norm(a) + np.linalg.norm(b)) / 2
            out.append((cross if kind == "parallel" else dot) / scale * mean)
        elif kind == "equal":
            if refs[0][0] == "c":
                out.append(radii[refs[0][1]] - radii[refs[1][1]])
            else:
                out.append(np.linalg.norm(vec(refs[0])) - np.linalg.norm(vec(refs[1])))
        elif kind == "length":
            out.append(np.linalg.norm(vec(refs[0])) - values[n])
        elif kind == "distance":
            out.append(np.linalg.norm(points[refs[1][1]] - points[refs[0][1]]) - values[n])
        elif kind == "diameter":
            out.append(2 * radii[refs[0][1]] - values[n])
        elif kind == "midpoint":
            i, j = sketch["lines"][refs[1][1]]
            out.extend(points[refs[0][1]] - (points[i] + points[j]) / 2)
    return np.array(out, dtype=float)


def dimension_values(sketch, params):
    """{indice de contrainte : valeur} des cotes ; ExpressionError si une ne se calcule pas."""
    return {n: evaluate(c["value"], params) for n, c in enumerate(sketch["constraints"]) if c["type"] in DIMENSIONS}


@dataclass
class SolveResult:
    """Résultat d'une résolution des contraintes."""
    ok: bool
    sketch: dict
    residual: float = 0.0
    error: str = ""                   # expression illisible, le cas échéant


def _jacobian(fun, x, eps=1e-6):
    base = fun(x)
    jac = np.empty((base.size, x.size))
    for k in range(x.size):
        step = np.zeros_like(x)
        step[k] = eps
        jac[:, k] = (fun(x + step) - fun(x - step)) / (2 * eps)
    return base, jac


def solve(sketch, params, pinned=None, iterations=60):
    """Positions qui respectent toutes les contraintes, au plus près des actuelles. `pinned` {point: (x, y)} : points
    tenus pendant le calcul (le point glissé à la souris). Le croquis donné n'est pas modifié."""
    try:
        values = dimension_values(sketch, params)
    except ExpressionError as error:
        return SolveResult(False, sketch, math.inf, str(error))
    work = copy_sketch(sketch)
    for i, at in (pinned or {}).items():
        work["points"][i] = [float(at[0]), float(at[1])]
        work["constraints"].append({"type": "fix", "refs": [["p", i]], "value": [float(at[0]), float(at[1])]})
    variables = _layout(work)
    x = np.array([work["points"][i][axis] if kind == "p" else work["circles"][i][1]
                  for kind, i, axis in variables], dtype=float)

    def fun(v):
        return _residuals(work, values, *_state(work, variables, v))

    r = fun(x)
    for _ in range(iterations):
        if not r.size or np.max(np.abs(r)) < 1e-10:
            break
        _r, jac = _jacobian(fun, x)
        step = np.linalg.lstsq(jac, -r, rcond=None)[0]
        norm = np.linalg.norm(r)
        for _half in range(10):                     # pas réduit tant que le résidu ne baisse pas
            trial = fun(x + step)
            if np.linalg.norm(trial) < norm:
                x, r = x + step, trial
                break
            step = step / 2
        else:
            break
    points, radii = _state(work, variables, x)
    result = copy_sketch(sketch)
    result["points"] = [[float(px), float(py)] for px, py in points]
    for k, radius in enumerate(radii):
        result["circles"][k][1] = abs(float(radius))
    residual = float(np.max(np.abs(r))) if r.size else 0.0
    return SolveResult(residual < SOLVED_TOL, result, residual)


@dataclass
class Analysis:
    """Ce qui reste libre dans un croquis, et ce qui est déjà fixé."""
    dof: int = 0                                  # degrés de liberté restants (0 : entièrement contraint)
    fixed_points: set = field(default_factory=set)
    fixed_circles: set = field(default_factory=set)

    def line_fixed(self, sketch, k):
        """Les deux extrémités du segment `k` sont fixées."""
        return all(i in self.fixed_points for i in sketch["lines"][k])


def analyse(sketch, params):
    """Ce qui peut encore bouger : le noyau de la Jacobienne des contraintes. Un point dont aucune direction libre
    ne déplace les coordonnées est fixé (dessiné en noir)."""
    try:
        values = dimension_values(sketch, params)
    except ExpressionError:
        values = {n: 0.0 for n, c in enumerate(sketch["constraints"]) if c["type"] in DIMENSIONS}
    variables = _layout(sketch)
    x = np.array([sketch["points"][i][axis] if kind == "p" else sketch["circles"][i][1]
                  for kind, i, axis in variables], dtype=float)
    result = Analysis()
    fixed_points = set(_fixed_points(sketch))
    if x.size == 0:
        result.fixed_points = set(range(len(sketch["points"])))
        result.fixed_circles = set(range(len(sketch["circles"])))
        return result
    _r, jac = _jacobian(lambda v: _residuals(sketch, values, *_state(sketch, variables, v)), x)
    if jac.size:
        singular = np.linalg.svd(jac, compute_uv=False)
        rank = int(np.sum(singular > 1e-7 * max(1.0, singular[0])))
        null = np.linalg.svd(jac)[2][rank:].T
    else:
        rank, null = 0, np.eye(x.size)
    result.dof = x.size - rank
    moving = np.linalg.norm(null, axis=1) > 1e-6 if null.size else np.zeros(x.size, dtype=bool)
    free_points, free_circles = set(), set()
    for (kind, index, _axis), free in zip(variables, moving):
        if free:
            (free_points if kind == "p" else free_circles).add(index)
    result.fixed_points = (set(range(len(sketch["points"]))) - free_points) | fixed_points
    result.fixed_circles = set(range(len(sketch["circles"]))) - free_circles
    return result


def copy_sketch(sketch):
    """Copie indépendante d'un croquis."""
    return {"points": [list(p) for p in sketch["points"]], "lines": [list(line) for line in sketch["lines"]],
            "circles": [list(c) for c in sketch["circles"]],
            "constraints": [{"type": c["type"], "refs": [list(r) for r in c["refs"]],
                             **({"value": c["value"]} if "value" in c else {})} for c in sketch["constraints"]]}


# -- modifications

def add_constraint(sketch, kind, refs, value=None, params=None):
    """Croquis résolu avec une contrainte de plus, ou None si elle contredit les autres (ou ne se calcule pas).
    « fix » tient le point à sa place actuelle."""
    if kind not in TYPES:
        raise ValueError(kind)
    work = copy_sketch(sketch)
    constraint = {"type": kind, "refs": [list(r) for r in refs]}
    if kind == "fix":
        constraint["value"] = list(work["points"][refs[0][1]])
    elif value is not None:
        constraint["value"] = str(value)
    work["constraints"].append(constraint)
    result = solve(work, params or {})
    return result.sketch if result.ok else None


def remove_constraints(sketch, refs):
    """Copie du croquis sans les contraintes qui portent sur une des références `refs`."""
    wanted = {tuple(r) for r in refs}
    work = copy_sketch(sketch)
    work["constraints"] = [c for c in work["constraints"] if not wanted & {tuple(r) for r in c["refs"]}]
    return work


def scaled(sketch, factor_x, factor_y):
    """Croquis mis à l'échelle (cadre de transformation) : points, rayons (facteur moyen) et cotes, pour que les
    cotes restent vraies (« 80 » devient « 160 », une expression est multipliée)."""
    work = copy_sketch(sketch)
    work["points"] = [[x * factor_x, y * factor_y] for x, y in work["points"]]
    mean = (abs(factor_x) + abs(factor_y)) / 2
    for circle in work["circles"]:
        circle[1] *= mean
    for c in work["constraints"]:
        if c["type"] == "fix":
            c["value"] = [c["value"][0] * factor_x, c["value"][1] * factor_y]
        elif c["type"] in DIMENSIONS:
            factor = mean
            if c["type"] in ("length", "distance"):
                i, j = (work["lines"][c["refs"][0][1]] if c["type"] == "length"
                        else [c["refs"][0][1], c["refs"][1][1]])
                (x1, y1), (x2, y2) = sketch["points"][i], sketch["points"][j]
                length = math.hypot(x2 - x1, y2 - y1)
                if length > 1e-9:
                    factor = math.hypot((x2 - x1) * factor_x, (y2 - y1) * factor_y) / length
            try:
                c["value"] = f"{float(c['value']) * factor:.10g}"
            except ValueError:
                c["value"] = f"({c['value']}) * {factor:.10g}"
    return work


def measure(sketch, kind, refs):
    """Valeur actuelle d'une cote (mm), pour la proposer avant de la taper."""
    points = sketch["points"]
    if kind == "length":
        i, j = sketch["lines"][refs[0][1]]
        return math.dist(points[i], points[j])
    if kind == "distance":
        return math.dist(points[refs[0][1]], points[refs[1][1]])
    if kind == "diameter":
        return 2 * sketch["circles"][refs[0][1]][1]
    raise ValueError(kind)
