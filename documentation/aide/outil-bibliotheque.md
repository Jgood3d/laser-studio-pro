# Bibliothèque de modèles

[‹ Retour aux outils](outils.md)

**Outils › Bibliothèque…**
(ou le bouton du canevas vide) : la première page de la fenêtre
des générateurs. Des modèles prêts à graver, rangés par catégorie : médailles,
porte-clefs, totems, boules de Noël, bureau…

## Trouver un modèle

- **Rechercher** : tapez un ou plusieurs mots (« boule prénom ») ; chaque mot
  est cherché dans le titre, la description, les mots-clés et la catégorie,
  sans tenir compte des accents.
- **Catégories** : chacune affiche le nombre de modèles trouvés ; une catégorie
  sans résultat est grisée. Quand rien ne correspond, **Effacer la recherche**
  remet tous les modèles.
- **Tri** : les plus récents d'abord, ou par nom.
- **Dessins** : la bibliothèque contient des objets à fabriquer (boîtes, lampes,
  meubles…) et de simples dessins à graver (animaux, fleurs, monuments…).
  Décochez cette case pour ne garder que les objets ; les catégories qui ne
  contiennent que des dessins disparaissent alors de la liste.
- Sous chaque vignette, « Réglable » signale un modèle dont les dimensions se
  règlent, « Photo » un modèle accompagné d'une photo. Pour un assemblage
  (lampe, banc, boîte lumineuse…), la vignette est la photo de la pièce montée.

## La fiche du modèle

Un double-clic, **Entrée** ou **Détails…** ouvre la fiche dans la même page ;
**‹ Tous les modèles** (ou Alt+Gauche) revient à la grille. À gauche, les
réglages, rangés en sections que vous pouvez replier :

- **Modèle** : les options (forme, motif…) ;
- **Matière** : l'épaisseur du bois (de 2,5 à 6 mm pour tous les assemblages)
  et le **jeu des fentes** (0,1 mm par défaut) ajouté à l'épaisseur dans chaque
  fente. Mesurez votre planche ; si l'assemblage est trop serré, augmentez le
  jeu. Il est retenu d'un modèle à l'autre ;
- **Dimensions**, **Décor**, **Prénoms** pour les modèles réglables ;
- **Textes** : contenu, police et taille de chaque texte ;
- **Images** : quand le modèle réserve une zone pour une image (l'horloge, par
  exemple), cliquez sur **Choisir une image…**, puis cadrez-la : faites-la
  glisser, zoomez à la molette ou au curseur, double-clic pour recentrer. Seule
  la partie visible dans la zone est gravée, à l'intérieur de sa forme.

À droite, l'aperçu suit vos choix ; il se calcule sans bloquer la fenêtre.
Dessous : la taille de ce qui sera importé et le nombre de pièces. Les onglets
montrent aussi la **Photo** de la pièce réalisée, le **Fichier SVG** et la **Licence** : auteurs,
licence (ce qu'elle vous permet), origine, crédits et notice de montage. Si le
modèle est plus grand que le plateau de votre graveur, un avertissement le dit
(ou indique qu'il tient une fois tourné) : l'import reste possible.

Si le modèle dépasse du plateau, l'import propose de **répartir ses pièces sur
plusieurs plateaux** (ou de les ranger sur un seul si cela suffit). Chaque
pièce reste entière, avec ses trous et ses gravures. Au-dessus du canevas, la
barre **Plateau** passe de l'un à l'autre, en ajoute (**+**) ou en retire
(**−**). **Graver** ne concerne que le plateau affiché ; **Tout mettre en file
d'attente** les calcule tous et les ajoute à la file, qui attend entre deux
plateaux que vous ayez changé la matière. Pour un dessin déjà dans l'éditeur :
**Disposer › Répartir sur plusieurs plateaux…**.

**Importer** place le modèle dans l'éditeur, avec les réglages de la fiche ;
depuis la grille, il est importé avec ses réglages par défaut.
**Réinitialiser** remet les réglages par défaut du modèle (dans la fiche) ou
efface la recherche (dans la grille). La fenêtre retient la catégorie, la
recherche, le tri, la case **Dessins** et le dernier modèle ouvert.

## Recevoir les nouveaux modèles { #mettre-a-jour }

**Mettre à jour…**, sous la grille, télécharge la dernière bibliothèque sans changer la version de Laser
Studio Pro. La fenêtre indique la bibliothèque utilisée (d'origine ou téléchargée, avec son canal et sa
date). Choisissez un canal, puis **Télécharger** :

- **Stable** : les modèles terminés ;
- **Développement** : des modèles **en préparation**. Ils peuvent encore changer : faites un essai sur une
  chute.

Le téléchargement (quelques mégaoctets) s'annule à tout moment. Les modèles apparaissent aussitôt dans la
grille. Le fichier reçu est vérifié avant d'être utilisé : en cas de coupure ou d'erreur, votre bibliothèque
reste comme elle était.

- La bibliothèque téléchargée **remplace** celle livrée avec le logiciel : un modèle retiré ou renommé
  disparaît donc de la grille. **Revenir à la bibliothèque d'origine** l'efface et reprend celle du logiciel.
- Vos projets ne changent pas : un modèle déjà importé y reste tel quel. Vos propres modèles, ajoutés dans
  un dossier `resources/library/` à côté du programme, sont gardés ; si l'un porte le même nom qu'un modèle
  téléchargé, c'est le vôtre qui est affiché.
- Quand vous installez une version de Laser Studio Pro plus récente que la bibliothèque téléchargée, le
  logiciel reprend la sienne.
- **Demande une version plus récente de Laser Studio Pro** : ce modèle utilise une fonction que votre version
  n'a pas. Vous pouvez le regarder, mais pas l'importer.
- **Ce modèle contient une erreur** : sa description est fausse, il ne peut pas être importé. Les autres modèles
  fonctionnent normalement ; une mise à jour de la bibliothèque peut le corriger.

Quand la bibliothèque stable a de nouveaux modèles, un message l'indique en haut de la grille, avec le bouton
**Mettre à jour…**. La croix le ferme jusqu'à la prochaine nouveauté. Laser Studio Pro pose la question à GitHub
une fois par jour au plus ; rien n'est téléchargé avant que vous cliquiez sur **Télécharger**. Pour ne plus être
prévenu : **Fichier › Paramètres… › Langue et thème**.

Pour ajouter vos propres modèles, voir
[Modèles de la bibliothèque](https://jgood3d.github.io/laser-studio-pro/contribuer/modeles-bibliotheque/).

La fenêtre des générateurs, ses boutons et ses raccourcis sont décrits dans
[Les outils](outils.md).
