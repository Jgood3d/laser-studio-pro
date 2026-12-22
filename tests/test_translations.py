"""Contrôle automatique des traductions (i18n/translations.py) et de leur usage dans le code.

Échoue si :
  - une clé est définie deux fois dans TRANSLATIONS ;
  - une langue manque ou est vide pour une clé ;
  - les {placeholders} diffèrent d'une langue à l'autre (KeyError à l'affichage) ;
  - le nombre de retours à la ligne ou de %s diffère d'une langue à l'autre ;
  - le code appelle tr("clé") avec une clé absente de i18n/translations.py ;
  - un appel tr("clé").format(...) ne fournit pas tous les {placeholders} d'une langue ;
  - un texte tutoie l'utilisateur (tu, du, tú) : l'interface vouvoie partout.

Pour un rapport plus complet (textes en dur, tutoiement, valeurs identiques
entre langues) : python tools/check_translations.py

Lancer :  python -m unittest discover tests -v
"""
import ast
import collections
import os
import string
import sys
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
sys.path.insert(0, os.path.dirname(ROOT))
sys.path.insert(0, os.path.join(REPO, "tools"))
from project_files import display_name, python_files  # noqa: E402

try:
    from laser_studio import i18n
    from laser_studio.plugin_loader import tool_plugins
    tool_plugins()                     # les traductions des plugins rejoignent TRANSLATIONS à leur découverte
except ImportError:  # PyQt6 absent
    i18n = None

_FMT = string.Formatter()


def placeholders(text):
    return {name for _, name, _, _ in _FMT.parse(text) if name is not None}


def project_files():
    """Code de l'application, sans le paquet i18n/ (voir tools/project_files.py)."""
    return [f for f in python_files(ROOT)
            if not display_name(f).startswith("i18n" + os.sep)]


def tr_calls():
    """(fichier, ligne, clé ou None) pour chaque tr(...) ; et les .format(...) associés."""
    calls, formats = [], []
    for path in project_files():
        with open(path, encoding="utf-8") as f:
            tree = ast.parse(f.read(), path)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "tr" and node.args:
                a = node.args[0]
                key = a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else None
                calls.append((display_name(path), node.lineno, key))
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr == "format" and isinstance(node.func.value, ast.Call)
                    and isinstance(node.func.value.func, ast.Name) and node.func.value.func.id == "tr"
                    and node.func.value.args and isinstance(node.func.value.args[0], ast.Constant)):
                kws = {k.arg for k in node.keywords if k.arg}
                star = any(k.arg is None for k in node.keywords) or any(
                    isinstance(a, ast.Starred) for a in node.args)
                formats.append((display_name(path), node.lineno,
                                node.func.value.args[0].value, kws, star))
    return calls, formats


@unittest.skipIf(i18n is None, "i18n non importable ici")
class TranslationTests(unittest.TestCase):
    def test_no_duplicate_keys(self):
        """Dans un module de i18n/texts/ ou le texts.py d'un plugin, une clé répétée écraserait la première sans
        rien dire (entre deux modules, translations._merge refuse de charger, add_texts écarte le plugin)."""
        folder = os.path.join(ROOT, "i18n", "texts")
        paths = [os.path.join(folder, n) for n in sorted(os.listdir(folder))
                 if n.endswith(".py") and n != "__init__.py"]
        plugins = os.path.join(REPO, "src", "laser_studio_plugins")
        paths += [os.path.join(base, "texts.py") for base, _dirs, files in os.walk(plugins) if "texts.py" in files]
        counts = collections.Counter()
        for path in paths:
            with open(path, encoding="utf-8") as f:
                tree = ast.parse(f.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "TEXTS":
                    counts.update(k.value for k in node.value.keys if isinstance(k, ast.Constant))
        dup = sorted(k for k, c in counts.items() if c > 1)
        self.assertEqual(dup, [], f"Clés définies plusieurs fois (la dernière écrase les autres) : {dup}")
        self.assertEqual(sum(counts.values()), len(i18n.TRANSLATIONS))

    def test_a_key_in_two_modules_stops_loading(self):
        from types import SimpleNamespace
        from laser_studio.i18n.translations import _merge
        a = SimpleNamespace(__name__="a", TEXTS={"x": {"fr": "1"}})
        b = SimpleNamespace(__name__="b", TEXTS={"x": {"fr": "2"}})
        with self.assertRaises(ImportError):
            _merge((a, b))

    def test_every_key_has_every_language(self):
        langs = list(i18n.SUPPORTED_LANGUAGES)
        problems = []
        for key, values in i18n.TRANSLATIONS.items():
            for lang in langs:
                text = values.get(lang)
                if not isinstance(text, str) or not text.strip():
                    problems.append(f"{key} [{lang}]")
            problems += [f"{key} [langue inconnue {lang}]" for lang in values if lang not in langs]
        self.assertEqual(problems, [], "Traductions manquantes ou vides : " + ", ".join(problems))

    def test_same_placeholders_in_all_languages(self):
        langs = list(i18n.SUPPORTED_LANGUAGES)
        problems = []
        for key, values in i18n.TRANSLATIONS.items():
            sets = {lang: placeholders(values[lang]) for lang in langs if lang in values}
            if len({frozenset(s) for s in sets.values()}) > 1:
                problems.append(f"{key}: " + ", ".join(f"{lang}={sorted(s)}" for lang, s in sets.items()))
        self.assertEqual(problems, [], "Placeholders différents selon la langue :\n" + "\n".join(problems))

    def test_same_newlines_and_printf_codes(self):
        import re
        langs = list(i18n.SUPPORTED_LANGUAGES)
        problems = []
        for key, values in i18n.TRANSLATIONS.items():
            nl = {lang: values[lang].count("\n") for lang in langs if lang in values}
            pc = {lang: len(re.findall(r"%[sdif]", values[lang])) for lang in langs if lang in values}
            if len(set(nl.values())) > 1:
                problems.append(f"{key}: retours à la ligne {nl}")
            if len(set(pc.values())) > 1:
                problems.append(f"{key}: codes %s/%d {pc}")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_every_literal_key_used_in_code_exists(self):
        calls, _ = tr_calls()
        missing = sorted({(f, ln, k) for f, ln, k in calls
                          if k is not None and k not in i18n.TRANSLATIONS})
        self.assertEqual(missing, [], "tr() avec une clé absente de i18n/translations.py :\n"
                         + "\n".join(f"{f}:{ln} {k}" for f, ln, k in missing))

    def test_format_calls_provide_all_placeholders(self):
        _, formats = tr_calls()
        problems = []
        for f, ln, key, kws, star in formats:
            if star or key not in i18n.TRANSLATIONS:
                continue
            for lang, text in i18n.TRANSLATIONS[key].items():
                missing = placeholders(text) - kws
                if missing:
                    problems.append(f"{f}:{ln} {key} [{lang}] manque {sorted(missing)}")
        self.assertEqual(problems, [], "\n".join(problems))

    def test_interface_vouvoie(self):
        import check_translations as ct
        for lang in ct.INFORMAL:
            self.assertEqual(ct.informal_keys(lang), [], f"textes qui tutoient en {lang}")
        # Le contrôle voit le tutoiement sans prendre une description de bouton pour un ordre.
        tutoie = {"fr": ["Vérifie que le laser est éteint.", "Appaire-le une fois.", "Veux-tu toi ?"],
                  "de": ["Du kannst es ändern.", "Prüfe deine Maschine."],
                  "es": ["Puedes moverlo.", "Comprueba que funciona."]}
        vouvoie = {"fr": ["Ouvre l'onglet Image.", "Faites-la ensuite.", "Les objets choisis."],
                   "de": ["Prüfen Sie Ihre Maschine.", "Dunkle Bereiche."],
                   "es": ["Puede moverlo.", "Genera 2 piezas."]}
        for lang, texts in tutoie.items():
            flags = 0 if lang == "de" else ct.re.IGNORECASE
            for text in texts:
                self.assertRegex(text, ct.re.compile(ct.INFORMAL[lang], flags))
            for text in vouvoie[lang]:
                self.assertNotRegex(text, ct.re.compile(ct.INFORMAL[lang], flags))


if __name__ == "__main__":
    unittest.main()
