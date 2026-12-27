"""Commands of the vector editor for the action search (F3): their name, where they are found, their shortcut, and
why they are impossible right now. The names come from the tables of the toolbars (tab.py); only the commands of
the right click and of the keyboard are named here. tests/test_action_search.py fails if a command of the editor
is neither here nor in INTERNAL.

    state = EditorState(canvas, align_reference="selection")
    for name, (key, place) in COMMANDS.items():
        state.why(name)                      # "": possible; otherwise the reason, translated
"""
from PyQt6.QtGui import QGuiApplication

from laser_studio.i18n import tr
from laser_studio.models.vector_objects import RasterObject
from laser_studio.plugin_loader import tool_plugins
from laser_studio.ui.vector_editor import tab
from laser_studio.ui.vector_editor.context_menu import (SKETCH_ENTRIES, node_shortcut, offered_commands,
                                                        sketch_shortcut)
from laser_studio.ui.vector_editor.shortcuts import command_shortcut
from laser_studio.vector import boolean_ops

MENU, KEYBOARD = "search.place.context", "search.place.keyboard"
# Right click: (submenu key or None, {command: name key}).
_CONTEXT = (
    (None, {"group": "vector.group", "ungroup": "vector.ungroup_objects", "unlock_all": "vector.unlock_all",
            "sketch_edit": "sketch.edit", "nodes_exit": "vector.exit_nodes",
            "segment_delete": "vector.delete_segment", "segment_dissolve": "vector.dissolve_segment",
            "segment_split": "vector.split_segment", "node_cut": "vector.cut_node",
            "node_dissolve": "vector.dissolve_node", "node_link": "vector.link_ends",
            "node_separate": "vector.separate_nodes", "zoom_plate": "search.cmd.zoom_plate",
            "delete_all": "ui.vector_delete_all", **{entry[0]: entry[1] for entry in SKETCH_ENTRIES if entry}}),
    ("vector.merge_nodes", {f"node_merge_{where}": f"vector.merge_{where}" for where in ("center", "first", "last")}),
    ("vector.order_menu", {name: f"vector.{name}" for name in ("raise_top", "raise", "lower", "lower_bottom")}),
    ("vector.select_menu", {f"select_{name}": f"vector.select_{name}" for name in (
        "same_layer", "same_kind", "same_size", "invert", "open")}),
    ("vector.ctx_add_shape", {"sketch_new": "ui.vector_sketch_new"}),
)
# "Plus" (more) menu of the edit bar: what left the right click. (submenu key or None, {command: key}).
_MORE = (
    (None, {"cut_around": "vector.cut_around", "cut_with_line": "vector.cut_with_line",
            "flatten": "vector.flatten", "close_path": "vector.close_path",
            "lock": "vector.lock", "construction": "vector.construction", "text_resync": "vector.text_resync"}),
    ("objects.boolean_menu", {"punch": "vector.punch"}),
    ("vector.path_menu", {"weld": "vector.weld", "stencil_bridges": "vector.stencil_bridges_ellipsis",
                          "concentric": "vector.concentric_ellipsis", "notches": "vector.notches_ellipsis",
                          "sketch_make": "sketch.make",
                          **{name: f"vector.{name}" for name in ("simplify", "smooth", "reverse", "close_gaps",
                                                                 "stroke_outline", "outline_grow", "outline_shrink")}}),
    ("vector.transform_menu", {"resize": "vector.resize_ellipsis", "transform": "vector.transform",
                               "scale_by_measure": "vector.scale_measure_ellipsis", "mirror_h": "vector.mirror_h",
                               "mirror_v": "vector.mirror_v"}),
)
MORE = ("search.place.edit_bar", "vector.more_actions")
_KEYBOARD = {name: f"search.cmd.{name}" for name in (
    "copy", "cut", "paste", "paste_in_place", "select_next", "select_previous", "align_center",
    "rotate_step_ccw", "rotate_step_cw")}


def _bar(entries, place, suffix=""):
    return {entry[0]: (entry[1] + suffix, (place,)) for entry in entries if entry}


# command -> (name key, place keys, after "Préparer")
COMMANDS = {
    **_bar(tab.IMAGE_ACTIONS, "search.place.edit_bar"),
    **_bar(tab.EDIT_ACTIONS, "search.place.edit_bar"),
    **{name: (key, ("search.place.edit_bar", tab.EDIT_GROUPS[group][0]))
       for group in tab.EDIT_GROUPS for name, key, _icon in filter(None, tab.EDIT_ACTIONS)
       if name in tab.EDIT_GROUPS[group][2]},
    **_bar(tab.CREATE_ACTIONS, "search.place.tools"),
    **_bar(tab.ZOOM_ACTIONS, "search.place.top_row"),
    **_bar(tab.ALIGN_ACTIONS, "ui.vector_align_box", "_tip"),
    **_bar(tab.ALIGN_MENU, "ui.vector_align_box"),
    **_bar(tab.NODE_ACTIONS, "search.place.node_bar"),
    **{name: (key, (MENU, submenu) if submenu else (MENU,))
       for submenu, names in _CONTEXT for name, key in names.items()},
    **{name: (key, MORE + ((submenu,) if submenu else ()))
       for submenu, names in _MORE for name, key in names.items()},
    **{name: (key, (KEYBOARD,)) for name, key in _KEYBOARD.items()},
    **{f"{name}_group": (f"objects.op.{name}", ("search.place.edit_bar", "search.place.shift_click"))
       for name in boolean_ops.BOOLEAN_OPERATIONS},
}
# Commands without a line of their own: already in the "Outils" menu (import, generators), or canvas keys and messages.
INTERNAL = {"import", "close_group", "sketch_curves_refused", *(tool.key for tool in tool_plugins())}

ALWAYS = {"generators", "jig", "plate_add", "text", "sketch_toggle", "sketch_new", "zoom_in", "zoom_out",
          "zoom_plate", "zoom_fit", *(name for name, _key in tab.ALIGN_REFERENCES)}
NEED_OBJECTS = {"delete_all", "nesting", "plates_split", "select_invert", "select_open", "select_next",
                "select_previous"}
NEED_SELECTION = {"edit", "delete", "copy", "cut", "rotate_step_ccw", "rotate_step_cw"}
# Whole objects: never while the inside of one of them is being modified (like Ctrl+X, Ctrl+Shift+G of the canvas).
WHOLE_OBJECTS = {"cut", "ungroup", "delete"}
NEED_IMAGE = {entry[0] for entry in tab.IMAGE_ACTIONS if entry} - {"delete"}
# Number of objects to choose.
AT_LEAST = {**dict.fromkeys(("distribute_h", "distribute_v"), 3),
            **dict.fromkeys(("group", "divide", "punch", "distribute_gap_h", "distribute_gap_v", "text_follow",
                             "cut_with_line"), 2)}
ALIGN = {"align_center", *(entry[0] for entry in tab.ALIGN_ACTIONS if entry)} - {"distribute_h", "distribute_v"}


def label(name):
    """Displayed name of the command `name`.

    Args:
        name: command name, a key of `COMMANDS`.

    Returns:
        The translated name of the command.
    """
    return tr(COMMANDS[name][0])


def place(name):
    """Translated place where the command `name` is found, as a list of labels.

    Args:
        name: command name, a key of `COMMANDS`.

    Returns:
        The list of translated labels leading to the command.
    """
    return [tr(key) for key in COMMANDS[name][1]]


def shortcut(name):
    """Shortcut of the command, according to the keyboard tables; "" if it has none.

    Args:
        name: command name.

    Returns:
        The shortcut text, "" if the command has none.
    """
    return node_shortcut(name) or sketch_shortcut(name) or command_shortcut(name)


class EditorState:
    """What the editor allows at a given moment: selection, node editing, sketch, right click."""

    def __init__(self, canvas, align_reference):
        self.canvas = canvas
        self.selected = [item.obj for item in canvas.items.selected()]
        self.offered = offered_commands(canvas)
        self.align_reference = align_reference

    def why(self, name):
        """Why the command `name` is impossible right now, or "".

        Args:
            name: command name.

        Returns:
            The translated reason why the command is impossible, "" if it is possible.
        """
        reason = self._reason(name)
        return tr(f"search.why.{reason}") if reason else ""

    def why_image(self):
        """For what acts on a canvas image, chosen alone.

        Returns:
            "" when a single canvas image is selected, otherwise the translated reason.
        """
        return "" if len(self.selected) == 1 and isinstance(self.selected[0], RasterObject) else tr(
            "search.why.no_image")

    def _reason(self, name):
        canvas, document, count = self.canvas, self.canvas.document, len(self.selected)
        if name in ALWAYS:
            return ""
        if name in WHOLE_OBJECTS and (canvas.nodes.active or canvas.sketch.active or canvas.gesture_in_progress()):
            return "editing"
        if name in NEED_OBJECTS:
            return "" if canvas.objects else "empty"
        if name in NEED_IMAGE:
            return "no_image" if self.why_image() else ""
        if name in ("undo", "redo"):
            return "" if getattr(document, f"can_{name}")() else f"no_{name}"
        if name in ("paste", "paste_in_place"):
            mime = QGuiApplication.clipboard().mimeData()
            return "" if document.has_clipboard() or mime is not None and mime.hasImage() else "no_clipboard"
        if name == "unlock_all":
            return "" if any(obj.is_locked() for obj in canvas.objects) else "no_locked"
        if name.startswith(("node_", "segment_")) or name == "nodes_exit":
            return "" if name in self.offered else "pick_node" if canvas.nodes.active else "nodes"
        if name in {entry[0] for entry in SKETCH_ENTRIES if entry}:
            return "" if name in self.offered else "sketch"
        # All that follows acts on the chosen objects.
        base = name.removesuffix("_group")
        needed = AT_LEAST.get(name, 1)
        if name in ALIGN and self.align_reference != "bed":
            needed = 2
        if not count:
            return "no_selection"
        if count < needed:
            return "three" if needed == 3 else "two"
        if name in NEED_SELECTION or name in ALIGN or name in AT_LEAST and name.startswith("distribute"):
            return ""
        if base in self.offered:
            return ""
        if base in boolean_ops.BOOLEAN_OPERATIONS:
            return "two"
        return "measure" if name == "scale_by_measure" else "not_for_selection"
