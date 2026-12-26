"""Properties panel of the selection, under the canvas of the vector editor: description, X / Y position, rotation,
layer, width / height (with "keep the ratio"; anchor point for a lone shape), settings of a lone text or image,
and for several objects align and distribute.

The widgets are built by the window; this panel fills them according to the selection (refresh) and passes the
inputs to the controller of the editor (VectorEditorController), which modifies the document.

    panel = VectorPropertiesPanel(widgets, layers, canvas, editor)
    canvas.selection_changed.connect(panel.refresh)
"""
from dataclasses import dataclass

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QLabel, QLineEdit,
                             QSpinBox, QToolButton, QWidget)

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr
from laser_studio.models.image_settings import ImageSettings
from laser_studio.ui.vector_editor.image.resolution_box import RESOLUTION_FOCAL, RESOLUTION_LMM
from laser_studio.models.layers import layer_label
from laser_studio.models.vector_objects import (IGNORED_LAYER_ID, GroupObject, RasterObject, ShapeObject,
                                               SvgPathObject, TextObject)
from laser_studio.vector import arrange, group_transform
from laser_studio.ui.widgets.font_combo import FontComboBox


# Nœuds choisis dont X (ou Y) diffère de plus que l'affichage (2 décimales) : valeur du premier, en rouge.
MIXED_TOLERANCE_MM = 0.005
MIXED_COLOR = "#e74c3c"
KEEP_RATIO_PREF = "vector_keep_ratio"      # « conserver le ratio » : dernier choix, mémorisé


@dataclass
class PropertiesWidgets:
    """Widgets of the panel, built by the window."""
    label: QLabel                 # description de la sélection
    box: QWidget                  # cadre « Position », masqué sans sélection
    x: QDoubleSpinBox
    y: QDoubleSpinBox
    rotation: QDoubleSpinBox
    layer: QComboBox
    text_row: QWidget             # réglages d'un texte seul
    text: QLineEdit
    font: FontComboBox
    bold: QCheckBox
    italic: QCheckBox
    font_size: QDoubleSpinBox
    letter_spacing: QDoubleSpinBox
    stretch: QDoubleSpinBox
    image_row: QWidget            # réglages d'une image seule : ImageSettingsPanel
    size_row: QWidget             # largeur / hauteur (toute sélection qui peut bouger)
    width: QDoubleSpinBox
    height: QDoubleSpinBox
    ratio_lock: QToolButton       # coché : la largeur et la hauteur changent ensemble
    anchor_row: QWidget           # ancrage (forme seule)
    anchor_lock: QCheckBox
    anchor: QComboBox
    sides_row: QWidget            # forme seule : côtés ou branches, rayon intérieur, rayon des coins
    sides: QSpinBox
    sides_label: QLabel
    inner_ratio: QSpinBox         # étoile : rayon intérieur (% du rayon extérieur)
    inner_label: QLabel
    corner_radius: QDoubleSpinBox
    corner_label: QLabel
    align_row: QWidget            # aligner / répartir (plusieurs objets)


def _has_curved_text(objects):
    """True if a text on a circle or along a path is in `objects`, or in one of their groups: it does not stretch in
    width (a straight text does: group_transform.scale_group).

    Args:
        objects: objects of the document.

    Returns:
        True if one of them, or of their group children, is a text on a circle or along a path.
    """
    return any((isinstance(obj, TextObject) and not group_transform.is_straight_text(obj))
               or (isinstance(obj, GroupObject) and _has_curved_text(obj.children)) for obj in objects)


class VectorPropertiesPanel(QObject):
    """Fill the panel according to the canvas selection and pass the inputs to the controller of the editor. Signal
    image_selected(image or None): the image selected alone (the image bar follows).
    """

    image_selected = pyqtSignal(object)

    def __init__(self, widgets, layers, canvas, editor, parent=None):
        super().__init__(parent)
        self.w = widgets
        self.layers = layers
        self.canvas = canvas
        self.editor = editor
        widgets.x.valueChanged.connect(lambda value: self._on_coordinate(0, value))
        widgets.y.valueChanged.connect(lambda value: self._on_coordinate(1, value))
        self._nodes_shown = False         # X / Y montrent les nœuds choisis (édition des nœuds)
        widgets.rotation.valueChanged.connect(self.on_position_changed)
        widgets.layer.currentIndexChanged.connect(self.on_layer_changed)
        self._ratio = None                # largeur / hauteur gardée par « conserver le ratio »
        # Choix de l'utilisateur, rendu après une sélection avec du texte ; mémorisé d'une session à l'autre, et
        # conservé (proportions liées) la toute première fois.
        self._keep_ratio = ui_preferences().get_bool(KEEP_RATIO_PREF, True)
        widgets.width.valueChanged.connect(self.on_width_changed)
        widgets.height.valueChanged.connect(self.on_height_changed)
        widgets.ratio_lock.toggled.connect(self.on_ratio_lock_toggled)
        widgets.sides.valueChanged.connect(editor.set_selected_sides)
        widgets.inner_ratio.valueChanged.connect(lambda v: editor.set_selected_shape_value("inner_ratio", v / 100))
        widgets.corner_radius.valueChanged.connect(lambda v: editor.set_selected_shape_value("corner_radius_mm", v))
        # Texte : appliqué lettre par lettre ; toute la saisie (jusqu'à Entrée ou la sortie du champ) est une seule
        # étape d'annulation.
        self._typing = False
        widgets.text.textEdited.connect(self._on_text_typed)
        widgets.text.editingFinished.connect(self._on_text_finished)
        widgets.font.currentFontChanged.connect(lambda f: self._set_text(font_family=f.family()))
        widgets.bold.toggled.connect(lambda on: self._set_text(bold=on))
        widgets.italic.toggled.connect(lambda on: self._set_text(italic=on))
        widgets.font_size.valueChanged.connect(lambda v: self._set_text(size_mm=v))
        widgets.letter_spacing.valueChanged.connect(lambda v: self._set_text(letter_spacing_mm=v))
        widgets.stretch.valueChanged.connect(lambda v: self._set_text(stretch_x=v / 100.0))
        # Image : les champs d'ImageSettingsPanel liés à un modèle de réglages qui reflète l'image choisie ;
        # ce que l'utilisateur y change va à l'image (editor.images).
        self.image_settings = ImageSettings(self)
        self._showing_image = False
        widgets.image_row.bind_settings(self.image_settings)
        self.image_settings.changed.connect(self._on_image_settings_changed)
        widgets.image_row.resolution_changed.connect(self._on_resolution_changed)
        canvas.selection_changed.connect(self.refresh)
        canvas.nodes_changed.connect(self.refresh)
        canvas.nodes_mode_changed.connect(self.refresh)
        canvas.object_moved.connect(self.on_object_moved)
        editor.properties_changed.connect(self.refresh)

    @staticmethod
    def _set_quietly(spin, value):
        spin.blockSignals(True)
        spin.setValue(value)
        spin.blockSignals(False)

    def refresh(self, _obj=None):
        """Bring the panel in line with the canvas selection (or the chosen nodes, in node editing).

        Args:
            _obj: argument of the connected signal, not used.
        """
        w = self.w
        if self._show_nodes():
            return
        objects = [item.obj for item in self.canvas.selected_items_vector()]
        if not objects:
            w.label.setText(tr("ui.no_selection_label"))
            w.box.setEnabled(False)
            w.box.setVisible(False)
            w.size_row.setVisible(False)
            w.sides_row.setVisible(False)
            w.align_row.setVisible(False)
            w.image_row.setVisible(False)
            self.image_selected.emit(None)
            return

        group_left, group_bottom, group_right, group_top = arrange.group_bounds(objects)
        w.label.setText(self._describe(objects))
        w.box.setEnabled(True)
        w.box.setVisible(True)
        # Objet ignoré : plus de tracé actif, donc pas de position fiable ; seul son calque se change (le
        # remettre sur un calque le fait réapparaître).
        movable = not any(obj.is_ignored() for obj in objects)
        for spin in (w.x, w.y, w.rotation):
            spin.setEnabled(movable)
        w.layer.setEnabled(True)
        w.align_row.setVisible(movable)       # un seul objet : aligner sur le plateau (menu « ⋯ »)

        spins = (w.x, w.y, w.rotation, w.width, w.height)
        for spin in spins:
            spin.blockSignals(True)
        # X/Y : coin inférieur gauche du groupe
        w.x.setValue(group_left)
        w.y.setValue(group_bottom)
        w.rotation.setValue(objects[0].rotation_deg)
        # Largeur / hauteur : celles d'une forme seule (son ancrage s'applique), sinon l'encombrement de la
        # sélection.
        w.size_row.setVisible(movable)
        w.anchor_row.setVisible(len(objects) == 1 and getattr(objects[0], "kind", None) == "shape")
        shape_type = getattr(objects[0], "shape_type", None) if len(objects) == 1 else None
        polygon = shape_type in ShapeObject.COUNTED
        star = shape_type == ShapeObject.STAR
        w.sides_row.setVisible(shape_type in ShapeObject.ROUNDABLE + (ShapeObject.SPIRAL,))
        for widget in (w.sides, w.sides_label):
            widget.setVisible(polygon)
        for widget in (w.inner_ratio, w.inner_label):
            widget.setVisible(star)
        for widget in (w.corner_radius, w.corner_label):
            widget.setVisible(shape_type in ShapeObject.ROUNDABLE)
        w.sides_label.setText(tr("vector.star_branches" if star else "vector.spiral_turns"
                                 if shape_type == ShapeObject.SPIRAL else "vector.dlg.sides"))
        if polygon:
            self._set_quietly(w.sides, objects[0].sides)
        if star:
            self._set_quietly(w.inner_ratio, round(100 * getattr(objects[0], "inner_ratio", 0.5)))
        if shape_type in ShapeObject.ROUNDABLE:
            self._set_quietly(w.corner_radius, getattr(objects[0], "corner_radius_mm", 0.0) or 0.0)
        width, height = self._size_of(objects, group_left, group_bottom, group_right, group_top)
        w.width.setValue(width)
        w.height.setValue(height)
        self._force_ratio(_has_curved_text(objects))
        self._remember_ratio()
        for spin in spins:
            spin.blockSignals(False)

        text = objects[0] if len(objects) == 1 and isinstance(objects[0], TextObject) else None
        w.text_row.setVisible(text is not None)
        if text is not None:
            self._show_text(text)
        image = objects[0] if len(objects) == 1 and isinstance(objects[0], RasterObject) else None
        w.image_row.setVisible(image is not None)
        if image is not None:
            self._show_image(image)
        self.image_selected.emit(image)

        w.layer.blockSignals(True)
        w.layer.clear()
        for layer in self.layers.layers:
            w.layer.addItem(layer_label(layer), layer.id)
        # Calque « Ignoré » : l'objet disparaît (ni gravé ni découpé) ; le bouton X de la liste le rend.
        w.layer.addItem(tr("objects.ignored_layer"), IGNORED_LAYER_ID)
        if len(objects) == 1:
            idx = w.layer.findData(objects[0].layer_id)
            if idx >= 0:
                w.layer.setCurrentIndex(idx)
        w.layer.blockSignals(False)

    def _text_widgets(self):
        w = self.w
        return (w.text, w.font, w.bold, w.italic, w.font_size, w.letter_spacing, w.stretch)

    def _show_text(self, obj):
        """Settings of the text `obj` in the fields, without sending them back to the controller."""
        w = self.w
        for widget in self._text_widgets():
            widget.blockSignals(True)
        if w.text.text() != obj.text:                 # garde le curseur d'une saisie en cours
            w.text.setText(obj.text)
        w.font.setCurrentFont(QFont(obj.font_family))
        w.bold.setChecked(bool(obj.bold))
        w.italic.setChecked(bool(obj.italic))
        w.font_size.setValue(obj.size_mm)
        w.letter_spacing.setValue(obj.letter_spacing_mm)
        w.stretch.setValue(getattr(obj, "stretch_x", 1.0) * 100.0)
        w.stretch.setEnabled(group_transform.is_straight_text(obj))
        for widget in self._text_widgets():
            widget.blockSignals(False)

    def _show_image(self, obj):
        """Settings of the image `obj` in the fields, without sending them back to the controller."""
        values = self.editor.images.values(obj)
        box = self.w.image_row.resolution_box
        self._showing_image = True
        try:
            self.image_settings.update(**{k: v for k, v in values.items() if k in ImageSettings.FIELDS})
            if values["lines_mm"] > 0:
                box.restore_state(RESOLUTION_LMM, None, values["lines_mm"])
            else:                                        # pas encore choisie : celle de la focale, comme l'onglet
                box.restore_state(RESOLUTION_FOCAL, None, None)
        finally:
            self._showing_image = False

    def _on_image_settings_changed(self, changes):
        if not self._showing_image:
            self.editor.images.set_properties(**changes)

    def _on_resolution_changed(self, lines_mm):
        if not self._showing_image:
            self.editor.images.set_properties(lines_mm=lines_mm)

    def _set_text(self, keep_step=False, **values):
        if self.editor.set_text_properties(keep_step=keep_step, **values) is not None:
            self.refresh()                            # description, largeur et hauteur suivent le texte

    def _on_text_typed(self, text):
        if text:                                      # vide : le canevas garde le dernier texte
            self._set_text(keep_step=self._typing, text=text)
            self._typing = True

    def _on_text_finished(self):
        self._typing = False
        if not self.w.text.text():                    # texte vidé : refusé, le champ le rend
            self.refresh()

    def _show_nodes(self):
        """In node editing, with chosen nodes: X / Y are theirs (the other settings are withdrawn). Different
        values: the first one, in red; typing one aligns them all. False otherwise.

        Returns:
            True if the panel now shows the chosen nodes, False otherwise.
        """
        w, nodes = self.w, self.canvas.nodes
        self._nodes_shown = nodes.active and bool(nodes.selected)
        for spin in (w.x, w.y):
            spin.setStyleSheet("")
            spin.setToolTip("")
        if not self._nodes_shown:
            return False
        positions = nodes.selected_positions()
        w.label.setText(tr("vector.nodes_selected").format(n=len(positions)))
        w.box.setEnabled(True)
        w.box.setVisible(True)
        for row in (w.size_row, w.sides_row, w.align_row, w.image_row, w.text_row, w.anchor_row):
            row.setVisible(False)
        w.rotation.setEnabled(False)
        w.layer.setEnabled(False)
        for axis, spin in ((0, w.x), (1, w.y)):
            values = [position[axis] for position in positions]
            spin.setEnabled(True)
            if not spin.hasFocus():         # en cours de frappe : la valeur tapée reste telle quelle
                self._set_quietly(spin, values[0])
            if max(values) - min(values) > MIXED_TOLERANCE_MM:
                spin.setStyleSheet(f"color: {MIXED_COLOR};")
                spin.setToolTip(tr("vector.nodes_mixed"))
        return True

    def _on_coordinate(self, axis, value):
        if self._nodes_shown:
            self.canvas.nodes.set_selected_coordinate(axis, value)
        else:
            self.on_position_changed(value)

    def on_layer_changed(self, _index):
        """Layer chosen in the list: give it to the selection.

        Args:
            _index: index in the list, not used.
        """
        self.editor.set_selected_layer(self.w.layer.currentData())

    def on_object_moved(self, obj):
        """Object moved with the mouse: X / Y updated without triggering on_position_changed again (signal loop).

        Args:
            obj: object that has just been moved.
        """
        if self.w.box.isEnabled():
            self._set_quietly(self.w.x, obj.x_mm)
            self._set_quietly(self.w.y, obj.y_mm)

    def on_position_changed(self, _value):
        """Move the selected object or group to the entered position.

        Args:
            _value: value of the spin box, not used.
        """
        self.editor.move_selection_to(self.w.x.value(), self.w.y.value(), self.w.rotation.value())

    @staticmethod
    def _size_of(objects, left, bottom, right, top):
        if len(objects) == 1 and getattr(objects[0], "kind", None) == "shape":
            return float(objects[0].width_mm), float(objects[0].height_mm)
        return right - left, top - bottom

    def _force_ratio(self, forced):
        """A text on a circle or a path does not stretch in width (only its spacing would follow): with such a text
        in the selection, the ratio is kept automatically; otherwise the button takes back the choice of the
        user.

        Args:
            forced: True locks the ratio and disables the button.
        """
        lock = self.w.ratio_lock
        lock.blockSignals(True)
        lock.setChecked(forced or self._keep_ratio)
        lock.blockSignals(False)
        lock.setEnabled(not forced)
        lock.setToolTip(tr("ui.vector_keep_ratio_text_tip") if forced else tr("ui.vector_keep_ratio_tip"))

    def on_ratio_lock_toggled(self, checked):
        """Remember the "keep the ratio" choice.

        Args:
            checked: state of the "keep the ratio" button.
        """
        self._keep_ratio = checked
        ui_preferences().set(KEEP_RATIO_PREF, checked)
        self._remember_ratio()

    def _remember_ratio(self):
        height = self.w.height.value()
        self._ratio = self.w.width.value() / height if height > 0 else None

    def on_width_changed(self, width):
        """Width entered: the height follows if the ratio is locked, then apply the size.

        Args:
            width: width entered in mm.
        """
        if self.w.ratio_lock.isChecked() and self._ratio:
            self._set_quietly(self.w.height, width / self._ratio)
        self._apply_size()

    def on_height_changed(self, height):
        """Height entered: the width follows if the ratio is locked, then apply the size.

        Args:
            height: height entered in mm.
        """
        if self.w.ratio_lock.isChecked() and self._ratio:
            self._set_quietly(self.w.width, height * self._ratio)
        self._apply_size()

    def _describe(self, objects):
        """Description line of the selection (nature, size, layer)."""
        group_left, group_bottom, group_right, group_top = arrange.group_bounds(objects)
        if len(objects) > 1:
            desc = (
                f"{len(objects)} objets sélectionnés — "
                f"Zone : {group_right - group_left:.2f} × "
                f"{group_top - group_bottom:.2f} mm"
            )
        else:
            obj = objects[0]
            layer = self.layers.get(obj.layer_id)
            layer_name = tr("objects.ignored_layer") if obj.is_ignored() else layer.name if layer else "?"
            if isinstance(obj, TextObject):
                desc = (
                    f"Texte : « {obj.text} » — "
                    f"police {obj.font_family}, {obj.size_mm:.1f} mm — "
                    f"Calque : {layer_name}"
                )
            elif isinstance(obj, GroupObject):
                key = "objects.group_desc_one" if len(obj.children) == 1 else "objects.group_desc"
                desc = tr(key).format(operation=(getattr(obj, "name", "") or "").strip()
                                      or tr(f"objects.op.{obj.operation}"), n=len(obj.children), layer=layer_name)
            elif isinstance(obj, SvgPathObject):
                desc = f"Élément SVG importé ({obj.source_tag}) — Calque : {layer_name}"
            elif isinstance(obj, RasterObject):
                desc = tr("objects.raster_desc").format(w=obj.width_mm, h=obj.height_mm, layer=layer_name)
            elif obj.kind == "sketch":
                desc = tr("sketch.desc").format(lines=len(obj.sketch["lines"]), circles=len(obj.sketch["circles"]),
                                                constraints=len(obj.sketch["constraints"]), layer=layer_name)
            else:
                desc = (
                    f"Forme : {obj.shape_type} "
                    f"({obj.width_mm:.1f} × {obj.height_mm:.1f} mm) — "
                    f"Calque : {layer_name}"
                )
        return desc

    def _apply_size(self):
        """Entered width / height; for a shape with locked anchor, the chosen corner (or the origin = 1st point)
        stays fixed.
        """
        w = self.w
        anchor_id = None
        if w.anchor_lock.isChecked():
            anchor_id = w.anchor.currentData() or "origin"
        objects = self.editor.resize_selection(w.width.value(), w.height.value(), anchor_id)
        if not objects:
            return
        # X / Y (et la taille, arrondie par les bornes des champs) affichés sans reboucler sur les champs.
        left, bottom, right, top = arrange.group_bounds(objects)
        self._set_quietly(w.x, left)
        self._set_quietly(w.y, bottom)
        width, height = self._size_of(objects, left, bottom, right, top)
        self._set_quietly(w.width, width)
        self._set_quietly(w.height, height)
        w.label.setText(self._describe(objects))      # la taille citée dans la description suit
        if len(objects) == 1 and isinstance(objects[0], TextObject):
            self._show_text(objects[0])               # la taille de police a suivi la largeur / hauteur
        if not w.ratio_lock.isChecked():
            self._remember_ratio()
