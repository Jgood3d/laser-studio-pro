"""Mail merge: reading a list of first names from a CSV (or text) file, without Qt.

A file by line or by columns, with or without a header line, separated by ";" "," tab or "|", saved in UTF-8
(with or without BOM) or Windows-1252: what Excel, LibreOffice, Google Sheets and a plain Notepad produce.
`extract_names` returns the list of texts, one line per copy, which the series duplication and the generators
(keychain, coaster, ornaments) read like their "one first name per line" field.
"""
import csv
import io
import re
import unicodedata

MAX_NAMES = 500                    # comme serial_duplicate.MAX_COPIES
_DELIMITERS = ";,\t|"
HEADER_WORDS = {
    "prenom", "prenoms", "nom", "noms", "name", "names", "firstname", "first name", "given name", "vorname",
    "nombre", "nombres", "texte", "text", "label", "titre", "title", "gravure", "personnalisation",
}
FIRST_NAME_WORDS = {"prenom", "prenoms", "firstname", "first name", "given name", "vorname", "nombre", "name", "names"}
_CONTROL = re.compile(r"[\u0000-\u001f\u007f\u200b\u200c\u200d\u2060\ufeff]")


def decode_bytes(raw):
    """Text of a file: UTF-8 (BOM included), otherwise Windows-1252, otherwise Latin-1 (which accepts everything).

    Args:
        raw: file content.

    Returns:
        The text.
    """
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def _fold(text):
    """Lowercase without accents: "Prénom" -> "prenom"."""
    text = unicodedata.normalize("NFD", str(text).strip().casefold())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def guess_delimiter(text):
    """Separator of the text: that of the csv Sniffer, otherwise the one that comes up most often in the first line,
    otherwise None (a single column).

    Args:
        text: CSV text.

    Returns:
        The separator, or None.
    """
    sample = text[:4096]
    try:
        found = csv.Sniffer().sniff(sample, delimiters=_DELIMITERS).delimiter
        if found in _DELIMITERS:
            return found
    except csv.Error:
        pass
    first = sample.splitlines()[0] if sample.strip() else ""
    counts = {d: first.count(d) for d in _DELIMITERS}
    best = max(counts, key=counts.get)
    return best if counts[best] else None


def parse_table(text):
    """Lines of the file, each a list of cells (spaces removed). Entirely empty lines are ignored.

    Args:
        text: CSV text.

    Returns:
        List of rows.
    """
    delimiter = guess_delimiter(text)
    if delimiter is None:
        rows = [[line] for line in text.splitlines()]
    else:
        rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    rows = [[cell.strip() for cell in row] for row in rows]
    return [row for row in rows if any(row)]


def looks_like_header(rows):
    """True if the first line looks like a header ("Prénom", "Name"… in one of its cells).

    Args:
        rows: table from `parse_table`.

    Returns:
        True for a header.
    """
    return bool(rows) and any(_fold(cell) in HEADER_WORDS for cell in rows[0])


def column_labels(rows, has_header, count=None):
    """Column labels: the header if there is one, otherwise "1", "2"…

    Args:
        rows: table.
        has_header: the first row is a header.
        count: number of columns, None for the widest row.

    Returns:
        One label per column.
    """
    width = count or max((len(row) for row in rows), default=1)
    head = rows[0] if (has_header and rows) else []
    return [head[i] if i < len(head) and head[i] else str(i + 1) for i in range(width)]


def default_column(rows, has_header):
    """Proposed column: the one called "Prénom" (or "First name"…), otherwise the first one.

    Args:
        rows: table.
        has_header: the first row is a header.

    Returns:
        The column index.
    """
    if has_header and rows:
        for i, cell in enumerate(rows[0]):
            if _fold(cell) in FIRST_NAME_WORDS:
                return i
    return 0


def clean_cell(value):
    """Text of a cell: without control or invisible characters, spaces reduced to one.

    Args:
        value: cell content.

    Returns:
        The cleaned text.
    """
    return " ".join(_CONTROL.sub(" ", str(value)).split())


def extract_names(rows, column=0, has_header=False, unique=False, limit=MAX_NAMES):
    """(names, dropped, duplicates): column `column` of the lines, without the header or the empty cells.

    unique: a same name is only kept once (case and accents ignored). Beyond `limit` names, the rest is dropped
    (counted in the second result); `duplicates` counts the names removed by `unique`.

    Args:
        rows: table.
        column: column index.
        has_header: skip the first row.
        unique: remove duplicates.
        limit: maximum number of names.

    Returns:
        (names, dropped, duplicates).
    """
    names, seen, duplicates, dropped = [], set(), 0, 0
    for row in rows[1 if has_header else 0:]:
        value = clean_cell(row[column]) if column < len(row) else ""
        if not value:
            continue
        key = _fold(value)
        if unique and key in seen:
            duplicates += 1
            continue
        seen.add(key)
        if len(names) >= limit:
            dropped += 1
            continue
        names.append(value)
    return names, dropped, duplicates
