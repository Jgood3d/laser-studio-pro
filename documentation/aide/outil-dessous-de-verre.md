# Dessous de verre

[‹ Retour aux outils](outils.md)

**Outils › Dessous de verre…** Un dessous de verre rond ou carré, avec une
bordure décorative, un trou de suspension, un texte et une image gravés.
Plusieurs dessous se rangent en série sur la feuille. L'aperçu a un onglet
**Plan**, un onglet **3D** et un onglet **Série**.

Les réglages sont rangés en rubriques, celles de cette page. Les choix
(forme, bordure, trou, contenu, gravure de l'image) se font d'un clic sur des
boutons ; les valeurs qu'on ajuste à l'œil (taille, profondeur et nombre de
motifs, hauteur du texte, taille de l'image) ont un curseur à côté de leur
champ. Une option sans effet est cachée : la rubrique **Image** n'apparaît que
si l'on grave une image, la rubrique **Texte** que si l'on grave du texte,
l'arrondi des coins que pour le carré. Les réglages rarement changés sont
repliés sous **Plus de réglages**.

L'aperçu **Plan** se zoome (boutons en haut à droite, molette, glisser ;
double-clic pour cadrer). La ligne sous l'aperçu donne la taille du dessous,
leur nombre pour une série, et ce qui ne va pas. Ce qui ne peut pas se
graver (texte hors de la pièce ou sur le trou) y est **en rouge**, ce qui
risque de casser à la découpe **en orange**.

Quand quelque chose ne va pas, une alerte s'affiche sous la rubrique en
cause, avec le bouton qui corrige quand la correction est simple :
**Réduire le texte**, **Mettre le trou au bord**, **Passer à N motifs**.

## Forme et bordure

- **Forme** : rond ou carré à coins arrondis, de 50 à 150 mm (diamètre ou
  côté). Le **rayon d'angle** du carré va jusqu'à la moitié de la taille.
- **Bordure** : lisse, dentelle, engrenage, vague ou perles. La
  **profondeur** des motifs va de 0,5 mm au quart de la taille.
- **Nombre de motifs** : le champ s'arrête au nombre qui tient pour la
  profondeur choisie. Plus de motifs, plus serrés, laisseraient des
  languettes de bois trop fines qui cassent à la découpe. Les zones où il
  reste moins de 1,5 mm de matière sont montrées **en orange** dans l'aperçu
  **Plan** : l'alerte propose le nombre de motifs le plus grand qui les fait
  disparaître (**Passer à N motifs**) ; vous pouvez aussi diminuer la
  profondeur.

## Trou de suspension

**Trou** : **Aucun**, **Bord** ou **Centre**. Le trou, de 2 mm jusqu'au tiers
de la taille, se place au **centre** ou au **bord**. Au bord, il garde toujours 2 mm de bois au-dessus de lui, mesurés
depuis le creux le plus profond de la bordure : la paroi ne s'arrache pas
quand le dessous est suspendu.

## Texte

- **Texte** : le champ montre 3 lignes ; **Importer un CSV…**, à côté, le
  remplit avec une colonne d'un fichier. Avec **Un dessous par ligne (lot)**
  (section **Série**), chaque ligne fait un
  dessous (une série de prénoms, par exemple) ; décochée, toutes les lignes
  vont sur la même pièce.
- **Hauteur du texte** : c'est la hauteur des **majuscules** (la lettre
  « H »), de 4 mm à 55 % de la taille de la pièce. 12 mm demandés donnent un
  « H » de 12 mm gravé, quelle que soit la police. La boule de Noël, la
  guirlande et le porte-clés suivent la même règle.
- **Réduire si le texte dépasse** (cochée par défaut) : un texte trop long
  pour la pièce rétrécit pour garder 1,5 mm de bois autour de lui. Si sa
  hauteur descend sous 4 mm, un avertissement le dit : raccourcissez le
  texte ou agrandissez la pièce. Décochée, le texte garde sa hauteur : ce qui
  dépasse est en rouge dans l'aperçu, et l'alerte propose **Réduire le
  texte**.
- **Plus de réglages** : **espacement**, **décalage** et **rotation**
  déplacent le texte sur la pièce. Un texte qui touche le trou, ou qui en
  passe à moins de 1 mm (le bord du trou brûlerait), est signalé sous la
  rubrique ; avec le trou au centre, l'alerte propose **Mettre le trou au
  bord**.
- Les caractères que la police ne sait pas dessiner (un émoji, par exemple)
  sont signalés : ils ne seront pas gravés.

Les réglages enregistrés avec une version précédente, où la hauteur était
celle de la police, sont convertis une seule fois à l'ouverture : les pièces
gardent la même taille de texte.

## Image

Une image se grave en **vectoriel** (contours) ou en
**raster** (points, comme une photo), avec sa **taille** ; son **décalage**,
sa luminosité et son contraste sont sous **Plus de réglages**. **Contraindre dans la forme** réduit l'image
pour qu'elle reste entière dans la découpe. Une image vectorielle est
toujours rognée à 1 mm du bord : la gravure ne touche pas la découpe.

## Série

La section **Série** range plusieurs dessous sur la feuille du graveur :

- les lignes du texte (en lot) et les **modèles** ajoutés avec **Ajouter à
  la planche** (texte, image ou les deux) ;
- le nombre d'**exemplaires** de chaque modèle ;
- la taille de la **feuille** et l'**écart** entre les pièces.

L'onglet **Série** de l'aperçu montre la planche telle qu'elle sera posée.
Le rangement garde le meilleur placement entre une grille (droite, ou en
quinconce pour les ronds) et l'imbrication : 6 ronds de 90 mm tiennent sur
une feuille de 300 × 200 mm. Les exemplaires qui ne tiennent pas sont
annoncés en bas de la fenêtre **avant** la pose, et posés sur une 2ᵉ feuille
à côté de la première. Un dessous plus grand que la feuille est laissé de
côté, avec un message. **Importer** devient **Poser N dessous**, et la
taille de la feuille est retenue pour la prochaine fois.

Une fois posés, une notification donne le nombre de pièces et la taille de
l'ensemble.

## Messages

Un réglage impossible s'affiche en rouge en bas de la fenêtre, avec la limite
à respecter (« Taille hors plage : de 50 à 150 mm »), et
**Importer** reste grisé jusqu'à la correction (sauf si une planche est
prête). **Réinitialiser**, en bas de la fenêtre, remet la forme, le texte,
l'image et les exemplaires par défaut ; les textes, le fichier image, les
modèles de la planche et les calques restent.
