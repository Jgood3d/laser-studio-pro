"""Retouches d'un tracé entier, depuis le clic droit > Tracé (et Ctrl+L) : simplifier, lisser, inverser le sens,
fermer les trous, contour du trait, décalage en plusieurs copies, ponts de pochoir. Calcul dans
vector/path_cleanup.py, vector/path_ops.py et vector/boolean_ops.py ; chaque retouche est une étape d'annulation
et remplace l'objet retouché par un tracé.

    paths = PathActions(editor)                # editor.paths
    paths.simplify_selection()
"""
from laser_studio.i18n import tr
from laser_studio.vector import boolean_ops, path_cleanup, path_ops

STROKE_WIDTH_MM = 1.0
STENCIL_BRIDGE_MM = 1.5


class PathActions:
    """`editor` : VectorEditorController (sélection, document, canevas, boîtes de dialogue, signal status)."""

    def __init__(self, editor):
        self.editor = editor
        self._stroke_mm = STROKE_WIDTH_MM
        self._gap_mm = path_cleanup.CLOSE_GAP_MM
        self._offset = (2.0, 1)
        self._bridge_mm = STENCIL_BRIDGE_MM

    def _targets(self):
        return [obj for obj in self.editor.selected_objects() if path_ops.can_retouch(obj)]

    def _replace(self, pairs):
        """Remplace chaque objet par son tracé retouché, en une étape d'annulation, et sélectionne les tracés."""
        pairs = [(old, new) for old, new in pairs if new is not None]
        if not pairs:
            return []
        self.editor.canvas.push_undo_snapshot()
        for old, new in pairs:
            self.editor.document.replace([old], [new])
        created = [new for _old, new in pairs]
        self.editor.canvas.select_objects(created)
        return created

    def _each_subpath(self, change):
        return self._replace([(obj, path_ops.subpaths_object([change(sub) for sub in path_ops.world_subpaths(obj)],
                                                             obj)) for obj in self._targets()])

    def simplify_selection(self):
        """Moins de nœuds, à path_cleanup.SIMPLIFY_MM près (Ctrl+L, comme dans Inkscape ; à répéter)."""
        return self._each_subpath(path_cleanup.simplify)

    def smooth_selection(self):
        return self._each_subpath(path_cleanup.smooth)

    def reverse_selection(self):
        return self._each_subpath(path_cleanup.reverse)

    def close_gaps_selection(self):
        """Relie les bouts presque joints des tracés choisis (même s'ils sont des objets séparés, comme un DXF
        importé trait par trait) : un seul tracé, sur le calque du premier. Dit combien de trous sont fermés."""
        objects = self._targets()
        if not objects:
            return []
        gap = self.editor.dialogs.ask_number(tr("vector.close_gaps"), tr("vector.close_gaps_label"),
                                             self._gap_mm, 0.01, 50.0, 2)
        if gap is None:
            return []
        self._gap_mm = gap
        subpaths = [sub for obj in objects for sub in path_ops.world_subpaths(obj)]
        joined, fixed = path_cleanup.close_gaps(subpaths, gap)
        if not fixed:
            self.editor.status.emit(tr("vector.close_gaps_none"))
            return []
        new = path_ops.subpaths_object(joined, objects[0])
        self.editor.canvas.push_undo_snapshot()
        self.editor.document.replace(objects, [new])
        self.editor.canvas.select_objects([new])
        self.editor.status.emit(tr("vector.close_gaps_done").format(count=fixed))
        return [new]

    def stroke_outline_selection(self):
        """« Contour du trait » : un trait (ouvert ou fermé) devient la surface de sa largeur."""
        objects = self._targets()
        if not objects:
            return []
        width = self.editor.dialogs.ask_number(tr("vector.stroke_outline"), tr("vector.stroke_outline_label"),
                                               self._stroke_mm, 0.01, 100.0, 2)
        if not width:
            return []
        self._stroke_mm = width
        return self._replace([(obj, path_ops.stroke_outline(obj, width)) for obj in objects])

    def stencil_bridges_selection(self):
        """« Ponts de pochoir » : l'intérieur des lettres fermées (O, A, B…) et de toute forme à trou reste relié
        au pochoir par une barre de matière. Un texte devient un tracé ; un objet sans îlot ne change pas."""
        objects = [obj for obj in self.editor.selected_objects() if path_ops.can_offset(obj)]
        if not objects:
            return []
        width = self.editor.dialogs.ask_number(tr("vector.stencil_bridges"), tr("vector.stencil_bridges_label"),
                                               self._bridge_mm, 0.1, 50.0, 2)
        if not width:
            return []
        self._bridge_mm = width
        pairs = []
        for obj in objects:
            bridged = boolean_ops.stencil_bridges(obj.world_path(), width)
            if bridged is not None:
                pairs.append((obj, path_ops.world_path_to_svg_object(bridged, obj.layer_id, source_tag="path")))
        if not pairs:
            self.editor.status.emit(tr("vector.stencil_bridges_none"))
        return self._replace(pairs)

    def offset_selection(self):
        """« Décaler le contour… » : chaque contour choisi reçoit `copies` contours décalés, à `distance`,
        2 × `distance`… (positif : vers l'extérieur, négatif : vers l'intérieur), sur le même calque. L'original
        reste ; une seule étape d'annulation ; les nouveaux contours sont sélectionnés."""
        objects = [obj for obj in self.editor.selected_objects() if path_ops.can_offset(obj)]
        if not objects:
            self.editor.dialogs.info(tr("vector.selection_title"), tr("vector.offset_nothing"))
            return []
        values = self.editor.dialogs.ask_values(tr("vector.offset_title"), [
            (tr("vector.offset_label"), self._offset[0], -500.0, 500.0, 2),
            (tr("vector.copies_label"), self._offset[1], 1, 50, 0)])
        if values is None or values[0] == 0:
            return []
        distance, copies = values[0], int(values[1])
        self._offset = (distance, copies)
        created, failed = [], 0
        for obj in objects:
            for k in range(1, copies + 1):
                shifted, bad = path_ops.offset_object(obj, distance * k)
                failed += bad
                if shifted is not None:
                    created.append(shifted)
        if not created:
            self.editor.dialogs.warning(tr("vector.offset_title"), tr("vector.offset_failed"))
            return []
        self.editor.add_objects(created, select=True)
        if failed:
            self.editor.status.emit(tr("vector.offset_partial").format(count=failed))
        return created
