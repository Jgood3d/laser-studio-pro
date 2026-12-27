# Laser Studio Pro

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/jb3dlaser)

*English version: [README.md](README.md)*

## Présentation

<!-- Les marqueurs « --8<-- » reprennent ces passages dans le site de documentation
(documentation/, voir ARCHITECTURE.md) ; ils n'apparaissent pas sur GitHub. -->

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
  - séparation couleur / verre (calque noir à graver, calque couleur à imprimer, simulation du rétroéclairage),
- support multilingue (Français, English, Deutsch, Español).

La gravure s'appuie sur la notion de calques, avec réglages mémorisés par machine et par calques, permettant de paramétrer finement les options et le nombre de passes de gravure ou de découpe. Vous pouvez, par exemple, paramétrer un calque de découpe normal et un calque de découpe renforcé (puissance du graveur supérieure et nombre de passes augmentées)


La documentation complète est sur le [site de documentation](https://jgood3d.github.io/laser-studio-pro/), et des vidéos de présentation sont sur la [chaîne YouTube Laser Studio Pro](https://www.youtube.com/@LaserStudioPro).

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

Le détail pas à pas, système par système (avertissement de Windows, application non signée sous macOS, droits sur le port USB sous Linux, installation depuis les sources), est sur la page **[Installation du site de documentation](https://jgood3d.github.io/laser-studio-pro/installation/)**.

| Système | Versions | Ce qu'il faut |
|---|---|---|
| [Windows](https://jgood3d.github.io/laser-studio-pro/installation/#windows) | 10 et 11 | installateur `LaserStudioPro_Setup-<version>-Windows.exe` ([versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [macOS](https://jgood3d.github.io/laser-studio-pro/installation/#macos) | Apple Silicon (arm64) et Intel (x86_64) | image disque `LaserStudioPro_<version>_macos_arm64.dmg` ou `…_macos_x86_64.dmg` ([versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [Fedora](https://jgood3d.github.io/laser-studio-pro/installation/#fedora) | 43, 44, 45 | dépôt [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) : `sudo dnf copr enable alemorvan/laser-studio-pro` puis `sudo dnf install laser-studio-pro` |
| [RHEL, CentOS Stream, Rocky Linux, AlmaLinux](https://jgood3d.github.io/laser-studio-pro/installation/#rhel-10) | 10 | même dépôt Copr, avec EPEL et CRB |
| [Debian, Ubuntu](https://jgood3d.github.io/laser-studio-pro/installation/#debian-ubuntu) | Debian 13, Ubuntu 25.04 et plus récentes | paquet `laser-studio-pro_<version>_all.deb` ([versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [Autres Linux](https://jgood3d.github.io/laser-studio-pro/installation/#appimage) | Ubuntu 22.04 et 24.04, Debian 12, RHEL / Rocky / Alma 9… (x86_64) | `LaserStudioPro-<version>-x86_64.AppImage` ([versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest)) |
| [Depuis les sources](https://jgood3d.github.io/laser-studio-pro/installation/#sources) | Python 3.10 à 3.14 | le dépôt git et pip |

## Lancer l’application (dev/pip)

Lancez `main.py` depuis le dossier du projet, une fois l'environnement virtuel créé ([installation depuis les sources](https://jgood3d.github.io/laser-studio-pro/installation/#sources)).

```bash
source .venv/bin/activate
python main.py
```

Au démarrage, un avertissement de sécurité demande une confirmation. Sa case « Ne plus afficher à chaque démarrage » le limite à un rappel tous les 30 démarrages. Pour les tests et le développement, la variable d’environnement `NOWARNING` le désactive complètement :

```bash
NOWARNING=1 python main.py
```

Pour repartir de réglages vierges sans perdre les vôtres (essai, démonstration, test d’une nouvelle version), l’option `--config-dir` range tous les réglages et les données (sauvegarde automatique, préréglages, journaux) dans le dossier donné ; un dossier vide donne un premier démarrage. La variable d’environnement `LASER_STUDIO_CONFIG_DIR` fait la même chose :

```bash
python main.py --config-dir ~/essai-laser-studio
```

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
