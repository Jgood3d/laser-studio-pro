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
copie celles du dépôt (dossiers ignorés par git) avant de construire, ainsi que l'ancienne page
de présentation (docs/index.html et ses images), publiée telle quelle dans presentation/.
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
# (le guide écrit « images/… » relativement à lui-même, l'aide F1 aussi).
IMAGES = {
    "docs/guide/images": "guide/images",
    "src/laser_studio/resources/doc/fr/images": "aide/images",
    "docs/screenshots": "images/screenshots",
    "docs/laser_studio_pro_banner.png": "images/laser_studio_pro_banner.png",
    "src/laser_studio/resources/laser_studio_pro_512.png": "images/logo.png",
}
# Page de présentation : docs/index.html et les images à côté d'elle (pas les sous-dossiers).
PRESENTATION = "presentation"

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
    """Copie les images et la page de présentation dans documentation/ (en repartant de zéro)."""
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
    cible = SOURCE / PRESENTATION
    if cible.is_dir():
        shutil.rmtree(cible)
    cible.mkdir()
    for fichier in (RACINE / "docs").iterdir():
        if fichier.suffix in (".html", ".png", ".jpg"):
            shutil.copy2(fichier, cible / fichier.name)


def config_hors_ligne() -> str:
    """zensical.toml modifié pour être lu depuis le disque : URL en …/index.html, autre dossier de sortie.

    La navigation instantanée est retirée : elle charge les pages par le réseau, ce qu'un fichier
    ouvert dans le navigateur n'a pas le droit de faire.
    """
    texte = CONFIG.read_text(encoding="utf-8")
    texte = re.sub(r'(?m)^site_dir = .*$',
                   f'site_dir = "{HORS_LIGNE.relative_to(RACINE).as_posix()}"\nuse_directory_urls = false', texte)
    texte = re.sub(r'(?m)^\s*"navigation\.instant",\n', "", texte)
    if "use_directory_urls = false" not in texte or '"navigation.instant"' in texte:
        raise RuntimeError("zensical.toml a changé : mettre à jour config_hors_ligne() dans tools/build_docs.py")
    return texte


def liens_casses(site: Path) -> list[str]:
    """Liens, ancres et images internes du site construit qui ne mènent nulle part.

    Zensical vérifie les liens des pages de documentation/, mais pas ceux des textes qu'elles
    incluent (README, guide, aide F1…) : on les vérifie donc dans le HTML produit.
    """
    def ancres(page: Path) -> set[str]:
        return set(re.findall(r'id="([^"]+)"', page.read_text(encoding="utf-8")))

    casses = []
    for page in site.rglob("*.html"):
        if page.relative_to(site).parts[0] == PRESENTATION:
            continue  # ancienne page publiée telle quelle (docs/index.html), hors de la doc Zensical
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


def construire(zensical: list[str], site: Path, config: Path) -> int:
    """Construction stricte, puis vérification des liens des textes inclus."""
    # --strict : un lien ou une ancre cassés dans documentation/ arrêtent la construction.
    retour = subprocess.run([*zensical, "build", "--clean", "--strict", "--config-file", str(config)],
                            cwd=RACINE).returncode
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
        retour = construire(zensical, SITE, CONFIG)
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
