# Paquet RPM pour Fedora (Copr)

`laser-studio-pro.spec` installe Laser Studio Pro et Stencil Studio avec les
bibliothèques Python de Fedora (PyQt6, OpenCV, NumPy…), sans PyInstaller :
le paquet ne pèse que quelques Mo, et les bibliothèques sont mises à jour
par Fedora.

Il est publié sur Copr, le service de dépôts RPM de Fedora, dans le projet
[alemorvan/laser-studio-pro](https://copr.fedorainfracloud.org/coprs/alemorvan/laser-studio-pro/) :

```bash
sudo dnf copr enable alemorvan/laser-studio-pro
sudo dnf install laser-studio-pro
```

## Choix du paquet

- **OpenCV** : Fedora le fournit sous le nom `opencv` (`python3-opencv`, avec
  les modules contrib dont `ximgproc`), sans variante headless ; le spec
  remplace `opencv-contrib-python-headless` dans `pyproject.toml` au moment
  de la construction.
- **Polices** : les règles de Fedora interdisent d'embarquer une police déjà
  empaquetée. Dancing Script (`resources/fonts/`, pour les modèles de la
  bibliothèque) est retiré au profit d'`impallari-dancing-script-fonts`, que
  Qt trouve sous le même nom. **Rubik reste embarqué**, sous Fedora aussi
  (`Provides: bundled(font(rubik))`, licence OFL-1.1) : les fichiers statiques
  de `google-rubik-fonts` (version de 2020) donnent des contours vides dans Qt,
  donc des textes vides dans les modèles et les générateurs ; à remplacer par
  `font(rubik)` quand une version corrigée sera dans Fedora. Le
  `fonts/DejaVuSans-Bold.ttf` de Stencil Studio devient un lien vers la police
  de `dejavu-sans-fonts`.
  Sous EPEL 10 (CentOS Stream 10, Rocky Linux 10), qui n'a pas encore le
  paquet de Dancing Script, le spec le garde aussi (`%if 0%{?fedora}`) ; à
  retirer quand il aura une branche epel10.
- **Modèle de détourage** (`models/u2netp.onnx`) : pas dans le paquet. Le
  dossier installé n'étant pas modifiable, Stencil Studio le télécharge de
  toute façon dans `~/.local/share/StencilStudio/models` au premier usage de
  la détection du sujet par IA.
- **Dépendances facultatives** : `python3-onnxruntime` (détection du sujet par
  IA dans Stencil Studio) est seulement suggéré : il exige `sympy`, qui
  recommande LaTeX et matplotlib, soit plus de 200 paquets et environ 1 Go.
  Pour l'avoir : `sudo dnf install --setopt=install_weak_deps=False
  python3-onnxruntime` (sans LaTeX). `numba` (accélération du tramage)
  n'existe pas dans Fedora 44 ; l'application s'en passe.
- **Poids restant** : le `python3-opencv` de Fedora dépend de tous les modules
  d'OpenCV, y compris `opencv-viz` (affichage 3D, inutilisé ici) qui entraîne
  VTK, OpenCASCADE, PDAL et Qt 5. `python3-pyqtgraph` exige aussi PyQt5. Ce
  sont des choix des paquets Fedora : le spec ne peut pas les éviter.
- **Entrée de menu et fiche AppStream** : celles de `packaging/linux/`.

## Construire et vérifier en local

Prérequis : `sudo dnf install rpm-build rpmlint mock`.

```bash
# Paquet source depuis le commit courant (version X.Y.Z^AAAAMMJJ.<nombre de commits>git<commit>)
make -f .copr/Makefile srpm outdir=dist/srpm

# Construction dans un Fedora 44 propre, comme sur Copr (tests compris)
mock -r fedora-44-x86_64 --resultdir=dist/rpm --rebuild dist/srpm/*.src.rpm

# Vérification des règles Fedora
rpmlint packaging/fedora/laser-studio-pro.spec dist/rpm/*.rpm

# Installation pour essayer
sudo dnf install dist/rpm/laser-studio-pro-*.noarch.rpm
```

`--without tests` (à `rpmbuild` ou `mock`) saute les tests, pour aller plus
vite pendant la mise au point.

## Publier sur Copr

Le projet a été créé une fois pour toutes, avec un paquet construit depuis la
branche `main` du dépôt GitHub par `.copr/Makefile` (méthode « make srpm ») :
le Copr ne reçoit que les versions stables, pas le développement en cours de
`Dev`.

```bash
copr-cli create laser-studio-pro \
    --chroot fedora-43-x86_64 --chroot fedora-44-x86_64 --chroot fedora-45-x86_64 \
    --chroot fedora-43-aarch64 --chroot fedora-44-aarch64 --chroot fedora-45-aarch64 \
    --description "Laser Studio Pro: prepare and engrave images and drawings on GRBL lasers"
copr-cli add-package-scm laser-studio-pro --name laser-studio-pro \
    --clone-url https://github.com/Jgood3d/laser-studio-pro --commit main \
    --method make_srpm --spec packaging/fedora/laser-studio-pro.spec \
    --webhook-rebuild off
```

Pas de reconstruction automatique (`--webhook-rebuild off`) : un push sur `main`
ne lance rien. Le build se lance à la main, une fois la version vérifiée avec
mock (voir plus haut), juste après la création du tag `v<version>` sur `main` :

```bash
copr-cli build-package laser-studio-pro --name laser-studio-pro
```

Le commit construit porte alors le tag de la version du spec : `.copr/Makefile`
fait le paquet de la version publiée (`laser-studio-pro-X.Y.Z-1`).
Sans ce tag (build lancé entre deux versions), il fait une version de
développement `<version>^AAAAMMJJ.<nombre de commits>git<commit>`.

Essayer une autre branche sans changer le paquet (par exemple celle d'une pull
request) :

```bash
copr-cli buildscm laser-studio-pro --clone-url <dépôt> --commit <branche> \
    --method make_srpm --spec packaging/fedora/laser-studio-pro.spec
```

Le paquet est noarch, mais `dnf copr enable` cherche la version
correspondant à l'architecture de la machine : d'où les chroots aarch64
(Raspberry Pi, Mac Apple Silicon sous Asahi).

Pas de chroot rawhide : la version en développement de Fedora casse
régulièrement des dépendances qui ne sont pas les nôtres (OpenCV, VTK), et
l'échec bloquait le statut de chaque construction. Les versions stables
suffisent ; on ajoutera la suivante (`copr-cli modify --chroot …`, en
redonnant toute la liste) à sa sortie.

## EPEL 10 (CentOS Stream 10, Rocky Linux 10, AlmaLinux 10)

Le même spec construit pour EL 10, avec deux différences, provisoires tant
qu'EPEL 10 n'a pas les paquets correspondants :

- **Polices Rubik et Dancing Script** embarquées (voir « Choix du paquet »).
- **Deux dépendances reconstruites dans le Copr**, qui n'ont pas de branche
  epel10 dans Fedora :
  - `python-svg-path`, le paquet Fedora tel quel ;
  - `python-pyqtgraph`, d'après `epel10/python-pyqtgraph.spec` : le paquet
    Fedora exige PyQt5 et pyopengl (absent d'EPEL 10), et ses tests
    pytest-xvfb (absent aussi). Le spec allégé dépend de PyQt6 seulement, sans
    documentation ni tests amont, avec un essai du graphique 2D. Sa
    `Release: 0.1` le laisse remplacer par le paquet officiel s'il arrive.

Essai en local, les trois à la chaîne :

```bash
dnf download --source python3-svg-path python3-pyqtgraph   # sources de Fedora
spectool -g -C dist/srpm packaging/fedora/epel10/python-pyqtgraph.spec
rpmbuild -bs packaging/fedora/epel10/python-pyqtgraph.spec \
    --define "_sourcedir dist/srpm" --define "_srcrpmdir dist/srpm" --define "dist .el10"
make -f .copr/Makefile srpm outdir=dist/srpm
mock -r rocky+epel-10-x86_64 --chain --localrepo=dist/el10 \
    python-svg-path-*.src.rpm dist/srpm/python-pyqtgraph-*.src.rpm dist/srpm/laser-studio-pro-*.src.rpm
```

Sur Copr, ajouter les chroots EPEL 10 (`copr-cli list-chroots | grep epel-10`)
au projet, construire d'abord les deux dépendances, puis Laser Studio Pro :

```bash
copr-cli build-distgit laser-studio-pro --name python-svg-path --commit rawhide \
    --chroot epel-10-x86_64 --chroot epel-10-aarch64
copr-cli build laser-studio-pro dist/srpm/python-pyqtgraph-*.src.rpm \
    --chroot epel-10-x86_64 --chroot epel-10-aarch64
```

## Laser Studio Compagnon

Le Compagnon a son propre spec (`packaging/compagnon/laser-studio-compagnon.spec`, détails dans
`packaging/compagnon/README.md`), construit dans le même Copr par le même `.copr/Makefile`. À ajouter une
fois au projet, sans reconstruction automatique comme Laser Studio :

```bash
copr-cli add-package-scm laser-studio-pro --name laser-studio-compagnon \
    --clone-url https://github.com/Jgood3d/laser-studio-pro --commit main \
    --method make_srpm --spec packaging/compagnon/laser-studio-compagnon.spec \
    --webhook-rebuild off
```

Pour EPEL 10, construire d'abord ses deux dépendances absentes d'EPEL, puis le Compagnon :

```bash
copr-cli build-distgit laser-studio-pro --name python-flask-httpauth --commit f44 \
    --chroot epel-10-x86_64 --chroot epel-10-aarch64
copr-cli build-distgit laser-studio-pro --name python-zeroconf --commit f44 \
    --chroot epel-10-x86_64 --chroot epel-10-aarch64
copr-cli build-package laser-studio-pro --name laser-studio-compagnon
```

Sur un tag `v*` de Laser Studio, le paquet est la version publiée du Compagnon (celle de
`src/laser_compagnon/__init__.py`, vérifiée par le spec) ; sinon une version de développement.

## À chaque nouvelle version

`python tools/release.py X.Y.Z` (voir `BUILD.md`) met `laser-studio-pro.spec` à
jour : `base_version` égale à `APP_VERSION`, `Release:` remise à `1%{?dist}`, et
une entrée « Version X.Y.Z » en tête du `%changelog` (en anglais). Une
version de développement (Copr) ajoute `^AAAAMMJJ.<nombre de commits>git<commit>`
à la version, comme le demandent les règles Fedora pour les instantanés. Le reste (archive, dépendances) suit tout seul.
