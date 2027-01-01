# Bibliothèque de modèles

Les modèles de ce dossier sont proposés dans **Outils → Bibliothèque…** et par l'icône « Bibliothèque » de la barre de gauche de l'éditeur vectoriel (première page de la fenêtre des générateurs), puis importés dans l'éditeur vectoriel. Ils sont embarqués dans les exécutables avec le reste de `resources/`.

On peut aussi en ajouter sans recompiler : un dossier `resources/library/` placé à côté de l'exécutable est lu en plus de celui-ci (et avant lui : à nom de dossier égal, c'est son modèle qui est affiché).

Un modèle ajouté ici arrive aussi **sans nouvelle version du logiciel** : dès qu'un changement de ce dossier est fusionné, il est publié sur GitHub (`Dev` : « Bibliothèque (dev) », `main` : « Bibliothèque (stable) », voir `BUILD.md`), et l'utilisateur le reçoit par **Mettre à jour…** dans la bibliothèque. Seuls les fichiers `.svg`, `.json`, `.txt`, `.md`, `.png`, `.jpg`, `.jpeg` et `.webp` sont publiés, avec des noms sans accent (lettres, chiffres, `-`, `_`, `.`, espaces) et sans sous-dossier dans un modèle ; un autre fichier arrête la publication (`tests/test_library_release.py` le signale avant).

## Organisation

```
library/
    _labels.json                   facultatif : traduction des noms lus dans les SVG (options, textes)
    LICENCE-material-symbols.txt   licence des pictogrammes Material Symbols (modèles « modèle 1 »)
    trophees/                      une catégorie par dossier
        _category.json             facultatif : nom de la catégorie dans chaque langue
        totem-sportif-modele-1/    un modèle par dossier
            totem-sportif-modele-1.svg         le modèle (le premier .svg du dossier)
            totem-sportif-modele-1_photo.jpg   facultatif : photo de la pièce réalisée
            readme.txt                         facultatif : notice affichée dans la fiche (français)
            readme.en.txt                      facultatif : notice dans une autre langue (en, de, es)
            info.json                          titre, auteurs, licence, origine, description
```

Sans `_category.json`, le nom de la catégorie vient du nom du dossier (`medailles` donne « Medailles »).

L'**aperçu** (grille et fiche) est calculé à partir du SVG, tel qu'il sera importé : la matière (bois clair) à l'intérieur des découpes, les trous transparents, la gravure en brun foncé. Dans la fiche, il suit les options et les textes saisis. Il n'y a donc pas d'image d'aperçu à fournir. Une **photo** de la pièce réalisée (image dont le nom contient « photo », PNG, JPEG ou WebP) peut être ajoutée : elle s'affiche dans l'onglet « Photo » de la fiche. Pour un assemblage, dont le plan de découpe dit peu de chose, `"thumbnail": "photo"` dans `info.json` la prend aussi comme vignette de la grille.

### `_category.json`

```json
{"title": {"fr": "Trophées et récompenses", "en": "Trophies and awards"}}
```

### `info.json`

Chaque texte peut être une simple chaîne, ou une traduction par langue (`fr`, `en`, `de`, `es` ; à défaut, le français est affiché).

```json
{
  "title": {"fr": "Totem sportif - modèle 1", "en": "Sports totem - model 1"},
  "description": {"fr": "Totem en 3 pièces…", "en": "3-piece totem…"},
  "tags": ["aviron", "trophée"],
  "authors": ["Laser Studio Pro"],
  "license": "CC-BY-SA-4.0",
  "source": {"fr": "Dessiné pour Laser Studio Pro", "en": "Drawn for Laser Studio Pro"},
  "credits": [
    {"what": {"fr": "Pictogrammes", "en": "Pictograms"}, "author": "Material Symbols (Google)",
     "license": "Apache-2.0", "url": "https://fonts.google.com/icons"}
  ],
  "added": "2026-11-19",
  "labels": {"Compétition de XXXX": {"fr": "Compétition", "en": "Competition"}},
  "thumbnail": "photo",
  "svg": "fichier.svg",
  "format": 1
}
```

- `authors`, `license` et `source` sont **obligatoires** (`tests/test_library_metadata.py` le vérifie, et refuse aussi un chemin personnel (dossier de l’utilisateur) laissé dans un fichier par Inkscape). Sans auteur connu : `["Laser Studio Pro"]`. La licence est un identifiant SPDX parmi ceux que l'application connaît : `CC-BY-SA-4.0` (par défaut, celle de la bibliothèque), `CC-BY-4.0`, `CC0-1.0`, `GPL-3.0-or-later`, `Apache-2.0`, `OFL-1.1` ; la fiche affiche son nom, un lien et une phrase qui dit ce qu'elle permet. `source` dit d'où vient le dessin, tel qu'on le sait (« À préciser » plutôt qu'une origine inventée).
- `credits` : ce que le modèle reprend d'autres auteurs (pictogrammes, police), avec leur licence.
- `added` : date d'ajout, pour le tri « Récents d'abord ».
- `labels` : traduction des noms propres à ce modèle lus dans son SVG ; les noms communs (« Prénom », « Forme », « Motif »…) sont traduits une fois pour toutes dans `_labels.json`, à la racine.
- `texts` : traduction du **contenu** d'un texte remplaçable du SVG (« Bonne lecture » du marque-page), proposée d'office dans la langue de l'interface ; sans elle, le texte du SVG est proposé tel quel.
- `format` : ce que le modèle demande au logiciel (facultatif, 1 par défaut). À n'écrire que si le modèle s'appuie sur une nouveauté du code (nouveau champ, nouvelle convention du SVG) : la bibliothèque se met à jour sans le logiciel, et une version trop ancienne affiche alors le modèle avec « Demande une version plus récente de Laser Studio Pro », sans permettre son import. La valeur connue du code est `MODEL_FORMAT` (`laser_studio_plugins/tools/library/catalog.py`), à augmenter dans le même changement que la nouveauté.
- `tags` sert à la recherche ; `svg` choisit le fichier quand le dossier en contient plusieurs.

## Modèles paramétriques (dimensions réglables)

Un modèle ordinaire est un SVG fixe. Quand ses **dimensions** doivent se régler dans la fiche (largeur d'une ouverture, longueur d'une fente…), le dossier du modèle reste le même (`info.json`, readme, SVG), avec en plus un bloc `parametric` dans `info.json` :

```json
"parametric": {
  "builder": "support-bloc-note-stylo",
  "parameters": [
    {"key": "bloc_w", "label": {"fr": "Bloc-note : largeur", "en": "Notepad: width"},
     "default": 78, "min": 30, "max": 220, "step": 0.5, "unit": "mm"}
  ]
}
```

- `builder` nomme un générateur de Laser Studio Pro (`laser_studio_plugins/tools/library/builders.py`) : c'est du code du programme, un `info.json` ne peut que le désigner, jamais en apporter un. Un nom inconnu (le modèle vient d'une bibliothèque plus récente que le logiciel) bloque l'import, comme un `format` trop récent ; des dimensions toutes invalides laissent un modèle ordinaire. Si un générateur **existant** change (nouveau réglage, autres bornes), donner aussi un `format` plus élevé au modèle : une version plus ancienne du logiciel connaît le nom du générateur, mais pas son nouveau comportement.
- Chaque dimension a un `key`, un libellé (comme les autres textes : chaîne ou une traduction par langue), une valeur par défaut comprise entre `min` et `max`, un `step` et une `unit` (`mm` par défaut ; une chaîne vide n'affiche aucune unité). `choices` en fait un choix : des nombres, ou `{"value": 2, "label": {"fr": "Losanges", …}}` pour des choix nommés (le motif du support bloc-note). `section` range le réglage dans la fiche : `material` (Matière), `dimensions` (par défaut), `decor` ou `names` (Prénoms). Une valeur reçue est arrondie au pas, ou au choix le plus proche.
- **Assemblages** (fentes, tenons) : l'épaisseur du bois (`thickness`) va de 2,5 à 6 mm par pas de 0,1 mm pour tous les modèles, et le **jeu des fentes** (`clearance`, 0,1 mm par défaut, de 0 à 0,4 mm) s'ajoute à l'épaisseur dans chaque fente ; il est commun aux modèles assemblés (la fiche le retient d'un modèle à l'autre).
- Le générateur rend un SVG qui suit la convention ci-dessus (calques `Cut` / `Engrave`, textes remplaçables) : aperçu, textes, options et import sont ceux des autres modèles. La fiche recalcule l'aperçu à chaque changement.
- Le **SVG du dossier** est le dessin aux dimensions par défaut (vignette de la grille, import direct sans passer par la fiche). Il est produit par le générateur : le régénérer avec `python -m laser_studio_plugins.tools.library.builders` après toute modification de celui-ci (`tests/test_library_parametric.py` le vérifie).
- Exemple : « Support bloc-note et stylo » (catégorie Bureau). Chaque générateur a son module dans `laser_studio_plugins/tools/library/` (`bloc_note.py`, `cadre_eclaire.py`, `lampe_tele.py`, `chevalet.py`, `boite_led.py`, `bac_rangement.py`, `banc_coffre.py`, `horloge.py`, `marque_page.py`, `arbre_de_vie.py`), `builders.py` les réunit.

## Préparer le SVG : la convention

Le fichier est importé tel qu'il est dessiné, en millimètres (unités du document : `width`, `height`, `viewBox`). Seul ce qui suit la convention est importé.

### Calques

Le modèle est importé comme avec le bouton « Importer » de l'éditeur : **la couleur de chaque tracé décide de son calque**.

| Calque (ou groupe) Inkscape | Contenu | Couleur | Calque de l'éditeur |
| --- | --- | --- | --- |
| `Cut` | Tracés de découpe (contour, trous) | rouge, contour sans remplissage | Découpe |
| `Engrave` | Ce qui est gravé, en remplissage | noir | Gravure |
| `Mark` (facultatif) | Contours gravés, sans remplissage | vert | Marquage |

- Ranger le dessin dans ces calques (nom exact, majuscules indifférentes) : les textes à proposer dans la fiche doivent s'y trouver, et les fichiers de la bibliothèque restent lisibles d'un modèle à l'autre.
- **Ce qui est caché n'est pas importé** : options non choisies, calque de construction (« sources » par exemple).
- Le calque `Cut` doit être visible dans le fichier enregistré.
- **Traits** : un trait (stroke) noir est gravé avec son épaisseur, comme Inkscape le dessine (bouts et angles compris) ; un pictogramme dessiné au trait s'utilise donc tel quel.
- **Pas de blanc pour creuser** : le blanc n'est pas une couleur de laser, un objet blanc n'est pas gravé (il arriverait sur le calque « Ignoré ») et ne creuse rien. Pour évider une forme (pictogramme en réserve dans un rond noir), faire une **Différence** dans Inkscape (Chemin › Différence) : un seul chemin noir, déjà évidé. Si le pictogramme change selon l'option, chaque option porte son propre rond évidé.
- **Prénom soudé** (texte qui reste en matière dans une ouverture découpée) : écrire le texte en **bleu** (`#0000ff`) dans le calque `Cut`. Il n'est ni gravé ni découpé : à l'import, chaque ouverture (contour de découpe contenu dans un nombre impair d'autres) qu'il recouvre est refaite sans lui, son contour contourne les lettres, et les contreformes (a, e, o) deviennent des contours à part. Le texte reste remplaçable dans la fiche (contenu, police, taille) et l'aperçu le montre. Poser sa **ligne de base un peu dans la matière** (une barre, le cadre) : un texte qui ne touche rien tombe avec la chute de l'ouverture, comme un point de i ou un accent. Les lettres sont épaissies de 0,35 mm de chaque côté (`WELD_GROW_MM`) pour tenir une fois découpées. **Barre calculée** : au lieu de la dessiner, on peut demander à Laser Studio Pro de la construire sous le prénom, avec l'attribut `data-weld-bar` sur le texte bleu (éditeur XML d'Inkscape). Sa valeur est l'épaisseur de la barre en fraction de la taille du texte (`0.2` : 3,2 mm pour un prénom de 16 mm) ; `data-weld-bar-min` (facultatif, 2,5 mm par défaut) donne l'épaisseur minimale. La barre est posée sur la ligne de base du texte (elle monte de 0,6 mm au-dessus, pour noyer le pied des lettres), traverse chaque ouverture que le texte recouvre et dépasse de 1 mm de chaque côté dans la matière. Elle suit ainsi la taille saisie dans la fiche ; la position du prénom (`x`, `y`) place la barre. La boule « Boule de Noël - prénom découpé » en est l'exemple. Code : `vector/library_weld.py`.
- **Texte en réserve** (texte remplaçable découpé dans un bandeau noir) : une Différence le figerait en chemin. On le met dans un **masque** du bandeau (Objet › Masque › Définir dans Inkscape, le texte en noir sur un rectangle blanc) : la fiche le propose toujours, et ce qui est saisi est découpé dans le bandeau (la médaille sportive : « Compétition de XXXX »).

### Image à graver (zone image)

Un modèle peut réserver une zone où l'utilisateur met sa propre image (photo, dessin). Dessiner la forme de la zone (cercle, rectangle, tracé quelconque) et lui donner l'attribut **`data-image="Nom"`** (éditeur XML d'Inkscape) : `Nom` est le libellé du bouton de la fiche. La forme n'est jamais importée : elle sert à placer l'image et à la limiter (hors de la forme, rien n'est gravé). Elle suit les options choisies comme le reste du dessin.

- La fiche affiche, pour chaque zone, « Choisir une image… » et « Retirer » ; sans fichier choisi, rien n'est ajouté. Une fois l'image choisie, un cadre montre la zone (sa forme, le reste de l'image assombri) : on **fait glisser l'image**, on **zoome à la molette** (autour du pointeur) ou au curseur, un double-clic ou « Recentrer » remet l'image remplissant la zone. Zoom de 0,5 (l'image entière tient, marges blanches non gravées) à 8. L'aperçu montre l'image cadrée.
- À l'import, la partie cadrée de l'image (par défaut, l'image remplit la zone, comme `background-size: cover`) est mise à la taille de la zone, passée en niveaux de gris (une image transparente est posée sur du blanc), puis ajoutée sur le calque de gravure comme une image ordinaire (tramage, luminosité et contraste se règlent ensuite dans l'éditeur). Résolution : 10 pixels par mm, plafonnée à 2400 pixels.
- Garder la zone à l'écart des textes et des motifs gravés, qui se grave par-dessus. L'horloge (zone ronde de 150 mm) en est l'exemple. Code : `vector/library_image.py`, `svg_import.find_image_slots`.

### Options

Quand le modèle se décline (niveau, résultat, orientation…) :

- les options sont des **sous-calques**, réunis dans un groupe (ou un calque) ;
- **un seul sous-calque est visible** : l'option par défaut ;
- le **nom du groupe** est le libellé du choix dans la fiche, le **nom de chaque sous-calque** celui d'une option.

Une option peut ne toucher que la gravure (groupe placé dans `Engrave`), que la découpe (dans `Cut`), ou les deux. Pour les deux, le plus simple : **un groupe du même nom dans `Cut` et dans `Engrave`**, avec les mêmes noms d'options. Ils forment un seul choix dans la fiche, appliqué aux deux (la médaille sportive : « Forme », hexagonale ou ronde). On peut aussi placer le groupe à la racine, chaque option contenant ses propres calques `Cut` et `Engrave`.

Chaque groupe doit avoir **exactement un** sous-calque visible : si tous sont cachés, ce n'est plus un choix (et rien n'en est importé).

```
Cut                         (calque, rouge)
Engrave                     (calque, noir)
    Motif                   (groupe : libellé du choix)
        Kayak               (sous-calque caché : une option, rond noir évidé du kayak)
        Natation            (sous-calque caché)
        Course              (sous-calque visible : l'option par défaut)
sources                     (calque caché : ignoré)
```

Un élément nommé seul (un texte, un chemin) n'est pas une option : le mettre dans son sous-calque.

### Textes

- Chaque texte importé apparaît dans la fiche du modèle, où l'utilisateur peut changer, avant l'import, son contenu (nom de la régate, du club…), sa police et sa taille (en mm). Le nom du champ est le nom (ou l'id) du texte dans Inkscape ; la police et la taille proposées au départ sont celles du fichier.
- Un texte noir devient un texte modifiable de l'éditeur (police, taille, gras) ; un texte dans un masque est découpé dans ce qu'il masque, il devient donc un tracé.
- **Texte découpé** (les lettres traversent la pièce : lumière qui passe par un texte, pochoir) : écrire le texte en **rouge** (`stroke:#ff0000`, sans remplissage) dans le calque `Cut`. Il reste un texte modifiable de l'éditeur (contenu, police, taille, comme un texte noir), mais sur le rôle découpe : l'application découpe le contour des lettres. Les lettres fermées (a, e, o, p, d, b, g, q, 0, 4, 6, 8, 9) perdraient leur centre, qui tomberait à la découpe : l'attribut `data-stencil-bridge` du texte (fraction de la taille, ex. `0.06`) demande à l'import des ponts de pochoir, les mêmes que « Ponts de pochoir » de l'éditeur (une barre de matière verticale relie le centre de la lettre à la planche), et `data-stencil-bridge-min` donne la largeur minimale en mm (1,2 par défaut). Le texte devient alors un tracé ; sans lettre fermée, il reste un texte modifiable (exemple : `lampes/boite-lumineuse-led`).
- **Police** : utiliser une police fournie avec Laser Studio Pro (dossier `resources/fonts/`, chargé au démarrage, donc disponible sur tous les systèmes) : **Dancing Script** pour une écriture manuscrite, **Rubik** en gras pour des titres. **Arial** convient aussi (sous Linux, Liberation Sans la remplace avec les mêmes dimensions). Une autre police n'est pas forcément installée chez l'utilisateur : une police de remplacement, souvent plus large, est alors utilisée. L'éditeur ne distingue que normal et gras : un `font-weight` de 600 ou plus donne le gras de la police. N'ajouter une police au dossier qu'en dernier recours : elle doit avoir une licence libre compatible avec la GPL (OFL par exemple), avec son texte joint, et exister en paquet dans les distributions Linux (le paquet Fedora utilise les polices du système à la place des copies embarquées). Le test `tests/test_bundled_fonts.py` refuse un modèle qui cite une autre police. Pour un rendu exact avec une police non fournie, convertir le texte en chemin dans Inkscape (Chemin → Objet en chemin), mais il ne sera plus remplaçable.

### Le reste

- **Transformations** (`translate`, `scale`, `matrix`…) : prises en compte.
- **Texte pivoté** (écrit dans la longueur d'une étiquette, par exemple) : il reste un texte modifiable, pivoté du même angle dans l'éditeur. Sa taille est mesurée sur le texte remis droit. L'étiquette cadeau en est l'exemple.
- **Images bitmap** (`<image>`) : non importées.

Les modèles ajoutés doivent pouvoir être redistribués avec Laser Studio Pro : indiquer leurs auteurs, leur licence et leur origine dans `info.json`. La bibliothèque est sous **CC BY-SA 4.0** par défaut ; les exceptions (pictogrammes Material Symbols sous Apache-2.0, chiffres de l'horloge tirés de la police Rubik sous OFL-1.1, dessins de la catégorie « Animaux » sous CC0-1.0) sont déclarées dans l'`info.json` du modèle (`license` ou `credits`), dans `packaging/debian/debian/copyright` et dans le `License:` du spec Fedora.

`tests/test_library_geometry.py` vérifie chaque modèle, option par option : découpes fermées, tracés de moins de 32 767 segments (au-delà, Qt tronque le dessin ; simplifier une vectorisation à 0,05 mm suffit), pas de poussière de découpe.
