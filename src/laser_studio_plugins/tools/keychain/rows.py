"""List of the keychains to make: the model of the table of the window, one row per name (or per image in image
mode) with its number of copies. The settings (font, border, ring…) are common to all rows.

Takes over the preferences from before the list: "text" (one name per line) and "image_path" (a single image).
"""
import os

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt

from laser_studio.plugin_api import tr

MAX_COPIES = 50              # exemplaires d'une ligne (l'ancien champ « × » allait jusque-là)
VALUE, COPIES = 0, 1         # colonnes


def split_lines(text):
    """Names of a pasted list or of an old "text" setting: one per line, empty lines removed.

    Args:
        text: text of several lines, or None.

    Returns:
        The list of stripped non empty lines.
    """
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def _copies(value):
    try:
        return min(max(int(value), 1), MAX_COPIES)
    except (TypeError, ValueError):
        return 1


def rows_from_settings(saved, source):
    """Rows [[value, copies]] of `source` ("text": names, "image": paths) read from the preferences; without a saved
    list, takes the old keys "text" and "image_path".

    Args:
        saved: saved settings.
        source: "text" or "image".

    Returns:
        A list of [value, copies] rows.
    """
    key = "names" if source == "text" else "images"
    stored = saved.get(key)
    if isinstance(stored, list):
        # Préférences écrites à la main ou abîmées : une ligne illisible est ignorée, pas une erreur
        return [[str(row[0]).strip(), _copies(row[1])] for row in stored
                if isinstance(row, (list, tuple)) and len(row) == 2 and str(row[0]).strip()]
    if source == "text":
        return [[name, 1] for name in split_lines(saved.get("text", ""))]
    path = str(saved.get("image_path", "") or "").strip()
    return [[path, 1]] if path else []


class KeychainRows(QAbstractTableModel):
    """Rows of the table: name (editable) or image (file name, path as tooltip), and copies."""

    def __init__(self, source, rows=(), parent=None):
        super().__init__(parent)
        self.source = source
        self._rows = [[value, _copies(copies)] for value, copies in rows]

    # -- lecture -------------------------------------------------------------------------------------------------
    def rows(self):
        """Copy of the rows [[value, copies]], for the preferences.

        Returns:
            A list of [value, copies].
        """
        return [list(row) for row in self._rows]

    def entries(self):
        """[(value, copies)] of the filled rows: what will be made.

        Returns:
            The list of (value, copies).
        """
        return [(value, copies) for value, copies in self._rows if value]

    def total(self):
        """Number of keychains to make, copies included.

        Returns:
            The number of keychains.
        """
        return sum(copies for _value, copies in self.entries())

    def value(self, row):
        """Value of the row, "" outside the list.

        Args:
            row: row number.

        Returns:
            The name or image path.
        """
        return self._rows[row][0] if 0 <= row < len(self._rows) else ""

    # -- changements ---------------------------------------------------------------------------------------------
    def add(self, values, copies=1):
        """Add one row per value, at the end; returns the number of the first one.

        Args:
            values: names or image paths.
            copies: copies of each new row.

        Returns:
            The number of the first added row.
        """
        first = len(self._rows)
        if values:
            self.beginInsertRows(QModelIndex(), first, first + len(values) - 1)
            self._rows += [[value, _copies(copies)] for value in values]
            self.endInsertRows()
        return first

    def remove(self, rows):
        """Remove the given rows.

        Args:
            rows: row numbers, those outside the list are ignored.
        """
        for row in sorted(set(rows), reverse=True):
            if 0 <= row < len(self._rows):
                self.beginRemoveRows(QModelIndex(), row, row)
                del self._rows[row]
                self.endRemoveRows()

    def set_copies(self, row, copies):
        """Set the number of copies of a row.

        Args:
            row: row number.
            copies: number of copies.
        """
        self.setData(self.index(row, COPIES), copies)

    # -- QAbstractTableModel -------------------------------------------------------------------------------------
    def rowCount(self, parent=None):
        """Number of rows.

        Args:
            parent: Qt parent index.

        Returns:
            The number of rows, 0 under a valid parent.
        """
        return 0 if parent is not None and parent.isValid() else len(self._rows)

    def columnCount(self, parent=None):
        """Two columns: value and copies.

        Args:
            parent: Qt parent index.

        Returns:
            2, or 0 under a valid parent.
        """
        return 0 if parent is not None and parent.isValid() else 2

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        """Value shown in a cell.

        Args:
            index: cell.
            role: Qt data role.

        Returns:
            The value for this role, or None.
        """
        if not index.isValid():
            return None
        value, copies = self._rows[index.row()]
        if index.column() == COPIES:
            if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
                return copies
            if role == Qt.ItemDataRole.TextAlignmentRole:
                return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
            return None
        image = self.source == "image"
        if role == Qt.ItemDataRole.DisplayRole:
            return os.path.basename(value) if image else value
        if role == Qt.ItemDataRole.EditRole or (image and role == Qt.ItemDataRole.ToolTipRole):
            return value
        return None

    def setData(self, index, value, role=Qt.ItemDataRole.EditRole):
        """Store the value typed in a cell.

        Args:
            index: cell.
            value: typed value.
            role: only `EditRole` is stored.

        Returns:
            True if the cell changed.
        """
        if not index.isValid() or role != Qt.ItemDataRole.EditRole:
            return False
        row = self._rows[index.row()]
        new = _copies(value) if index.column() == COPIES else str(value).strip()
        if new == row[index.column()]:
            return False
        row[index.column()] = new
        self.dataChanged.emit(index, index)
        return True

    def flags(self, index):
        """Copies are editable, and the names; not the image paths.

        Args:
            index: cell.

        Returns:
            The item flags.
        """
        flags = super().flags(index)
        # Une image se choisit avec « Ajouter », pas en tapant son chemin
        if index.column() == COPIES or self.source == "text":
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        """Column titles.

        Args:
            section: column number.
            orientation: header orientation.
            role: Qt data role.

        Returns:
            The column title, or None.
        """
        if orientation != Qt.Orientation.Horizontal or role != Qt.ItemDataRole.DisplayRole:
            return None
        if section == COPIES:
            return tr("keychain.list.copies")
        return tr("keychain.list.image" if self.source == "image" else "keychain.list.name")
