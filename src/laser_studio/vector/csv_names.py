"""Publipostage : lire une liste de prénoms dans un fichier CSV (ou texte), sans Qt.

Un fichier par ligne ou en colonnes, avec ou sans ligne d'en-tête, séparé par « ; » « , » tabulation ou « | »,
enregistré en UTF-8 (avec ou sans BOM) ou en Windows-1252 : ce que produisent Excel, LibreOffice, Google Sheets
et un simple Bloc-notes. `extract_names` rend la liste des textes, une ligne par exemplaire, que la duplication
en série et les générateurs (porte-clés, dessous de verre, boules) lisent comme leur zone « un prénom par ligne ».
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
    """Texte d'un fichier : UTF-8 (BOM compris), sinon Windows-1252, sinon Latin-1 (qui accepte tout)."""
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1")


def _fold(text):
    """Minuscules sans accents : « Prénom » -> « prenom »."""
    text = unicodedata.normalize("NFD", str(text).strip().casefold())
    return "".join(ch for ch in text if not unicodedata.combining(ch))


def guess_delimiter(text):
    """Séparateur du texte : celui du Sniffer de csv, sinon celui qui revient le plus souvent dans la première
    ligne, sinon None (une seule colonne)."""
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
    """Lignes du fichier, chacune liste de cellules (espaces retirés). Les lignes entièrement vides sont ignorées."""
    delimiter = guess_delimiter(text)
    if delimiter is None:
        rows = [[line] for line in text.splitlines()]
    else:
        rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    rows = [[cell.strip() for cell in row] for row in rows]
    return [row for row in rows if any(row)]


def looks_like_header(rows):
    """Vrai si la première ligne ressemble à un en-tête (« Prénom », « Name »… dans l'une de ses cellules)."""
    return bool(rows) and any(_fold(cell) in HEADER_WORDS for cell in rows[0])


def column_labels(rows, has_header, count=None):
    """Libellés des colonnes : l'en-tête s'il y en a un, sinon « 1 », « 2 »…"""
    width = count or max((len(row) for row in rows), default=1)
    head = rows[0] if (has_header and rows) else []
    return [head[i] if i < len(head) and head[i] else str(i + 1) for i in range(width)]


def default_column(rows, has_header):
    """Colonne proposée : celle qui s'appelle « Prénom » (ou « First name »…), sinon la première."""
    if has_header and rows:
        for i, cell in enumerate(rows[0]):
            if _fold(cell) in FIRST_NAME_WORDS:
                return i
    return 0


def clean_cell(value):
    """Texte d'une cellule : sans caractères de contrôle ni invisibles, espaces réduits à un."""
    return " ".join(_CONTROL.sub(" ", str(value)).split())


def extract_names(rows, column=0, has_header=False, unique=False, limit=MAX_NAMES):
    """(noms, abandonnés, doublons) : la colonne `column` des lignes, sans l'en-tête ni les cellules vides.

    unique : un même nom n'est gardé qu'une fois (casse et accents ignorés). Au-delà de `limit` noms, le reste est
    abandonné (compté dans le deuxième résultat) ; `doublons` compte les noms retirés par `unique`."""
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


def read_names_file(path, column=None, has_header=None, unique=False, limit=MAX_NAMES):
    """Raccourci : lit `path` et rend (noms, abandonnés, doublons) ; colonne et en-tête devinés si on ne les
    donne pas."""
    with open(path, "rb") as handle:
        rows = parse_table(decode_bytes(handle.read()))
    header = looks_like_header(rows) if has_header is None else has_header
    col = default_column(rows, header) if column is None else column
    return extract_names(rows, col, header, unique, limit)
