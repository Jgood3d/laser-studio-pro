# Graver une série (liste CSV)

[‹ Retour aux outils](outils.md)

**Dupliquer en série…** reproduit un modèle (un porte-clés, une médaille,
une étiquette…) en plusieurs exemplaires rangés sur la plaque. Chaque
exemplaire peut recevoir son propre texte : une liste de prénoms tapée à la
main ou lue dans un fichier CSV (publipostage), ou un numéro qui avance
tout seul.

## Préparer le modèle

1. Dessinez un exemplaire : par exemple le contour sur le calque
   **Découpe** et le prénom sur le calque **Gravure**.
2. Sélectionnez **tout** l'exemplaire (clic, Ctrl + clic ou rectangle de
   sélection) : contour, gravure et texte forment ensemble un exemplaire.
   Pour un prénom différent sur chaque exemplaire, le texte du modèle doit
   faire partie de la sélection.
3. Menu **Disposer** de la barre d'édition, en haut du canevas, ›
   **Dupliquer en série…** (aussi dans le menu **Plus › Dupliquer**, ou
   par la recherche **F3**).

L'original devient le premier exemplaire.

## Les réglages

- **Nombre d'exemplaires** : ignoré dès qu'une liste de textes est saisie,
  il y a alors un exemplaire par ligne.
- **Texte à personnaliser** : si la sélection contient plusieurs textes,
  celui qui change d'un exemplaire à l'autre.
- **Un texte par exemplaire (un par ligne)** : la liste des prénoms ;
  **Importer un CSV…**, à côté, la remplit depuis un fichier (voir plus
  bas). 500 exemplaires au plus.
- **Garder chaque texte centré sur l'emplacement d'origine** : un prénom
  court ou long reste centré à la place du texte du modèle. Si un texte
  dépasse du motif, un message nomme les exemplaires concernés.
- **Disposition** :
  - **Grille** : **Colonnes**, **Espacement horizontal**, **Espacement
    vertical** (distance bord à bord entre deux exemplaires) et **Rangées
    suivantes** (**Vers le haut** ou **Vers le bas**). La fenêtre montre
    l'emprise de la série, et prévient si elle dépasse la zone de travail
    de la machine.
  - **Organisation automatique (imbrication)** : chaque exemplaire est
    placé comme un bloc, au plus serré sur une feuille dont vous donnez la
    taille, le coin bas-gauche, l'écart entre les pièces, la marge, les
    rotations autorisées (aucune par défaut, pour que les textes restent
    dans le bon sens) et la précision. **Éviter les objets déjà présents**
    ne recouvre pas les objets du canevas hors sélection (un lot dupliqué
    juste avant, par exemple) : décochez-le si un cadre ou un fond occupe
    toute la feuille. Les autres cases sont celles de l'**Imbrication
    auto** (voir [Les outils](outils.md#imbrication-automatique)).
- **Graver et découper pièce par pièce** : chaque exemplaire est gravé puis
  découpé avant le suivant, de bas en haut ; une interruption ne fait
  perdre que la pièce en cours. Voir *L'ordre de découpe* dans
  [Graver ou découper en vectoriel](graver-decouper-vectoriel.md).
- **Couper une seule fois les arêtes communes** : pour des exemplaires
  rangés bord à bord, une arête partagée n'est coupée qu'une fois.

Les réglages sont gardés pour la prochaine fois, sauf la liste des textes.
Toute la série s'annule d'un seul **Ctrl + Z**.

## Importer une liste CSV

**Importer un CSV…** prend la liste dans un fichier exporté d'un tableur
(Excel, LibreOffice, Google Sheets) ou dans un simple fichier texte
(`.csv`, `.txt`, `.tsv`). Le séparateur (point-virgule, virgule,
tabulation ou barre verticale) et l'encodage sont reconnus tout seuls.

La fenêtre **Importer une liste (CSV)** propose :

- **La première ligne est un en-tête (« Prénom »…)** : cochée d'office si la
  première ligne y ressemble ;
- **Colonne des prénoms** : la colonne à lire, par son titre ou son numéro ;
  celle qui s'appelle « Prénom » (ou « Name »…) est choisie d'office ;
- **Retirer les doublons** (cochée par défaut).

En dessous, un aperçu de la liste et le nombre de prénoms, avec les
doublons retirés et les noms en trop au-delà de la limite. **OK** remplace
la liste de la fenêtre par celle du fichier. Les lignes vides sont
ignorées.

Le même bouton existe dans les générateurs qui fabriquent des séries : la
[Boule de Noël](outil-boule-de-noel.md), le
[Porte-clés](outil-porte-cles.md) et le
[Dessous de verre](outil-dessous-de-verre.md).

## Numéroter les exemplaires

Sans liste, un texte qui contient `{n}` est numéroté : « N° {n} » donne
« N° 1 », « N° 2 »… ; `{n:03}` écrit le numéro sur trois chiffres (001,
002…). Les autres champs du texte variable restent disponibles :
`{date}`, `{heure}` et `{annee}`.

## Exemple : une série de porte-clés

1. Un porte-clés : contour et trou de l'anneau en **Découpe**, « Léa » en
   **Gravure**.
2. Sélectionnez les trois objets, puis **Dupliquer en série…**.
3. **Importer un CSV…** : le fichier de la classe, colonne « Prénom ».
4. **Disposition** : **Organisation automatique (imbrication)**, à la
   taille de votre plaque, puis **OK**.
5. Vérifiez dans **Graver** que tout tient sur la plaque, et lancez.

Pour graver la même série sur des objets déjà découpés, voir le
[Gabarit de placement](gabarit.md).
