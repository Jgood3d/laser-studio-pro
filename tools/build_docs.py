#!/usr/bin/env python3
"""Construit le site de documentation (Zensical), le sert en local, ou en fait un zip hors ligne.

Usage, depuis n'importe quel dossier :
    python tools/build_docs.py          # construit le site dans build/documentation/
    python tools/build_docs.py serve    # le sert sur http://localhost:8000, rechargé à chaque modification
    python tools/build_docs.py zip      # version à ouvrir sans serveur : build/laser-studio-pro-documentation.zip

Zensical est installé dans son propre environnement virtuel (build/docs-venv/), à la version
épinglée dans requirements-docs.txt : rien n'est ajouté à l'environnement de l'application.

Les pages de documentation/ reprennent des textes du dépôt par l'extension Snippets
(voir zensical.toml). La référence du code (documentation/code/) est régénérée à chaque lancement : une page
par module des PAQUETS_REFERENCE, que mkdocstrings
remplit depuis les docstrings (en anglais), dans chaque langue du site.
Les images, elles, doivent se trouver dans documentation/ : le script y
copie celles du dépôt (dossiers ignorés par git) avant de construire, dont les captures et photos
de docs/ que montre la page d'accueil.

Le site est en quatre langues : le français (documentation/, zensical.toml) et des traductions
(documentation/en/, de/, es/), construites chacune comme un petit site à part, dans en/, de/ et es/
du site français. Leur configuration est tirée de zensical.toml (config_langue()), avec le même menu
aux titres traduits (TITRES_MENU) : chaque page du menu français doit exister dans chaque langue.
« serve » et « zip » ne montrent que le français.
"""

import argparse
import ast
import os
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
REFERENCE = SOURCE / "code"  # pages générées (ignorées par git), sauf reference.md écrite à la main
LISTE_REFERENCE = RACINE / "build" / "reference-code-liste.md"  # incluse par code/reference.md
# Paquets et modules de src/ publiés dans la référence du code.
PAQUETS_REFERENCE = (
    "laser_common",
    "laser_studio.plugin_api",
    "laser_studio.plugin_ui",
    "laser_studio.models",
    "laser_studio.controllers",
    "laser_studio.gcode",
    "laser_studio.vector",
    "laser_studio.image",
    "laser_studio.compagnon",
    "laser_compagnon",
    "laser_studio_plugins",
    "stencil_studio",
)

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

# Titres du menu (nav de zensical.toml) dans chaque traduction, dans l'ordre de LANGUES.
TITRES_MENU = {
    "Accueil": ("Home", "Startseite", "Inicio"),
    "Installation": ("Installation", "Installation", "Instalación"),
    "Mettre à jour, désinstaller": ("Update, uninstall", "Aktualisieren, deinstallieren",
                                    "Actualizar, desinstalar"),
    "Visite de l'interface": ("Interface tour", "Rundgang durch die Oberfläche", "Recorrido por la interfaz"),
    "Guide de démarrage": ("Getting started", "Einstieg", "Guía de inicio"),
    "1. Sécurité": ("1. Safety", "1. Sicherheit", "1. Seguridad"),
    "2. Premier démarrage": ("2. First start", "2. Erster Start", "2. Primer inicio"),
    "3. Régler le graveur": ("3. Set up the engraver", "3. Gravierer einrichten", "3. Ajustar el grabador"),
    "4. Calques et matériaux": ("4. Layers and materials", "4. Ebenen und Materialien", "4. Capas y materiales"),
    "5. Trouver les réglages": ("5. Finding the settings", "5. Einstellungen finden", "5. Encontrar los ajustes"),
    "6. Graver une photo": ("6. Engrave a photo", "6. Ein Foto gravieren", "6. Grabar una foto"),
    "7. Créer une médaille": ("7. Make a medal", "7. Eine Medaille erstellen", "7. Crear una medalla"),
    "8. Porte-clés et prénom": ("8. Keychain and name", "8. Schlüsselanhänger und Name", "8. Llavero y nombre"),
    "9. Pendant la gravure": ("9. During the engraving", "9. Während der Gravur", "9. Durante el grabado"),
    "10. Dépannage": ("10. Troubleshooting", "10. Fehlerbehebung", "10. Solución de problemas"),
    "11. Raccourcis clavier": ("11. Keyboard shortcuts", "11. Tastenkürzel", "11. Atajos de teclado"),
    "Comprendre": ("Understanding", "Verstehen", "Comprender"),
    "Vitesse, puissance et passes": ("Speed, power and passes", "Geschwindigkeit, Leistung und Durchgänge",
                                     "Velocidad, potencia y pasadas"),
    "Focale et taille du point": ("Focus and spot size", "Fokus und Punktgröße", "Enfoque y tamaño del punto"),
    "Le kerf": ("The kerf", "Die Schnittfuge (Kerf)", "El kerf"),
    "Origine et cadrage": ("Origin and framing", "Ursprung und Rahmen", "Origen y encuadre"),
    "Aide détaillée": ("Detailed help", "Ausführliche Hilfe", "Ayuda detallada"),
    "L'étape Configurer": ("The Configure step", "Der Schritt Konfigurieren", "La etapa Configurar"),
    "L'étape Graver": ("The Engrave step", "Der Schritt Gravieren", "La etapa Grabar"),
    "Les paramètres": ("Settings", "Einstellungen", "Ajustes"),
    "Gravure en relief": ("Relief engraving", "Reliefgravur", "Grabado en relieve"),
    "Vectorisation d'image": ("Image vectorization", "Bildvektorisierung", "Vectorización de imagen"),
    "Séparation couleur / verre": ("Color / glass separation", "Farbtrennung / Glas", "Separación de color / vidrio"),
    "Graver une image": ("Engrave an image", "Ein Bild gravieren", "Grabar una imagen"),
    "Graver ou découper en vectoriel": ("Vector engraving and cutting", "Vektorgravur und -schnitt",
                                        "Grabar o cortar en vectorial"),
    "Images vectorielles": ("Vector images", "Vektorbilder", "Imágenes vectoriales"),
    "Calques et matériaux": ("Layers and materials", "Ebenen und Materialien", "Capas y materiales"),
    "Modes de gravure": ("Engraving modes", "Graviermodi", "Modos de grabado"),
    "Caméra": ("Camera", "Kamera", "Cámara"),
    "Macros": ("Macros", "Makros", "Macros"),
    "Graveuses en parallèle": ("Engravers in parallel", "Gravierer parallel", "Grabadores en paralelo"),
    "Journal de diagnostic": ("Diagnostic log", "Diagnoseprotokoll", "Registro de diagnóstico"),
    "Outils et générateurs": ("Tools and generators", "Werkzeuge und Generatoren", "Herramientas y generadores"),
    "Bibliothèque": ("Library", "Bibliothek", "Biblioteca"),
    "Boîte": ("Box", "Box", "Caja"),
    "Puzzle": ("Puzzle", "Puzzle", "Puzzle"),
    "Boule de Noël": ("Christmas ornament", "Weihnachtskugel", "Bola de Navidad"),
    "Porte-clés": ("Keychain", "Schlüsselanhänger", "Llavero"),
    "Dessous de verre": ("Coaster", "Untersetzer", "Posavasos"),
    "Guirlande / Prénom": ("Garland / Name", "Girlande / Name", "Guirnalda / Nombre"),
    "Stencil Studio": ("Stencil Studio", "Stencil Studio", "Stencil Studio"),
    "Série et liste CSV": ("Series and CSV list", "Serie und CSV-Liste", "Serie y lista CSV"),
    "Gabarit de placement": ("Placement jig", "Platzierungsschablone", "Plantilla de colocación"),
    "Texte sur un contour": ("Text along an outline", "Text entlang einer Kontur", "Texto sobre un contorno"),
    "Matériel": ("Hardware", "Hardware", "Hardware"),
    "Graveurs compatibles": ("Compatible engravers", "Kompatible Gravierer", "Grabadores compatibles"),
    "Erreurs et alarmes GRBL": ("GRBL errors and alarms", "GRBL-Fehler und -Alarme", "Errores y alarmas de GRBL"),
    "Compagnon": ("Compagnon", "Compagnon", "Compagnon"),
    "Besoin d'aide ?": ("Need help?", "Hilfe nötig?", "¿Necesita ayuda?"),
    "Questions fréquentes": ("Frequently asked questions", "Häufige Fragen", "Preguntas frecuentes"),
    "Obtenir de l'aide": ("Getting help", "Hilfe erhalten", "Obtener ayuda"),
    "Glossaire": ("Glossary", "Glossar", "Glosario"),
    "Nouveautés": ("What's new", "Neuigkeiten", "Novedades"),
    "Journal des modifications": ("Changelog", "Änderungsprotokoll", "Registro de cambios"),
    # Pages laissées en français : chaque traduction n'a qu'une courte page qui renvoie au site français.
    "Contribuer": ("Contributing", "Mitwirken", "Contribuir"),
    "Référence du code": ("Code reference", "Code-Referenz", "Referencia del código"),
    "Contribuer au projet": ("Contributing to the project", "Zum Projekt beitragen", "Contribuir al proyecto"),
    "Architecture du code": ("Code architecture", "Code-Architektur", "Arquitectura del código"),
    "Compiler": ("Building", "Kompilieren", "Compilar"),
    "Signature du code": ("Code signing", "Code-Signierung", "Firma del código"),
    "Paquet Fedora (RPM, Copr)": ("Fedora package (RPM, Copr)", "Fedora-Paket (RPM, Copr)",
                                  "Paquete Fedora (RPM, Copr)"),
    "Paquet Debian": ("Debian package", "Debian-Paket", "Paquete Debian"),
    "macOS": ("macOS", "macOS", "macOS"),
    "Modèles de la bibliothèque": ("Library designs", "Vorlagen der Bibliothek", "Modelos de la biblioteca"),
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
    # Toutes copiées par ce script (ignorées par git) : images/, guide/images/, aide/images/…
    for sous_dossier in [*dossier.rglob("images"), dossier / "stylesheets"]:
        if sous_dossier.is_dir():
            shutil.rmtree(sous_dossier)
    shutil.copytree(SOURCE / "stylesheets", dossier / "stylesheets")
    citees = {"images/logo.png"}
    for page in dossier.rglob("*.md"):
        # Chemin relatif à la page (« images/… » dans guide/ désigne guide/images/…), comme en français.
        for lien in re.findall(r"\]\(([^)\s:]+\.(?:png|jpe?g|gif|svg|webp))\)", page.read_text(encoding="utf-8")):
            citees.add(os.path.normpath(page.parent.relative_to(dossier) / lien))
    for image in citees:
        cible = dossier / image
        cible.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(SOURCE / image, cible)


def modules_reference(paquet: str) -> list[tuple[str, str]]:
    """Modules publics d'un paquet (ou le module lui-même) : (nom, première phrase de sa docstring).

    Lus sans être importés. Les « __init__.py » sans fonction ni classe n'ont pas de page.
    """
    chemin = RACINE / "src" / Path(*paquet.split("."))
    fichiers = sorted(chemin.rglob("*.py")) if chemin.is_dir() else [chemin.with_suffix(".py")]
    modules = []
    for fichier in fichiers:
        parties = list(fichier.relative_to(RACINE / "src").with_suffix("").parts)
        arbre = ast.parse(fichier.read_text(encoding="utf-8"))
        if parties[-1] == "__init__":
            parties.pop()
            if not any(isinstance(n, ast.FunctionDef | ast.ClassDef) for n in arbre.body):
                continue
        if not any(partie.startswith("_") for partie in parties):
            paragraphe = " ".join((ast.get_docstring(arbre) or "").partition("\n\n")[0].split())
            modules.append((".".join(parties), re.split(r"(?<=\.) | ?:(?: |$)", paragraphe)[0]))
    return modules


def ecrire_reference() -> None:
    """Réécrit les pages de la référence du code (une par module) et la liste qu'inclut code/reference.md."""
    dossiers = [REFERENCE, *(SOURCE / langue / "code" for langue in LANGUES)]  # chaque traduction est un site à part
    for dossier in dossiers:
        for page in dossier.glob("*.md"):
            if page.name != "reference.md":  # un module renommé ou supprimé ne doit pas laisser sa page
                page.unlink()
    liste = []
    for paquet in PAQUETS_REFERENCE:
        liste.append(f"\n## {paquet}\n")
        for module, resume in modules_reference(paquet):
            for dossier in dossiers:
                (dossier / f"{module}.md").write_text(f"# {module}\n\n::: {module}\n", encoding="utf-8")
            liste.append(f"- [`{module}`]({module}.md)" + (f" — {resume}" if resume else ""))
    LISTE_REFERENCE.parent.mkdir(parents=True, exist_ok=True)
    LISTE_REFERENCE.write_text("\n".join(liste) + "\n", encoding="utf-8")


def config_langue(langue: str) -> str:
    """zensical.toml adapté à une traduction : ses dossiers, sa langue, le menu aux titres traduits.

    Les liens du sélecteur de langue remontent d'un dossier.
    """
    indice = list(LANGUES).index(langue)

    def traduire_titre(trouve: re.Match) -> str:
        titre = trouve.group(1)
        if titre not in TITRES_MENU:
            raise RuntimeError(f"Titre du menu sans traduction : « {titre} » (TITRES_MENU dans tools/build_docs.py)")
        return f'{{ "{TITRES_MENU[titre][indice]}" ='

    def traduire_menu(trouve: re.Match) -> str:
        return re.sub(r'\{ "([^"]+)" =', traduire_titre, trouve.group(0))

    texte = CONFIG.read_text(encoding="utf-8")
    remplacements = [
        (r'(?m)^docs_dir = "documentation"$', f'docs_dir = "documentation/{langue}"'),
        (r'(?m)^site_dir = "build/documentation"$', f'site_dir = "build/documentation/{langue}"'),
        (r'(?m)^(site_url = "[^"]+/)"$', rf'\g<1>{langue}/"'),
        (r'(?m)^site_description = .*$', f'site_description = "{LANGUES[langue]}"'),
        (r'(?m)^language = "fr"$', f'language = "{langue}"'),
        (r'(?ms)^exclude_docs = """.*?"""\n', ""),
        (r'(?ms)^nav = \[\n.*?^\]\n', traduire_menu),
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
    ecrire_reference()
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
