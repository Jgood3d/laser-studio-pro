# Comment graver une image

Une photo, un dessin ou un logo se gravent depuis l'onglet **Préparer**,
l'éditeur : vous importez l'image dans le canevas, vous la réglez, et Laser
Studio Pro la transforme en points gravés, ligne après ligne. Elle peut
côtoyer des textes, des formes et une découpe sur la même pièce (voir
[Comment graver ou découper avec une image vectorielle](graver-decouper-vectoriel.md)).

## En bref

1. Cliquez sur **Importer** dans l'onglet *Préparer*, ou glissez-déposez
   le fichier sur la fenêtre (PNG, JPEG, BMP, WebP ou TIFF). L'image devient
   un objet du canevas ; sélectionnée, elle montre ses **réglages** dans le
   panneau des propriétés et ses **boutons** en haut du canevas.
2. Donnez-lui la **taille** voulue, comme à tout objet (poignées, ou largeur
   et hauteur dans les propriétés).
3. Choisissez le **préréglage d'image** (fond clair ou fond noir) et le
   **calque** de l'image.
4. Ajustez **luminosité, contraste, gamma et netteté** en regardant
   l'aperçu.
5. Choisissez l'**algorithme de tramage**.
6. **Générez le G-code** et vérifiez-le dans *Graver*.

## Taille et position

L'image se déplace, se tourne et se redimensionne sur le canevas comme
tout objet de l'éditeur ; sa taille et sa position se lisent dans le
panneau des propriétés.

La **position du job sur le plateau** (ancrage de l'origine, décalage X et
décalage Y) se règle dans l'onglet *Graver*, là où l'on voit
le job sur le plateau dessiné en pointillés. La case **Optimiser le chemin**
est à côté, dans le cadre **Génération** : elle change l'ordre des tracés du
G-Code généré, pas l'affichage.

À l'import, l'image est insérée à sa taille d'origine, ou réduite si
elle dépasse la zone de travail. La barre d'édition, en haut du canevas, permet aussi de la
**pivoter** de 90°, de la **retourner** (miroir horizontal ou vertical) et
de la **supprimer**.

**Recadrer** (même barre) ouvre l'image entière :
tracez le cadre à garder, déplacez-le en glissant à l'intérieur,
redimensionnez-le par ses coins et ses bords. La taille du cadre s'affiche en
pixels et en millimètres pendant que vous le réglez. L'image garde sa place et son échelle : seul ce
qui est hors du cadre disparaît. Le cadre reste modifiable : rouvrez **Recadrer** pour l'élargir, ou
cliquez sur **Toute l'image** pour revenir à l'image complète (et au format **Libre**).

La liste **Format** verrouille les proportions du cadre :

| Format | Cadre |
|---|---|
| **Libre** | Sans contrainte (par défaut). |
| **Proportions de l'image** | Le rapport largeur / hauteur de l'image. |
| **Carré 1:1**, **5:4**, **4:3**, **3:2** (photo 10 × 15), **16:9** | Le rapport indiqué. |
| **Personnalisé…** | Deux nombres à saisir, par exemple 7 et 5 pour du 7:5. |

Choisir un format place aussitôt le plus grand cadre possible, centré sur l'image. Le format reste
verrouillé quand vous tracez, déplacez ou redimensionnez le cadre : il ne sort jamais de l'image
et ne se déforme pas. Quand vous tirez un coin ou un bord, le coin ou le bord opposé reste en place ;
le cadre s'arrête au bord de l'image en gardant son format. **Pivoter le format** passe de paysage
à portrait (4:3 devient 3:4, 16:9 devient 9:16).

## Le préréglage d'image

Le laser ne grave pas de la même façon sur toutes les surfaces. La liste
**Préréglage d'image** du panneau de l'image règle d'un coup le fond, le
négatif, les tons, la netteté et le tramage ; **+** enregistre vos réglages
comme préréglage personnel, **−** en supprime un. Une image que vous n'avez
jamais retouchée reçoit le préréglage proposé par le **matériau** du projet
(liste **Matériau** de *Préparer*) ; une image retouchée garde ses réglages.

- **Fond clair** (bois, carton, cuir) : le laser **noircit** ce qu'il
  brûle. Les zones sombres de l'image sont gravées.
- **Fond noir** (aluminium anodisé, verre peint, ardoise, acrylique
  noir) : le laser **éclaircit** ce qu'il brûle. L'image est inversée
  automatiquement pour que le résultat ressemble à la photo.

Le choix du préréglage coche ou décoche pour vous la case **Inverser les
couleurs (négatif)**, que vous pouvez aussi régler à la main.

## Le calque de gravure

L'image est gravée avec la **puissance** et la **vitesse** d'un calque en
mode *Gravure remplie* : celui de l'image, choisi dans le panneau des
propriétés comme pour tout objet. Si plusieurs images se chevauchent, la
zone commune est gravée deux fois. Les réglages du calque se modifient dans l'onglet *Configurer*. Voir
[Comprendre les calques et les matériaux](calques-et-materiaux.md).

## Les réglages de l'image

| Réglage    | Effet |
|------------|-------|
| Luminosité | Éclaircit ou assombrit toute l'image |
| Contraste  | Écarte les clairs et les sombres : l'image devient plus franche |
| Gamma      | Éclaircit ou assombrit les tons moyens, sans toucher au noir et au blanc |
| Netteté    | Accentue les contours : visages, petits détails et textes ressortent mieux. Au-delà de 60, des halos peuvent apparaître |
| Appliquer un filtre | **Effet BD** : noircit le bord des traits pour donner un effet bande dessinée. Une fenêtre s'ouvre avec deux curseurs, et l'aperçu les suit en direct : **Rayon du masque** (en mm sur la pièce : petit rayon, traits fins ; grand rayon, traits épais et aplats noirs) et **Pourcentage de noir** (plus haut, plus de noir autour des traits). **OK** garde l'effet, **Annuler** remet l'image d'avant. Choisir à nouveau « Effet BD » permet de le régler, « Aucun » le retire |

Chaque réglage s'annule avec **Ctrl+Z** et se refait avec **Ctrl+Y**.
**Réinitialiser** (barre du canevas) remet les réglages à zéro, en gardant
le recadrage et la résolution. Le bouton **Afficher l'originale** montre les
images du canevas sans réglages ni tramage ; un second clic revient au rendu
tramé. C'est un aperçu, la gravure n'en dépend pas.

## Graver une image déjà tramée (Image-R, GIMP…)

Si votre image a déjà été tramée par un autre logiciel (en noir et blanc),
ouvrez-la puis cochez **Image déjà tramée (graver telle quelle)**, sous la
liste des algorithmes. Chaque point est alors gravé exactement comme dans
votre fichier : pas de réglage de tons, de netteté ni de nouveau tramage
(ces champs sont grisés).

- **Résolution** : à l'activation, elle se cale sur les pixels de l'image
  (1 pixel = 1 ligne de gravure). Un PNG qui contient ses DPI (254 DPI donnent
  10 lignes/mm) arrive à la bonne taille. À la désactivation, l'ancien mode de
  résolution revient.
- **Redimensionnement** : sans lissage (au plus proche voisin), pour ne pas
  brouiller les points ; la taille en mm reste modifiable.
- **Négatif et miroirs** : toujours disponibles.
- Si l'image n'est pas en noir et blanc (une photo en gris, par exemple), la
  barre d'état prévient : elle serait simplement seuillée, sans tramage.

## Le tramage

Un laser ne sait pas faire du gris : à chaque point, il grave ou il ne
grave pas. Le **tramage** imite les nuances en dosant la densité des
points gravés, comme dans un journal imprimé.

| Algorithme | Rendu |
|------------|-------|
| Floyd-Steinberg | Le plus courant, bon pour les photos |
| Jarvis, Judice & Ninke, Stucki | Grain plus fin et plus doux, très bons pour les portraits |
| Atkinson | Contraste marqué, clairs et sombres francs |
| Sierra, Sierra Lite, Burkes | Variantes proches de Floyd-Steinberg ; Sierra Lite est le plus rapide |
| Bayer 2x2, 4x4, 8x8 | Trame régulière en motif, effet graphique ou rétro |
| Seuil simple (binaire) | Noir ou blanc, sans nuance : idéal pour un logo ou un texte |
| Niveaux de gris | Pas de points : la puissance du laser varie selon le gris (voir [les modes de gravure](modes-de-gravure.md)) |

Vous hésitez ? Le bouton **Comparer les algorithmes** (barre en haut
du canevas) affiche une vignette de
votre image pour chaque algorithme, avec vos réglages actuels. Cliquez sur
celle qui vous plaît.

## La résolution

La résolution est le nombre de **lignes par millimètre** gravées. Deux
façons de la régler :

- **Lignes / mm** : vous saisissez la valeur.
- **Focale laser (spot)** : la valeur est calculée d'après la taille du
  point de votre laser (bouton *Configurer la focale du laser*).

Un indicateur dit si l'écart entre les lignes convient : *trop fin*
(les lignes se chevauchent et la matière brûle), *zone recommandée*, ou
*grossier* (on voit des rayures). En général, 5 à 10 lignes/mm conviennent
à une diode laser.

> **Astuce** : avant une gravure importante, faites un essai sur une chute
> de la même matière avec **Outils › Matrice de test**, qui peut graver
> une zone de votre image avec plusieurs puissances et vitesses.
