"""Stencil Studio: a photo or a drawing becomes a plate to cut.

The page comes from the `stencil_studio` sub-application (ui/qt/), a package independent from LSP which only
takes plugin_api and plugin_ui from the application, like a plugin: it is not copied here. The web version
("Stencil Studio" menu) stays beside, outside the plugins.
"""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build
from .texts import TEXTS


def _dialog(parent, saved, picture=None):
    from stencil_studio.ui.qt import StencilPage   # OpenCV et calcul du Studio : à la première ouverture
    return StencilPage(parent, saved=saved, canvas_picture=picture)


def _choice(page):
    return SimpleNamespace(path=page.export_path, settings=page.settings())


PLUGIN = ToolPlugin("stencil", "stencil.title", "menu.tools.stencil", "applications-graphics",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=70, texts=TEXTS, description="stencil.description", help_page="aide/outil-stencil/")
