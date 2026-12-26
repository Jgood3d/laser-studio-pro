# La vectorisation d'image

La vectorisation transforme une image faite de points (un logo en PNG, un dessin scanné, une photo
de croquis) en **dessin vectoriel** : des tracés nets, que l'on peut agrandir sans flou, modifier nœud
par nœud et surtout **découper** au laser. Pour la différence entre les deux sortes d'images, voir
[Images vectorielles](../aide/images-vectorielles.md).

![L'outil Vectorisation d'image : les réglages à gauche, l'image d'origine au centre, le résultat à droite](../images/screenshots/02-onglet-vectorisation-d-image.png)

## Quand s'en servir

- **Oui** pour un logo, un pictogramme, un texte, un dessin au trait, une silhouette : des formes
  nettes et bien contrastées.
- **Non** pour une photo à graver telle quelle : importez-la dans **Préparer**, où le tramage rend
  ses nuances (voir [Comment graver une image](../aide/graver-une-image.md)). Une photo vectorisée
  devient une affiche à quelques aplats, ce qui peut aussi être un effet voulu.

## Où le trouver

- Menu **Outils › Vectorisation d'image** ;
- ou, sur un canevas vide de **Préparer**, le gros bouton **Vectoriser une image**.

L'outil s'ouvre comme une étape de plus, dans l'en-tête de la fenêtre, et se referme par sa croix.

L'écran a trois parties : les **Réglages** à gauche, l'**Image originale** au centre, l'**Aperçu SVG**
à droite (boutons **−**, **Ajuster** et **+** pour le zoom). Le résultat se recalcule tout seul à
chaque changement de réglage ; sous les boutons, une ligne indique le nombre de chemins générés.

Pour charger une image (PNG ou JPEG) : bouton **Charger une image (ou glisser-déposer)**, glisser le
fichier sur la fenêtre, ou **Ctrl+V** pour coller une image copiée ailleurs. La barre au-dessus de
l'image permet de la pivoter ou de la retirer.

## Les réglages

| Réglage | Ce qu'il fait |
|---|---|
| **Mode** | **Noir & blanc** : tout ce qui est sombre devient une seule forme noire. **Couleur** : l'image est réduite à quelques couleurs, et chaque couleur devient un tracé à part. |
| **Rendu** | **Remplissage (gravure)** : des formes pleines, à graver. **Contour (découpe)** : seulement le bord des formes, à suivre par le laser. |
| **Ligne centrale (évite le doublage des traits)** | En noir et blanc seulement. Un trait dessiné est réduit à une seule ligne, en son milieu, au lieu d'être entouré par ses deux bords. Idéal pour un dessin au trait à graver en un seul passage. |
| **Seuil remplissage plein (px)** | Avec la ligne centrale : au-delà de cette épaisseur, en pixels de l'image, une zone reste une forme pleine au lieu d'être réduite à une ligne. Les gros aplats restent pleins, les traits fins deviennent des lignes. |
| **Épaisseur de trait** | L'épaisseur, en millimètres, des traits du contour et des lignes centrales dans le fichier SVG. Elle change l'affichage, pas la largeur du trait du laser. |
| **Seuil automatique** | Coché, le logiciel choisit lui-même où passe la limite entre clair et sombre. |
| **Seuil** | Décochez **Seuil automatique** pour régler cette limite à la main : vers la gauche, seuls les tons très sombres comptent ; vers la droite, les gris aussi. |
| **Inverser** | Échange le clair et le sombre : pour un dessin blanc sur fond noir. |
| **Lissage** | Adoucit l'image avant le calcul : moins de petits accrocs sur les bords. 0 : aucun. |
| **Simplification** | 0 : le tracé suit l'image au plus près. Plus la valeur monte, moins il y a de nœuds et plus les courbes sont lisses, au prix des petits détails. |
| **Aire minimale** | Les taches plus petites que cette surface (en pixels de l'image) sont ignorées : utile contre la poussière d'un scan. |
| **Nombre de couleurs** | En mode **Couleur** seulement : le nombre de couleurs gardées (de 2 à 32). |

**Dimension de sortie** : **Largeur**, **Hauteur** et **Unité** (mm, cm ou pouces) du dessin produit.
**Conserver les proportions** garde le rapport largeur / hauteur de l'image.

## Récupérer le résultat

- **Envoyer vers l'éditeur vectoriel** : le dessin arrive sur le canevas de **Préparer**, prêt à être
  placé, modifié, gravé ou découpé. Les formes pleines vont sur les calques comme pour un fichier
  SVG importé (le noir en gravure, le rouge en découpe) ; les contours et les lignes centrales vont
  sur le calque de découpe. Changez ensuite le calque d'un objet si besoin (voir
  [Comment graver ou découper avec une image vectorielle](../aide/graver-decouper-vectoriel.md)).
- **Exporter en SVG…** : enregistre le dessin dans un fichier, pour le reprendre dans Inkscape ou un
  autre logiciel.

## Exemple : découper un logo dans du contreplaqué

1. **Outils › Vectorisation d'image**, puis chargez le logo (noir sur fond blanc).
2. **Mode** : **Noir & blanc** ; **Rendu** : **Contour (découpe)**.
3. Regardez l'aperçu : des trous ou des taches parasites ? Augmentez un peu le **Lissage** et
   l'**Aire minimale**. Des bords en escalier ? Montez la **Simplification** à 1 ou 2.
4. **Largeur** : 100 mm, **Conserver les proportions** coché.
5. Cliquez sur **Envoyer vers l'éditeur vectoriel**.
6. Dans **Préparer**, placez le logo ; vérifiez dans **Configurer** la vitesse, la puissance et les
   passes du calque de découpe, puis générez et gravez comme d'habitude.

## Pièges et conseils

- **Partez d'une image nette**, assez grande (au moins 1 000 pixels de large pour un logo) et bien
  contrastée. Une image floue ou un JPEG très compressé donnent des bords grignotés.
- **Un dessin au trait découpé deux fois** : en **Contour (découpe)**, chaque trait a deux bords, donc
  deux tracés côte à côte. Cochez **Ligne centrale** pour n'en garder qu'un.
- **Tout est noir ou tout a disparu** : décochez **Seuil automatique** et réglez le **Seuil** à la
  main, ou essayez **Inverser**.
- **Trop de nœuds** (éditeur lent, découpe saccadée) : montez la **Simplification**.
- **En couleur**, gardez peu de couleurs : chacune devient un tracé à ranger sur son calque.
- Pour **graver** une photo, n'utilisez pas cet outil : importez-la directement dans **Préparer**.
