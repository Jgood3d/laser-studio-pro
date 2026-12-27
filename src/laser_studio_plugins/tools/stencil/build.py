"""Stencil Studio: settings of the page and placement of the exported contours, filed in the layers like an export
of the web page (CUT, FRAME, ENGRAVE, LAYER_n).
"""
import json
import os
from contextlib import suppress

from laser_studio.plugin_api import stencil_export_objects, tr, ui_preferences

# Settings of the old "Stencil Studio (nouvelle version, essai)" (new version, trial) entry, reused on first opening.
OLD_SETTINGS_KEY = "stencil_qt/settings"


def request(ctx, saved):
    """(kept settings, canvas image): `ctx.image_picture` only if there is an image on the canvas ("Canvas image"
    button of the page, like the puzzle).

    Args:
        ctx: `ToolContext` of the editor, or None.
        saved: settings remembered from the last window; None reads those of the old interface
            preference.

    Returns:
        The pair (settings dictionary or None, `ctx.image_picture` or None without canvas image).
    """
    if saved is None:
        try:
            saved = json.loads(ui_preferences().get(OLD_SETTINGS_KEY) or "null")
        except (TypeError, ValueError):            # unreadable: the page starts again from its initial values
            saved = None
    picture = ctx.image_picture if ctx is not None and ctx.image_frame() is not None else None
    return (saved if isinstance(saved, dict) else None, picture)


def build(ctx, choice):
    """Read the SVG written by the page (`choice.path`, temporary folder removed afterwards) and place its objects,
    in one undo step.

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the window; its `path` (SVG exported by the page, or None to do nothing) is
            deleted with its folder.
    """
    path = getattr(choice, "path", None)
    if not path:
        return
    try:
        objects, summary = stencil_export_objects(ctx, path)
    except Exception as error:  # unreadable or empty SVG: message, nothing is placed
        ctx.dialogs.warning(tr("stencil.title"), tr("stencil.import_failed").format(error=error))
        return
    finally:
        with suppress(OSError):
            os.remove(path)
            os.rmdir(os.path.dirname(path))
    # Never spread: the loose pieces of a layered relief must stay in their openings to be recognised.
    if ctx.import_objects(objects, plates=False):
        ctx.dialogs.notify(summary)
