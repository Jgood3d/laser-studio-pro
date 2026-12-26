"""Bibliothèque : géométrie de chaque modèle, option par option (les autres options à leur valeur par défaut).

- une découpe est fermée (sinon la pièce ne se détache pas) ;
- un tracé garde moins de 32 767 segments (au-delà, Qt tronque le dessin : onglet « Fichier SVG » vide) ;
- pas de poussière de découpe (contour de moins de 0,3 mm, reste d'une vectorisation)."""
import os
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import support

try:
    from laser_studio.vector.svg_import import find_variant_groups
    from laser_studio.vector.svg_tree_import import import_library_svg
    from laser_studio_plugins.tools.library.catalog import load_catalog
except ImportError:  # PyQt6 manquant
    import_library_svg = None

LIBRARY = os.path.join(REPO, "src", "laser_studio", "resources", "library")
QT_PATH_LIMIT = 32767
DUST_MM = 0.3
CLOSED_TOLERANCE_MM = 0.05


def _leaves(objects):
    for obj in objects:
        children = getattr(obj, "children", None)
        if children:
            yield from _leaves(children)
        else:
            yield obj


def _option_sets(svg_path):
    """Options par défaut, puis chaque option de chaque groupe, une à la fois."""
    groups = find_variant_groups(svg_path)
    defaults = {g.key: g.default for g in groups}
    yield defaults
    for group in groups:
        for key, _name in group.options:
            if key != group.default:
                yield {**defaults, group.key: key}


@unittest.skipIf(import_library_svg is None, "PyQt6 non importable ici")
class LibraryGeometryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def test_cuts_are_closed_small_enough_for_qt_and_without_dust(self):
        items = [item for category in load_catalog([LIBRARY]) for item in category.items]
        self.assertGreater(len(items), 20)
        for item in items:
            step = 1 if support.EXHAUSTIVE else 5              # échantillon : une variante sur cinq, défauts compris
            for variants in list(_option_sets(item.svg_path))[::step]:
                objects = import_library_svg(item.svg_path, lambda role: role, 0.0, variants)
                for obj in _leaves(objects):
                    if getattr(obj, "kind", "") in ("raster", "text"):
                        continue
                    path = obj.world_path()
                    with self.subTest(model=item.key, options=variants, layer=obj.layer_id):
                        self.assertLess(path.elementCount(), QT_PATH_LIMIT)
                        if obj.layer_id != "cut":
                            continue
                        for polygon in path.toSubpathPolygons():
                            if polygon.count() < 2:
                                continue
                            gap = polygon.first() - polygon.last()
                            self.assertLess(abs(gap.x()) + abs(gap.y()), CLOSED_TOLERANCE_MM, "découpe ouverte")
                            box = polygon.boundingRect()
                            self.assertGreater(max(box.width(), box.height()), DUST_MM, "poussière")


if __name__ == "__main__":
    unittest.main()
