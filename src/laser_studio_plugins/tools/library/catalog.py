"""Catalogue de la bibliothèque de modèles : catégories et modèles trouvés
dans les dossiers resources/library/, sans Qt.

Organisation (voir resources/library/README.md) :

    resources/library/
        _labels.json                   <- facultatif : traductions des noms lus dans les SVG
        trophees/                      <- une catégorie par dossier
            _category.json             <- facultatif : nom dans chaque langue
            totem-sportif-modele-1/    <- un modèle par dossier
                totem.svg              <- le modèle (le premier .svg du dossier)
                totem_photo.jpg        <- facultatif : photo de la pièce réalisée
                                          (nom contenant « photo » ou « preview ») ;
                                          l'aperçu, lui, est calculé à partir du SVG
                readme.txt             <- facultatif : notice (readme.en.txt… : notice dans une langue)
                info.json              <- titre, auteurs, licence (SPDX), source, crédits, description…

Les dossiers resources/library/ à côté de l'exécutable et dans le bundle
sont tous lus : on peut ajouter des modèles sans recompiler.

Recherche et tri de la grille : `filter_items`, `category_counts`, `sort_items` (fonctions pures, testées sans
fenêtre).
"""
import json
import os
import re
from dataclasses import dataclass, field

LIBRARY_DIRNAME = "library"
CATEGORY_FILE = "_category.json"
LABELS_FILE = "_labels.json"
INFO_FILE = "info.json"
README_NAMES = ("readme.txt", "README.txt", "readme.md", "README.md", "LISEZMOI.txt", "lisezmoi.txt")
PREVIEW_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")

# Licences permises pour un modèle ou un élément crédité (identifiant SPDX -> nom court, adresse du texte). La phrase
# qui l'explique est traduite par l'application (clé « library.license_text.<identifiant> »).
LICENSES = {
    "CC0-1.0": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
    "CC-BY-4.0": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "CC-BY-SA-4.0": ("CC BY-SA 4.0", "https://creativecommons.org/licenses/by-sa/4.0/"),
    "GPL-3.0-or-later": ("GPL 3.0+", "https://www.gnu.org/licenses/gpl-3.0.html"),
    "Apache-2.0": ("Apache 2.0", "https://www.apache.org/licenses/LICENSE-2.0"),
    "OFL-1.1": ("OFL 1.1", "https://openfontlicense.org"),
}
DEFAULT_LICENSE = "CC-BY-SA-4.0"

# Sections de la fiche où se rangent les réglages d'un modèle paramétrique (champ « section » de info.json).
SECTIONS = ("material", "dimensions", "decor", "names")
SORT_RECENT = "recent"
SORT_NAME = "name"


@dataclass
class LibraryParameter:
    """Un réglage d'un modèle paramétrique (bloc `parametric` de info.json) : `key`, `label` (dans la langue
    demandée), valeur par défaut, bornes, pas du réglage et unité affichée (mm ; vide : aucune). `choices` : seules
    valeurs permises, avec leur nom (`choice_labels`, même ordre ; vide : la valeur et l'unité). `section` : section
    de la fiche (SECTIONS)."""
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
        """Vrai pour un réglage en nombres entiers (pas entier, bornes et défaut entiers) : champ sans décimale."""
        return not self.choices and self.step >= 1 and all(
            float(v).is_integer() for v in (self.step, self.minimum, self.maximum, self.default))


@dataclass
class LibraryItem:
    """Un modèle : `key` (« catégorie/dossier »), `title`, `svg_path`,
    `preview_path` (photo fournie avec le modèle, ou None ; l'aperçu, lui,
    est toujours calculé à partir du SVG),
    `readme` (notice dans la langue demandée, sinon en français, ou ""), et les informations de info.json : `authors`,
    `license` (identifiant SPDX de LICENSES, ou le texte d'un ancien info.json), `source`, `credits` ([{what,
    author, license, url}]), `thumbnail` (« photo » : la photo sert de vignette), `added` (date d'ajout, AAAA-MM-JJ),
    `labels` ({nom lu dans le SVG: nom affiché}). Un modèle paramétrique a de plus `builder` (générateur de
    builders.py) et `parameters` ([LibraryParameter]) ; son `svg_path` est le dessin aux dimensions par défaut."""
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
    labels: dict = field(default_factory=dict)
    category_title: str = ""

    @property
    def author(self):
        return ", ".join(self.authors)

    def label(self, text):
        """Nom affiché d'un nom lu dans le SVG (groupe d'options, option, texte remplaçable) : traduit par la table
        `labels`, mot à mot à défaut, sinon tel quel."""
        return translate_label(text, self.labels)

    def matches(self, text):
        """Vrai si chaque mot de `text` apparaît dans le titre, la description, les mots-clés ou la catégorie
        (sans tenir compte des accents, de la casse, ni de « œ » / « oe »)."""
        haystack = _plain(" ".join([self.title, self.description, " ".join(self.tags), self.category_title]))
        return all(word in haystack for word in _plain(text).split())

    def has_photo_thumbnail(self):
        return self.thumbnail == "photo" and bool(self.preview_path)


@dataclass
class LibraryCategory:
    key: str
    title: str
    items: list = field(default_factory=list)


_PLAIN = str.maketrans("àâäáéèêëíîïóôöúùûüçñ’'-", "aaaaeeeeiiiooouuuucn   ")


def _plain(text):
    return (text or "").lower().replace("œ", "oe").replace("æ", "ae").replace("ß", "ss").translate(_PLAIN)


def translate_label(text, labels):
    """`text` d'après la table `labels` ({nom: nom affiché}, déjà dans la langue voulue) : le nom entier s'il y est,
    sinon chaque nom de la table trouvé comme mot entier dans `text` (« 10 × 15 cm paysage, bois 3 mm »)."""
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
    """« totem-brevet_aviron » -> « Totem brevet aviron »."""
    text = name.replace("_", " ").replace("-", " ").strip()
    return text[:1].upper() + text[1:] if text else name


def _localized(value, language):
    """Texte d'un champ JSON : chaîne, ou {"fr": ..., "en": ...} (langue
    demandée, sinon français, sinon anglais, sinon la première)."""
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
    except (OSError, ValueError):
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
    """Photo : une image dont le nom contient « photo », « preview » ou
    « apercu », sinon None."""
    images = sorted(f for f in files if f.lower().endswith(PREVIEW_EXTENSIONS))
    for name in images:
        lower = name.lower()
        if any(word in lower for word in ("photo", "preview", "apercu", "aperçu")):
            return os.path.join(folder, name)
    return None


def _find_readme(folder, files, language):
    """Notice dans la langue demandée (readme.<langue>.txt), sinon la notice par défaut (readme.txt…)."""
    for name in (f"readme.{language}.txt", f"readme.{language}.md"):
        if name in files:
            return _read_text(os.path.join(folder, name))
    for name in README_NAMES:
        if name in files:
            return _read_text(os.path.join(folder, name))
    return ""


def _unit(value):
    """Unité affichée d'une dimension : « mm » si le champ manque, aucune pour une chaîne vide (un nombre de
    prénoms, par exemple)."""
    return "mm" if value is None else str(value)


def _read_choices(entry, language):
    """(valeurs, noms) des choix d'un réglage : liste de nombres, ou de {"value": nombre, "label": nom traduit}."""
    values, labels = [], []
    for choice in entry.get("choices") or ():
        if isinstance(choice, dict):
            values.append(float(choice["value"]))
            labels.append(_localized(choice.get("label"), language))
        else:
            values.append(float(choice))
            labels.append("")
    return tuple(values), (tuple(labels) if any(labels) else ())


def _read_parameters(info, language):
    """(générateur, [LibraryParameter]) du bloc `parametric` de info.json. Sans générateur connu ou sans
    dimension valable, le modèle reste un SVG ordinaire : ("", [])."""
    from .builders import BUILDERS   # à la lecture seulement : le catalogue ne dépend de rien d'autre
    block = info.get("parametric")
    if not isinstance(block, dict) or block.get("builder") not in BUILDERS:
        return "", []
    parameters = []
    for entry in block.get("parameters") or []:
        try:
            key = str(entry["key"])
            default, minimum, maximum = (float(entry[name]) for name in ("default", "min", "max"))
            step = float(entry.get("step", 0.5))
            choices, choice_labels = _read_choices(entry, language)
        except (KeyError, TypeError, ValueError):
            continue
        if not key or minimum > maximum or not minimum <= default <= maximum or step <= 0:
            continue
        section = entry.get("section")
        if section not in SECTIONS:
            section = "material" if key in ("thickness", "clearance") else "dimensions"
        parameters.append(LibraryParameter(key, _localized(entry.get("label"), language) or pretty_name(key),
                                           default, minimum, maximum, step, _unit(entry.get("unit")), choices,
                                           choice_labels, section))
    return (block["builder"], parameters) if parameters else ("", [])


def _read_authors(info, language):
    """Auteurs : `authors` (liste), sinon l'ancien champ `author` (texte)."""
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
    """{nom lu dans le SVG: nom dans `language`} d'une table {nom: {langue: nom}} ; un nom sans traduction dans la
    langue demandée est laissé tel quel (le français du SVG)."""
    labels = {}
    for name, value in (table or {}).items():
        if isinstance(value, dict) and value.get(language):
            labels[str(name)] = str(value[language])
    return labels


def load_item(folder, category, language="fr", labels=None, category_title=""):
    """Modèle du dossier `folder`, ou None s'il n'y a pas de SVG. `labels` : table commune {nom: {langue: nom}} de
    la bibliothèque, complétée par celle du modèle."""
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
    builder, parameters = _read_parameters(info, language)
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
        labels=_read_labels(table, language),
        category_title=category_title,
    )


def load_catalog(roots, language="fr"):
    """Catégories (triées par nom, modèles triés par titre) des dossiers
    `roots` : chaque sous-dossier est une catégorie, chacun de ses
    sous-dossiers un modèle. Une même catégorie présente dans plusieurs
    racines regroupe leurs modèles ; un même modèle n'est lu qu'une fois (la
    première racine l'emporte). Les catégories vides sont omises."""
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


def filter_items(categories, category_key=None, query=""):
    """Modèles de la catégorie `category_key` (None : toutes) qui répondent à la recherche `query`."""
    return [item for c in categories for item in c.items
            if category_key in (None, c.key) and item.matches(query)]


def category_counts(categories, query=""):
    """{clé de catégorie: nombre de modèles qui répondent à la recherche}, et None : le total."""
    counts = {c.key: sum(1 for item in c.items if item.matches(query)) for c in categories}
    counts[None] = sum(counts.values())
    return counts


def sort_items(items, order=SORT_RECENT):
    """Modèles par titre (SORT_NAME), ou les derniers ajoutés d'abord (SORT_RECENT ; même date : par titre)."""
    by_name = sorted(items, key=lambda i: _plain(i.title))
    if order == SORT_RECENT:
        return sorted(by_name, key=lambda i: i.added, reverse=True)
    return by_name


def license_name(identifier):
    """(nom court, adresse) d'une licence connue, ou (le texte tel quel, "") pour un ancien info.json."""
    return LICENSES.get(identifier, (identifier, ""))


def library_roots():
    """Dossiers resources/library/ existants : à côté de l'exécutable, puis
    dans le bundle (ou à la racine du projet, sans PyInstaller)."""
    from laser_studio.plugin_api import paths   # à la première ouverture
    roots = []
    for path in paths.resource_candidates(LIBRARY_DIRNAME):
        # Seulement les dossiers resources/library (pas un dossier « library »
        # quelconque à côté de l'exécutable, ni le dossier de ce plugin).
        if os.path.basename(os.path.dirname(path)) != paths.RESOURCES_DIRNAME:
            continue
        real = os.path.realpath(path)
        if os.path.isdir(path) and real not in roots:
            roots.append(real)
    return roots
