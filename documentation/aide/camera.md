# La caméra

Une webcam fixée au-dessus du plateau photographie la plaque posée dans le
graveur. Dans l'éditeur vectoriel, cette photo s'affiche sous le dessin,
redressée et à l'échelle du plateau : vous placez le travail exactement sur
la pièce, même sur une chute de forme quelconque.

Tout se règle dans **Fichier › Paramètres…**, page **Caméra**, une fois
pour toutes : choisir la webcam, calibrer son objectif, puis l'aligner sur
le plateau. La calibration et l'alignement ne sont à refaire que si la
caméra bouge ou si l'objectif change.

## Choisir la webcam

Le cadre **Appareil** liste les webcams du poste (**Webcam**, avec leur
résolution) ; **Actualiser la liste** les cherche à nouveau après en avoir
branché une. Une webcam branchée à un **Laser Studio Compagnon** appairé
apparaît aussi, sous la forme « Compagnon Atelier / Webcam », et s'utilise
de la même façon, assistants compris : chaque image est une photo prise par
le Compagnon au moment de la demande.

Le cadre **État** dit où en est la webcam choisie : objectif calibré ou non,
alignement fait ou non. Les réglages sont gardés pour chaque webcam.

## Préparer la calibration

Le cadre **Préparer la calibration** fournit ce qu'il faut imprimer :

- **Damier (calibration optique)** : **Imprimer…** ou **PDF…**. Imprimez-le
  à 100 % (taille réelle), sans « Ajuster à la page », et collez-le sur une
  surface bien plane (carton rigide, planche).
- **AprilTags (alignement du plateau)** : les repères carrés posés aux coins
  du plateau. Leur nombre et leur place se règlent au-dessus : **Marge
  cadre ↔ bord du plateau**, **Taille d'un tag** (40 mm par défaut),
  **Colonnes** et **Lignes** (2 × 2 : un tag par coin), et **Hauteur des
  tags**. La ligne en dessous confirme combien de tags tiennent sur votre
  plateau.
- **Ajouter le gabarit des tags à l'éditeur vectoriel (cadres + numéros)** :
  pose dans l'éditeur un cadre numéroté à l'emplacement exact de chaque
  tag. Marquez-le au laser, à faible puissance, sur une plaque qui ne
  bougera plus, puis collez chaque tag imprimé dans le cadre de même
  numéro.

La **Hauteur des tags** est la hauteur des repères au-dessus du plateau :
0 s'ils sont imprimés sur une feuille posée à plat sur le plateau,
l'épaisseur de la matière s'ils sont gravés ou collés dessus. Elle sert à
corriger la parallaxe du fond caméra (voir plus bas).

## Calibrer l'objectif

**Calibrer l'objectif…** ouvre l'assistant **Calibration de l'objectif**.
Il mesure la déformation de l'objectif (les bords d'une image de webcam
sont souvent bombés), pour la corriger ensuite.

1. Présentez le damier (9 × 6 coins intérieurs) devant la caméra, sous un
   éclairage uniforme, sans reflet. Quand des coins verts apparaissent
   sur l'image, cliquez sur **Capturer cette vue**.
2. Recommencez en variant l'angle et la distance : au moins 8 vues.
   **Effacer les vues** repart de zéro.
3. **Calculer la calibration** enregistre le résultat et affiche l'erreur
   de reprojection, en pixels : plus elle est petite, mieux c'est.

Si le damier n'est pas détecté, améliorez le contraste (lumière, papier
bien blanc) ou changez d'angle. L'assistant propose aussi d'**Enregistrer
le damier à imprimer…** s'il vous manque.

## Aligner sur le plateau

**Aligner sur le plateau…** (après la calibration de l'objectif) ouvre
l'assistant **Alignement sur le plateau**. Il relie chaque point de l'image
à sa position en millimètres sur le plateau, grâce aux tags.

1. La première page reprend les réglages des tags de la page Caméra et
   propose la **Résolution caméra** (« Auto » : celle de la webcam). Si vos
   tags ne sont pas encore en place, **Ajouter les AprilTags à l'éditeur
   vectoriel (à graver)** les pose dans l'éditeur, à graver directement :
   au choix les cases noires du tag (**Graver le tag**, sur une matière
   claire ou peinte), ou son fond et un anneau autour (**Graver le contour
   du tag**, le tag se lit alors en négatif). Gravez-les sans bouger la
   pièce, puis rouvrez l'assistant : les réglages sont gardés.
2. **Suivant** passe aux captures. Le portique peut cacher des tags : faites
   2 à 3 captures (**Capturer pour l'alignement**) en le déplaçant entre
   deux, par exemple tout à gauche puis tout à droite. Les tags détectés
   sont entourés de vert, ceux déjà collectés de bleu, et la ligne d'état
   dit lesquels manquent. **Recommencer les captures** repart de zéro.
3. Sous l'image, la taille d'une case du tag en pixels : visez 6 px ou plus.
   En dessous, agrandissez les tags, choisissez une résolution plus haute ou
   rapprochez la caméra.
4. **Calculer l'alignement** (3 tags vus au moins) enregistre le résultat,
   avec l'erreur de reprojection en millimètres.

L'orientation des tags n'a pas d'importance. Des tags imprimés et collés
restent en place : l'alignement ne se refait pas à chaque pièce.

## Le fond caméra dans l'éditeur

Dans l'éditeur vectoriel, le menu **Affichage**, en haut à droite du
canevas, réunit :

- **Fond caméra** : affiche (ou retire) la photo du plateau sous la grille.
  La photo est prise au moment où vous l'activez ;
- **Actualiser l'image caméra** (**F4**, ou le bouton à côté du zoom) :
  reprend une photo, après avoir posé ou déplacé la matière, avec
  l'épaisseur et la correction déjà réglées (aucune question) ;
- **Réglages du fond caméra…** : l'épaisseur de la pièce et la correction
  du décalage (voir ci-dessous), puis le fond est actualisé. Le menu
  rappelle les réglages en cours, par exemple « 3 mm · X +0,2 · Y -0,1 ».

L'objectif doit être calibré et la caméra alignée : sinon un message le
rappelle.

Sur la page **Caméra** des paramètres, **Afficher la caméra dans
l'éditeur** fait la même chose qu'**Actualiser l'image caméra** ; **Opacité
de l'image** rend la photo plus ou moins transparente, et **Retirer
l'image** l'enlève de l'éditeur.

### Épaisseur de la matière et correction du décalage

La caméra voit le dessus d'une pièce épaisse plus haut que les tags : la
pièce paraît décalée vers les bords de l'image. **Réglages du fond
caméra…** demande l'**épaisseur de la matière**, mesurée depuis le plateau
(0 si la pièce est à plat), et la photo est remise à sa vraie place.
L'épaisseur est gardée pour les actualisations suivantes ; elle se règle
aussi sur la page **Caméra** (**Épaisseur de la matière**).

S'il reste un petit décalage, la même fenêtre propose une **correction du
décalage X** et **Y**, en millimètres (positif : image vers la droite ou
vers le haut). Elle est mémorisée pour chaque épaisseur entière de 1 à
20 mm : la liste **Préréglage** passe d'une épaisseur à l'autre et montre
celles déjà réglées. **Estimer les autres épaisseurs** remplit celles qui
sont encore à zéro en prolongeant la correction affichée (une première
approximation, à vérifier) ; **Remettre cette épaisseur à zéro** efface
celle affichée.

Pour trouver la correction : marquez une petite croix au laser sur une
chute, actualisez le fond caméra, et décalez l'image jusqu'à ce que la
croix photographiée tombe sur la croix dessinée.

## Vue caméra en direct

**Job › Vue caméra en direct…** ouvre l'image de la caméra choisie dans une
fenêtre à part : gardez-la ouverte pendant la gravure, sur un second écran
si vous voulez, et agrandissez-la. **Corriger la déformation** applique la
calibration de l'objectif (grisé tant qu'il n'est pas calibré). En bas, la
taille de l'image et le nombre d'images par seconde (quelques-unes
seulement avec une caméra du Compagnon). La caméra n'est allumée que tant
que la fenêtre est ouverte ; si elle ne répond plus, **Réessayer** la
rouvre.

> **Sécurité** : la vue en direct ne remplace pas la surveillance. Restez
> près de la machine pendant toute la gravure.
