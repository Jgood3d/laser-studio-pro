# Guirlande / Prénom

[‹ Retour aux outils](outils.md)

**Outils › Guirlande / Prénom…** Deux usages, un seul réglage de texte. Le
type se choisit par les deux boutons en haut de la page : **Guirlande à
suspendre** ou **Prénom à poser**. Les réglages sont rangés en rubriques
qui se replient (Texte, Accroche ou Socle, Lettres, Dessin dans les
lettres, Calques) ; une rubrique repliée résume ses réglages dans son titre
(« Lettres · écart 4 mm · morceaux reliés »), et la page se rouvre comme
vous l'avez laissée. Seuls les réglages utiles au choix en cours sont
montrés.

## Texte

Une ligne par rangée (« Joyeux » puis « Noël »), 6 lignes et 80 caractères
au plus. La **hauteur des lettres** est celle des majuscules (le « H »),
de 10 à 300 mm.

**Police** : « Italique » est grisé quand la police n'a pas de style
italique. Un caractère absent de la police (un émoji) est signalé, puis
laissé de côté ; une police qui ne donne aucun contour est dite
« illisible ». Une écriture fine à petite taille (Dancing Script à 20 mm)
déclenche l'alerte « lettres fines » : des passages de moins de 1,2 mm
risquent de casser ; agrandissez les lettres, cochez Gras ou épaississez le
contour.

## Taille et plateau

Sous l'aperçu, une ligne donne la taille de l'ensemble, le nombre de pièces
et si l'ensemble **tient sur le plateau** de votre graveur. S'il est plus
grand, le plateau apparaît en pointillé dans l'aperçu et une alerte, sous
le texte, le dit : un bouton **Couper après « Joyeux »** passe à la ligne
au milieu de la ligne la plus longue. L'import reste permis : s'il dépasse
la feuille de matière (celle de l'imbrication, sinon le plateau), les
pièces posées sont sélectionnées et la notification propose
l'**imbrication auto** pour les ranger.

## Guirlande à suspendre

Chaque lettre devient une pièce. Rubrique **Accroche**, les **trous** :

- **Oreille** : une oreille au-dessus de la lettre, pour la suspendre à
  une ficelle. La ficelle apparaît en pointillé dans l'aperçu, sans être
  découpée. Une lettre étroite (i, l, j) n'a qu'une oreille, au centre ;
  quand une oreille déborde de sa lettre, l'écart entre les lettres se
  compte depuis l'oreille : deux pièces ne se touchent jamais.
- **Dans la lettre** : un trou percé dans la lettre, pour relier les
  lettres entre elles. Il garde toujours au moins 1,6 mm de matière autour :
  si la lettre est trop fine (souvent sous 30 mm de haut), elle n'a pas de
  trou et une alerte le dit, avec le bouton **Mettre des oreilles**.
- **Aucun** : des lettres sans trou.

**Par lettre** : 1 trou (au centre) ou 2 (de chaque côté).

## Prénom à poser

Un mot d'une seule pièce (**Pièces : Un mot**) ou une pièce par lettre,
posé sur un **socle**, choisi par bouton ; une phrase sous les boutons dit
ce que fait chacun :

- **Pieds** : une embase sous le mot porte des encoches de la largeur du
  contreplaqué (épaisseur + jeu) ; chaque pied, découpé dans le même
  contreplaqué, s'y emboîte. Avec deux pieds par pièce, le prénom tient
  dans les deux sens.
- **Socle plat** : un socle plat à fente reçoit des tenons. Décochez
  **Barre sous les lettres** pour que le tenon parte directement du bas de
  chaque lettre (lettres séparées, un tenon là où la lettre a de la
  matière).
- **Encoche** : pas de barre, chaque lettre est une pièce avec une encoche
  (deux pour une lettre à deux jambes) à son bas, où s'emboîte un pied en
  croix.
- **Aucun** : les lettres seules.

L'épaisseur du contreplaqué est sous les boutons ; la hauteur de l'embase,
la profondeur des encoches, la taille des pieds et du socle plat sont dans
la sous-rubrique repliée **Embase et pieds**. Les pieds sont rangés sous le
texte.

## Lettres

Écart entre les lettres (1 mm au moins pour une guirlande, des pièces
séparées), entre les lignes, contour épaissi autour des lettres.

**Relier les morceaux détachés** : les points et accents (i, ë), et en
prénom à poser le trait d'union, l'apostrophe ou les barres d'un « = »,
sont reliés au reste de la pièce par un pont, le plus court possible, pour
ne pas tomber à la découpe. Les ponts ajoutés sont en vert dans l'aperçu.
Entre deux lettres (« Jean-Baptiste »), le pont se voit : décochez la case
pour le retirer, et collez le morceau à la main.

## Dessin dans les lettres

Étoiles, points, cœurs, flocons, votre fichier SVG ou une image (tracée
comme pour les porte-clés), un par lettre ou en semis, gravé ou découpé
(ajouré). Un dessin qui ne tient pas entièrement dans une lettre est laissé
de côté. En semis ajouré, deux dessins restent à 1,6 mm l'un de l'autre au
moins, pour que la cloison tienne à la découpe.

Avec une image ou un SVG, la disposition **Recouvre la lettre** remplit la
lettre (ou toute la ligne) : réglez l'agrandissement (10 à 1000 %) et le
décalage, ce qui dépasse du bord de la lettre est coupé. Elle est gravée :
en **vectoriel** (contours), ou en **raster** (niveaux de gris) : l'image est
alors posée sur le canevas, liée à sa pièce, où le **tramage** se règle
(préréglage d'image, algorithme) comme pour toute image, et la découpe est
posée pile dessus.

## Aperçu

L'aperçu a un onglet **Plan** et un onglet **3D**. Le plan se zoome (molette,
boutons ou Ctrl++ / Ctrl+-), se déplace en glissant, et se recadre d'un
double-clic ; l'image raster y apparaît en filigrane sur les lettres. Il se
calcule en arrière-plan : la page ne fige pas pendant la frappe, et
« Calcul… » s'affiche en bas si le calcul dure. La fenêtre des générateurs
se met en **plein écran** avec le bouton ou F11.

Un réglage impossible (texte vide, trou trop grand…) s'affiche en rouge en
bas de la fenêtre, et **Importer** reste grisé jusqu'à la correction.
**Importer** dit combien de pièces seront posées. **Réinitialiser**, en bas
de la fenêtre, remet les réglages par défaut ; le texte, la police, les
fichiers du dessin et les calques restent.

## Polices et licences

Les polices fournies avec Laser Studio Pro (Rubik, Dancing Script) sont
sous licence SIL OFL 1.1 : vous pouvez graver et découper ce que vous en
tirez, y compris pour le vendre. Une police de votre système, votre fichier
SVG ou votre image relèvent de leur propre licence. Les motifs (étoiles,
cœurs, points, flocons) sont dessinés par le logiciel.
