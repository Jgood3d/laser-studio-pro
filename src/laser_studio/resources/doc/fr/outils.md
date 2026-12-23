# Les outils

[‹ Retour au sommaire](index.md)

Laser Studio Pro réunit des outils pour laisser libre cours à votre
créativité : vous choisissez quelques réglages, l'outil dessine la pièce et
l'envoie dans l'éditeur vectoriel, la découpe et la gravure déjà rangées
sur leurs calques. Vous pouvez ensuite la retoucher comme n'importe quel
dessin.

La plupart des outils se trouvent dans le menu **Outils**. Les outils de
mise en page s'ouvrent depuis l'éditeur vectoriel.

## Créer une pièce

### Bibliothèque de modèles

**Outils › Bibliothèque…**
(ou le bouton du canevas vide) : la première page de la fenêtre
des générateurs. Des modèles prêts à graver, rangés par catégorie : médailles,
porte-clefs, totems, boules de Noël… Un double-clic ouvre la fiche du
modèle : choisissez ses options (forme, motif…), modifiez ses textes
(contenu, police, taille) et, quand le modèle réserve une zone pour une
image (l'horloge, par exemple), cliquez sur **Choisir une image…**, puis cadrez-la :
faites-la glisser, zoomez à la molette ou au curseur, double-clic pour
recentrer. Seule la partie visible dans la zone est gravée, à l'intérieur de
sa forme ; une fois importée, c'est une image gravée comme les autres (tramage,
luminosité et contraste se règlent dans l'éditeur). L'aperçu suit vos choix.
La fiche passe en **plein écran** (bouton ou F11 ; Échap pour en sortir), et ses
réglages défilent quand ils ne tiennent pas dans la fenêtre.
**Importer** le place dans l'éditeur.

La bibliothèque et les quatre générateurs (boîte, puzzle, boule de Noël,
porte-clés) partagent une fenêtre : leur liste à gauche, les réglages au
milieu et l'aperçu à droite. Le menu **Outils** l'ouvre sur le générateur choisi ;
le bouton **Générateurs** en tête de la barre d'édition de l'éditeur vectoriel,
sur le dernier utilisé. **Importer** ajoute la pièce (ou le modèle) affiché.

### Générateur de boîte

**Outils › Générateur de boîte…** Une boîte à encoches, dont les faces
s'emboîtent comme des doigts. Donnez les dimensions et l'épaisseur du
matériau, puis choisissez :

- le **couvercle** : aucun, à doigts, posé avec rebord, coulissant,
  charnière vivante (bois rendu souple par des fentes) ou charnière à axe ;
- des **cloisons** pour faire des compartiments ;
- des pieds, des aimants de fermeture, une encoche pour le doigt, un motif
  gravé sur le dessus, un numéro gravé sur chaque face pour l'assemblage.

Le **kerf** est la largeur de matière brûlée par le laser (souvent 0,1 à
0,2 mm) : l'outil en tient compte pour que les pièces s'emboîtent sans jeu.
Mesurez-le sur un essai. L'aperçu en 3D montre la boîte montée, ou ses
pièces écartées pour vérifier l'assemblage.

### Générateur de puzzle

**Outils › Générateur de puzzle…** Les réglages sont rangés en sections,
qu'un clic sur leur titre replie ou déplie (l'état est retenu) :

- **Taille du puzzle** : largeur et hauteur. Si une image est sur le
  canevas (sélectionnée, ou la seule), le puzzle prend sa taille et sa place
  à l'ouverture ; **Caler sur l'image** les reprend après un changement, et
  « Calé sur l'image » le confirme. Gravez l'image, puis découpez le puzzle
  par-dessus.
  **Choisir une image…** prend une photo sur le disque, sans passer par le
  canevas : elle s'affiche sous la découpe, le puzzle se cale dessus (à la
  taille que lui donnerait l'import d'image) et son nom s'affiche à côté du
  bouton. Pour ce puzzle, elle remplace l'image du canevas ; la corbeille la
  retire (retour à l'image du canevas, s'il y en a une). « Importer » pose
  alors l'image et la découpe ensemble sur le canevas, calées l'une sur
  l'autre ; un seul Ctrl+Z retire les deux. La photo est retenue pour la
  prochaine ouverture ; si le fichier a disparu, la fenêtre l'indique
  discrètement et s'ouvre sans image.
- **Pièces** : **Par nombre** (24, 48, 100, 300 ou « Autre… »), la grille la
  plus proche de pièces carrées est calculée et affichée (« Grille 13 × 7 =
  91 pièces de 9,2 × 9,3 mm » : le nombre réel peut différer un peu du
  nombre demandé) ; ou **Colonnes × lignes**, au choix. À la première
  ouverture, le puzzle compte environ 24 pièces.
- **Forme des pièces** : style **Classique** (pièces à ergots) ou
  **Ondulé** (grille sans ergot). La taille des ergots, la largeur de leur
  tête et celle du col se règlent au curseur, en % du plus petit côté d'une
  pièce : la forme reste la même quand la grille change. **Irrégularité**
  décale les ergots le long des côtés et fait varier leur taille (0 % : tous
  pareils et centrés). **Tirage** est le numéro du puzzle : mêmes réglages et
  même tirage donnent le même puzzle, pour refaire une pièce perdue ;
  **Autre tirage** en propose un autre.
- **Découpe et position** (repliée au départ) : calque de découpe, largeur
  du trait du laser (le contour extérieur est agrandi de la moitié du trait,
  pour que le puzzle fini ait la taille demandée) et position X / Y.

**Réinitialiser** remet le nombre de pièces, la forme, l'irrégularité et le
trait par défaut ; la taille, la position, le tirage et le calque restent.

L'aperçu montre le puzzle entier, tel qu'il sera découpé : le contour en
rouge, les coupes entre pièces en bleu. Sous l'aperçu, le nombre de pièces,
la taille d'une pièce et celle du puzzle. Zoomez avec les boutons − et +, la
molette ou Ctrl++ / Ctrl+-, déplacez la vue en la faisant glisser ;
« Cadrer » ou un double-clic revient au puzzle entier. Avec une image (sur le
canevas, ou choisie dans la fenêtre), **Image dessous** la montre sous la découpe : vous voyez où passent
les coupes sur la photo. **Numéros** numérote les pièces, de gauche à droite
et de haut en bas ; les numéros ne sont que dans l'aperçu, ils ne sont pas
gravés. Un réglage
impossible (des pièces de moins de 3 mm, par exemple) encadre le champ en
cause en rouge, l'aperçu dit quoi corriger et « Importer » reste grisé
jusqu'à la correction. « Importer » pose exactement le puzzle de
l'aperçu.

### Guirlande / Prénom

**Outils › Guirlande / Prénom…** Deux usages, un seul réglage de texte.

- **Guirlande** : tapez le texte, une ligne par rangée (« Joyeux » puis
  « Noël »). Chaque lettre devient une pièce avec 1 ou 2 trous, au choix :
  une *oreille* au-dessus de la lettre, pour la suspendre à une ficelle, ou
  un *trou percé dans la lettre*, pour relier les lettres entre elles. La
  ficelle apparaît en pointillé dans l'aperçu, sans être découpée. Si une
  lettre est trop fine pour un trou, un avertissement le dit.
- **Prénom à poser** : un mot d'une seule pièce (ou une pièce par lettre)
  sur une embase. Avec les *pieds en croix*, l'embase porte des encoches de
  la largeur du contreplaqué (épaisseur + jeu) et chaque pied, découpé dans
  le même contreplaqué, s'y emboîte ; avec *deux pieds* par pièce, le prénom
  tient dans les deux sens. Le *socle plat à fente* reçoit des tenons.

**Dessin dans les lettres** : étoiles, points, cœurs, flocons, votre
fichier SVG ou une image (tracée comme pour les porte-clés), un par lettre
ou en semis, gravé ou découpé (ajouré). Un dessin qui ne tient pas
entièrement dans une lettre est laissé de côté. Les points et accents
(i, ë) sont reliés à leur lettre pour ne pas tomber.

Socle **Encoche sous chaque lettre** : pas de barre, chaque lettre est une pièce avec une encoche (deux pour une lettre à deux jambes) à son bas, où s'emboîte un pied en croix. Les pieds sont rangés sous le texte.

Socle plat à fente : décochez **Barre sous les lettres** pour que le tenon parte directement du bas de chaque lettre (lettres séparées, un tenon à l'endroit où la lettre a de la matière), et non d'une barre.

L'aperçu a un onglet **Plan** (l'image raster apparaît en filigrane sur les lettres) et un onglet **3D**. La fenêtre des générateurs se met en **plein écran** avec le bouton ou F11.

Avec une image ou un SVG, la disposition **Recouvre la lettre** remplit la
lettre (ou toute la ligne) : réglez l'agrandissement (10 à 1000 %) et le
décalage, ce qui dépasse du bord de la lettre est coupé. Elle est gravée :
en **vectoriel** (contours), ou en **raster** (niveaux de gris) : l'image est
alors posée sur le canevas, liée à sa pièce, où le **tramage** se règle
(préréglage d'image, algorithme) comme pour toute image, et la découpe est posée pile
dessus.

### Boule de Noël

**Outils › Boule de Noël…** Une boule ajourée à suspendre au sapin, avec un
prénom et un motif : flocons, étoiles, sapins, Père Noël, bonhomme de
neige, cadeaux, houx, cloche, bougie… L'aperçu montre les contours
réellement découpés. Une barre relie le prénom à l'anneau pour qu'il ne
tombe pas à la découpe.

### Générateur de porte-clés

**Outils › Générateur de porte-clés…** Un prénom découpé sur une base qui
suit la forme des lettres, avec un anneau à gauche, à droite ou en haut.
Réglez la hauteur du texte, l'espacement des lettres et la bordure. Case
cochée, tout ce que la bordure ne relie pas (point du i, accent, lettre ou
mot trop écarté pour une petite bordure ou de grands espaces) est rattaché
à la pièce par un pont, au plus court : rien ne tombe à la découpe. Avec
une image, la même case relie les morceaux détachés. L'anneau est
rapproché jusqu'à mordre la pièce elle-même (de la valeur de
**Chevauchement**), même quand une lettre penchée ou un îlot écarte le
bord du cadre : il ne flotte jamais à côté.

En haut de la fenêtre, le tableau liste les porte-clés à fabriquer : une
ligne par prénom (ou par image, avec la source **Image**), et dans la
colonne **Exemplaires**, combien en faire. **Ajouter** crée une ligne
(double-cliquez ou tapez pour écrire le prénom ; avec une image, choisissez
un ou plusieurs fichiers), **Retirer** enlève les lignes choisies.
**Coller une liste** ajoute les prénoms copiés ailleurs (tableur, texte),
un par ligne, et **Importer un CSV…** ceux d'une colonne d'un fichier
CSV. Les réglages en dessous (police, hauteur, bordure, mode, anneau…)
valent pour toutes les lignes. Prénoms et images restent dans deux listes
séparées : changer de source ne perd rien.

Avec un seul porte-clés, l'aperçu le montre seul. Dès qu'il y en a
plusieurs, il montre la planche entière, exemplaires compris, rangée
comme elle sera posée sur la feuille de l'imbrication (la taille du
plateau par défaut ; une pièce peut y être tournée d'un quart de tour
pour gagner de la place, jamais posée à l'envers). Sous l'aperçu : le nombre de porte-clés et la feuille ; le bouton
dit ce qu'il fera, par exemple **Poser 10 porte-clés**. Une pièce sans
place sur la feuille est signalée sur l'aperçu. **Écart**, dans la section
**Planche**, règle l'espace entre deux pièces. La vue **3D** montre la
plaque de la ligne choisie.

Les réglages sont rangés en sections : **Texte** (ou **Image** et
**Gravure** pour une image), **Plaque**, **Anneau**, **Planche** et
**Calques**. Un clic sur le titre d'une section la replie ou la déplie ;
la fenêtre s'en souvient à la prochaine ouverture. Planche et Calques sont
repliées au départ. Les réglages qu'on ajuste à l'œil (hauteur, espacement,
bordure, luminosité, contraste, seuil, lissage) ont un curseur à côté de
leur champ, et les deux diamètres de l'anneau sont sur la même ligne. Le
mode (gravé, 2 couches, lettres à coller) et la position de l'anneau se
choisissent d'un clic sur des boutons côte à côte ; l'infobulle de chaque
mode l'explique. **G** et **I**, à côté de la police : gras et italique.

Une valeur qui empêche de fabriquer la pièce (trou plus grand que
l'anneau, image illisible…) est encadrée en rouge, et sa section se
déplie si elle était repliée. L'aperçu garde la dernière pièce valide,
estompée, sous le message qui explique le problème ; l'encadré disparaît
dès que la valeur redevient bonne.

Au-dessus de l'aperçu, des pastilles de couleur disent ce que montre
chaque tracé (découpe en rouge, gravure ou contour en bleu, lettres
découpées en vert, selon le mode). Les loupes, la molette ou Ctrl++ et
Ctrl+- zooment ; tirez l'aperçu pour vous déplacer, et **Cadrer** (ou un
double-clic) revient à la pièce entière. Sous l'aperçu : « Aperçu à jour »
et les dimensions de la pièce (ou de la planche).

L'aperçu se calcule à part : la fenêtre répond pendant le calcul, et
« Calcul de l'aperçu… » s'affiche sous l'aperçu s'il dure.
**Importer** (ou **Poser 10 porte-clés**) reprend la pièce ou la planche
de l'aperçu, sans la recalculer.

## Mettre en page

Ces outils agissent sur les objets de l'éditeur vectoriel : barre d'édition
en haut du canevas (et son menu **Plus**), ou recherche **F3**.

### Dupliquer en série

Reproduit la sélection en plusieurs exemplaires, rangés en grille ou
imbriqués automatiquement. Chaque exemplaire peut recevoir son propre
texte : saisissez une liste de prénoms, un par ligne, et vous obtenez un
porte-clés par prénom. Sans liste, un texte qui contient `{n}` est
numéroté : « N° {n} » donne « N° 1 », « N° 2 »… (`{n:03}` : 001, 002…).

La case **Graver et découper pièce par pièce** fait graver puis découper
chaque exemplaire avant de passer au suivant (voir *L'ordre de découpe*
dans « Graver et découper en vectoriel »).

### Imbrication automatique

**Imbrication auto** (menu **Disposer** de la barre d'édition, en haut du canevas de l'éditeur vectoriel) place les pièces au plus serré sur la
plaque, pour économiser la matière. Il tient compte de la forme réelle des
pièces : une petite pièce peut se loger dans le creux d'une grande. Réglez
la taille de la feuille, l'écart entre les pièces et les rotations
autorisées.

### Gabarit de placement

Découpe une plaque percée d'une poche par objet, à sa forme et à sa
taille, avec un peu de jeu. Posez-y vos porte-clés, stylos ou
décapsuleurs : ils seront toujours gravés au même endroit. Les poches sont
rangées comme les exemplaires de *Dupliquer en série*, pour que chaque
gravure tombe pile sur sa poche.

### Texte le long d'un objet

Choisissez un texte et une forme, puis **Plus › Courber le texte sur le tracé**
(ou F3)
fait suivre au texte le contour de la forme, par exemple un cercle.

## Préparer les images

### Vectorisation d'image

L'onglet **Vectorisation d'image** transforme une image (logo, dessin au
trait) en dessin vectoriel, en noir et blanc ou en couleur, puis l'envoie
dans l'éditeur. Voir [Images vectorielles](images-vectorielles.md).

### Comparaison des algorithmes de tramage

Dans la barre d'une image du canevas, ce bouton affiche une vignette de votre
image pour chaque algorithme de tramage, avec vos réglages actuels. Cliquez
sur la vignette qui vous plaît pour choisir cet algorithme.

### Séparation couleur / verre

L'onglet **Séparation couleur / verre** prépare une image en couleur sur
verre : la partie sombre est gravée sur le verre, la couleur est imprimée
sur un film transparent collé au dos. La partie à graver arrive sur le
canevas de *Préparer* comme une image, avec les réglages du verre (fond
noir, négatif, miroir), qui se modifient comme ceux de toute image. Une simulation montre le rendu
rétro-éclairé, et une grille de test aide à régler le gain de point.

## Régler la machine

### Matrice de test

**Outils › Matrice de test** grave une grille de cases, chacune avec une
puissance et une vitesse différentes. Sur une chute de votre matériau,
elle montre d'un coup d'œil le bon réglage, que vous reportez ensuite dans
votre profil matériau. Le test peut aussi se faire à partir d'une image : un fichier choisi, ou
l'image sélectionnée sur le canevas (ou la seule du canevas), avec ses réglages.

### Caméra

**Fichier › Paramètres › Caméra** : une caméra au-dessus du plateau affiche la plaque
dans l'éditeur vectoriel, pour placer le dessin exactement sur la pièce.
Deux assistants guident les réglages : la calibration de l'objectif (avec
un damier imprimé), puis l'alignement sur le plateau (avec des repères
gravés).

La caméra peut aussi être branchée à un **Laser Studio Compagnon** : ses
caméras apparaissent dans la liste (« Compagnon Atelier / Webcam ») et
s'utilisent comme une webcam du poste, assistants compris. Chaque image est
une photo prise par le Compagnon au moment de la demande.

**Outils › Vue caméra en direct…** ouvre l'image de la caméra choisie dans
**Fichier › Paramètres › Caméra**, dans une fenêtre à part : on peut la garder ouverte
pendant la gravure, la poser sur un second écran et l'agrandir. **Corriger
la déformation** applique la calibration de l'objectif (grisé tant qu'il
n'est pas calibré). En bas, la taille de l'image et le nombre d'images par
seconde (quelques-unes seulement avec une caméra du Compagnon). La caméra
n'est allumée que tant que la fenêtre est ouverte.

**L'alignement** utilise 4 repères (des AprilTags de 40 mm) aux coins du
plateau, imprimés sur une feuille ou gravés. Leur orientation n'a pas
d'importance. Le portique peut en cacher une partie : faites 2 à 3
captures en le déplaçant entre deux, l'assistant garde tous les repères
vus. Il indique la taille d'une case en pixels (6 px ou plus pour une
détection fiable). Indiquez aussi la **hauteur des repères** : 0 s'ils sont
imprimés sur une feuille à plat sur le plateau, l'épaisseur de la matière
s'ils sont gravés dessus. Les repères imprimés restent en place : on ne
refait pas l'alignement à chaque pièce.

**Fond caméra** : dans l'éditeur vectoriel, le menu **Affichage**, en haut
à droite du canevas : « Fond caméra » affiche l'image de la caméra sous la grille, et « Actualiser l'image
caméra » la recapture (après avoir posé ou déplacé la matière). Le
logiciel demande à chaque fois l'**épaisseur de la matière**, mesurée
depuis le plateau : le dessus d'une pièce épaisse est vu plus haut que les
repères et paraît décalé vers les bords de l'image, et cette correction
le remet à sa vraie place. Mettez 0 si la pièce est à plat sur le plateau.

Ces deux hauteurs se règlent aussi dans **Fichier › Paramètres › Caméra** : « Hauteur des
tags » (groupe Préparation, partagée avec l'assistant d'alignement) et
« Épaisseur de la matière » (mémorisée, utilisée par « Actualiser l'overlay »).

### Historique des gravures

**Fichier › Historique des gravures…** liste chaque job envoyé au graveur,
du plus récent au plus ancien : date, issue (terminée, arrêtée, erreur
GRBL), **durée réelle**, **durée estimée** et l'**écart** entre les deux,
distance gravée, nombre de lignes et machine. Le bas de la fenêtre donne le
total du temps de gravure.

**Exporter (CSV)…** ouvre l'historique dans un tableur, avec en plus la
vitesse et la puissance maximales, l'encombrement et les réglages de la
machine. L'historique reste sur l'ordinateur (fichier
`historique-gravures.jsonl` dans le dossier des données) ; **Vider
l'historique** l'efface.

### Les macros

Une macro envoie quelques lignes de G-code d'un clic : décaler la tête de
20 mm, revenir à l'origine machine, allumer un pointeur à faible
puissance… Ses boutons apparaissent sous les actions de job (cadrage, origine,
répéter), à côté du jog.

**Fichier › Paramètres…**, page *Macros*, ou le bouton à droite des actions de job,
ouvre l'éditeur (**Enregistrer** applique la liste, **Annuler les modifications**
revient à la liste enregistrée) :

- **Ajouter**, **Dupliquer**, **Supprimer**, **Monter**, **Descendre** :
  la liste des macros, dans l'ordre des boutons ;
- **Nom** (le texte du bouton) et **Infobulle** ;
- **Demander confirmation avant l'envoi** ;
- **Profils machine** : les machines où la macro apparaît. Aucune case
  cochée : toutes les machines ;
- **G-code** : une commande par ligne. Les commentaires après « ; » sont
  retirés.

Une macro part seulement si le graveur est connecté, et jamais pendant
l'envoi d'un job. Si elle **allume le laser** (M3 ou M4 avec une puissance
S supérieure à 0), elle est marquée d'un ⚠ et une confirmation est toujours
demandée, avec **Non** par défaut.

Les macros sont enregistrées dans le fichier `macros.yaml`, dans le dossier
des données de Laser Studio Pro. **Exporter…** et **Importer…** permettent
de les partager. Le fichier se lit et se modifie aussi à la main :

```yaml
macros:
  - name: Décaler +20 X +10 Y
    tooltip: Déplace la tête, laser éteint
    gcode: |
      G91
      G0 X20 Y10
      G90
  - name: Pointeur 1 %
    machines: [Atomstack A5]
    gcode: |
      M3 S10
```

> **Attention** : en G91 (déplacements relatifs), pensez à revenir en G90
> à la fin de la macro, sinon le job suivant partirait de travers.

## Laser Studio Compagnon

Le Compagnon est un petit ordinateur (un Raspberry Pi, par exemple) branché
au graveur en USB : il reçoit les gravures par le réseau et les fait
lui-même, même quand ce poste est éteint. Il s'installe à part (paquet
`laser-studio-compagnon`).

La page **Laser Studio Compagnon** de **Fichier › Paramètres** l'appaire à
Laser Studio, une fois pour toutes :

1. Les Compagnons trouvés sur le réseau local s'affichent ; cliquez sur le
   vôtre, ou saisissez son adresse (par exemple `192.168.1.20`, ou
   `atelier.local:8443`) puis **Vérifier le certificat**.
2. Sur le Compagnon, lancez `sudo laser-compagnon pair`. Il affiche un code
   à 6 chiffres et l'**empreinte** de son certificat : vérifiez qu'elle est
   la même que dans Laser Studio. Si elle diffère, n'appairez pas : un autre
   appareil répond peut-être à sa place.
3. Saisissez le code (valable 5 minutes), puis **Appairer**.

Le Compagnon rejoint la liste des Compagnons appairés ; **Oublier** le
retire. **Redémarrer…** et **Éteindre…** redémarrent ou éteignent
l'ordinateur du Compagnon choisi dans la liste, après confirmation : il faut
pour cela l'avoir appairé avec un code administrateur
(`sudo laser-compagnon pair --admin`), et aucune gravure ne doit être en
cours. Un Compagnon éteint se rallume sur place. Laser Studio vérifie son certificat à chaque connexion : s'il
change, la connexion est refusée. S'il change d'adresse sur le réseau, il
est retrouvé sans nouvel appairage.

### Graver avec le Compagnon

Une fois appairé, chaque graveuse branchée au Compagnon apparaît dans la
liste des ports du panneau **Graveur**, sous la forme « Compagnon Atelier /
Phecda ». Un Compagnon allumé après Laser Studio, ou une graveuse qu'on
vient de lui brancher, y apparaît en moins de 30 secondes, ou tout de suite
avec le bouton d'actualisation à côté de la liste. **Connecter** s'y relie comme à un graveur USB : position en
direct, déplacements, prise d'origine, déverrouillage, origine de travail,
cadrage, pause, reprise et arrêt d'urgence fonctionnent comme d'habitude.

**Envoyer au laser** envoie le G-code au Compagnon (avec la miniature de
l'aperçu 2D et la durée estimée), qui grave lui-même :
l'avancement s'affiche dans Laser Studio, mais vous pouvez fermer
l'application ou éteindre ce poste, la gravure continue. En vous
reconnectant à la graveuse pendant qu'elle grave (depuis ce poste ou un
autre), Laser Studio retrouve la gravure : son G-code s'affiche dans
l'aperçu 2D, avec ce qui est déjà gravé, puis l'avancement continue comme
si elle avait été lancée d'ici (pause, arrêt, fin de gravure).

### Plusieurs graveuses en parallèle

Sur une graveuse d'un Compagnon, **Envoyer au laser** ouvre un onglet de
suivi pour cette gravure, au nom de la graveuse : aperçu 2D de son G-code
avec la tête et les traits déjà gravés, progression, et ses boutons
**Pause** / **Reprendre**, **Arrêter** et **Arrêt d'urgence**. Le panneau
**Graveur** se libère aussitôt : préparez le job suivant, choisissez une
autre graveuse (du même Compagnon ou d'un autre) et lancez-le ; chaque
gravure a son onglet.

Une graveuse dont l'onglet est ouvert est grisée dans la liste des ports :
fermez son onglet (la croix) pour la choisir à nouveau. Fermer l'onglet
d'une gravure pas finie demande confirmation et ne l'arrête pas : elle
continue sur le Compagnon. L'**Arrêt d'urgence** de l'en-tête (F9)
arrête toutes les gravures en cours ; celui d'un onglet n'arrête que la
sienne. De même, **Pause** / **Reprendre** de l'en-tête vaut pour toutes,
celui d'un onglet pour la sienne seulement. Une graveuse occupée par son
onglet ne peut pas être reconnectée au panneau.

**Lancer la file** (onglet *File d'attente* du panneau du bas) envoie toute
la file dans **un seul** onglet de gravure, sur la graveuse du panneau (USB
ou Compagnon) : il montre le job en cours et sa place dans la file
(« Job 2/5 »), son état et sa progression. Chaque job qui se termine bien
lance le suivant ; le premier qui échoue (arrêt, alarme, coupure) arrête
la file, et l'onglet montre où. La graveuse reste occupée, grisée dans la
liste des ports, jusqu'à la fin de la file. Finie, la file se vide ;
arrêtée, elle reste dans l'onglet *File d'attente*.

Une gravure USB arrêtée avant la fin (arrêt, alarme, coupure) se reprend
depuis son onglet : **Reprendre depuis Graver** ferme l'onglet, rend le
graveur au panneau du bas avec son point d'arrêt, et ouvre **Graver**, où le
bloc *Lancement* mène à **Déverrouiller**, **Origine**, puis **Reprendre le
job** (F8). La reprise part alors dans un nouvel onglet de gravure : son
aperçu montre le job entier avec les lignes déjà gravées, et l'historique
des gravures note « reprise ligne N ». Une reprise ne se lance qu'une fois.
Le panneau du bas doit être libre (déconnectez d'abord un autre
graveur), et après une coupure il faut attendre que le port soit rouvert.

Une gravure d'un Compagnon **interrompue** (arrêt d'urgence, coupure, erreur
du graveur) se reprend de la même façon : **Reprendre depuis Graver** ferme
l'onglet, connecte le panneau du bas à cette machine et ouvre **Graver**.
Une gravure annulée ne se reprend pas. Plus généralement, connecter le
panneau à une machine d'un Compagnon dont la dernière gravure a été
interrompue la propose à la reprise : même bloc *Lancement*, même
confirmation, même F8. C'est le Compagnon qui reprend la gravure, et il
refuse :

- une reprise sans nouvelle prise d'origine si la position a été perdue :
  faites **Origine**, puis reprenez. Seule une machine dont les réglages
  lus disent qu'elle n'a pas de prise d'origine ($22=0) reprend sans elle,
  avec l'avertissement habituel ; dans le doute (réglages illisibles),
  l'origine est exigée ;
- une seconde reprise de la même gravure, même si deux postes cliquent en
  même temps.

Seule la dernière gravure de la machine est proposée : si une autre a suivi,
la pièce a sans doute changé ; les plus anciennes restent dans l'historique
de l'onglet **Compagnon**. Un Compagnon trop ancien pour faire ces
vérifications est signalé : Laser Studio exige alors lui-même l'origine, et
vous invite à mettre le paquet du Compagnon à jour.

Les gravures déjà en cours sur les Compagnons au démarrage de Laser Studio
(lancées avant de le fermer, ou depuis un autre poste) rouvrent chacune leur
onglet, avec leur G-code téléchargé depuis le Compagnon et ce qui est déjà
gravé. De même, connecter le panneau **Graveur** à une graveuse qui grave
ouvre l'onglet de sa gravure et libère le panneau.

Un graveur USB a lui aussi son onglet de suivi : le panneau **Graveur** lui
passe la liaison série déjà ouverte (sans la rouvrir, l'origine est gardée)
et se libère pour un autre graveur. Ce poste envoie lui-même les lignes :
l'onglet ne se ferme pas tant que la gravure n'est pas finie ou arrêtée, et
quitter Laser Studio l'arrête. En fermant l'onglet, le graveur revient dans
le panneau, toujours connecté ; après un arrêt, **Reprendre** du panneau
repart de là où la gravure s'est arrêtée.

### L'onglet Compagnon

L'onglet **Compagnon** du panneau du bas montre ce qui se trouve sur un
Compagnon (choisi en haut ; **Actualiser** relit sa liste) :

- les **fichiers** qu'il garde, avec leur aperçu (la miniature de l'aperçu
  2D, envoyée avec le fichier), leur date, leurs
  dimensions (lues dans le G-code), leur nombre de lignes et leur durée
  estimée. Choisissez un fichier et une machine, puis **Graver** : après
  confirmation (pièce en place, personne près du laser), le Compagnon le
  grave directement, sans repasser par la préparation. **Renommer…** (ou un
  double-clic sur le fichier) change son nom, **Supprimer** le retire du
  Compagnon ;
- **Envoyer le G-Code actuel** y dépose le G-code de la console **sans le
  graver** : il rejoint la liste, avec la durée estimée et une miniature de
  l'aperçu 2D, pour être gravé plus tard (depuis cet onglet, ou un autre
  poste). Laser Studio demande son nom, et prévient d'abord si le G-code
  date d'avant un changement de réglage ;
- l'**historique** de ses gravures : date, machine et issue (terminée,
  annulée, interrompue). Pour une gravure interrompue (arrêt d'urgence,
  coupure de courant), **Reprendre la gravure** repart là où elle s'était
  arrêtée ; si la position a été perdue, faites d'abord une prise
  d'origine (le Compagnon refuse sinon). Une gravure ne se reprend qu'une
  fois.

### Console, réglages GRBL et macros

La **console** du panneau **Graveur** et les **macros** passent aussi par le
Compagnon : chaque ligne est envoyée au graveur, et sa réponse s'affiche
dans la console. `$H` lance la prise d'origine comme le bouton. **Lire les
réglages** (`$$`) montre les réglages GRBL du graveur, et une ligne
`$110=3000` les modifie (ils sont relus aussitôt).

La console, les macros et l'écriture des réglages demandent un poste appairé
en **administrateur** (code donné par `sudo laser-compagnon pair --admin`) ;
sinon, la console l'indique. Les déplacements, le cadrage (rectangle ou au
plus près des pièces), la prise d'origine et les gravures restent permis à
tous les postes appairés. Pendant une gravure, la console est refusée :
l'arrêt passe par **Pause** ou **Arrêt d'urgence**.

Si le graveur est **en pause** à la connexion (état « Hold »), la console le
signale : cliquez sur **Reprendre** (bouton vert, F8). Ses réglages sont lus
ensuite (en pause, GRBL refuse de les donner).

---

*Stencil Studio, l'atelier de pochoirs et d'effets lumineux, fait l'objet
d'une documentation séparée.*
