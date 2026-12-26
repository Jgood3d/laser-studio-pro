"""Éditeur vectoriel complet : canevas (vue du document), onglet (VectorEditorTab), logique
(VectorEditorController, GeneratorsController, LayoutController), bibliothèque de modèles et panneau des
propriétés, reliés. Les contrôleurs ouvrent leurs fenêtres par un seul EditorForms.

    editor = build_vector_editor(document, layers, machine, dialogs, parent, image_frame=..., status=...)
    window.main_tabs_view.addTab(editor.tab, ...)
"""
from dataclasses import dataclass

from PyQt6.QtCore import QTimer

from laser_studio.controllers.generators import GeneratorsController
from laser_studio.controllers.laser_view import LaserViewController
from laser_studio.controllers.layout import LayoutController
from laser_studio.controllers.vector_editor import VectorEditorController
from laser_studio.models.image_materials import ImageMaterials
from laser_studio.ui.vector_editor.image.settings_actions import connect_settings_actions
from laser_studio.ui.vector_editor.image.resolution_box import RESOLUTION_LMM
from laser_studio.ui.utils import busy_cursor
from laser_studio.ui.vector_editor.canvas import VectorCanvasView
from laser_studio.ui.vector_editor.forms import EditorForms
from laser_studio.ui.vector_editor.properties_panel import VectorPropertiesPanel
from laser_studio.ui.vector_editor.tab import VectorEditorTab


# Délai avant le préchargement des outils (ms) : la fenêtre a fini de s'afficher.
PRELOAD_DELAY_MS = 3000


@dataclass
class VectorEditor:
    """Objets de l'éditeur vectoriel construits par build_vector_editor."""
    tab: VectorEditorTab
    canvas: VectorCanvasView
    controller: VectorEditorController
    generators: GeneratorsController
    layout: LayoutController
    properties: VectorPropertiesPanel


def _connect_objects_panel(panel, document, canvas, layers, controller):
    """Liste des objets à droite du canevas : suit le document et la sélection du canevas ; ses boutons
    passent par le contrôleur de l'éditeur. La liste est remplie une fois par tour de boucle d'événements
    (un groupement retire et ajoute plusieurs objets d'un coup)."""
    timer = QTimer(panel)
    timer.setSingleShot(True)
    timer.setInterval(0)

    def selection():
        return [item.obj for item in canvas.selected_items_vector()]

    def refresh():
        rows = [obj for _group, obj in panel.selected_entries()]
        panel.show_objects(document.objects, layers.get)
        panel.show_selection(selection())
        panel.keep_inner_rows(rows)

    def follow_selection(_obj):
        # Un objet d'un groupe choisi dans la liste choisit le groupe sur le canevas : sa ligne reste choisie.
        if {id(obj) for obj in selection()} != {id(obj) for obj in panel.selected_objects()}:
            panel.show_selection(selection())

    timer.timeout.connect(refresh)

    def schedule(*_args):
        timer.start()

    for signal in (document.object_added, document.object_removed, document.objects_changed,
                   document.objects_reset, document.order_changed, layers.changed):
        signal.connect(schedule)
    canvas.selection_changed.connect(follow_selection)
    panel.selection_requested.connect(canvas.select_objects)
    object_list = controller.object_list
    panel.move_requested.connect(object_list.move)
    panel.group_requested.connect(controller.grouping.group_selection)
    panel.ungroup_requested.connect(controller.grouping.ungroup_selection)
    panel.rename_requested.connect(object_list.rename)
    panel.visibility_requested.connect(object_list.set_visible)
    panel.ignore_requested.connect(object_list.toggle_ignored)
    panel.lock_requested.connect(object_list.toggle_locked)
    panel.delete_requested.connect(object_list.delete)
    panel.delete_rows_requested.connect(object_list.delete_rows)
    refresh()


def _connect_image_panel(tab, properties, controller, machine, dialogs, parent, configure_focal, library):
    """Réglages et barre d'une image du canevas : le panneau ImageSettingsPanel (matières, filtre,
    résolution, « telle quelle ») sur l'image sélectionnée, et la barre de l'image qui la suit."""
    panel = tab.properties_widgets.image_row
    images = controller.images
    connect_settings_actions(panel, properties.image_settings, library, dialogs, parent)
    # Algorithme choisi dans la liste par l'utilisateur : mémorisé pour les images suivantes.
    algo = panel.algorithm_combo
    algo.activated.connect(lambda index: images.choose_algorithm(algo.itemData(index)))
    panel.undo_requested.connect(controller.document.undo)
    panel.redo_requested.connect(controller.document.redo)
    if configure_focal is not None:
        panel.configure_focal_requested.connect(configure_focal)
    panel.resolution_box.set_focal(machine.focal)
    machine.changed.connect(lambda fields: panel.resolution_box.set_focal(machine.focal)
                            if "focal" in fields else None)

    def as_is_clicked(checked):
        """« Image déjà tramée » : un pixel de l'image = une ligne de gravure."""
        lines_mm = images.pixel_resolution() if checked else None
        if lines_mm:
            panel.resolution_box.mode_combo.setCurrentIndex(RESOLUTION_LMM)
            panel.resolution_box.set_lines_per_mm(lines_mm)

    panel.as_is_check.clicked.connect(as_is_clicked)

    def image_selected(image):
        tab.show_image_toolbar(image is not None)
        if image is None:
            return
        panel.set_user_materials(library.user_names())     # une matière enregistrée ailleurs apparaît
        for axis in ("h", "v"):
            action = tab.image_actions[f"image_mirror_{axis}"]
            blocked = action.blockSignals(True)
            action.setChecked(bool(getattr(image, f"mirror_{axis}")))
            action.blockSignals(blocked)

    properties.image_selected.connect(image_selected)


def build_vector_editor(document, layers, machine, dialogs, parent, *, image_frame, status, show_tab,
                        overscan_margin=lambda width_mm: 0.0, job_offset=None,
                        set_job_offset=None, grbl=None, configure_focal=None, materials=None):
    """Éditeur de `document` (VectorDocument) sur les calques de `layers` ; plateau de `machine`.
    `image_frame()` : cadre de l'image du canevas (puzzle) ; `status(texte)` : barre
    d'état ; `show_tab(onglet)` : affiche l'onglet (après un import, un générateur) ;
    `overscan_margin(largeur_mm)` : marge de surbalayage devant un dessin importé ;
    `job_offset()` / `set_job_offset(x, y)` : lisent et changent « Position du job » (décalage X / Y en mm), que la
    fenêtre du porte-clés propose de régler. `grbl` : GrblConfig (travail pièce par pièce, réglé par la
    duplication en série). `configure_focal()` : bouton de la focale des réglages d'une image ; `materials` :
    ImageMaterials (matières des images)."""
    canvas = VectorCanvasView(layers, document=document)
    forms = EditorForms(parent)
    controller = VectorEditorController(document, canvas, layers, machine, dialogs, parent, forms=forms,
                                        overscan_margin=overscan_margin)
    layout = LayoutController(controller, forms, busy=busy_cursor, grbl=grbl)
    generators = GeneratorsController(controller, layout, forms, image_frame=image_frame, busy=busy_cursor,
                                      job_offset=job_offset,
                                      set_job_offset=set_job_offset)
    # Peu après le démarrage (la fenêtre affichée) : vignettes de la bibliothèque calculées d'avance.
    QTimer.singleShot(PRELOAD_DELAY_MS, generators.preload)
    tab = VectorEditorTab(canvas)
    laser_view = LaserViewController(controller, grbl, parent=controller)      # vit avec l'éditeur
    tab.laser_view_check.toggled.connect(laser_view.set_enabled)
    for signal in (document.object_added, document.object_removed, document.objects_changed,
                   document.objects_reset, document.order_changed, layers.changed, machine.changed):
        signal.connect(laser_view.schedule)
    commands = {**controller.commands(), **generators.commands(), **layout.commands()}
    tab.command.connect(lambda name: commands[name]())
    # Clavier et clic droit du canevas : mêmes commandes que les boutons de l'onglet.
    canvas.command_requested.connect(lambda name: commands[name]())
    canvas.nudge_requested.connect(controller.nudge_selection)
    canvas.layer_requested.connect(controller.assign_layer)
    canvas.combine_requested.connect(controller.grouping.group_selection)
    canvas.shape_requested.connect(controller.add_basic_shape)
    canvas.text_resync_requested.connect(controller.text_follow.resync)
    canvas.objects_moved.connect(controller.text_follow.resync_linked)
    tab.draw_tool_requested.connect(controller.choose_draw_tool)
    tab.operation_hovered.connect(controller.grouping.preview_operation)
    controller.draw_tool_changed.connect(tab.show_draw_tool)
    canvas.draw_tool_changed.connect(tab.show_draw_tool)        # Échap ou Entrée : retour à la flèche
    canvas.tool_requested.connect(controller.choose_draw_tool)  # lettre d'un outil (R, C, E…)
    canvas.hint_changed.connect(tab.show_hint)
    tab.show_hint(canvas.current_hint())
    controller.show_editor.connect(lambda: show_tab(tab))
    controller.status.connect(status)
    # Panneau des propriétés : rempli d'après la sélection, saisies transmises au contrôleur.
    properties = VectorPropertiesPanel(tab.properties_widgets, layers, canvas, controller, parent=parent)
    _connect_objects_panel(tab.objects_panel, document, canvas, layers, controller)
    _connect_image_panel(tab, properties, controller, machine, dialogs, parent, configure_focal,
                         materials if materials is not None else ImageMaterials())
    canvas.edit_requested.connect(controller.edit_object)
    canvas.group_nodes_requested.connect(controller.grouping.edit_nodes_at)
    document.objects_reset.connect(controller.grouping.finish_direct_edit)     # après le canevas, qui reprend les nœuds
    canvas.guide_requested.connect(controller.transforms.edit_guide)
    canvas.sketch_dimension_requested.connect(controller.sketches.edit_dimension)
    canvas.sketch_state_changed.connect(controller.sketches.on_state)
    canvas.sketch_mode_changed.connect(tab.show_sketch_mode)      # bouton Croquis enfoncé pendant un croquis
    canvas.nodes_mode_changed.connect(controller.on_nodes_mode_changed)
    canvas.nodes_mode_changed.connect(tab.show_nodes_toolbar)
    canvas.selection_changed.connect(controller.on_selection_for_nodes)
    canvas.insert_text_requested.connect(controller.insert_text)
    canvas.text_typed.connect(controller.add_typed_text)
    canvas.serial_duplicate_requested.connect(layout.open_serial_duplicate)
    canvas.jig_requested.connect(generators.open_jig_generator)
    canvas.medal_text_requested.connect(controller.text_follow.medal)
    # Couleurs des objets suivant celles des calques ; zone de travail à la taille du plateau.
    layers.changed.connect(canvas.items.refresh)
    machine.changed.connect(lambda fields: canvas.set_work_area(machine.bed_w, machine.bed_h)
                            if {"bed_w", "bed_h"} & set(fields) else None)
    canvas.set_work_area(machine.bed_w, machine.bed_h)
    return VectorEditor(tab, canvas, controller, generators, layout, properties)
