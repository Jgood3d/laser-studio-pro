"""QR code: a link, a text or a Wi-Fi network engraved as one vector object, modules merged into outlines.

geometry.py   content, matrix (encoder of Stencil Studio, lent by plugin_api) and outlines, without Qt
dialog.py     settings and preview
build.py      arguments of the page and placement of the code in the editor
texts.py      translations
"""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build
from .texts import TEXTS


def _dialog(parent, layers, saved):
    from .dialog import QrCodeDialog   # Qt: at the first opening
    return QrCodeDialog(parent=parent, layers=layers, saved_settings=saved)


def _choice(page):
    return SimpleNamespace(params=page.params(), cut_layer=page.layer_id(), settings=page.settings())


PLUGIN = ToolPlugin("qrcode", "qrcode.title", "menu.tools.qrcode", "view-grid",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=80, texts=TEXTS, description="qrcode.description", help_page="aide/outil-code-qr/")
