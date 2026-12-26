# Focale et taille du point

## La mise au point

Le faisceau d'un laser à diode est concentré par une lentille : il est le plus fin à une certaine
distance sous la tête, la **distance focale**. C'est à cette hauteur que la surface de la matière doit
se trouver. Trop haut ou trop bas, le point s'élargit : la gravure devient floue et pâle, la découpe ne
traverse plus.

Chaque graveur a sa méthode pour régler cette hauteur : une cale fournie à poser sous la tête, une
molette, une distance indiquée dans la notice. Suivez celle du constructeur, et **refaites-la à chaque
changement d'épaisseur de matière**. Une gravure floue ou trop large vient presque toujours d'une mise
au point oubliée.

Laser Studio Pro ne règle pas la hauteur de la tête : la plupart des graveurs à diode n'ont pas d'axe
Z motorisé.

> **Astuce** : pour vérifier la mise au point, gravez quelques traits courts à faible puissance en
> changeant un peu la hauteur entre chaque trait : le trait le plus fin indique la bonne hauteur.

## La taille du point (spot)

Une fois bien mis au point, le point de lumière garde une petite largeur : la **taille du spot**,
souvent entre 0,06 et 0,15 mm pour une diode. Elle est publiée par certains constructeurs, et le
[catalogue des machines](../materiel/graveurs-compatibles.md) la reprend quand elle est connue.

Elle se règle dans **Fichier › Paramètres… › Paramètres du graveur**, champ **Taille du spot
(focale)**. Laser Studio Pro s'en sert pour :

- proposer le bon nombre de **lignes par millimètre** pour graver une image : des lignes plus serrées
  que le point se chevauchent et brûlent, des lignes plus espacées laissent des rayures ;
- régler l'**écart entre les lignes** des calques de gravure remplie. Quand le petit bouton à droite du
  champ est enfoncé (« lié à la taille du spot »), l'écart suit la taille du spot et se met à jour tout seul si vous changez de
  lentille ou de laser ; cliquez dessus pour le délier et régler l'écart à la main.

## Le point n'est pas toujours rond

Sur beaucoup de diodes, le point est un petit rectangle, plus long dans un sens que dans l'autre (par
exemple 0,07 × 0,13 mm pour l'Elegoo Phecda 20 W). C'est pourquoi une gravure peut être plus nette
dans un sens : le réglage **Sens des lignes** du calque permet de graver dans le sens où le point est
le plus fin.

## Voir aussi

- [Vitesse, puissance et passes](vitesse-puissance-passes.md)
- [Le kerf](kerf.md) : la largeur de matière enlevée en découpe, liée à la taille du point.
