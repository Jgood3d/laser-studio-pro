# Compiler Laser Studio Pro

Ce guide explique comment installer les dépendances et compiler l'application
en exécutable autonome, sur Windows et sur Linux, en évitant les pièges de
modules manquants ou de conflits de bibliothèques (DLL).

> **Important** : PyInstaller ne fait pas de cross-compilation. Un exécutable
> compilé sur Linux ne fonctionne que sur Linux, un exécutable compilé sur
> Windows ne fonctionne que sur Windows. Il faut lancer la compilation
> **sur chaque OS cible** (ou dans une VM / conteneur de cet OS).

Les scripts de compilation sont rangés dans `packaging/`, un dossier par
système :

| Système | Script | Résultat |
|---|---|---|
| Windows | `packaging\windows\build.bat`, puis `packaging\windows\setup.iss` (Inno Setup) pour l'installateur | `dist\LaserStudioPro\` |
| Linux | `packaging/linux/build-linux.sh` (`--onedir` pour un dossier), puis `packaging/linux/build-appimage.sh` pour l'AppImage | `dist/LaserStudioPro`, `dist/LaserStudioPro-VERSION-x86_64.AppImage` |
| Windows et Linux | `packaging/pyinstaller/LaserStudioPro.spec` (réglages communs, utilisés par les deux scripts) | |
| macOS | `packaging/macos/build_macos.sh` (voir `packaging/macos/README.md`) | `dist/LaserStudioPro.app` |

Ils se lancent depuis n'importe quel dossier et travaillent à la racine du
dépôt. Windows et Linux partagent les mêmes réglages de compilation,
dans `packaging/pyinstaller/LaserStudioPro.spec` : fichiers embarqués
(`src/laser_studio/resources/`, Stencil Studio), modules déclarés, et filtre
des fichiers inutiles (`packaging/pyinstaller/bundle_filter.py`, utilisé
aussi par le `.spec` macOS). Voir [Taille de l'exécutable](#taille-de-lexécutable).

---

## Publier une version (GitHub Actions)

Les binaires des versions sont compilés par GitHub, pas à la main :

- `.github/workflows/tests.yml` : tests sur chaque MR et chaque push vers
  `Dev` et `main` ;
- `.github/workflows/release.yml` : sur un tag `vX.Y.Z`, tests, puis
  compilation Linux (AppImage), Windows (installeur Inno Setup) et macOS
  (`.dmg` arm64 et x86_64), et **release en brouillon** avec ces fichiers.
  Lancé à la main (onglet Actions), il compile sans publier : les fichiers
  sont dans les artefacts du run ;
- `.github/workflows/macos-build.yml` : compilation macOS de contrôle sur
  les MR vers `main` ;
- `.github/workflows/rpm.yml` : paquet RPM construit comme Copr (Fedora et
  EL10, même SRPM, mêmes dépendances, même `%check`) sur les MR vers `main` et
  chaque push sur `main`. À rendre obligatoire pour fusionner dans `main` : un
  job vert ici veut dire un build Copr vert ;
- `.github/workflows/docs.yml` : site de documentation (Zensical) construit
  sur chaque MR et chaque push vers `Dev` et `main` (artefact), et publié sur
  GitHub Pages à chaque push sur `main` ;
- `.github/workflows/library.yml` : bibliothèque de modèles, publiée sans
  nouvelle version du logiciel (voir ci-dessous).

Pour sortir la version X.Y.Z :

1. sur une branche `release/X.Y.Z` partie de `Dev` :
   ```bash
   python tools/release.py X.Y.Z
   ```
   Le script fait tout ce qui porte le numéro de version (les tests vérifient
   qu'ils concordent) :
   - `APP_VERSION` dans `src/laser_studio/core/version.py`, la seule source
     lue par les scripts de compilation et le spec PyInstaller ;
   - section `## [X.Y.Z] — date` de `CHANGELOG.md`, faite des fragments de
     `changelog.d/` (qu'il supprime) ;
   - spec RPM `packaging/fedora/laser-studio-pro.spec` (`base_version`,
     `Release: 1`, entrée `%changelog`) ;
   - une `<release>` en tête de `<releases>` dans
     `packaging/linux/io.github.jgood3d.LaserStudioPro.metainfo.xml` ;
   - brouillon de `RELEASE_NOTES_X.Y.Z.md`, le texte de la release GitHub
     (les README ne listent pas les nouveautés : ils renvoient aux releases) ;
   - carte des signaux (`docs/architecture/signaux.*`), régénérée une fois
     par version.
2. remplacer les marques « À ÉCRIRE » / « TO WRITE » des brouillons (notes de
   version, description anglaise de la fiche AppStream) :
   `tests/test_release_consistency.py` échoue tant qu'il en reste. Relire
   `git diff`, lancer les tests, commiter (`chore(release): version X.Y.Z`),
   puis MR de `release/X.Y.Z` vers `Dev` ;
3. une fois fusionnée, MR de `Dev` vers `main`.
   Après la fusion, sur `main`,
   poser et pousser le tag : `git tag -a vX.Y.Z -m "Version X.Y.Z"` puis
   `git push origin vX.Y.Z` (le tag doit être égal à `APP_VERSION`) ;
4. attendre la fin du workflow Release, relire le brouillon dans
   *Releases*, puis cliquer sur **Publish release**.

`python tools/release.py --apercu` montre, à tout moment, la section du
CHANGELOG que donneront les fragments en attente.

### Bibliothèque de modèles

Un push sur `Dev` ou `main` qui change `src/laser_studio/resources/library/`
met à jour une release permanente, que Laser Studio Pro lit par le bouton
**Mettre à jour…** de la bibliothèque : « Bibliothèque (dev) » (tag
`bibliotheque-dev`, pre-release) ou « Bibliothèque (stable) » (tag
`bibliotheque-stable`). Le workflow teste les modèles, construit le zip
(`tools/library_release.py build`), puis le publie (`publish`) : zip,
`SHA256SUMS`, et le manifeste `dev.json` ou `stable.json` en dernier. Les trois
derniers zips sont gardés. Même contenu : rien n'est publié. Un échec laisse
l'ancienne bibliothèque en ligne ; relancer le workflow suffit.

- Ne pas supprimer ces releases ni leurs tags, et ne jamais les marquer
  « Latest » : les boutons de téléchargement pointent vers `releases/latest`.
- Ne pas activer les releases immuables (*Settings › General › Releases*) :
  les fichiers ne pourraient plus être remplacés.
- Le manifeste porte `APP_VERSION` : un logiciel plus récent garde sa propre
  bibliothèque. Après un correctif publié sans passer par `Dev`, celle de `Dev`
  est donc ignorée par cette version, jusqu'au premier changement de la
  bibliothèque qui suit la reprise du nouveau numéro dans `Dev`.

### Signature du binaire Windows (SignPath)

Sans signature, Windows SmartScreen avertit à l'installation et au premier
lancement. La [SignPath Foundation](https://signpath.org/) signe
gratuitement les projets libres. **Première candidature refusée en
décembre 2026** (projet pas encore assez connu) : les fichiers Windows ne
sont pas signés, et la page Installation du site explique comment passer
l'avertissement. Les étapes ci-dessous restent valables pour une prochaine
candidature. La politique de signature du projet est
dans [`CODE_SIGNING.md`](CODE_SIGNING.md) ; l'exe porte déjà le nom de
produit « Laser Studio Pro » et la version (`windows_version_info` dans
`packaging/pyinstaller/LaserStudioPro.spec`, vérifiés par le workflow
Release).

Étapes, dans l'ordre :

1. activer l'authentification à deux facteurs sur les comptes GitHub de
   l'équipe (SignPath l'exige) ;
2. publier une première version **non signée** (tag `v3.0.0`, release
   publiée) : SignPath ne signe que ce qui est déjà publié sous cette forme ;
3. le `README.md` (page d'accueil du projet, en anglais) et sa version
   française `README_FR.md` renvoient déjà vers `CODE_SIGNING.md`, dans
   « For developers » / « Pour les développeurs » ;
4. candidater sur [signpath.org/apply](https://signpath.org/apply) ; la
   réponse prend de quelques jours à quelques semaines, sans recours en cas
   de refus ;
5. une fois accepté : relier le dépôt dans SignPath, ajouter le secret
   `SIGNPATH_API_TOKEN` au dépôt, et une étape de signature
   (`signpath/github-action-submit-signing-request`) dans le job Windows de
   `release.yml`, avant la création de l'installeur puis sur l'installeur ;
6. à chaque version, un approbateur valide la demande de signature dans
   SignPath.

L'AppImage est compilée dans un conteneur Rocky Linux 9 : elle tourne sur
les distributions dont la glibc est au moins 2.34 (RHEL, Rocky Linux et
AlmaLinux 9+, Ubuntu 22.04+, Debian 12+, Fedora 35+). Pas de base plus
ancienne : les roues PyQt6 de PyPI demandent la glibc 2.34
(`manylinux_2_34`). L'utilisateur doit être dans le groupe `dialout` pour accéder
au port série.

---

## Windows

### 1. Installer Python
Télécharger Python 3.12 (ou plus récent, jusqu'à 3.14) depuis [python.org](https://www.python.org/downloads/)
et cocher **"Add Python to PATH"** pendant l'installation.

### 2. Créer un environnement virtuel (recommandé)
```powershell
python -m venv venv
venv\Scripts\activate

---

## Windows

### 1. Installer Python
Télécharger Python 3.12 (ou plus récent, jusqu'à 3.14) depuis [python.org](https://www.python.org/downloads/)
et cocher "Add Python to PATH" pendant l'installation.

### 2. Créer un environnement virtuel (recommandé)
```powershell
python -m venv venv
venv\Scripts\activate
```

### 3. Installer les dépendances
```powershell
pip install -r requirements-windows.txt
pip install pyinstaller
```

### 4. Compiler
Le plus simple : `packaging\windows\build.bat` (Stencil Studio compris).
À la main, depuis la racine du projet :
```powershell
pyinstaller --noconfirm packaging\pyinstaller\LaserStudioPro.spec
```
Le code (`core.paths.find_resource`) cherche les images dans `resources/` à
côté de l'exécutable, puis dans le bundle PyInstaller, où le `.spec` les a
embarquées : pas besoin de les copier dans `dist\` après coup.

> Une image absente de `resources/` n'empêche pas la compilation : pour
> l'icône, le code passe au suivant dans sa liste de repli (`.ico` →
> `_256.png` → `_512.png`) et n'affiche une image manquante que si aucune
> n'est trouvée du tout.

### 5. Résultat
Le dossier `dist\LaserStudioPro\`, avec `LaserStudioPro.exe` (base de
l'installeur Inno Setup).

---

## Linux

### 1. Installer Python et les dépendances système
```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
```
PyQt6 a besoin de quelques bibliothèques système graphiques. Si l'appli ne
se lance pas après installation avec une erreur `libEGL` ou `xcb`, installer :
```bash
sudo apt install libxcb-cursor0 libxcb-xinerama0 libgl1
```

### 2. Créer un environnement virtuel (recommandé)
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Installer les dépendances
```bash
pip install -r requirements-linux.txt
pip install pyinstaller
```

### 4. Compiler
Le plus simple : `packaging/linux/build-linux.sh` (Stencil Studio compris ;
`--onedir` pour un dossier). À la main, depuis la racine du projet :
```bash
pyinstaller --noconfirm packaging/pyinstaller/LaserStudioPro.spec               # dossier
LSP_ONEFILE=1 pyinstaller --noconfirm packaging/pyinstaller/LaserStudioPro.spec # exécutable unique
```

### 5. Résultat
L'exécutable se trouve dans le dossier `dist/` sous le nom `LaserStudioPro`
(à rendre exécutable si besoin : `chmod +x dist/LaserStudioPro`).

### 6. AppImage (recommandé pour distribuer)
```bash
packaging/linux/build-linux.sh --onedir
packaging/linux/build-appimage.sh            # version : APP_VERSION
```
Résultat : `dist/LaserStudioPro-VERSION-x86_64.AppImage`, un seul fichier,
qui démarre sans décompression dans `/tmp`. Le script télécharge
`appimagetool` dans `build/` (ou utilise celui indiqué par la variable
`APPIMAGETOOL`).

L'entrée de menu vient de `packaging/linux/io.github.jgood3d.LaserStudioPro.desktop`,
commune aux paquets Linux : son nom suit l'identifiant `APP_ID` de
`src/laser_studio/core/version.py`, et le script remplace seulement la
commande (`Exec`) par l'exécutable `LaserStudioPro`. La fiche AppStream
`packaging/linux/io.github.jgood3d.LaserStudioPro.metainfo.xml` (description,
captures de `docs/`, versions) est copiée dans `usr/share/metainfo/`.
Après une modification de l'un ou de l'autre :
```bash
desktop-file-validate packaging/linux/io.github.jgood3d.LaserStudioPro.desktop
appstreamcli validate --no-net packaging/linux/io.github.jgood3d.LaserStudioPro.metainfo.xml
```

### 7. Paquet RPM (Fedora, Copr)
Le spec `packaging/fedora/laser-studio-pro.spec` installe l'application avec
les bibliothèques de Fedora (pas de PyInstaller). Construction, vérification
et publication sur Copr : `packaging/fedora/README.md`.

---

## Taille de l'exécutable

Mesures du 2026-11-15, compilation Linux en dossier : **1 065 Mo → 894 Mo**
décompressés (environ 464 → 395 Mo compressés). Notre code et nos images
pèsent moins de 10 Mo : tout le reste vient des bibliothèques.

Depuis le retrait de la version web de Stencil Studio (2026-12-27),
**QtWebEngine** (un navigateur Chromium complet) n'est plus embarqué, ni
QtQuick, QtQml, QtPositioning et QtWebChannel qu'il retenait : le dossier
Linux passe de 937 à 680 Mo décompressés (−258 Mo, dont 204 Mo pour la
seule bibliothèque QtWebEngineCore).

Ce qui est retiré :

- **les fichiers inutilisés** (`bundle_filter.py`) : les modules Qt QML
  (Quick 3D, styles QML, multimédia, synthèse vocale… ; l'application
  n'utilise que des widgets), le dossier `qml/`, et les traductions de Qt
  autres que français, anglais, allemand et espagnol ;
- **`opencv-contrib-python-headless`** au lieu d'`opencv-contrib-python` : le
  même OpenCV (avec le module `ximgproc` de la vectorisation « ligne
  centrale »), sans ses fenêtres (`cv2.imshow`…), que le code n'utilise pas.
  Il évite d'embarquer une deuxième copie de Qt (Qt5) avec OpenCV.

Ce qui reste, et pourquoi :

- **numba** (llvmlite, ~170 Mo décompressés) : sans lui, le tramage d'une
  image de 100 × 100 mm passe de 5–8 ms à 0,5–1,1 s, et de 12–20 ms à
  1–2,4 s pour 150 × 150 mm. Il se recalcule à chaque réglage de l'onglet
  « Graver une image » : on le garde ;
- **OpenCV**, scipy, numpy, et Qt lui-même.

**À éviter : UPX**, souvent proposé pour compresser les exécutables : il
casse régulièrement les bibliothèques Qt et déclenche de fausses alertes
d'antivirus.

---

## Notes communes aux deux OS

- **Avant de recompiler après une modification du code**, supprimer le cache
  de la compilation précédente pour être sûr que PyInstaller reparte propre :
  ```powershell
  rmdir /s /q build dist
  ```
  (sous Linux : `rm -rf build dist` ; les scripts le font eux-mêmes)
- L'exécutable unique (`LSP_ONEFILE=1`) est plus lent à démarrer : il se
  décompresse dans un dossier temporaire à chaque lancement. Le dossier
  (par défaut) démarre bien plus vite.
- Si `numba` (optionnel) échoue à l'installation ou pendant la compilation,
  le retirer de `requirements-*.txt` : l'application fonctionne sans, mais le
  tramage devient environ cent fois plus lent (voir ci-dessous).
- **Bannière/icône introuvable dans la boîte "À propos"** : vérifier que
  `--add-data` a bien été utilisé à la compilation (voir ci-dessus), *ou* que
  le fichier image est copié directement dans le dossier `dist/` à côté de
  l'exécutable (les deux méthodes fonctionnent). Attention à l'extension
  réelle du fichier : Windows masque les extensions connues par défaut, donc
  un fichier qui *semble* s'appeler `laser_studio_pro_banner.png` dans
  l'Explorateur peut en réalité être `laser_studio_pro_banner.png.png`.
  Vérifier avec `dir laser_studio_pro_banner*` dans une invite de commandes.
