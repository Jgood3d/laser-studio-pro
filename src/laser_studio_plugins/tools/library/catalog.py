"""Catalogue of the model library: categories and models found in the resources/library/ folders, without Qt.

Organisation (see resources/library/README.md):

    resources/library/
        _labels.json                   <- optional: translations of the names read in the SVGs
        trophees/                      <- one category per folder
            _category.json             <- optional: name in each language
            totem-sportif-modele-1/    <- one model per folder
                totem.svg              <- the model (the first .svg of the folder)
                totem_photo.jpg        <- optional: photo of the made part
                                          (name containing "photo" or "preview");
                                          the preview itself is computed from the SVG
                readme.txt             <- optional: notice (readme.en.txt…: notice in one language)
                info.json              <- title, authors, licence (SPDX), source, credits, description…
                drawing.json           <- optional: parts of a parametric model, as formulas (drawing.py)

The resources/library/ folder beside the executable is read first, then that of the bundle, or the downloaded library
which replaces it (installed.py): models can be added without recompiling.

Search and sort of the grid: `filter_items`, `category_counts`, `sort_items` (pure functions, tested without
window).
"""
import json
import os
import re
from dataclasses import dataclass, field

from . import drawing as drawings

LIBRARY_DIRNAME = "library"
CATEGORY_FILE = "_category.json"
LABELS_FILE = "_labels.json"
INFO_FILE = "info.json"
README_NAMES = ("readme.txt", "README.txt", "readme.md", "README.md", "LISEZMOI.txt", "lisezmoi.txt")
PREVIEW_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")

# Licenses allowed for a model or a credited element (SPDX identifier -> short name, address of the text). The
# sentence explaining it is translated by the application ("library.license_text.<identifier>" key).
LICENSES = {
    "CC0-1.0": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "CC-BY-4.0": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "CC-BY-SA-4.0": ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
    "GPL-3.0-or-later": ("GPL 3.0+", "https://www.gnu.org/licenses/gpl-3.0.html"),
    "Apache-2.0": ("Apache 2.0", "https://www.apache.org/licenses/LICENSE-2.0"),
    "OFL-1.1": ("OFL 1.1", "https://openfontlicense.org"),
}
DEFAULT_LICENSE = "CC-BY-SA-4.0"

# Sections of the sheet where the settings of a parametric model go ("section" field of info.json).
SECTIONS = ("material", "dimensions", "decor", "names")
# What a model may ask of the application (`format` of its info.json, 1 by default). To be raised with each new ability
# a model can rely on (a new field of info.json that changes the result, a new SVG convention): an older application
# then shows the model but does not import it. Independent of package.LIBRARY_FORMAT, which refuses a whole archive.
#   2: parts described by a file (drawing.json, see drawing.py)
MODEL_FORMAT = 2
# Largest value and smallest step of a setting: the number of steps stays calculable.
MAX_SETTING, MIN_STEP = 1e6, 1e-6
# `kind` of info.json for a simple image to engrave, as opposed to an object to make ("Drawings" filter of the grid).
KIND_DRAWING = "drawing"
SORT_RECENT = "recent"
SORT_NAME = "name"


@dataclass
class LibraryParameter:
    """One setting of a parametric model (`parametric` block of info.json): `key`, `label` (in the requested
    language), default value, bounds, step of the setting and displayed unit (mm; empty: none). `choices`: only
    allowed values, with their name (`choice_labels`, same order; empty: the value and the unit). `section`:
    section of the sheet (SECTIONS).
    """
    key: str
    label: str
    default: float
    minimum: float
    maximum: float
    step: float = 0.5
    unit: str = "mm"
    choices: tuple = ()
    choice_labels: tuple = ()
    section: str = "dimensions"

    @property
    def integer(self):
        """True for a setting in whole numbers (whole step, whole bounds and default): field without decimals."""
        return not self.choices and self.step >= 1 and all(
            float(v).is_integer() for v in (self.step, self.minimum, self.maximum, self.default))


@dataclass
class LibraryItem:
    """A model: `key` ("category/folder"), `title`, `svg_path`, `preview_path` (photo provided with the model, or
    None; the preview itself is always computed from the SVG), `readme` (notice in the requested language, else
    in French, or ""), and the information of info.json: `authors`, `license` (SPDX identifier of LICENSES, or
    the text of an old info.json), `source`, `credits` ([{what, author, license, url}]), `thumbnail` ("photo":
    the photo is used as thumbnail), `added` (date added, YYYY-MM-DD), `labels` ({name read in the SVG: displayed
    name}), `kind` (KIND_DRAWING: simple image to engrave; "": object to make). A parametric model also has `parameters`
    ([LibraryParameter]), and `drawing` (description of its drawing.json) or `builder` (generator of builders.py); with
    both, the description is used. Its `svg_path` is the drawing at the default dimensions. `needs_update`: the model
    asks for a more recent application (see `needs_newer_app`); `problem`: its description is wrong (`DrawingError`).
    Either way it is `blocked`: shown, not imported.
    """
    key: str
    category: str
    title: str
    svg_path: str
    preview_path: str = None
    readme: str = ""
    authors: list = field(default_factory=list)
    license: str = ""
    source: str = ""
    credits: list = field(default_factory=list)
    description: str = ""
    tags: list = field(default_factory=list)
    builder: str = ""
    parameters: list = field(default_factory=list)
    thumbnail: str = ""
    added: str = ""
    kind: str = ""
    labels: dict = field(default_factory=dict)
    texts: dict = field(default_factory=dict)         # {content of a text in the SVG: content offered in this language}
    category_title: str = ""
    needs_update: bool = False
    drawing: drawings.Drawing = field(default=None, compare=False)
    problem: drawings.DrawingError = field(default=None, compare=False)

    @property
    def blocked(self):
        """Why the model is shown but not imported: "needs_update", "invalid", or "" (texts "library.<reason>")."""
        return "needs_update" if self.needs_update else "invalid" if self.problem is not None else ""

    @property
    def is_drawing(self):
        """True for a simple image to engrave, which the "Drawings" filter can hide."""
        return self.kind == KIND_DRAWING

    @property
    def author(self):
        """Authors, joined by commas."""
        return ", ".join(self.authors)

    def label(self, text):
        """Displayed name of a name read in the SVG (option group, option, replaceable text): translated by the
        `labels` table, word by word failing that, otherwise as is.

        Args:
            text: name read in the SVG.

        Returns:
            The displayed name.
        """
        return translate_label(text, self.labels)

    def matches(self, text):
        """True if each word of `text` appears in the title, the description, the keywords or the category (ignoring
        accents, case, and "œ" / "oe").

        Args:
            text: searched words.

        Returns:
            True if all are found; also True for an empty search.
        """
        haystack = _plain(" ".join([self.title, self.description, " ".join(self.tags), self.category_title]))
        return all(word in haystack for word in _plain(text).split())

    def has_photo_thumbnail(self):
        """True if the photo is used as thumbnail.

        Returns:
            True if `thumbnail` is "photo" and a photo exists.
        """
        return self.thumbnail == "photo" and bool(self.preview_path)


@dataclass
class LibraryCategory:
    """A category of the library and its models."""

    key: str
    title: str
    items: list = field(default_factory=list)


_PLAIN = str.maketrans("àâäáéèêëíîïóôöúùûüçñ’'-", "aaaaeeeeiiiooouuuucn   ")


def _plain(text):
    return (text or "").lower().replace("œ", "oe").replace("æ", "ae").replace("ß", "ss").translate(_PLAIN)


def translate_label(text, labels):
    """`text` according to the `labels` table ({name: displayed name}, already in the wanted language): the whole
    name if it is there, otherwise each name of the table found as a whole word in `text` ("10 × 15 cm paysage,
    bois 3 mm").

    Args:
        text: name to translate.
        labels: {name: displayed name}, or empty.

    Returns:
        The translated text.
    """
    if not labels or not text:
        return text
    if text in labels:
        return labels[text]
    words = sorted((k for k in labels if k and not k.isdigit()), key=len, reverse=True)
    if not words:
        return text
    pattern = re.compile(r"(?<!\w)(" + "|".join(re.escape(k) for k in words) + r")(?!\w)")
    return pattern.sub(lambda m: labels[m.group(1)], text)


def pretty_name(name):
    """"totem-brevet_aviron" -> "Totem brevet aviron".

    Args:
        name: folder or setting name.

    Returns:
        The readable name.
    """
    text = name.replace("_", " ").replace("-", " ").strip()
    return text[:1].upper() + text[1:] if text else name


def _localized(value, language):
    """Text of a JSON field: string, or {"fr": ..., "en": ...} (requested language, else French, else English, else
    the first).

    Args:
        value: string, {language: text} dictionary or None.
        language: wanted language code.

    Returns:
        The text, "" for None.
    """
    if isinstance(value, dict):
        for lang in (language, "fr", "en"):
            if value.get(lang):
                return str(value[lang])
        return str(next(iter(value.values()), ""))
    return "" if value is None else str(value)


def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, RecursionError):
        return {}


def _read_text(path):
    for encoding in ("utf-8", "latin-1"):
        try:
            with open(path, encoding=encoding) as f:
                return f.read().replace("\r\n", "\n")
        except UnicodeDecodeError:
            continue
        except OSError:
            return ""
    return ""


def _find_preview(folder, files):
    """Photo: an image whose name contains "photo", "preview" or "apercu", otherwise None."""
    images = sorted(f for f in files if f.lower().endswith(PREVIEW_EXTENSIONS))
    for name in images:
        lower = name.lower()
        if any(word in lower for word in ("photo", "preview", "apercu", "aperçu")):
            return os.path.join(folder, name)
    return None


def _find_readme(folder, files, language):
    """Notice in the requested language (readme.<language>.txt), otherwise the default notice (readme.txt…)."""
    for name in (f"readme.{language}.txt", f"readme.{language}.md"):
        if name in files:
            return _read_text(os.path.join(folder, name))
    for name in README_NAMES:
        if name in files:
            return _read_text(os.path.join(folder, name))
    return ""


def _unit(value):
    """Displayed unit of a dimension: "mm" if the field is missing, none for an empty string (a number of names, for
    instance).

    Args:
        value: `unit` field of info.json, or None.

    Returns:
        The unit.
    """
    return "mm" if value is None else str(value)


def _read_choices(entry, language):
    """(values, names) of the choices of a setting: list of numbers, or of {"value": number, "label": translated
    name}.

    Args:
        entry: setting entry of info.json.
        language: wanted language code.

    Returns:
        The pair (tuple of values, tuple of names or empty).
    """
    values, labels = [], []
    for choice in entry.get("choices") or ():
        if isinstance(choice, dict):
            values.append(float(choice["value"]))
            labels.append(_localized(choice.get("label"), language))
        else:
            values.append(float(choice))
            labels.append("")
    return tuple(values), (tuple(labels) if any(labels) else ())


def _newer_format(info):
    required = info.get("format", 1)
    return not isinstance(required, int) or isinstance(required, bool) or required > MODEL_FORMAT


def needs_newer_app(info, described=False):
    """True if this version of the application cannot make the model as its author meant it: `format` above
    MODEL_FORMAT (or unreadable), or `parametric` block whose generator is unknown here. Its SVG alone would be
    imported without its settings, and without saying so.

    Args:
        info: content of info.json.
        described: True if the model has a drawing.json, used instead of the generator.

    Returns:
        True if the import must be blocked.
    """
    from .builders import BUILDERS   # on read only: the catalog depends on nothing else
    if _newer_format(info):
        return True
    block = info.get("parametric")
    return not described and isinstance(block, dict) and block.get("builder") not in list(BUILDERS)


def _read_drawing(folder, parameters):
    """(Drawing, None) of the drawing.json of a model, or (None, DrawingError)."""
    try:
        with open(os.path.join(folder, drawings.FILE_NAME), "rb") as f:
            text = f.read(drawings.MAX_BYTES + 1)
        if not parameters:
            raise drawings.DrawingError("missing", f"{INFO_FILE}: parametric/parameters")
        return drawings.Drawing(text, [p.key for p in parameters]), None
    except OSError as e:
        return None, drawings.DrawingError("json", e.strerror or e)
    except drawings.DrawingError as e:
        return None, e


def _read_parameters(info, language, described=False):
    """(generator, [LibraryParameter]) of the `parametric` block of info.json; ("", []) without a known generator
    (see `needs_newer_app`) or without a valid dimension (the model is then an ordinary SVG).

    Args:
        info: content of info.json.
        language: wanted language code.
        described: True if the model has a drawing.json: no generator is needed.

    Returns:
        The pair (builder name, list of `LibraryParameter`).
    """
    from .builders import BUILDERS   # on read only: the catalog depends on nothing else
    block = info.get("parametric")
    if not isinstance(block, dict):
        return "", []
    builder = block.get("builder") if block.get("builder") in list(BUILDERS) else ""
    if not builder and not described:
        return "", []
    parameters = []
    entries = block.get("parameters")
    for entry in entries if isinstance(entries, list) else ():
        try:
            key = str(entry["key"])
            default, minimum, maximum = (float(entry[name]) for name in ("default", "min", "max"))
            step = float(entry.get("step", 0.5))
            choices, choice_labels = _read_choices(entry, language)
        except (KeyError, TypeError, ValueError):
            continue
        if not all(abs(value) <= MAX_SETTING for value in (default, minimum, maximum, step, *choices)):
            continue                 # also NaN and infinity, accepted by JSON
        if not key or minimum > maximum or not minimum <= default <= maximum or step < MIN_STEP:
            continue
        section = entry.get("section")
        if section not in SECTIONS:
            section = "material" if key in ("thickness", "clearance") else "dimensions"
        parameters.append(LibraryParameter(key, _localized(entry.get("label"), language) or pretty_name(key),
                                           default, minimum, maximum, step, _unit(entry.get("unit")), choices,
                                           choice_labels, section))
    return (builder, parameters) if parameters else ("", [])


def _read_authors(info, language):
    """Authors: `authors` (list), otherwise the old `author` field (text)."""
    authors = info.get("authors")
    if isinstance(authors, list):
        return [str(a) for a in authors if a]
    author = _localized(info.get("author"), language)
    return [author] if author else []


def _read_credits(info, language):
    found = []
    for credit in info.get("credits") or ():
        if isinstance(credit, dict):
            found.append({"what": _localized(credit.get("what"), language), "author": str(credit.get("author", "")),
                          "license": str(credit.get("license", "")), "url": str(credit.get("url", ""))})
    return found


def _read_labels(table, language):
    """{name read in the SVG: name in `language`} from a table {name: {language: name}}; a name without translation
    in the requested language is left as is (the French of the SVG).

    Args:
        table: {name: {language: name}}, or None.
        language: wanted language code.

    Returns:
        The dictionary {name: translated name}.
    """
    labels = {}
    for name, value in (table or {}).items():
        if isinstance(value, dict) and value.get(language):
            labels[str(name)] = str(value[language])
    return labels


def load_item(folder, category, language="fr", labels=None, category_title=""):
    """Model of the folder `folder`, or None if there is no SVG. `labels`: common table {name: {language: name}} of
    the library, completed by that of the model.

    Args:
        folder: folder of the model.
        category: category key.
        language: wanted language code.
        labels: common translation table, or None.
        category_title: displayed name of the category.

    Returns:
        The `LibraryItem`, or None.
    """
    try:
        files = sorted(os.listdir(folder))
    except OSError:
        return None
    svgs = [f for f in files if f.lower().endswith(".svg")]
    if not svgs:
        return None
    info = _read_json(os.path.join(folder, INFO_FILE)) if INFO_FILE in files else {}
    svg = info.get("svg") if info.get("svg") in svgs else svgs[0]
    name = os.path.basename(folder)
    tags = info.get("tags") or []
    described = drawings.FILE_NAME in files
    needs_update = needs_newer_app(info, described)
    builder, parameters = _read_parameters(info, language, described)
    drawing = problem = None
    if described and not needs_update:
        drawing, problem = _read_drawing(folder, parameters)
        if isinstance(problem, drawings.NewerToolError):
            needs_update, problem = True, None
    if described and drawing is None:               # its settings would change nothing, or not what they should
        builder, parameters = "", []
    table = dict(labels or {})
    if isinstance(info.get("labels"), dict):
        table.update(info["labels"])
    return LibraryItem(
        key=f"{category}/{name}",
        category=category,
        title=_localized(info.get("title"), language) or pretty_name(name),
        svg_path=os.path.join(folder, svg),
        preview_path=_find_preview(folder, files),
        readme=_localized(info.get("readme"), language) or _find_readme(folder, files, language),
        authors=_read_authors(info, language),
        license=_localized(info.get("license"), language),
        source=_localized(info.get("source"), language),
        credits=_read_credits(info, language),
        description=_localized(info.get("description"), language),
        tags=[str(t) for t in tags] if isinstance(tags, list) else [],
        builder=builder,
        parameters=parameters,
        thumbnail=str(info.get("thumbnail") or ""),
        added=str(info.get("added") or ""),
        kind=str(info.get("kind") or ""),
        labels=_read_labels(table, language),
        texts=_read_labels(info.get("texts"), language),
        category_title=category_title,
        needs_update=needs_update,
        drawing=drawing,
        problem=problem,
    )


def load_catalog(roots, language="fr"):
    """Categories (sorted by name, models sorted by title) of the `roots` folders: each subfolder is a category,
    each of its subfolders a model. A same category present in several roots gathers their models; a same model
    is only read once (the first root wins). Empty categories are omitted.

    Args:
        roots: folders of the library.
        language: wanted language code.

    Returns:
        The list of categories.
    """
    categories = {}
    seen = set()
    for root in roots:
        try:
            names = sorted(os.listdir(root))
        except OSError:
            continue
        labels = _read_json(os.path.join(root, LABELS_FILE))
        for cat_name in names:
            cat_dir = os.path.join(root, cat_name)
            if cat_name.startswith((".", "_")) or not os.path.isdir(cat_dir):
                continue
            category = categories.get(cat_name)
            if category is None:
                meta = _read_json(os.path.join(cat_dir, CATEGORY_FILE))
                title = _localized(meta.get("title", meta) if meta else None, language)
                category = LibraryCategory(cat_name, title or pretty_name(cat_name))
                categories[cat_name] = category
            for item_name in sorted(os.listdir(cat_dir)):
                item_dir = os.path.join(cat_dir, item_name)
                key = f"{cat_name}/{item_name}"
                if key in seen or item_name.startswith((".", "_")) or not os.path.isdir(item_dir):
                    continue
                item = load_item(item_dir, cat_name, language, labels, category.title)
                if item is not None:
                    seen.add(key)
                    category.items.append(item)
    result = [c for c in categories.values() if c.items]
    for category in result:
        category.items.sort(key=lambda i: _plain(i.title))
    return sorted(result, key=lambda c: _plain(c.title))


def filter_items(categories, category_key=None, query="", drawings=True):
    """Models of the category `category_key` (None: all) which answer the search `query`.

    Args:
        categories: list of categories.
        category_key: key of a category, None for all.
        query: searched words.
        drawings: False to leave out the drawings (`LibraryItem.is_drawing`).

    Returns:
        The list of `LibraryItem`.
    """
    return [item for c in categories for item in c.items
            if category_key in (None, c.key) and (drawings or not item.is_drawing) and item.matches(query)]


def category_counts(categories, query="", drawings=True):
    """{category key: number of models which answer the search}, and None: the total.

    Args:
        categories: list of categories.
        query: searched words.
        drawings: False to leave out the drawings.

    Returns:
        A dictionary {category key: count, None: total}.
    """
    counts = {c.key: len(filter_items([c], None, query, drawings)) for c in categories}
    counts[None] = sum(counts.values())
    return counts


def sort_items(items, order=SORT_RECENT):
    """Models by title (SORT_NAME), or the last added first (SORT_RECENT; same date: by title).

    Args:
        items: list of `LibraryItem`.
        order: `SORT_RECENT` or `SORT_NAME`.

    Returns:
        A new sorted list.
    """
    by_name = sorted(items, key=lambda i: _plain(i.title))
    if order == SORT_RECENT:
        return sorted(by_name, key=lambda i: i.added, reverse=True)
    return by_name


def license_name(identifier):
    """(short name, address) of a known licence, or (the text as is, "") for an old info.json.

    Args:
        identifier: SPDX identifier, or free text.

    Returns:
        The pair (short name, address).
    """
    return LICENSES.get(identifier, (identifier, ""))


def provided_root():
    """Folder of the library provided with the application.

    Returns:
        The real path, which may not exist.
    """
    from laser_studio.plugin_api import paths   # on first opening
    return os.path.realpath(os.path.join(paths.get_bundle_dir(), paths.RESOURCES_DIRNAME, LIBRARY_DIRNAME))


def library_roots():
    """Existing library folders: the resources/library/ added by hand beside the executable, then the one provided with
    the application (in the bundle, or at the root of the project without PyInstaller). A downloaded library
    replaces the provided one, never the one added by hand.

    Returns:
        The list of real paths, possibly empty.
    """
    from laser_studio.plugin_api import paths   # on first opening

    from .installed import active_root          # it reads catalogues itself
    provided = provided_root()
    roots = []
    for path in paths.resource_candidates(LIBRARY_DIRNAME):
        # Only the resources/library folders (not any "library" folder
        # next to the executable, nor the folder of this plugin).
        if os.path.basename(os.path.dirname(path)) != paths.RESOURCES_DIRNAME:
            continue
        real = os.path.realpath(path)
        if real != provided and os.path.isdir(path) and real not in roots:
            roots.append(real)
    used = active_root() or provided
    if os.path.isdir(used):
        roots.append(used)
    return roots
