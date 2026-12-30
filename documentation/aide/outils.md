# Les outils

Laser Studio Pro réunit des outils pour laisser libre cours à votre
créativité : vous choisissez quelques réglages, l'outil dessine la pièce et
l'envoie dans l'éditeur vectoriel, la découpe et la gravure déjà rangées
sur leurs calques. Vous pouvez ensuite la retoucher comme n'importe quel
dessin.

La plupart des outils se trouvent dans le menu **Outils**. Les outils de
mise en page s'ouvrent depuis l'éditeur vectoriel.

## Créer une pièce

La bibliothèque de modèles et les générateurs ont chacun leur page :

- [Bibliothèque de modèles](outil-bibliotheque.md) : modèles prêts à graver ;
- [Boîte](outil-boite.md) : boîte à encoches sur mesure ;
- [Puzzle](outil-puzzle.md) : à découper, sur une photo ;
- [Boule de Noël](outil-boule-de-noel.md) : boule avec prénom et motifs ;
- [Porte-clés](outil-porte-cles.md) : prénom ou image, en série ;
- [Dessous de verre](outil-dessous-de-verre.md) : rond ou carré, texte ou
  image ;
- [Guirlande / Prénom](outil-guirlande.md) : lettres à suspendre ou à poser ;
- [Stencil Studio](outil-stencil.md) : une photo ou un dessin devient une
  plaque à découper ;
- [Code QR](outil-code-qr.md) : lien, texte ou Wi-Fi à graver.

### La fenêtre des générateurs

Ils partagent une fenêtre. À gauche, la liste des outils en deux groupes :
**Modèles** (la bibliothèque) et **Créer** (les générateurs), chacun avec une
ligne qui le décrit. Quand la fenêtre est étroite (moins de 1400 pixels de
large, sur un écran de portable par exemple), la liste ne garde que les
icônes, pour laisser la place aux réglages : survolez une icône pour lire le
nom de l'outil.

La petite flèche **«** en haut de la liste, ou **Ctrl+B**, la replie pour donner
toute la largeur à l'outil ; la flèche **»** (ou Ctrl+B) la rouvre. Ce choix est
gardé pour les prochaines ouvertures. Liste repliée, **Ctrl+Page suivante** et
**Ctrl+Page précédente** passent d'un outil à l'autre.

En haut, le nom et la description de l'outil affiché ; à droite, le bouton
**?** (ou F1) ouvre sa page d'aide dans le navigateur, et le bouton de plein écran (ou F11)
agrandit la fenêtre. Au milieu, les réglages et l'aperçu de l'outil. En bas,
les mêmes boutons pour tous les outils :

- **Réinitialiser**, à gauche, remet les réglages de l'outil affiché à leurs
  valeurs de départ (son infobulle dit ce qui reste) ; il est grisé pour la
  bibliothèque, qui n'a pas de réglages ;
- au milieu, l'état de l'aperçu (« Aperçu à jour », « Calcul de
  l'aperçu… ») ou, en rouge, ce qui empêche de fabriquer la pièce : **Importer**
  reste alors grisé jusqu'à la correction ;
- **Annuler** et **Importer**, à droite. **Importer** ajoute la pièce (ou le
  modèle) affiché ; il dit parfois ce qu'il fera (« Poser 10 porte-clés »).

Le menu **Outils** ouvre la fenêtre sur l'outil choisi ; le bouton
**Générateurs**, en tête de la barre d'édition de l'éditeur vectoriel, sur le
dernier utilisé. Au clavier, les flèches changent d'outil dans la liste,
**Ctrl+Page suivante** et **Ctrl+Page précédente** passent à l'outil suivant
ou précédent d'où que vous soyez, et Tab va de la liste aux réglages, puis
aux boutons du bas.

Rien de ce que vous réglez ne se perd : les réglages de chaque outil sont
gardés même si vous fermez la fenêtre par **Annuler**, Échap ou la croix, et
d'un lancement de Laser Studio Pro à l'autre. La fenêtre rouvre sur le dernier
outil affiché, à la taille et à la place où vous l'avez laissée (sur un écran
branché si le sien ne l'est plus). Le calque de découpe et le calque
de gravure choisis dans un outil sont repris par les autres ; à défaut, chaque
outil propose le premier calque du bon mode.

## Mettre en page

Ces outils agissent sur les objets de l'éditeur vectoriel : barre d'édition
en haut du canevas (et son menu **Plus**), ou recherche **F3**.

### Dupliquer en série

Reproduit la sélection en plusieurs exemplaires, rangés en grille ou imbriqués automatiquement, chacun
avec son propre texte (liste de prénoms, fichier CSV, numéro) : voir [Graver une série](serie-et-csv.md).

### Imbrication automatique

**Imbrication auto** (menu **Disposer** de la barre d'édition, en haut du canevas de l'éditeur vectoriel)
place les pièces au plus serré sur la plaque, pour économiser la matière. Il tient compte de la forme
réelle des pièces : une petite pièce peut se loger dans le creux d'une grande. Les contours qui sont à
l'intérieur d'une pièce (trous, détails gravés) restent avec elle et tournent avec elle. Les pièces sont
placées de la plus grande à la plus petite, en bas à gauche d'abord ; **Ctrl+Z** annule l'opération.

Les réglages de la fenêtre :

- **Pièces à placer** : **La sélection** ou **Tous les objets** (des calques actifs) ;
- **Largeur de la feuille**, **Hauteur de la feuille** et son **Coin bas-gauche** (X, Y) : la plaque à
  remplir, qui peut n'être qu'une partie du plateau ;
- **Écart entre les pièces** (2 mm au départ) et **Marge au bord de la feuille** (3 mm) ;
- **Rotations autorisées** : aucune, 0° et 90°, les quarts de tour, ou tous les 45° (plus de chances de
  caser les pièces, mais plus long) ;
- **Précision de la grille** : rapide (2 mm), normale (1 mm) ou précise (0,5 mm, plus lent) ; plus fine,
  elle serre davantage les pièces ;
- **Ranger les petites pièces dans les vides des lettres (O, D, A…)** : le creux d'une pièce découpée
  reçoit les pièces plus petites qui y tiennent, avant la feuille. Seuls les contours de découpe
  comptent ; **Vide minimal** laisse libre un creux trop étroit (le trou d'accroche d'un porte-clés) ;
- **Pièces jointives : les ranger bord à bord (arêtes communes)** : après le rangement, chaque pièce est
  poussée contre ses voisines ; deux pièces à bords droits partagent alors une arête, coupée une seule
  fois si **Couper une seule fois les arêtes communes** est coché (*Fichier › Paramètres › Configuration
  GRBL*). **Écart des pièces jointives** : 0 mm sans compensation du kerf, sinon la largeur du kerf,
  pour que chaque pièce garde ses cotes.

### Gabarit de placement

Découpe une plaque percée d'une poche par objet, pour graver des objets déjà fabriqués toujours au même
endroit : voir [Gabarit de placement](gabarit.md).

### Texte le long d'un objet

Choisissez un texte et une forme, puis **Tracés et textes › Courber le texte sur le tracé** (ou F3) : le
texte suit le contour de la forme. Texte sur un cercle et texte de médaille : voir
[Texte sur un contour](texte-sur-un-contour.md).

## Préparer les images

### Vectorisation d'image

L'onglet **Vectorisation d'image** transforme une image (logo, dessin au
trait) en dessin vectoriel, en noir et blanc ou en couleur, puis l'envoie
dans l'éditeur. Voir [Images vectorielles](images-vectorielles.md) et
[La vectorisation d'image](../reference/vectorisation.md).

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
rétroéclairé, et une grille de test aide à régler l'engraissement du point. Voir
[Séparation couleur / verre](outil-separation.md).

## Régler la machine

### Laser de mise au point

**Outils › Allumer le laser pour la mise au point** allume le laser à faible puissance (3 % par défaut), là où
est la tête, pour régler sa hauteur jusqu'à obtenir le point le plus fin. Un second clic l'éteint. Il s'éteint
aussi tout seul après 30 secondes, avant tout déplacement demandé dans l'application, et quand vous vous
déconnectez ou fermez l'application.

La puissance se règle dans **Fichier › Paramètres… › Configuration GRBL**, **Puissance de la mise au point**, et
ne peut pas dépasser 5 %.

!!! danger "Un laser reste dangereux à quelques %"
    Il peut blesser les yeux de façon irréversible, directement ou par reflet, et un point immobile peut brûler
    ou enflammer la matière. Portez des lunettes adaptées à votre laser, restez près de la machine et choisissez
    la puissance la plus basse qui suffit. Si l'ordinateur se bloque ou si le câble se débranche, l'application ne
    peut plus éteindre le laser : coupez l'alimentation du graveur.

### Matrice de test

**Outils › Matrice de test** grave une grille de cases, chacune avec une
puissance et une vitesse différentes. Sur une chute de votre matériau,
elle montre d'un coup d'œil le bon réglage, que vous reportez ensuite dans
votre profil matériau. Le test peut aussi se faire à partir d'une image : un fichier choisi, ou
l'image sélectionnée sur le canevas (ou la seule du canevas), avec ses réglages.

**Autres tests en ligne (MGL)…** ouvre dans le navigateur le
[multi-générateur de Kpc29Laser](https://kpc29laser.fr/MGL/MGL.html), un site indépendant : coupe, kerf,
profondeur, grille de placement. Choisissez **LaserGRBL**, téléchargez le fichier `.nc`, puis ouvrez-le par
**Fichier › Importer un G-Code existant**. Ses puissances vont de 0 à 1000 : elles ne sont justes que si le
S-Max de votre machine (`$30`) est 1000. Regardez l'aperçu avant de lancer.

**Autres tests en ligne (MGL) – version bêta…** ouvre la [prochaine version du même site](https://kpc29laser.fr/beta/mgl/index.html), encore en
essai : des erreurs sont possibles. Choisissez-y **Laser Studio Pro** comme logiciel ; le fichier `.nc` s'ouvre de
la même façon, avec la même précaution pour le S-Max.

### Caméra

Une webcam au-dessus du plateau affiche la plaque sous le dessin de l'éditeur vectoriel, pour placer le
travail exactement sur la pièce : voir [La caméra](camera.md).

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

Une macro envoie quelques lignes de G-code d'un clic, depuis le cadre **Jobs** du panneau du
graveur : voir [Les macros](macros.md).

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

Chaque gravure a son onglet de suivi, et le panneau **Graveur** se libère aussitôt pour lancer la
suivante sur une autre graveuse : voir [Plusieurs graveuses en parallèle](graveuses-en-parallele.md).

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
