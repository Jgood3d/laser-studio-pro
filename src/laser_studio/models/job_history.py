"""Engraving history: one line per job sent to the engraver (date, real and estimated duration, outcome, G-Code
statistics, machine settings), in a JSON Lines file of the data folder. Used to keep useful traces and compare
the estimated duration with the real one.

    history = JobHistory()                 # historique-gravures.jsonl
    history.append({...})
    history.entries()                      # from oldest to most recent
"""
import csv
import json
import os

from PyQt6.QtCore import QObject, pyqtSignal

from laser_studio.core.debug_log import get_logger
from laser_studio.core.paths import get_autosave_dir

log = get_logger()

FILE_NAME = "historique-gravures.jsonl"

# Colonnes de l'export CSV, dans l'ordre (clés d'une entrée).
CSV_FIELDS = ("started_at", "result", "duration_s", "estimated_s", "lines", "acked_lines", "burn_mm",
              "travel_mm", "max_feed", "max_power", "bounds", "profile", "max_speed", "accel", "s_max", "laser_cmd")


def default_path():
    """Path of the history file.

    Returns:
        The file path.
    """
    return os.path.join(get_autosave_dir(), FILE_NAME)


class JobHistory(QObject):
    """`path`: history file. An unreadable line (file modified by hand) is ignored."""

    changed = pyqtSignal()

    def __init__(self, path=None, parent=None):
        super().__init__(parent)
        self.path = path or default_path()

    def append(self, entry):
        """Add an engraving at the end of the file (never rewritten entirely: nothing gets lost).

        Args:
            entry: dictionary describing the engraving.

        Returns:
            False if writing failed.
        """
        try:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        except OSError:
            log.warning("Historique des gravures : écriture impossible dans %s", self.path, exc_info=True)
            return False
        self.changed.emit()
        return True

    def entries(self):
        """Recorded engravings, from the oldest to the most recent.

        Returns:
            The list of entries, empty if the file cannot be read.
        """
        try:
            with open(self.path, encoding="utf-8") as f:
                lines = f.readlines()
        except FileNotFoundError:
            return []
        except OSError:
            log.warning("Historique des gravures : lecture impossible de %s", self.path, exc_info=True)
            return []
        out = []
        for line in lines:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict):
                out.append(entry)
        return out

    def clear(self):
        """Delete the history file."""
        try:
            os.remove(self.path)
        except FileNotFoundError:
            pass
        self.changed.emit()

    def export_csv(self, path):
        """Write the history as CSV (";" separator, readable by a French spreadsheet). OSError on failure.

        Args:
            path: CSV file to write.
        """
        with open(path, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=CSV_FIELDS, delimiter=";", extrasaction="ignore")
            writer.writeheader()
            for entry in self.entries():
                row = dict(entry)
                if isinstance(row.get("bounds"), list):
                    row["bounds"] = " ".join(str(v) for v in row["bounds"])
                writer.writerow(row)
