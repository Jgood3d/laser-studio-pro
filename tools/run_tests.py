"""Lance la suite de tests comme « python -m unittest discover -s tests », puis liste les tests ignorés.

    QT_QPA_PLATFORM=offscreen python tools/run_tests.py [--strict] [--jobs N] [--pattern "test_library*.py"]

Les fichiers de tests sont répartis sur plusieurs processus (--jobs, par défaut le nombre de cœurs, 8 au plus),
chacun avec son dossier temporaire et ses dossiers XDG : deux fichiers lancés en même temps ne partagent ni
réglages ni fichiers. Un fichier qui échoue ou plante en parallèle est relancé seul : s'il passe, il est signalé
« instable en parallèle » sans faire échouer la suite. --jobs 1 garde l'ancien déroulé, en un seul processus.

Beaucoup de fichiers de tests s'ignorent quand un import échoue (dépendance facultative absente du poste) : sur
la CI, où tout est installé, un import cassé ferait donc passer ses tests pour « ignorés » sans que personne ne
le voie. Avec --strict (la CI), seul un test ignoré dont la raison commence par « environnement : » est permis
(système, matériel, fichier volontairement non livré) ; tout autre test ignoré fait échouer la suite.
"""
import argparse
import fnmatch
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
MAX_DEFAULT_JOBS = 8     # each process loads Qt (a few hundred MB): memory stays bounded


def load_fonts_first():
    """Polices embarquées enregistrées avant le premier test, comme au démarrage de l'application. Sinon, un test
    qui dessine du texte avant les autres fait passer le Rubik du système devant le nôtre (paquet
    google-rubik-fonts de Fedora, illisible par FreeType) : les textes en Rubik des tests suivants sont vides."""
    sys.path.insert(0, os.path.join(ROOT, "src"))
    try:
        from PyQt6.QtWidgets import QApplication
        from laser_studio.ui.app.qt_messages import install_qt_message_filters
        from laser_studio.ui.fonts import load_bundled_fonts
    except ImportError:          # without PyQt6, the Qt tests skip themselves
        return None
    install_qt_message_filters()     # same Qt messages discarded as in the application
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
    except ImportError:          # Compagnon dependencies absent: its tests are skipped
        return
    jobs.inhibit_sleep = lambda *args, **kwargs: NullInhibitor()


class _Result(unittest.TextTestResult):
    """Relâche Ctrl, Maj et Alt après chaque test : QTest.keyClick(…, Ctrl) n'envoie jamais le relâchement de Ctrl,
    et Qt le croirait enfoncé dans les tests suivants (un selectRow y devient un Ctrl+clic)."""

    def stopTest(self, test):
        super().stopTest(test)
        from PyQt6.QtCore import Qt               # Qt is already loaded by load_fonts_first
        from PyQt6.QtTest import QTest
        from PyQt6.QtWidgets import QApplication, QWidget
        if QApplication.keyboardModifiers() != Qt.KeyboardModifier.NoModifier:
            QTest.keyRelease(QWidget(), Qt.Key.Key_Control)   # the state follows the last keyboard event


def _worker_init(tmp_root):
    """Un processus de la suite : ses propres dossiers, puis la même mise en place que la suite en un processus."""
    global _APP, _TMP_ROOT
    _TMP_ROOT = tmp_root
    own = tempfile.mkdtemp(prefix="processus-", dir=tmp_root)
    for var, sub in (("XDG_CONFIG_HOME", "config"), ("XDG_DATA_HOME", "data"), ("TMPDIR", "tmp")):
        os.makedirs(os.path.join(own, sub))
        os.environ[var] = os.path.join(own, sub)
    tempfile.tempdir = os.environ["TMPDIR"]
    sys.path.insert(0, TESTS)
    _APP = load_fonts_first()


def _run_module(name):
    """Lance un fichier de tests ; renvoie de quoi faire le bilan (les objets test ne passent pas d'un processus
    à l'autre). Le fichier en cours est noté sur le disque : si le processus plante, on sait lequel c'était."""
    marker = os.path.join(_TMP_ROOT, f"en-cours-{os.getpid()}")
    with open(marker, "w", encoding="utf-8") as f:
        f.write(name)
    stream = io.StringIO()
    tests = unittest.defaultTestLoader.loadTestsFromName(name)
    result = unittest.TextTestRunner(stream=stream, resultclass=_Result).run(tests)
    os.remove(marker)
    report = stream.getvalue() if not result.wasSuccessful() else ""
    return (name, result.testsRun, len(result.failures), len(result.errors) + len(result.unexpectedSuccesses),
            [(test.id(), reason) for test, reason in result.skipped], report)


def _modules(pattern):
    """Fichiers de tests, les plus gros d'abord : les longs démarrent tôt et la fin n'attend pas un retardataire."""
    names = [f for f in os.listdir(TESTS) if fnmatch.fnmatch(f, pattern)]
    names.sort(key=lambda f: -os.path.getsize(os.path.join(TESTS, f)))
    return [f[:-3] for f in names]


def _running(tmp_root):
    """Fichiers qui étaient en cours dans un processus arrêté (repères laissés par _run_module), repères effacés."""
    names = set()
    for marker in (f for f in os.listdir(tmp_root) if f.startswith("en-cours-")):
        with open(os.path.join(tmp_root, marker), encoding="utf-8") as f:
            names.add(f.read())
        os.remove(os.path.join(tmp_root, marker))
    return names


def _pool_round(names, jobs, tmp_root):
    """Lance `names` sur `jobs` processus. Un plantage arrête tout le groupe : les fichiers qui étaient en cours
    sont mis de côté (« plantés ») et les autres repartent dans un groupe neuf. Renvoie (résultats, plantés)."""
    results, crashed, todo = {}, set(), set(names)
    while todo:
        pool = ProcessPoolExecutor(min(jobs, len(todo)), mp_context=get_context("spawn"),
                                   initializer=_worker_init, initargs=(tmp_root,))
        try:
            for future in as_completed([pool.submit(_run_module, name) for name in todo]):
                result = future.result()
                results[result[0]] = result
                todo.discard(result[0])
        except BrokenProcessPool:
            running = _running(tmp_root) & todo or set(todo)     # without a marker: crash at startup, everything counts
            crashed |= running
            todo -= running
        finally:
            pool.shutdown(cancel_futures=True)
    return results, crashed


def run_parallel(jobs, pattern):
    """(réussite, tests ignorés [(id, raison)]). Un fichier qui échoue ou plante en parallèle est relancé seul,
    dans un processus neuf : s'il passe, il est signalé « instable en parallèle » sans faire échouer la suite
    (souvent un test qui dépend du temps, ralenti par les autres processus) ; sinon c'est un vrai échec."""
    start = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="laser-studio-tests-") as tmp_root:
        results, crashed = _pool_round(_modules(pattern), jobs, tmp_root)
        suspects = sorted(crashed | {name for name, r in results.items() if r[2] or r[3]})
        unstable, broken = [], []
        for name in suspects:
            first = results.get(name)
            again, again_crashed = _pool_round([name], 1, tmp_root)
            if name in again_crashed:
                broken.append(name)
                print(f"\n===== {name} : plantage (processus arrêté net), seul aussi", flush=True)
                continue
            results[name] = again[name]
            if again[name][2] or again[name][3]:
                broken.append(name)
                print(f"\n===== {name}\n{again[name][5]}", flush=True)
            elif first is None:      # stopped along with another one's process, or a crash that does not reproduce
                print(f"\n===== {name} : en cours lors d'un plantage, passe seul", flush=True)
            else:
                unstable.append(name)
                print(f"\n===== {name} : instable en parallèle, passe seul\n{first[5]}", flush=True)
    total = sum(r[1] for r in results.values())
    skipped = [skip for r in results.values() for skip in r[4]]
    print(f"\nRan {total} tests in {time.monotonic() - start:.3f}s ({jobs} processus)\n")
    if unstable:
        print(f"Instables en parallèle (passent seuls, à rendre fiables) : {', '.join(unstable)}")
    status = "OK" if not broken else f"FAILED ({len(broken)} fichier(s) : {', '.join(broken)})"
    print(f"{status}{f' (skipped={len(skipped)})' if skipped else ''}")
    return not broken, skipped


def run_serial(pattern):
    app = load_fonts_first()     # noqa: F841 (kept until the end of the tests)
    suite = unittest.defaultTestLoader.discover(TESTS, pattern=pattern, top_level_dir=TESTS)
    result = unittest.TextTestRunner(resultclass=_Result).run(suite)
    return result.wasSuccessful(), [(test.id(), reason) for test, reason in result.skipped]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--strict", action="store_true", help="échoue sur tout test ignoré hors environnement")
    parser.add_argument("--jobs", type=int, default=min(os.cpu_count() or 1, MAX_DEFAULT_JOBS),
                        help="nombre de processus (1 : tout dans un seul)")
    parser.add_argument("--pattern", default="test*.py", help="seulement ces fichiers de tests (test*.py : tous)")
    args = parser.parse_args(argv)
    if not fnmatch.filter(os.listdir(TESTS), args.pattern):
        parser.error(f"aucun fichier de tests ne correspond à {args.pattern}")
    ok, skipped = run_serial(args.pattern) if args.jobs <= 1 else run_parallel(args.jobs, args.pattern)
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
