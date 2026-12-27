"""Clean stop of a long computation running in a thread (without Qt).

The thread provides the question "should we stop?"; long loops call checkpoint() now and then, which raises
Cancelled if the answer is yes. Outside a cancellable block, checkpoint() does nothing: the same functions can be
called without any precaution from the interface, the Compagnon or the tests.

    with cancellable(thread.isInterruptionRequested):
        build_job_gcode(...)                      # raises Cancelled if a stop is requested
    for line in checked(lines): ...               # checkpoint() every few thousand lines
"""
import threading
from contextlib import contextmanager
from itertools import islice

_local = threading.local()


class Cancelled(Exception):
    """A stop of the computation was requested."""


@contextmanager
def cancellable(wanted):
    """Within this block and this thread, checkpoint() raises Cancelled as soon as `wanted()` is true.

    Args:
        wanted: function without arguments, true when the work must be abandoned.

    Yields:
        None, once, for the duration of the block.
    """
    _local.wanted = wanted
    try:
        yield
    finally:
        _local.wanted = None


def checkpoint():
    """Raise Cancelled if a stop is requested in this thread; no effect outside a cancellable block."""
    wanted = getattr(_local, "wanted", None)
    if wanted is not None and wanted():
        raise Cancelled


def checked(items, every=4096):
    """The items of `items`, with a checkpoint() every `every` items.

    Args:
        items: any iterable.
        every: number of items between two checkpoints.

    Yields:
        The items, unchanged and in order.
    """
    items = iter(items)
    while chunk := list(islice(items, every)):
        checkpoint()
        yield from chunk
