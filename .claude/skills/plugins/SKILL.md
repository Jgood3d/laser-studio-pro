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
déposé. Un nouveau modèle **à dimensions réglables** se décrit dans un
`drawing.json` (guide : `resources/library/README.md`), pas par un générateur
Python, sauf dessin trop complexe. Ajouter un outil à ce format
(`tools/library/drawing.py`, `formula.py`) : jamais d'`eval` ni d'équivalent, un
coût borné, et `catalog.MODEL_FORMAT` augmenté dans le même changement.

Ce qui **n'est pas** un plugin : les onglets Séparation, PNG→SVG, Matrice de test, la version web de Stencil Studio, la caméra,
  le Compagnon et le gabarit de placement (qui part de la sélection) : liés à
  la fenêtre principale ou à la machine.

## Les règles de séparation

Vérifiées par `tests/test_tool_plugins.py` (les tests échouent sinon) :

1. **Un plugin n'importe de l'application que `laser_studio.plugin_api` et
   `laser_studio.plugin_ui`.** PyQt6, numpy, PIL, la bibliothèque standard et
   `laser_common` sont permis, ainsi que `stencil_studio` (outil `stencil`) :
   paquet indépendant qui se lance seul et dont la page Qt ne prend de
   `laser_studio` que `plugin_api` / `plugin_ui` (`test_stencil_import`).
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
  QPainterPath, QFont ; un long travail rend la main par `yield`, pour que
  l'application puisse l'arrêter en se fermant).
- **Nom, description, aide : pour tout outil.** `description` (clé de
  traduction de la ligne grise sous son nom dans la liste et l'en-tête de la
  fenêtre des générateurs : « Boîte à encoches sur mesure », courte, sans
  point final), `short_title` (clé du nom court quand `title` est long :
  « Boîte » pour « Générateur de boîte » ; sinon `title`) et `help_page`
  (lien relatif de sa page sur le site de la documentation, `"aide/outil-<nom>/"`,
  ouverte dans le navigateur par le bouton « ? » et F1 de la fenêtre).
  **Une page d'aide par outil**, même courte (« Page à compléter ») :
  `documentation/aide/outil-<nom>.md`, qui commence par `# Nom` puis
  `[‹ Retour aux outils](outils.md)` ; l'ajouter à la liste de
  `documentation/aide/outils.md` et à la navigation « Outils et générateurs »
  de `zensical.toml`, et vérifier `python tools/build_docs.py build`. La page
  est en ligne à la publication suivante. `tests/test_tool_plugins.py` vérifie
  la description et la page d'aide de chaque outil. Le groupe de la liste
  (« Modèles » / « Créer ») vient de `start` : rien à déclarer.
- `choice(fenêtre)` renvoie au moins `settings`, gardés pour la prochaine
  ouverture ; `request(ctx, saved)` les reçoit dans `saved`.
- **Mémoire des réglages : rien à écrire dans l'outil.** La fenêtre des
  générateurs appelle la méthode `settings()` de chaque page construite à
  **chaque** fermeture (Importer, Annuler, Échap, croix) ; le contrôleur les
  enregistre en JSON dans les préférences (`generators/settings/<clé>`) et
  les rend dans `saved` au lancement suivant. Donc : une page a une méthode
  `settings()` qui renvoie un dictionnaire de valeurs simples (str, nombres,
  booléens, listes, dictionnaires à clés texte), et lit `saved` avec des
  valeurs par défaut (`saved.get("cle", défaut)`), sans supposer qu'une clé
  existe : `saved` peut venir d'une ancienne version. Si la page plante avec
  `saved`, elle est refaite avec `saved=None`. N'enregistre pas toi-même les
  réglages dans `ui_preferences`.
- **Calque de destination : `LayerPicker(layers, "cut" | "engrave",
  saved.get(...))`** de `plugin_ui`, jamais une QComboBox remplie à la main.
  Elle affiche `layer_label`, propose le calque gardé par l'outil, sinon le
  dernier choisi à la main dans n'importe quel outil, sinon le premier calque
  du bon mode ; `layer_id()` (ou `currentData()`) donne l'identifiant.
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
`select(éléments)` (sélectionne les éléments posés), `nest(éléments)`, `layer_for_role(rôle)`. Helpers : `path_object`, `merge_path_objects`,
`piece_images`, `place_at_job_offset`, `raster_algo`, `font_choice`,
`sheet_choice`, `text_object`, `center_group`, `svg_file_objects`, `user_data_dir`, `app_version`,
`compound_path_object`, `group_piece_image`, `polygon_path`, `stencil_export_objects(ctx, chemin)` (export de Stencil Studio en objets rangés dans les calques, à passer à `import_objects`), `bridge_islands(chemin, largeur)` (ponts
communs : relie au reste de la pièce chaque morceau détaché par le trait le plus court ; sur la pièce entière,
avant oreilles, trous et encoches), `text_path(texte, police, hauteur_mm)` (contour d'un texte dont le « H »
mesure la hauteur donnée : la règle commune de « Hauteur du texte »), `cap_height_ratio` (convertir une
ancienne hauteur), `missing_glyphs` (caractères que la police ne dessine pas), `parse_names` (une ligne = un
exemplaire), `get_logger`, `MODE_CUT`, `MODE_FILL`,
`generator_error_text`, `format_numbers(texte, **valeurs)` (nombres à virgule sauf en anglais), `tr`, `GENERATOR_OFFSET_MM`, `ui_preferences`,
`get_current_language`, `image_file_preview(chemin, bed_w, bed_h, max_px)` (QImage réduite d'un fichier
image et sa taille en mm à l'import ; à appeler dans un fil à part, par exemple un `BackgroundPreview`),
`image_file_filter()` (filtre des images que l'import de l'éditeur ouvre),
`text_path(texte, police, hauteur_des_majuscules, …)` (texte en QPainterPath : la hauteur
demandée est celle du « H », règle commune aux outils à texte ; en cache),
`cap_height_ratio(police, gras, italique)` (pour convertir une fois des réglages enregistrés
avec l'ancienne taille de police, avec un `settings_version` dans les réglages),
`missing_glyphs(texte, police)` (caractères que la police ne dessine pas, à signaler).

Un avertissement non bloquant dans une page : `QLabel` avec
`setProperty("warning", True)` (couleur du thème, contraste vérifié), jamais une
couleur écrite en dur.

Modules prêtés (`LENT_MODULES` de `plugin_api`, chargés à la première demande) :
`from laser_studio.plugin_api import nesting`, à écrire dans la fonction qui s'en sert.
Planche raster d'images (porte-clés, dessous de verre) : `sheet_raster`.
Un module Qt-free et léger de l'application dont un outil a besoin en entier s'ajoute
à cette liste plutôt que d'être enveloppé fonction par fonction.

## Créer un outil

1. Lire `tools/menu_tools_puzzle.md` (squelette des fichiers) et le dossier
   `src/laser_studio_plugins/tools/puzzle/`.
2. Créer `src/laser_studio_plugins/tools/<clé>/` avec les cinq fichiers.
3. Écrire le calcul dans `geometry.py` et son test dans
   `tests/test_<clé>_geometry.py` (sans Qt).
4. Traductions dans `texts.py`, quatre langues, style du skill `contribuer`,
   dont `<clé>.description` (et `short_title` si le titre est long).
5. Choisir une icône Breeze qui existe dans `resources/icons/breeze/`.
6. Sa page d'aide `documentation/aide/outil-<nom>.md` et sa place dans le site
   de la documentation (voir « Nom, description, aide » plus haut) ; sa
   fenêtre suit le contrat de page (`PageState`, pas de boutons à elle).
7. Lancer l'application : l'outil doit apparaître dans le menu Outils, la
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
  (cercle, étoile, `rounded_rect`, `point_in_polygon` : jamais recopiés dans un outil ;
  `from laser_studio.plugin_api import plate_shapes`), `vector/path_ops.polygon_path`, `vector/view_3d.py`
  (projection et matières des aperçus 3D), `vector/plate_3d.py` et
  `vector/plate_texture.py` (aperçu 3D des plaques), `vector/nesting.py` ;
- fenêtres : `ui/widgets/plate_3d_view.py`, `csv_import`, `scroll_fit`,
  `spin_boxes`, `ui/fonts.TEXT_FONT`, `FontComboBox` (liste des polices :
  jamais `QFontComboBox`, qui affiche « Rubik [NONE] » quand une police existe
  deux fois), `BackgroundPreview` (aperçu calculé en arrière-plan : délai
  anti-rafale, un seul fil, ticket qui jette les résultats périmés),
  `palette_icon` (icône du thème, comme dans l'application), `LayerPicker`
  (calque de destination, dernier choix retenu pour tous les outils), `PageState`
  (contrat de la page avec la fenêtre des générateurs, voir plus bas), `ZoomablePreview`
  et `PreviewPane` (zone d'aperçu commune, voir plus bas), `zoom_shortcuts`
  (Ctrl++ / Ctrl+- d'un aperçu, comme dans « Graver ») et `ui/widgets/form_controls.py` :
  `Section` (section repliable ; l'outil garde l'état replié dans ses réglages),
  `ChoiceButtons` (boutons côte à côte, lus comme une QComboBox ; `columns=3` : en grille), `with_slider`
  (curseur à côté d'un champ numérique), `Alert` (alerte sous une rubrique, voir plus bas), `FontRow`
  (police + Gras + Italique, voir plus bas) et `PlanAnd3DTabs` (onglets Plan / 3D) ;
  `warning_color(fond)` (ambre des avertissements, lisible sur ce fond) et `theme_color(rôle, défaut)` pour les
  couleurs d'un aperçu.

### Contrat de page : pas de boutons dans la page

Le pied de la fenêtre des générateurs est commun à tous les outils :
« Réinitialiser » à gauche, l'état de l'aperçu ou l'erreur au milieu,
« Annuler » et « Importer » à droite. Une page **neuve ou refaite** suit le
contrat de page, sur le modèle du puzzle et du porte-clés :

```python
from laser_studio.plugin_ui import PageState

# au début de __init__, avant tout ce qui peut écrire l'état :
self.page_state = PageState(self, reset_tip=tr("mon_outil.reset_tip"))
...
self.page_state.update(ready=False, status=message, level="error")   # erreur : Importer grisé
self.page_state.update(ready=True, status=tr("mon_outil.status_ok"), level="")
self.page_state.update(status=tr("mon_outil.computing"), level="busy")
self.page_state.update(import_text=tr("mon_outil.place").format(n=10))  # "" : « Importer »

def reset_settings(self):        # « Réinitialiser » ; absente : bouton grisé
    ...
```

- pas de `QDialogButtonBox` ni de bouton « Réinitialiser » dans la page ; pas
  d'étiquette d'erreur en couleur écrite en dur : l'erreur va dans
  `page_state` (l'aperçu peut aussi l'afficher) ;
- « Importer » appelle `accept()` de la page, seulement si `ready` ;
- `reset_tip` dit ce qui est remis et ce qui reste ; `update` n'émet
  `changed` que si une valeur change ;
- valeurs par défaut de « Réinitialiser » : un dictionnaire `DEFAULTS` ou
  `DEFAULT_SETTINGS` du module, avec un test qui vérifie qu'il est égal aux
  réglages d'une page neuve (`test_box_dialog`, `test_ornament_dialog`).

Tous les outils suivent ce contrat (`tests/test_tool_plugins.py` vérifie
`page_state` et l'absence de OK / Annuler). L'ancien chemin (OK caché par la
fenêtre) n'existe plus : une page sans `page_state` reçoit un état neutre,
« Importer » toujours actif. La bibliothèque, sans réglages, n'a pas de
`reset_settings()` ; son `accept()` prend le modèle sélectionné. Aucun texte
d'un outil ne parle d'« OK ».

### Zone d'aperçu commune : `ZoomablePreview` et `PreviewPane`

Un aperçu qui se zoome n'écrit pas son propre zoom : il hérite de
`ZoomablePreview` (`zoom_in`, `zoom_out`, `fit`, molette ancrée sous la
souris, glisser, double-clic pour cadrer ; `self.zoom`, 1 = la pièce
cadrée, et `self.pan` en px, lus par son `paintEvent` ; signal
`view_changed`). Il se pose dans un `PreviewPane`, qui fait l'en-tête et le
pied de la zone :

```python
from laser_studio.plugin_ui import PreviewPane, ZoomablePreview

class MonApercu(ZoomablePreview):
    def paintEvent(self, event): ...      # échelle de la pièce cadrée × self.zoom, décalée de self.pan

self.preview = MonApercu()
self.pane = PreviewPane(self.preview, [(couleur, tr("mon_outil.legend.cut"))], tr("mon_outil.zoom_fit"),
                        shortcuts=self)   # Ctrl++ / Ctrl+- dans toute la page (défaut : la zone seule)
self.pane.add_tool(case)                  # case à cocher de l'aperçu, entre la légende et le zoom
self.pane.set_legend([...])               # légende qui change avec le mode
self.pane.follow(self._worker)            # BackgroundPreview : pane.busy, signal busy_shown(bool)
self.pane.busy_shown.connect(self._refresh_status)   # « Calcul… » seulement au-delà de 150 ms
self.pane.size_label.setText("80,0 × 40,0 mm")       # ligne discrète sous l'aperçu
```

Tous les outils à aperçu s'en servent, avec `BackgroundPreview`. Fond d'un
aperçu : `theme_color("canvas", "#1a1d24")`, jamais une couleur écrite en dur ;
ce qui sort de la pièce : `theme_color("canvas_error", "#d32f2f")` ; matière
trop fine : `warning_color(fond)`.

### Alertes avec correction : `Alert`

Une alerte se place sous la rubrique en cause, pas dans une fenêtre ni dans
le pied. Quand la correction est simple, son bouton la fait :

```python
from laser_studio.plugin_ui import Alert

self.alert_text = Alert(form)              # ligne pleine largeur du formulaire, cachée sans alerte
self.alert_text.show_alert([tr("mon_outil.too_wide")],
                           fix=(tr("mon_outil.fix_shrink"), self._shrink_text))
self.alert_text.show_alert([])             # plus d'alerte : la ligne se cache
```

Une seule correction par alerte, la première qui s'applique. La guirlande
(« Couper après « mot » », « Mettre des oreilles ») et le dessous de verre
servent de modèle.

### Police et onglets de l'aperçu : `FontRow` et `PlanAnd3DTabs`

```python
from laser_studio.plugin_ui import FontRow, PlanAnd3DTabs

self.font_row = FontRow(saved)                 # lit « font », « bold », « italic » (défauts : police du projet, gras)
form.addRow(tr("mon_outil.font"), self.font_row)
self.font_row.changed.connect(self._schedule)  # un seul signal pour les trois champs
family, bold, italic = self.font_row.value()   # italique seulement si la police en a un
settings.update(self.font_row.settings())      # mêmes clés : les anciens réglages se rechargent tels quels
self.font_row.set_settings(DEFAULTS)           # « Réinitialiser », si l'outil remet aussi la police

self.tabs_preview = PlanAnd3DTabs(self.pane, self.panel_3d, self._rebuild_3d)
self.tabs_preview.invalidate()                 # le plan a changé : 3D refaite si on la regarde, sinon à l'ouverture
```

`_rebuild_3d` ne vérifie pas l'onglet : `PlanAnd3DTabs` ne l'appelle que si la
3D est affichée (l'épaisseur changée dans `Plate3DPanel` peut l'appeler
directement). Un onglet de plus (« Série » du dessous de verre) : `addTab`.

Aide proposée par l'étude de la fenêtre des générateurs et pas encore créée :
`SettingsBinder` (un champ ↔ une clé : `settings()`, lecture de `saved`,
remise à zéro ; la guirlande a sa table `_fields`). Pour la créer : partir de
la copie la plus complète, la mettre dans `plugin_ui`, et y passer **tous**
les outils qui l'ont recopiée dans le même changement.

### Norme graphique d'une page d'outil

- **Rubriques** : `Section` repliables (pas de `QGroupBox`), état replié gardé
  dans les réglages (clé `sections`) ; ordre forme → contenu → fabrication →
  calques quand ça s'applique (les outils à prénom commencent par le texte),
  calques toujours en dernier.
- **Choix** : `ChoiceButtons` pour 2 à 6 choix courts, `QComboBox` au-delà ;
  curseur `with_slider` pour un réglage qu'on ajuste à l'œil.
- **Libellés** : majuscule au premier mot, « : » final, unité entre
  parenthèses (ou en suffixe du champ, déjà le cas de la boîte, du porte-clés,
  de la boule et du dessous de verre : ne pas mettre les deux).
- **Alertes** : `Alert` sous la rubrique en cause ; avertissement simple :
  `QLabel` avec `setProperty("warning", True)` ; erreur : dans `page_state`.
- **Aperçu** : `PreviewPane` (légende avec majuscule, zoom, ligne de taille
  sous l'aperçu), onglets `PlanAnd3DTabs` « Plan » / « 3D » ; fond
  `theme_color("canvas", …)`.
- **Couleurs** : par rôle du thème (`theme_color`, `warning_color`, palette),
  jamais en dur pour l'interface ; seules les couleurs de matière ou de calque
  d'un aperçu (bois, découpe rouge, gravure bleue) sont des constantes.
- **Taille** : pas de `resize`, pas de plein écran, pas de bouton OK / Annuler
  dans une page : la fenêtre des générateurs les donne.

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
