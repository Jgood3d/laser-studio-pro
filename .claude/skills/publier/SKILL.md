---
name: publier
description: Publier une nouvelle version de Laser Studio Pro (X.Y.Z) - branche release/X.Y.Z, tools/release.py qui met la version partout et range les fragments de changelog.d/ dans le CHANGELOG, rédaction des notes de version et de la fiche AppStream, tests, MR vers Dev puis main, tag. À suivre dès qu'une demande parle de sortir, publier, préparer ou taguer une version (« on sort la 3.0.4 », « prépare la release », « pose le tag »), ou de changer le numéro de version.
---

# Publier une version de Laser Studio Pro

Suis aussi le skill `contribuer` (dépôt à jour, vérifications). La procédure
de référence est dans `BUILD.md`, partie « Publier une version » ; ce skill
dit comment la mener.

Ne change jamais un numéro de version à la main : `tools/release.py` le fait
partout à la fois, et `tests/test_release_consistency.py` vérifie qu'ils
concordent.

## 1. Choisir le numéro

Lance `python tools/release.py --apercu` : il montre les changements en
attente dans `changelog.d/`. S'il n'y a que des corrections, c'est une
version corrective (Z + 1) ; avec des nouveautés, propose Y + 1. Fais valider
le numéro avant d'aller plus loin. Aucun fragment : rien à publier, dis-le.

## 2. Préparer

```bash
git fetch upstream
git switch -c release/X.Y.Z upstream/Dev
python tools/release.py X.Y.Z
```

Le script met à jour `APP_VERSION`, le `CHANGELOG.md`, le spec RPM, la fiche
AppStream, la carte des signaux, et écrit des brouillons. Il ne commite rien.

## 3. Rédiger les brouillons

Remplace chaque marque « À ÉCRIRE » / « TO WRITE » ; prends exemple sur la
version précédente dans chaque fichier, pour garder le ton et la longueur :

| Fichier | Quoi |
|---|---|
| `RELEASE_NOTES_X.Y.Z.md` | une phrase qui présente la version ; les titres des rubriques (Nouveautés, Modifications, Corrections), resserrés et suivis d'une courte explication. C'est le texte de la release GitHub. |
| `documentation/nouveautes/index.md` | ajouter `RELEASE_NOTES_X.Y.Z.md` en tête de la liste des notes incluses (page « Nouveautés » du site ; oubliée pour la 3.0.7) |
| `packaging/linux/*.metainfo.xml`, première `<release>` | un seul paragraphe `<p>` en anglais, comme les versions précédentes |

Écris pour l'utilisateur : ce qu'il voit et ce qu'il peut faire, sans noms de
fichiers ni de fonctions. Les README ne listent pas les nouveautés (ils renvoient
à la page des releases) : n'y ajoute pas de section par version.

## 4. Vérifier

```bash
appstreamcli validate --no-net packaging/linux/io.github.jgood3d.LaserStudioPro.metainfo.xml
ruff check src tools tests main.py
QT_QPA_PLATFORM=offscreen python tools/run_tests.py --strict
git diff --stat
```

`test_release_consistency` échoue tant qu'il reste un brouillon. Relis
`git diff` : fragments supprimés, section du CHANGELOG à sa place, entrée du
`%changelog` du spec au nom de la bonne personne.

## 5. Publier

1. Commit `chore(release): version X.Y.Z`, push, MR de `release/X.Y.Z`
   vers `Dev`.
2. Une fois fusionnée : MR de `Dev` vers `main`.
   **Première version avec la documentation Zensical, une seule fois** :
   avant de fusionner cette MR, demande au propriétaire du dépôt (Julien,
   seul à pouvoir le faire) de passer *Settings › Pages › Build and
   deployment › Source* sur **GitHub Actions** ; sinon le job `deploy` du
   workflow Documentation échoue au push sur `main`. Après la fusion,
   vérifie que ce workflow est vert sur `main` et que
   https://jgood3d.github.io/laser-studio-pro/ montre le nouveau site.
   Une fois fait, retire ce paragraphe (ici et dans BUILD.md).
3. Une fois fusionnée, et le workflow **RPM** vert sur `main` (sinon le
   build Copr échouera, et un tag ne se déplace jamais) : tag sur `main`, à
   poser seulement sur demande :
   ```bash
   git fetch upstream && git switch --detach upstream/main
   git tag -a vX.Y.Z -m "Version X.Y.Z" && git push upstream vX.Y.Z
   ```
4. Le workflow Release compile tout et crée une release **en brouillon** :
   la personne qui publie la relit et clique sur « Publish release ».

Le paquet Copr (Fedora, EPEL) ne se construit que sur demande explicite : voir
`packaging/fedora/README.md`.

## Hors de ce skill

Laser Studio Compagnon a son propre numéro (`__version__` dans
`src/laser_compagnon/__init__.py`) : `tools/release.py` n'y touche pas.
