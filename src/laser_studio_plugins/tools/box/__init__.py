"""Finger jointed box."""
from types import SimpleNamespace

from laser_studio.plugin_api import ToolPlugin

from . import build
from .texts import TEXTS


def _dialog(parent, layers, bed_w, bed_h, saved):
    from .dialog import BoxGeneratorDialog   # Qt : à la première ouverture
    return BoxGeneratorDialog(parent, layers, bed_w, bed_h, saved)


def _choice(d):
    # « Importer » reprend la boîte de l'aperçu, déjà calculée, si elle est à jour
    return SimpleNamespace(params=d.params(), cut_layer=d.cut_layer_id(), engrave_layer=d.engrave_layer_id(),
                           decors=d.decors(), settings=d.settings(), result=d.preview_result())


PLUGIN = ToolPlugin("box", "ui.vector_box_generator", "menu.tools.box", "draw-cuboid",
                    dialog=_dialog, choice=_choice, request=build.request, build=build.build,
                    order=10, texts=TEXTS, short_title="box.short_title", description="box.description",
                    help_page="aide/outil-boite/")
