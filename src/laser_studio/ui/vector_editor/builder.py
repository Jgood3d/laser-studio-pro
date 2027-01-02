"""Complete vector editor: canvas (view of the document), tab (VectorEditorTab), logic (VectorEditorController,
GeneratorsController, LayoutController), model library and properties panel, connected together. The controllers
open their windows through a single EditorForms.

    editor = build_vector_editor(document, layers, machine, dialogs, parent, image_frame=..., status=...)
    window.main_tabs_view.addTab(editor.tab, ...)
"""
from dataclasses import dataclass

from PyQt6.QtCore import QTimer

from laser_studio.controllers.generators import GeneratorsController
from laser_studio.controllers.laser_view import LaserViewController
from laser_studio.controllers.layout import LayoutController
from laser_studio.controllers.order_guard import OrderGuard
from laser_studio.controllers.plates import PlateQueueController, PlatesController
from laser_studio.controllers.vector_editor import VectorEditorController
from laser_studio.models.image_materials import ImageMaterials
from laser_studio.ui.binding import bind
from laser_studio.ui.vector_editor.image.settings_actions import connect_settings_actions
from laser_studio.ui.vector_editor.image.resolution_box import RESOLUTION_LMM
from laser_studio.ui.utils import busy_cursor
from laser_studio.ui.vector_editor.canvas import VectorCanvasView
from laser_studio.ui.vector_editor.forms import EditorForms
from laser_studio.ui.vector_editor.properties_panel import VectorPropertiesPanel
from laser_studio.ui.vector_editor.tab import VectorEditorTab


# Delay before preloading the tools (ms): the window has finished showing.
PRELOAD_DELAY_MS = 3000


@dataclass
class VectorEditor:
    """Objects of the vector editor built by build_vector_editor."""
    tab: VectorEditorTab
    canvas: VectorCanvasView
    controller: VectorEditorController
    generators: GeneratorsController
    layout: LayoutController
    properties: VectorPropertiesPanel


def _connect_objects_panel(panel, document, canvas, layers, controller):
    """Object list to the right of the canvas: follows the document and the selection of the canvas; its buttons go
    through the controller of the editor. The list is filled once per turn of the event loop (a grouping removes
    and adds several objects at once).

    Args:
        panel: object list widget.
        document: VectorDocument it follows.
        canvas: canvas whose selection it mirrors.
        layers: LayersModel, for the layer of each object.
        controller: VectorEditorController that applies the buttons of the list.
    """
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
        # An object of a group chosen in the list chooses the group on the canvas: its row stays chosen.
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
    """Settings and bar of a canvas image: the ImageSettingsPanel (materials, filter, resolution, "as is") on the
    selected image, and the image bar which follows it.

    Args:
        tab: editor tab, holding the image settings panel and the image bar.
        properties: controller of the properties panel.
        controller: VectorEditorController.
        machine: MachineConfig, for the focal spot.
        dialogs: UserDialogs used to ask the user.
        parent: parent widget of the dialogs.
        configure_focal: callback of the focal button, None without it.
        library: ImageMaterials of the images.
    """
    panel = tab.properties_widgets.image_row
    images = controller.images
    connect_settings_actions(panel, properties.image_settings, library, dialogs, parent)
    # Algorithm chosen in the list by the user: stored for the next images.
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
        """"Image déjà tramée" (already dithered image): one pixel of the image = one engraving line.

        Args:
            checked: True when the "as is" box has just been ticked.
        """
        lines_mm = images.pixel_resolution() if checked else None
        if lines_mm:
            panel.resolution_box.mode_combo.setCurrentIndex(RESOLUTION_LMM)
            panel.resolution_box.set_lines_per_mm(lines_mm)

    panel.as_is_check.clicked.connect(as_is_clicked)

    def image_selected(image):
        tab.show_image_toolbar(image is not None)
        if image is None:
            return
        panel.set_user_materials(library.user_names())     # a material saved elsewhere appears
        for axis in ("h", "v"):
            action = tab.image_actions[f"image_mirror_{axis}"]
            blocked = action.blockSignals(True)
            action.setChecked(bool(getattr(image, f"mirror_{axis}")))
            action.blockSignals(blocked)

    properties.image_selected.connect(image_selected)


def build_vector_editor(document, layers, machine, dialogs, parent, *, image_frame, status, show_tab,
                        overscan_margin=lambda: 0.0, job_offset=None,
                        set_job_offset=None, grbl=None, configure_focal=None, materials=None,
                        sheet=None):
    """Editor of `document` (VectorDocument) on the layers of `layers`; bed of `machine`. `image_frame()`: frame of
    the canvas image (puzzle); `status(text)`: status bar; `show_tab(tab)`: shows the tab (after an import, a
    generator); `overscan_margin()`: overscan margin in front of an imported drawing; `job_offset()` /
    `set_job_offset(x, y)`: read and change "Position du job" (job position, X / Y offset in mm), which the
    keychain window offers to set. `grbl`: GrblConfig (part by part work, set by serial duplication).
    `configure_focal()`: focal button of the settings of an image; `materials`: ImageMaterials (materials of the
    images).

    Args:
        document: VectorDocument that is edited.
        layers: LayersModel of the document.
        machine: MachineConfig giving the size of the bed.
        dialogs: UserDialogs used to ask the user.
        parent: parent widget of the dialogs.
        image_frame: returns the frame of the canvas image (puzzle).
        status: shows a text in the status bar.
        show_tab: shows the given tab, after an import or a generator.
        overscan_margin: gives the overscan margin in mm in front of an imported drawing.
        job_offset: reads the job position (X and Y offset in mm), None if not available.
        set_job_offset: sets the job position from (x, y) in mm, None if not available.
        grbl: GrblConfig for part by part work, None without it.
        configure_focal: callback of the focal button of the image settings, None without it.
        materials: ImageMaterials of the images, or None.
        sheet: SheetConfig, size of the canvas; None: the bed at the start.

    Returns:
        The VectorEditor holding the tab, the canvas and the controllers.
    """
    canvas = VectorCanvasView(layers, document=document)
    forms = EditorForms(parent)
    controller = VectorEditorController(document, canvas, layers, machine, dialogs, parent, forms=forms,
                                        overscan_margin=overscan_margin, sheet=sheet)
    sheet = controller.sheet
    layout = LayoutController(controller, forms, busy=busy_cursor, grbl=grbl)
    plates = PlatesController(controller, busy=busy_cursor, grbl=grbl, job_offset=job_offset)
    controller.plates = plates
    generators = GeneratorsController(controller, layout, forms, image_frame=image_frame, busy=busy_cursor,
                                      job_offset=job_offset,
                                      set_job_offset=set_job_offset)
    # Shortly after startup (window shown): library thumbnails computed in advance.
    QTimer.singleShot(PRELOAD_DELAY_MS, generators.preload)
    tab = VectorEditorTab(canvas)
    laser_view = LaserViewController(controller, grbl, parent=controller)      # lives with the editor
    tab.laser_view_check.toggled.connect(laser_view.set_enabled)
    for signal in (document.object_added, document.object_removed, document.objects_changed,
                   document.objects_reset, document.order_changed, layers.changed, machine.changed,
                   sheet.changed):
        signal.connect(laser_view.schedule)
    if grbl is not None:
        grbl.changed.connect(laser_view.schedule)                 # order of the job, common edges
        bind(tab.objects_panel.order_check, grbl, "object_order")
        controller.order_guard = OrderGuard(document, layers, grbl, dialogs)
        # `clicked`, after the binding: only a click of the user, not the opening of a project.
        tab.objects_panel.order_check.clicked.connect(lambda _checked: controller.order_guard.confirm_list_order())
    tab.objects_panel.order_check.setVisible(grbl is not None)
    commands = {**controller.commands(), **generators.commands(), **layout.commands(), **plates.commands()}
    tab.command.connect(lambda name: commands[name]())
    # Keyboard and right click of the canvas: same commands as the tab buttons.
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
    canvas.draw_tool_changed.connect(tab.show_draw_tool)        # Esc or Enter: back to the arrow
    canvas.tool_requested.connect(controller.choose_draw_tool)  # letter of a tool (R, C, E…)
    canvas.hint_changed.connect(tab.show_hint)
    tab.show_hint(canvas.current_hint())
    # Bar of the plates, above the canvas (hidden for an ordinary drawing).
    tab.plates_bar.plate_chosen.connect(plates.show_plate)
    tab.plates_bar.add_requested.connect(plates.add_plate)
    tab.plates_bar.remove_requested.connect(plates.remove_plate)
    document.plates_changed.connect(lambda: tab.plates_bar.show_plates(document.plate_count, document.plate))
    controller.show_editor.connect(lambda: show_tab(tab))
    controller.status.connect(status)
    # Properties panel: filled from the selection, entries passed to the controller.
    properties = VectorPropertiesPanel(tab.properties_widgets, layers, canvas, controller, parent=parent)
    _connect_objects_panel(tab.objects_panel, document, canvas, layers, controller)
    _connect_image_panel(tab, properties, controller, machine, dialogs, parent, configure_focal,
                         materials if materials is not None else ImageMaterials())
    canvas.edit_requested.connect(controller.edit_object)
    canvas.group_nodes_requested.connect(controller.grouping.edit_nodes_at)
    document.objects_reset.connect(controller.grouping.finish_direct_edit)     # after the canvas takes back the nodes
    canvas.guide_requested.connect(controller.transforms.edit_guide)
    canvas.sketch_dimension_requested.connect(controller.sketches.edit_dimension)
    canvas.sketch_state_changed.connect(controller.sketches.on_state)
    canvas.sketch_mode_changed.connect(tab.show_sketch_mode)      # sketch button pressed during a sketch
    canvas.nodes_mode_changed.connect(controller.on_nodes_mode_changed)
    canvas.nodes_mode_changed.connect(tab.show_nodes_toolbar)
    canvas.selection_changed.connect(controller.on_selection_for_nodes)
    canvas.insert_text_requested.connect(controller.insert_text)
    canvas.text_typed.connect(controller.add_typed_text)
    canvas.serial_duplicate_requested.connect(layout.open_serial_duplicate)
    canvas.jig_requested.connect(generators.open_jig_generator)
    canvas.medal_text_requested.connect(controller.text_follow.medal)
    # Object colours following those of the layers; work area at the size of the sheet (or the bed).
    layers.changed.connect(canvas.items.refresh)
    tab.sheet_button.sheet_chosen.connect(controller.choose_sheet)

    def show_sheet():
        canvas.set_work_area(*sheet.size(machine))
        tab.sheet_button.show_sheet(sheet.width, sheet.height, machine)

    sheet.changed.connect(lambda _fields: show_sheet())
    machine.changed.connect(lambda fields: show_sheet() if {"bed_w", "bed_h"} & set(fields) else None)
    show_sheet()
    return VectorEditor(tab, canvas, controller, generators, layout, properties)


def connect_plate_queue(tab, plates, job, queue, dialogs, parent, show_queue):
    """"Tout mettre en file d'attente" (put all in the queue) of the plates bar: every plate computed, then sent to
    the queue. Built once the job and the queue exist, after build_vector_editor.

    Args:
        tab: VectorEditorTab holding the plates bar.
        plates: PlatesController of the editor.
        job: JobController that computes the G-Code.
        queue: JobQueueController that receives the plates.
        dialogs: UserDialogs used to ask the user.
        parent: parent of the controller.
        show_queue: shows the Queue tab.

    Returns:
        The PlateQueueController.
    """
    plate_queue = PlateQueueController(plates, job, queue, dialogs, show_queue=show_queue, parent=parent)
    tab.plates_bar.queue_requested.connect(plate_queue.start)
    return plate_queue
