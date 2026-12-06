#!/usr/bin/env python3
"""Déplace des clés de traduction d'un module de src/laser_studio/i18n/texts/ vers le texts.py d'un plugin,
en gardant le texte source tel quel (commentaires au-dessus d'une clé compris).

    python tools/move_texts.py src/laser_studio_plugins/tools/box/texts.py "Traductions de la boîte." \\
        src/laser_studio/i18n/texts/box.py=box. \\
        src/laser_studio/i18n/texts/app.py=menu.tools.box \\
        src/laser_studio/i18n/texts/vector.py=ui.vector_box_generator,ui.vector_box_generator_tip

Chaque argument `module=règles` retire du module les clés qui suivent les règles (séparées par des virgules) :
une règle finie par un point prend toutes les clés qui commencent ainsi (« box. »), sinon la clé exacte.
Le texts.py est créé (ou remplacé) avec toutes les clés retirées. Lancer ensuite les tests de traductions.
"""
import ast
import sys


def matches(key, rules):
    return any(key.startswith(rule) if rule.endswith(".") else key == rule for rule in rules)


def take(path, rules):
    """Retire de `path` les clés de TEXTS qui suivent `rules` ; renvoie leur texte source."""
    with open(path, encoding="utf-8") as f:
        source = f.read()
    lines = source.split("\n")
    texts = next(node.value for node in ast.parse(source).body
                 if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "TEXTS")
    spans = []
    for key, value in zip(texts.keys, texts.values):
        if isinstance(key, ast.Constant) and matches(key.value, rules):
            start = key.lineno - 1
            while start > 0 and lines[start - 1].strip().startswith("#"):
                start -= 1                    # commentaire de la clé (« relu dans les anciens projets »…)
            spans.append((start, value.end_lineno))
    taken = ["\n".join(lines[start:end]) for start, end in spans]
    for start, end in reversed(spans):
        del lines[start:end]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return taken


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    target, docstring, specs = argv[0], argv[1], argv[2:]
    blocks = []
    for spec in specs:
        path, rules = spec.split("=", 1)
        blocks += take(path, rules.split(","))
    with open(target, "w", encoding="utf-8") as f:
        f.write(f'"""{docstring}"""\n\nTEXTS = {{\n' + "\n".join(blocks) + "\n}\n")
    print(f"{len(blocks)} clés déplacées vers {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
