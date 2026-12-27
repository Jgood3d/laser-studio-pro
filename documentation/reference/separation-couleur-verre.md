# La séparation couleur / verre

Cet outil prépare une image en couleur pour un **caisson lumineux** : une plaque de verre peinte en
noir, gravée au laser, avec un film imprimé en couleur collé au dos. Éclairé par derrière, l'ensemble
donne une image lumineuse et colorée.

<div class="grid" markdown>

![Le calque noir gravé sur le verre peint](../images/result-black-layer.jpg)

![Le calque couleur imprimé sur film transparent](../images/result-color-layer.jpg)

![Les deux assemblés, rétroéclairés](../images/result-backlit.jpg)

![Le même caisson, à la lumière du jour](../images/result-ambient.jpg)

</div>

## Le principe

L'image est séparée en deux **calques** de même taille :

- le **calque noir (gravure)** porte les ombres et les détails. Le laser retire la peinture noire du
  verre là où l'image est claire : la lumière passe par ces endroits ;
- le **calque couleur (impression)** porte les couleurs. Il s'imprime sur un film transparent (ou du
  papier calque), collé au dos du verre, bien aligné sur la gravure.

Le calque noir est une image ordinaire du canevas de **Préparer** : il se règle et se grave comme
toute image. Le calque couleur s'exporte en fichier à imprimer.

## Où le trouver

Menu **Outils › Séparation couleur / verre**. L'outil s'ouvre comme une étape de plus, dans l'en-tête
de la fenêtre, et se referme par sa croix.

L'écran a deux parties : la colonne des réglages à gauche, et quatre aperçus à droite :

- **Original** : l'image chargée, avec un cadre rouge qui montre la zone gardée quand elle est
  recadrée ;
- **Fichier de gravure** : le calque noir, tel que le laser le recevra ;
- **Fichier d'impression** : le calque couleur ;
- **Simulation** : le rendu attendu, la gravure et la couleur superposées devant une lumière.

Pour charger l'image : bouton **Charger une image (ou glisser-déposer)**, ou glissez le fichier sur la
fenêtre.

## L'image « Séparation » du canevas

Dès qu'une image est chargée, une image nommée **Séparation** apparaît sur le canevas de **Préparer**.
C'est le calque noir. Elle reçoit d'office les réglages du verre :

- **fond noir** et **négatif** (case **Inverser les couleurs (négatif)**) : sur du verre peint, le laser
  éclaircit ce qu'il brûle ;
- **miroir horizontal** : on grave le dos du verre, l'image doit donc être retournée pour se lire
  à l'endroit depuis l'avant.

Luminosité, contraste, gamma, tramage, négatif, miroir et résolution se règlent sur cette image,
dans **Préparer**, comme pour toute photo (voir [Comment graver une image](../aide/graver-une-image.md)).
La gravure se lance ensuite normalement, depuis l'étape **Graver**. Les aperçus de la séparation
suivent ces réglages.

## Les réglages

### Plaque de verre

| Réglage | Ce qu'il fait |
|---|---|
| **Garder les proportions de l'image** | Coché, la plaque garde le rapport largeur / hauteur de l'image. |
| **Largeur (mm)** et **Hauteur (mm)** | La taille de la plaque, donc de l'image gravée et de l'image imprimée. |
| **Résolution d'impression (DPI)** | La finesse du fichier couleur à imprimer. 300 DPI conviennent à la plupart des imprimantes. |
| **Cadrage** | Quand les proportions sont libres : **Recadrer** coupe ce qui dépasse, **Étirer** déforme l'image pour remplir la plaque. |

Dessous, la ligne **Résolution de gravure** rappelle celle de l'image « Séparation » du canevas. Les
dimensions de la plaque sont celles de cette image : les deux calques ont ainsi exactement la même
taille.

### Recadrage de l'image

Actif quand **Garder les proportions de l'image** est décoché et que le **Cadrage** est **Recadrer**.
**Zoom du recadrage**, **Position horizontale** et **Position verticale** choisissent la partie de
l'image gardée (le cadre rouge de l'aperçu **Original**). **Réinitialiser le recadrage** revient à
l'image entière.

### Calque noir (gravure)

| Réglage | Ce qu'il fait |
|---|---|
| **Engraissement du point (%)** | Les points brûlés débordent un peu sur le verre, ce qui éclaircit les tons moyens. Augmentez cette valeur si les tons moyens sortent trop clairs après gravure. 0 : aucune correction. |
| **Tester le gain de point…** | Prépare une grille de test à graver sur votre verre pour trouver la bonne valeur (voir plus bas). |

### Calque couleur (impression)

| Réglage | Ce qu'il fait |
|---|---|
| **Support** | **Film transparent** ou **Papier calque** règlent d'un coup la saturation, la clarté et la diffusion de la lumière pour ce support ; **Personnalisé** garde vos valeurs. |
| **Saturation** | La vivacité des couleurs imprimées. Le verre et le film les ternissent : on les force un peu. |
| **Clarté du calque** | Éclaircit ou assombrit le calque couleur. |
| **Miroir horizontal (impression)** | Cochez si le film est collé avec l'encre vers l'extérieur (l'image est alors vue à travers le film). |

### Simulation rétro-éclairage

**Diffusion de la lumière (mm)** et **Intensité du rétroéclairage** ne changent que l'aperçu
**Simulation** : elles imitent la lumière de votre caisson, pour juger le résultat avant de graver.

### Exporter

**Exporter la séparation…** demande un dossier et y écrit trois fichiers, nommés d'après l'image :

- `…_gravure.png` : le calque noir, tel que le laser le reçoit (pour archive) ;
- `…_couleur.png` : le calque couleur, à la résolution d'impression ;
- `…_couleur.pdf` : le même, à l'échelle exacte, prêt à imprimer. Il n'est créé que si la plaque tient
  sur une feuille A4.

## Régler l'engraissement du point

1. Cliquez sur **Tester le gain de point…** : une grille de test apparaît dans l'étape **Graver**.
2. Gravez-la sur votre verre, avec la résolution, la vitesse et la puissance habituelles. Elle a une
   ligne par valeur (0, 5, 10, 15 et 20, écrites à gauche) et 11 cases, de 0 % (peinture intacte) à
   100 % (verre dégagé).
3. Placez le verre devant une lumière. Choisissez la ligne dont les cases passent régulièrement du
   noir au clair : la case du milieu (50 %) doit paraître à mi-chemin.
4. Reportez la valeur de cette ligne dans **Engraissement du point (%)**.

## Exemple : un caisson lumineux de 150 × 100 mm

1. Matériel : une plaque de verre peinte en noir d'un côté, un film transparent pour imprimante (jet
   d'encre ou laser selon votre imprimante), un cadre avec un éclairage LED.
2. **Outils › Séparation couleur / verre**, puis chargez une image colorée et contrastée.
3. **Largeur (mm)** : 150. Avec les proportions gardées, la hauteur suit ; pour une plaque de
   100 mm, décochez **Garder les proportions de l'image**, choisissez **Recadrer** et placez le cadre.
4. Si ce n'est pas déjà fait, réglez l'**Engraissement du point (%)** avec la grille de test.
5. Passez à **Préparer** : réglez l'image « Séparation » (luminosité, contraste, tramage) en regardant
   l'aperçu **Simulation** de la séparation.
6. Revenez à la séparation, **Support** : **Film transparent**, puis **Exporter la séparation…**.
7. Imprimez le PDF **à 100 %**, sans mise à l'échelle (l'option « Ajuster à la page » de l'imprimante
   doit être désactivée).
8. Posez le verre côté peinture vers le haut, faites un cadrage, puis gravez depuis **Graver**.
9. Nettoyez le verre, collez le film au dos en alignant soigneusement sur la gravure, et placez le
   tout dans le caisson.

## Pièges et conseils

- **La gravure se lit à l'envers** : le miroir horizontal de l'image « Séparation » a été décoché.
  On grave le dos du verre : il doit rester coché.
- **Le film ne tombe pas sur la gravure** : le PDF a été imprimé avec une mise à l'échelle.
  Réimprimez à 100 % et mesurez l'impression à la règle.
- **Les couleurs sont fades** une fois éclairées : montez la **Saturation**, ou essayez **Papier
  calque**, qui diffuse mieux la lumière.
- **Les tons moyens sont trop clairs** : augmentez l'**Engraissement du point (%)**.
- **Le message « Le calque noir est en cours de calcul »** : patientez un instant avant d'exporter.
- **Pas de PDF** : la plaque dépasse une feuille A4. Imprimez le fichier `…_couleur.png` à sa
  résolution, à 100 %, avec un logiciel qui respecte les DPI.
