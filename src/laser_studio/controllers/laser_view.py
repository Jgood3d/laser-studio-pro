"""Vue laser de l'éditeur : calcule ce que la machine fera du dessin et le donne au canevas
(ui/vector_editor/laser_view.py), recalculé peu après chaque changement tant que la vue est affichée.

- ordre et sens de découpe, kerf compensé et ponts de maintien : les mêmes calculs que le G-Code
  (gcode/vector.contour_preview, sur vector/layer_data.extract_vector_layer_data) ;
- problèmes de géométrie par objet (vector/geometry_check.py) : hors plateau, tracé ouvert sur un remplissage,
  doublon, contours de découpe croisés.

    laser = LaserViewController(editor, grbl)      # editor : VectorEditorController ; grbl : GrblConfig ou None
    laser.set_enabled(True)
"""
from PyQt6.QtCore import QObject, QTimer

from laser_studio.gcode.vector import contour_preview
from laser_studio.i18n import tr
from laser_studio.vector import geometry_check, path_ops
from laser_studio.vector.layer_data import extract_vector_layer_data

REFRESH_DELAY_MS = 200       # après une rafale de changements (glisser, frappe), un seul calcul


class LaserViewController(QObject):
    def __init__(self, editor, grbl, parent=None):
        super().__init__(parent)
        self.editor = editor
        self.grbl = grbl
        self.enabled = False
        self.issues = []             # [(objet, code)] du dernier calcul
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(REFRESH_DELAY_MS)
        self._timer.timeout.connect(self.refresh)

    @property
    def view(self):
        return self.editor.canvas.laser_view

    def set_enabled(self, on):
        """Case « Vue laser » de l'onglet."""
        self.enabled = bool(on)
        if self.enabled:
            self.refresh()
        else:
            self._timer.stop()
            self.view.clear()

    def schedule(self, *_args):
        """Le dessin, un calque ou le plateau a changé : recalcul bientôt (si la vue est affichée)."""
        if self.enabled:
            self._timer.start()

    def _entries(self, objects):
        layers = self.editor.layers
        entries = []
        for obj in objects:
            layer = layers.get(obj.layer_id)
            try:
                polylines = [[(p.x(), p.y()) for p in line] for line in path_ops.path_to_polylines(obj.world_path())]
            except Exception:   # objet sans tracé (image sans cadre) : rien à contrôler
                polylines = []
            points = [p for line in polylines for p in line]
            box = (min(x for x, _y in points), min(y for _x, y in points),
                   max(x for x, _y in points), max(y for _x, y in points)) if points else None
            entries.append({"mode": layer.mode if layer is not None else None, "polylines": polylines, "box": box})
        return entries

    def refresh(self):
        """Recalcule et redessine la vue laser ; dit combien de problèmes elle montre."""
        if not self.enabled:
            return
        editor = self.editor
        # Un objet masqué est gravé quand même (le masquage ne joue que sur l'affichage) ; un objet ignoré ou de
        # construction ne l'est pas.
        objects = [obj for obj in editor.document.closed_objects() if not (obj.is_ignored() or obj.is_construction())]
        layers_data = extract_vector_layer_data(objects, editor.layers)
        preview = contour_preview(layers_data, safe_cut_order=getattr(self.grbl, "safe_cut_order", True),
                                  merge_edges=getattr(self.grbl, "merge_edges", False))
        paths = [path for _layer, layer_paths in preview for path in layer_paths]
        found = geometry_check.object_issues(self._entries(objects), editor.machine.bed_w, editor.machine.bed_h,
                                             spot=editor.machine.focal)
        self.issues = [(objects[i], code) for i, code in found]
        self.view.show(paths, [(obj.world_path(), code) for obj, code in self.issues])
        editor.status.emit(tr("check.summary").format(count=len(self.issues)) if self.issues
                           else tr("check.none"))
