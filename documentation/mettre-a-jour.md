# Mettre à jour, désinstaller

Une nouvelle version de Laser Studio Pro s'installe par-dessus l'ancienne : vos projets, vos machines,
vos calques et vos réglages sont gardés. Désinstaller le programme ne les efface pas non plus. Cette
page explique comment faire pour chaque système, où sont rangées vos données, et comment repartir de
zéro en cas de problème.

Les nouveautés de chaque version sont décrites dans [Nouveautés](nouveautes/index.md). Avant toute
mise à jour ou désinstallation, **fermez Laser Studio Pro**.

## Windows { #windows }

**Mettre à jour.** Téléchargez le nouvel installateur `LaserStudioPro_Setup-<version>-Windows.exe` sur
la [page des versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest) et
lancez-le. Il reprend le dossier de l'installation précédente et remplace l'ancienne version. Windows
peut de nouveau afficher « Windows a protégé votre ordinateur » : voir
[Installation](installation.md#windows) pour passer ce message.

**Désinstaller.** Ouvrez **Paramètres › Applications › Applications installées** (sous Windows 10 :
**Paramètres › Applications**), cherchez **Laser Studio Pro**, puis **Désinstaller**. L'association
des projets `.lsp` est retirée en même temps.

## macOS { #macos }

**Mettre à jour.** Téléchargez la nouvelle image disque (`…_macos_arm64.dmg` ou `…_macos_x86_64.dmg`),
ouvrez-la et glissez **LaserStudioPro** dans **Applications** ; acceptez de remplacer l'ancienne
version. macOS peut de nouveau refuser l'ouverture au premier lancement : voir
[Installation](installation.md#macos).

**Désinstaller.** Glissez **LaserStudioPro** du dossier **Applications** vers la Corbeille, puis
videz-la.

## Fedora, RHEL, CentOS Stream, Rocky Linux et AlmaLinux { #rpm }

Installé depuis le dépôt Copr (voir [Installation](installation.md#fedora)), Laser Studio Pro est un
paquet comme les autres.

**Mettre à jour.** Les nouvelles versions arrivent avec les mises à jour du système (Logiciels, ou la
commande `sudo dnf upgrade`). Pour ne mettre à jour que Laser Studio Pro :

```bash
sudo dnf upgrade laser-studio-pro
```

**Désinstaller.**

```bash
sudo dnf remove laser-studio-pro
```

Pour retirer aussi le dépôt Copr :

```bash
sudo dnf copr remove alemorvan/laser-studio-pro
```

## Debian et Ubuntu (paquet .deb) { #debian }

**Mettre à jour.** Téléchargez le nouveau `laser-studio-pro_<version>_all.deb`, puis refaites la même
commande qu'à l'installation :

```bash
sudo apt install ./laser-studio-pro_<version>_all.deb
```

**Désinstaller.**

```bash
sudo apt remove laser-studio-pro
```

## AppImage { #appimage }

**Mettre à jour.** Téléchargez la nouvelle AppImage, rendez-la exécutable
(`chmod +x LaserStudioPro-<version>-x86_64.AppImage`), lancez-la, puis supprimez l'ancienne.

**Désinstaller.** Supprimez simplement le fichier `.AppImage` : rien d'autre n'a été installé.

## Depuis les sources { #sources }

**Mettre à jour.** Dans le dossier du dépôt, l'environnement activé :

```bash
git pull
pip install -r requirements-linux.txt      # requirements-windows.txt sous Windows
```

**Désinstaller.** Supprimez le dossier du dépôt (l'environnement `.venv` est dedans).

## Où sont vos données { #donnees }

Vos **projets** (`.lsp`) sont là où vous les avez enregistrés : aucune des opérations de cette page n'y
touche. Le reste est rangé dans deux endroits, qui restent en place après une désinstallation.

**Les préférences** : la machine choisie et ses profils, les calques et les matériaux, la langue, le
thème, la disposition de la fenêtre, les projets récents.

| Système | Emplacement |
|---|---|
| Windows | base de registre, clé `HKEY_CURRENT_USER\Software\LaserStudioPro` |
| macOS | dossier `~/Library/Preferences/`, fichiers `com.laserstudiopro.UIConfig.plist`, `com.laserstudiopro.MachineConfig.plist` et `com.laserstudiopro.AppConfig.plist` |
| Linux | dossier `~/.config/LaserStudioPro/` |

**Les données** : la sauvegarde automatique du projet en cours, la file d'attente, l'historique des
gravures, les macros, vos propres machines (dossier `machines`), les réglages des caméras, vos
préréglages (d'image, de texte, de boîte), les vignettes de la bibliothèque de modèles et la bibliothèque
téléchargée, s'il y en a une (dossier `library-downloaded`).

| Système | Emplacement |
|---|---|
| Windows | `%APPDATA%\LaserStudioPro\` |
| macOS | `~/Library/Application Support/LaserStudioPro/` |
| Linux | `~/.local/share/LaserStudioPro/` |

Le menu **Aide › Journal de diagnostic…** affiche le chemin exact du dossier des données sur votre
ordinateur (ligne « Données »).

Les modèles de la bibliothèque sont fournis avec le programme : ils sont remplacés à chaque mise à
jour, sans que vous ayez rien à faire. Entre deux versions, le bouton **Mettre à jour…** de la bibliothèque
[reçoit les nouveaux modèles](aide/outil-bibliotheque.md#mettre-a-jour).

**Pour changer d'ordinateur ou garder une copie**, exportez vos matériaux (étape **Configurer**,
fichier `.json`) et vos macros (**Fichier › Paramètres…**, page **Macros**, fichier `.yaml`), ou
copiez le dossier des données.

## Repartir de zéro { #repartir-de-zero }

Si Laser Studio Pro se comporte bizarrement (fenêtre mal placée, réglages incohérents, plantage au
démarrage), vous pouvez lui faire tout oublier pour le retrouver comme au premier lancement. Mieux vaut
**renommer** les dossiers que les supprimer : vous pourrez revenir en arrière.

1. Fermez Laser Studio Pro.
2. Mettez de côté les **préférences**, selon votre système (voir juste dessous).
3. Relancez Laser Studio Pro. La fenêtre **Premiers pas** revient : choisissez votre machine comme au
   premier jour (voir le [premier démarrage](guide/premier-demarrage.md)).
4. Si le problème continue, fermez de nouveau l'application et renommez aussi le dossier des
   **données** (tableau ci-dessus). Attention : vous perdez alors la sauvegarde automatique, la file
   d'attente, l'historique, les macros et vos machines ajoutées, sauf à les reprendre dans le dossier
   renommé.

**Sous Linux**, renommez le dossier `~/.config/LaserStudioPro/`, par exemple en
`LaserStudioPro.ancien`.

**Sous Windows**, les préférences sont dans la base de registre. Ouvrez l'éditeur du registre (touche
Windows, tapez `regedit`), allez à `HKEY_CURRENT_USER\Software\LaserStudioPro`, faites **Fichier ›
Exporter** pour en garder une copie, puis supprimez la clé `LaserStudioPro`. Pour revenir en arrière,
un double-clic sur le fichier exporté la remet en place.

**Sous macOS**, tapez dans le Terminal. Les trois premières lignes gardent une copie sur le Bureau ;
les trois suivantes effacent les préférences :

```bash
defaults export com.laserstudiopro.UIConfig ~/Desktop/UIConfig.plist
defaults export com.laserstudiopro.MachineConfig ~/Desktop/MachineConfig.plist
defaults export com.laserstudiopro.AppConfig ~/Desktop/AppConfig.plist
defaults delete com.laserstudiopro.UIConfig
defaults delete com.laserstudiopro.MachineConfig
defaults delete com.laserstudiopro.AppConfig
```

Si rien n'y fait, demandez de l'aide en joignant le journal de diagnostic : voir
[Obtenir de l'aide](obtenir-de-l-aide.md).
