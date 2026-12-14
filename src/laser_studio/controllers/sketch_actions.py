"""Croquis paramétrique (lot 10) : rendre paramétrique un dessin à traits droits et cercles, poser les contraintes
et les cotes choisies sur le canevas, régler les paramètres nommés. Calcul dans vector/sketch.py, édition à la
souris dans ui/vector_editor/tools/sketch_edit.py (`canvas.sketch`) ; chaque changement est une étape d'annulation.

    sketches = SketchActions(editor)          # editor.sketches
    sketches.make_from_selection()            # clic droit › Rendre paramétrique
    sketches.constrain("horizontal")          # touche H pendant l'édition
"""
from laser_studio.i18n import tr
from laser_studio.models.vector_objects import GroupObject, RasterObject, ShapeObject, SketchObject, TextObject
from laser_studio.vector import path_ops
from laser_studio.vector import sketch as sk

# Contraintes posées sur le choix : (genre de référence attendu, nombre) ; "each" : une par élément choisi.
SHAPES = {"horizontal": ("l", "each"), "vertical": ("l", "each"), "fix": ("p", "each"),
          "parallel": ("l", 2), "perpendicular": ("l", 2)}


class SketchActions:
    """`editor` : VectorEditorController (document, canevas, boîtes de dialogue, signal status)."""

    def __init__(self, editor):
        self.editor = editor

    @property
    def tool(self):
        return self.editor.canvas.sketch

    @property
    def params(self):
        return self.editor.document.parameters

    def commands(self):
        commands = {f"sketch_{kind}": (lambda kind=kind: self.constrain(kind))
                    for kind in ("horizontal", "vertical", "parallel", "perpendicular", "equal", "midpoint", "fix")}
        commands.update({"sketch_new": self.new_sketch, "sketch_toggle": self.toggle,
                         "sketch_curves_refused": lambda: self.editor.status.emit(tr("sketch.curves_refused")),
                         "sketch_make": self.make_from_selection, "sketch_edit": self.edit_selection,
                         "sketch_dimension": self.dimension, "sketch_unconstrain": self.unconstrain,
                         "sketch_parameters": self.edit_parameters, "sketch_exit": self.tool.exit})
        return commands

    # -- créer, ouvrir

    def make_from_selection(self):
        """Les objets choisis (traits droits, rectangles, polygones, cercles) deviennent un croquis, à la même place :
        bouts communs réunis, traits horizontaux et verticaux contraints. Un tracé courbe ne se convertit pas."""
        editor = self.editor
        objects = [o for o in editor.selected_objects() if not isinstance(o, (TextObject, RasterObject, GroupObject,
                                                                              SketchObject))]
        polylines, closed, circles, used, curved = [], [], [], [], 0
        for obj in objects:
            round_shape = isinstance(obj, ShapeObject) and obj.shape_type == "Ellipse"
            if round_shape and abs(obj.width_mm - obj.height_mm) < 1e-6:
                center = obj.world_path().boundingRect().center()
                circles.append((center.x(), center.y(), obj.width_mm / 2))
                used.append(obj)
                continue
            subpaths = path_ops.world_subpaths(obj)
            if any(n.handle_in is not None or n.handle_out is not None for sub in subpaths for n in sub.nodes):
                curved += 1
                continue
            for sub in subpaths:
                polylines.append([(n.x, n.y) for n in sub.nodes])
                closed.append(sub.closed)
            used.append(obj)
        if not used:
            editor.status.emit(tr("sketch.make_nothing"))
            return None
        xs = [x for poly in polylines for x, _y in poly] + [c[0] - c[2] for c in circles]
        ys = [y for poly in polylines for _x, y in poly] + [c[1] - c[2] for c in circles]
        x0, y0 = min(xs), min(ys)
        sketch = sk.from_geometry([[(x - x0, y - y0) for x, y in poly] for poly in polylines], closed,
                                  [(cx - x0, cy - y0, r) for cx, cy, r in circles])
        obj = SketchObject(sketch=sketch, x_mm=x0, y_mm=y0, layer_id=used[0].layer_id)
        editor.canvas.push_undo_snapshot()
        editor.document.replace(used, [obj])
        self.tool.enter(obj)
        if curved:
            editor.status.emit(tr("sketch.make_curved").format(count=curved))
        return obj

    def toggle(self):
        """Bouton Croquis de la barre : ouvre un croquis vide, ou sort de celui qui est ouvert (comme Échap).
        Renvoie le croquis ouvert, ou None."""
        if self.tool.active:
            self.editor.canvas.set_draw_tool(None)
            self.tool.exit()
            return None
        return self.new_sketch()

    def new_sketch(self):
        """« Nouveau croquis » : un croquis vide s'ouvre, l'outil Trait prêt ; les formes tracées le remplissent.
        Quitté vide, il disparaît."""
        editor = self.editor
        if not editor.require_layers():
            return None
        obj = SketchObject(layer_id=editor.layers.default_svg_layer().id)
        editor.canvas.push_undo_snapshot()
        editor.document.add(obj)
        self.tool.enter(obj)
        editor.choose_draw_tool("polyline")
        editor.status.emit(tr("sketch.new_hint"))
        return obj

    def edit_selection(self):
        sketches = [o for o in self.editor.selected_objects() if isinstance(o, SketchObject)]
        return bool(sketches) and self.tool.enter(sketches[0])

    # -- contraintes

    def _apply(self, new_sketch):
        """Remplace le croquis édité par `new_sketch` (une étape d'annulation) ; None : contradiction signalée."""
        obj = self.tool.obj
        if new_sketch is None:
            self.editor.dialogs.warning(tr("sketch.title"), tr("sketch.conflict"))
            return False
        self.editor.canvas.push_undo_snapshot()
        obj.sketch = new_sketch
        self.editor.document.notify_changed([obj])
        return True

    def _chosen(self, kind):
        return [ref for ref in self.tool.chosen_refs() if ref[0] == kind]

    def constrain(self, kind):
        """Pose la contrainte `kind` sur le choix du croquis édité ; un message dit ce qu'il faut choisir."""
        obj = self.tool.obj
        if obj is None:
            return False
        lines, points, circles = self._chosen("l"), self._chosen("p"), self._chosen("c")
        if kind == "equal":
            groups = [lines] if len(lines) >= 2 else [circles] if len(circles) >= 2 else []
            pairs = [[group[0], other] for group in groups for other in group[1:]]
        elif kind == "midpoint":
            centers = [["p", obj.sketch["circles"][c[1]][0]] for c in circles]
            pairs = [[(points + centers)[0], lines[0]]] if (points or centers) and lines else []
        else:
            genre, count = SHAPES[kind]
            chosen = {"l": lines, "p": points}[genre]
            if count == "each":
                pairs = [[ref] for ref in chosen]
            else:
                pairs = [[chosen[0], chosen[1]]] if len(chosen) == count else []
        if not pairs:
            self.editor.status.emit(tr(f"sketch.need_{kind}"))
            return False
        sketch = obj.sketch
        for refs in pairs:
            sketch = sk.add_constraint(sketch, kind, [list(r) for r in refs], params=self.params)
            if sketch is None:
                break
        return self._apply(sketch)

    def dimension(self):
        """Cote du choix : un trait (longueur), deux points (distance) ou un cercle (diamètre) ; valeur ou expression
        tapée, avec les paramètres nommés."""
        obj = self.tool.obj
        if obj is None:
            return False
        lines, points, circles = self._chosen("l"), self._chosen("p"), self._chosen("c")
        if len(lines) == 1 and not points and not circles:
            kind, refs = "length", lines
        elif len(points) == 2 and not lines and not circles:
            kind, refs = "distance", points
        elif len(circles) == 1 and not lines and not points:
            kind, refs = "diameter", circles
        else:
            self.editor.status.emit(tr("sketch.need_dimension"))
            return False
        refs = [list(r) for r in refs]
        value = self._ask_value(tr(f"sketch.dimension_{kind}"), f"{sk.measure(obj.sketch, kind, refs):.4g}")
        if value is None:
            return False
        return self._apply(sk.add_constraint(obj.sketch, kind, refs, value, self.params))

    def edit_dimension(self, index):
        """Double-clic sur la cote n° `index` du croquis édité : nouvelle valeur ou expression."""
        obj = self.tool.obj
        if obj is None or index >= len(obj.sketch["constraints"]):
            return False
        constraint = obj.sketch["constraints"][index]
        value = self._ask_value(tr(f"sketch.dimension_{constraint['type']}"), constraint["value"])
        if value is None:
            return False
        work = sk.copy_sketch(obj.sketch)
        work["constraints"][index]["value"] = value
        result = sk.solve(work, self.params)
        return self._apply(result.sketch if result.ok else None)

    def _ask_value(self, label, current):
        """Valeur tapée, vérifiée (un nombre, ou une expression des paramètres) ; None si annulé ou illisible."""
        text = self.editor.dialogs.ask_text(tr("sketch.dimension_title"), label + "\n" + self._params_hint(),
                                            str(current))
        if text is None or not text.strip():
            return None
        try:
            if sk.evaluate(text, self.params) <= 0:
                raise sk.ExpressionError(text)
        except sk.ExpressionError:
            self.editor.dialogs.warning(tr("sketch.title"), tr("sketch.bad_value").format(value=text))
            return None
        return text.strip()

    def _params_hint(self):
        if not self.params:
            return tr("sketch.no_parameters")
        return tr("sketch.parameters_list").format(names=", ".join(self.params))

    def unconstrain(self):
        """Retire les contraintes et les cotes qui portent sur le choix."""
        obj = self.tool.obj
        refs = self.tool.chosen_refs()
        if obj is None or not refs:
            return False
        work = sk.remove_constraints(obj.sketch, [list(r) for r in refs])
        if len(work["constraints"]) == len(obj.sketch["constraints"]):
            return False
        return self._apply(work)

    # -- paramètres

    def edit_parameters(self):
        """« Paramètres… » : une ligne « nom = valeur » par paramètre ; tous les croquis se recalculent. Un croquis
        que les nouvelles valeurs rendent impossible garde sa forme, et le message le dit."""
        editor = self.editor
        text = editor.dialogs.ask_lines(tr("sketch.parameters_title"), tr("sketch.parameters_label"),
                                        sk.format_parameters(self.params))
        if text is None:
            return False
        params, bad = sk.parse_parameters(text)
        if bad:
            editor.dialogs.warning(tr("sketch.parameters_title"), tr("sketch.parameters_bad").format(
                lines="\n".join(bad)))
        sketches = [o for o in editor.document.objects if isinstance(o, SketchObject)]
        results = [(obj, sk.solve(obj.sketch, params)) for obj in sketches]
        editor.canvas.push_undo_snapshot()
        editor.document.parameters = params
        failed = 0
        for obj, result in results:
            if result.ok:
                obj.sketch = result.sketch
            else:
                failed += 1
        editor.document.notify_changed(sketches)
        if failed:
            editor.dialogs.warning(tr("sketch.parameters_title"), tr("sketch.parameters_failed").format(
                count=failed))
        return True

    def on_state(self, dof):
        """Barre du bas : ce qui reste libre dans le croquis édité."""
        self.editor.status.emit(tr("sketch.state_done") if dof == 0 else tr("sketch.state_free").format(count=dof))
