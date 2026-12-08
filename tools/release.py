#!/usr/bin/env python3
"""Prépare la publication d'une version, en une commande :

    python tools/release.py 3.0.4              # date du jour
    python tools/release.py 3.0.4 --date 2026-12-20
    python tools/release.py --apercu           # la prochaine section du CHANGELOG, sans rien écrire

Ce qui change :
- `APP_VERSION` (src/laser_studio/core/version.py), lue par tous les scripts de compilation ;
- `CHANGELOG.md` : les fragments de `changelog.d/` deviennent la section `## [X.Y.Z] — date`, puis sont supprimés ;
- le spec RPM (packaging/fedora/) : `base_version`, `Release: 1`, entrée `%changelog` ;
- la fiche AppStream (packaging/linux/*.metainfo.xml) : une `<release>` en tête ;
- `RELEASE_NOTES_X.Y.Z.md` (texte de la release GitHub) : brouillon tiré des titres des fragments ; lui et la
  description anglaise de la fiche AppStream ont des marques « À ÉCRIRE » / « TO WRITE » à remplacer (le test de
  cohérence échoue tant qu'il en reste) ;
- la carte des signaux (tools/signal_map.py), régénérée une fois par version au lieu de chaque branche.

Rien n'est commité ni tagué : relire `git diff`, compléter les brouillons, puis suivre BUILD.md.
"""

import argparse
import datetime
import glob
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRAGMENTS = os.path.join(REPO, "changelog.d")
# Suffixe du fragment → rubrique du CHANGELOG et des notes de version, dans l'ordre d'affichage.
RUBRICS = {"ajoute": ("Ajouté", "Nouveautés"), "modifie": ("Modifié", "Modifications"),
           "corrige": ("Corrigé", "Corrections")}
TODO_FR, TODO_EN = "À ÉCRIRE", "TO WRITE"
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def read(path):
    with open(os.path.join(REPO, path), encoding="utf-8") as f:
        return f.read()


def write(path, text):
    with open(os.path.join(REPO, path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def load_fragments(folder=None):
    """{suffixe: [(fichier, texte)]} : `<nom>.<ajoute|modifie|corrige>.md`, rangés par nom. Un autre fichier
    (le README du dossier) est ignoré ; un suffixe inconnu est une erreur, pour ne pas perdre d'entrée."""
    found = {key: [] for key in RUBRICS}
    for path in sorted(glob.glob(os.path.join(folder or FRAGMENTS, "*.md"))):
        name = os.path.basename(path)
        if name == "README.md":
            continue
        parts = name.split(".")
        if len(parts) < 3 or parts[-2] not in RUBRICS:
            raise SystemExit(f"{name} : le nom doit finir par .ajoute.md, .modifie.md ou .corrige.md")
        with open(path, encoding="utf-8") as f:
            found[parts[-2]].append((path, f.read().strip()))
    return found


def title(text):
    """Le titre en gras qui ouvre un fragment (« **Titre.** Suite… » → « Titre »), sinon sa première ligne."""
    match = re.match(r"\*\*(.+?)\*\*", text)
    return (match.group(1) if match else text.splitlines()[0]).strip().rstrip(".")


def changelog_section(version, date, fragments):
    lines = [f"## [{version}] — {date}", ""]
    for key, (rubric, _notes) in RUBRICS.items():
        if fragments[key]:
            lines += [f"### {rubric}"] + [part for _path, text in fragments[key] for part in (text, "")]
    return "\n".join(lines)


def insert_changelog(changelog, section):
    """La section avant celle de la dernière version publiée."""
    index = re.search(r"^## \[", changelog, re.MULTILINE).start()
    return changelog[:index] + section + "\n" + changelog[index:]


def bump_version_py(text, version):
    return re.sub(r'^APP_VERSION = "[^"]*"', f'APP_VERSION = "{version}"', text, count=1, flags=re.MULTILINE)


def bump_spec(text, version, date, author):
    day = datetime.date.fromisoformat(date)
    stamp = f"{DAYS[day.weekday()]} {MONTHS[day.month - 1]} {day.day:02d} {day.year}"
    text = re.sub(r"^(%global base_version\s+)\S+", rf"\g<1>{version}", text, count=1, flags=re.MULTILINE)
    text = re.sub(r"^(Release:\s+)\d+", r"\g<1>1", text, count=1, flags=re.MULTILINE)
    return text.replace("%changelog\n", f"%changelog\n* {stamp} {author} - {version}-1\n- Version {version}\n\n", 1)


def bump_metainfo(text, version, date):
    entry = (f'<release version="{version}" date="{date}">\n      <description>\n        <p>{TODO_EN}</p>\n'
             f'      </description>\n    </release>\n    ')
    # La balise en début de ligne : le commentaire d'en-tête de la fiche cite aussi <releases>.
    return re.sub(r"^(\s*<releases>\n\s*)", lambda m: m.group(1) + entry, text, count=1, flags=re.MULTILINE)


def release_notes(version, date, fragments):
    lines = [f"## [{version}] — {date}", "", f"{TODO_FR} : une phrase qui présente la version.", ""]
    for key, (_rubric, heading) in RUBRICS.items():
        if fragments[key]:
            lines += [f"### {heading}"] + [f"- **{title(text)}**" for _path, text in fragments[key]] + [""]
    return "\n".join(lines + ["Le détail complet est dans le [CHANGELOG](CHANGELOG.md).", ""])


def git_author():
    def value(key):
        return subprocess.run(["git", "-C", REPO, "config", key], capture_output=True, text=True).stdout.strip()
    return f"{value('user.name')} <{value('user.email')}>"


def current_version():
    return re.search(r'^APP_VERSION = "([^"]*)"', read("src/laser_studio/core/version.py"), re.MULTILINE).group(1)


def as_tuple(version):
    return tuple(int(x) for x in version.split("."))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("version", nargs="?", help="X.Y.Z")
    parser.add_argument("--date", type=lambda d: datetime.date.fromisoformat(d).isoformat(),
                        default=datetime.date.today().isoformat(), help="AAAA-MM-JJ (défaut : aujourd'hui)")
    parser.add_argument("--apercu", action="store_true", help="affiche la prochaine section du CHANGELOG")
    args = parser.parse_args(argv)
    fragments = load_fragments()
    if args.apercu:
        print(changelog_section(args.version or "à venir", args.date, fragments))
        return 0
    if not args.version or not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
        parser.error("version attendue au format X.Y.Z")
    if as_tuple(args.version) <= as_tuple(current_version()):
        parser.error(f"{args.version} n'est pas plus récente que la version actuelle {current_version()}")
    if not any(fragments.values()):
        parser.error("aucun fragment dans changelog.d/ : rien à publier")

    version, date = args.version, args.date
    write("src/laser_studio/core/version.py", bump_version_py(read("src/laser_studio/core/version.py"), version))
    write("CHANGELOG.md", insert_changelog(read("CHANGELOG.md"), changelog_section(version, date, fragments)))
    spec = "packaging/fedora/laser-studio-pro.spec"
    write(spec, bump_spec(read(spec), version, date, git_author()))
    metainfo = os.path.relpath(glob.glob(os.path.join(REPO, "packaging", "linux", "*.metainfo.xml"))[0], REPO)
    write(metainfo, bump_metainfo(read(metainfo), version, date))
    write(f"RELEASE_NOTES_{version}.md", release_notes(version, date, fragments))
    for paths in fragments.values():
        for path, _text in paths:
            os.remove(path)
    subprocess.run([sys.executable, os.path.join(REPO, "tools", "signal_map.py")], check=True)
    print(f"Version {version} préparée. À compléter (marques « {TODO_FR} » / « {TODO_EN} ») :\n"
          f"  RELEASE_NOTES_{version}.md, {metainfo}\n"
          f"Puis : relire git diff, lancer les tests, commiter, et suivre BUILD.md (tag v{version}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
