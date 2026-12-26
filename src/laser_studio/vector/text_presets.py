"""Text presets (font, size, layout on a circle or contour): named sets of settings, saved in a JSON file of the
user data folder. Without Qt. The text itself, its position, its layer and its contour are not remembered (they
depend on the project).
"""
import json
import os

PRESET_FILE = "text_presets.json"

# Réglages mémorisés : nom de l'attribut de TextObject -> type attendu (contrôle à la lecture).
KEYS = {
    "font_family": str, "bold": bool, "italic": bool, "size_mm": float, "letter_spacing_mm": float,
    "text_anchor": str, "arc_radius_mm": float, "arc_inside": bool,
    "follow_reverse": bool, "follow_gap_mm": float,
}


def default_path():
    """Path of the text presets file.

    Returns:
        The file path.
    """
    from laser_studio.core.paths import get_autosave_dir
    return os.path.join(get_autosave_dir(), PRESET_FILE)


def clean(settings):
    """Only the known settings, converted into their type; the rest is ignored.

    Args:
        settings: settings dictionary.

    Returns:
        The known settings, converted.
    """
    out = {}
    for key, kind in KEYS.items():
        if key in settings:
            try:
                out[key] = kind(settings[key])
            except (TypeError, ValueError):
                pass
    return out


def load_user(path=None):
    """{name: settings} read from the file; empty if the file is missing or damaged.

    Args:
        path: presets file, None for the default.

    Returns:
        {name: settings}.
    """
    path = path or default_path()
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {str(k): clean(v) for k, v in data.items() if isinstance(v, dict)}


def _write(path, data):
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    except OSError:
        return False
    return True


def save_user(name, settings, path=None):
    """Save (or replace) the preset `name`; returns False if the name is empty or writing fails.

    Args:
        name: preset name.
        settings: settings dictionary.
        path: presets file, or None.

    Returns:
        True if saved.
    """
    name = name.strip()
    if not name:
        return False
    path = path or default_path()
    data = load_user(path)
    data[name] = clean(settings)
    return _write(path, data)


def delete_user(name, path=None):
    """Delete a user preset; False if it does not exist or if writing fails.

    Args:
        name: preset name.
        path: presets file, or None.

    Returns:
        True if deleted.
    """
    path = path or default_path()
    data = load_user(path)
    if name not in data:
        return False
    del data[name]
    return _write(path, data)
