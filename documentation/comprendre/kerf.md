# Le kerf

## Ce que c'est

En découpe, le laser ne coupe pas selon un trait infiniment fin : il brûle une petite bande de matière,
centrée sur le tracé. La largeur de cette bande s'appelle le **kerf** (en français, la **saignée**).
Sur un graveur à diode, elle fait souvent 0,1 à 0,2 mm ; elle dépend de la taille du point, de la
mise au point, de la matière et de son épaisseur.

Conséquence : une pièce découpée est un peu **plus petite** que le dessin (de la moitié du kerf de
chaque côté), et un trou un peu **plus grand**. Pour une médaille, cela ne se voit pas. Pour une boîte à
encoches ou un couvercle qui doit s'emboîter, cela fait la différence entre un assemblage qui tient et
un assemblage qui flotte.

## Le mesurer

1. Dessinez un carré de 20 mm et découpez-le dans votre matière, sans compensation.
2. Mesurez le carré obtenu avec un pied à coulisse, par exemple 19,85 mm.
3. Le kerf est la différence : 20 − 19,85 = **0,15 mm**.

Pour plus de précision, découpez une rangée de 5 ou 10 carrés collés les uns aux autres, et divisez la
différence totale par le nombre de carrés.

Pour une boîte à encoches, la page de l'[outil Boîte](../aide/outil-boite.md#la-matière-et-le-kerf)
propose une autre méthode : un petit peigne d'essai, ajusté jusqu'à ce qu'il tienne serré à la main.

## Le compenser

**Dans le calque de découpe.** Dans l'étape **Configurer**, cliquez sur le calque **Découpe** : son
volet de droite propose **Compenser la saignée (mm)**. Saisissez votre kerf et cochez la case : les
contours extérieurs sont décalés vers l'extérieur et les trous vers l'intérieur de la moitié du kerf,
pour que la pièce et ses trous gardent les cotes du dessin. Les tracés ouverts ne changent pas.
Décocher désactive la compensation sans perdre la valeur.

**Dans les outils.** La [boîte à encoches](../aide/outil-boite.md) a son propre réglage de kerf, qui
élargit chaque pièce pour que les doigts s'emboîtent sans jeu. Ne compensez pas deux fois : si l'outil
compense déjà, laissez la compensation du calque décochée (ou l'inverse).

**Pour vérifier**, l'interrupteur **Vue laser** de l'étape **Préparer** montre sur le dessin le trait
réel du laser, décalé du kerf quand la compensation est active, avec les ponts de maintien et l'ordre
de découpe.

## Les réglages voisins

Dans le volet du calque de découpe se trouvent aussi :

- **Ponts de maintien (nombre)** et **Largeur d'un pont (mm)** : de petits tronçons laissés non coupés
  sur chaque contour extérieur, pour que la pièce reste attachée à la plaque jusqu'à la fin du travail ;
- **Arc d'entrée et de sortie (rayon, mm)** : le laser s'allume dans la chute, à côté du contour, et le
  rejoint par un quart de cercle, pour que la marque du perçage ne tombe pas sur le bord de la pièce.

Dans **Fichier › Paramètres… › Configuration GRBL**, **Couper une seule fois les arêtes communes**
évite de découper deux fois l'arête que partagent deux pièces rangées bord à bord ; elle s'applique
après la compensation du kerf.
