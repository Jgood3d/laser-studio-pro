"""Parametric models of the library: values of the dimensions and the resulting SVG file, without Qt.

The catalogue (catalog.py) gives a model its `parameters`; its description (drawing.py) or its generator (builders.py)
computes the SVG. This module makes the link: it bounds the typed values and provides, to the preview as to the import,
the path of an SVG. At the default dimensions, it is the file of the model; otherwise a computed file, in a temporary
folder of the launch.
"""
import atexit
import hashlib
import math
import os
import shutil
import tempfile

from .builders import BUILDERS
from .drawing import FILE_NAME, DrawingError

_TEMP_DIR = None
_PATHS = {}            # (description or generator, dimensions) -> SVG already written: only computed once


def default_values(item):
    """{key: default value} of the dimensions of `item` ({} for an ordinary model).

    Args:
        item: `LibraryItem`.

    Returns:
        The dictionary {key: default value}.
    """
    return {p.key: p.default for p in item.parameters}


def resolve_values(item, values=None):
    """Dimensions to use: those of `values` bounded to the minimum and maximum of the model and brought to the step
    of the setting (or to the closest allowed choice), the default value for any missing or unreadable key.
    Unknown keys are ignored.

    Args:
        item: `LibraryItem`.
        values: wanted {key: value}, or None.

    Returns:
        The dictionary {key: value} for every setting of the model.
    """
    resolved = {}
    for parameter in item.parameters:
        try:
            value = float((values or {}).get(parameter.key, parameter.default))
        except (TypeError, ValueError):
            value = parameter.default
        value = min(max(value, parameter.minimum), parameter.maximum)
        if parameter.choices:
            value = min(parameter.choices, key=lambda choice: abs(choice - value))
        else:
            # At the setting step, counted from the minimum: 3.25 names or "cartouches = 0.5" never reach the
            # generator.
            steps = round((value - parameter.minimum) / parameter.step)
            value = min(round(parameter.minimum + steps * parameter.step, 6), parameter.maximum)
        resolved[parameter.key] = value
    return resolved


def is_default(item, values=None):
    """True if `values` gives the default dimensions again (the SVG of the folder is then the right one).

    Args:
        item: `LibraryItem`.
        values: wanted {key: value}, or None.

    Returns:
        True for the default dimensions.
    """
    resolved = resolve_values(item, values)
    return all(abs(resolved[key] - value) < 1e-9 for key, value in default_values(item).items())


def _temp_dir():
    global _TEMP_DIR
    if _TEMP_DIR is None or not os.path.isdir(_TEMP_DIR):
        _TEMP_DIR = tempfile.mkdtemp(prefix="lsp-library-")
        atexit.register(shutil.rmtree, _TEMP_DIR, ignore_errors=True)
    return _TEMP_DIR


def compute_svg(item, values=None):
    """SVG of a parametric model for the dimensions `values`, computed even at the default ones.

    Args:
        item: `LibraryItem` with `parameters`.
        values: wanted {key: value}, or None.

    Returns:
        The SVG document.

    Raises:
        DrawingError: the description of the model gives no drawing with these dimensions.
    """
    build = item.drawing.svg if item.drawing is not None else BUILDERS[item.builder]
    return build(resolve_values(item, values))


def check_described(item):
    """What is wrong in a model described by a file, before it is published: read, computed at the default dimensions
    (the SVG of the folder must be that one) and at the ends of each setting.

    Args:
        item: `LibraryItem`.

    Returns:
        The list of problems, [] for a right model or a model without drawing.json.
    """
    folder = os.path.dirname(item.svg_path)
    if not os.path.isfile(os.path.join(folder, FILE_NAME)):
        return []
    if item.blocked:
        return [f"{item.key}: {item.problem or item.blocked}"]
    ends = [{p.key: bound for p in item.parameters} for bound in (-math.inf, math.inf)]      # bounded: all at the ends
    sets = [{}, *ends, *({p.key: value} for p in item.parameters for value in (p.minimum, p.maximum))]
    try:
        for values in sets:
            compute_svg(item, values)
    except DrawingError as e:
        return [f"{item.key}: {e}"]
    with open(item.svg_path, encoding="utf-8") as f:
        if f.read() == compute_svg(item):
            return []
    return [f"{item.key}: {os.path.basename(item.svg_path)} is not up to date (see builders.py)"]


def svg_path(item, values=None):
    """Path of the SVG of `item` for the dimensions `values`. An ordinary model, or default dimensions: the file of
    the model. Otherwise the SVG computed by the description or the generator of the model, written once per set of
    dimensions in a temporary folder.

    Args:
        item: `LibraryItem`.
        values: wanted {key: value}, or None.

    Returns:
        The path of the SVG file to import.

    Raises:
        DrawingError: the description of the model gives no drawing with these dimensions.
    """
    computed = item.parameters and (item.drawing is not None or item.builder in BUILDERS)
    if not computed or is_default(item, values):
        return item.svg_path
    resolved = resolve_values(item, values)
    source = item.drawing.digest if item.drawing is not None else item.builder
    key = (source, item.svg_path, tuple(sorted(resolved.items())))
    path = _PATHS.get(key)
    if path is not None and os.path.isfile(path):
        return path
    content = compute_svg(item, resolved)
    name = hashlib.sha1(content.encode("utf-8")).hexdigest()[:12]
    stem = os.path.splitext(os.path.basename(item.svg_path))[0]
    path = os.path.join(_temp_dir(), f"{stem}-{name}.svg")
    if not os.path.isfile(path):
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)
    _PATHS[key] = path
    return path
