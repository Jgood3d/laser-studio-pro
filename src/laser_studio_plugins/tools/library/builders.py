"""Parametric models of the library: the SVG of a model computed from dimensions, without Qt.

An ordinary model is a fixed SVG file. A parametric model is also a folder of the library (its `info.json`, its
readme, its SVG at the default dimensions for the thumbnail), but its `info.json` carries in addition a
`parametric` block: the name of a generator of this module and the dimensions to offer in the sheet (label,
default value, minimum, maximum). The generator returns the SVG, which follows the usual convention (Cut /
Engrave layers, replaceable texts): all the rest (preview, texts, import) is that of the other models.

A generator receives {key: value in mm} (all keys, already bounded by `parametric.resolve_values`) and returns
the text of the SVG. The SVGs provided in the folders are those of the default values (checked by
`tests/test_library_parametric.py`): after a change here, regenerate them with `python -m
laser_studio_plugins.tools.library.builders`.
"""
import os
import sys

from .arbre_de_vie import ARBRE_DEFAULTS, arbre_de_vie_personnalisable
from .bac_rangement import BAC_DEFAULTS, bac_rangement
from .banc_coffre import BANC_DEFAULTS, banc_coffre
from .bloc_note import NOTEPAD_DEFAULTS, notepad_holder_svg
from .boite_led import BOITE_LED_DEFAULTS, boite_led_svg
from .cadre_eclaire import CADRE_DEFAULTS, cadre_photo_10x15_eclaire
from .chevalet import CHEVALET_DEFAULTS, chevalet_photo
from .horloge import HORLOGE_DEFAULTS, horloge_personnalisable
from .lampe_tele import LAMPE_TELE_DEFAULTS, lampe_tele_retro
from .marque_page import MARQUE_PAGE_DEFAULTS, marque_page


# Generators by name (`parametric.builder` of an info.json) and default SVG they return.
BUILDERS = {
    "support-bloc-note-stylo": notepad_holder_svg,
    "cadre-photo-10x15-eclaire": cadre_photo_10x15_eclaire,
    "lampe-tele-retro": lampe_tele_retro,
    "chevalet-photo": chevalet_photo,
    "boite-lumineuse-led": boite_led_svg,
    "banc-coffre": banc_coffre,
    "bac-rangement": bac_rangement,
    "marque-page-personnalisable": marque_page,
    "horloge-personnalisable": horloge_personnalisable,
    "arbre-de-vie-prenoms": arbre_de_vie_personnalisable,
}
DEFAULTS = {
    "support-bloc-note-stylo": NOTEPAD_DEFAULTS,
    "cadre-photo-10x15-eclaire": CADRE_DEFAULTS,
    "lampe-tele-retro": LAMPE_TELE_DEFAULTS,
    "chevalet-photo": CHEVALET_DEFAULTS,
    "boite-lumineuse-led": BOITE_LED_DEFAULTS,
    "banc-coffre": BANC_DEFAULTS,
    "bac-rangement": BAC_DEFAULTS,
    "marque-page-personnalisable": MARQUE_PAGE_DEFAULTS,
    "horloge-personnalisable": HORLOGE_DEFAULTS,
    "arbre-de-vie-prenoms": ARBRE_DEFAULTS,
}


def regenerate_default_svgs(library_root):
    """Rewrite the default SVG of each provided parametric model (folders `library_root/*/<name>/`).

    Args:
        library_root: folder of the library.

    Returns:
        The list of the files written.
    """
    written = []
    for name, build in BUILDERS.items():
        for category in sorted(os.listdir(library_root)):
            path = os.path.join(library_root, category, name, name + ".svg")
            if os.path.isdir(os.path.dirname(path)):
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(build(DEFAULTS[name]))
                written.append(path)
    return written


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "laser_studio", "resources", "library")
    for written in regenerate_default_svgs(os.path.abspath(root)):
        print(written)
