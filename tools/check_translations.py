#!/usr/bin/env python3
"""Rapport complet sur les traductions (en plus de tests/test_translations.py).

    python tools/check_translations.py

Sections :
  A. Clés définies mais jamais référencées (même indirectement).
  B. Textes d'interface écrits en dur dans le code (non traduits).
  C. Valeurs identiques entre deux langues (traduction oubliée ?).
  D. Tutoiement (tu/du/tú) : l'interface vouvoie partout.
Les sections A à C sont INFORMATIVES : certains résultats sont voulus (termes
techniques, noms d'algorithmes, suffixes d'unités...). La section D est
BLOQUANTE : le script sort en erreur (code 1) dès qu'un texte tutoie.
"""
import ast
import collections
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from project_files import display_name, python_files  # noqa: E402
from laser_studio import i18n  # noqa: E402
from laser_studio.plugin_loader import tool_plugins  # noqa: E402

tool_plugins()                         # les traductions des plugins rejoignent TRANSLATIONS à leur découverte

T = i18n.TRANSLATIONS
LANGS = list(i18n.SUPPORTED_LANGUAGES)
# Le paquet i18n/ et le texts.py de chaque plugin contiennent les textes eux-mêmes : ils ne comptent pas comme
# code qui les utilise.
FILES = [f for f in python_files(ROOT)
         if not display_name(f).startswith("i18n" + os.sep)
         and not (display_name(f).startswith("laser_studio_plugins" + os.sep) and os.path.basename(f) == "texts.py")]


def parse(path):
    with open(path, encoding="utf-8") as f:
        return ast.parse(f.read(), path)


def section_a():
    referenced = set()
    for path in FILES:
        for n in ast.walk(parse(path)):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in T:
                referenced.add(n.value)
    orphans = sorted(k for k in T if k not in referenced)
    print(f"\n== A. Clés jamais référencées dans le code : {len(orphans)} ==")
    for k in orphans:
        print(f"  {k}  |  {T[k]['fr'][:60]!r}")


UI_CTORS = {"QLabel", "QPushButton", "QCheckBox", "QGroupBox", "QRadioButton", "QAction",
            "QToolButton", "AutoHideLabel"}
UI_METHODS = {"setText", "setToolTip", "setWindowTitle", "setPlaceholderText", "addItem", "addItems",
              "addTab", "setTitle", "setStatusTip", "setLabelText", "setInformativeText", "addAction",
              "addMenu", "showMessage", "show_status_message",
              "show_info", "show_progress"}
MSGBOX = {"warning", "critical", "information", "question", "about"}


def _texty(s):
    s = re.sub(r"<[^>]*>?|&\w+;", "", s).strip()      # balises HTML : pas du texte à traduire
    if not re.search(r"[A-Za-zÀ-ÿ]{3,}", s):
        return False
    if re.fullmatch(r"[a-z_]+(\.[a-z_{}]*)+|[a-z]+(-[a-z]+)+|[A-Z]{2,4}", s):   # clé, nom d'icône, unité (DPI)
        return False
    return not s.startswith(("#", "background", "color", "font", "border", "QWidget"))


def _is_log_call(func):
    """log.warning(...), logger.warning(...) : journal pour le développeur, pas un texte d'interface."""
    return isinstance(func, ast.Attribute) and "log" in ast.unparse(func.value).lower()


def section_b():
    found = collections.defaultdict(set)
    for path in FILES:
        tree = parse(path)
        parent = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}

        def inside_tr(node):
            while node in parent:
                node = parent[node]
                if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "tr":
                    return True
            return False

        for n in ast.walk(tree):
            if not isinstance(n, ast.Call):
                continue
            name = n.func.id if isinstance(n.func, ast.Name) else getattr(n.func, "attr", None)
            args = None
            attribute = isinstance(n.func, ast.Attribute)
            if (name in UI_CTORS or name in UI_METHODS
                    or name in MSGBOX and attribute and not _is_log_call(n.func)
                    or name == "append" and attribute and "console" in ast.unparse(n.func.value)):
                args = n.args
            if name in ("addRow", "addItem"):
                args = n.args[:1]                       # addItem(texte, donnée) : la donnée n'est pas affichée
            for a in args or []:
                for c in ast.walk(a):
                    if (isinstance(c, ast.Constant) and isinstance(c.value, str) and _texty(c.value)
                            and not inside_tr(c) and not re.fullmatch(r"[a-z_]+", c.value)):
                        found[display_name(path)].add((c.lineno, name, c.value.replace("\n", "\\n")[:80]))
    total = sum(len(v) for v in found.values())
    print(f"\n== B. Textes d'interface probablement en dur : {total} ==")
    for f, items in found.items():
        print(f"  -- {f} ({len(items)})")
        for ln, name, s in sorted(items):
            print(f"     {ln}: {name}({s!r})")


def section_c():
    print("\n== C. Valeurs identiques entre langues (≥ 5 lettres) ==")
    for a, b in (("fr", "en"), ("en", "de"), ("en", "es"), ("fr", "es"), ("fr", "de")):
        same = [k for k, v in T.items() if v[a].strip() == v[b].strip()
                and len(re.sub(r"[^A-Za-zÀ-ÿ]", "", v[a])) >= 5]
        print(f"  {a}={b} : {len(same)}  {same}")


# Tutoiement (tu, du, tú) : l'interface vouvoie partout. Les verbes ne comptent qu'en tête de
# phrase, car une infobulle décrit souvent son bouton à la 3e personne (« Ouvre l'onglet… »).
_START = r"(?:^|[.:;!?—]\s*|,\s*(?:puis|ou|luego|o|y)\s+)"
INFORMAL = {
    "fr": (r"\b(tu|ton|ta|tes|toi)\b|\bt'\w|-toi\b|\b\w+[^zs\W]-(le|la|les|en)\b"
           r"|" + _START + r"(préfère|contacte|choisis|saisis|réduis|agrandis|clique|double-clique|"
           r"sélectionne|vérifie|consulte|connecte|réessaie|attends|coche|décoche|glisse|tape|"
           r"installe|redémarre)\b"),
    "de": r"\b([Dd]u|[Dd]ein\w*|dich|dir|kannst|musst|möchtest|willst)\b",
    "es": (r"\b(tú|tu|tus|te|ti|contigo|puedes|quieres|tienes|necesitas|llevas|haz)\b"
           r"|" + _START + r"(selecciona|elige|comprueba|asegúrate|consulta|conecta|revisa|"
           r"introduce|escribe)\b"),
}
FORMAL = {
    "fr": r"\b(vous|votre|vos)\b|-vous\b|\b\w+ez\b",
    "de": r"\b(Sie|Ihr\w*|Ihnen)\b",
    "es": r"\b(usted|su|sus|puede|quiere|tiene|seleccione|elija|compruebe|asegúrese|imprima|pegue)\b",
}


def informal_keys(lang):
    """Clés dont le texte dans cette langue tutoie l'utilisateur."""
    flags = 0 if lang == "de" else re.IGNORECASE
    return sorted(k for k, v in T.items() if re.search(INFORMAL[lang], v[lang], flags))


def section_d():
    """Affiche le registre par langue ; renvoie le nombre de textes qui tutoient (bloquant)."""
    print("\n== D. Registre : tutoiement interdit (tu/du/tú), vouvoiement attendu ==")
    total = 0
    for lang in INFORMAL:
        flags = 0 if lang == "de" else re.IGNORECASE
        ki = informal_keys(lang)
        kf = sorted(k for k, v in T.items() if re.search(FORMAL[lang], v[lang], flags))
        total += len(ki)
        print(f"  {lang}: informel={len(ki)}  formel={len(kf)}")
        if ki:
            print(f"     informel (à vouvoyer) : {ki}")
    return total


if __name__ == "__main__":
    section_a()
    section_b()
    section_c()
    sys.exit(1 if section_d() else 0)
