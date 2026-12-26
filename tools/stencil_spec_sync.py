#!/usr/bin/env python3
"""Recopie les réglages de la page web de Stencil Studio (src/stencil_studio/ui/studio.html) dans le module Python
src/stencil_studio/settings_spec.py, lu par la version Qt (spec.py).

    python tools/stencil_spec_sync.py           # réécrit settings_spec.py depuis la page
    python tools/stencil_spec_sync.py --check   # code 1 si la page et le module ne disent plus la même chose

Tant que les deux versions existent, la page reste la référence de ses propres réglages : après un changement de
SPEC, MODES, PRESETS… dans studio.html, relancer ce script (tests/test_stencil_spec.py le rappelle).
"""
import json
import os
import pprint
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_FILE = os.path.join(REPO, "src", "stencil_studio", "ui", "studio.html")
OUT_FILE = os.path.join(REPO, "src", "stencil_studio", "settings_spec.py")

# Littéraux de la page à lire : nom de la constante -> caractère ouvrant.
CONSTANTS = {"SPEC": "[", "MODES": "[", "MODE_COMMON": "[", "MODE_EXTRA": "{", "MODE_NOT": "{", "MODE_ROWS": "{",
             "TIPS": "{", "PRESETS": "{", "PRESET_MODE": "{", "ADV": "[", "PRESET_SKIP": "[", "NO_RESET": "[",
             "BOXMSG": "{", "DEF_OPEN": "["}
_CLOSING = {"[": "]", "{": "}"}
# Fonction d'affichage d'une valeur (« fmt:mm », « fmt:v => … ») : inutile hors de la page, remplacée par son nom.
_UNIT = re.compile(r'["\']\s*([^"\'\d\s+.]+)["\']\s*$')
_FMT = re.compile(r'fmt:\s*(v\s*=>.*?|\w+)(?=,\s*\w+\s*:|\s*\})')


def _literal(html, name):
    """Texte du littéral `const NAME = …` de la page (jusqu'au crochet ou à l'accolade qui le ferme)."""
    opening = CONSTANTS[name]
    start = html.index(opening, html.index(f"const {name} ="))
    depth, i, quote = 0, start, None
    while i < len(html):
        ch = html[i]
        if quote:
            if ch == "\\":
                i += 1
            elif ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == opening:
            depth += 1
        elif ch == _CLOSING[opening]:
            depth -= 1
            if depth == 0:
                return html[start:i + 1]
        i += 1
    raise ValueError(f"{name} : littéral non fermé dans studio.html")


def _fmt_name(match):
    """« fmt » de la page -> son nom ; une fonction garde l'unité qu'elle ajoute au nombre (« v + " °" »)."""
    name = match.group(1)
    if name in ("mm", "pct"):
        return f'fmt:"{name}"'
    unit = _UNIT.search(name)
    return 'fmt:"custom"' + (f',unit:"{unit.group(1)}"' if unit else "")


def js_to_json(text):
    """Littéral JavaScript de la page (clés sans guillemets, chaînes '…', virgules finales, noms nus) -> JSON."""
    text = _FMT.sub(_fmt_name, text)
    out, i, n = [], 0, len(text)
    while i < n:
        ch = text[i]
        if ch in "\"'":                                   # chaîne : recopiée, en guillemets doubles
            j, buf = i + 1, []
            while text[j] != ch:
                if text[j] == "\\":
                    buf.append(text[j:j + 2])
                    j += 2
                    continue
                buf.append('\\"' if text[j] == '"' else text[j])
                j += 1
            out.append('"' + "".join(buf) + '"')
            i = j + 1
        elif ch.isalpha() or ch == "_":                   # nom : clé (suivi de « : ») ou valeur nue
            j = i
            while j < n and (text[j].isalnum() or text[j] == "_"):
                j += 1
            word = text[i:j]
            rest = text[j:].lstrip()
            if rest.startswith(":"):
                out.append(json.dumps(word))
            elif word in ("true", "false", "null"):
                out.append(word)
            else:
                out.append(json.dumps(word))
            i = j
        elif ch == ",":                                   # virgule finale avant ] ou } : retirée
            rest = text[i + 1:].lstrip()
            if not rest.startswith(("]", "}")):
                out.append(ch)
            i += 1
        else:
            out.append(ch)
            i += 1
    return json.loads("".join(out))



def read_page(path=UI_FILE):
    """Constantes de la page : {nom: valeur Python}."""
    with open(path, encoding="utf-8") as f:
        html = f.read()
    return {name: js_to_json(_literal(html, name)) for name in CONSTANTS}


def module_text(constants):
    head = ('"""Réglages de Stencil Studio (version Qt) : liste des réglages, modes, styles, bulles d\'aide.\n\n'
            "Écrit par tools/stencil_spec_sync.py depuis la page web (ui/studio.html), qui garde les siens tant\n"
            "qu\'elle existe : ne pas modifier à la main, relancer le script.\n\"\"\"\n")
    body = "".join(f"\n{name} = {pprint.pformat(value, width=110, sort_dicts=False)}\n"
                   for name, value in constants.items())
    return head + body


def main(argv):
    text = module_text(read_page())
    if "--check" in argv:
        with open(OUT_FILE, encoding="utf-8") as f:
            same = f.read() == text
        print("settings_spec.py à jour" if same else "settings_spec.py en retard sur studio.html : relancer "
              "python tools/stencil_spec_sync.py")
        return 0 if same else 1
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        f.write(text)
    print(f"écrit : {os.path.relpath(OUT_FILE, REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
