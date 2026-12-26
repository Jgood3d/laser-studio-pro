"""Engraving debug log: launch, connection, job queue, G-Code sending and serial port.

Always active in memory (INFO level, last lines): the Aide › Journal de diagnostic (Help › Diagnostic log) window
shows it, to be copied for support (see journal_text).

With the LASER_STUDIO_DEBUG=1 environment variable, in addition:
- console (stderr): INFO level (steps, errors, blockages);
- gravure_debug.log file of the data folder (see get_autosave_dir): DEBUG level, plus every line sent (TX) and
  every GRBL reply (RX).
"""
import collections
import logging
import os
import platform
import re
import sys

from laser_common.grbl.journal import exchange_logger, hide_private_data
from laser_studio.core.paths import get_autosave_dir

LOGGER_NAME = "laser_studio.gravure"
LOG_FILENAME = "gravure_debug.log"

# Ligne de G-Code plausible : commande G/M/S/F/T/X/Y/Z…, réglage $, ou caractère temps réel.
_GCODE_LINE_RE = re.compile(r'^(?:[GMSFTXYZIJKPNR][-+\d.]|\$|[?!~])', re.IGNORECASE)


def get_logger():
    """Logger of the engraving debug log, personal data hidden.

    Returns:
        The logger.
    """
    return exchange_logger(LOGGER_NAME)


# Lignes gardées en mémoire pour la fenêtre du journal : une longue séance reste lisible et légère.
MEMORY_LINES = 3000
_FORMAT = logging.Formatter("%(asctime)s.%(msecs)03d [%(threadName)s] %(levelname)s %(message)s", "%H:%M:%S")


class MemoryLogHandler(logging.Handler):
    """Keep the last lines of the log (INFO and above) for Aide › Journal de diagnostic (Help › Diagnostic log)."""

    def __init__(self, capacity=MEMORY_LINES):
        super().__init__(logging.INFO)
        self.lines = collections.deque(maxlen=capacity)
        self.setFormatter(_FORMAT)

    def emit(self, record):
        """Keep the formatted line of the record.

        Args:
            record: log record.
        """
        try:
            self.lines.append(self.format(record))
        except Exception:   # un message mal formé ne doit pas faire tomber l'appelant
            self.handleError(record)

    def text(self):
        """The kept lines, one per line.

        Returns:
            The log text.
        """
        with self.lock:     # le port série écrit depuis d'autres fils pendant la lecture
            return "\n".join(self.lines)


_memory = None


def install_memory_log():
    """Plug in the in memory log (once only) and let INFO messages through.

    Returns:
        The memory handler.
    """
    global _memory
    logger = get_logger()
    if _memory is None:
        _memory = MemoryLogHandler()
        logger.addHandler(_memory)
    if logger.level == logging.NOTSET or logger.level > logging.INFO:
        logger.setLevel(logging.INFO)
    return _memory


def journal_text():
    """Text of the diagnostic log: system and application, then the last messages.

    Returns:
        The text to show or copy.
    """
    lines = hide_private_data(startup_report())
    if _memory is not None:
        lines += ["", _memory.text()]
    return "\n".join(lines)


def startup_report():
    """Lines describing the installation: version, system, Python and Qt, folders, options.

    Returns:
        The lines of the report.
    """
    # Importés ici : PyQt6 et la version ne servent qu'au rapport, pas aux outils sans interface.
    from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR, QLocale
    from laser_studio.core.version import APP_VERSION
    from laser_studio.core.paths import get_app_dir
    from laser_studio.i18n import tr
    flags = [name for name in ("LASER_STUDIO_DEBUG", "LASER_STUDIO_SIMULATION", "NOWARNING")
             if os.environ.get(name, "") not in ("", "0")]
    return [
        f"Laser Studio Pro {APP_VERSION}",
        tr("diagnostic.system").format(value=f"{platform.platform()} ({platform.machine()})"),
        f"Python {platform.python_version()}, Qt {QT_VERSION_STR}, PyQt {PYQT_VERSION_STR}",
        tr("diagnostic.package").format(
            value=tr("diagnostic.package_frozen" if getattr(sys, "frozen", False) else "diagnostic.package_sources")),
        tr("diagnostic.program").format(value=get_app_dir()),
        tr("diagnostic.data").format(value=get_autosave_dir()),
        tr("diagnostic.system_language").format(value=QLocale.system().name()),
        tr("diagnostic.options").format(value=", ".join(flags) or tr("diagnostic.no_option")),
    ]


def setup_debug_logging():
    """Plug in the in memory log, and the detailed file if LASER_STUDIO_DEBUG is set. Return the path of the log file,
    or None if debugging is disabled.

    Returns:
        The path of the log file, or None.
    """
    logger = get_logger()
    install_memory_log()
    if os.environ.get("LASER_STUDIO_DEBUG", "") in ("", "0"):
        return None
    if any(not isinstance(h, MemoryLogHandler) for h in logger.handlers):
        return getattr(logger, "_debug_log_path", None)
    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    fmt = _FORMAT
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(fmt)
    logger.addHandler(console)
    path = os.path.join(get_autosave_dir(), LOG_FILENAME)
    try:
        file_handler = logging.FileHandler(path, mode="w", encoding="utf-8")
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(fmt)
        logger.addHandler(file_handler)
        logger._debug_log_path = path
    except OSError as e:
        logger.warning("Impossible d'écrire le journal %s : %s", path, e)
        path = None
    logger.info("Débogage gravure actif, journal détaillé : %s", path)
    return path


def describe_gcode(text, sample=5):
    """Summary of a G-Code for the log: number of lines sent, first lines, and lines that do not look like G-Code
    (e.g. console messages copied with it).

    Args:
        text: G-Code.
        sample: number of first lines to keep.

    Returns:
        The counts of lines and characters, the first lines, and up to 20 suspects as (number, text).
    """
    lines = [item.strip() for item in text.split("\n") if item.strip() and not item.startswith(";")]
    suspects = [(i + 1, line) for i, line in enumerate(lines) if not _GCODE_LINE_RE.match(line)]
    return {
        "lines": len(lines),
        "chars": len(text),
        "first": lines[:sample],
        "suspects": suspects[:20],
        "suspect_count": len(suspects),
    }


def log_gcode_summary(logger, label, text):
    """Log the summary of the G-Code `text` (see describe_gcode), prefixed with `label`.

    Args:
        logger: logger to write to.
        label: prefix of the messages.
        text: G-Code to summarise.
    """
    info = describe_gcode(text)
    logger.info("%s : %d lignes à envoyer (%d caractères)", label, info["lines"], info["chars"])
    logger.debug("%s : premières lignes %r", label, info["first"])
    if info["suspect_count"]:
        logger.warning("%s : %d ligne(s) qui ne ressemblent pas à du G-Code, non envoyées "
                       "à GRBL (n° de ligne, texte) : %r", label, info["suspect_count"], info["suspects"])
