"""Lance la suite de tests comme « python -m unittest discover -s tests », puis liste les tests ignorés.

    QT_QPA_PLATFORM=offscreen python tools/run_tests.py [--strict]

Beaucoup de fichiers de tests s'ignorent quand un import échoue (dépendance facultative absente du poste) : sur
la CI, où tout est installé, un import cassé ferait donc passer ses tests pour « ignorés » sans que personne ne
le voie. Avec --strict (la CI), seul un test ignoré dont la raison commence par « environnement : » est permis
(système, matériel, fichier volontairement non livré) ; tout autre test ignoré fait échouer la suite.
"""
import argparse
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED_PREFIX = "environnement : "


def load_fonts_first():
    """Polices embarquées enregistrées avant le premier test, comme au démarrage de l'application. Sinon, un test
    qui dessine du texte avant les autres fait passer le Rubik du système devant le nôtre (paquet
    google-rubik-fonts de Fedora, illisible par FreeType) : les textes en Rubik des tests suivants sont vides."""
    sys.path.insert(0, os.path.join(ROOT, "src"))
    try:
        from PyQt6.QtWidgets import QApplication
        from laser_studio.ui.app.qt_messages import install_qt_message_filters
        from laser_studio.ui.fonts import load_bundled_fonts
    except ImportError:          # sans PyQt6, les tests de Qt s'ignorent d'eux-mêmes
        return None
    install_qt_message_filters()     # mêmes messages de Qt écartés que dans l'application
    no_sleep_blocking()
    app = QApplication.instance() or QApplication([])
    load_bundled_fonts()
    return app


def no_sleep_blocking():
    """Les gravures simulées des tests ne bloquent pas la mise en veille du poste : sur la CI, sans session, logind
    refuserait à chaque fois (« Failed to inhibit: Access denied »). Les tests de la mise en veille posent leur
    propre fabrique."""
    from laser_common.power import NullInhibitor
    from laser_studio.core import power
    power.set_inhibit_factory(lambda reason, keep_display=False: NullInhibitor())
    try:
        from laser_compagnon import jobs
    except ImportError:          # dépendances du Compagnon absentes : ses tests s'ignorent
        return
    jobs.inhibit_sleep = lambda *args, **kwargs: NullInhibitor()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--strict", action="store_true", help="échoue sur tout test ignoré hors environnement")
    args = parser.parse_args(argv)
    app = load_fonts_first()     # noqa: F841 (gardée jusqu'à la fin des tests)
    suite = unittest.defaultTestLoader.discover(os.path.join(ROOT, "tests"), top_level_dir=os.path.join(ROOT, "tests"))
    result = unittest.TextTestRunner().run(suite)
    refused = [(test, reason) for test, reason in result.skipped if not reason.startswith(ALLOWED_PREFIX)]
    for test, reason in result.skipped:
        print(f"ignoré : {test.id()} : {reason}")
    if not result.wasSuccessful():
        return 1
    if args.strict and refused:
        print(f"\n{len(refused)} test(s) ignoré(s) sans raison d'environnement : un import est sans doute cassé.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
