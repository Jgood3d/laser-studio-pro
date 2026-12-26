"""QR code: arguments of the page and placement of the code in the editor."""
from laser_studio.plugin_api import compound_path_object, format_numbers, tr

from . import geometry


def request(ctx, saved):
    """Arguments of the page: layers and saved settings.

    Args:
        ctx: `ToolContext` of the editor.
        saved: settings remembered from the last page, or None.

    Returns:
        The arguments of `QrCodeDialog`: (layers, saved).
    """
    return ctx.layers, saved


def error_text(error):
    """Translated message of a failed code.

    Args:
        error: exception raised by `geometry.build_qr` (ValueError of the encoder, ImportError without OpenCV…).

    Returns:
        "Content too long" when the capacity of a QR code is exceeded, otherwise a message giving the cause.
    """
    if isinstance(error, ValueError) and "too long" in str(error):
        return tr("qrcode.too_long")
    return tr("qrcode.error").format(error=error)


def to_object(result, layer_id):
    """The code as ONE editor object: merged outlines, even-odd fill, ready for the engraving fill.

    Args:
        result: `QrResult` of the code.
        layer_id: layer of the object.

    Returns:
        The editor object, or None without outline.
    """
    return compound_path_object(result.polygons, "qrcode", layer_id)


def build(ctx, choice):
    """Make the code and place it like the other tools (one undo step).

    Args:
        ctx: `ToolContext` of the editor.
        choice: choice of the page: `params` (arguments of `geometry.build_qr`) and `cut_layer` (layer id).
    """
    try:
        result = geometry.build_qr(**choice.params)
    except Exception as e:                  # shown, not raised: OpenCV missing or too old, content too long
        ctx.dialogs.warning(tr("qrcode.title"), error_text(e))
        return
    obj = to_object(result, choice.cut_layer)
    if obj is None or not ctx.import_objects([obj]):
        return
    ctx.dialogs.notify(format_numbers(tr("qrcode.done"), size=float(choice.params["size_mm"])))
