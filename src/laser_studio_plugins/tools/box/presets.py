"""Presets of the box generator: named sets of settings, saved in a JSON file of the user data folder. Without Qt.
Layers and decorations are not stored (they depend on the project).
"""
import json
import os

from laser_common.files import atomic_write_json
from laser_studio.plugin_api import user_data_dir

PRESET_FILE = "box_presets.json"
_PROJECT_KEYS = ("cut_layer", "engrave_layer", "decors")

# Préréglages fournis : clé -> réglages (le nom affiché vient des traductions `box.preset_<clé>`).
BUILTIN = {
    # la boîte d'une page neuve : le reste vient des réglages par défaut de la fenêtre
    "simple": {"dimensions": "outer", "width": 100.0, "depth": 70.0, "height": 50.0, "thickness": 3.0,
               "lid_type": "finger"},
    "jewelry": {"dimensions": "outer", "width": 120.0, "depth": 80.0, "height": 50.0, "thickness": 3.0,
                "lid_type": "pinned", "hinge_style": "butterfly", "pin_through": True, "dividers_x": 1,
                "dividers_y": 0, "magnets": True, "magnet_count": 2, "engrave_motif": True,
                "motif_shape": "butterfly", "motif_size": 40.0},
    "tea": {"dimensions": "outer", "width": 100.0, "depth": 100.0, "height": 80.0, "thickness": 3.0,
            "lid_type": "lip", "handle": True, "handle_radius": 10.0, "dividers_x": 0, "dividers_y": 0,
            "engrave_motif": True, "motif_shape": "leaf", "motif_size": 40.0},
}


def default_path():
    """Path of the file of the user presets.

    Returns:
        The path of the JSON file in the user data folder.
    """
    return os.path.join(user_data_dir(), PRESET_FILE)


def clean(settings):
    """Settings without what depends on the project (layers, decorations).

    Args:
        settings: settings of the window.

    Returns:
        A new dictionary without the keys tied to the project.
    """
    return {k: v for k, v in dict(settings).items() if k not in _PROJECT_KEYS}


def load_user(path=None):
    """{name: settings} read from the file; empty if the file is missing or damaged.

    Args:
        path: preset file, None for the default one.

    Returns:
        A dictionary {name: settings}, empty if the file is missing or damaged.
    """
    path = path or default_path()
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): v for k, v in data.items() if isinstance(v, dict)}


def save_user(name, settings, path=None):
    """Save (or replace) the preset `name`; returns False if the name is empty or the write fails.

    Args:
        name: preset name, surrounding spaces removed.
        settings: settings of the window.
        path: preset file, None for the default one.

    Returns:
        True if the preset is written.
    """
    name = name.strip()
    if not name:
        return False
    path = path or default_path()
    data = load_user(path)
    data[name] = clean(settings)
    return _write(path, data)


def delete_user(name, path=None):
    """Delete the preset `name`; False if it does not exist or the write fails.

    Args:
        name: preset name.
        path: preset file, None for the default one.

    Returns:
        True if the preset is deleted.
    """
    path = path or default_path()
    data = load_user(path)
    if name not in data:
        return False
    del data[name]
    return _write(path, data)


def _write(path, data):
    """Atomic write: a full disk or an interruption during writing leaves the old file intact."""
    try:
        atomic_write_json(path, data, ensure_ascii=False, indent=1)
    except (OSError, TypeError, ValueError):
        return False
    return True
