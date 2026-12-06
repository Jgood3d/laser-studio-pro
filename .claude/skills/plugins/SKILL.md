---
name: plugins
description: Règles des plugins de Laser Studio Pro (outils de l'éditeur vectoriel - boîte, puzzle, boules de Noël, porte-clés, dessous de verre, guirlande…) - créer un outil, modifier un outil existant, déplacer un outil dans son dossier de plugin, ajouter une aide à plugin_api ou plugin_ui, et respecter la séparation entre l'application et ses plugins. À suivre dès qu'une demande touche un générateur ou un outil du menu Outils de l'éditeur vectoriel, src/laser_studio_plugins/, plugin_api.py, plugin_ui.py, plugin_loader.py ou controllers/generators.py, même pour un petit changement (« ajoute un réglage à la boîte », « corrige le texte du puzzle », « nouveau générateur »). À utiliser avec le skill contribuer, qui reste valable (mise à jour du dépôt, PEP 8, documentation, vérifications).
---

# Plugins de Laser Studio Pro

Suis aussi le skill `contribuer` : mettre le dépôt à jour avant de toucher un
fichier, PEP 8, documentation, vérifications avant commit. Avec Julien, qui
n'est pas développeur, explique simplement ce que tu fais et pourquoi.

## Le principe

Chaque outil de l'éditeur vectoriel est un **plugin** : un dossier dans
`src/laser_studio_plugins/tools/`. Au démarrage, `laser_studio/plugin_loader.py`
parcourt ces dossiers et l'application affiche chaque outil d'elle-même dans :

- la fenêtre des générateurs (après la page « Bibliothèque ») ;
- le menu Outils ;
- l'accueil du canevas vide de l'éditeur ;
- la liste des boutons proposés pour la barre d'outils.

**L'application ne cite aucun outil par son nom.** Ajouter un outil, c'est
créer un dossier ; le retirer, c'est supprimer ce dossier. Avant ce système,
un outil était recopié dans huit fichiers, et un oubli passait sans erreur (le
dessous de verre et la guirlande manquaient à la barre d'outils).

## Où va quoi

Un outil complet, sur le modèle de `tools/puzzle/` :

| Fichier | Rôle | Règle |
|---|---|---|
| `__init__.py` | déclaration : `PLUGIN = ToolPlugin(...)` | rien d'autre que la déclaration, `_dialog` et `_choice` |
| `geometry.py` | calcul des pièces (modèle) | **sans Qt**, testable seul |
| `dialog.py` | fenêtre de réglages et aperçu (vue) | importée à la première ouverture, pas au démarrage |
| `build.py` | `request` (arguments de la fenêtre) et `build` (fabrique et pose les pièces) : le contrôleur | ne construit pas de fenêtre ; messages par `ctx.dialogs` |
| `texts.py` | `TEXTS` : ses traductions, fr / en / de / es | clés préfixées par la clé de l'outil (`puzzle.…`) |

Côté application, à ne modifier que pour **tous** les outils à la fois :

| Fichier | Rôle |
|---|---|
| `laser_studio/plugin_api.py` | contrat (`ToolPlugin`, `ToolContext`) et helpers communs, **sans Qt à l'import** |
| `laser_studio/plugin_ui.py` | aides Qt pour les fenêtres des plugins |
| `laser_studio/plugin_loader.py` | découverte des dossiers, traductions, plugins cassés écartés |
| `controllers/generators.py` | contrôleur générique : contexte, réglages par clé, appel de `build` |

Ce qui **n'est pas** un plugin :

- la **bibliothèque de modèles** : ce sont des données (un dossier par modèle
  dans `resources/library/`, `.svg` + `info.json`), jamais du code Python. Ce
  dossier est modifiable par l'utilisateur : y charger du code reviendrait à
  exécuter n'importe quel fichier déposé ;
- les onglets Séparation, PNG→SVG, Matrice de test, Stencil Studio, la caméra,
  le Compagnon et le gabarit de placement (qui part de la sélection) : liés à
  la fenêtre principale ou à la machine.

## Les règles de séparation

Vérifiées par `tests/test_tool_plugins.py` (les tests échouent sinon) :

1. **Un plugin n'importe de l'application que `laser_studio.plugin_api` et
   `laser_studio.plugin_ui`.** PyQt6, numpy, PIL, la bibliothèque standard et
   `laser_common` sont permis.
2. **Les plugins ne s'importent pas entre eux.** Du code utile à deux outils va
   dans l'application et passe par `plugin_api` / `plugin_ui`.
3. **`laser_studio` n'importe aucun plugin.** `plugin_loader` les trouve par
   le nom du paquet, une chaîne de caractères.
4. **Le `geometry.py` d'un plugin n'importe pas Qt.**
5. **Une clé de traduction déjà prise fait écarter le plugin** au chargement :
   toujours préfixer par la clé de l'outil.

Et aussi :

- `key` ne change jamais : elle est enregistrée dans la barre d'outils des
  utilisateurs (`generator_<key>`) et sert de commande (« box », « puzzle »).
- `order` place l'outil dans les listes (10, 20, 30… : laisser de la place).
- `choice(fenêtre)` renvoie au moins `settings`, gardés pour la prochaine
  ouverture ; `request(ctx, saved)` les reçoit dans `saved`.
- Les fichiers de l'outil importent les leurs en relatif (`from . import
  geometry`, `from .dialog import …`).

### Il manque une aide de l'application ?

Ne l'importe pas directement : **ajoute-la à `plugin_api.py`** (calcul,
messages, conversion en objets) ou **à `plugin_ui.py`** (widget, couleur du
thème…), dans `__all__`, avec une ligne de docstring. Dans `plugin_api.py`,
un module qui charge Qt, numpy ou PIL s'importe **dans la fonction** (comme
`path_object` ou `piece_images`) : `plugin_api` est importé au démarrage.

Ce que l'application prête à `build` (`ToolContext`, argument `ctx`) :
`layers`, `bed_w`, `bed_h`, `dialogs`, `import_objects(objets,
keep_position=False)`, `busy()`, `image_frame()`, `sheet_default()`,
`remember_sheet(l, h)`, `job_offset()`, `set_job_offset(x, y)`,
`nest(éléments)`. Helpers : `path_object`, `merge_path_objects`,
`piece_images`, `place_at_job_offset`, `raster_algo`, `font_choice`,
`sheet_choice`, `text_object`, `center_group`, `svg_file_objects`, `user_data_dir`,
`compound_path_object`, `group_piece_image`, `polygon_path`, `get_logger`, `MODE_CUT`, `MODE_FILL`,
`generator_error_text`, `tr`, `GENERATOR_OFFSET_MM`.

Modules prêtés (`LENT_MODULES` de `plugin_api`, chargés à la première demande) :
`from laser_studio.plugin_api import nesting`, à écrire dans la fonction qui s'en sert.
Un module Qt-free et léger de l'application dont un outil a besoin en entier s'ajoute
à cette liste plutôt que d'être enveloppé fonction par fonction.

## Créer un outil

1. Lire `tools/menu_tools_puzzle.md` (squelette des fichiers) et le dossier
   `src/laser_studio_plugins/tools/puzzle/`.
2. Créer `src/laser_studio_plugins/tools/<clé>/` avec les cinq fichiers.
3. Écrire le calcul dans `geometry.py` et son test dans
   `tests/test_<clé>_geometry.py` (sans Qt).
4. Traductions dans `texts.py`, quatre langues, style du skill `contribuer`.
5. Choisir une icône Breeze qui existe dans `resources/icons/breeze/`.
6. Lancer l'application : l'outil doit apparaître dans le menu Outils, la
   fenêtre des générateurs et l'accueil du canevas vide.

Rien d'autre à toucher : ni le menu, ni la barre, ni le contrôleur, ni les
paquets (`collect_submodules("laser_studio_plugins")` et le RPM prennent le
nouveau dossier). Seule exception : un fichier qui n'est pas du Python (image,
police) demande une ligne `laser_studio_plugins = [...]` dans la section
`[tool.setuptools.package-data]` de `pyproject.toml`.

## Modifier un outil existant

Tout se passe dans son dossier. Si l'outil figure encore dans
`NOT_YET_MOVED` (`tests/test_tool_plugins.py`), sa fenêtre, son calcul et ses
textes sont encore dans `laser_studio/` :

| Outil | Fenêtre | Calcul | Textes |
|---|---|---|---|
| ornament | `ui/dialogs/ornament/` | `vector/ornament_*.py` | `i18n/texts/ornament.py` |
| keychain | `ui/dialogs/keychain/` | `vector/keychain_*.py` | `i18n/texts/` |
| coaster | `ui/dialogs/coaster/` | `vector/coaster_*.py` | `i18n/texts/coaster.py` |
| garland | `ui/dialogs/garland/` | `vector/garland_*.py` | `i18n/texts/garland.py` |

Leur `build.py`, lui, est déjà dans le dossier du plugin.

## Déplacer un outil dans son dossier (migration en cours)

Un outil à la fois, un commit par outil :

1. Repérer ce qui lui appartient **et ce qu'il partage** :
   `grep -rln "<module>" src tests`. Un module utilisé par un autre outil ou
   par l'application **reste** dans `laser_studio/` et passe par `plugin_api`
   / `plugin_ui`. Déjà connus : `vector/keychain_image.py` (dessous de verre,
   guirlande, fenêtre principale), `vector/plate_3d.py`, `plate_texture.py`
   et `ui/widgets/plate_3d_view.py` (aperçu 3D de quatre fenêtres),
   `vector/ornament_region.py` (guirlande, aperçu 3D), `vector/view_3d.py` (projection et matières des
   aperçus 3D, prêté par `plugin_api.view_3d`). Un texte `box.*` repris par une autre fenêtre devient
   `plate3d.*` (ou une clé de l'application) avant le déplacement des textes.
2. `git mv` pour le calcul (`geometry.py`) et la fenêtre (`dialog.py`) :
   l'historique suit les fichiers.
3. Remplacer leurs imports `laser_studio.*` par `plugin_api` / `plugin_ui`
   (et ajouter à ces modules ce qui manque) ; imports relatifs entre fichiers
   de l'outil.
4. Déplacer sa conversion en objets de `vector/importers.py` dans `build.py`.
5. Déplacer ses textes avec `python tools/move_texts.py` (voir son en-tête),
   puis `texts=TEXTS` dans la déclaration ; supprimer le module vidé de
   `i18n/texts/` et de `TEXT_MODULES` (`i18n/translations.py`).
6. Mettre à jour les tests qui importaient les anciens chemins.
7. Retirer l'outil de `NOT_YET_MOVED`.
8. Documentation : ARCHITECTURE.md (arborescence, tableau des rôles, section
   de l'outil), et le tableau « Modifier un outil existant » de ce skill.

Les tests de la guirlande sont ignorés sur une machine dont la police Rubik du
système est illisible : vérifier qu'ils tournent vraiment avant de conclure.

## Vérifier

```bash
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_tool_plugins tests.test_generators_controller tests.test_translations
QT_QPA_PLATFORM=offscreen python tools/run_tests.py --strict
ruff check src tools tests main.py
python tools/check_ui_attributes.py
python tools/check_translations.py
```

`test_tool_plugins` construit la fenêtre de chaque outil depuis le registre et
vérifie les règles de séparation ; `tools/project_files.py` fait parcourir les
plugins aux tests de traductions, d'attributs, de noms indéfinis et
d'exceptions.
