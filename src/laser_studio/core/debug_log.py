"""Engraving debug log: launch, connection, job queue, G-Code sending and serial port.

Always active in memory (INFO level, last lines): the Aide › Journal de diagnostic (Help › Diagnostic log) window
shows it, to be copied for support (see journal_text).

Always written on disk, in the data folder (see get_autosave_dir): errors.log (warnings and errors of every logger,
1 MB, 3 old files kept) and crash_trace.log (Python stack of a fatal error, written by faulthandler, read back at the
next launch by take_previous_crash).

With the LASER_STUDIO_DEBUG=1 environment variable, in addition:
- console (stderr): INFO level (steps, errors, blockages);
- gravure_debug.log file of the data folder (see get_autosave_dir): DEBUG level, plus every line sent (TX) and
  every GRBL reply (RX).
"""
import collections
import faulthandler
import logging
import os
import platform
import re
import sys
from logging.handlers import RotatingFileHandler

from laser_common.grbl.journal import exchange_logger, hide_in_record, hide_private_data
from laser_studio.core.paths import get_autosave_dir

LOGGER_NAME = "laser_studio.gravure"
LOG_FILENAME = "gravure_debug.log"
ERROR_LOG_FILENAME = "errors.log"
ERROR_LOG_BYTES = 1_000_000
ERROR_LOG_BACKUPS = 3
CRASH_TRACE_FILENAME = "crash_trace.log"
PREVIOUS_CRASH_FILENAME = "crash_trace.previous.log"

# Plausible G-Code line: G/M/S/F/T/X/Y/Z… command, $ setting, or real-time character.
_GCODE_LINE_RE = re.compile(r'^(?:[GMSFTXYZIJKPNR][-+\d.]|\$|[?!~])', re.IGNORECASE)


def get_logger():
    """Logger of the engraving debug log, personal data hidden.

    Returns:
        The logger.
    """
    return exchange_logger(LOGGER_NAME)


# Lines kept in memory for the log window: a long session stays readable and light.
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
        except Exception:   # a malformed message must not bring down the caller
            self.handleError(record)

    def text(self):
        """The kept lines, one per line.

        Returns:
            The log text.
        """
        with self.lock:     # the serial port writes from other threads during the reading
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
    # Imported here: PyQt6 and the version are only used by the report, not by the tools without interface.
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


def error_report(trace):
    """Report to copy for the support after an error: the installation, then the error trace.

    Args:
        trace: text of the Python traceback (or of the faulthandler file).

    Returns:
        The report, personal data hidden.
    """
    return "\n".join(hide_private_data(startup_report() + ["", trace.rstrip()]))


_error_file = None


def install_error_file_log(folder=None):
    """Plug in the always active errors.log file (once only): warnings and errors of every logger, rotated.

    Args:
        folder: folder of the file, the data folder by default.

    Returns:
        The file handler, or None if the file cannot be written.
    """
    global _error_file
    if _error_file is not None:
        return _error_file
    path = os.path.join(folder or get_autosave_dir(), ERROR_LOG_FILENAME)
    try:
        handler = RotatingFileHandler(path, maxBytes=ERROR_LOG_BYTES, backupCount=ERROR_LOG_BACKUPS,
                                      encoding="utf-8")
    except OSError as e:
        get_logger().warning("Impossible d'écrire le journal %s : %s", path, e)
        return None
    handler.setLevel(logging.WARNING)
    handler.setFormatter(logging.Formatter("%(asctime)s [%(threadName)s] %(levelname)s %(name)s %(message)s"))
    handler.addFilter(hide_in_record)   # other loggers than get_logger() do not hide personal data themselves
    logging.getLogger().addHandler(handler)
    _error_file = handler
    return handler


_crash_file = None   # kept open for the whole process: faulthandler writes to it on a fatal error


def take_previous_crash(folder=None):
    """Text written by faulthandler at a fatal error of the previous launch; the file is then renamed
    crash_trace.previous.log, so the next launch does not report it again.

    Args:
        folder: folder of the file, the data folder by default.

    Returns:
        The text, personal data hidden (also in the renamed file), or "" if the previous launch ended without a fatal
        error.
    """
    path = os.path.join(folder or get_autosave_dir(), CRASH_TRACE_FILENAME)
    try:
        with open(path, encoding="utf-8", errors="replace") as file:
            text = hide_private_data(file.read().strip())
        if text:
            with open(os.path.join(os.path.dirname(path), PREVIOUS_CRASH_FILENAME), "w", encoding="utf-8") as file:
                file.write(text + "\n")
            os.remove(path)
    except OSError:
        return ""
    return text


def enable_crash_trace(folder=None):
    """Let faulthandler write the Python stack of a fatal error (segmentation fault…) to crash_trace.log.

    Args:
        folder: folder of the file, the data folder by default.

    Returns:
        The path of the file, or None if it cannot be written.
    """
    global _crash_file
    path = os.path.join(folder or get_autosave_dir(), CRASH_TRACE_FILENAME)
    # shortcut: a second instance empties the trace of the first one, and on Windows faulthandler may also write
    # non fatal exceptions there; use a file per process if a false or lost report is ever seen.
    try:
        crash_file = open(path, "w", encoding="utf-8")   # noqa: SIM115 - stays open until the process ends
    except OSError:
        return None
    faulthandler.enable(crash_file, all_threads=True)
    if _crash_file is not None:
        _crash_file.close()
    _crash_file = crash_file
    return path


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
    if _error_file is not None:     # no longer reached through the root logger
        logger.addHandler(_error_file)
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
