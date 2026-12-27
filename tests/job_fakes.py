"""Outils de test du JobController : boîtes de dialogue simulées et contrôleur
prêt à l'emploi, sans fenêtre."""
from contextlib import contextmanager

from laser_studio.controllers.job import JobController
from laser_studio.models.grbl import GrblConfig
from laser_studio.models.layers import LayersModel
from laser_studio.models.job_placement import JobPlacement
from laser_studio.models.machine import MachineConfig


class FakeDialogs:
    """Même interface que UserDialogs : enregistre les messages et répond à
    la place de l'utilisateur (`answer` pour confirm / ask_yes_no, `path`
    pour les choix de fichier)."""

    def __init__(self, answer=True, path="", text=None):
        self.answer, self.path, self.text = answer, path, text
        self.calls = []
        # Countdown before the engraving: durations requested, apart from `calls` (which keeps the questions);
        # countdown_answer False: the user cancels it.
        self.countdowns, self.countdown_answer = [], True

    def _record(self, kind, title, text):
        self.calls.append((kind, title, text))

    def info(self, title, text):
        self._record("info", title, text)

    def notify(self, text):
        self._record("notify", None, text)

    def countdown(self, seconds):
        self.countdowns.append(seconds)
        return self.countdown_answer

    def warning(self, title, text):
        self._record("warning", title, text)

    def error(self, title, text):
        self._record("error", title, text)

    def confirm(self, title, text):
        self._record("confirm", title, text)
        return self.answer

    def confirm_default_no(self, title, text):
        self._record("confirm_default_no", title, text)
        return self.answer

    def confirm_yes_no(self, title, text):
        self._record("confirm_yes_no", title, text)
        return self.answer

    def ask_save(self, title, text):
        """Renvoie `self.answer` (True, False ou None = annulé)."""
        self._record("ask_save", title, text)
        return self.answer

    def ask_text(self, title, label, text=""):
        self._record("ask_text", title, label)
        return self.text

    def ask_material(self, title, label, material_color, burn_color):
        """Renvoie (`self.text`, couleurs proposées), ou None si `self.text` est None (annulé)."""
        self._record("ask_material", title, label)
        return None if self.text is None else (self.text, material_color, burn_color)

    def ask_material_colors(self, title, material_color, burn_color, reset_colors):
        """Renvoie `self.colors` (None = annulé, "reset" = bouton Rétablir), sinon les couleurs proposées."""
        self._record("ask_material_colors", title, reset_colors)
        colors = getattr(self, "colors", (material_color, burn_color))
        return tuple(reset_colors) if colors == "reset" else colors

    def ask_lines(self, title, label, text=""):
        """Renvoie `self.lines` (None = annulé), sinon le texte proposé."""
        self._record("ask_lines", title, label)
        return getattr(self, "lines", text)

    def ask_number(self, title, label, value, minimum, maximum, decimals=1):
        """Renvoie `self.number` (None = annulé), sinon la valeur proposée."""
        self._record("ask_number", title, label)
        return getattr(self, "number", value)

    def ask_values(self, title, fields):
        """Renvoie `self.values` (None = annulé), sinon les valeurs proposées."""
        self._record("ask_values", title, None)
        return getattr(self, "values", [field[1] for field in fields])

    def ask_yes_no(self, title, text):
        self._record("ask_yes_no", title, text)
        return self.answer

    def ask_material_change(self, name, on_answer):
        """Répond tout de suite `self.answer` (la vraie fenêtre ne bloque rien et répond plus tard)."""
        self._record("ask_material_change", None, name)
        on_answer(self.answer)

    def choose(self, title, text, choices):
        """Renvoie `self.choice` (clé), sinon la première proposée."""
        self._record("choose", title, text)
        return getattr(self, "choice", choices[0][0])

    def save_file(self, title, default_name, file_filter):
        self._record("save_file", title, default_name)
        return self.path

    def open_file(self, title, file_filter):
        self._record("open_file", title, "")
        return self.path

    def open_folder(self, title):
        self._record("open_folder", title, "")
        return self.path

    def kinds(self):
        return [c[0] for c in self.calls]

    def last_text(self, kind):
        return [c[2] for c in self.calls if c[0] == kind][-1]


def geometry(**kw):
    g = {'width_mm': 40.0, 'height_mm': 30.0, 'origin_pos': "bottom_left", 'offset_x': 0.0, 'offset_y': 0.0}
    g.update(kw)
    return g


def _document(objects):
    """Document du dessin dont la liste d'objets est `objects` (partagée avec le test)."""
    from laser_studio.models.vector_document import VectorDocument
    document = VectorDocument()
    document.objects = objects
    return document


def make_job(objects=(), dialogs=None, geometry_kw=None):
    """(JobController, FakeDialogs) avec des modèles neufs ; `job.holder["objects"]` : les objets du dessin."""
    dialogs = dialogs or FakeDialogs()
    holder = {"objects": list(objects)}
    g = geometry(**(geometry_kw or {}))
    placement = JobPlacement()
    placement.update(width_mm=g["width_mm"], height_mm=g["height_mm"], origin=g["origin_pos"],
                     offset_x=g["offset_x"], offset_y=g["offset_y"])
    job = JobController(
        LayersModel(), GrblConfig(), MachineConfig(), placement, _document(holder["objects"]), dialogs)
    job.holder = holder
    return job, dialogs


def make_drawn_job(**kwargs):
    """Comme make_job, avec un carré de 10 mm sur le premier calque : un dessin vide n'est pas généré."""
    from laser_studio.models.vector_objects import ShapeObject
    job, dialogs = make_job(**kwargs)
    square = ShapeObject("Rectangle", 10, 10)
    square.layer_id = job.layers.layers[0].id
    job.holder["objects"].append(square)
    return job, dialogs


def memory_preferences(test, **initial):
    """Préférences en mémoire pendant le test `test` (rien d'écrit chez l'utilisateur) ; renvoie les
    magasins par fichier : stores["UIConfig"].values, stores["MachineConfig"].values…"""
    from laser_studio.core import preferences
    context = preferences.in_memory(**initial)
    stores = context.__enter__()
    test.addCleanup(context.__exit__, None, None, None)
    return stores


@contextmanager
def engraving_in_motion(connection, wait):
    """Graveur simulé de `connection` (MachineConnection) en mouvement à coup sûr pendant le bloc `with`, pour un
    arrêt d'urgence qui doit finir en alarme. Sinon, quand le thread d'envoi est retardé (machine chargée), le
    simulateur a fini ses mouvements au moment du reset : il est « Idle » et, comme GRBL, ne passe pas en alarme.
    Son horloge est arrêtée : l'envoi remplit le planificateur, qui ne se vide plus. `wait(condition)` : attente
    de la classe de test."""
    board = connection.usb.ser

    def moving():
        with board._lock:
            board._advance()
            return bool(board._planner)

    speed, board.speed = board.speed, 0.0
    try:
        wait(moving)
        yield
    finally:
        board.speed = speed


def start_memory_preferences(cls):
    """Préférences (et dossier de sauvegarde automatique) en mémoire pour toute une classe de tests : à appeler
    dans setUpClass, AVANT de construire la fenêtre. Changer XDG_CONFIG_HOME ne suffit pas : QSettings garde le dossier
    choisi à
    sa première utilisation dans le processus, et la fenêtre écrirait chez l'utilisateur."""
    import tempfile
    from unittest import mock
    from laser_studio.core import preferences
    context = preferences.in_memory()
    stores = context.__enter__()
    cls.addClassCleanup(context.__exit__, None, None, None)
    # Autosave into an empty folder: that of a Laser Studio open on this machine would bring up the
    # recovery question when the window is shown, which would wait for an answer forever.
    autosave = mock.patch("laser_studio.controllers.project.get_autosave_dir", return_value=tempfile.mkdtemp())
    autosave.start()
    cls.addClassCleanup(autosave.stop)
    cls.addClassCleanup(destroy_window, cls)          # before the real preferences come back (reverse order)
    return stores


def destroy_window(cls):
    """Détruit la fenêtre `cls.win` à la fin de la classe de tests. Laissée vivante jusqu'à la sortie de Python,
    PyQt6 la détruisait dans le désordre et Python plantait (segfault) une fois sur quinze environ sous
    Fedora 45 (Python 3.15), après des tests tous réussis. Pas de close() : il demanderait d'enregistrer."""
    win = cls.__dict__.get("win")
    if win is None:
        return
    from PyQt6.QtCore import QCoreApplication, QEvent
    win.deleteLater()
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    del cls.win
