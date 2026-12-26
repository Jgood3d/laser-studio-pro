# Gabarit de placement

[‹ Retour aux outils](outils.md)

Pour graver des objets déjà fabriqués (porte-clés, stylos, décapsuleurs,
plaquettes achetées toutes faites), il faut les poser toujours au même
endroit. Le **gabarit de placement** est une plaque percée d'une poche par
objet, à sa forme et à sa taille, avec un peu de jeu : vous la découpez une
fois, la fixez sur le plateau, et chaque objet posé dans sa poche tombe
pile sous sa gravure.

## Ouvrir l'outil

Sélectionnez l'objet à loger (son contour, ou le dessin à graver dessus),
puis menu **Disposer** de la barre d'édition › **Gabarit de placement…**
(aussi dans **Plus › Dupliquer**, ou par la recherche **F3**). Les
dimensions de l'objet sont reprises de la sélection ; sans sélection, tapez
la largeur et la hauteur de l'objet.

## Les réglages

- **Largeur de l'objet** et **Hauteur de l'objet** : corrigez-les si
  besoin, par exemple d'après une mesure au pied à coulisse.
- **Jeu autour de l'objet** : l'espace laissé de chaque côté, pour que
  l'objet se pose et se retire facilement (0,2 à 0,5 mm en général, selon
  le laser et la matière).
- **Forme des poches** : **Rectangle** (avec **Rayon des coins des
  poches**) ou **Ellipse / cercle**.
- **Poches en largeur** et **Poches en hauteur** : le nombre de poches
  (400 au plus).
- **Espacement horizontal entre objets** et **Espacement vertical entre
  objets** : la distance bord à bord entre deux objets voisins, la même
  notion que dans *Dupliquer en série*. Elle doit dépasser le double du jeu,
  sinon les poches se chevauchent.
- **Rangées suivantes** : **Vers le haut** (première poche en bas à
  gauche) ou **Vers le bas**.
- **Bordure de la plaque** et **Rayon des coins de la plaque**.
- **Ajouter une plaque de fond pleine (même contour)** : une seconde plaque,
  sans poches, à coller dessous pour fermer le fond.
- **Position de la plaque** : **À côté de la sélection**, **Autour de la
  sélection (la 1re poche entoure l'objet)** ou **Position X / Y**.
- **Calque de découpe** : le calque des contours de la plaque et des poches.

Sous les réglages, la fenêtre donne la taille d'une poche, de la plaque, le
pas entre les poches et l'épaisseur de la paroi entre deux poches. Elle
prévient si la paroi est fragile (moins de 2 mm : augmentez l'espacement
ou réduisez le jeu) et si la plaque dépasse la zone de travail. Le gabarit
s'annule d'un seul **Ctrl + Z**.

## Graver une série dans le gabarit

Les poches sont rangées comme les exemplaires de
[Dupliquer en série](serie-et-csv.md) : avec les mêmes colonnes, les mêmes
espacements et le même sens des rangées, chaque exemplaire tombe dans sa
poche.

1. Dessinez la gravure d'un objet, à sa place sur l'objet.
2. **Gabarit de placement…**, position **Autour de la sélection**, puis
   découpez la plaque (et la plaque de fond) dans une chute. Ne bougez plus
   la plaque, ou repérez sa place sur le plateau.
3. Supprimez les contours du gabarit du canevas (ou désactivez leur
   calque), sélectionnez la gravure, puis **Dupliquer en série…** avec les
   mêmes colonnes, espacements et sens des rangées.
4. Posez les objets dans leurs poches et lancez la gravure.

> **Astuce** : pour vérifier le placement avant de graver de vrais objets,
> passez la gravure sur le calque **Marquage**, à faible puissance, et
> lancez-la sur un morceau de papier posé sur le gabarit.
