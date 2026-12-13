"""Modèles des catégories « Maison », « Naissance » et « Cadres photo » de la bibliothèque.

Vérifie les options, les champs de texte et les calques.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_library import LIBRARY, import_svg, read_model, roles, box   # noqa: E402

try:
    from PyQt6.QtWidgets import QApplication
    from laser_studio.vector.svg_import import find_variant_groups, find_texts
except ImportError:  # PyQt6 manquant
    find_variant_groups = None


def model(category, name):
    return os.path.join(LIBRARY, category, name, name + ".svg")


# modèle : (groupe d'options, options, champs de texte)
MODELS = {
    model("maison", "plaque-porte-chambre-enfant"): ("Motif", ["Étoiles", "Lune", "Nuage", "Cœur"], ["Prénom"]),
    model("maison", "numero-de-maison"): ("Forme", ["Rectangle arrondi", "Ovale", "Octogone"],
                                          ["Numéro", "Nom ou rue"]),
    model("naissance", "faire-part-naissance-carte"): (
        "Décor", ["Étoiles", "Nuages", "Lune"], ["Prénom", "Date", "Heure", "Poids", "Taille", "Ville"]),
    model("naissance", "faire-part-naissance-mobile"): ("Forme", ["Lune", "Ourson", "Nuage"], ["Prénom"]),
    model("naissance", "faire-part-naissance-multicouche"): (
        "Fenêtre", ["Étoile", "Cœur", "Nuage", "Ourson"], ["Prénom", "Date", "Heure", "Poids", "Taille", "Ville"]),
}
FORMATS = [f"{a} × {b} cm {o}" for a, b in ((10, 15), (13, 18), (15, 20)) for o in ("portrait", "paysage")]
MODELS.update({
    model("cadres", "cadre-photo-pied"): (
        "Format de la photo et bois", [f"{f}, bois {e} mm" for f in FORMATS for e in (3, 4, 5)], ["Prénom", "Date"]),
    model("cadres", "cadre-photo-deux-couches"): ("Format de la photo", FORMATS, ["Prénom", "Date"]),
    model("cadres", "cadre-photo-rond-coeur"): (
        "Forme et taille de la fenêtre",
        [f"{f} {d} cm" for f in ("Rond", "Cœur") for d in (8, 10, 13)], ["Prénom", "Date"]),
})


@unittest.skipIf(import_svg is None, "PyQt6 manquant")
class HomeAndBirthModelsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        from laser_studio.ui.fonts import load_bundled_fonts
        load_bundled_fonts()

    def test_options_and_texts(self):
        for path, (group_key, options, fields) in MODELS.items():
            (group,) = find_variant_groups(path)
            self.assertEqual((group.key, [o[0] for o in group.options], group.default),
                             (group_key, options, options[0]), path)
            for option in options:   # le prénom est proposé quelle que soit l'option
                keys = [f.key for f in find_texts(path, {group_key: option})]
                self.assertEqual(keys, fields, (path, option))

    def test_layers_and_name(self):
        for path, (group_key, options, _fields) in MODELS.items():
            for option in options:
                objects = read_model(path, variants={group_key: option}, texts={"Prénom": "Joséphine"})
                self.assertEqual(roles(objects), ["cut", "engrave"], (path, option))
                names = [o for o in objects if o.kind == "text"]
                self.assertIn("Joséphine" if "Prénom" in MODELS[path][2] else "12", [t.text for t in names])
                self.assertGreaterEqual(len([o for o in objects if o.layer_id == "cut"]), 1)

    def test_name_stays_inside_the_cut(self):
        """Le texte saisi par défaut reste dans la découpe (la pièce, ou la pièce du fond pour la carte
        multi-couches)."""
        for path, (group_key, options, _fields) in MODELS.items():
            for option in options:
                objects = read_model(path, variants={group_key: option})
                cut = box(objects, "cut")
                for text in (o for o in objects if o.kind == "text"):
                    rect = text.world_path().boundingRect()
                    self.assertTrue(cut.contains(rect), (path, option, text.text))


if __name__ == "__main__":
    unittest.main()
