# Boule de Noël

[‹ Retour aux outils](outils.md)

**Outils › Boule de Noël…** Une boule ajourée à suspendre au sapin, avec un
prénom et un motif : flocons, étoiles, sapins, Père Noël, bonhomme de
neige, cadeaux, houx, cloche, bougie, guirlande… Une liste de prénoms donne
une boule par prénom. L'aperçu a un onglet **Plan**, qui montre les contours
réellement découpés (la molette zoome), et un onglet **3D**.

Les réglages sont rangés en rubriques, celles de cette page. Un réglage sans
effet est caché : le filet n'apparaît que pour un prénom gravé, le nombre et
la taille des motifs que si un motif est choisi, le trou que si la boule a
une accroche.

## Partir d'un modèle

Le bandeau du haut montre les modèles dessinés avec votre prénom et votre
police. Un clic sur un modèle en recopie les réglages (motif, disposition,
bande, remplissage…) ; le prénom, la police, les dimensions et les calques
restent les vôtres, et tout reste modifiable ensuite. Le modèle dont la page
a exactement les réglages reste sélectionné.

## Prénom

- **Prénoms** : un prénom par ligne, une boule par prénom (100 au plus).
  **Importer un CSV…** remplit la liste depuis un tableur.
- **Police**, **Gras**, **Italique** : toutes les polices du système. Les
  polices fournies avec le logiciel (Rubik, Dancing Script) sont sous licence
  SIL OFL : vous pouvez graver et vendre vos boules ; une police du système
  garde sa propre licence. Un caractère que la police ne sait pas dessiner
  (un émoji, par exemple) est signalé sous le prénom : il manquerait à la
  découpe.
- **Le prénom est** :
    - **Découpé** : les lettres sont découpées dans le bois et soudées à
      l'anneau, la boule est ajourée ;
    - **Gravé** : le prénom est gravé sur une bande pleine qui traverse la
      boule, avec un filet gravé autour si vous le cochez.
- **Lettres tenues par** (prénom découpé) : **une barre** sous les lettres,
  **deux barres** (dessous et dessus), ou **l'anneau seul**, pour une police
  cursive large qui touche l'anneau des deux côtés.
- **Relier les points et les accents** (cochée par défaut) : le point d'un i
  ou d'un j, un accent, un tréma, un trait d'union ou une lettre qui ne
  touche rien seraient des morceaux à part, qui tomberaient à la découpe. Ils
  sont reliés au reste par des **ponts** de 1,5 mm, dessinés **en vert** dans
  l'aperçu. Case décochée, ce qui tombera est dessiné **en ambre** et un
  avertissement propose les trois sorties : relier, deux barres ou graver.
- **Hauteur des lettres** : c'est la hauteur des **majuscules** (la lettre
  « H »), comme dans les autres outils à texte ; en automatique, le prénom
  remplit la place libre. **Position verticale** : la hauteur du prénom par
  rapport au centre de la boule.

Un prénom long devient petit : sous **4 mm** de haut, des lettres découpées
sont trop fines pour tenir ; sous **3 mm**, des lettres gravées se lisent
mal. Un avertissement le dit, sans bloquer l'import : agrandissez la boule,
raccourcissez le prénom ou gravez-le. Un prénom de plus de 40 caractères est
refusé.

## Boule

- **Diamètre** : de 30 à 400 mm. **Anneau** : la largeur du cercle de bois,
  jusqu'au quart du diamètre (le champ s'arrête là).
- **Accroche** : un anneau, un bouchon, un capuchon, ou aucune. La paroi
  autour du trou de la ficelle fait au moins 1,8 mm, et 3 % du diamètre sur
  une grande boule, plus lourde.
- **Silhouette** : la boule seule ou avec des bois de renne.

## Motif

Le motif, sa disposition (suspendus à l'anneau, en haut et en bas, en haut
ou en bas), son style, le nombre de motifs et leur taille. **Écart à
l'anneau** les rapproche du centre ; **Suspente** règle la largeur du fil
qui relie un motif suspendu à l'anneau (automatique par défaut). Les étoiles
et le flocon « Étoile » sont tenus par leur corps, pas par une pointe, et
aucune attache ne descend sous 1,2 mm.

## Remplissage

Rayures, treillis, tricot, vagues ou feuilles au-dessus et au-dessous du
prénom, avec le pas du motif.

## Calques et feuille

Le calque de découpe, le calque de gravure (prénom gravé) et la taille de la
feuille de matière.

## Série de prénoms

Avec plusieurs prénoms, une liste montre l'**état** de chacun : ✓, le
nombre de ponts ajoutés, ou ce qui ne va pas (morceau qui tomberait, lettres
trop petites, caractère absent, prénom trop long). Cliquez sur un prénom
pour voir sa boule dans l'aperçu. Le bas de la fenêtre annonce le nombre de
boules et de feuilles ; les boules se calculent pendant que vous tapez,
l'import ne fait plus que les poser.

Les boules sont rangées en grille sur des feuilles de la taille choisie,
posées côte à côte. Si la série en prend plus d'une, les boules sont
sélectionnées après l'import et le message propose **Imbrication auto**
pour les ranger au plus serré.

## Sur le canevas

Chaque boule est **un groupe** : son contour, ses intérieurs et sa gravure
se déplacent d'un clic (double-clic pour entrer dans le groupe). Les contours
vont sur le calque de découpe, le prénom gravé et son filet sur le calque de
gravure.

**Réinitialiser**, en bas de la fenêtre, remet les dimensions, l'accroche,
les motifs, le prénom découpé, les ponts et le remplissage par défaut ; les
prénoms, la police, les calques et la feuille sont conservés. Un réglage
impossible (anneau trop large pour le diamètre…) est dit en rouge au même
endroit, et **Importer** reste grisé jusqu'à la correction.
