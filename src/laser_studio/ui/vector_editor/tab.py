""""Préparer" (prepare) tab (vector editor): at the top, Import (as long as the canvas is empty), the edit bar which
follows the chosen object (written names) and the magnetic grid; the canvas with, on its left, the fixed bar of
tools (selection, text, drawing and shape tools); on the right, the object list (ObjectsPanel), with the
properties of the selection below (alignment included, for several objects).

    tab = VectorEditorTab(canvas)
    tab.command.connect(lambda name: commands[name]())      # "rotate", "align_left"...
    tab.draw_tool_requested.connect(editor.choose_draw_tool)
    editor.draw_tool_changed.connect(tab.show_draw_tool)

It is a view: each button emits `command(name)` (names in COMMANDS), the mouse tools `draw_tool_requested(tool)`,
the "Camera background" switch `camera_background_toggled(active)`, its "Refresh" button
`camera_refresh_requested()` and its "Settings" `camera_settings_requested()`; the magnetic grid sets the canvas
directly. The properties panel (VectorPropertiesPanel) fills `properties_widgets`; the object list
(`objects_panel`) emits its own signals.
"""
from PyQt6.QtCore import QEvent, QSize, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QActionGroup, QIcon, QKeySequence
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFrame, QGridLayout,
                             QGroupBox, QHBoxLayout, QLabel, QLineEdit, QMainWindow, QMenu, QSplitter, QStyle, QToolBar,
                             QToolButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget, QWidgetAction)

from laser_studio.i18n import tr
from laser_studio.plugin_loader import tool_plugins
from laser_studio.ui.vector_editor.image.settings_panel import ImageSettingsPanel
from laser_studio.ui.vector_editor.image.icons import crop_icon, original_icon
from laser_studio.models.vector_objects import GroupObject, TextObject
from laser_studio.models.materials import material_label
from laser_studio.ui.app.theme import compact_density
from laser_studio.ui.utils import import_button, palette_icon
from laser_studio.ui.vector_editor.context_menu import add_select_entries, add_selection_entries
from laser_studio.ui.vector_editor.empty_hint import EmptyCanvasHint, _without_emoji
from laser_studio.ui.vector_editor.tools.snapping import RADIUS_PX
from laser_studio.ui.vector_editor.objects_panel import ObjectsPanel, modify_icon, operation_icon, scissors_icon
from laser_studio.ui.vector_editor.properties_panel import PropertiesWidgets
from laser_studio.ui.vector_editor.rulers import Ruler
from laser_studio.ui.vector_editor.shortcuts import PLAIN_COMMANDS, key_command, list_forwards, with_shortcut
from laser_studio.ui.vector_editor.tools.drawing import TOOL_VARIANTS
from laser_studio.ui.widgets import FloatingToolBar
from laser_studio.ui.widgets.font_combo import FontComboBox
from laser_studio.ui.widgets.side_drawer import SideDrawer
from laser_studio.ui.widgets.spin_boxes import double_spin, int_spin
from laser_studio.vector import boolean_ops, snap_targets

# Largeur de la colonne de droite (liste des objets et propriétés), en px.
SIDE_WIDTH = 420
SIDE_MIN_WIDTH = 330
# Écran de moins de NARROW_SCREEN_WIDTH px de large (surface disponible) : colonne de droite à NARROW_SIDE_WIDTH, et
# colonnes d'icônes de la liste des objets serrées pour rendre la place aux noms.
NARROW_SCREEN_WIDTH = 1600
NARROW_SIDE_WIDTH = 340
# Écart entre la poignée du séparateur et la colonne de droite, en px.
SIDE_LEFT_MARGIN = 6
# Barre d'édition, en haut du canevas, noms écrits : (commande, clé du libellé, icône) ; None = séparateur. Elle suit
# l'objet choisi (update_edit_bar) : sans sélection, les générateurs, Annuler, Refaire et Disposer seulement.
# « Tout supprimer » et les zooms sont au clic droit dans le vide, et dans la recherche (F3).
EDIT_ACTIONS = (
    ("generators", "ui.vector_generators", "tools-wizard"),
    None,
    ("undo", "ui.vector_undo", "edit-undo"),
    ("redo", "ui.vector_redo", "edit-redo"),
    None,
    ("edit", "ui.vector_edit_selection", "document-edit"),
    ("rotate", "ui.vector_rotate_90", "object-rotate-right"),
    ("duplicate", "ui.vector_duplicate", "edit-duplicate"),
    ("serial", "ui.vector_serial_duplicate", "view-grid"),
    ("circular", "vector.circular_array", "vector-circular-array"),
    ("nesting", "ui.vector_nesting", "object-group"),
    ("jig", "ui.vector_jig", "draw-rectangle"),
    ("union", "objects.op.union", None),
    ("difference", "objects.op.difference", None),
    ("intersection", "objects.op.intersection", None),
    ("exclusion", "objects.op.exclusion", None),
    ("divide", "vector.divide", None),
    ("explode", "vector.explode_path", "object-ungroup"),
    ("offset", "vector.offset_path", "vector-offset"),
    ("cut_around", "vector.cut_around", "vector-offset"),
    ("nodes", "vector.edit_nodes", "format-node-curve"),
    ("text_follow", "vector.text_follow", "text-follow-path"),
    ("medal", "vector.medal", "games-highscores"),
    ("to_path", "vector.to_path", "object-to-path"),          # un texte choisi seulement (update_edit_bar)
    ("delete", "ui.vector_delete", "edit-delete"),
)
# Boutons des opérations booléennes et de « Diviser » (icônes dessinées) : actifs dès deux objets choisis.
COMBINE_COMMANDS = (*boolean_ops.BOOLEAN_OPERATIONS, "divide")
# Outils rangés dans un bouton à menu nommé : groupe -> (clé du libellé, icône, commandes). Le bouton prend la place
# du premier outil du groupe.
EDIT_GROUPS = {
    "arrange": ("vector.group_arrange", "object-columns", ("serial", "circular", "nesting", "jig")),
    "combine": ("objects.boolean_menu", None, COMBINE_COMMANDS),
    "paths": ("vector.group_paths", "format-node-curve",
              ("explode", "offset", "cut_around", "nodes", "text_follow", "medal")),
}
# Boutons de la barre d'édition sans nom écrit : leur icône suffit (le nom reste en infobulle).
# « Convertir en tracé » aussi : écrit, il poussait Supprimer et Plus hors de la barre à 1366 px.
ICON_ONLY = {"undo", "redo", "to_path", "image_rotate_left", "image_rotate_right", "image_mirror_h", "image_mirror_v",
             "image_reset"}
# Barre de gauche : ajouter un texte (les formes se dessinent avec les outils de la souris).
CREATE_ACTIONS = (
    ("text", "ui.vector_add_text", "insert-text"),
    ("sketch_toggle", "ui.vector_sketch_toggle", "draw-line"),
)
# Outils de la souris (un seul coché à la fois) : (outil, clé du libellé, icône).
DRAW_TOOLS = (
    (None, "ui.vector_tool_select", "tool-pointer"),
    ("nodes", "ui.vector_tool_nodes", "format-node-curve"),
    ("polyline", "ui.vector_tool_polyline", "draw-polyline"),
    ("bezier", "ui.vector_tool_bezier", "draw-bezier-curves"),
    ("rect", "ui.vector_tool_rect", "draw-rectangle"),
    ("polygon", "ui.vector_tool_polygon", "draw-polygon"),
    ("circle", "ui.vector_tool_circle", "draw-circle"),
    ("ellipse", "ui.vector_tool_ellipse", "draw-ellipse"),
    ("measure", "ui.vector_tool_measure", "measure"),
    ("trim", "ui.vector_tool_modify", None),            # icône dessinée : objects_panel.modify_icon
    ("scissors", "ui.vector_tool_scissors", None),      # icône dessinée : objects_panel.scissors_icon
)
# Barre des nœuds, en haut du canevas pendant l'édition des nœuds (comme dans Inkscape) : type du nœud choisi,
# puis ses segments. (commande, clé du libellé, icône) ; None = séparateur.
NODE_ACTIONS = (
    ("node_cusp", "ui.vector_node_cusp", "node-type-cusp"),
    ("node_smooth", "ui.vector_node_smooth", "node-type-smooth"),
    ("node_symmetric", "ui.vector_node_symmetric", "node-type-symmetric"),
    ("node_auto", "ui.vector_node_auto", "node-type-auto-smooth"),
    None,
    ("segment_line", "ui.vector_segment_line", "node-segment-line"),
    ("segment_curve", "ui.vector_segment_curve", "node-segment-curve"),
    None,
    ("node_start", "ui.vector_node_start", "go-home"),
)
# Actions de l'image choisie seule, dans la barre d'édition à la place des autres.
# (commande, clé du libellé, icône) ; None = séparateur. « Afficher l'originale » est ajouté à la fin.
IMAGE_ACTIONS = (
    ("image_crop", "img.crop_tip", None),
    None,
    ("image_rotate_left", "img.rotate_left", "object-rotate-left"),
    ("image_rotate_right", "img.rotate_right", "object-rotate-right"),
    None,
    ("image_mirror_h", "img.mirror_h", "object-flip-horizontal"),
    ("image_mirror_v", "img.mirror_v", "object-flip-vertical"),
    None,
    ("image_reset", "img.reset", "document-revert"),
    ("delete", "img.delete", "edit-delete"),
    None,
    ("image_compare", "img.compare_algos", "view-split-left-right"),
)
# Alignement, dans les propriétés quand plusieurs objets sont choisis : (commande, clé du libellé) ; None = séparateur.
ALIGN_ACTIONS = (
    ("align_left", "ui.vector_align_left"),
    ("align_center_h", "ui.vector_align_center_h"),
    ("align_right", "ui.vector_align_right"),
    None,
    ("align_top", "ui.vector_align_top"),
    ("align_middle_v", "ui.vector_align_middle_v"),
    ("align_bottom", "ui.vector_align_bottom"),
    None,
    ("distribute_h", "ui.vector_distribute_h"),
    ("distribute_v", "ui.vector_distribute_v"),
)
# Menu « ⋯ » de l'alignement : référence (choix exclusif, la première par défaut), puis répartir avec un écart.
ALIGN_REFERENCES = (("align_ref_selection", "ui.vector_align_ref_selection"),
                    ("align_ref_first", "ui.vector_align_ref_first"),
                    ("align_ref_bed", "ui.vector_align_ref_bed"))
ALIGN_MENU = ALIGN_REFERENCES + (None, ("distribute_gap_h", "ui.vector_distribute_gap_h"),
                                 ("distribute_gap_v", "ui.vector_distribute_gap_v"))
# Zoom et cadrage sur toutes les pièces, toujours visibles à droite de la rangée du haut (aussi au clic droit dans
# le vide).
ZOOM_ACTIONS = (("zoom_out", "ui.vector_zoom_out", "zoom-out"), ("zoom_in", "ui.vector_zoom_in", "zoom-in"),
                ("zoom_fit", "ui.vector_zoom_fit", "zoom-fit-best"))
CAMERA_REFRESH_KEY = "F4"
# Toutes les commandes émises par l'onglet.
COMMANDS = ("import", *(tool.key for tool in tool_plugins())) + tuple(
    entry[0] for entry in EDIT_ACTIONS + CREATE_ACTIONS + ALIGN_ACTIONS + ALIGN_MENU + NODE_ACTIONS + IMAGE_ACTIONS
    + ZOOM_ACTIONS if entry)


def _grouped(entries, actions, make_menu):
    """Actions of the edit bar, those of a group (EDIT_GROUPS) replaced by the menu button of the group, at the
    place of its first tool; make_menu(group) creates the action of the button. None = separator.

    Args:
        entries: entries of the edit bar, None for a separator.
        actions: QAction of each entry.
        make_menu: creates the menu button action of a group.

    Returns:
        The actions of the bar, those of a group replaced by its menu button.
    """
    group_of = {name: group for group, (_key, _icon, names) in EDIT_GROUPS.items() for name in names}
    result, menus = [], {}
    for entry, action in zip(entries, actions):
        group = group_of.get(entry[0]) if entry else None
        if group is None:
            result.append(action)
            continue
        if group not in menus:
            menus[group] = make_menu(group)
            result.append(menus[group])
        if group != "combine":                          # l'infobulle des opérations est une phrase
            action.setText(action.toolTip())            # dans un menu, le libellé sans pictogramme
        menus[group].menu().addAction(action)
    return result


def _toolbar(actions):
    """Fixed toolbar of `actions`; None = separator."""
    bar = QToolBar()
    for action in actions:
        if action is None:
            bar.addSeparator()
        else:
            bar.addAction(action)
    return bar


class VectorEditorTab(QWidget):
    """`canvas`: VectorCanvasView, placed in the tab under the row of tools."""

    command = pyqtSignal(str)
    operation_hovered = pyqtSignal(str)       # bouton booléen survolé (aperçu du résultat) ; "" : plus survolé
    draw_tool_requested = pyqtSignal(object)
    camera_background_toggled = pyqtSignal(bool)
    camera_refresh_requested = pyqtSignal()
    camera_settings_requested = pyqtSignal()
    vectorize_requested = pyqtSignal()        # « Vectoriser une image » : la fenêtre ouvre l'onglet Vectorisation
    material_chosen = pyqtSignal(str)         # profil matériau choisi par l'utilisateur (nom)
    # Indice de l'outil actif pour la barre d'état de la fenêtre principale, sur un petit écran, tant que l'onglet y
    # est affiché ; "" : onglet caché, grand écran ou plein écran (l'indice est alors sous le canevas).
    hint_shown = pyqtSignal(str)
    _fitting = False                          # _fit_edit_bar en cours : ses propres changements ne le relancent pas

    def __init__(self, canvas, parent=None):
        super().__init__(parent)
        self.canvas = canvas
        layout = QVBoxLayout(self)
        # Une seule rangée en haut : marges réduites pour le canevas
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)
        self._toolbars()
        canvas.selection_changed.connect(self.enable_combine)
        canvas.selection_changed.connect(self.update_edit_bar)
        self.enable_combine()
        layout.addLayout(self._top_row())
        # Canevas à gauche ; à droite la liste des objets, et sous elle les propriétés de la sélection.
        self.objects_panel = ObjectsPanel()
        self.objects_panel.tree.installEventFilter(self)     # Suppr, Ctrl+Z… : au canevas (eventFilter)
        self.properties_box = self._properties_box()
        side = QWidget()
        side.setProperty("role", "sidebar")           # panneau latéral (thèmes modernes : plus sombre, à plat)
        side_row = QHBoxLayout(side)
        side_row.setContentsMargins(SIDE_LEFT_MARGIN, 0, 0, 0)
        side_row.setSpacing(4)
        side_layout = QVBoxLayout()
        side_layout.setSpacing(4)
        side_row.addLayout(side_layout, 1)
        objects_box = QGroupBox(tr("objects.box"))
        objects_layout = QVBoxLayout(objects_box)
        objects_layout.setContentsMargins(4, 4, 4, 4)
        objects_layout.addWidget(self.objects_panel)
        side_layout.addWidget(objects_box, 1)
        side_layout.addWidget(self.properties_box)
        # Barre d'outils de gauche, fixe contre le canevas : un rail sur toute la hauteur. D'abord les outils qui
        # agissent sur ce qui est dessiné (sélection, nœuds, croquis), puis ceux qui ajoutent (texte, formes…).
        select, nodes, *draw = self.draw_buttons.values()
        text = next(a for a, (name, _, _) in zip(self._create_actions, CREATE_ACTIONS) if name == "text")
        self.create_toolbar = _toolbar([select, nodes, self.sketch_button, None, text, *draw])
        self.create_toolbar.setObjectName("tool_rail")
        self.create_toolbar.setOrientation(Qt.Orientation.Vertical)
        self.create_toolbar.setIconSize(QSize(22, 22))
        canvas_area = QWidget()
        canvas_row = QHBoxLayout(canvas_area)
        canvas_row.setContentsMargins(0, 0, 0, 0)
        canvas_row.setSpacing(0)
        canvas_row.addWidget(self.create_toolbar)
        # Sous le canevas, l'indice de l'outil actif : que faire maintenant, et avec quelles touches. Sur un petit
        # écran, il passe dans la barre d'état, sur une ligne (hint_shown) : le canevas gagne sa hauteur.
        self.hint_label = QLabel()
        self.hint_label.setObjectName("canvas_hint")
        self.hint_label.setWordWrap(True)
        canvas_column = QVBoxLayout()
        canvas_column.setContentsMargins(0, 0, 0, 0)
        canvas_column.setSpacing(0)
        # Règles en mm en haut et à gauche (on en tire les guides), le canevas dans l'angle qu'elles forment.
        self.rulers = (Ruler(canvas, horizontal=True), Ruler(canvas, horizontal=False))
        ruled = QGridLayout()
        ruled.setContentsMargins(0, 0, 0, 0)
        ruled.setSpacing(0)
        ruled.addWidget(self.rulers[0], 0, 1)
        ruled.addWidget(self.rulers[1], 1, 0)
        ruled.addWidget(canvas, 1, 1)
        canvas_column.addLayout(ruled, 1)
        canvas_column.addWidget(self.hint_label)
        canvas_row.addLayout(canvas_column, 1)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(canvas_area)
        # Colonne de droite à défilement vertical : quand la hauteur manque (police ou échelle d'écran agrandie), les
        # réglages d'une image gardent leur taille au lieu de se chevaucher ; la liste des objets reste extensible.
        side_scroll = QScrollArea()
        side_scroll.setWidget(side)
        side_scroll.setWidgetResizable(True)
        side_scroll.setFrameShape(QFrame.Shape.NoFrame)
        side_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        # Repliable en tiroir (Ctrl+B) : le canevas prend alors toute la largeur.
        self.side_drawer = SideDrawer(side_scroll, "prepare")
        self.splitter.addWidget(self.side_drawer)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setChildrenCollapsible(False)
        side_scroll.setMinimumWidth(SIDE_MIN_WIDTH)
        screen = QApplication.primaryScreen()
        narrow = screen is not None and screen.availableGeometry().width() < NARROW_SCREEN_WIDTH
        self.splitter.setSizes([100000, NARROW_SIDE_WIDTH if narrow else SIDE_WIDTH])
        if narrow:
            self.objects_panel.tighten_icon_columns()
        layout.addWidget(self.splitter, 1)  # stretch: occupe l'espace restant
        # Barre flottante des nœuds, enfant du premier parent du canevas qui n'est pas un séparateur.
        self.nodes_toolbar = FloatingToolBar(self._actions(NODE_ACTIONS, lambda name, key, icon: self._action(
            tr(key), tr(f"{key}_tip"), name, icon)), self.canvas, anchor="top")
        self.nodes_toolbar.setVisible(False)               # seulement pendant l'édition des nœuds
        self.empty_hint = EmptyCanvasHint(canvas)          # canevas vide : importer, dessiner, modèle, projets récents
        self.empty_hint.command.connect(self.command)
        # Les deux gros boutons d'import s'effacent dès qu'un objet existe : l'accueil du canevas vide les remplace.
        document = canvas.document
        for signal in (document.object_added, document.object_removed, document.objects_reset):
            signal.connect(self.update_edit_bar)
        self.update_edit_bar()

    # -- construction

    def _action(self, text, tooltip, command=None, icon_name=None):
        """Action of the toolbars: `text`, tooltip `tooltip`, Breeze icon in the theme colour; emits
        command(`command`) if it is given.

        Args:
            text: label.
            tooltip: tooltip, completed with the shortcut.
            command: name emitted by the `command` signal, or None.
            icon_name: name of the theme icon, or None.

        Returns:
            The new QAction.
        """
        action = QAction(text, self)
        action.setToolTip(with_shortcut(tooltip, command))           # le raccourci là où on le cherche
        if icon_name:
            action.setIcon(palette_icon(icon_name, self.palette()))
        if command in boolean_ops.BOOLEAN_OPERATIONS:              # Maj + clic : groupe modifiable
            action.triggered.connect(lambda _checked=False, name=command: self.command.emit(
                name + "_group" if QApplication.keyboardModifiers() & Qt.KeyboardModifier.ShiftModifier else name))
        elif command is not None:
            action.triggered.connect(lambda _checked=False, name=command: self.command.emit(name))
        return action

    def _image_actions(self):
        """Buttons for the selected image: crop, rotate, mirrors, reset, delete, compare algorithms, show the
        original (without settings nor dithering).

        Returns:
            The actions of the image bar, None marking a separator.
        """
        self.image_actions = {}
        actions = []
        for entry in IMAGE_ACTIONS:
            if entry is None:
                actions.append(None)
                continue
            command, key, icon = entry
            action = self._action(tr(key), tr("img.compare_algos_tip" if command == "image_compare" else key),
                                  command, icon)
            if command == "image_crop":
                action.setIcon(crop_icon(self.palette()))
            if command in ("image_mirror_h", "image_mirror_v"):
                action.setCheckable(True)                # coché : l'image est retournée (comme dans l'onglet)
            self.image_actions[command] = action
            actions.append(action)
        self.show_original_action = QAction(original_icon(self.palette()), tr("img.show_original"), self)
        self.show_original_action.setToolTip(tr("img.show_original_tip"))
        self.show_original_action.setCheckable(True)
        self.show_original_action.toggled.connect(self.canvas.show_original_images)
        return [*actions, self.show_original_action]

    def eventFilter(self, watched, event):
        """Refit the edit bar on resize, and forward to the canvas the keys the object list leaves to it.

        Args:
            watched: watched object.
            event: Qt event.

        Returns:
            True if the event was consumed.
        """
        if event.type() == QEvent.Type.Resize and watched is self.edit_toolbar:
            self._fit_edit_bar()
        # hasFocus : pendant qu'un nom se tape, les touches qui remontent du champ ne touchent pas au dessin.
        if event.type() == QEvent.Type.KeyPress and watched is self.objects_panel.tree and watched.hasFocus() \
                and list_forwards(event):
            entries = self.objects_panel.selected_entries()
            if any(group is not None for group, _obj in entries):      # des objets à l'intérieur d'un groupe
                if event.key() in PLAIN_COMMANDS:
                    self.objects_panel.delete_rows_requested.emit(entries)
                    return True
                if key_command(event) == "cut":                 # couperait tout le groupe, choisi sur le canevas
                    return True
            self.canvas.keyPressEvent(event)
            return True
        return super().eventFilter(watched, event)

    def enable_combine(self, _obj=None):
        """Boolean buttons enabled from two chosen objects (or a group, whose operation they change); "Divide" asks
        for two objects.

        Args:
            _obj: argument of the connected signal, not used.
        """
        objects = [item.obj for item in self.canvas.selected_items_vector()]
        one_group = len(objects) == 1 and isinstance(objects[0], GroupObject)
        for name in COMBINE_COMMANDS:
            self.edit_actions[name].setEnabled(len(objects) >= 2 or (one_group and name != "divide"))

    def show_image_toolbar(self, visible):
        """Image actions: shown when an image is selected alone (VectorPropertiesPanel).

        Args:
            visible: True when an image is selected alone.
        """
        self._image_shown = bool(visible)
        self.update_edit_bar()

    def update_edit_bar(self, *_args):
        """The edit bar follows the selection: nothing chosen, an image, a shape or a text, several objects. The
        import buttons only remain on an empty canvas.

        Args:
            _args: arguments of the connected signals, not used.
        """
        objects = [item.obj for item in self.canvas.selected_items_vector()]
        n, image = len(objects), getattr(self, "_image_shown", False)
        shapes = n > 0 and not image
        shown = {"edit": shapes, "rotate": shapes, "duplicate": n > 0, "delete": shapes,
                 "to_path": any(isinstance(obj, TextObject) for obj in objects)}
        for name, visible in shown.items():
            self.edit_actions[name].setVisible(visible)
        self.group_actions["arrange"].setVisible(not image)
        self.group_actions["paths"].setVisible(shapes)
        self.group_actions["combine"].setVisible(n >= 2 or (n == 1 and isinstance(objects[0], GroupObject)))
        self.more_action.setVisible(n > 0)
        for action in self._image_bar_actions:
            action.setVisible(image)
        for button in self.top_buttons.values():
            button.setVisible(not self.canvas.document.objects)
        self._fit_edit_bar()

    def _fit_edit_bar(self):
        """Names written in the edit bar as long as it fits; otherwise icons only, the name staying in a tooltip: on
        a small screen, no button goes under "»".
        """
        if self._fitting:
            return
        self._fitting = True
        try:
            self._name_edit_buttons(True)
            if self.edit_toolbar.sizeHint().width() > self.edit_toolbar.width():
                self._name_edit_buttons(False)
        finally:
            self._fitting = False

    def _name_edit_buttons(self, named):
        """Buttons of the edit bar with their written name (`named`) or as icon only; ICON_ONLY does not change."""
        style = Qt.ToolButtonStyle.ToolButtonTextBesideIcon if named else Qt.ToolButtonStyle.ToolButtonIconOnly
        icon_only = {self.edit_actions.get(name) or self.image_actions.get(name) for name in ICON_ONLY}
        for action in self.edit_toolbar.actions():
            button = self.edit_toolbar.widgetForAction(action)
            if isinstance(button, QToolButton) and action not in icon_only:
                button.setToolButtonStyle(style)

    def _fill_more_menu(self, menu):
        """"Plus" (more) menu: all actions of the selection (Path, Transform, Lock, Select…)."""
        menu.clear()
        selected = self.canvas.items.selected()
        if selected:
            add_selection_entries(menu, self.canvas, selected)
            add_select_entries(menu, self.canvas, selected)

    def _group_action(self, group):
        """Menu button of a group of tools (EDIT_GROUPS): icon, label in a tooltip, titled menu."""
        key, icon, _names = EDIT_GROUPS[group]
        action = self._action(tr(key), tr(f"{key}_tip"), icon_name=icon)
        action.setMenu(QMenu(tr(key), self))
        action.menu().setToolTipsVisible(True)
        self.group_actions[group] = action
        return action

    def _align_menu(self):
        """"⋯" button of alignment: align on the selection, the first chosen object or the bed; distribute with a
        typed gap.

        Returns:
            The "⋯" action with its alignment menu.
        """
        button = self._action("⋯", tr("ui.vector_align_more_tip"))
        menu = QMenu(self)
        group = QActionGroup(menu)
        for entry in ALIGN_MENU:
            if entry is None:
                menu.addSeparator()
                continue
            action = menu.addAction(tr(entry[1]))
            action.triggered.connect(lambda _checked=False, name=entry[0]: self.command.emit(name))
            if entry in ALIGN_REFERENCES:
                action.setCheckable(True)
                action.setChecked(entry is ALIGN_REFERENCES[0])
                group.addAction(action)
        button.setMenu(menu)
        return button

    @staticmethod
    def _actions(entries, make):
        """Actions of a toolbar: make(*entry) for each entry, None (separator) kept as is."""
        return [make(*entry) if entry else None for entry in entries]

    def _top_row(self):
        """Import (empty canvas), the edit bar, then "View" on the right: snapping, laser view, camera. Full screen
        is that of the main toolbar.

        Returns:
            The layout of the top row.
        """
        row = QHBoxLayout()
        row.setSpacing(4)
        # Même gros bouton que « Charger Image » ; un SVG / DXF déposé dessus est importé (dropEvent de la fenêtre).
        button = import_button(tr("ui.vector_import_drop"), palette_icon("document-import", self.palette()))
        button.setToolTip(tr("ui.vector_import_svg"))
        button.clicked.connect(lambda: self.command.emit("import"))
        row.addWidget(button)
        # À côté : une image bitmap à transformer d'abord en dessin (onglet « Vectorisation d'image »).
        vectorize = import_button(tr("ui.vector_vectorize"), palette_icon("path-simplify", self.palette()))
        vectorize.setToolTip(tr("ui.vector_vectorize_tip"))
        vectorize.clicked.connect(lambda: self.vectorize_requested.emit())
        row.addWidget(vectorize)
        self.top_buttons = {"import": button, "vectorize": vectorize}
        row.addWidget(self.edit_toolbar, 1)
        # Zoom −, + et Cadrer, toujours là : avec l'affichage, à droite, la barre d'édition changeant avec la sélection.
        self.zoom_toolbar = _toolbar(self._actions(ZOOM_ACTIONS, lambda name, key, icon: self._action(
            tr(key), tr(key), name, icon)))
        self.zoom_toolbar.setObjectName("edit_bar")              # même allure que la barre d'édition
        self.zoom_toolbar.setIconSize(QSize(20, 20))
        self.zoom_toolbar.addSeparator()
        self.zoom_toolbar.addAction(self.camera_refresh)          # le fond caméra à jour d'un clic, à côté du zoom
        row.addWidget(self.zoom_toolbar)
        # Vue laser : ordre et sens de découpe, kerf, ponts et problèmes de géométrie, par-dessus le dessin.
        # Interrupteur toujours visible, séparé du bouton « Affichage » pour ne pas le toucher.
        self.laser_view_check = QCheckBox(tr("ui.vector_laser_view"))
        self.laser_view_check.setToolTip(tr("ui.vector_laser_view_tip"))
        row.addSpacing(8)
        row.addWidget(self.laser_view_check)
        row.addSpacing(12)
        # Matériau : le profil matériau de Configurer, choisi ici aussi (même choix, voir show_materials).
        self.material_combo = QComboBox()
        self.material_combo.setToolTip(tr("vector.material_tip"))
        self.material_combo.setAccessibleName(tr("vector.material"))
        # Largeur de son texte : la place libre reste à la barre d'outils, qui sinon range des boutons dans « » ».
        self.material_combo.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
        self.material_combo.activated.connect(lambda index: self.material_chosen.emit(
            self.material_combo.itemData(index)))
        row.addWidget(QLabel(tr("vector.material")))
        row.addWidget(self.material_combo)
        row.addSpacing(8)
        # « Affichage » : un bouton à menu, le fond caméra et l'accroche en sous-menu.
        self.view_button = QToolButton()
        self.view_button.setText(tr("vector.view_menu"))
        self.view_button.setToolTip(tr("vector.view_menu_tip"))
        self.view_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        view_menu = QMenu(self.view_button)
        view_menu.addAction(self.camera_toggle)
        view_menu.addAction(self.camera_refresh)
        view_menu.addAction(self.camera_settings)
        view_menu.addSeparator()
        # Cibles de l'accroche du dessin, à cocher ; Ctrl maintenu les coupe toutes le temps d'un geste.
        snap_menu = view_menu.addMenu(tr("snap.menu"))
        snap_menu.setToolTip(tr("snap.menu_tip"))
        snap_menu.setToolTipsVisible(True)
        view_menu.setToolTipsVisible(True)
        self.snap_menu = snap_menu
        self.snap_actions = {}
        for kind in snap_targets.KINDS:
            action = snap_menu.addAction(tr(f"snap.{kind}"))
            action.setCheckable(True)
            action.setChecked(kind in self.canvas.snap.kinds)
            action.toggled.connect(lambda on, kind=kind: self.canvas.snap.set_kind(kind, on))
            self.snap_actions[kind] = action
        # Rayon d'accroche et forme de la grille magnétique : un choix parmi trois, chacun dans son sous-menu.
        self.snap_choices = {}
        for title, choices, apply in (
                ("snap.radius_menu", tuple(RADIUS_PX), lambda key: setattr(self.canvas.snap, "radius_px",
                                                                          RADIUS_PX[key])),
                ("snap.grid_menu", snap_targets.GRID_KINDS, self.canvas.set_grid_kind)):
            submenu = snap_menu.addMenu(tr(title))
            group = QActionGroup(submenu)
            for key in choices:
                action = submenu.addAction(tr(f"{title[:-5]}_{key}"))
                action.setCheckable(True)
                action.setChecked(key in ("medium", "square"))
                action.triggered.connect(lambda _checked=False, key=key, apply=apply: apply(key))
                group.addAction(action)
                self.snap_choices[key] = action
        # Accroche à la grille et son pas, dans le même menu que les autres accroches (elles étaient séparées par
        # « Vue laser ») ; une case dans le menu le laisse ouvert pour régler le pas.
        self.snap_check = QCheckBox(tr("ui.vector_snap_enable"))
        self.snap_check.toggled.connect(self.canvas.set_snap_enabled)
        self.snap_step_spin = double_spin(0.1, 100.0, 5.0, suffix=" mm")
        self.snap_step_spin.valueChanged.connect(self.canvas.set_snap_step)
        grid_row = QWidget()
        grid_row.setObjectName("snap_grid_row")
        grid_row.setStyleSheet("#snap_grid_row { background: transparent; }")       # le fond du menu
        grid_layout = QHBoxLayout(grid_row)
        grid_layout.setContentsMargins(8, 2, 8, 2)
        grid_layout.addWidget(self.snap_check)
        grid_layout.addWidget(self.snap_step_spin)
        snap_menu.addSeparator()
        grid_action = QWidgetAction(snap_menu)
        grid_action.setDefaultWidget(grid_row)
        snap_menu.addAction(grid_action)
        self.view_button.setMenu(view_menu)
        row.addWidget(self.view_button)
        return row

    def show_materials(self, names, current):
        """Material profiles `names`, `current` chosen (without emitting material_chosen).

        Args:
            names: names of the material profiles.
            current: name of the chosen one.
        """
        combo = self.material_combo
        blocked = combo.blockSignals(True)
        combo.clear()
        for name in names:
            combo.addItem(material_label(name), name)
        combo.setCurrentIndex(combo.findData(current))
        combo.blockSignals(blocked)

    def _toolbars(self):
        # Édition de la sélection : nom écrit sans raccourci (l'infobulle le donne).
        edit_actions = self._actions(EDIT_ACTIONS, lambda name, key, icon: self._action(
            tr(key).split(" (")[0], tr(key), name, icon))
        # Liste faite depuis les plugins : un outil ajouté ou retiré y est aussitôt.
        edit_actions[0].setToolTip("\n• ".join([tr("ui.vector_generators_tip"),
                                               *(_without_emoji(tr(tool.title)) for tool in tool_plugins())]))
        # Nom court dans la barre (« Modifier la sélection » en infobulle) : avec le zoom et la vue laser, la barre
        # tient à 1366 px pour deux objets choisis.
        edit_actions[EDIT_ACTIONS.index(("edit", "ui.vector_edit_selection", "document-edit"))].setText(
            tr("vector.edit_short"))
        self.edit_actions = {entry[0]: action for entry, action in zip(EDIT_ACTIONS, edit_actions) if entry}
        for name in COMBINE_COMMANDS:
            self.edit_actions[name].setIcon(operation_icon(self.palette(), name))
            self.edit_actions[name].setToolTip(with_shortcut(tr(f"objects.op.{name}_tip") + tr("vector.fuse_tip")
                                                             if name != "divide" else tr("vector.divide_tip"), name))
        # Créer et dessiner : le texte ajoute un objet ; les outils de la souris (formes comprises) sont cochables,
        # un seul à la fois (show_draw_tool).
        self._create_actions = [self._action(tr(key), tr(key + "_tip") if name == "sketch_toggle"
                                             else tr(key).lstrip("+ "), name, icon)
                                for name, key, icon in CREATE_ACTIONS]
        # Croquis : interrupteur, enfoncé tant qu'un croquis est ouvert (show_sketch_mode suit le canevas : double-clic,
        # Échap, « Rendre paramétrique »…). Après un clic, il reprend l'état réel (croquis refusé : pas de calque).
        self.sketch_button = self._create_actions[[entry[0] for entry in CREATE_ACTIONS].index("sketch_toggle")]
        self.sketch_button.setCheckable(True)
        self._sketch_on = False
        self.sketch_button.triggered.connect(lambda _checked=False: self.show_sketch_mode(self._sketch_on))
        # Fond caméra : interrupteur (capture et affiche l'image de la caméra sous la grille, pour placer le
        # travail sur la vraie matière) et bouton pour la recapturer, sans passer par la fenêtre Caméra ; dans le
        # menu « Affichage ».
        self.camera_toggle = QAction(tr("ui.vector_camera_toggle"), self)
        self.camera_toggle.setToolTip(tr("ui.vector_camera_toggle_tip"))
        self.camera_toggle.setIcon(palette_icon("camera-photo", self.palette(),
                                                self.style().standardIcon(QStyle.StandardPixmap.SP_ComputerIcon)))
        self.camera_toggle.setCheckable(True)
        self.camera_toggle.toggled.connect(self.camera_background_toggled.emit)
        self.camera_refresh = self._action(tr("ui.vector_camera_refresh"), tr("ui.vector_camera_refresh_tip"),
                                           icon_name="view-refresh")
        self.camera_refresh.triggered.connect(lambda _checked=False: self.camera_refresh_requested.emit())
        # F4 : recapturer la caméra sans passer par le menu Affichage.
        self.camera_refresh.setShortcut(QKeySequence(CAMERA_REFRESH_KEY))
        self.camera_refresh.setShortcutContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self.camera_refresh.setToolTip(f"{tr('ui.vector_camera_refresh_tip')} ({CAMERA_REFRESH_KEY})")
        self.addAction(self.camera_refresh)
        # Épaisseur de l'objet et décalage X / Y du fond caméra : un réglage à part (l'actualisation ne demande rien).
        self.camera_settings = self._action(tr("ui.vector_camera_settings"), tr("ui.vector_camera_settings_tip"),
                                            icon_name="preferences-system")
        self.camera_settings.triggered.connect(lambda _checked=False: self.camera_settings_requested.emit())
        self.draw_buttons = {}
        self.draw_modes = {}                # bouton à plusieurs modes : le mode qu'il reprend
        for tool, key, icon in DRAW_TOOLS:
            action = self._action(tr(key), f"{with_shortcut(tr(key), tool or 'select')} — {tr(key + '_tip')}",
                                  icon_name=icon)
            action.setCheckable(True)
            action.triggered.connect(lambda _checked=False, t=tool: self.draw_tool_requested.emit(
                self.draw_modes.get(t, t)))
            self.draw_buttons[tool] = action
            if tool in TOOL_VARIANTS:
                # Modes du bouton (rectangle 3 points, fente…) : clic maintenu, ou sa lettre tapée à nouveau.
                self.draw_modes[tool] = tool
                menu = QMenu(self)
                for mode in TOOL_VARIANTS[tool]:
                    menu.addAction(tr(f"ui.vector_mode_{mode}")).triggered.connect(
                        lambda _checked=False, m=mode: self.draw_tool_requested.emit(m))
                action.setMenu(menu)
                action.setToolTip(f"{action.toolTip()} {tr('ui.vector_modes_tip')}")
        self.draw_buttons["trim"].setIcon(modify_icon(self.palette()))
        self.draw_buttons["scissors"].setIcon(scissors_icon(self.palette()))
        self.draw_buttons[None].setChecked(True)
        # Alignement / répartition : le bouton ne garde que le pictogramme du libellé (« ⊢ ») ; l'infobulle
        # dit l'action (« Aligner à gauche »).
        align_actions = self._actions(ALIGN_ACTIONS, lambda name, key: self._action(
            tr(key).split(" ", 1)[0], tr(f"{key}_tip"), name))
        # Édition : barre horizontale en haut du canevas, noms écrits ; « Plus » donne toutes les actions de la
        # sélection (celles qui ont quitté le clic droit), puis les actions de l'image choisie seule.
        self.group_actions = {}
        self.more_action = self._action(tr("vector.more_actions"), tr("vector.more_actions_tip"))
        more_menu = QMenu(tr("vector.more_actions"), self)
        more_menu.aboutToShow.connect(lambda: self._fill_more_menu(more_menu))
        self.more_action.setMenu(more_menu)
        separator = QAction(self)
        separator.setSeparator(True)
        self._image_bar_actions = [separator, *filter(None, self._image_actions())]
        self.edit_toolbar = _toolbar(_grouped(EDIT_ACTIONS, edit_actions, self._group_action)
                                     + [self.more_action] + self._image_bar_actions)
        self.edit_toolbar.setObjectName("edit_bar")
        self.edit_toolbar.setIconSize(QSize(20, 20))
        self.edit_toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.edit_toolbar.installEventFilter(self)          # sa largeur change : noms écrits ou icônes seules
        for name in ICON_ONLY:
            action = self.edit_actions.get(name) or self.image_actions.get(name)
            self.edit_toolbar.widgetForAction(action).setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        combine = self.group_actions["combine"]
        combine.setIcon(operation_icon(self.palette(), "union"))
        combine.menu().setToolTipsVisible(True)
        # Survol d'une opération : aperçu du résultat sur le canevas, jusqu'à la fermeture du menu.
        combine.menu().hovered.connect(lambda action: self.operation_hovered.emit(next(
            (name for name in COMBINE_COMMANDS if self.edit_actions[name] is action and action.isEnabled()), "")))
        combine.menu().aboutToHide.connect(lambda: self.operation_hovered.emit(""))
        for group in [*self.group_actions.values(), self.more_action]:   # un clic ouvre le menu
            self.edit_toolbar.widgetForAction(group).setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        more = self._align_menu()
        self.align_toolbar = _toolbar(align_actions + [None, more])
        self.align_toolbar.widgetForAction(more).setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.align_toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        # Pictogrammes plus grands que le texte courant, pour rester lisibles.
        self.align_toolbar.setStyleSheet("QToolButton { font-size: 16px; padding: 2px 2px; }")
        self.align_toolbar.setToolTip(tr("ui.vector_align_box"))

    def _properties_box(self):
        """Properties of the selection, under the object list: description, position, rotation, layer; size (with
        "keep the ratio") and anchor (shapes only). Hidden without selection; filled by VectorPropertiesPanel.

        Returns:
            The QGroupBox of the properties of the selection.
        """
        box = QGroupBox(tr("ui.selection_props_box"))
        form = QVBoxLayout(box)
        form.setContentsMargins(8, 6, 8, 6)
        form.setSpacing(4)

        label = QLabel(tr("ui.no_selection_label"))
        label.setWordWrap(True)
        label.setStyleSheet("color: palette(placeholder-text); font-size: 12px;")
        form.addWidget(label)

        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(4)
        x, y, rotation = (self._spin(-1000.0, 1000.0, 2, 110), self._spin(-1000.0, 1000.0, 2, 110),
                          self._spin(-360.0, 360.0, 1, 110))
        layer = QComboBox()
        layer.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)   # « Gravure [Gravure Remplie] » entier
        for row, (key, widget) in enumerate((("ui.vector_x_mm", x), ("ui.vector_y_mm", y),
                                              ("ui.vector_rotation_deg", rotation), ("ui.vector_layer", layer))):
            grid.addWidget(QLabel(tr(key)), row, 0)
            # Champs alignés : leur largeur maximale (110 px) ne plafonne plus la colonne, la liste des calques
            # y prend la largeur de son texte.
            if widget is layer:
                grid.addWidget(widget, row, 1)
            else:
                grid.addWidget(widget, row, 1, Qt.AlignmentFlag.AlignLeft)
        grid.setColumnStretch(1, 1)
        form.addLayout(grid)

        # Texte seul : ses réglages, comme dans sa boîte (sauf la disposition : arc, tracé).
        text_row = QWidget()
        text_grid = QGridLayout(text_row)
        text_grid.setContentsMargins(0, 0, 0, 0)
        text_grid.setHorizontalSpacing(6)
        text_grid.setVerticalSpacing(4)
        text_edit = QLineEdit()
        font = FontComboBox()
        bold, italic = QCheckBox(tr("vector.dlg.bold")), QCheckBox(tr("vector.dlg.italic"))
        style = QHBoxLayout()
        style.setContentsMargins(0, 0, 0, 0)
        style.addWidget(bold)
        style.addWidget(italic)
        style.addStretch(1)
        font_size, spacing = self._spin(1.0, 500.0, 2, 110, " mm"), self._spin(-5.0, 500.0, 2, 110, " mm")
        stretch = self._spin(10.0, 1000.0, 1, 110, " %")
        for row, (key, widget) in enumerate((("vector.dlg.text_label", text_edit), ("vector.dlg.font", font),
                                              ("vector.dlg.style", style), ("vector.dlg.size_height", font_size),
                                              ("vector.dlg.letter_spacing", spacing),
                                              ("ui.vector_text_stretch", stretch))):
            text_grid.addWidget(QLabel(tr(key)), row, 0)
            if isinstance(widget, QHBoxLayout):
                text_grid.addLayout(widget, row, 1)
            elif widget in (font_size, spacing, stretch):
                text_grid.addWidget(widget, row, 1, Qt.AlignmentFlag.AlignLeft)
            else:
                text_grid.addWidget(widget, row, 1)
        text_grid.setColumnStretch(1, 1)
        text_row.setVisible(False)
        form.addWidget(text_row)

        # Image seule : ses réglages photo, de tramage et de résolution (sa taille et son calque sont ceux de
        # l'objet, au-dessus et en dessous).
        image_row = ImageSettingsPanel()
        image_row.layout().setContentsMargins(0, 0, 0, 0)
        image_row.setVisible(False)
        form.addWidget(image_row)

        # Taille de la sélection, avec le bouton « conserver le ratio » à droite des deux champs ; ancrage pour une
        # forme seule (les autres objets gardent le coin bas-gauche de leur encombrement).
        size_row = QWidget()
        size = QGridLayout(size_row)
        size.setContentsMargins(0, 0, 0, 0)
        size.setHorizontalSpacing(6)
        size.setVerticalSpacing(4)
        width, height = self._spin(0.05, 5000.0, 2, 110, " mm"), self._spin(0.05, 5000.0, 2, 110, " mm")
        size.addWidget(QLabel(tr("ui.vector_width_mm")), 0, 0)
        size.addWidget(width, 0, 1)
        size.addWidget(QLabel(tr("ui.vector_height_mm")), 1, 0)
        size.addWidget(height, 1, 1)
        ratio_lock = QToolButton()
        ratio_lock.setCheckable(True)
        # Chaîne fermée : ratio conservé ; chaîne ouverte barrée : libre. L'état se voit quel que soit le thème
        # (un bouton enfoncé ne se distingue pas toujours d'un bouton relâché).
        ratio_icon = QIcon()
        for name, state in (("edit-link", QIcon.State.On), ("remove-link", QIcon.State.Off)):
            ratio_icon.addPixmap(palette_icon(name, self.palette()).pixmap(QSize(22, 22)), QIcon.Mode.Normal, state)
        ratio_lock.setIcon(ratio_icon)
        ratio_lock.setToolTip(tr("ui.vector_keep_ratio_tip"))
        ratio_lock.setAccessibleName(tr("ui.vector_keep_ratio"))
        size.addWidget(ratio_lock, 0, 2, 2, 1)
        anchor_row = QWidget()
        anchor_grid = QGridLayout(anchor_row)
        anchor_grid.setContentsMargins(0, 0, 0, 0)
        anchor_grid.setHorizontalSpacing(6)
        anchor_grid.setVerticalSpacing(4)
        anchor_lock = QCheckBox(tr("ui.vector_anchor_lock"))
        anchor_lock.setChecked(True)
        anchor_lock.setToolTip(tr("ui.vector_anchor_lock_tip"))
        anchor_grid.addWidget(anchor_lock, 0, 0, 1, 2)
        anchor_grid.addWidget(QLabel(tr("ui.vector_anchor")), 1, 0)
        anchor = QComboBox()
        for anchor_id, key in (("origin", "ui.vector_anchor_origin"), ("bl", "ui.vector_anchor_bl"),
                               ("br", "ui.vector_anchor_br"), ("tl", "ui.vector_anchor_tl"),
                               ("tr", "ui.vector_anchor_tr")):
            anchor.addItem(tr(key), anchor_id)
        anchor.setCurrentIndex(0)
        anchor.setToolTip(tr("ui.vector_anchor_tip"))
        anchor_grid.addWidget(anchor, 1, 1)
        anchor_grid.setColumnStretch(1, 1)
        size.addWidget(anchor_row, 2, 0, 1, 3)
        size.setColumnStretch(3, 1)
        size_row.setVisible(False)
        form.addWidget(size_row)
        # Polygone ou étoile seuls : côtés ou branches, rayon intérieur de l'étoile ; rectangle, polygone, étoile :
        # rayon des coins.
        sides_row = QWidget()
        sides_layout = QGridLayout(sides_row)
        sides_layout.setContentsMargins(0, 0, 0, 0)
        sides_label = QLabel(tr("vector.dlg.sides"))
        sides_layout.addWidget(sides_label, 0, 0)
        sides = int_spin(3, 24, 6)
        sides_layout.addWidget(sides, 0, 1)
        inner_label = QLabel(tr("vector.star_inner"))
        sides_layout.addWidget(inner_label, 1, 0)
        inner_ratio = int_spin(5, 95, 50)
        inner_ratio.setSuffix(" %")
        sides_layout.addWidget(inner_ratio, 1, 1)
        corner_label = QLabel(tr("vector.corner_radius"))
        sides_layout.addWidget(corner_label, 2, 0)
        corner_radius = double_spin(0.0, 500.0, 0.0, suffix=" mm")
        sides_layout.addWidget(corner_radius, 2, 1)
        sides_layout.setColumnStretch(2, 1)
        sides_row.setVisible(False)
        form.addWidget(sides_row)
        self.align_toolbar.setVisible(False)
        form.addWidget(self.align_toolbar)

        box.setEnabled(False)
        box.setVisible(False)
        self.properties_widgets = PropertiesWidgets(
            label=label, box=box, x=x, y=y, rotation=rotation, layer=layer, text_row=text_row, text=text_edit,
            font=font, bold=bold, italic=italic, font_size=font_size, letter_spacing=spacing, stretch=stretch,
            image_row=image_row, size_row=size_row,
            width=width, height=height, ratio_lock=ratio_lock, anchor_row=anchor_row, anchor_lock=anchor_lock,
            anchor=anchor, sides_row=sides_row, sides=sides, sides_label=sides_label, inner_ratio=inner_ratio,
            inner_label=inner_label, corner_radius=corner_radius, corner_label=corner_label,
            align_row=self.align_toolbar)
        return box

    @staticmethod
    def _spin(low, high, decimals, max_width, suffix=""):
        spin = QDoubleSpinBox()
        spin.setRange(low, high)
        spin.setDecimals(decimals)
        if suffix:
            spin.setSuffix(suffix)
        spin.setMaximumWidth(max_width)
        return spin

    # -- état

    def show_camera_background(self, shown):
        """Tick or untick the "Camera background" switch, without emitting a request.

        Args:
            shown: state of the "Camera background" switch.
        """
        blocked = self.camera_toggle.blockSignals(True)
        self.camera_toggle.setChecked(shown)
        self.camera_toggle.blockSignals(blocked)

    def set_camera_correction(self, summary):
        """Current camera background settings ("5 mm · X +2.25 · Y +1.7") in the View menu and the tooltips: what is
        applied shows without opening the window again.

        Args:
            summary: text of the current camera background settings.
        """
        self.camera_settings.setText(f"{tr('ui.vector_camera_settings')}  ({summary})")
        for action, key in ((self.camera_refresh, "ui.vector_camera_refresh_tip"),
                            (self.camera_toggle, "ui.vector_camera_toggle_tip")):
            tip = tr(key) + (f" ({CAMERA_REFRESH_KEY})" if action is self.camera_refresh else "")
            action.setToolTip(f"{tip}\n{summary}")

    def show_nodes_toolbar(self, active):
        """Node bar visible during node editing (canvas.nodes_mode_changed).

        Args:
            active: True during node editing.
        """
        self.nodes_toolbar.setVisible(active)
        if active:
            self.nodes_toolbar.place()

    def show_hint(self, text):
        """Hint of the active tool (VectorCanvasView.hint_changed): in the status bar, or under the canvas.

        Args:
            text: translated hint.
        """
        self.hint_label.setText(text)
        self._publish_hint()

    def _publish_hint(self):
        """Small screen (compact density): in the main window, the hint goes into its status bar (hint_shown), on
        one line. Otherwise, and in full screen (separate window, without status bar), it stays under the canvas.
        """
        in_status_bar = isinstance(self.window(), QMainWindow) and compact_density()
        self.hint_label.setVisible(not in_status_bar)
        self.hint_shown.emit(self.hint_label.text() if in_status_bar and self.isVisible() else "")

    def showEvent(self, event):
        """Publish the hint again when the tab is shown.

        Args:
            event: Qt show event.
        """
        super().showEvent(event)
        self._publish_hint()

    def hideEvent(self, event):
        """Withdraw the hint from the status bar when the tab is hidden.

        Args:
            event: Qt hide event.
        """
        super().hideEvent(event)
        self.hint_shown.emit("")

    def show_sketch_mode(self, on):
        """Press the Sketch button if a sketch is open, without emitting a request.

        Args:
            on: True if a sketch is open.
        """
        self._sketch_on = bool(on)
        blocked = self.sketch_button.blockSignals(True)
        self.sketch_button.setChecked(self._sketch_on)
        self.sketch_button.blockSignals(blocked)

    def show_draw_tool(self, tool):
        """Tick the button of the mouse tool `tool` (None: selection; a mode ticks its button, which will take it
        again), without emitting a request.

        Args:
            tool: name of the mouse tool, None for selection.
        """
        family = next((name for name, modes in TOOL_VARIANTS.items() if tool in modes), tool)
        if family in self.draw_modes:
            self.draw_modes[family] = tool
        for key, action in self.draw_buttons.items():
            blocked = action.blockSignals(True)
            action.setChecked(key == family)
            action.blockSignals(blocked)
