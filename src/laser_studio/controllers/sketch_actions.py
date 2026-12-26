"""Parametric sketch (lot 10): make a drawing of straight lines and circles parametric, set the chosen constraints
and dimensions on the canvas, adjust the named parameters. Computation in vector/sketch.py, mouse editing in
ui/vector_editor/tools/sketch_edit.py (`canvas.sketch`); each change is an undo step.

    sketches = SketchActions(editor)          # editor.sketches
    sketches.make_from_selection()            # right click › Make parametric
    sketches.constrain("horizontal")          # H key while editing
"""
from laser_studio.i18n import tr
from laser_studio.models.vector_objects import GroupObject, RasterObject, ShapeObject, SketchObject, TextObject
from laser_studio.vector import path_ops
from laser_studio.vector import sketch as sk

# Contraintes posées sur le choix : (genre de référence attendu, nombre) ; "each" : une par élément choisi.
SHAPES = {"horizontal": ("l", "each"), "vertical": ("l", "each"), "fix": ("p", "each"),
          "parallel": ("l", 2), "perpendicular": ("l", 2)}


class SketchActions:
    """`editor`: VectorEditorController (document, canvas, dialog boxes, status signal)."""

    def __init__(self, editor):
        self.editor = editor

    @property
    def tool(self):
        """Sketch tool of the canvas."""
        return self.editor.canvas.sketch

    @property
    def params(self):
        """Named parameters of the document."""
        return self.editor.document.parameters

    def commands(self):
        """Actions of the sketch commands of the tab.

        Returns:
            Functions by command name.
        """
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
        """The chosen objects (straight lines, rectangles, polygons, circles) become a sketch, at the same place:
        shared ends merged, horizontal and vertical lines constrained. A curved path is not converted.

        Returns:
            The sketch, or None.
        """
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
        """Sketch button of the toolbar: open an empty sketch, or leave the open one (like Esc). Return the open
        sketch, or None.

        Returns:
            The open sketch, or None.
        """
        if self.tool.active:
            self.editor.canvas.set_draw_tool(None)
            self.tool.exit()
            return None
        return self.new_sketch()

    def new_sketch(self):
        """"Nouveau croquis" (new sketch): an empty sketch opens, the Line tool ready; the drawn shapes fill it.
        Left empty, it disappears.

        Returns:
            The sketch, or None without layer.
        """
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
        """Edit the first selected sketch; False if no sketch is selected.

        Returns:
            True if a sketch was opened.
        """
        sketches = [o for o in self.editor.selected_objects() if isinstance(o, SketchObject)]
        return bool(sketches) and self.tool.enter(sketches[0])

    # -- contraintes

    def _apply(self, new_sketch):
        """Replace the edited sketch with `new_sketch` (one undo step); None: contradiction reported."""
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
        """Set the constraint `kind` on the selection of the edited sketch; a message says what must be chosen.

        Args:
            kind: name of the constraint.

        Returns:
            True if it was set.
        """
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
        """Dimension of the selection: a line (length), two points (distance) or a circle (diameter); typed value or
        expression, with the named parameters.

        Returns:
            True if the dimension was set.
        """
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
        """Double click on the dimension number `index` of the edited sketch: new value or expression.

        Args:
            index: number of the dimension in the constraints.

        Returns:
            True if it was changed.
        """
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
        """Typed value, checked (a number, or an expression of the parameters); None if cancelled or unreadable."""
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
        """Remove the constraints and dimensions which apply to the selection.

        Returns:
            True if something was removed.
        """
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
        """"Paramètres…" (parameters): one "name = value" line per parameter; all sketches are recomputed. A sketch
        which the new values make impossible keeps its shape, and the message says so.

        Returns:
            False if cancelled or invalid, True otherwise.
        """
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
        """Bottom bar: what remains free in the edited sketch.

        Args:
            dof: number of degrees of freedom left.
        """
        self.editor.status.emit(tr("sketch.state_done") if dof == 0 else tr("sketch.state_free").format(count=dof))
