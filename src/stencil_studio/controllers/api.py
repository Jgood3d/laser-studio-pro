"""Computation API of Stencil Studio for the web page.

It answers what the page asks the server (preview, face detection, export) on the image of the session. The
computation is in `StudioService` (`controllers/service.py`, shared with the Qt window); here the results are
formatted for the page: preview image as a "data:" PNG, binary files in base64.

    api = StudioApi(StudioSession())
    api.session.load_image(data, "photo.jpg")
    api.preview({"params": {...}, "frame": {...}, "seq": 1, "view": "result"})
    api.export({"params": {...}, "frame": {...}, "what": "box"})
"""
import base64
import io

from PIL import Image

from .service import GRAB_SIZE, StudioService, parse_guides, parse_manual, parse_sbox, version_info  # noqa: F401


def png_data_url(arr):
    """Encode an image as a PNG "data:" URL.

    Args:
        arr: Image as a uint8 array.

    Returns:
        The URL.
    """
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


class StudioApi(StudioService):
    """`StudioService` with its answers in the format of the web page."""

    def preview(self, req):
        """Compute a preview for the page.

        Args:
            req: Request of the page (see `StudioService.preview_result`).

        Returns:
            The result of `preview_result`, whose `image` is a PNG "data:" URL.
        """
        out = self.preview_result(req)
        if "image" in out:
            out["image"] = png_data_url(out["image"])
        return out

    def export(self, req):
        """Build the exported files for the page.

        Args:
            req: Request of the page (see `StudioService.export_result`).

        Returns:
            The result of `export_result`, the binary files being base64 text in `png_b64` and `diffuser_pdf_b64`.
        """
        out = self.export_result(req)
        for raw, encoded in (("png", "png_b64"), ("diffuser_pdf", "diffuser_pdf_b64")):
            if raw in out:
                out[encoded] = base64.b64encode(out.pop(raw)).decode()
        return out
