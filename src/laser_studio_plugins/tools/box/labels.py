"""Displayed names of the faces, panels and lids of the box (translated), without Qt: for the window, the preview
and the end message.
"""
from laser_studio.plugin_api import tr

FACE_LABEL_KEYS = {
    "front": "box.face_front", "back": "box.face_back", "left": "box.face_left",
    "right": "box.face_right", "top": "box.face_top", "bottom": "box.face_bottom",
}
LID_LABEL_KEYS = {
    "none": "box.lid_none", "finger": "box.lid_finger", "lip": "box.lid_lip", "sliding": "box.lid_sliding",
    "hinged": "box.lid_hinged", "pinned": "box.lid_pinned",
}


def panel_label(name):
    """Displayed name of a panel: "Front face", "Divider X2", "Rim"…

    Args:
        name: internal panel name, such as front, lip, foot2_1 or divider_x1.

    Returns:
        The translated name, or `name` itself if unknown.
    """
    if name in FACE_LABEL_KEYS:
        return tr(FACE_LABEL_KEYS[name])
    if name == "lip":
        return tr("box.panel_lip")
    for prefix, key in (("magnet_lid", "box.panel_magnet_lid"), ("magnet_wall", "box.panel_magnet_wall")):
        if name.startswith(prefix):
            return tr(key).format(n=name[len(prefix):])
    if name.startswith("foot"):                        # « foot2_1 » : pied 2, plaque 1
        foot, _, layer = name[len("foot"):].partition("_")
        return tr("box.panel_foot").format(n=foot, j=layer)
    if name.startswith("hinge"):                       # « hinge2_3 » : charnière 2, plaque 3
        hinge, _, plate = name[len("hinge"):].partition("_")
        return tr("box.panel_hinge").format(n=hinge, j=plate)
    for prefix, key in (("divider_x", "box.panel_divider_x"), ("divider_y", "box.panel_divider_y")):
        if name.startswith(prefix):
            return tr(key).format(n=name[len(prefix):])
    return name
