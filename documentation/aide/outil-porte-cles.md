# Porte-clés

[‹ Retour aux outils](outils.md)

**Outils › Générateur de porte-clés…** Un prénom découpé sur une base qui
suit la forme des lettres, avec un anneau à gauche, à droite ou en haut.
Réglez la hauteur du texte (celle des majuscules, la lettre « H »),
l'espacement des lettres et la bordure. Case
cochée, tout ce que la bordure ne relie pas (point du i, accent, lettre ou
mot trop écarté pour une petite bordure ou de grands espaces) est rattaché
à la pièce par un pont, au plus court : rien ne tombe à la découpe. Avec
une image, la même case relie les morceaux détachés. L'anneau est
rapproché jusqu'à mordre la pièce elle-même (de la valeur de
**Chevauchement**), même quand une lettre penchée ou un îlot écarte le
bord du cadre : il ne flotte jamais à côté.

En haut de la fenêtre, le tableau liste les porte-clés à fabriquer : une
ligne par prénom (ou par image, avec la source **Image**), et dans la
colonne **Exemplaires**, combien en faire. **Ajouter** crée une ligne
(double-cliquez ou tapez pour écrire le prénom ; avec une image, choisissez
un ou plusieurs fichiers), **Retirer** enlève les lignes choisies.
**Coller une liste** ajoute les prénoms copiés ailleurs (tableur, texte),
un par ligne, et **Importer un CSV…** ceux d'une colonne d'un fichier
CSV. Les réglages en dessous (police, hauteur, bordure, mode, anneau…)
valent pour toutes les lignes. Prénoms et images restent dans deux listes
séparées : changer de source ne perd rien.

Avec un seul porte-clés, l'aperçu le montre seul. Dès qu'il y en a
plusieurs, il montre la planche entière, exemplaires compris, rangée
comme elle sera posée sur la feuille de l'imbrication (la taille du
plateau par défaut ; une pièce peut y être tournée d'un quart de tour
pour gagner de la place, jamais posée à l'envers). En bas de la fenêtre : le
nombre de porte-clés et la feuille ; le bouton dit ce qu'il fera, par exemple
**Poser 10 porte-clés**. Une pièce sans
place sur la feuille est signalée sur l'aperçu. **Écart**, dans la section
**Planche**, règle l'espace entre deux pièces. La vue **3D** montre la
plaque de la ligne choisie.

Les réglages sont rangés en sections : **Texte** (ou **Image** et
**Gravure** pour une image), **Plaque**, **Anneau**, **Planche** et
**Calques**. Un clic sur le titre d'une section la replie ou la déplie ;
la fenêtre s'en souvient à la prochaine ouverture. Planche et Calques sont
repliées au départ. Les réglages qu'on ajuste à l'œil (hauteur, espacement,
bordure, luminosité, contraste, seuil, lissage) ont un curseur à côté de
leur champ, et les deux diamètres de l'anneau sont sur la même ligne. Le
mode (gravé, 2 couches, lettres à coller) et la position de l'anneau se
choisissent d'un clic sur des boutons côte à côte ; l'infobulle de chaque
mode l'explique. **G** et **I**, à côté de la police : gras et italique.

Une valeur qui empêche de fabriquer la pièce (trou plus grand que
l'anneau, image illisible…) est encadrée en rouge, et sa section se
déplie si elle était repliée. L'aperçu garde la dernière pièce valide,
estompée, sous le message qui explique le problème, repris en rouge en bas
de la fenêtre ; **Importer** reste grisé et l'encadré disparaît dès que la
valeur redevient bonne.

Au-dessus de l'aperçu, des pastilles de couleur disent ce que montre
chaque tracé (découpe en rouge, gravure ou contour en bleu, lettres
découpées en vert, selon le mode). Les loupes, la molette ou Ctrl++ et
Ctrl+- zooment ; tirez l'aperçu pour vous déplacer, et **Cadrer** (ou un
double-clic) revient à la pièce entière. Sous l'aperçu : les dimensions de
la pièce (ou de la planche) ; en bas de la fenêtre : « Aperçu à jour ».

L'aperçu se calcule à part : la fenêtre répond pendant le calcul, et
« Calcul de l'aperçu… » s'affiche en bas de la fenêtre s'il dure.
**Importer** (ou **Poser 10 porte-clés**) reprend la pièce ou la planche
de l'aperçu, sans la recalculer.

**Réinitialiser**, en bas de la fenêtre, remet les tailles, la bordure,
l'anneau, la forme, la détection et le décalage par défaut ; le prénom,
l'image, la police et les calques restent.
