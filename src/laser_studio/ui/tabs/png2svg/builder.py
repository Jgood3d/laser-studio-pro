""""Image vectorization" tab connected to its logic (Png2SvgController).

tab, png2svg = build_png2svg_tab(layers, machine, dialogs, image_actions, parent, add_to_vector_editor=...)
"""
from laser_studio.controllers.png2svg import Png2SvgController
from laser_studio.ui.tabs.png2svg.tab import Png2SvgTab


def build_png2svg_tab(layers, machine, dialogs, image_actions, parent, *, add_to_vector_editor):
    """The produced SVG goes into the vector editor (`add_to_vector_editor(objects)`), on the layers of `layers`, at
    the bed height of `machine`. Rotate and delete: registered in `image_actions` (no mirrors, which the
    conversion does not use). Returns (Png2SvgTab, Png2SvgController).

    Args:
        layers: LayersModel of the produced objects.
        machine: MachineConfig giving the bed height.
        dialogs: dialogs of the application.
        image_actions: ImageToolbarActions where rotate and delete are registered.
        parent: parent of the controller.
        add_to_vector_editor: function receiving the produced vector objects.

    Returns:
        The pair (Png2SvgTab, Png2SvgController).
    """
    tab = Png2SvgTab()
    png2svg = Png2SvgController(parent, layers, bed_height=lambda: machine.bed_h,
                                add_to_vector_editor=add_to_vector_editor, dialogs=dialogs)
    tab.send_to_vector_requested.connect(png2svg.send_to_vector_editor)
    tab.image_changed.connect(image_actions.update_state)
    converter = tab.converter
    image_actions.add(
        tab, has_image=lambda: bool(converter.image_path),
        rotate=lambda clockwise: converter.rotate_image(90 if clockwise else -90),
        clear=converter.clear_image)
    return tab, png2svg
