"""Safe writing of data files (autosave, job queue...): atomic, and in the background so that the interface does not
freeze.
"""
import collections
import json
import os
import threading
import time


def atomic_write_text(path, text, encoding="utf-8"):
    """Write `text` to `path` atomically: the content is first written and flushed to disk in a neighbouring ".tmp"
    file, then that file REPLACES the old one in a single step (os.replace). A crash, a power cut or a full disk
    during the write therefore leaves the old file intact instead of a truncated one — valuable for the autosave
    and the job queue, whose very purpose is to recover from an incident.

    Args:
        path: file to write, as a string.
        text: whole new content.
        encoding: encoding of the file.
    """
    tmp_path = path + ".tmp"
    try:
        with open(tmp_path, "w", encoding=encoding) as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise


def atomic_write_json(path, data, **dump_kwargs):
    """Serialize `data` to JSON then write it atomically (see atomic_write_text). Serialization happens BEFORE any
    write: non serializable data therefore never touches the existing file.

    Args:
        path: file to write, as a string.
        data: JSON serializable value.
        **dump_kwargs: passed to `json.dumps`.
    """
    atomic_write_text(path, json.dumps(data, **dump_kwargs))


# Éléments mis en forme d'un coup par json_pieces, et rythme de background_json (s) : travail, puis pause.
PIECE_ITEMS = 1000
WORK_S, PAUSE_S = 0.004, 0.004


def json_pieces(value):
    """The text of json.dumps(value), in small pieces: json.dumps holds the Python lock from start to end, and would
    freeze the interface even from a thread. A value may be a function without arguments, called here (value that
    takes long to compute).

    Args:
        value: JSON serializable value, or a function without arguments returning one.

    Yields:
        Strings which, joined, form the JSON text.
    """
    if callable(value):
        value = value()
    if isinstance(value, dict) and all(isinstance(key, str) for key in value):
        yield "{"
        for i, (key, item) in enumerate(list(value.items())):
            yield (", " if i else "") + json.dumps(key) + ": "
            yield from json_pieces(item)
        yield "}"
    elif isinstance(value, (list, tuple)):
        yield "["
        comma, small = "", []
        for item in value:
            if callable(item) or isinstance(item, dict) or isinstance(item, (list, tuple)) and len(item) > 8:
                if small:
                    yield comma + json.dumps(small)[1:-1]
                    comma, small = ", ", []
                yield comma
                yield from json_pieces(item)
                comma = ", "
            else:
                small.append(item)
                if len(small) == PIECE_ITEMS:
                    yield comma + json.dumps(small)[1:-1]
                    comma, small = ", ", []
        if small:
            yield comma + json.dumps(small)[1:-1]
        yield "]"
    else:
        yield json.dumps(value)


def background_json(value):
    """The text of json.dumps(value), for a background thread: it works in small pieces and pauses, to leave the
    Python lock to the interface. The time spent waiting for that lock does not count.

    Args:
        value: as for `json_pieces`.

    Returns:
        The whole JSON text.
    """
    pieces, start = [], time.thread_time()
    for piece in json_pieces(value):
        pieces.append(piece)
        if time.thread_time() - start > WORK_S:
            time.sleep(PAUSE_S)
            start = time.thread_time()
    return "".join(pieces)


class BackgroundFileWriter:
    """Write data files (autosave, job queue...) in a separate thread, one at a time, so that the interface never
    freezes: formatting the content (PNG encoding, JSON) AND writing to disk both happen off the interface thread.
    Measured: ~0.6 s for a 3000 px image, ~1.3 s at 5000 px, up to ~0.4 s on each change of a 60 MB queue.

    - submit(path, produce): `produce()` (called IN the thread) returns the text to write. If several requests
      arrive for the same path before the first one starts, only the last one is written.
    - The write is atomic (".tmp" file then os.replace).
    - discard(path): cancels the pending write, invalidates the running one and deletes the file (e.g. an autosave
      made useless by a save).
    - wait_idle(timeout): waits for the writes to finish (to call on closing).
    - pop_error(path): returns (once) the last write error.
    """

    def __init__(self):
        self._cond = threading.Condition()
        self._pending = collections.OrderedDict()   # chemin -> (produce, génération)
        self._generation = {}                       # chemin -> compteur d'annulations
        self._errors = {}
        self._busy = False
        self._running = False

    def submit(self, path, produce):
        """Request the writing of `path`; `produce()`, called in the writing thread, returns the text. Replaces a
        pending request on the same path.

        Args:
            path: file to write.
            produce: function without arguments returning the text of the file.
        """
        with self._cond:
            self._pending[path] = (produce, self._generation.get(path, 0))
            if not self._running:
                self._running = True
                threading.Thread(target=self._run, daemon=True, name="BackgroundFileWriter").start()
            self._cond.notify_all()

    def discard(self, path):
        """Cancel the writes of `path` (pending or running) and delete the file.

        Args:
            path: file whose writes are cancelled, then deleted.
        """
        with self._cond:
            self._generation[path] = self._generation.get(path, 0) + 1
            self._pending.pop(path, None)
            self._errors.pop(path, None)
            # Sous le verrou : l'écrivain ne remplace le fichier que sous ce même
            # verrou, donc aucune écriture annulée ne peut le recréer après coup.
            try:
                os.remove(path)
            except OSError:
                pass

    def wait_idle(self, timeout=None):
        """Wait for the writes to finish; false if `timeout` (seconds) expires first.

        Args:
            timeout: longest wait in seconds, None to wait without limit.

        Returns:
            True if every write is finished, False if the timeout expired.
        """
        with self._cond:
            return self._cond.wait_for(lambda: not self._pending and not self._busy, timeout)

    def pop_error(self, path):
        """Last write error of `path`, then forget it; None if there is none.

        Args:
            path: file concerned.

        Returns:
            The last write error, None if there is none.
        """
        with self._cond:
            return self._errors.pop(path, None)

    def _run(self):
        while True:
            with self._cond:
                if not self._pending:
                    self._running = False
                    self._busy = False
                    self._cond.notify_all()
                    return
                path, (produce, generation) = self._pending.popitem(last=False)
                self._busy = True
            tmp_path = path + ".tmp"
            try:
                text = produce()
                with open(tmp_path, "w", encoding="utf-8") as f:
                    f.write(text)
                    f.flush()
                    os.fsync(f.fileno())
                with self._cond:
                    if self._generation.get(path, 0) == generation:
                        os.replace(tmp_path, path)
                    else:
                        os.remove(tmp_path)   # annulé pendant l'écriture
            except BaseException as exc:  # ne jamais tuer le thread : la sauvegarde suivante doit rester possible
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
                with self._cond:
                    self._errors[path] = exc
            finally:
                with self._cond:
                    self._busy = False
                    self._cond.notify_all()


_BACKGROUND_WRITER = BackgroundFileWriter()


def get_background_writer():
    """Background file writer shared by the whole application.

    Returns:
        The shared `BackgroundFileWriter`.
    """
    return _BACKGROUND_WRITER
