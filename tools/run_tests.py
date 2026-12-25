"""Lance la suite de tests comme « python -m unittest discover -s tests », puis liste les tests ignorés.

    QT_QPA_PLATFORM=offscreen python tools/run_tests.py [--strict] [--jobs N]

Les fichiers de tests sont répartis sur plusieurs processus (--jobs, par défaut le nombre de cœurs, 8 au plus),
chacun avec son dossier temporaire et ses dossiers XDG : deux fichiers lancés en même temps ne partagent ni
réglages ni fichiers. --jobs 1 garde l'ancien déroulé, en un seul processus.

Beaucoup de fichiers de tests s'ignorent quand un import échoue (dépendance facultative absente du poste) : sur
la CI, où tout est installé, un import cassé ferait donc passer ses tests pour « ignorés » sans que personne ne
le voie. Avec --strict (la CI), seul un test ignoré dont la raison commence par « environnement : » est permis
(système, matériel, fichier volontairement non livré) ; tout autre test ignoré fait échouer la suite.
"""
import argparse
import io
import os
import sys
import tempfile
import time
import unittest
from concurrent.futures import ProcessPoolExecutor, as_completed
from concurrent.futures.process import BrokenProcessPool
from multiprocessing import get_context

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ALLOWED_PREFIX = "environnement : "
TESTS = os.path.join(ROOT, "tests")
MAX_DEFAULT_JOBS = 8     # chaque processus charge Qt (quelques centaines de Mo) : la mémoire reste bornée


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


def _worker_init(tmp_root):
    """Un processus de la suite : ses propres dossiers, puis la même mise en place que la suite en un processus."""
    own = tempfile.mkdtemp(prefix="processus-", dir=tmp_root)
    for var, sub in (("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"), ("TMPDIR", "tmp")):
        os.makedirs(os.path.join(own, sub))
        os.environ[var] = os.path.join(own, sub)
    tempfile.tempdir = os.environ["TMPDIR"]
    sys.path.insert(0, TESTS)
    global _APP
    _APP = load_fonts_first()


def _run_module(name):
    """Lance un fichier de tests ; renvoie de quoi faire le bilan (les objets test ne passent pas d'un processus
    à l'autre)."""
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream).run(unittest.defaultTestLoader.loadTestsFromName(name))
    report = stream.getvalue() if not result.wasSuccessful() else ""
    return (name, result.testsRun, len(result.failures), len(result.errors) + len(result.unexpectedSuccesses),
            [(test.id(), reason) for test, reason in result.skipped], report)


def _modules():
    """Fichiers de tests, les plus gros d'abord : les longs démarrent tôt et la fin n'attend pas un retardataire."""
    names = [f for f in os.listdir(TESTS) if f.startswith("test") and f.endswith(".py")]
    names.sort(key=lambda f: -os.path.getsize(os.path.join(TESTS, f)))
    return [f[:-3] for f in names]


def run_parallel(jobs):
    """(nombre de tests, réussite, tests ignorés [(id, raison)]) ; les erreurs sont écrites au fil de l'eau."""
    start, total, failures, errors, skipped = time.monotonic(), 0, 0, 0, []
    pending = set(_modules())
    with tempfile.TemporaryDirectory(prefix="laser-studio-tests-") as tmp_root:
        pool = ProcessPoolExecutor(jobs, mp_context=get_context("spawn"), initializer=_worker_init,
                                   initargs=(tmp_root,))
        try:
            futures = [pool.submit(_run_module, name) for name in pending]
            for future in as_completed(futures):
                name, count, failed, errored, skips, report = future.result()
                pending.discard(name)
                total, failures, errors = total + count, failures + failed, errors + errored
                skipped += skips
                if report:
                    print(f"\n===== {name}\n{report}", flush=True)
        except BrokenProcessPool:
            # un plantage (segfault) emporte son processus et arrête la répartition
            print(f"\nUn processus de test s'est arrêté net (plantage). Fichiers pas terminés : "
                  f"{', '.join(sorted(pending))}.\nPour trouver le coupable : tools/run_tests.py --jobs 1", flush=True)
            errors += 1
        finally:
            pool.shutdown(cancel_futures=True)
    print(f"\nRan {total} tests in {time.monotonic() - start:.3f}s ({jobs} processus)\n")
    status = "OK" if not failures and not errors else f"FAILED (failures={failures}, errors={errors})"
    print(f"{status}{f' (skipped={len(skipped)})' if skipped else ''}")
    return not failures and not errors, skipped


def run_serial():
    app = load_fonts_first()     # noqa: F841 (gardée jusqu'à la fin des tests)
    suite = unittest.defaultTestLoader.discover(TESTS, top_level_dir=TESTS)
    result = unittest.TextTestRunner().run(suite)
    return result.wasSuccessful(), [(test.id(), reason) for test, reason in result.skipped]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--strict", action="store_true", help="échoue sur tout test ignoré hors environnement")
    parser.add_argument("--jobs", type=int, default=min(os.cpu_count() or 1, MAX_DEFAULT_JOBS),
                        help="nombre de processus (1 : tout dans un seul)")
    args = parser.parse_args(argv)
    ok, skipped = run_serial() if args.jobs <= 1 else run_parallel(args.jobs)
    refused = [(test, reason) for test, reason in skipped if not reason.startswith(ALLOWED_PREFIX)]
    for test, reason in skipped:
        print(f"ignoré : {test} : {reason}")
    if not ok:
        return 1
    if args.strict and refused:
        print(f"\n{len(refused)} test(s) ignoré(s) sans raison d'environnement : un import est sans doute cassé.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
