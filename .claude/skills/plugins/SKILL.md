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

- la fenêtre des générateurs ;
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
| `generator.py` | à la place de `geometry.py` quand le calcul a besoin de Qt (texte en `QPainterPath` : porte-clés, dessous de verre, guirlande) | le reste du calcul, s'il s'en passe, va dans un module sans Qt (`layout.py` de la guirlande) |
| `dialog.py` | fenêtre de réglages et aperçu (vue) | importée à la première ouverture, pas au démarrage |
| `build.py` | `request` (arguments de la fenêtre) et `build` (fabrique et pose les pièces) : le contrôleur | ne construit pas de fenêtre ; messages par `ctx.dialogs` |
| `texts.py` | `TEXTS` : ses traductions, fr / en / de / es | clés préfixées par la clé de l'outil (`puzzle.…`) |

Un outil peut avoir d'autres modules (`presets.py`, `sheet.py` pour une planche, `image.py`,
`model_3d.py`…) : un rôle par fichier, importés entre eux en relatif.

Côté application, à ne modifier que pour **tous** les outils à la fois :

| Fichier | Rôle |
|---|---|
| `laser_studio/plugin_api.py` | contrat (`ToolPlugin`, `ToolContext`) et helpers communs, **sans Qt à l'import** |
| `laser_studio/plugin_ui.py` | aides Qt pour les fenêtres des plugins |
| `laser_studio/plugin_loader.py` | découverte des dossiers, traductions, plugins cassés écartés |
| `controllers/generators.py` | contrôleur générique : contexte, réglages par clé, appel de `build` |

La **bibliothèque de modèles** est un plugin (`tools/library/`, `order=0`) pour
son code : catalogue, fenêtre, import. Ses **modèles**, eux, restent des
données (un dossier par modèle dans `resources/library/`, `.svg` +
`info.json`), jamais du code Python : ce dossier est modifiable par
l'utilisateur, y charger du code reviendrait à exécuter n'importe quel fichier
déposé.

Ce qui **n'est pas** un plugin : les onglets Séparation, PNG→SVG, Matrice de test, Stencil Studio, la caméra,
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
- Champs facultatifs, pris par la bibliothèque : `toolbar_key` (identifiant de
  barre déjà enregistré sous un autre nom), `unavailable` (message quand
  `request` renvoie None : pas de page), `start` / `tip` (bouton « pour
  commencer » à l'accueil du canevas vide et dans la barre « Créer »),
  `preload()` (travail fait d'avance dans un fil d'exécution à part, une fois,
  peu après le démarrage : vignettes ; pas de widget, seulement QImage,
  QPainterPath, QFont).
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
keep_position=False)`, `busy()`, `image_frame()`, `image_picture(max_px=1024)` (l'image du canevas
en lecture seule : une copie QImage posée dans le cadre de `image_frame()`, ou None ; à demander seulement
quand l'outil la montre, comme le puzzle qui passe la fonction à sa fenêtre), `image_object(chemin)`
(objet image d'un fichier, fait comme l'import d'image de l'éditeur, en (0, 0), pas encore posé : le passer à
`import_objects` avec les pièces, une seule étape d'annulation ; None si illisible), `sheet_default()`,
`remember_sheet(l, h)`, `job_offset()`, `set_job_offset(x, y)`,
`nest(éléments)`, `layer_for_role(rôle)`. Helpers : `path_object`, `merge_path_objects`,
`piece_images`, `place_at_job_offset`, `raster_algo`, `font_choice`,
`sheet_choice`, `text_object`, `center_group`, `svg_file_objects`, `user_data_dir`,
`compound_path_object`, `group_piece_image`, `polygon_path`, `get_logger`, `MODE_CUT`, `MODE_FILL`,
`generator_error_text`, `tr`, `GENERATOR_OFFSET_MM`, `ui_preferences`,
`get_current_language`, `image_file_preview(chemin, bed_w, bed_h, max_px)` (QImage réduite d'un fichier
image et sa taille en mm à l'import ; à appeler dans un fil à part, par exemple un `BackgroundPreview`),
`image_file_filter()` (filtre des images que l'import de l'éditeur ouvre).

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

Tout se passe dans son dossier `src/laser_studio_plugins/tools/<clé>/` :
fenêtre, calcul, pose des pièces et textes. Un changement qui oblige à
toucher `laser_studio/` est un changement d'API : il vaut pour tous les
outils (section suivante).

## Partager du code entre outils

Un plugin n'importe pas un autre plugin. Ce qui sert à deux outils, ou à un
outil et à l'application, **reste dans `laser_studio/`** et passe par
`plugin_api` / `plugin_ui` :

- calcul : `vector/image_masks.py` (masques d'image), `vector/plate_shapes.py`
  (cercle, étoile), `vector/path_ops.polygon_path`, `vector/view_3d.py`
  (projection et matières des aperçus 3D), `vector/plate_3d.py` et
  `vector/plate_texture.py` (aperçu 3D des plaques), `vector/nesting.py` ;
- fenêtres : `ui/widgets/plate_3d_view.py`, `csv_import`, `scroll_fit`,
  `spin_boxes`, `ui/fonts.TEXT_FONT`, `FontComboBox` (liste des polices :
  jamais `QFontComboBox`, qui affiche « Rubik [NONE] » quand une police existe
  deux fois), `BackgroundPreview` (aperçu calculé en arrière-plan : délai
  anti-rafale, un seul fil, ticket qui jette les résultats périmés),
  `palette_icon` (icône du thème, comme dans l'application), `zoom_shortcuts`
  (Ctrl++ / Ctrl+- d'un aperçu, comme dans « Graver ») et `ui/widgets/form_controls.py` :
  `Section` (section repliable ; l'outil garde l'état replié dans ses réglages),
  `ChoiceButtons` (boutons côte à côte, lus comme une QComboBox) et `with_slider`
  (curseur à côté d'un champ numérique).

Le bouton du bas de la fenêtre des générateurs porte « Importer ». Une page
qui veut un autre texte (« Poser la planche ») émet son signal
`ok_text_changed(texte)`, et le texte d'origine pour revenir à « Importer » ;
aucun texte d'un outil ne parle d'« OK ».

Repérer ce qui est partagé avant de déplacer du code :
`grep -rln "<module>" src tests`. Un texte d'un outil repris par une autre
fenêtre prend une clé de l'application (`plate3d.*`, `vector.dlg.*`,
`image.*`) : sinon il disparaîtrait avec l'outil. À l'inverse, une fonction
de l'application qui ne sert qu'à un outil (avertissements traduits,
texture 3D du dessous de verre) part dans son dossier.

`tools/move_texts.py` déplace des clés d'un module de `i18n/texts/` vers le
`texts.py` d'un outil sans toucher à leur texte (voir son en-tête).

## Vérifier

```bash
QT_QPA_PLATFORM=offscreen python -m unittest tests.test_tool_plugins tests.test_generators_controller tests.test_translations
QT_QPA_PLATFORM=offscreen python tools/run_tests.py --strict
ruff check src tools tests main.py
python tools/check_ui_attributes.py
python tools/check_translations.py
```

Les tests de la guirlande s'ignorent quand la police Rubik du système est
illisible (paquet `google-rubik-fonts` de Fedora). Pour les faire tourner quand
même, masquer cette police avec un `fonts.conf` :

```bash
cat > /tmp/fonts.conf <<'XML'
<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd">
<fontconfig><include ignore_missing="yes">/etc/fonts/fonts.conf</include>
<selectfont><rejectfont><glob>*/google-rubik*/*</glob></rejectfont></selectfont></fontconfig>
XML
FONTCONFIG_FILE=/tmp/fonts.conf QT_QPA_PLATFORM=offscreen python -m unittest tests.test_garland_generator
```

`test_tool_plugins` construit la fenêtre de chaque outil depuis le registre et
vérifie les règles de séparation ; `tools/project_files.py` fait parcourir les
plugins aux tests de traductions, d'attributs, de noms indéfinis et
d'exceptions.
