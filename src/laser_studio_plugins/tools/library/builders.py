"""Parametric models of the library: the SVG of a model computed from dimensions, without Qt.

An ordinary model is a fixed SVG file. A parametric model is also a folder of the library (its `info.json`, its
readme, its SVG at the default dimensions for the thumbnail), but its `info.json` carries in addition a
`parametric` block: the name of a generator of this module and the dimensions to offer in the sheet (label,
default value, minimum, maximum). The generator returns the SVG, which follows the usual convention (Cut /
Engrave layers, replaceable texts): all the rest (preview, texts, import) is that of the other models.

A model whose folder has a `drawing.json` is computed from this description instead (drawing.py), without Python of its
own. Its generator, if there is still one (bac-rangement), only serves the versions which cannot read the description.

A generator receives {key: value in mm} (all keys, already bounded by `parametric.resolve_values`) and returns
the text of the SVG. The SVGs provided in the folders are those of the default values (checked by
`tests/test_library_parametric.py`): after a change here or in a `drawing.json`, regenerate them with `python -m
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
from .drawing import FILE_NAME
from .formula import DrawingError, NewerToolError
from .horloge import HORLOGE_DEFAULTS, horloge_personnalisable
from .lampe_tele import LAMPE_TELE_DEFAULTS, lampe_tele_retro
from .marque_page import MARQUE_PAGE_DEFAULTS, marque_page
from .texts import TEXTS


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
            if os.path.isdir(os.path.dirname(path)) and not _is_described(os.path.dirname(path)):
                _write(path, build(DEFAULTS[name]))
                written.append(path)
    return written


def _write(path, content):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def _is_described(folder):
    return os.path.isfile(os.path.join(folder, FILE_NAME))


def regenerate_described_svgs(library_root):
    """Write the default SVG of each model described by a drawing.json, a new one included: a folder without SVG is not
    shown by the library.

    Args:
        library_root: folder of the library.

    Returns:
        The pair (files written, {folder of a wrong model: DrawingError}).
    """
    from . import catalog, parametric   # they import this module
    written, problems = [], {}
    for category in sorted(os.listdir(library_root)):
        for name in sorted(os.listdir(os.path.join(library_root, category))
                           if os.path.isdir(os.path.join(library_root, category)) else ()):
            folder = os.path.join(library_root, category, name)
            if not _is_described(folder):
                continue
            new = os.path.join(folder, name + ".svg")
            created = catalog.load_item(folder, category) is None
            if created:
                _write(new, "")
            item = catalog.load_item(folder, category)
            try:
                if item.blocked:
                    raise item.problem or NewerToolError(catalog.INFO_FILE)
                content = parametric.compute_svg(item)
            except DrawingError as e:
                problems[folder] = e
                if created:
                    os.unlink(new)
                continue
            _write(item.svg_path, content)
            written.append(item.svg_path)
    return written, problems


if __name__ == "__main__":
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(__file__), "..", "..", "..", "laser_studio", "resources", "library")
    files, wrong = regenerate_described_svgs(os.path.abspath(root))
    for file in regenerate_default_svgs(os.path.abspath(root)) + files:
        print(file)
    for model, problem in wrong.items():
        print(f"{model}: {TEXTS[f'library.drawing.err.{problem.code}']['fr'].format(detail=problem.detail)}")
    sys.exit(1 if wrong else 0)
