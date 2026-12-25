#!/usr/bin/env python3
"""Construit le site de documentation (Zensical), le sert en local, ou en fait un zip hors ligne.

Usage, depuis n'importe quel dossier :
    python tools/build_docs.py          # construit le site dans build/documentation/
    python tools/build_docs.py serve    # le sert sur http://localhost:8000, rechargé à chaque modification
    python tools/build_docs.py zip      # version à ouvrir sans serveur : build/laser-studio-pro-documentation.zip

Zensical est installé dans son propre environnement virtuel (build/docs-venv/), à la version
épinglée dans requirements-docs.txt : rien n'est ajouté à l'environnement de l'application.

Les pages de documentation/ reprennent des textes du dépôt par l'extension Snippets
(voir zensical.toml). Les images, elles, doivent se trouver dans documentation/ : le script y
copie celles du dépôt (dossiers ignorés par git) avant de construire, dont les captures et photos
de docs/ que montre la page d'accueil.

Le site est en quatre langues : le français (documentation/, zensical.toml) et des traductions
(documentation/en/, de/, es/), construites chacune comme un petit site à part, dans en/, de/ et es/
du site français. Leur configuration est tirée de zensical.toml (config_langue()) ; elles ne
contiennent que les pages traduites, et renvoient au site français pour le reste. « serve » et
« zip » ne montrent que le français.
"""

import argparse
import re
import shutil
import subprocess
import sys
import venv
from pathlib import Path
from urllib.parse import unquote

RACINE = Path(__file__).resolve().parent.parent
SOURCE = RACINE / "documentation"
SITE = RACINE / "build" / "documentation"  # site_dir de zensical.toml
HORS_LIGNE = RACINE / "build" / "documentation-hors-ligne"
ZIP = RACINE / "build" / "laser-studio-pro-documentation"  # .zip ajouté par shutil.make_archive
VENV = RACINE / "build" / "docs-venv"
EXIGENCES = RACINE / "requirements-docs.txt"
CONFIG = RACINE / "zensical.toml"
CONFIG_HORS_LIGNE = RACINE / "zensical-hors-ligne.toml"  # temporaire, ignoré par git

# Images du dépôt -> emplacement dans documentation/, là où les pages incluses les cherchent
# (le guide écrit « images/… » relativement à lui-même). Celles de l'aide vivent déjà dans documentation/aide/images/.
IMAGES = {
    "docs/guide/images": "guide/images",
    "docs/screenshots": "images/screenshots",
    "src/laser_studio/resources/laser_studio_pro_512.png": "images/logo.png",
}
# Captures et photos rangées à la racine de docs/ (pas ses sous-dossiers) -> images/ (page d'accueil).
VITRINE = "images"

# Traductions du site : dossier documentation/<langue>/, servi dans <langue>/ du site français.
LANGUES = {
    "en": "Documentation of Laser Studio Pro, free software to drive GRBL laser engravers",
    "de": "Dokumentation von Laser Studio Pro, freie Software zur Steuerung von GRBL-Lasergravierern",
    "es": "Documentación de Laser Studio Pro, software libre para controlar grabadores láser GRBL",
}

LISEZ_MOI = """Documentation de Laser Studio Pro, version hors ligne
====================================================

Ouvrez index.html dans votre navigateur (double-clic) : toutes les pages et les images
sont dans ce dossier, sans connexion à internet.

La recherche ne fonctionne pas dans cette version : le navigateur l'interdit pour des
pages ouvertes depuis un fichier. Utilisez le menu à gauche, ou le site en ligne :
https://jgood3d.github.io/laser-studio-pro/
"""


def python_du_venv() -> Path:
    """Chemin du Python de l'environnement de la documentation (Windows ou non)."""
    if sys.platform == "win32":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def preparer_venv() -> Path:
    """Crée l'environnement si besoin et y installe la version épinglée de Zensical."""
    python = python_du_venv()
    if not python.exists():
        print(f"Création de l'environnement {VENV.relative_to(RACINE)}…")
        venv.create(VENV, with_pip=True)
    # pip ne réinstalle rien quand la version épinglée est déjà là.
    subprocess.run([str(python), "-m", "pip", "install", "--quiet", "--disable-pip-version-check",
                    "-r", str(EXIGENCES)], check=True)
    return python


def copier_images() -> None:
    """Copie les images du dépôt dans documentation/ (en repartant de zéro)."""
    for origine, destination in IMAGES.items():
        source = RACINE / origine
        cible = SOURCE / destination
        if cible.is_dir():
            shutil.rmtree(cible)
        cible.parent.mkdir(parents=True, exist_ok=True)
        if source.is_dir():
            shutil.copytree(source, cible)
        else:
            shutil.copy2(source, cible)
    for fichier in (RACINE / "docs").iterdir():
        if fichier.suffix in (".png", ".jpg"):
            shutil.copy2(fichier, SOURCE / VITRINE / fichier.name)
    for langue in LANGUES:
        copier_ressources_langue(SOURCE / langue)


def copier_ressources_langue(dossier: Path) -> None:
    """Copie dans une traduction la feuille de style, le logo et les seules images que ses pages citent.

    Chaque traduction est un site à part : ses pages ne voient que son dossier. Copier tout images/
    (près de 20 Mo) dans chaque langue alourdirait le site pour rien.
    """
    for sous_dossier in ("images", "stylesheets"):
        if (dossier / sous_dossier).is_dir():
            shutil.rmtree(dossier / sous_dossier)
    shutil.copytree(SOURCE / "stylesheets", dossier / "stylesheets")
    citees = {"images/logo.png"}
    for page in dossier.rglob("*.md"):
        citees.update(re.findall(r"\]\((?:\.\./)*(images/[^)\s]+)\)", page.read_text(encoding="utf-8")))
    for image in citees:
        cible = dossier / image
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE / image, cible)


def config_langue(langue: str) -> str:
    """zensical.toml adapté à une traduction : ses dossiers, sa langue, sans le menu du site français.

    Le menu est alors celui que Zensical tire des pages présentes (titres et ordre des fichiers), et les
    liens du sélecteur de langue remontent d'un dossier.
    """
    texte = CONFIG.read_text(encoding="utf-8")
    remplacements = [
        (r'(?m)^docs_dir = "documentation"$', f'docs_dir = "documentation/{langue}"'),
        (r'(?m)^site_dir = "build/documentation"$', f'site_dir = "build/documentation/{langue}"'),
        (r'(?m)^(site_url = "[^"]+/)"$', rf'\g<1>{langue}/"'),
        (r'(?m)^site_description = .*$', f'site_description = "{LANGUES[langue]}"'),
        (r'(?m)^language = "fr"$', f'language = "{langue}"'),
        (r'(?ms)^exclude_docs = """.*?"""\n', ""),
        (r'(?ms)^nav = \[\n.*?^\]\n', ""),
        (r'(?m)^link = "(?!https?:)', 'link = "../'),   # sélecteur de langue, pas les liens externes
    ]
    for motif, remplacement in remplacements:
        texte, nombre = re.subn(motif, remplacement, texte)
        if not nombre:
            raise RuntimeError(f"zensical.toml a changé ({motif}) : mettre à jour config_langue() "
                               "dans tools/build_docs.py")
    return texte


def config_hors_ligne() -> str:
    """zensical.toml modifié pour être lu depuis le disque : URL en …/index.html, autre dossier de sortie.

    La navigation instantanée est retirée : elle charge les pages par le réseau, ce qu'un fichier
    ouvert dans le navigateur n'a pas le droit de faire.
    """
    texte = CONFIG.read_text(encoding="utf-8")
    texte = re.sub(r'(?m)^site_dir = .*$',
                   f'site_dir = "{HORS_LIGNE.relative_to(RACINE).as_posix()}"\nuse_directory_urls = false', texte)
    texte = re.sub(r'(?m)^\s*"navigation\.instant",\n', "", texte)
    # Les traductions ne sont pas dans la version hors ligne : pas de sélecteur de langue.
    texte = re.sub(r'(?ms)^\[\[project\.extra\.alternate\]\]\n.*?\n\n', "", texte)
    if "use_directory_urls = false" not in texte or '"navigation.instant"' in texte:
        raise RuntimeError("zensical.toml a changé : mettre à jour config_hors_ligne() dans tools/build_docs.py")
    return texte


def liens_casses(site: Path) -> list[str]:
    """Liens, ancres et images internes du site construit qui ne mènent nulle part.

    Zensical vérifie les liens des pages de documentation/, mais pas ceux des textes qu'elles
    incluent (README, guide…) : on les vérifie donc dans le HTML produit.
    """
    def ancres(page: Path) -> set[str]:
        return set(re.findall(r'id="([^"]+)"', page.read_text(encoding="utf-8")))

    casses = []
    for page in site.rglob("*.html"):
        for cible in re.findall(r'(?:href|src)="([^"]+)"', page.read_text(encoding="utf-8")):
            if re.match(r"^([a-z]+:|/)", cible):
                continue  # lien externe (https:, mailto:…) ou absolu (page 404, liée à site_url)
            chemin, _, ancre = unquote(cible.split("?")[0]).partition("#")
            fichier = (page.parent / chemin).resolve() if chemin else page
            if fichier.is_dir():
                fichier = fichier / "index.html"
            if not fichier.is_file() or (ancre and fichier.suffix == ".html" and ancre not in ancres(fichier)):
                casses.append(f"{page.relative_to(site)} -> {cible}")
    return casses


def construire(zensical: list[str], site: Path, config: Path, langues: bool = False) -> int:
    """Construction stricte (avec les traductions si `langues`), puis vérification des liens des textes inclus."""
    # --strict : un lien ou une ancre cassés dans documentation/ arrêtent la construction.
    commande = [*zensical, "build", "--clean", "--strict", "--config-file"]
    retour = subprocess.run([*commande, str(config)], cwd=RACINE).returncode
    # Après le français, dont --clean viderait les dossiers des traductions.
    for langue in LANGUES if langues else ():
        if retour:
            return retour
        config_traduction = RACINE / f"zensical-{langue}.toml"  # temporaire, ignoré par git
        config_traduction.write_text(config_langue(langue), encoding="utf-8")
        try:
            retour = subprocess.run([*commande, str(config_traduction)], cwd=RACINE).returncode
        finally:
            config_traduction.unlink()
    if retour:
        return retour
    casses = liens_casses(site)
    for lien in casses:
        print(f"Lien cassé : {lien}")
    if casses:
        print(f"{len(casses)} lien(s) cassé(s) dans les textes inclus.")
        return 1
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("commande", nargs="?", choices=["build", "serve", "zip"], default="build",
                        help="build (par défaut) : construit le site ; serve : le sert en local ; "
                             "zip : version hors ligne, à ouvrir sans serveur")
    parser.add_argument("--adresse", default="localhost:8000",
                        help="adresse et port de « serve » (par défaut localhost:8000)")
    args = parser.parse_args()

    python = preparer_venv()
    copier_images()
    # Depuis la racine : zensical.toml s'y trouve, et les inclusions sont relatives à elle.
    zensical = [str(python), "-m", "zensical"]
    if args.commande == "serve":
        # Les pages se rechargent seules ; une image ajoutée au dépôt demande de relancer le script.
        return subprocess.run([*zensical, "serve", "--dev-addr", args.adresse], cwd=RACINE).returncode

    if args.commande == "build":
        retour = construire(zensical, SITE, CONFIG, langues=True)
        if not retour:
            print(f"Site construit dans {SITE.relative_to(RACINE)}/ (ouvrir index.html).")
        return retour

    # zip : la configuration est écrite à la racine, car docs_dir y est relatif.
    CONFIG_HORS_LIGNE.write_text(config_hors_ligne(), encoding="utf-8")
    try:
        retour = construire(zensical, HORS_LIGNE, CONFIG_HORS_LIGNE)
    finally:
        CONFIG_HORS_LIGNE.unlink()
    if retour:
        return retour
    (HORS_LIGNE / "LISEZ-MOI.txt").write_text(LISEZ_MOI, encoding="utf-8")
    archive = shutil.make_archive(str(ZIP), "zip", HORS_LIGNE.parent, HORS_LIGNE.name)
    print(f"Documentation hors ligne : {Path(archive).relative_to(RACINE)} (ouvrir index.html).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
