# Séparation couleur / verre

[‹ Retour aux outils](outils.md)

**Outils › Séparation couleur / verre** prépare une image en couleur pour un
**caisson lumineux** : une plaque de verre peinte en noir, gravée au laser,
avec un film imprimé en couleur collé au dos. L'image est séparée en deux
calques de même taille :

- le **calque noir (gravure)**, les ombres et les détails : le laser retire la
  peinture là où l'image est claire ;
- le **calque couleur (impression)**, les couleurs, à imprimer sur film
  transparent ou papier calque.

L'outil s'ouvre comme une étape de plus de l'en-tête, et se referme par sa
croix. F1 ouvre cette page.

## L'écran

À gauche, les réglages, rangés en rubriques qui se replient d'un clic sur leur
titre. Les valeurs qu'on ajuste à l'œil ont un curseur à côté de leur champ ;
les choix (cadrage, support) se font sur des boutons. À droite, quatre aperçus,
choisis par les boutons en haut de la zone :

- **Original** : l'image chargée, avec un cadre rouge autour de la zone gardée
  quand elle est recadrée ;
- **Gravure** : le calque noir, tel que le laser le recevra ;
- **Impression** : le calque couleur ;
- **Simulation** : le rendu attendu, devant une lumière.

L'aperçu se zoome (boutons, molette, Ctrl++ / Ctrl+-, double-clic pour tout
voir). La ligne dessous donne la taille de la plaque et celle des deux fichiers.
En bas, **Réinitialiser** remet tous les réglages à leurs valeurs par défaut,
l'état indique **Calcul…** pendant un calcul, et **Exporter les fichiers
d'impression…** reste toujours visible. La fenêtre ne se fige pas pendant les
calculs.

Les réglages sont gardés d'une fois sur l'autre (pas dans le projet).

## Charger une image

**Choisir…**, ou glissez une photo sur l'onglet. La plaque prend ses
proportions, et une image nommée **Séparation** apparaît sur le canevas de
**Préparer** : c'est le calque noir, avec les réglages du verre (fond noir,
négatif, miroir horizontal, car on grave le dos du verre).

Luminosité, contraste, gamma, tramage et résolution se règlent sur cette image,
dans **Préparer**, comme pour toute photo (voir
[Comment graver une image](graver-une-image.md)). Les aperçus suivent. La
gravure se lance depuis **Graver**.

## Les réglages

**Plaque de verre** : **Garder les proportions de l'image**, **Largeur (mm)**,
**Hauteur (mm)** et, quand les proportions sont libres, le **Cadrage** :
**Recadrer** coupe ce qui dépasse, **Étirer** déforme l'image. Si la plaque ne
tient pas sur une feuille A4, une alerte prévient que le PDF ne sera pas créé,
avec le bouton **Ramener au format A4**.

**Recadrage** : actif quand les proportions sont libres et le cadrage sur
**Recadrer**. **Zoom (%)** et la position choisissent la partie gardée.

**Calque noir (gravure)** : **Engraissement du point (%)** compense les points
brûlés qui débordent et éclaircissent les tons moyens (0 : aucune correction).

**Calque couleur (impression)** : le **Support** (**Film transparent**,
**Papier calque**) règle d'un coup la saturation, la clarté et la diffusion ;
il passe à **Personnalisé** dès que vous bougez l'un de ces réglages.
**Saturation (%)**, **Clarté (%)**, **Résolution d'impression (DPI)** (300
convient à la plupart des imprimantes) et **Imprimer en miroir** (film collé
encre vers l'extérieur).

**Simulation du rétroéclairage** : **Diffusion de la lumière (mm)** et
**Intensité (%)** ne changent que l'aperçu **Simulation**.

## Régler l'engraissement du point

1. **Tester l'engraissement du point…** prépare une grille de test dans
   **Graver**. Si un G-Code y est déjà affiché, l'outil demande avant de le
   remplacer.
2. Gravez-la sur votre verre avec vos réglages habituels. Elle a une ligne par
   valeur (0, 5, 10, 15 et 20, écrites à gauche) et 11 cases, de 0 % à 100 %.
3. Devant une lumière, choisissez la ligne dont les cases passent régulièrement
   du noir au clair (la case à 50 % à mi-chemin).
4. Reportez sa valeur dans **Engraissement du point (%)**.

## Exporter

**Exporter les fichiers d'impression…** demande un dossier et y écrit, d'après
le nom de l'image : `…_gravure.png` (le calque noir), `…_couleur.png` (le
calque couleur à la résolution d'impression) et `…_couleur.pdf` (le même à
l'échelle exacte, si la plaque tient sur une feuille A4). Si des fichiers d'un
export précédent sont déjà dans le dossier, l'outil demande avant de les
remplacer.

Imprimez le PDF **à 100 %**, sans mise à l'échelle, puis collez le film au dos
du verre, bien aligné sur la gravure.

## Pièges

- **La gravure se lit à l'envers** : le miroir horizontal de l'image
  « Séparation » a été décoché ; il doit rester coché.
- **Le film ne tombe pas sur la gravure** : le PDF a été imprimé avec une mise
  à l'échelle. Réimprimez à 100 %.
- **Couleurs fades** une fois éclairées : montez la **Saturation**, ou essayez
  **Papier calque**.
- **Tons moyens trop clairs** : augmentez l'**Engraissement du point (%)**.
