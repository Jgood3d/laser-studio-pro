## [3.0.7] — 2026-12-23

Laser Studio Pro 3.0.7, la version de Noël, **calcule le G-Code tout seul**, allège l'éditeur avec une **barre qui suit l'objet choisi**, refait le **porte-clés**, le **puzzle** et la **fenêtre des générateurs**, et arrive avec un **site de documentation** tout neuf.

### Nouveautés
- **Le G-Code se calcule tout seul** à l'ouverture de « Graver » puis après chaque changement. Annuler l'arrête et garde le G-Code d'avant ; une grande photo attend un clic sur « Calculer l'aperçu », avec sa durée estimée.
- **Nouveau site de documentation** : installation, guide de démarrage, aide détaillée, outils et Compagnon au même endroit, avec une recherche, sur ordinateur comme sur téléphone.
- **Couleurs de chaque matériau** : le bouton « Couleurs… » de Configurer change la couleur de la matière et de la gravure dans l'aperçu, profils fournis compris (un acrylique blanc ou rouge, par exemple).
- **Préparer** : bouton **Cadrer** (touche 4) pour voir toutes les pièces, **Convertir en tracé** pour un texte, et **Ctrl + )** / **Ctrl + (** pour agrandir ou rétrécir le contour d'un objet, comme la base d'un porte-clés.
- **« Découper autour… »** : un contour de découpe autour d'un objet ou d'une image, à la marge choisie.
- **Gravure remplie « objet par objet »** : les objets éloignés sont gravés l'un après l'autre, sans traverser le plateau à chaque ligne.
- **Puzzle sur une photo** : la photo se choisit dans le générateur, le puzzle se cale dessus, et les deux arrivent ensemble sur le canevas.
- **Fond caméra** : actualisation d'un clic (**F4**), et réglages de l'épaisseur de l'objet et du décalage.
- **Alignement caméra** : graver le tag ou son contour, pour le bois et les matières qui noircissent.
- **Bibliothèque** : arbre de vie à prénoms, horloge personnalisable en 200, 220 ou 250 mm avec un décor intérieur.

### Modifications
- **Préparer plus léger** : la barre d'édition passe en haut du canevas et ne montre que ce qui sert pour l'objet choisi ; le clic droit tient en huit lignes ; la barre d'outils, réduite, rejoint l'en-tête.
- **Un accueil plus simple** sur un canevas vide : importer, dessiner ou partir d'un modèle, et les quatre derniers projets.
- **« Configurer »** : sept colonnes dans la liste des calques, le reste dans un volet qui suit le calque choisi.
- **Un seul matériau**, choisi dans Préparer ou dans Configurer ; « Graver » montre ses couleurs.
- **Fenêtre des générateurs refaite** : outils rangés et décrits, mêmes boutons pour tous, une page d'aide par outil. Elle s'ouvre jusqu'à quatre fois plus vite et garde vos réglages, même après Annuler et d'un lancement à l'autre.
- **Porte-clés refait** : une liste des porte-clés à fabriquer avec l'aperçu de toute la planche, des réglages rangés en sections, un aperçu calculé en quelques centièmes de seconde.
- **Puzzle** : l'aperçu montre le vrai puzzle, il ne change plus d'un import à l'autre, et la fenêtre est plus simple à régler.
- **Un G-Code périmé ou en cours de calcul ne part plus du tout**, quel que soit le chemin (bouton, F8, file d'attente, Compagnon).
- **Pause et Reprendre de l'en-tête agissent sur toutes les gravures** ; chaque gravure a son onglet de suivi.
- **L'interface vouvoie partout**, et chaque usage a son icône.

### Corrections
- **F7 et F8** mettent de nouveau en pause et reprennent la gravure.
- **Un réglage changé après l'arrêt d'une gravure est bien pris en compte** au lancement suivant.
- **L'aperçu d'une photo tramée garde ses nuances** au lieu de paraître presque toute brûlée.
- **Les tags de calibration de la caméra arrivent de nouveau dans l'éditeur.**
- **Les listes déroulantes montrent de nouveau leur flèche**, et les listes de polices écrivent chaque police dans sa police.
- **L'export SVG garde les groupes.**
- **Porte-clés** : l'anneau touche toujours la pièce, et les lettres trop écartées restent attachées.
- **Photos, gros G-Code et grands tracés plus rapides**, démarrage plus court.
- **Windows** : la console n'affiche plus d'avertissements de polices au démarrage.

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
