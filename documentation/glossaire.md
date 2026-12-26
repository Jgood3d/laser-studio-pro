# Glossaire

Les mots de la gravure laser et de Laser Studio Pro, expliqués en une ou deux phrases, avec un lien
vers la page qui en parle plus longuement.

## A

**Air assist (soufflage)** : un petit compresseur souffle de l'air sur le point du laser. Il chasse la fumée et les flammes,
donne des découpes plus propres et salit moins la lentille. Il s'allume calque par calque (commande
`M8`). Voir [Calques et matériaux](aide/calques-et-materiaux.md).

**Alarme** : état de sécurité du graveur (message `ALARM:` suivi d'un numéro) : il refuse de bouger tant qu'on
ne l'a pas déverrouillé. Voir [Erreurs et alarmes GRBL](materiel/erreurs-grbl.md).

**Arc d'entrée et de sortie** : en découpe, le laser s'allume à côté du contour et le rejoint par un quart de cercle, pour que la
marque du perçage ne tombe pas sur le bord de la pièce. Voir [Le kerf](comprendre/kerf.md).

**Arrêt d'urgence** : le bouton rouge **ARRÊT D'URGENCE** (touche **F9**) éteint le laser et arrête la machine tout de
suite. Voir [Pendant la gravure](guide/pendant-la-gravure.md).

## C

**Cadrage** : la tête du laser fait le tour du travail, le laser à peine allumé, pour vérifier qu'il tombe bien
sur la pièce avant de graver. Voir [Origine, homing et cadrage](comprendre/origine-et-cadrage.md).

**Calque** : un groupe d'objets gravés avec les mêmes réglages : mode (gravure remplie, découpe, marquage),
vitesse, puissance, nombre de passes. Chaque objet du dessin appartient à un calque. Voir
[Calques et matériaux](aide/calques-et-materiaux.md).

**Carte de profondeur** : une image en niveaux de gris où chaque gris donne une profondeur. Elle sert à la gravure en relief.
Voir [La gravure en relief](reference/gravure-en-relief.md).

**Compagnon** : petit programme installé sur un Raspberry Pi (ou un PC) branché au graveur, qui permet de graver à
distance depuis Laser Studio Pro. Voir [Compagnon](compagnon.md).

## D

**Découpe** : mode de calque où le laser suit le contour des objets, lentement et fort, pour traverser la matière.
Voir [L'étape Configurer](reference/configurer.md).

**Déverrouiller** : commande (`$X`) qui sort le graveur d'une alarme. À faire seulement après avoir vérifié la machine.
Voir [Erreurs et alarmes GRBL](materiel/erreurs-grbl.md).

**Diode (laser à)** : le type de laser des graveurs grand public les plus courants : un petit module monté sur la tête.
Laser Studio Pro est fait pour eux. Voir [Graveurs compatibles](materiel/graveurs-compatibles.md).

**DPI** : *Dots per inch*, points par pouce (un pouce = 25,4 mm). Une autre façon de dire la résolution d'une
image : 254 DPI font 10 lignes par mm. Voir
[Comment graver une image](aide/graver-une-image.md#la-résolution).

**DXF** : format de fichier de dessin technique, venu des logiciels de CAO. Il s'importe comme un SVG. Voir
[Graver ou découper en vectoriel](aide/graver-decouper-vectoriel.md).

## E

**Engraissement du point** : sur du verre peint, chaque point brûlé déborde un peu ; les tons moyens sortent plus clairs que
prévu. La séparation couleur / verre sait le compenser. Voir
[La séparation couleur / verre](reference/separation-couleur-verre.md).

## F

**Fin de course** : petit contacteur placé au bout d'un axe. Il prévient le graveur que la tête est arrivée au bord ;
il est nécessaire au homing. Voir [Origine, homing et cadrage](comprendre/origine-et-cadrage.md).

**Focale (mise au point)** : la bonne distance entre le laser et la matière, celle où le point de lumière est le plus petit et le
plus fort. Voir [Focale et taille du point](comprendre/focale.md).

## G

**Gain de point** : autre nom de l'[engraissement du point](#e), utilisé dans l'imprimerie. Laser Studio Pro
parle d'engraissement du point.

**G-Code** : le langage que comprend le graveur : des lignes de texte comme « va en X 10 Y 20 » ou « allume le
laser à 50 % ». Laser Studio Pro le calcule à partir de votre dessin, puis l'envoie ligne par ligne.
Voir [Graveurs compatibles](materiel/graveurs-compatibles.md).

**Gravure remplie** : mode de calque où le laser balaie l'intérieur des formes, ligne après ligne, comme une imprimante.
C'est aussi ainsi que se gravent les images. Voir [L'étape Configurer](reference/configurer.md).

**GRBL** : le petit programme qui tourne sur la carte électronique de la plupart des graveurs à diode. Il reçoit
le G-Code et fait bouger les moteurs et le laser. Laser Studio Pro parle aux graveurs GRBL. Voir
[Graveurs compatibles](materiel/graveurs-compatibles.md).

## H

**Homing (retour à l'origine)** : la tête part toucher ses fins de course pour apprendre sa position exacte sur le plateau. Un graveur
sans fins de course ne sait pas le faire, ce qui n'empêche pas de graver. Voir
[Origine, homing et cadrage](comprendre/origine-et-cadrage.md).

## I

**Imbrication** : placement automatique des pièces au plus serré sur la plaque, pour perdre le moins de matière
possible. Voir [Les outils](aide/outils.md#imbrication-automatique).

## J

**Jog** : déplacer la tête à la main, avec les flèches du panneau **Graveur**, par exemple pour la placer
au-dessus de la pièce. Voir [L'étape Graver](reference/graver.md).

## K

**Kerf (saignée)** : la largeur de la bande de matière brûlée par le laser en découpe, souvent 0,1 à 0,2 mm. Une pièce
découpée est donc un peu plus petite que le dessin. Voir [Le kerf](comprendre/kerf.md).

## L

**Lignes par mm** : le nombre de lignes gravées par millimètre quand le laser balaie une surface ou une image. Plus il y
en a, plus la gravure est fine et longue ; 5 à 10 conviennent en général. Voir
[Comment graver une image](aide/graver-une-image.md#la-résolution).

## M

**M3 et M4** : les deux façons d'allumer le laser en GRBL. **M3** garde une puissance fixe ; **M4** (dynamique)
baisse la puissance quand la tête ralentit, ce qui évite les angles trop brûlés. Voir
[Modes de gravure](aide/modes-de-gravure.md).

**Macro** : quelques lignes de G-Code envoyées d'un clic au graveur (allumer le soufflage, aller à un point…).
Voir [Les paramètres](reference/parametres.md#macros).

**Marquage** : mode de calque où le laser suit le contour des objets sans traverser la matière : un trait gravé en
surface. Voir [L'étape Configurer](reference/configurer.md).

**Matériau (profil)** : un jeu de réglages de calques (vitesse, puissance, passes) mémorisé pour une matière : contreplaqué
3 mm, cuir, ardoise… Voir [Calques et matériaux](aide/calques-et-materiaux.md).

**Matrice de test** : une grille de petits carrés gravés chacun avec une vitesse et une puissance différentes, pour trouver
d'un coup d'œil le bon réglage sur une matière. Voir
[Trouver les réglages](guide/trouver-les-reglages.md).

**Matriciel (image)** : une image faite de points (pixels) : photo, PNG, JPEG. Elle se grave ligne par ligne, avec du
tramage. Le contraire de vectoriel. Voir [Images vectorielles](aide/images-vectorielles.md).

## N

**Négatif** : inverser le clair et le sombre d'une image. Indispensable sur une matière sombre (ardoise, verre
peint, aluminium anodisé), où le laser éclaircit ce qu'il brûle. Voir
[Comment graver une image](aide/graver-une-image.md).

**Niveaux de gris** : une image sans couleurs, faite seulement de gris, du noir au blanc. Voir
[Modes de gravure](aide/modes-de-gravure.md).

## O

**Origine** : le point de départ du travail, à partir duquel le graveur place le dessin : un coin de la pièce, son
centre, ou la position actuelle de la tête. Voir
[Origine, homing et cadrage](comprendre/origine-et-cadrage.md).

**Overscan (surbalayage)** : en gravure remplie, la tête dépasse un peu de chaque côté, laser éteint, pour avoir atteint sa
vitesse quand elle grave. Sans cela, les bords sont plus foncés. Voir
[Modes de gravure](aide/modes-de-gravure.md#le-surbalayage-overscan).

## P

**Passe** : un passage complet du laser sur un calque. Pour découper une matière épaisse, on fait plusieurs
passes plutôt qu'une seule trop lente. Voir
[Vitesse, puissance et passes](comprendre/vitesse-puissance-passes.md).

**Plateau (zone de travail)** : la surface que la tête peut parcourir, en millimètres. Sa taille se règle dans les **Paramètres du
graveur**. Voir [Les paramètres](reference/parametres.md).

**Pont (attache)** : un petit tronçon laissé non coupé sur le contour d'une pièce, pour qu'elle reste tenue à la plaque
jusqu'à la fin du travail. On la détache ensuite au cutter. Voir [Le kerf](comprendre/kerf.md).

**Port USB (port série)** : la prise par laquelle l'ordinateur parle au graveur. Sous Windows, elle demande parfois un pilote
(« CH340 » ou « CP210x ») ; sous Linux, des droits. Voir [Installation](installation.md).

**Puissance** : la force du laser, en pourcentage de son maximum. Voir
[Vitesse, puissance et passes](comprendre/vitesse-puissance-passes.md).

## R

**Relief (gravure en)** : graver la matière plus ou moins profond selon une image, par couches successives, pour obtenir un
volume. Voir [La gravure en relief](reference/gravure-en-relief.md).

## S

**Séparation couleur / verre** : préparer une image en couleur pour un caisson lumineux : les ombres gravées sur du verre peint, les
couleurs imprimées sur un film collé au dos. Voir
[La séparation couleur / verre](reference/separation-couleur-verre.md).

**SVG** : le format de dessin vectoriel le plus courant, lu par Inkscape et la plupart des logiciels de dessin.
Voir [Images vectorielles](aide/images-vectorielles.md).

## T

**Taille du point (spot)** : le diamètre du point de lumière du laser, une fois bien mis au point : souvent 0,08 à 0,1 mm pour une
diode. Laser Studio Pro s'en sert pour proposer l'écart entre les lignes. Voir
[Focale et taille du point](comprendre/focale.md).

**Tramage** : un laser ne fait pas de gris : à chaque point, il grave ou non. Le tramage imite les nuances par la
densité des points, comme une photo dans un journal. Voir
[Comment graver une image](aide/graver-une-image.md#le-tramage).

## V

**Vectoriel (dessin)** : un dessin décrit par des tracés (lignes, courbes) et non par des points. Il s'agrandit sans flou et
peut être découpé. Voir [Images vectorielles](aide/images-vectorielles.md).

**Vectorisation** : transformer une image matricielle (un logo en PNG, par exemple) en dessin vectoriel. Voir
[La vectorisation d'image](reference/vectorisation.md).

**Vitesse** : la vitesse de la tête pendant la gravure, en millimètres par minute (mm/min). Plus elle est lente,
plus le laser brûle. Voir [Vitesse, puissance et passes](comprendre/vitesse-puissance-passes.md).
