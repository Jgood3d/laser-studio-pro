# Installation

Laser Studio Pro s'installe sous Windows, macOS et Linux. Les fichiers à télécharger sont sur la
[page des versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest) : prenez
celui de votre système dans la liste **Assets**, en bas de la version.

| Système | Versions | Ce qu'il faut |
|---|---|---|
| [Windows](#windows) | 10 et 11 | installateur `LaserStudioPro_Setup-<version>-Windows.exe` |
| [macOS](#macos) | Apple Silicon (arm64) et Intel (x86_64) | image disque `LaserStudioPro_<version>_macos_arm64.dmg` ou `…_macos_x86_64.dmg` |
| [Fedora](#fedora) | 43, 44, 45 | dépôt [Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) |
| [RHEL, CentOS Stream, Rocky Linux, AlmaLinux](#rhel-10) | 10 | même dépôt Copr, avec EPEL et CRB |
| [Debian, Ubuntu](#debian-ubuntu) | Debian 13, Ubuntu 25.04 et plus récentes | paquet `laser-studio-pro_<version>_all.deb` |
| [Autres Linux](#appimage) | Ubuntu 22.04 et 24.04, Debian 12, RHEL / Rocky / Alma 9… (x86_64) | `LaserStudioPro-<version>-x86_64.AppImage` |
| [Depuis les sources](#sources) | Python 3.10 à 3.14 | le dépôt git et pip |

Après l'installation, lisez les [règles de sécurité](guide/securite.md) puis suivez le
[premier démarrage](guide/premier-demarrage.md). Voir aussi
[Mettre à jour, désinstaller](mettre-a-jour.md).

## Windows { #windows }

1. Téléchargez `LaserStudioPro_Setup-<version>-Windows.exe`.
2. Lancez-le. L'installateur propose un dossier dans *Program Files* (vous pouvez le changer) et,
   si vous le cochez, un raccourci sur le Bureau.
3. Laser Studio Pro apparaît dans le menu Démarrer. Un double-clic sur un projet `.lsp` l'ouvre
   directement.

**Windows affiche « Windows a protégé votre ordinateur » ?** C'est normal : l'installateur n'est pas
signé numériquement (un certificat de signature coûte cher, et les programmes qui en offrent aux
logiciels libres demandent un projet déjà très connu). Windows SmartScreen se méfie de tout programme
non signé qu'il voit peu souvent. Pour continuer :

1. cliquez sur **Informations complémentaires** ;
2. vérifiez que l'éditeur est « Éditeur inconnu » et que le fichier vient bien de la
   [page des versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest) du projet ;
3. cliquez sur **Exécuter quand même**.

Votre antivirus peut aussi demander une confirmation. Le même message peut revenir à chaque nouvelle
version.

**Le graveur n'apparaît pas dans la liste des ports ?** Il manque souvent le pilote USB de la carte
du graveur (un pilote « CH340 » ou « CP210x », fourni par le constructeur). Le bouton
**Port introuvable ?**, à côté de la liste des ports, explique quoi installer.

## macOS { #macos }

1. Téléchargez l'image disque de votre Mac : `…_macos_arm64.dmg` pour un Mac Apple Silicon
   (puce M1, M2, M3…), `…_macos_x86_64.dmg` pour un Mac à processeur Intel. Le menu
   **Pomme › À propos de ce Mac** indique la puce de votre Mac.
2. Ouvrez l'image disque et glissez **LaserStudioPro** dans le dossier **Applications**.

**macOS refuse d'ouvrir l'application ?** Elle n'est pas signée par un compte développeur Apple :
Gatekeeper la bloque au premier lancement. Faites un clic droit (ou Ctrl+clic) sur l'application,
puis **Ouvrir**. Sur les versions récentes de macOS, si ce choix n'apparaît pas, ouvrez
**Réglages Système › Confidentialité et sécurité** juste après la tentative d'ouverture, puis
cliquez sur **Ouvrir quand même**. Autre solution, dans le Terminal :

```bash
xattr -dr com.apple.quarantine /Applications/LaserStudioPro.app
```

Cette manipulation n'est à faire qu'une fois par version.

## Fedora { #fedora }

Sous Fedora 43, 44 et 45 (x86_64 et aarch64), Laser Studio Pro s'installe depuis le dépôt
[Copr](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) du projet :

```bash
sudo dnf copr enable alemorvan/laser-studio-pro
sudo dnf install laser-studio-pro
```

L'application apparaît dans le menu des applications (Stencil Studio par un clic droit sur son
icône) et se lance aussi avec la commande `laser-studio-pro`. Les mises à jour arrivent avec celles
du système.

La détection du sujet par IA de Stencil Studio est facultative ; pour l'ajouter :

```bash
sudo dnf install --setopt=install_weak_deps=False python3-onnxruntime
```

N'oubliez pas les [droits sur le port USB](#port-usb-linux).

## RHEL, CentOS Stream, Rocky Linux et AlmaLinux 10 { #rhel-10 }

Le même dépôt Copr sert les distributions de la famille Red Hat Enterprise Linux 10 (x86_64 et
aarch64). Il s'appuie sur [EPEL](https://docs.fedoraproject.org/fr/epel/), qui demande aussi le
dépôt CRB. Activez d'abord EPEL et CRB :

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

La détection du sujet par IA de Stencil Studio n'y est pas disponible (`onnxruntime` n'existe pas
dans EPEL 10). Le reste est comme sous Fedora, [droits sur le port USB](#port-usb-linux) compris.

## Debian et Ubuntu { #debian-ubuntu }

Sous Debian 13 (trixie), ou Ubuntu 25.04 et plus récentes, téléchargez
`laser-studio-pro_<version>_all.deb`, puis :

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

Le paquet utilise les bibliothèques Python du système et installe l'entrée de menu. Pour une
nouvelle version, téléchargez le nouveau paquet et refaites la même commande.

Ubuntu 22.04 et 24.04, et Debian 12, trop anciennes pour ce paquet, utilisent l'[AppImage](#appimage).

## AppImage (autres Linux) { #appimage }

L'AppImage est un seul fichier, qui se lance sans installation (x86_64) :

```bash
chmod +x LaserStudioPro-<version>-x86_64.AppImage
./LaserStudioPro-<version>-x86_64.AppImage
```

Elle a besoin de FUSE 2 pour se monter : paquet `fuse-libs` sous RHEL, Rocky Linux et AlmaLinux 9,
`libfuse2` (ou `libfuse2t64` sous Ubuntu 24.04) sous Debian et Ubuntu. Sans FUSE 2, l'option
`--appimage-extract-and-run` lance l'AppImage sans la monter.

## Droits sur le port USB (Linux) { #port-usb-linux }

Sous Linux, votre utilisateur doit appartenir au groupe `dialout` pour parler au graveur par le
port USB :

```bash
sudo usermod -aG dialout $USER
```

Fermez puis rouvrez votre session pour que le changement soit pris en compte (la commande `groups`
doit alors afficher `dialout`). Si le port n'apparaît toujours pas, essayez un autre câble USB :
certains ne servent qu'à la charge et ne transmettent pas de données.

## Depuis les sources { #sources }

Pour les autres systèmes, ou pour essayer la version en cours de développement, Laser Studio Pro se
lance depuis le dépôt git avec Python 3.10 à 3.14 :

```bash
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-linux.txt      # requirements-windows.txt sous Windows
python main.py
```

Sous Debian et Ubuntu, le module `venv` est un paquet à part : `sudo apt install python3-venv`.
Pour mettre à jour : `git pull`, puis la même commande `pip install`.

Quelques précisions :

- `numba` est facultatif : il accélère le tramage des photos (environ cent fois). Sans lui,
  l'application marche, mais le tramage est lent.
- L'environnement doit être activé (`source .venv/bin/activate`) dans chaque nouveau terminal avant
  de lancer `python main.py`.
- L'erreur `ModuleNotFoundError: No module named 'PyQt6'` alors que PyQt6 est installé vient presque
  toujours d'un environnement qui mélange deux versions de Python : supprimez `.venv` et recréez-le.
- Sous Linux, n'oubliez pas les [droits sur le port USB](#port-usb-linux).

**RHEL, Rocky Linux et AlmaLinux 9** n'ont pas PyQt6 dans leurs dépôts. En plus de l'[AppImage](#appimage),
Laser Studio Pro s'y lance depuis les sources avec le Python 3.12 de la distribution (le Python 3.9 par
défaut est trop ancien) ; une partie des bibliothèques demandées par Qt vient d'EPEL :

```bash
sudo dnf install epel-release
sudo dnf install git python3.12 xcb-util-cursor xcb-util-wm xcb-util-image xcb-util-keysyms \
    xcb-util-renderutil libxkbcommon-x11
git clone https://github.com/Jgood3d/laser-studio-pro.git
cd laser-studio-pro
python3.12 -m venv ~/laser-studio-pro-venv
~/laser-studio-pro-venv/bin/pip install -r requirements-linux.txt
~/laser-studio-pro-venv/bin/python main.py
```

## Au premier lancement

Un avertissement de sécurité demande une confirmation au démarrage : un graveur laser ne doit
jamais travailler sans surveillance. Sa case « Ne plus afficher à chaque démarrage » le limite à
un rappel tous les 30 démarrages. La fenêtre **Premiers pas** vous guide ensuite pour choisir votre
machine et vous connecter : voir le [premier démarrage](guide/premier-demarrage.md).

## Le Compagnon (Raspberry Pi)

Le Compagnon, qui permet de graver à distance depuis un Raspberry Pi (ou un PC) branché au graveur, s'installe
à part : voir la page [Compagnon](compagnon.md).
