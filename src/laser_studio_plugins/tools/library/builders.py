"""Modèles paramétriques de la bibliothèque : le SVG d'un modèle calculé d'après des dimensions, sans Qt.

Un modèle ordinaire est un fichier SVG fixe. Un modèle paramétrique est aussi un dossier de la bibliothèque (son
`info.json`, son readme, son SVG aux dimensions par défaut pour la vignette), mais son `info.json` porte en plus
un bloc `parametric` : le nom d'un générateur de ce module et les dimensions à proposer dans la fiche (libellé,
valeur par défaut, minimum, maximum). Le générateur rend le SVG, qui suit la convention habituelle (calques Cut /
Engrave, textes remplaçables) : tout le reste (aperçu, textes, import) est celui des autres modèles.

Un générateur reçoit {clé: valeur en mm} (toutes les clés, déjà bornées par `parametric.resolve_values`) et rend
le texte du SVG. Les SVG fournis dans les dossiers sont ceux des valeurs par défaut (vérifié par
`tests/test_library_parametric.py`) : après un changement ici, les régénérer avec `python -m
laser_studio_plugins.tools.library.builders`.
"""
import os
import sys

from .arbre_de_vie import ARBRE_DEFAULTS, arbre_de_vie_personnalisable
from .banc_coffre import BANC_DEFAULTS, banc_coffre
from .bloc_note import NOTEPAD_DEFAULTS, notepad_holder_svg
from .boite_led import BOITE_LED_DEFAULTS, boite_led_svg
from .cadre_eclaire import CADRE_DEFAULTS, cadre_photo_10x15_eclaire
from .chevalet import CHEVALET_DEFAULTS, chevalet_photo
from .horloge import HORLOGE_DEFAULTS, horloge_personnalisable
from .lampe_tele import LAMPE_TELE_DEFAULTS, lampe_tele_retro


# Générateurs par nom (`parametric.builder` d'un info.json) et SVG par défaut qu'ils rendent.
BUILDERS = {
    "support-bloc-note-stylo": notepad_holder_svg,
    "cadre-photo-10x15-eclaire": cadre_photo_10x15_eclaire,
    "lampe-tele-retro": lampe_tele_retro,
    "chevalet-photo": chevalet_photo,
    "boite-lumineuse-led": boite_led_svg,
    "banc-coffre": banc_coffre,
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
    "horloge-personnalisable": HORLOGE_DEFAULTS,
    "arbre-de-vie-prenoms": ARBRE_DEFAULTS,
}


def regenerate_default_svgs(library_root):
    """Réécrit le SVG par défaut de chaque modèle paramétrique fourni (dossiers `library_root/*/<nom>/`)."""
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
