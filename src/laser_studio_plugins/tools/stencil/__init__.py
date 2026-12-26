"""Stencil Studio : une photo ou un dessin devient une plaque à découper.

La page vient de la sous-application `stencil_studio` (ui/qt/), paquet indépendant de LSP qui ne prend de
l'application que plugin_api et plugin_ui, comme un plugin : elle n'est pas recopiée ici. La version web
(menu « Stencil Studio ») reste à côté, hors des plugins.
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
