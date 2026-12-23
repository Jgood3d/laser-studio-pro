"""Liste des porte-clés à fabriquer : le modèle du tableau de la fenêtre, une ligne par prénom (ou par image en
mode image) avec son nombre d'exemplaires. Les réglages (police, bordure, anneau…) sont communs à toutes les lignes.

Reprend les préférences d'avant la liste : « text » (un prénom par ligne) et « image_path » (une seule image).
"""
import os

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, Qt

from laser_studio.plugin_api import tr

MAX_COPIES = 50              # exemplaires d'une ligne (l'ancien champ « × » allait jusque-là)
VALUE, COPIES = 0, 1         # colonnes


def split_lines(text):
    """Prénoms d'une liste collée ou d'un ancien réglage « text » : un par ligne, lignes vides ôtées."""
    return [line.strip() for line in (text or "").splitlines() if line.strip()]


def _copies(value):
    try:
        return min(max(int(value), 1), MAX_COPIES)
    except (TypeError, ValueError):
        return 1


def rows_from_settings(saved, source):
    """Lignes [[valeur, exemplaires]] de `source` (« text » : prénoms, « image » : chemins) lues dans les
    préférences ; sans liste enregistrée, reprend les anciennes clés « text » et « image_path »."""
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
    """Lignes du tableau : prénom (modifiable) ou image (nom du fichier, chemin en infobulle), et exemplaires."""

    def __init__(self, source, rows=(), parent=None):
        super().__init__(parent)
        self.source = source
        self._rows = [[value, _copies(copies)] for value, copies in rows]

    # -- lecture -------------------------------------------------------------------------------------------------
    def rows(self):
        """Copie des lignes [[valeur, exemplaires]], pour les préférences."""
        return [list(row) for row in self._rows]

    def entries(self):
        """[(valeur, exemplaires)] des lignes remplies : ce qui sera fabriqué."""
        return [(value, copies) for value, copies in self._rows if value]

    def total(self):
        """Nombre de porte-clés à fabriquer, exemplaires compris."""
        return sum(copies for _value, copies in self.entries())

    def value(self, row):
        return self._rows[row][0] if 0 <= row < len(self._rows) else ""

    # -- changements ---------------------------------------------------------------------------------------------
    def add(self, values, copies=1):
        """Ajoute une ligne par valeur, à la fin ; renvoie le numéro de la première."""
        first = len(self._rows)
        if values:
            self.beginInsertRows(QModelIndex(), first, first + len(values) - 1)
            self._rows += [[value, _copies(copies)] for value in values]
            self.endInsertRows()
        return first

    def remove(self, rows):
        for row in sorted(set(rows), reverse=True):
            if 0 <= row < len(self._rows):
                self.beginRemoveRows(QModelIndex(), row, row)
                del self._rows[row]
                self.endRemoveRows()

    def set_copies(self, row, copies):
        self.setData(self.index(row, COPIES), copies)

    # -- QAbstractTableModel -------------------------------------------------------------------------------------
    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self._rows)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else 2

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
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
        flags = super().flags(index)
        # Une image se choisit avec « Ajouter », pas en tapant son chemin
        if index.column() == COPIES or self.source == "text":
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        if orientation != Qt.Orientation.Horizontal or role != Qt.ItemDataRole.DisplayRole:
            return None
        if section == COPIES:
            return tr("keychain.list.copies")
        return tr("keychain.list.image" if self.source == "image" else "keychain.list.name")
