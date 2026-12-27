"""Materials of the canvas images: sets of image CORRECTION settings (background, negative, brightness, contrast,
gamma, sharpness, dithering algorithm). Without Qt.

Neither power nor speed are part of them: they depend on the machine and remain in the engraving layer (material
profiles of the Layers tab).

Two sources, which never mix:

- BUILTIN: the supplied materials. They are not modifiable; their displayed name comes from the translations
  `img.mat.<key>`;
- the user materials, saved in a JSON file of their data folder. Saving settings under the name of a supplied
  material creates one's own material: the supplied one remains intact.

    library = ImageMaterials()
    library.get("wood")                   # settings of a supplied material
    key = library.save_user("My wood", settings.material_preset())    # -> "user:My wood"
    library.get(key)
    library.delete_user(key)

The key of a material is what `ImageSettings.material` remembers: the key of a supplied material or "user:<name>"
("" as long as none is chosen).
"""
import json
import os

from laser_common.files import atomic_write_json

PRESET_FILE = "image_materials.json"
USER_PREFIX = "user:"
GENERIC = ("dark", "light")

# Settings carried by a material: name -> type. gamma × 100 (100 = 1.0).
PRESET_FIELDS = {
    "material_bg": str,
    "invert": bool,
    "brightness": int,
    "contrast": int,
    "gamma": int,
    "sharpness": int,
    "algorithm": str,
}
RANGES = {"brightness": (-100, 100), "contrast": (-100, 100), "gamma": (10, 300), "sharpness": (0, 100)}


def _preset(bg, brightness, contrast, sharpness, algorithm, gamma=100):
    """Supplied material: the negative follows the background (black background: the laser lightens what it burns)."""
    return {"material_bg": bg, "invert": bg == "dark", "brightness": brightness, "contrast": contrast,
            "gamma": gamma, "sharpness": sharpness, "algorithm": algorithm}


# Starting points to fine-tune on the machine (and to save as a user material).
# Light background: the laser darkens what it burns; black background: it lightens it (negative enabled).
BUILTIN = {
    "wood": _preset("light", 0, 15, 10, "Jarvis, Judice & Ninke"),
    "leather": _preset("light", 5, 10, 0, "Floyd-Steinberg"),
    "cork": _preset("light", 10, 25, 15, "Atkinson"),
    "tile_titanium_white": _preset("light", 0, 20, 10, "Stucki"),
    "slate": _preset("dark", 10, 25, 10, "Atkinson"),
    "aluminium_anodized": _preset("dark", 0, 10, 15, "Stucki"),
    "stainless": _preset("dark", 0, 15, 10, "Floyd-Steinberg"),
    "acrylic_clear": _preset("dark", 0, 15, 10, "Stucki"),
    "acrylic_black": _preset("dark", 5, 15, 10, "Stucki"),
    "glass": _preset("dark", 0, 20, 10, "Stucki"),
    "glass_painted_black": _preset("dark", 0, 15, 5, "Floyd-Steinberg"),
    "tile_black_paint": _preset("dark", 5, 15, 10, "Stucki"),
}


def default_path():
    """Path of the user materials file.

    Returns:
        The file path.
    """
    from laser_studio.core.paths import get_autosave_dir
    return os.path.join(get_autosave_dir(), PRESET_FILE)


def _algorithms():
    try:
        from laser_studio.image.dithering import ALGORITHMS
    except ImportError:
        return None
    return ALGORITHMS


def clean(data):
    """Valid settings of a material: only the known fields, of the right type and within their bounds; an unknown
    algorithm is ignored. A missing background is "light", a missing negative follows the background.

    Args:
        data: settings of a material.

    Returns:
        The valid settings, {} if `data` is not a dictionary.
    """
    if not isinstance(data, dict):
        return {}
    out = {}
    for name, cast in PRESET_FIELDS.items():
        if name not in data:
            continue
        try:
            value = cast(data[name])
        except (TypeError, ValueError):
            continue
        if name == "material_bg" and value not in GENERIC:
            continue
        if name in RANGES:
            low, high = RANGES[name]
            value = max(low, min(high, value))
        if name == "algorithm":
            known = _algorithms()
            if known is not None and value not in known:
                continue
        out[name] = value
    out.setdefault("material_bg", "light")
    out.setdefault("invert", out["material_bg"] == "dark")
    return out


def load_user(path=None):
    """{name: settings} read from the file; empty if the file is missing or damaged.

    Args:
        path: materials file, None for the default.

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
    return {str(name): clean(preset) for name, preset in data.items() if isinstance(preset, dict)}


def _write(path, data):
    """Atomic write: a full disk or a stop during writing leaves the old file intact."""
    try:
        atomic_write_json(path, data, ensure_ascii=False, indent=1)
    except (OSError, TypeError, ValueError):
        return False
    return True


class ImageMaterials:
    """Supplied materials and user materials (file read once, rewritten at each change)."""

    def __init__(self, path=None):
        self._path = path
        self._user = None

    def path(self):
        """Path of the file of the user materials.

        Returns:
            The file path.
        """
        return self._path or default_path()

    def _users(self):
        if self._user is None:
            self._user = load_user(self.path())
        return self._user

    def user_names(self):
        """Names of the user materials, in alphabetical order.

        Returns:
            The sorted names.
        """
        return sorted(self._users(), key=str.casefold)

    @staticmethod
    def is_user(key):
        """True if `key` designates a user material.

        Args:
            key: material key.

        Returns:
            True for a user material.
        """
        return isinstance(key, str) and key.startswith(USER_PREFIX) and len(key) > len(USER_PREFIX)

    @staticmethod
    def user_name(key):
        """Name of the user material with key `key` ("" if it is not one).

        Args:
            key: material key.

        Returns:
            The name, or "".
        """
        return key[len(USER_PREFIX):] if ImageMaterials.is_user(key) else ""

    def get(self, key):
        """Settings of material `key` (copy), or None for an unknown key.

        Args:
            key: material key.

        Returns:
            The settings, or None.
        """
        if key in BUILTIN:
            return dict(BUILTIN[key])
        if self.is_user(key):
            preset = self._users().get(self.user_name(key))
            return dict(preset) if preset is not None else None
        return None

    def save_user(self, name, settings):
        """Save (or replace) the user material `name`; returns its key, or None if the name is empty or writing
        fails (nothing is then changed).

        Args:
            name: material name.
            settings: its settings.

        Returns:
            The key, or None.
        """
        name = str(name).strip()
        preset = clean(settings)
        if not name or not preset:
            return None
        data = dict(self._users())
        data[name] = preset
        if not _write(self.path(), data):
            return None
        self._user = data
        return USER_PREFIX + name

    def delete_user(self, key):
        """Delete a user material; the supplied materials cannot be deleted.

        Args:
            key: key of a user material.

        Returns:
            True if deleted.
        """
        name = self.user_name(key)
        data = dict(self._users())
        if name not in data:
            return False
        del data[name]
        if not _write(self.path(), data):
            return False
        self._user = data
        return True


# Settings of an image without material: the neutral ones of models/image_settings.ImageSettings (light background).
NEUTRAL = {"material": "", "material_bg": "light", "invert": False, "brightness": 0, "contrast": 0, "gamma": 100,
           "sharpness": 0}


def project_material_fields(key):
    """Settings that the preset `key`, proposed by the material of the project (controllers/materials.image_preset),
    gives to an image never retouched: those of the supplied preset, with its algorithm; otherwise ("", light
    background) the neutral ones, without algorithm (the image keeps its own).

    Args:
        key: preset key.

    Returns:
        The image settings.
    """
    if key not in BUILTIN:
        return dict(NEUTRAL)
    return {**NEUTRAL, "material": key, **BUILTIN[key]}
