# Laser Studio Pro

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/jb3dlaser)

*[English version](README-EN.md)*

## Présentation

<!-- Les marqueurs « --8<-- » reprennent ces passages dans le site de documentation
(documentation/, voir ARCHITECTURE.md) ; ils n'apparaissent pas sur GitHub. -->

<!-- --8<-- [start:presentation] -->

Laser Studio Pro est un logiciel de pilotage de GRBL pour graveur et découpeuse laser, avec les fonctionnalités suivantes :

- gravure d’images,
- découpe, marquage et gravure vectorielle : import SVG, DXF ou vectorisation d'images
- sélecteur de matière (fond noir / fond clair) pour graver en négatif ou en positif,
- calibrage guidé : matrice de test, décalage aller/retour
- génération et aperçu 2D du G-Code, file d’attente de jobs,
- profils machine (dimensions, focale, réglages GRBL, matériaux),
- export/import de projets, sauvegarde automatique,
- et de nombreux outils qui font de LaserStudio un vrai studio de création :
  - générateur de boîte à encoches, de portes clefs, de boules de noël
  - galerie d'exemples à importer,
  - séparation couleur / verre (calque noir à graver, calque couleur à imprimer, simulation du rétro-éclairage),
- support multilingue (Français, English, Deutsch, Español).

La gravure s'appuie sur la notion de calques, avec réglages mémorisés par machine et par calques, permettant de paramétrer finement les options et le nombre de passes de gravure ou de découpe. Vous pouvez, par exemple, paramétrer un calque de découpe normal et un calque de découpe renforcé (puissance du graveur supérieure et nombre de passes augmentées)

<!-- --8<-- [end:presentation] -->

L’historique détaillé des versions est dans [`CHANGELOG.md`](CHANGELOG.md).

## Pourquoi Laser Studio Pro est-il gratuit, et le restera-t-il ?

<!-- --8<-- [start:gratuit] -->

Laser Studio Pro a été développé par des passionnés de gravure laser pour des passionnés de gravure laser, et parce que le logiciel de référence, LaserGRBL, n’évolue plus depuis début 2025.

Ses développeurs ont choisi la licence libre [GNU GPL version 3](https://www.gnu.org/licenses/gpl-3.0.html) (voir [Licence](#licence)) pour que ce logiciel reste libre et open source. Chacun est libre de l’utiliser, sans payer, pour tous ses projets, de copier son code, de le modifier, de l’améliorer et d’en faire profiter la communauté. La GPL garantit aussi qu’il le restera : toute version modifiée et redistribuée doit être publiée sous la même licence, avec son code source.

<!-- --8<-- [end:gratuit] -->

## Licence

Laser Studio Pro est un logiciel libre : il peut être redistribué et modifié selon les termes de la [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html) publiée par la Free Software Foundation, version 3 de la licence ou (au choix) toute version ultérieure (GPL-3.0-or-later).

Il est distribué dans l’espoir d’être utile, mais SANS AUCUNE GARANTIE, sans même la garantie implicite de QUALITÉ MARCHANDE ou d’ADÉQUATION À UN USAGE PARTICULIER. Le texte complet de la licence se trouve dans le fichier [`LICENSE`](LICENSE).

## Installation

<!-- --8<-- [start:installation] -->

| Système | Versions | Installation |
|---|---|---|
| Windows | 10 et 11 | Installateur `LaserStudioPro_Setup-<version>-Windows.exe`, à télécharger sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) |
| macOS | Apple Silicon (arm64) et Intel (x86_64) | Image disque `LaserStudioPro_<version>_macos_arm64.dmg` ou `…_macos_x86_64.dmg`, sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) |
| Fedora | 43, 44, 45 | Dépôt [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) : `dnf copr enable` puis `dnf install` (voir plus bas) |
| RHEL, CentOS Stream, Rocky Linux, AlmaLinux | 10 | Même dépôt [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/), avec EPEL et CRB (voir plus bas) |
| RHEL, CentOS Stream, Rocky Linux, AlmaLinux | 9 | AppImage `LaserStudioPro-<version>-x86_64.AppImage` (versions publiées après la 3.0.2), sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases), ou depuis le dépôt git avec Python 3.12 (voir plus bas) |
| Ubuntu | 25.04 et plus récentes | Paquet `laser-studio-pro_<version>_all.deb`, sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) |
| Ubuntu | 22.04 et 24.04 | AppImage `LaserStudioPro-<version>-x86_64.AppImage`, sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) |
| Debian | 13 (trixie) | Paquet `laser-studio-pro_<version>_all.deb`, sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) |
| Debian | 12 (bookworm) | AppImage `LaserStudioPro-<version>-x86_64.AppImage`, sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) |
| Autres (Windows, Linux, macOS) | Python 3.10 à 3.14 | Depuis le dépôt git, avec pip (voir plus bas) |

L'AppImage se lance sans installation : `chmod +x LaserStudioPro-<version>-x86_64.AppImage` puis `./LaserStudioPro-<version>-x86_64.AppImage`.

### Windows

Télécharger le paquet fourni sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) et lancer l'exécutable d'installation.

Attention : la sécurité windows risque de bloquer l'installation ou le lancement du logiciel tant que l'installateur n'est pas signé.

### Fedora (Copr)

Sous Fedora 43, 44 et 45 (x86_64 et aarch64), Laser Studio Pro s’installe depuis le dépôt [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/), avec les bibliothèques de Fedora :

```bash
sudo dnf copr enable alemorvan/laser-studio-pro
sudo dnf install laser-studio-pro
```

L’application apparaît dans le menu des applications (Stencil Studio par un clic droit sur son icône) et se lance aussi avec `laser-studio-pro`. Les mises à jour arrivent avec celles du système. La détection du sujet par IA de Stencil Studio est facultative : `sudo dnf install --setopt=install_weak_deps=False python3-onnxruntime`. L’accès au port série demande d’appartenir au groupe `dialout` (voir plus bas).

### RHEL, CentOS Stream, Rocky Linux et AlmaLinux 10 (Copr)

Sous les distributions de la famille Red Hat Enterprise Linux 10 (x86_64 et aarch64), le même dépôt Copr fournit Laser Studio Pro. Il s’appuie sur [EPEL](https://docs.fedoraproject.org/fr/epel/), qui demande aussi le dépôt CRB. Activer d’abord EPEL et CRB :

```bash
# CentOS Stream, Rocky Linux, AlmaLinux
sudo dnf config-manager --set-enabled crb
sudo dnf install epel-release

# Red Hat Enterprise Linux
sudo subscription-manager repos --enable codeready-builder-for-rhel-10-$(arch)-rpms
sudo dnf install https://dl.fedoraproject.org/pub/epel/epel-release-latest-10.noarch.rpm
```

Puis, sur toutes ces distributions :

```bash
sudo dnf copr enable alemorvan/laser-studio-pro epel-10-$(arch)
sudo dnf install laser-studio-pro
```

Le Copr fournit aussi deux bibliothèques absentes d’EPEL 10 (`python3-pyqtgraph`, `python3-svg-path`). La détection du sujet par IA de Stencil Studio n’est pas disponible : `onnxruntime` n’existe pas dans EPEL 10. Le reste (menu, `dialout`) est comme sous Fedora.

### RHEL, Rocky Linux et AlmaLinux 9 (AppImage ou pip)

Ces distributions n’ont pas PyQt6 dans leurs dépôts : pas de paquet RPM, mais deux autres façons d’installer Laser Studio Pro (x86_64).

**AppImage** (versions publiées après la 3.0.2) : téléchargez `LaserStudioPro-<version>-x86_64.AppImage` sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases), puis :

```bash
sudo dnf install fuse-libs                 # FUSE 2, pour monter l’AppImage
chmod +x LaserStudioPro-<version>-x86_64.AppImage
./LaserStudioPro-<version>-x86_64.AppImage
```

Sans `fuse-libs`, l’option `--appimage-extract-and-run` lance l’AppImage sans la monter.

**pip**, avec le Python 3.12 de la distribution (le Python 3.9 par défaut est trop ancien). Les bibliothèques xcb demandées par Qt viennent en partie d’[EPEL](https://docs.fedoraproject.org/fr/epel/) :

```bash
sudo dnf install epel-release
sudo dnf install git python3.12 xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms \
    xcb-util-renderutil libxkbcommon-x11
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3.12 -m venv ~/laser-studio-pro-venv
~/laser-studio-pro-venv/bin/pip install -r requirements-linux.txt
```

puis lancez `main.py` depuis le dossier du projet avec `~/laser-studio-pro-venv/bin/python` (voir plus bas). Mise à jour : `git pull` puis la même commande `pip install`. Dans les deux cas, l’accès au port série demande d’appartenir au groupe `dialout` (voir plus bas).

### Debian et Ubuntu (.deb)

Sous Debian 13 (trixie) ou Ubuntu 25.04 et plus récentes, téléchargez `laser-studio-pro_<version>_all.deb` sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases), puis :

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

Le paquet utilise les bibliothèques Python du système (PyQt6, OpenCV, NumPy…) et installe l’entrée de menu. Ubuntu 24.04, trop ancienne pour PyQt6 6.7, utilise l’AppImage. Construction et choix du paquet : `packaging/debian/README.md`.

### Avec pip (Windows, Linux, macOS)

Python 3.10 à 3.14 convient : le Python fourni par la distribution suffit (Ubuntu 22.04 et suivantes, Debian 12 et 13, Fedora récentes). Installez les dépendances selon votre système :

```bash
pip install -r requirements-windows.txt    # Windows
pip install -r requirements-linux.txt      # Linux
```

`numba` est optionnel : il accélère le tramage, l’application fonctionne sans (mais le tramage est environ cent fois plus lent).
Sous Linux, l’utilisateur doit appartenir au groupe `dialout` pour accéder au port série. Ajoutez-le au groupe :

```bash
sudo usermod -aG dialout $USER
```

Fermez puis rouvrez la session pour que l’appartenance au groupe soit prise en compte (vérifiez ensuite avec `groups`).

### Installation dans un environnement virtuel (recommandé)

Un environnement virtuel isole les dépendances du projet de celles du système. Depuis le dossier du projet, créez-le, activez-le puis installez les dépendances :

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-linux.txt
```

Sous Debian et Ubuntu, le module `venv` est un paquet à part : `sudo apt install python3-venv`.

> **Note** : les dépendances (numpy 2) acceptent Python 3.10 à 3.14 ; pip choisit lui-même la version de numpy adaptée au Python installé. Un environnement mélangeant deux versions de Python provoque l’erreur `ModuleNotFoundError: No module named 'PyQt6'` alors que PyQt6 est installé : en cas de doute, supprimez `.venv` et recréez-le.

L’environnement doit être activé (`source .venv/bin/activate`) dans chaque nouveau terminal avant de lancer l’application. Pour en sortir, utilisez `deactivate`.

## Lancer l’application (dev/pip)

Lancez `main.py` depuis le dossier du projet.

```bash
source .venv/bin/activate
python main.py
```

Au démarrage, un avertissement de sécurité demande une confirmation. Sa case « Ne plus afficher à chaque démarrage » le limite à un rappel tous les 30 démarrages. Pour les tests et le développement, la variable d’environnement `NOWARNING` le désactive complètement :

```bash
NOWARNING=1 python main.py
```

<!-- --8<-- [end:installation] -->

## Captures d’écran

Préparer : dessiner, importer une photo, un SVG ou un DXF, ou partir d’un générateur, sur un même canevas :

![Préparer](docs/screenshots/04-onglet-preparer.png)

Séparation couleur / verre (calque noir à graver, calque couleur à imprimer, simulation) :

![Séparation couleur / verre](docs/screenshots/03-onglet-separation-couleur-verre.png)

Graver : l’aperçu du trajet du laser aux couleurs du matériau, le lancement et la position du job sur le plateau :

![Graver](docs/screenshots/06-onglet-graver.png)

Interface en anglais et en allemand (aussi en espagnol) :

![Interface en anglais](docs/screenshots/en/04-prepare.png)

![Interface en allemand](docs/screenshots/31-interface-en-allemand.png)

Toutes les captures, onglet par onglet, sont à la fin de ce document ([Captures de chaque onglet et page](#captures-de-chaque-onglet-et-page)).

## Nouveautés

Les nouveautés de chaque version sont présentées sur la page des [releases](https://github.com/Jgood3d/laser-studio-pro/releases) ; le détail, version par version, est dans le [CHANGELOG](CHANGELOG.md).

## Pour les développeurs

- [CONTRIBUTING.md](CONTRIBUTING.md) : structure du projet, compilation, tests, simulation d’un graveur et journal de débogage ;
- [ARCHITECTURE.md](ARCHITECTURE.md) : rôle de chaque dossier et de chaque fichier, glossaire des objets du code ;
- [BUILD.md](BUILD.md) : compilation pour Windows, Linux et macOS ;
- [CODE_SIGNING.md](CODE_SIGNING.md) : politique de signature du binaire Windows (*code signing policy*) ;
- [CHANGELOG.md](CHANGELOG.md) : historique détaillé des versions.

## Remerciements

Contributeurs principaux :

- Julien ([@Jgood3d](https://github.com/Jgood3d))
- Antoine ([@alemorvan](https://github.com/alemorvan))

Merci à toutes les personnes qui contribuent au projet, testent les fonctionnalités et signalent les bugs.

Logiciel de référence : Laser Studio Pro s’inspire de [LaserGRBL](https://github.com/arkypita/LaserGRBL), d’Arkypita, logiciel libre de gravure laser pour GRBL.

## Captures de chaque onglet et page

Images produites par `tools/screenshots.py` (thème Sombre, avec une image d’exemple chargée et son G-Code généré).

### Onglets

**Gravure en relief :**

![Gravure en relief](docs/screenshots/01-onglet-gravure-en-relief.png)

**Vectorisation d’image :**

![Vectorisation d'image](docs/screenshots/02-onglet-vectorisation-d-image.png)

**Séparation couleur / verre :**

![Séparation couleur / verre](docs/screenshots/03-onglet-separation-couleur-verre.png)

**Préparer :**

![Préparer](docs/screenshots/04-onglet-preparer.png)

**Configurer :**

![Configurer](docs/screenshots/05-onglet-configurer.png)

**Graver :**

![Graver](docs/screenshots/06-onglet-graver.png)

### Fenêtre Paramètres (Fichier › Paramètres…)

**Paramètres du graveur :**

![Paramètres du graveur](docs/screenshots/10-page-parametres-du-graveur.png)

**Configuration GRBL :**

![Configuration GRBL](docs/screenshots/11-page-configuration-grbl.png)

**Macros :**

![Macros](docs/screenshots/12-page-macros.png)

**Langue et thème :**

![Langue et thème](docs/screenshots/13-page-langue-et-theme.png)

**Matrice de test (Outils) :**

![Matrice de test](docs/screenshots/14-page-matrice-de-test.png)

### Fenêtres

**Premiers pas (au premier démarrage, et Aide › Premiers pas) :**

![Premiers pas](docs/screenshots/23-boite-premiers-pas.png)

**Générateur de boîte à encoches :**

![Générateur de boîte à encoches](docs/screenshots/21-boite-generateur-de-boite-a-encoches.png)

**Imbrication automatique :**

![Imbrication automatique](docs/screenshots/22-boite-imbrication-automatique.png)

**À propos et soutien (Aide › À propos) :**

![À propos et soutien](docs/screenshots/20-boite-a-propos-et-soutien.png)
