# Comment graver ou découper avec une image vectorielle

L'onglet **Préparer** est l'éditeur vectoriel. C'est
là que l'on prépare tout travail qui mélange **gravure, marquage et
découpe** : une pièce découpée avec un décor gravé, un texte marqué sur
une forme, plusieurs objets sur la même plaque…

Si la notion de vecteur ne vous est pas familière, commencez par la page
[Images vectorielles](images-vectorielles.md).

## Par où commencer

Vous débutez ? Voici le chemin le plus court, de l'idée à la pièce :

1. **Mettez un dessin sur le canevas** : importez un fichier (voir
   [Importer un dessin](#importer-un-dessin)), partez d'un modèle de la
   [bibliothèque](outil-bibliotheque.md) ou d'un [générateur](outils.md),
   ou dessinez avec les outils de la barre de gauche (voir
   [Ajouter et dessiner](#ajouter-et-dessiner)).
2. **Dites ce que le laser doit faire de chaque élément** en lui donnant un
   calque : gravure, marquage ou découpe (voir
   [Assigner un calque](#assigner-un-calque)).
3. **Vérifiez** avec la [Vue laser](#vue-laser) : l'ordre de découpe et les
   problèmes (objet hors du plateau, tracé ouvert…) s'affichent sur le
   dessin.
4. Passez à l'étape **Configurer** pour régler la vitesse et la puissance de
   chaque calque (voir [Calques et matériaux](calques-et-materiaux.md)),
   puis à l'étape **Graver**.

Quelques mots reviennent souvent sur cette page (les autres sont dans le
[glossaire](../glossaire.md)) :

- **objet** : tout ce qui est posé sur le canevas (forme, texte, tracé
  importé, image, groupe) ;
- **forme** : un rectangle, un cercle, un polygone… qui garde ses réglages
  (taille, nombre de côtés, rayon des coins) tant que vous ne touchez pas à
  ses nœuds ;
- **tracé** : un contour fait de **nœuds** (les points) reliés par des
  **segments**, droits ou courbes. Les courbes sont des **courbes de
  Bézier** : chaque nœud a deux **poignées** qui règlent la courbure ;
- **contour fermé** : un tracé dont la fin rejoint le début. Seul un contour
  fermé peut être gravé rempli.

Vous connaissez déjà un logiciel de dessin vectoriel ? Les raccourcis sont
proches de ceux d'Inkscape, ceux des nœuds reprennent Blender. Toutes les
commandes, avec leur place et leur raccourci, sont réunies dans la
[référence des commandes](#référence-des-commandes), à la fin de la page.

## Le principe : un calque par élément

Chaque élément du dessin est rangé sur un **calque**, et c'est le calque
qui décide de ce que fait le laser : graver, marquer ou découper. Vous
pouvez donc appliquer un calque différent :

- à **un seul élément** (un cercle, une lettre, un trait) ;
- à **un groupe d'éléments** (tout un logo, toutes les découpes
  intérieures) ;
- à **tout le dessin**.

C'est ce qui permet de graver, marquer ou découper **tout ou partie**
d'une image vectorielle. Une forme apparaît dans la couleur de son calque :
vous voyez d'un coup d'œil ce qui sera gravé, marqué ou découpé.

## Importer un dessin

**Importer SVG / DXF / image** (ou glisser-déposer le fichier sur l'éditeur). Un
SVG arrive tel que votre logiciel de dessin (Inkscape, Illustrator…) le
montre :

- **ses calques et groupes sont gardés** : chacun devient un groupe de la
  liste des objets, avec son nom ;
- **chaque objet va sur un calque d'après sa couleur** : noir ou gris foncé
  sur la **gravure**, rouge sur la **découpe**, vert sur le **marquage**
  (les teintes proches comptent aussi) ; une autre couleur va sur le premier
  calque de découpe ;
- **le blanc posé sur une gravure la creuse** : un texte blanc sur un
  bandeau noir reste en réserve, comme à l'écran. Les deux objets forment une
  **Différence** dans la liste : le texte reste modifiable, et **Dégrouper**
  rend la forme pleine. Un objet blanc qui ne recouvre aucune gravure (le fond
  de la page, par exemple) arrive sur le calque **Ignoré**, rien n'est gravé ;
- **les textes restent des textes**, modifiables par double-clic, avec leurs
  lignes et l'espacement de leurs lettres ;
- **ce que Laser Studio Pro ne sait pas lire** (images, dégradés et motifs,
  pointes de flèche, textes sur un tracé) n'est pas importé : un message
  vous dit quoi et combien. Convertissez ces éléments en chemins ou en
  couleur unie avant l'export ; une image s'importe à part ;
- **ce qui est caché dans le fichier** (calque masqué, objet invisible ou
  transparent) arrive sur le calque **Ignoré** : rien n'est affiché ni gravé,
  mais la tête laser de la liste le fait réapparaître. Pratique pour un
  modèle qui contient plusieurs variantes ;
- **ce qui est masqué par un détourage** (clipPath) ou un masque n'est pas
  gravé : seule la partie visible à l'écran est gardée ;
- **un trait en pointillés** donne des tirets (lignes de pliage ou de
  perforation), pas un trait continu ;
- en bas à gauche du plateau, décalé vers la droite de la distance de
  **surbalayage** quand il est activé, pour que la tête ait la place de
  dépasser à gauche.

Si l'éditeur contient déjà des objets (un premier porte-clés, par
exemple), Laser Studio Pro demande quoi faire du nouveau dessin :

- **Ajouter sans toucher aux objets** : il arrive au même endroit, par-dessus ;
- **Supprimer les objets présents** : il les remplace ;
- **Ajouter à droite** : il se place à droite des objets présents ;
- **Ajouter au-dessus** : il se place au-dessus des objets présents.

Il en va de même pour la bibliothèque, les générateurs (boîte, boule de
Noël, porte-clés, puzzle), la vectorisation et Stencil Studio. Le puzzle
garde la position choisie dans sa fenêtre (calée sur l'image), sauf si
vous l'ajoutez à droite ou au-dessus. **Ctrl+Z** annule l'ajout d'un
coup, objets supprimés compris.

Un DXF arrive groupé sur le premier calque de découpe. Pour donner des
calques différents à ses parties, **dégroupez-le** : clic droit ›
**Dégrouper**. Chaque tracé devient un objet séparé.

Le menu **Fichier** va plus vite quand on sait ce qu'on veut :

- **Ouvrir un fichier…** remplace le dessin du plateau affiché, après confirmation ;
- **Ajouter un fichier…** garde toujours les objets présents, et demande seulement où
  placer le nouveau (même choix avec le bouton au-dessus du canevas) ;
- **Recharger le dernier fichier** relit le dernier SVG, DXF ou la dernière image importés,
  par exemple après une retouche dans Inkscape. La nouvelle version prend la place de
  l'ancienne : position, rotation, taille et calque choisis dans LSP sont gardés. Les autres
  retouches faites dans LSP sur ce dessin (nœuds, texte) sont perdues ; **Ctrl+Z** les rend.
  Si le dessin a été dégroupé, supprimé, ou si LSP a redémarré, le fichier est importé à
  nouveau, avec la question habituelle ;
- **Fichiers importés récemment** : les dix derniers.

## Assigner un calque

1. Sélectionnez un ou plusieurs objets : clic, puis **Maj + clic** pour en
   ajouter, ou tracez un cadre autour.
2. Choisissez le calque dans la liste **Calque** du panneau des
   propriétés, ou faites clic droit › **Assigner au calque**.

Pour traiter plusieurs objets comme un seul, groupez-les (voir
ci-dessous) : chacun garde son calque.

## Importer une image à graver

**Importer SVG / DXF / image** accepte aussi une photo ou un dessin en
PNG, JPEG, BMP, WebP ou TIFF (ou glissez-déposez l'image sur le canevas
quand l'éditeur est affiché). L'image arrive en noir et blanc à sa taille
d'origine (d'après sa résolution, 96 DPI à défaut), réduite si elle
dépasse le plateau, sur le calque de **gravure**. On la déplace, la tourne
et la redimensionne comme tout objet.

Si l'image a des bords vides (blancs ou transparents) autour du dessin, une question
propose **Le dessin seul** ou **Toute la page**, avec la taille obtenue. Le dessin seul se
superpose plus facilement à une découpe, et garde sa vraie taille quand la page, plus grande
que le plateau, aurait été réduite. L'image entière reste dans le projet : **Recadrer** permet
de revenir sur ce choix, ou de **Retirer les marges** d'une image déjà importée.

Sélectionnée seule, l'image montre dans le panneau des propriétés les
réglages d'une image : **luminosité**, **contraste**,
**gamma**, **netteté**, **appliquer un filtre** (effet BD), **matière**
(avec **+** pour enregistrer vos réglages comme matière et **−** pour
supprimer la vôtre), **négatif**, **algorithme** de tramage, **image déjà
tramée** et **résolution** (lignes/mm, DPI ou focale). Ils sont propres à
chaque image : deux photos d'un même projet peuvent avoir des réglages
différents, enregistrés avec le projet.

La barre d'édition, en haut du canevas, montre alors les actions de l'image :
**recadrer**, **pivoter** à gauche ou à droite, **miroirs** horizontal et
vertical, **réinitialiser** les réglages, **supprimer**, **comparer les
algorithmes** et **afficher l'originale**. Le canevas montre l'image
tramée telle qu'elle sera gravée ; **afficher l'originale** la montre sans
réglages ni tramage. Recadrer garde l'image entière dans le projet : vous
pouvez élargir le cadre ensuite.

## La liste des objets

À droite du canevas, la liste **Objets** montre tout ce qui est sur la
grille, du dessus de la pile vers le dessous, avec le calque de chacun.
Cliquer une ligne sélectionne l'objet sur le canevas (**Maj + clic** ou
**Ctrl + clic** pour en choisir plusieurs) ; ses propriétés s'affichent
juste en dessous. Un double-clic sur un nom permet de le renommer.

Sur chaque ligne :

- l'**œil**, en première colonne, masque l'objet sur le canevas pour y voir
  plus clair, y compris un objet à l'intérieur d'un groupe (le groupe est
  dessiné sans lui). Un objet masqué **reste gravé** : son nom passe en
  italique.
- le **cadenas**, en deuxième colonne, verrouille l'objet : il ne se clique
  plus sur le canevas et n'a plus de cadre de transformation (pratique pour
  un gabarit ou une image de fond). Il reste gravé et se choisit toujours
  dans la liste ; le clic droit sur le canevas › **Tout déverrouiller** les
  libère tous.
- la **tête laser**, en troisième colonne (faisceau rouge : l'objet est
  gravé), met l'objet sur le calque **Ignoré** quand on clique dessus : il
  n'est plus affiché, ni gravé, ni découpé, son nom est barré et la tête
  laser aussi. L'objet retient son calque : un nouveau clic le lui rend,
  avec ses réglages de gravure ou de découpe. Sur un groupe, elle agit sur tous ses
  objets, chacun retrouvant son propre calque ; dans un groupe combiné, un
  objet ignoré ne compte plus dans l'opération.
- la **poubelle**, tout au bout, supprime l'objet. Dans un groupe, elle le
  retire du groupe (un groupe vidé disparaît aussi). **Ctrl+Z** l'annule.
  **Suppr** fait de même pour toutes les lignes choisies dans la liste.

Un objet masqué ou ignoré ne réagit plus à la souris sur le canevas, mais
on peut le choisir dans la liste : son contour apparaît en pointillés
gris et ses propriétés s'ouvrent. Choisir un calque dans la liste
**Calque** fait réapparaître un objet ignoré sur ce calque (pour un
groupe, sur tous ses objets).

Changer le calque d'un groupe (liste **Calque** des propriétés, ou clic
droit › **Assigner au calque**) le change pour tous les objets du groupe.

## Grouper et combiner (opérations booléennes)

Les boutons sous la liste :

- **Monter** / **Descendre** : change la place de l'objet dans la pile.
- **Grouper** (Ctrl+G) : les objets se déplacent d'un bloc, et gardent
  chacun leur calque et leur remplissage. Un groupe se déplie dans la
  liste pour voir ses objets.
- **Dégrouper** (Ctrl+Maj+G) : rend les objets du groupe, à leur place. Un texte
  redevient un texte modifiable.
- **Combiner** : groupe les objets en ne gardant qu'une surface, gravée
  sur le calque de l'objet du dessous :

| Opération | Ce qui est gravé |
|-----------|------------------|
| Union | Tout ce que couvre au moins un objet |
| Différence | L'intérieur de l'objet du dessous, moins celui des objets du dessus (pour évider une forme) |
| Intersection | Seulement la partie commune à tous les objets |
| Exclusion | Ce que couvre un seul objet ; les chevauchements restent vides |

Les courbes des objets restent des courbes dans le résultat : une union
d'une courbe de Bézier et d'un trait, passée en édition des nœuds, garde
les nœuds et les poignées de la courbe.

Pour une différence, l'ordre compte : dépliez le groupe et utilisez
**Monter** / **Descendre** sur ses objets. Choisir une autre opération
avec le groupe sélectionné la change ; **Grouper** revient à un simple
groupe. Les mêmes choix sont dans **Plus › Combiner** de la barre
d'édition, et dans le clic droit sur la liste quand plusieurs objets y sont
sélectionnés (Groupe, Union, Différence, Intersection, Exclusion,
Dégrouper).

Plus direct : **Union**, **Différence**, **Intersection** et **Exclusion**
du menu **Combiner** de la barre d'édition, en haut du canevas (il apparaît
dès deux objets choisis), ou au clavier **Alt + +**,
**Alt + -**, **Alt + \*** et **Alt + ^**. Comme dans Inkscape, ils
fusionnent directement les objets en **un seul tracé**, avec un seul
ensemble de nœuds, sur le calque de l'objet du dessous. Avec **Maj + clic**
sur l'entrée, vous obtenez à la
place le groupe combiné décrit plus haut, dont les objets restent
modifiables.

- **Diviser** (même menu, ou **Alt + /**) : les objets qui se
  chevauchent sont remplacés par toutes les zones qu'ils découpent, une par
  objet ; deux cercles qui se croisent donnent trois pièces. Pratique pour
  le marquetage et les pochoirs.
- **Aplatir en tracé** (**Plus**, sur un groupe combiné) : le groupe
  devient un simple tracé, à éditer nœud par nœud ; ses objets ne se
  retrouvent plus.
- **Aperçu** : laissez la souris un instant sur une opération du menu, le
  résultat s'affiche en bleu sur le canevas, avant de cliquer. Avec une
  sélection très complexe, il n'y a pas d'aperçu ; un message le dit en bas
  de la fenêtre, et le clic fonctionne normalement.
- **Percer avec l'objet du dessus** (**Plus › Combiner**, deux objets ou plus) :
  l'objet le plus haut découpe sa forme dans chacun des autres, qui restent
  séparés, puis disparaît.
- **Couper avec le trait** (**Plus**, sur un trait ouvert et des formes) :
  le trait coupe les formes qu'il traverse de part en part ; chaque morceau
  devient un objet. Le trait reste, pour couper encore.
- **Modifier les objets d'un groupe** : un double-clic sur un groupe
  l'ouvre ; ses objets se modifient un par un, et le reste du dessin, estompé,
  ne se clique plus. Ce que vous dessinez ou collez pendant ce temps entre dans
  le groupe. Un groupe dans le groupe s'ouvre de même. **Échap** (sans rien de
  sélectionné) le referme, avec la même opération. Enregistré ou gravé ouvert,
  il l'est comme s'il était refermé.
- **Éditer les nœuds d'un objet d'un groupe**, sans ouvrir le groupe :
  outil **Nœuds** (**N**), puis un clic sur le trait de l'objet. **Entrée** ou
  **Échap** termine : le groupe reste un groupe, et une union ou une
  différence est recalculée. Une forme modifiée devient un tracé ; un texte
  n'est pas converti.
- **Souder les parties qui se recouvrent** (**Plus › Tracé**, sur un tracé) :
  une étoile tracée d'un seul trait qui se recoupe, ou des morceaux joints
  qui se chevauchent, laissent un trou là où ils se recouvrent (le canevas
  le montre). Souder en fait une seule surface, gravée en entier. Les
  textes sont soudés d'office : des lettres serrées qui se touchent ne
  laissent plus de trou, et l'intérieur d'un « o » reste vide.

## Les outils de l'éditeur

### Clic droit, barre d'édition et recherche

**Le clic droit sur une sélection reste court** : Couper, Copier, Coller,
Dupliquer, **Calque**, **Ordre**, une ligne propre à ce qui est choisi
(**Éditer les nœuds** sur une forme, **Grouper** sur plusieurs objets,
**Dégrouper** sur un groupe, **Recadrer l'image** sur une image, **Modifier
le croquis** sur un croquis), puis **Supprimer**. Toutes les autres actions
(Tracé, Transformer, Combiner, Verrouiller, Sélectionner…) sont dans la
barre d'édition, en haut du canevas, et dans son menu **Plus** ; la recherche
**F3** les trouve aussi : tapez quelques lettres de leur nom. Dans le vide,
le clic droit propose d'ajouter une forme ou un guide, de sélectionner, les
zooms et **Tout supprimer**.

### Les mêmes touches pour tous les outils

Sous le canevas, une ligne dit
ce que l'outil attend et quelles touches servent à ce moment-là.

- **Échap** annule ce qui est commencé (l'outil reste choisi) ; un second
  Échap revient à la sélection ; en sélection, il désélectionne tout. Dans
  les nœuds, il désélectionne d'abord les nœuds choisis, puis en sort.
- **Entrée** valide : termine un trait ou une courbe, applique les cotes
  tapées. Rien en cours : retour à la sélection.
- **Retour arrière** ou **Ctrl+Z** pendant un tracé retire le dernier point
  (ou le dernier chiffre tapé).
- **Clic droit** pendant un trait ou une courbe le termine ; pendant une
  autre forme, il l'annule ; rien en cours, il revient à la sélection.
- **Double-clic** termine un trait ou une courbe sur le point cliqué.
- **Espace** maintenu : la vue suit la souris, sans lâcher le tracé.
- Une lettre par outil : **V** sélection, **N** nœuds, **R** rectangle,
  **P** polygone, **C** cercle, **E** ellipse, **L** trait, **B** courbe,
  **M** mesure, **K** modifier, **S** ciseaux, **T** texte. L'infobulle de
  chaque bouton la rappelle.

### Couper, copier, grouper au clavier

Sur les objets choisis :

| Touche | Effet |
| --- | --- |
| **Ctrl+X**, **Ctrl+C** | couper, copier |
| **Ctrl+V**, **Ctrl+Maj+V** | coller à côté, coller à la même place |
| **Ctrl+D** | dupliquer |
| **Ctrl+G**, **Ctrl+Maj+G** | grouper, dégrouper |
| **Ctrl+Maj+C** | convertir en tracé |
| **Suppr** | supprimer |
| **Ctrl+Z**, **Ctrl+Y** | annuler, refaire |
| **Ctrl+0** | voir tout le plateau (en AZERTY, avec ou sans **Maj**) |

Ces touches agissent aussi quand vous venez de cliquer dans la liste des
objets. Dans les nœuds, **Ctrl+X** dissout les nœuds choisis ; il ne coupe
que des objets entiers. Dans la liste, **Suppr** sur un objet d'un groupe ne
retire que cet objet ; sur le canevas, il supprime le groupe.

### Maj, Alt et Ctrl pendant un geste

**Maj, Alt et Ctrl** ont le même sens partout, et se lisent pendant le
geste : les appuyer ou les relâcher change l'aperçu.

| Geste | Maj | Alt | Ctrl |
| --- | --- | --- | --- |
| Rectangle | base par pas de 15°, puis un carré | — | sans accroche |
| Ellipse | un cercle | depuis le centre | sans accroche |
| Cercle, polygone | sommet par pas de 15° (polygone) | depuis un bord : le diamètre | sans accroche |
| Trait, courbe | segment par pas de 15° (horizontal, vertical, 45°…) | — | sans accroche |
| Déplacer à la souris | sur un seul axe | laisse une copie à la place de départ | sans la grille |
| Clic sur un objet | ajouter ou retirer de la sélection | l'objet du dessous | ajouter ou retirer |
| Flèches | 10 mm | 0,1 mm | — |
| Molette | défilement horizontal | — | — |

### Accroche

Pendant un tracé ou une mesure, le curseur s'accroche aux
points des objets, chacun avec son symbole et son nom à côté : extrémité
ou coin (carré), milieu d'un côté ou d'un arc (triangle), centre (rond),
quadrant d'un cercle ou d'une ellipse (losange), intersection de deux
contours (croix). À défaut, il s'aligne sur la verticale ou l'horizontale
d'un de ces points (ligne rose en pointillés), puis sur un guide, puis sur
la **grille magnétique** (en bas du menu **Affichage › Accroche**, avec son
pas). Ce menu **Accroche** choisit les cibles ; **Ctrl** maintenu les coupe
toutes. En déplaçant des objets, leurs bords et leur centre se calent sur
ceux des autres objets (décocher « Alignement » pour l'éviter), et une pièce
se place au **même écart** que deux autres pièces voisines (les deux écarts
égaux s'affichent en rose).

Dans le même menu : le **rayon d'accroche** (petit, moyen, grand : la
distance à l'écran à laquelle le curseur est attiré) et la forme de la
**grille magnétique** : carrée, **isométrique** (triangles, pour dessiner en
perspective) ou **polaire** (cercles et rayons tous les 15° autour du centre
du plateau). Les nœuds des grilles isométrique et polaire s'affichent en
léger quand la grille magnétique est cochée.

### Taille de la feuille

Par défaut, le canevas a la taille du plateau de la machine. Pour dessiner
sur la feuille que vous allez graver, cliquez sur l'icône de **feuille**, à
côté du zoom, puis choisissez :

- une taille courante : A5, A4, A3, 20 × 20, 30 × 20, 30 × 30 ou 40 × 30 cm ;
- **Paysage** ou **Portrait** ;
- **Sur mesure**, pour une chute par exemple ;
- **Plateau**, pour revenir à la taille de la machine.

Posez la feuille dans le **coin en bas à gauche** du plateau, l'origine de la
machine. Changer de feuille ne déplace et ne redimensionne aucun objet. Le
signe ⚠ signale une feuille plus grande que le plateau : la machine n'en
atteint qu'une partie. Avant la gravure, le logiciel vérifie toujours les
limites de la **machine**, pas celles de la feuille. La taille choisie est
enregistrée dans le projet.

### Règles et guides

Des règles en mm bordent le canevas, la position du
curseur y est marquée en rouge. Tirer depuis la règle du haut pose un
guide horizontal, depuis celle de gauche un guide vertical ; un guide se
déplace à la souris et disparaît s'il est relâché hors du plateau. Un
**double-clic** sur un guide permet de taper sa position et son angle ;
clic droit > **Ajouter un guide…** en pose un au point cliqué, horizontal
(0°), vertical (90°) ou **incliné** (tout autre angle), qui accroche le
dessin comme les autres. Les guides sont enregistrés avec le projet et ne
sont jamais gravés. Sous
Linux, Alt + glisser déplace parfois la fenêtre entière : le bureau
(KDE, GNOME) garde ce geste ; il se règle dans ses paramètres.

### Cadre de transformation

La sélection est entourée d'un cadre bleu à
huit poignées carrées et un rond au-dessus :

- un **coin** change largeur et hauteur ensemble (**Maj** : en gardant les
  proportions), un **milieu** une seule direction ; le côté opposé reste en
  place, ou le point d'ancrage avec **Alt** ;
- **Ctrl** + un **milieu** incline la sélection (le côté opposé reste en
  place) ; les objets inclinés deviennent des tracés ;
- le **rond** fait tourner la sélection autour du point d'ancrage (**Maj** :
  par pas de 15°) ;
- le **point d'ancrage** (la croix au centre, sur un cadre assez grand) se
  glisse où l'on veut : rotation et Alt partent de lui. Il revient au centre
  quand la sélection change ;
- la taille, l'angle ou l'inclinaison s'affichent près du curseur. Pendant
  le geste, **tapez la valeur** voulue (« 55 », « 5cm », « 30° », Tab pour
  la cote suivante) puis **Entrée** ; **Échap** remet tout en place,
  **Ctrl+Z** l'annule ensuite d'un coup.

**Transformer…** (**Ctrl+Maj+M**, ou **Plus › Transformer**) : déplacement, échelle en
%, rotation et inclinaison chiffrés. Avec des **copies**, chaque copie
reçoit la transformation de la précédente : une rangée de pièces qui
rétrécissent, une spirale de copies qui tournent.

### Mettre à l'échelle d'après une mesure

Un plan importé à la mauvaise
échelle : mesurez une cote connue avec l'outil **Mesure**, sélectionnez le
dessin, puis **Plus › Transformer** › *Mettre à l'échelle d'après la mesure…* et tapez
la vraie longueur.

Au clavier : **Maj+H** miroir gauche-droite, **Maj+V** miroir haut-bas
(autour du centre de la sélection), **Maj+R** quart de tour, **[** et
**]** tournent de 15° (aussi dans **Plus › Transformer**).

### Aperçu et cotes tapées

Pendant un tracé, la forme finale s'affiche en
pointillé, remplie de la couleur du calque, et passe en **rouge** si elle
sort du plateau. À côté du curseur, ses cotes suivent la souris. Il suffit
de taper un nombre pour fixer la cote entre crochets : la souris ne règle
plus que les autres. **Tab** (ou **x**) passe à la cote suivante,
**Maj+Tab** revient à la précédente, **Entrée** applique.

- Rectangle et ellipse : largeur puis hauteur (« 30x20 » puis Entrée fait
  un rectangle droit de 30 × 20 mm). Une largeur seule donne la base d'un
  rectangle, dans la direction du curseur, puis on tape ou on tire sa
  profondeur.
- Cercle et polygone : le rayon.
- Trait, courbe et mesure : la longueur, puis l'angle (0° vers la droite).
  Entrée pose le point ; sans rien de tapé, Entrée termine le tracé.
- Les unités se tapent après le nombre (**mm** par défaut, **cm**, **m**,
  **in**, **°**), la virgule vaut le point, et les calculs sont permis :
  « 2,5cm », « 1in+3 », « 120/4 ».

## Ajouter et dessiner

- **+ Texte** (ou **T**) : cliquez sur le canevas là où écrire et tapez
  directement ; **Entrée**, **Échap** ou un clic ailleurs termine
  (**Maj + Entrée** : nouvelle ligne). Un double-clic sur le texte ouvre
  ensuite sa fenêtre : police, gras, italique, taille, espacement des
  lettres, droit ou courbé sur un cercle. Clic droit › Ajouter une forme ›
  Texte ouvre directement cette fenêtre.
  **Texte variable** : des champs entre accolades sont remplacés au dessin
  et à la gravure : `{date}` (12/12/2026), `{heure}`, `{annee}` et `{n}`, le
  numéro de l'exemplaire dans **Dupliquer en série** (`{n:03}` l'écrit sur
  trois chiffres : 001, 002…). « Lot {n} — {date} » se met à jour seul.
- La barre d'outils à gauche du canevas commence par les outils qui
  agissent sur le dessin : **Sélection**, **Nœuds** et **Croquis** ; après
  un séparateur viennent ceux qui ajoutent : **Texte**, puis les formes.
- Formes, dans la barre d'outils à gauche du canevas : **Rectangle**,
  **Polygone**, **Cercle** et **Ellipse**, au clic-glisser sur le canevas
  ou en deux clics (Échap pour annuler). Le rectangle et l'ellipse vont
  d'un coin de leur cadre à l'autre (**Maj** : carré, cercle ; **Alt** :
  depuis le centre) ; le cercle et le polygone se tracent depuis leur
  centre (vers un sommet pour le polygone, à six côtés au départ, qui
  suit le curseur).
- Les boutons à petite flèche ont d'autres **modes** (clic maintenu, ou
  retaper la lettre de l'outil pour passer au suivant) :
  - Rectangle : **2 coins**, **3 points** (base puis profondeur, pour un
    rectangle incliné), **fente** (les deux centres, puis la largeur : un
    oblong pour les tenons et les rainures) ;
  - Polygone : **polygone régulier**, **étoile** (cinq branches au
    départ) ou **spirale** (depuis le centre jusqu'au rayon extérieur, quatre
    tours au départ, réglables dans les propriétés) ;
  - Cercle : **centre et rayon**, **2 points** (le diamètre),
    **3 points** (le cercle qui passe par trois points, pour retrouver un
    trou sur la photo de la caméra), **arc 3 points** (début, fin, puis un
    point par lequel il passe).
- La taille et la position d'une forme se changent dans les propriétés,
  sous la liste des objets, avec le **nombre de côtés** d'un polygone, les
  **branches** et le **rayon intérieur** d'une étoile, et le **rayon des
  coins** d'un rectangle, d'un polygone ou d'une étoile (coins arrondis).
- **X** sur une sélection en fait des **lignes de construction** : en
  pointillés, elles accrochent le dessin mais ne sont jamais gravées ;
  **X** à nouveau les rend normales (aussi dans **Plus**). Pour une
  ligne : le **Trait**, ci-dessous.
- **Trait** et **Courbe de Bézier** : un clic pose chaque point, **Entrée**,
  un double-clic ou un clic droit termine le tracé (**Retour arrière** retire
  le dernier point, **Échap** abandonne). Chaque point posé est marqué d'un point jaune (avec ses
  poignées pour une courbe). Un clic sur le premier point ferme la forme et
  termine le tracé : il passe en bleu quand le curseur est dessus. Le
  trait relie les points par des droites ; la courbe passe par les points
  en restant lisse. **Maj** enfoncé, le segment depuis le point
  précédent suit un angle multiple de 15° (horizontal, vertical, 45°…).
  Grille magnétique active, chaque point se cale sur la grille (5 mm par
  défaut, réglable dans la barre de l'éditeur). L'outil reste actif pour le
  tracé suivant. Ensuite, chaque **Entrée** bascule : une première fois,
  retour à la sélection (l'objet tracé reste choisi) ; puis ouverture de
  ses nœuds, pour tirer les poignées d'une courbe ; puis retour à la
  sélection, et ainsi de suite. Ce va-et-vient marche aussi après un
  rectangle, un polygone, un cercle ou une ellipse.
- Dans le **Trait**, la touche **A** bascule entre droite et **arc
  tangent** : le segment suivant part dans le prolongement du précédent et
  s'arrondit jusqu'au point cliqué (pratique pour les bords arrondis d'une
  pièce). **A** à nouveau revient aux droites.
- Formes toutes prêtes, au **clic droit › Ajouter** sur le canevas : un
  **point** (petit cercle de 0,5 mm sur le calque de découpe, pour marquer
  un perçage) et un **trou de vis** (M2 à M8, au diamètre de passage). Sur
  une sélection, **Plus › Tracé** propose aussi **Cercles concentriques…**
  (autour d'un cercle : nombre et écart, négatif vers l'intérieur) et
  **Ajouter des encoches…** sur un rectangle (créneaux d'emboîtement :
  largeur des créneaux, profondeur égale à l'épaisseur du matériau).
- **Mesure** : mesurer une distance sur le canevas.
- **Modifier** (**K**, sous la Mesure) retouche les tracés au clic,
  comme le menu Modifier de Fusion. Au survol, ce qui va changer s'affiche
  en rouge ; l'outil reste actif, et chaque clic s'annule par Ctrl+Z. Ses
  modes (clic maintenu sur le bouton, ou **K** à nouveau) :
  - **Ajuster** : un clic retire le morceau de contour entre les deux
    croisements qui l'encadrent (un contour qui ne croise rien part en
    entier) ;
  - **Prolonger** : un clic près d'une extrémité d'un trait l'allonge
    jusqu'au contour suivant ;
  - **Congé** et **Chanfrein** : un clic sur un coin l'arrondit ou le
    coupe ; **Maj + clic** traite tous les coins du contour. Tapez le
    rayon (ou la distance) puis **Entrée** : il reste pour les clics
    suivants (2 mm et 1 mm au départ) ;
  - **Décaler** : un clic choisit l'objet, la souris règle la distance
    (vers l'extérieur ou l'intérieur), ou tapez-la ; un second clic ou
    **Entrée** ajoute le contour décalé.
  - **Pont de maintien** : un clic sur un contour fermé d'un objet en
    découpe y pose un pont (la pièce reste tenue à la plaque) ; un clic sur
    un pont le retire, le glisser le déplace le long du contour. Les ponts
    posés à la main remplacent, sur ce contour, ceux répartis par le
    calque, et suivent l'objet quand il bouge ou change de taille.
  - **Remplir une région** : un clic dans une zone fermée par plusieurs
    traits qui se croisent (même s'ils sont des objets séparés) y crée la
    forme de cette zone, sur le calque des formes dessinées.
  Une forme retouchée devient un tracé.
- **Ciseaux** (**S**) : un clic coupe un tracé au point cliqué, sans
  qu'il faille un croisement. Le morceau entre deux coupes est sélectionné :
  **Suppr** le retire. **Maj + clic** retire le segment jusqu'au nœud ou au
  croisement suivant. **Échap** revient à la sélection.
- **Bibliothèque** (menu *Outils*) et **Générateurs** (en tête de la
  barre d'édition, en haut du canevas : boîte, puzzle, boule de Noël,
  porte-clés, dessous de verre, guirlande) : voir [Les outils](outils.md).
- **Vectoriser une image**, à côté d'*Importer SVG / DXF* : ouvre l'onglet
  *Vectorisation d'image*, pour transformer une photo ou un dessin en tracé.
  Ces deux gros boutons ne sont là que sur un canevas vide ; ensuite, **Ajouter un
  fichier**, au même endroit, ajoute un SVG, un DXF ou une image au dessin en cours.
  Le menu **Fichier** le propose aussi (voir plus haut).
- Sur un canevas vide, l'accueil propose de commencer ou de reprendre :
  - **Importer un fichier** (SVG, DXF ou image) ;
  - **Dessiner** : l'accueil s'efface pour laisser dessiner texte et formes
    avec les outils de gauche ; il revient quand le canevas est vidé ;
  - **Partir d'un modèle** : un menu avec la **Bibliothèque de modèles**
    et chacun des générateurs (boîte, puzzle, boule de Noël, porte-clés…) ;
  - **reprendre un projet** : les quatre derniers projets, avec leur date
    (« hier », « il y a 4 jours »), et **Ouvrir un autre projet…**. Tous les
    projets récents restent dans **Fichier › Projets récents**.

  Vous pouvez aussi glisser un fichier n'importe où dans la fenêtre. Pour
  vectoriser une photo, utilisez **Vectoriser une image**, en haut, ou
  importez l'image.

## Retoucher un tracé

Ces commandes changent un tracé entier, sans passer par ses nœuds. Elles
sont dans le menu **Plus › Tracé** de la barre d'édition, qui ne montre que
celles qui s'appliquent à la sélection, et dans la recherche **F3**.

- **Simplifier** (**Ctrl + L**, à répéter) : moins de nœuds, à un dixième
  de millimètre près ; utile après une vectorisation ou un import.
- **Lisser** : un tracé anguleux devient une courbe douce qui passe par
  les mêmes nœuds.
- **Inverser le sens** : le laser parcourt le contour dans l'autre sens.
- **Fermer les trous…** : relie les bouts presque joints (un DXF importé
  trait par trait devient un contour fermé, que l'on peut graver rempli).
- **Fermer la forme** (**Plus**, sur un trait ou une courbe ouverte) :
  relie le dernier point au premier, par une droite pour un trait, en
  courbe pour une courbe.
- **Contour du trait…** : un trait devient la surface de sa largeur, à
  graver ou à découper.
- **Décaler le contour…** (aussi dans le menu **Tracés et textes**) ajoute
  un contour à la distance choisie, vers l'extérieur ou l'intérieur, et
  demande un nombre de copies : 3 copies à 2 mm donnent des contours à 2, 4
  et 6 mm. Les coins du contour agrandi sont arrondis, quelle que soit la
  forme (un rectangle aussi), les formes qui se touchent ne font plus qu'un
  contour et les trous rétrécissent. Sur un texte, le contour agrandi
  entoure toutes les lettres, trous bouchés, comme la base d'un porte-clés.
  Pour décaler à la souris, voyez le mode **Décaler** de l'outil
  **Modifier** (**K**).
- **Agrandir le contour** (**Ctrl + )**) et **Rétrécir le contour**
  (**Ctrl + (**) : le premier appui crée un contour à 1 mm sous l'objet
  choisi, les suivants agrandissent ou rétrécissent ce même contour de 1 mm,
  que l'objet ou son contour soit choisi. Revenu à 0 mm, le contour
  disparaît. Des appuis rapprochés s'annulent d'un seul **Ctrl+Z**.
- **Ponts de pochoir…** (sur un texte ou une forme) : pour un pochoir,
  l'intérieur des lettres fermées (O, A, B, D…) tomberait à la découpe ; une
  barre de matière, de la largeur choisie, le relie au reste. Le texte
  devient un tracé.
- **Convertir en tracé** (**Ctrl+Maj+C**, bouton de la barre d'édition,
  aussi dans **Plus › Tracé** et la recherche d'actions **F3**) : le texte,
  la forme (rectangle, ellipse, polygone, étoile, spirale…) ou le croquis
  devient un tracé ordinaire aux nœuds modifiables, à la même place, avec la
  même taille, la même rotation, les mêmes miroirs et le même calque ; les
  trous des lettres restent des trous. Il ne se retape plus au clavier et ne
  se règle plus par ses cotes. Sur un groupe, ce sont ses objets qui sont
  convertis, sous-groupes compris : le groupe reste un groupe, avec son
  opération (pour en faire un seul tracé, utilisez **Aplatir en tracé**).
  Plusieurs objets se convertissent d'un coup, en une seule étape
  d'annulation ; les tracés et les images de la sélection sont laissés tels
  quels.

**Souder les parties qui se recouvrent**, **Cercles concentriques…**,
**Ajouter des encoches…** et **Rendre paramétrique (croquis)** sont dans le
même menu : voir [Grouper et combiner](#grouper-et-combiner-opérations-booléennes),
[Ajouter et dessiner](#ajouter-et-dessiner) et
[Le croquis paramétrique](#le-croquis-paramétrique).

## Modifier

- Un objet en **gravure remplie** a l'intérieur grisé et se sélectionne d'un
  clic n'importe où dedans. Un objet en **découpe**, **marquage** ou
  **perforation** se sélectionne d'un clic sur son trait : un clic à
  l'intérieur d'un contour de découpe atteint ce qu'il entoure (le texte
  d'un porte-clés, par exemple).

- Panneau des propriétés : position **X / Y**, **Largeur**, **Hauteur**,
  **Rotation**, et **Ancrage** (le coin qui reste en place quand la taille
  change, pour une forme). Largeur et hauteur s'appliquent à tout objet
  (tracé importé, texte, image, groupe) et à plusieurs objets à la fois :
  l'ensemble change de taille, son coin bas-gauche reste en place. Le bouton
  chaîne à droite des deux valeurs **conserve le ratio** : la hauteur suit
  la largeur, et inversement.
- Pour un texte, le panneau montre aussi son **texte**, sa **police**,
  **gras** et **italique**, sa **taille**, l'**espacement des lettres** et
  son **étirement** (en %) : modifiables directement, le canevas suit à
  chaque frappe. Changer sa hauteur change aussi sa taille de police ; sa
  largeur aussi si le ratio est conservé, sinon le texte s'étire (lettres
  plus larges ou plus étroites, même hauteur). Un texte sur un cercle ou le
  long d'un tracé ne s'étire pas : le ratio reste alors conservé. L'arc, le texte
  sur un tracé et les préréglages restent dans la fenêtre Texte (double-clic).
- **La barre d'édition suit l'objet choisi.** En haut du canevas, avec des
  noms écrits : sans sélection, **Générateurs**, **Annuler** (Ctrl+Z),
  **Refaire** (Ctrl+Y) et **Disposer** ; une forme ou un texte ajoute
  **Modifier la sélection**, **Pivoter 90°**, **Dupliquer**,
  l'icône **Convertir en tracé** (s'il y a de quoi convertir), **Tracés et
  textes** et **Supprimer** ; deux objets ou plus, **Combiner** ; une image,
  ses propres actions (recadrer, pivoter, miroirs, réinitialiser, tramage,
  originale). **Plus** réunit toutes les autres actions de la sélection :
  Tracé, Transformer, Ordre, Verrouiller, Ligne de construction,
  Sélectionner…
- **Tout supprimer** : clic droit dans le vide (une question le confirme).
- **Zoom avant** (Ctrl++), **Zoom arrière** (Ctrl+-) et tout le plateau (Ctrl+0) : les boutons **+** et
  **−**, toujours visibles en haut à droite du canevas, le clic droit dans le vide, ou la molette de la souris, qui zoome autour du
  pointeur : le point visé reste sous la souris, on recadre en zoomant.
- **Cadrer** (touche **4** : en AZERTY, la touche « ' 4 » de la rangée du haut, avec ou sans Maj, ou le 4 du
  pavé numérique), à côté des boutons **−** et **+** : le zoom
  s'adapte pour montrer toutes les pièces de la scène, avec une petite marge, même si un objet est
  choisi ; sur un canevas vide, tout le plateau.

## Éditer les nœuds (courbes de Bézier)

Un tracé est fait de **nœuds** reliés par des **segments**. Éditer ses nœuds
change sa forme point par point : déplacer un coin, arrondir une courbe,
ajouter ou retirer des points.

### Entrer et sortir

- **Entrer** : un **double-clic sur un tracé**, ou **Entrée** sur l'objet
  sélectionné ; ou le bouton **Nœuds** (**N**), sous la flèche
  **Sélection** de la barre de gauche, puis un clic sur un tracé ; ou
  **Tracés et textes › Éditer les nœuds** dans la barre d'édition. Un texte
  ne s'ouvre ainsi que par le clic droit › **Éditer les nœuds** : un
  double-clic sur un texte ouvre sa fenêtre Texte.
- **Sortir** : **Entrée** ou **Échap**, la flèche **Sélection** (**V**), ou
  choisir un autre objet (clic sur le canevas, liste des objets, **Tab**) :
  les modifications sont gardées.
- Une forme ne devient un tracé que si vous modifiez ses nœuds : sortir sans
  rien changer la laisse comme elle était. Le tracé garde son nom, son
  calque et sa place dans la pile, et **Ctrl+Z** rend la forme. Les réglages
  d'une forme (taille, côtés, coins) se font plutôt dans les propriétés,
  sous la liste des objets.
- Un texte dont les nœuds sont modifiés ne se retape plus au clavier : la
  ligne d'aide, sous le dessin, vous en avertit.
- Dans un groupe, cliquez l'objet à éditer. Pour fondre un groupe combiné
  en un seul tracé : **Plus › Aplatir en tracé**.
- **Exploser en segments** (menu **Tracés et textes**) découpe un tracé en
  morceaux séparés, sans passer par les nœuds.

### Choisir des nœuds et des segments

- Une courbe montre ses vrais nœuds (quatre pour une ellipse) : la glisser
  par un nœud garde la courbe, et un **double-clic** sur elle ajoute un
  nœud sans la déformer.
- Un **clic sur un nœud** le choisit (il passe en bleu) et montre ses
  **poignées de courbe** : les glisser change la courbe.
- **Maj + clic** ajoute ou retire un nœud du choix, un **cadre** tiré dans
  le vide choisit les nœuds qu'il contient, **Ctrl + A** les choisit tous
  et **L** choisit tout le tracé sous la souris. Glisser l'un d'eux les
  déplace ensemble.
- Un **clic sur un segment** (le trait entre deux nœuds) le choisit avec
  ses deux nœuds : il s'épaissit en bleu, et le glisser le déplace.
  **Maj + clic** choisit plusieurs segments.

### Retirer, diviser, relier

Le clic droit propose les actions qui s'appliquent au choix ; chacune a
aussi sa touche :

- **Suppr** (ou **Ctrl + X**, « dissoudre ») retire les nœuds choisis en
  gardant au mieux la forme ; **X** retire le nœud avec les segments qui le
  touchent : le tracé s'ouvre.
- **Suppr** sur un segment (clic droit › **Supprimer le segment**) le
  retire : un contour fermé s'ouvre à cet endroit, un tracé ouvert s'y
  coupe en deux.
- **Dissoudre le segment** (**Ctrl + X**) : ses deux nœuds sont retirés, le
  contour reste fermé et la courbe passe au mieux par où ils étaient.
- **Diviser le segment…** (**Ctrl + R**) : des points blancs montrent les
  nœuds à ajouter, à intervalles réguliers ; la **molette** en ajoute ou en
  retire, **Entrée** les ajoute (sans changer la forme), **Échap** annule.
- Deux nœuds choisis : **Fusionner les deux nœuds** (**M**), au milieu, sur
  le premier ou sur le dernier choisi ; **Relier les deux extrémités**
  (**F**) les joint par une droite (avec un seul nœud choisi, **F** ferme
  son tracé).
- **Détacher en un nouvel objet** (**P**) : les segments choisis deviennent
  un objet à part.

### Placer au millimètre et accrocher

- Les champs **X** et **Y** des propriétés montrent la position des nœuds
  choisis, sur le plateau : y taper une valeur les y place. Avec plusieurs
  nœuds, une valeur en **rouge** est celle du premier, les autres
  diffèrent ; en taper une les met tous dessus, ce qui les aligne d'un coup.
- Un nœud glissé **s'accroche** comme au dessin : aux autres nœuds, aux
  milieux, centres et intersections, puis aux guides et à la grille
  magnétique ; un trait rose en pointillé montre qu'il est aligné avec un
  autre nœud.
- Pendant le glisser, **Maj** le garde sur l'horizontale ou la verticale de
  son départ et **Ctrl** coupe l'accroche ; **Alt** en tirant une poignée
  de courbe la bouge seule (le nœud devient dur).
- Les **flèches** déplacent les nœuds choisis de 1 mm (**Maj** : 10 mm,
  **Alt** : 0,1 mm), comme les objets.

### Les touches de Blender

Des **touches, les mêmes que dans Blender**, agissent sur les nœuds ou
segments choisis. La souris règle le geste sans bouton enfoncé ; un clic
ou **Entrée** le valide, un clic droit ou **Échap** l'annule :

| Touche | Effet |
| --- | --- |
| **G** | déplacer avec la souris ; **X** ou **Y** ensuite : sur un seul axe |
| **G** puis **G** | glisser le long du tracé, droite ou courbe |
| **S** | rapprocher ou éloigner les nœuds de leur milieu ; **X** ou **Y** : sur un seul axe |
| **B** | couper un coin entre deux segments droits ; la **molette** ajoute des points pour l'arrondir |
| **R** | tourner autour du milieu des nœuds choisis ; **Maj** : par pas de 15° |
| **O** | déplacement proportionnel : pendant **G**, **S** ou **R**, les nœuds voisins suivent en douceur, jusqu'au rayon réglé à la **molette** ; **O** à nouveau l'arrête |
| **E** | prolonger un tracé ouvert : un nouveau nœud part de l'extrémité choisie |
| **F** | relier deux extrémités par une droite ; avec un seul nœud choisi, fermer son tracé |
| **L** | choisir tout le tracé sous la souris |
| **P** | détacher les segments choisis en un nouvel objet |
| **Ctrl + R** | diviser le segment sous la souris (ou les segments choisis) |
| **X** | supprimer : le nœud part avec les segments qui le touchent, le tracé s'ouvre |
| **Ctrl + X** | dissoudre : le nœud part, ses voisins restent reliés (comme **Suppr** sur un nœud) |
| **M** | fusionner deux nœuds voisins, ou deux extrémités : au milieu, sur le premier ou sur le dernier choisi |

Une **valeur tapée** pendant le geste remplace la souris : **G X 10** puis
**Entrée** déplace de 10 mm vers la droite, **G Y -5** de 5 mm vers le bas,
**R 45** tourne de 45°, **S 2** double l'écart et **S X 0** aligne les
nœuds sur une même verticale.

Les lettres **R**, **P**, **E**, **L**, **B**, **M** et **S** ne choisissent
donc pas d'outil pendant l'édition des nœuds : en sortir d'abord (**V** ou
**Entrée**).

### Types de nœuds et de segments

La barre qui apparaît en haut du canevas pendant l'édition des nœuds (et le
clic droit sur un nœud) change les nœuds choisis, comme dans Inkscape :

- **Nœud dur** : ses deux poignées bougent séparément (un angle) ;
- **Nœud doux** : ses poignées restent alignées (la courbe passe sans
  angle) ; sur un coin, des poignées apparaissent et l'arrondissent ;
- **Nœud symétrique** : alignées et de même longueur ;
- **Lissage automatique** : poignées placées d'après les nœuds voisins,
  et replacées quand on les déplace (tirer une poignée à la main en fait
  un nœud doux) ;
- **Segments en droites** ou **Segments en courbes** : les segments entre
  deux nœuds choisis, ou à défaut ceux qui touchent le nœud choisi ;
- **Point de départ** : le nœud choisi devient le point où le laser entre
  dans le contour.

## Vue laser

L'interrupteur **Vue laser**, en haut à droite du canevas (à côté du menu **Affichage**), montre par-dessus le
dessin ce que la machine fera, et se met à jour pendant qu'on dessine :

- le trait réellement suivi par le laser sur les calques de contour, en
  pointillés orange : décalé du kerf si la compensation est active, ouvert
  aux ponts de maintien ;
- l'**ordre de découpe** (un numéro au départ de chaque tracé, l'intérieur
  avant l'extérieur si l'ordre sûr est actif) et le **sens** (une flèche) ;
- en rouge, les **problèmes de géométrie**, avec la raison à côté : objet
  **hors du plateau**, **tracé ouvert** sur un calque de remplissage (il ne
  sera pas rempli), **détail plus fin que le spot** du laser (un trait à
  remplir plus mince que lui, un trou à découper plus petit que deux fois
  lui : il ne restera qu'un point brûlé ; taille du spot dans les réglages
  de la machine), objet **en double** (coupé deux fois), **contours de
  découpe croisés**. Cliquez l'objet pour le choisir et le corriger.

## Organiser

- **Choisir à la souris** : un **cadre tiré vers la droite** (bleu) choisit
  les objets entièrement dedans ; **vers la gauche** (vert), ceux qu'il
  touche. **Alt + glisser** dans le vide trace un **lasso** à main levée
  (**Maj** ajoute à la sélection). **Alt + clic** sur un objet choisit
  celui qui est **dessous** (chaque clic descend d'un cran, puis revient au
  premier). Au survol, l'objet qu'un clic choisirait s'éclaire en bleu.
  **Tab** / **Maj + Tab** passent à
  l'objet suivant ou précédent (Échap vide la sélection, et Tab quitte
  alors le canevas).
- **Plus › Sélectionner** (ou clic droit dans le vide) : les objets de **même calque**, **même
  type** ou **même taille** que la sélection, **Inverser la sélection**
  (Ctrl + I), et les **tracés ouverts** (un trait, un contour mal fermé
  d'un DXF : à vérifier avant une découpe).
- Le **clic droit** s'adapte à ce qui est cliqué. Sur un objet ou la
  sélection, il reste court (voir plus haut) ; le menu **Plus** de la barre
  d'édition ne propose que ce qui s'applique à la sélection, les entrées
  moins courantes rangées en sous-menus : **Tracé** (simplifier, lisser,
  décaler, ponts de pochoir, cercles concentriques, encoches, rendre
  paramétrique…), **Transformer** (taille, Transformer…, rotation, miroirs,
  réseau circulaire), **Ordre** et **Dupliquer** (dupliquer, en série,
  gabarit) ; **Combiner** regroupe aussi Diviser et Percer. Dans le vide,
  le clic droit propose **Ajouter une forme**, un guide, **Sélectionner**,
  les zooms et **Tout supprimer**. En édition des nœuds, seulement les
  actions du nœud ou du segment cliqué.
- Clic droit › **Ordre** : **Tout dessus** (Origine), **Monter d'un cran**
  (Page préc.), **Descendre d'un cran** (Page suiv.), **Tout dessous**
  (Fin). L'ordre compte pour une différence.
- **Ctrl + Maj + V** colle à la même place que l'original (Ctrl + V le
  décale de 5 mm).
- **Coller une image copiée ailleurs** : une capture d'écran, une image
  copiée dans le navigateur ou dans un logiciel de dessin se colle par
  **Ctrl + V**. Elle arrive au centre de la vue, sur le calque de gravure,
  à sa taille d'origine (réduite si elle dépasse le plateau). Ctrl + V
  colle toujours ce qui a été copié en dernier : un Ctrl + C dans
  l'éditeur reprend la main sur l'image.
- **Alignement / Distribution** : une rangée de boutons, sous les
  propriétés de la sélection, aligne les objets à gauche, au centre, en
  haut…, ou les répartit à intervalles égaux (trois objets au moins). Le
  bouton **⋯** choisit sur quoi aligner : **l'ensemble de la sélection**
  (par défaut), **le premier objet choisi** (il ne bouge pas, les autres
  viennent à lui) ou **le plateau** (un seul objet suffit : à droite du
  plateau, centré…). Il propose aussi de **répartir avec un écart** tapé
  en millimètres, horizontalement ou verticalement (deux objets au moins,
  le plus à gauche ou le plus bas reste en place).
  Au clavier : **Ctrl + Alt + flèche** aligne sur le bord correspondant,
  **Ctrl + Alt + C** centre (Alt + flèche seul reste le petit déplacement).
- **Accroche à la grille** (menu **Affichage › Accroche**, avec son pas) pour placer les objets au millimètre.
- **Dupliquer en série**, **Imbrication auto** et **Gabarit de placement** :
  le menu **Disposer** de la barre d'édition. Ces outils et le **texte le
  long d'un objet** sont décrits dans [Les outils](outils.md).
- **Réseau circulaire…** (menu **Disposer**, ou **Plus › Transformer**) :
  copie la sélection sur un cercle, comme les heures d'une horloge. Réglez
  les **Exemplaires (original compris)**, le **Rayon** (0 : autour du centre
  de la sélection), l'**Arc couvert** (360° pour un tour complet, moins pour
  un éventail) et **Faire tourner les copies avec le cercle**. L'original
  reste en haut, le centre du cercle est sous la sélection.
- **Plein écran** pour travailler plus confortablement.

## Le croquis paramétrique

Pour une pièce technique (boîte, support, gabarit), un **croquis** garde les
liens entre les traits : on change une mesure, et le reste suit.

1. **Commencer un croquis**, de deux façons :
   - le bouton **Croquis** de la barre de gauche (ou clic droit › Ajouter
     une forme › **+ Croquis**) ouvre un croquis vide, le **Trait** prêt.
     Ce bouton est un interrupteur : il reste enfoncé tant qu'un croquis
     est ouvert, et un second clic en sort. Dessinez
     dedans avec le Trait (**L**), le Rectangle (**R**), le Polygone
     (**P**) ou le Cercle (**C**) : chaque forme tracée rejoint le croquis
     au lieu de devenir un objet à part. Un trait qui part d'un point du
     croquis s'y raccroche (l'accroche le montre), et un trait presque
     horizontal ou vertical (à 3° près) le devient. **Échap** revient au
     choix, sans quitter le croquis ; un outil de courbes (Bézier,
     ellipse…) le ferme. Un croquis quitté vide disparaît ;
   - ou dessinez la pièce comme d'habitude (traits droits, rectangles,
     polygones, cercles), choisissez-la, puis **Plus › Tracé** › **Rendre
     paramétrique (croquis)**. Les traits horizontaux et verticaux le
     restent, les bouts qui se touchent ne font plus qu'un point. Un tracé
     courbe reste à part.
2. Le croquis s'ouvre (plus tard : double-clic dessus). Un clic choisit un
   point, un trait ou un cercle, **Maj + clic** en ajoute. Glisser un
   point ou un trait le déplace : le croquis se recalcule en gardant ses
   contraintes.
3. Posez les **contraintes** sur le choix, au clic droit ou avec **Maj** et
   une lettre (les lettres seules restent celles des outils de dessin) :
   **Maj + H** horizontal, **Maj + V** vertical, **Maj + P** parallèles,
   **Maj + L** perpendiculaires, **Maj + E** même longueur (ou même
   diamètre), **Maj + M** au milieu d'un trait (un point, ou le centre d'un
   cercle, et un trait), **Maj + F** fixer un point. **Suppr** retire les contraintes du choix. Une
   contrainte qui contredit les autres est refusée.
4. **D** pose une **cote** : un trait (longueur), deux points (distance)
   ou un cercle (diamètre). Tapez un nombre ou une expression des
   paramètres, comme `largeur` ou `2 * epaisseur + 0,1`. Un double-clic sur
   une cote la change.
5. Clic droit › **Paramètres…** : un paramètre par ligne, par exemple
   `epaisseur = 3`. Passez à `epaisseur = 5` : tous les croquis qui s'en
   servent se recalculent. Les paramètres sont enregistrés avec le projet.

**Couleurs** : ce qui peut encore bouger est **bleu** ; ce que les
contraintes tiennent entièrement prend la couleur du dessin. La barre du bas
dit combien de **degrés de liberté** restent. Fixez un point pour ancrer le
croquis sur le plateau. **Échap** ou **Entrée** quitte le croquis.

Le croquis se grave et se découpe comme les autres objets, sur son calque.
Le cadre de transformation le déplace, le tourne et le met à l'échelle (les
cotes suivent l'échelle).

## L'ordre de découpe

La case **Ordre de découpe sûr** (*Fichier › Paramètres › Configuration GRBL*) fait
graver avant de découper, et découpe l'intérieur d'une pièce avant son
contour. Sinon, une pièce déjà détachée
peut bouger ou tomber, et la suite du travail serait décalée. Laissez-la
cochée.

Par défaut, toute la plaque est gravée avant la première découpe : si la
gravure s'interrompt, aucune pièce n'est terminée. La case **Graver et
découper pièce par pièce** (même page, ou la fenêtre *Dupliquer en série*)
grave puis découpe chaque pièce avant de passer à la suivante, de bas en
haut : une interruption ne fait perdre que la pièce en cours. Une pièce est
un contour découpé, avec tout ce qu'il contient (trous, gravures, textes) ;
ce qui n'est dans aucune pièce passe à la fin. Ce choix est enregistré dans
le projet.

**Suivre la liste des objets.** La case **Graver dans l'ordre de la liste**,
sous la liste **Objets**, fait suivre cette liste de haut en bas : chaque
objet est terminé avant le suivant, quel que soit son calque. Changez l'ordre
avec les flèches sous la liste, puis générez à nouveau le G-Code. La
[Vue laser](#vue-laser) montre l'ordre des contours.

- Un groupe compte pour un seul objet : ce qu'il contient garde l'ordre
  habituel (gravure, puis découpe).
- Placez les découpes en bas de la liste. Si un déplacement fait passer une
  découpe avant une gravure, le logiciel demande de confirmer ; **Non** remet
  l'objet à sa place. Une pièce découpée avant ce qu'elle contient est aussi
  signalée au lancement : elle peut avoir bougé.
- Beaucoup d'objets gravés un par un prennent plus de temps que le calque
  entier balayé d'un coup.

Ce choix est enregistré dans le projet. Il remplace **pièce par pièce** :
cocher l'un décoche l'autre. Les arêtes communes ne sont alors pas fusionnées.

## Quelques cas d'usage

**Un porte-clés en bois avec un prénom**
Le contour et le trou de l'anneau sur le calque **Découpe**, le prénom sur
le calque **Gravure**. La gravure est faite d'abord, puis la pièce est
découpée.

**Un sous-verre avec un logo**
Un cercle sur **Découpe**. Le logo importé, dégroupé : ses aplats sur
**Gravure**, son contour fin sur **Marquage**, pour souligner le dessin
sans creuser.

**Une boîte à assembler**
Le générateur de boîte place les faces sur **Découpe** et les numéros
d'assemblage sur **Gravure**. Une fois la boîte maîtrisée, désactivez la
gravure des numéros.

**Une série de prénoms**
Préparez un exemplaire (contour en **Découpe**, prénom en **Gravure**),
puis **Dupliquer en série** avec la liste des prénoms : un objet par
prénom, rangés sur la plaque.

**Repérer sans découper**
Pour vérifier une position avant de découper une matière chère, passez
temporairement le contour sur **Marquage** : le laser trace un trait léger
au lieu de traverser.

## Référence des commandes

Toutes les commandes de l'éditeur, avec l'endroit où les trouver et leur raccourci. Une commande grisée dans la recherche **F3** dit pourquoi elle n'est pas possible à ce moment-là (rien de choisi, il faut deux objets…).

**Outils de la barre de gauche**

| Outil | Touche |
| --- | --- |
| Sélection | **V** |
| Nœuds | **N** |
| Trait | **L** |
| Courbe de Bézier | **B** |
| Rectangle | **R** |
| Polygone | **P** |
| Cercle | **C** |
| Ellipse | **E** |
| Mesure | **M** |
| Modifier | **K** |
| Ciseaux | **S** |
| + Texte | **T** |
| Croquis | |

| Commande | Où la trouver | Raccourci |
| --- | --- | --- |
| Recadrer l'image | barre d'édition (image choisie) |  |
| Pivoter l'image de 90° vers la gauche | barre d'édition (image choisie) |  |
| Pivoter l'image de 90° vers la droite | barre d'édition (image choisie) |  |
| Miroir horizontal | barre d'édition (image choisie) |  |
| Miroir vertical | barre d'édition (image choisie) |  |
| Réinitialiser les réglages de l'image | barre d'édition (image choisie) |  |
| Algorithme de tramage | barre d'édition (image choisie) |  |
| Supprimer | barre d'édition | **Suppr** |
| Générateurs | barre d'édition |  |
| Annuler | barre d'édition | **Ctrl+Z** |
| Refaire | barre d'édition | **Ctrl+Y** |
| Modifier la sélection | barre d'édition |  |
| Pivoter 90° | barre d'édition | **Maj+R** |
| Dupliquer | barre d'édition | **Ctrl+D** |
| Convertir en tracé | barre d'édition | **Ctrl+Maj+C** |
| Union | barre d'édition › Combiner | **Alt++** |
| Différence | barre d'édition › Combiner | **Alt+-** |
| Intersection | barre d'édition › Combiner | **Alt+\*** |
| Exclusion | barre d'édition › Combiner | **Alt+^** |
| Diviser | barre d'édition › Combiner | **Alt+/** |
| Dupliquer en série… | barre d'édition › Disposer |  |
| Réseau circulaire… | barre d'édition › Disposer |  |
| Imbrication auto | barre d'édition › Disposer |  |
| Gabarit de placement… | barre d'édition › Disposer |  |
| Union | barre d'édition › Maj + clic (groupe modifiable) |  |
| Différence | barre d'édition › Maj + clic (groupe modifiable) |  |
| Intersection | barre d'édition › Maj + clic (groupe modifiable) |  |
| Exclusion | barre d'édition › Maj + clic (groupe modifiable) |  |
| Découper autour… | barre d'édition › Plus |  |
| Couper avec le trait | barre d'édition › Plus |  |
| Aplatir en tracé | barre d'édition › Plus |  |
| Fermer la forme | barre d'édition › Plus |  |
| Verrouiller | barre d'édition › Plus |  |
| Ligne de construction (jamais gravée) | barre d'édition › Plus | **X** |
| Resynchroniser le texte avec son objet | barre d'édition › Plus |  |
| Percer avec l'objet du dessus | barre d'édition › Plus › Combiner |  |
| Souder les parties qui se recouvrent | barre d'édition › Plus › Tracé |  |
| Ponts de pochoir… | barre d'édition › Plus › Tracé |  |
| Cercles concentriques… | barre d'édition › Plus › Tracé |  |
| Ajouter des encoches… | barre d'édition › Plus › Tracé |  |
| Rendre paramétrique (croquis) | barre d'édition › Plus › Tracé |  |
| Simplifier | barre d'édition › Plus › Tracé | **Ctrl+L** |
| Lisser | barre d'édition › Plus › Tracé |  |
| Inverser le sens | barre d'édition › Plus › Tracé |  |
| Fermer les trous… | barre d'édition › Plus › Tracé |  |
| Contour du trait… | barre d'édition › Plus › Tracé |  |
| Agrandir le contour | barre d'édition › Plus › Tracé | **Ctrl+)** |
| Rétrécir le contour | barre d'édition › Plus › Tracé | **Ctrl+(** |
| Redimensionner… | barre d'édition › Plus › Transformer |  |
| Transformer… | barre d'édition › Plus › Transformer | **Ctrl+Maj+M** |
| Mettre à l'échelle d'après la mesure… | barre d'édition › Plus › Transformer |  |
| Miroir gauche-droite | barre d'édition › Plus › Transformer | **Maj+H** |
| Miroir haut-bas | barre d'édition › Plus › Transformer | **Maj+V** |
| Exploser en segments | barre d'édition › Tracés et textes |  |
| Décaler le contour… | barre d'édition › Tracés et textes |  |
| Éditer les nœuds | barre d'édition › Tracés et textes | **N** |
| Courber le texte sur le tracé | barre d'édition › Tracés et textes |  |
| Texte de médaille (haut + bas)… | barre d'édition › Tracés et textes |  |
| Zoom arrière | en haut du dessin | **Ctrl+-** |
| Zoom avant | en haut du dessin | **Ctrl++** |
| Cadrer toutes les pièces | en haut du dessin | **4** |
| Aligner à gauche | Alignement / distribution | **Ctrl+Alt+←** |
| Centrer horizontalement | Alignement / distribution |  |
| Aligner à droite | Alignement / distribution | **Ctrl+Alt+→** |
| Aligner en haut | Alignement / distribution | **Ctrl+Alt+↑** |
| Centrer verticalement | Alignement / distribution |  |
| Aligner en bas | Alignement / distribution | **Ctrl+Alt+↓** |
| Répartir horizontalement | Alignement / distribution |  |
| Répartir verticalement | Alignement / distribution |  |
| Aligner sur l'ensemble de la sélection | Alignement / distribution |  |
| Aligner sur le premier objet choisi | Alignement / distribution |  |
| Aligner sur la feuille ou le plateau | Alignement / distribution |  |
| Répartir horizontalement avec un écart… | Alignement / distribution |  |
| Répartir verticalement avec un écart… | Alignement / distribution |  |
| Nœud dur | barre des nœuds |  |
| Nœud doux | barre des nœuds |  |
| Nœud symétrique | barre des nœuds |  |
| Lissage automatique | barre des nœuds |  |
| Segments en droites | barre des nœuds |  |
| Segments en courbes | barre des nœuds |  |
| Point de départ | barre des nœuds |  |
| Grouper | clic droit | **Ctrl+G** |
| Dégrouper | clic droit | **Ctrl+Maj+G** |
| Tout déverrouiller | clic droit |  |
| Modifier le croquis | clic droit |  |
| Voir tout le plateau | clic droit | **Ctrl+0** |
| Tout supprimer | clic droit |  |
| + Croquis | clic droit › Ajouter une forme |  |
| Au milieu | clic droit › Fusionner les deux nœuds (en édition des nœuds) |  |
| Sur le premier choisi | clic droit › Fusionner les deux nœuds (en édition des nœuds) |  |
| Sur le dernier choisi | clic droit › Fusionner les deux nœuds (en édition des nœuds) |  |
| Tout dessus | clic droit › Ordre | **Origine** |
| Monter d'un cran | clic droit › Ordre | **Page préc.** |
| Descendre d'un cran | clic droit › Ordre | **Page suiv.** |
| Tout dessous | clic droit › Ordre | **Fin** |
| Même calque | clic droit › Sélectionner |  |
| Même type | clic droit › Sélectionner |  |
| Même taille | clic droit › Sélectionner |  |
| Inverser la sélection | clic droit › Sélectionner | **Ctrl+I** |
| Tracés ouverts | clic droit › Sélectionner |  |
| Quitter l'édition de nœuds | clic droit (en édition des nœuds) |  |
| Supprimer le segment (ouvre le tracé) | clic droit (en édition des nœuds) | **Suppr** |
| Dissoudre le segment (retire ses deux nœuds) | clic droit (en édition des nœuds) | **Ctrl+X** |
| Diviser le segment… (molette : nombre de nœuds, Entrée : valider) | clic droit (en édition des nœuds) | **Ctrl+R** |
| Supprimer le nœud (ouvre le tracé) | clic droit (en édition des nœuds) | **X** |
| Dissoudre le nœud (garde la forme) | clic droit (en édition des nœuds) | **Ctrl+X** |
| Relier les deux extrémités | clic droit (en édition des nœuds) | **F** |
| Détacher en un nouvel objet | clic droit (en édition des nœuds) | **P** |
| Horizontal | clic droit (dans un croquis) | **Maj+H** |
| Vertical | clic droit (dans un croquis) | **Maj+V** |
| Parallèles | clic droit (dans un croquis) | **Maj+P** |
| Perpendiculaires | clic droit (dans un croquis) | **Maj+L** |
| Même longueur (ou même diamètre) | clic droit (dans un croquis) | **Maj+E** |
| Au milieu du trait | clic droit (dans un croquis) | **Maj+M** |
| Fixer le point | clic droit (dans un croquis) | **Maj+F** |
| Coter… | clic droit (dans un croquis) | **D** |
| Retirer les contraintes du choix | clic droit (dans un croquis) | **Suppr** |
| Paramètres… | clic droit (dans un croquis) |  |
| Quitter le croquis | clic droit (dans un croquis) |  |
| Copier | clavier | **Ctrl+C** |
| Couper (vers le presse-papiers) | clavier | **Ctrl+X** |
| Coller | clavier | **Ctrl+V** |
| Coller sur place | clavier | **Ctrl+Maj+V** |
| Choisir l'objet suivant | clavier |  |
| Choisir l'objet précédent | clavier |  |
| Centrer en largeur et en hauteur | clavier | **Ctrl+Alt+C** |
| Pivoter de 15° vers la gauche | clavier | **[** |
| Pivoter de 15° vers la droite | clavier | **]** |
