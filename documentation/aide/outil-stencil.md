# Stencil Studio

[‹ Retour aux outils](outils.md)

**Outils › Stencil Studio (nouvelle version)…** Une photo ou un dessin
devient une plaque à découper : un pochoir, une plaque pour un effet
lumineux, un tramage ou un QR code. L'outil a sa place dans la fenêtre des
générateurs, avec les autres.

La version précédente reste dans le menu **Outils › Stencil Studio**,
inchangée.

## Pas à pas

1. Ouvrez une image (bouton **Choisir une image…** de la rubrique
   **Image**, ou glissez-la dans la page). **Image du canevas** reprend
   l'image déjà posée dans l'éditeur. Le style est choisi d'après l'image : **Portrait** pour une
   photo, **Trait** pour un dessin, **Silhouette** pour un logo. Vous
   pouvez en changer.
2. Dans l'onglet **Photo**, cadrez l'image (molette, glisser) et, si
   besoin, entourez le sujet pour l'isoler.
3. Réglez la forme et la taille de la plaque, puis regardez l'onglet
   **Pochoir** : les détails trop petits, qui seraient retirés, sont en
   orange ; les attaches trop fines sont en bleu. Le bouton de l'alerte
   corrige d'un clic (« Les garder avec des ponts », « Les élargir »).
4. L'onglet **Rendu** montre la plaque en bois, rétroéclairée (choisissez
   la matière et la couleur de la lumière en haut de l'aperçu). **Assemblé**
   montre les plaques empilées d'un relief en couches, ou le caisson
   lumineux monté ; **Caisson** montre ses pièces à découper.
5. Cliquez sur **Importer**.

## Réglages, vues et statistiques

- Le champ **Rechercher un réglage…**, au-dessus des réglages, ne garde que
  ceux dont le nom ou l'aide contient le mot cherché (sans tenir compte des
  accents) et ouvre leurs rubriques ; videz-le pour revenir à l'affichage
  d'avant.
- Un réglage changé montre **↺** à droite de son champ : un clic le remet à
  sa valeur de départ. Sa rubrique porte un **•**.
- Chaque rendu a son style prêt à l'emploi dans la rubrique **Rendu** (trame
  de points, lignes, low poly, code QR, relief en couches) ; **Standard**
  remet les réglages que ce style change.
- L'onglet **Rendu** propose aussi **Matière**, **Original** et
  **Superposition** (la photo sous le résultat), pour vérifier le calcul.
- Sous les onglets, les statistiques complètes du dernier calcul : contours,
  ponts, pièces supprimées, seuil, part du sujet, durée, et le résumé du
  caisson dans ses vues.

## Relief en couches

Le rendu **Reliefs en couches** découpe plusieurs plaques à empiler et à coller : la
première, au fond, est pleine ; les suivantes sont de plus en plus ajourées.
Des trous de repérage aident à les aligner : la bordure s'élargit d'elle-même
pour les porter.

Pour séparer les plaques par couleur (rubrique **Détails**, « Séparer les
plaques par » : « Couleurs dominantes »), la **Pipette** permet de choisir les
couleurs en cliquant sur la photo (huit au plus). Cliquez sur la couleur
d'une plaque pour la changer ; les flèches changent l'ordre des plaques.
**Échap** arrête la pipette.

L'onglet **Rendu** montre alors chaque plaque dans sa couleur, et non en bois.
L'ordre va du fond vers l'avant ; « Les zones claires sont les plus profondes »
ou une nouvelle image remet l'ordre automatique.

À l'import, chaque plaque arrive sur son propre calque (LAYER_1,
LAYER_2…), chacun de sa couleur : vous pouvez les découper l'une après
l'autre.

## Ponts manuels et guides

Dans l'onglet **Pochoir**, **Pont manuel** garde attachée une partie que le
calcul détache : tracez un petit trait en travers de la découpe. Glissez un
pont pour le déplacer, cliquez dessus pour le retirer. **Effacer les ponts
manuels** les retire tous.

En **Low poly**, **Guides low poly** place des repères pour les facettes :
un clic pose un sommet (œil, nez, pointe d'oreille), un glisser pose une
arête ; un clic sur un guide le retire.

**Ctrl+Z** annule aussi les ponts et les guides.

## Accroche et texte dans l'anneau

La rubrique **Accroche** ajoute un trou ou une languette pour suspendre la
plaque. **Texte dans l'anneau** écrit un texte en haut et en bas de la
bordure (formes rondes, ovales et rectangulaires) ; la bordure s'élargit
pour le porter.

## Caisson lumineux

La rubrique repliée **Caisson lumineux** prépare la boîte qui éclaire la
plaque par l'arrière : façade, diffuseur, cadres et fond, ou parois à
créneaux qui suivent la forme.

- **Ajouter les pièces du caisson lumineux à l'import** : les pièces sont
  posées à droite de la plaque, sur le calque de découpe.
- **Ajouter le test de souplesse à l'import** : des bandes à découper dans
  votre vraie matière, pour choisir les parois qui se courbent le mieux.
- **Enregistrer le gabarit du diffuseur (PDF)…** : le diffuseur en taille
  réelle, à imprimer à 100 % (sans mise à l'échelle) pour reporter son
  contour sur la feuille diffusante.
- **Exporter** : les pièces du caisson ou le test de flexibilité seuls, en
  SVG ou en DXF, enregistrés dans un fichier sans passer par l'éditeur.

## Mes réglages

Dans la rubrique **Rendu**, **Mes réglages** garde vos réglages sous un nom
(bouton **⋯**, **Enregistrer sous…**) pour les rappeler plus tard ; **⋯**,
**Supprimer** efface les réglages choisis. Le cadre et le sujet, propres à
chaque image, ne sont pas enregistrés.

**⋯**, **Exporter mes réglages…** les écrit tous dans un fichier, à garder ou
à partager ; **Importer mes réglages…** ajoute ceux d'un tel fichier (aussi
exporté depuis la version précédente de Stencil Studio). **Enregistrer les
réglages** et **Charger les réglages** gardent dans un fichier les réglages
d'une plaque avec son cadre et son sujet ; les deux versions de Stencil
Studio les relisent.

## Dans l'éditeur

Les contours sont rangés sur leurs calques : découpe, marquage du cadre,
gravure. Une plaque d'un multicouche reçoit son propre calque, créé au
besoin. **Ctrl+Z** annule l'ajout d'un coup.

L'image, les réglages et la taille de la fenêtre sont gardés pour la
prochaine ouverture. **Réinitialiser** remet les réglages à leur valeur de
départ ; l'image reste. Dans la page, **Ctrl+Z** annule le dernier réglage.
