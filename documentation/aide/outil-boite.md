# Boîte

[‹ Retour aux outils](outils.md)

**Outils › Générateur de boîte…** Une boîte à encoches, dont les faces
s'emboîtent comme des doigts. Les réglages sont rangés en sections, de haut
en bas dans l'ordre où l'on décide : la boîte, la matière, le couvercle, les
compartiments, la gravure et le décor, les pieds, les calques. Cliquez sur le
titre d'une section pour la replier : son résumé s'affiche à côté du titre
(« Compartiments · 2 cloison(s) »). La page retient les sections repliées.

## Partir d'un modèle

**Partir de** propose des boîtes toutes prêtes (boîte simple, boîte à
bijoux, boîte à thé) et vos propres préréglages. Le modèle choisi s'applique
tout de suite ; le trait du laser (kerf), le jeu, la largeur des doigts et
l'espace entre les pièces, réglés pour votre matière, ne changent pas.
Le bouton **⋯** enregistre les réglages affichés sous un nom (l'outil
demande avant de remplacer un préréglage du même nom) ou supprime le vôtre.
**Réinitialiser**, en bas de la fenêtre, revient à la boîte simple ; les
décors, les calques et la matière de l'aperçu 3D sont conservés.

## Cotes extérieures ou intérieures

- **Extérieures** : la taille de la boîte fermée, vue de l'extérieur.
- **Intérieures (utiles)** : la place que vous pourrez vraiment remplir. La
  hauteur va du fond jusque sous le couvercle : sous la plaque et son rebord
  pour un couvercle posé, sous la plaque coulissante, ou jusqu'au bord pour
  une boîte ouverte. Pratique pour ranger des cartes ou des pots d'épices.

Une boîte mesure au plus 1 000 mm de côté.

## Les six couvercles

![Les six couvercles](images/boite-couvercles.jpg)

- **Ouverte** : pas de dessus (plateau, vide-poche).
- **À doigts** : le dessus s'assemble comme les autres faces, collé ou fixe.
- **Posé** : une plaque de la taille de la boîte et un rebord à coller
  dessous, qui la centre.
- **Coulissant** : la plaque glisse par l'avant dans une rainure des parois ;
  la façade est plus basse.
- **Charnière vivante** : la paroi arrière se prolonge par une zone à fentes
  qui plie, puis par le couvercle, d'une seule pièce.
- **Charnière à axe** : des plaques percées s'empilent autour d'une tige à
  prévoir ; une sur deux est collée dans la paroi arrière, les autres dans le
  couvercle.

Seuls les réglages du couvercle choisi s'affichent : longueur de la zone à
fentes, nombre et forme des charnières, diamètre de la tige, aimants de
fermeture, encoche pour le doigt. Ce qu'il faut acheter à part (tige,
aimants) est rappelé sous l'aperçu, à la ligne **À prévoir**.

## La matière et le kerf

Le **kerf** est la largeur de matière brûlée par le laser, souvent 0,1 à
0,2 mm : l'outil élargit chaque pièce de la moitié de cette valeur, pour que
les doigts s'emboîtent sans jeu. Pour le mesurer, découpez un petit peigne
d'essai (une bande de 50 mm avec quelques doigts, et la bande qui reçoit ses
fentes) avec un kerf de 0 : si l'assemblage flotte, augmentez le kerf de
0,02 mm et recommencez jusqu'à ce qu'il tienne serré à la main.

Dans **Réglages fins** : la largeur des doigts (automatique : trois fois
l'épaisseur), le **jeu d'ajustement** des pièces qui doivent glisser
(couvercle posé, plaque coulissante, cloisons) et l'espace entre les pièces
sur la planche.

## Compartiments

Des cloisons partagent l'intérieur dans la largeur et dans la profondeur.
Les compartiments sont égaux, ou suivent des proportions : « 1:2:1 » fait un
compartiment central deux fois plus large que les deux autres.

## Gravure et décor

- **+ Texte** ajoute un texte sur la face choisie : tapez-le directement dans
  la liste. **+ Image SVG…** ajoute un dessin.
- La face se choisit dans la liste **Face**, ou d'un clic sur la face dans le
  plan de découpe.
- Sous la liste, l'éditeur règle le décor choisi : police, hauteur, gras,
  italique, décalage. Vous pouvez aussi glisser le décor à la souris dans
  l'aperçu.
- Un décor posé sur une face que la boîte n'a pas (le dessus d'une boîte
  ouverte) est signalé sous l'aperçu et n'est pas gravé.
- L'outil peut aussi graver un motif sur le dessus (papillon, feuille,
  étoile, mandala) et le numéro de chaque pièce, pour l'assemblage.

Les décors sont gardés avec les autres réglages d'une ouverture à l'autre.

## L'aperçu

Le **plan de découpe** montre les pièces telles qu'elles seront posées. Il se
zoome à la molette ou avec les boutons, se déplace en glissant, et revient au
cadrage d'un double-clic. La ligne sous l'aperçu donne les cotes, le nombre
de pièces, la taille de la planche et si elle tient sur le plateau. L'onglet
**Boîte montée (3D)** montre la boîte assemblée : glissez pour la tourner,
ouvrez le couvercle, écartez les pièces pour voir l'assemblage, choisissez
la matière ou enregistrez l'image en PNG.

La boîte se calcule en arrière-plan : la fenêtre ne fige pas, même pour une
grande boîte ou beaucoup de cloisons.

## Erreurs

Une boîte impossible (hauteur trop petite pour l'épaisseur…) est dite en
rouge en bas de la fenêtre, et sous le champ en cause, encadré en rouge.
Quand la correction est sûre, un bouton la fait en un clic (« Mettre
18,0 mm »). **Importer** reste grisé jusqu'à la correction.

## Importer

**Importer** pose une pièce par objet sur le calque de découpe : les trous et
les fentes restent avec leur pièce, qui se déplace d'un seul clic. Les
gravures vont sur le calque de gravure. Si la planche est plus grande que le
plateau, l'import reste possible : les pièces restent sélectionnées et
**Imbrication auto** les range sur le plateau.
