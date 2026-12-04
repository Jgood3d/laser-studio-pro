## [3.0.2] — 2026-12-04

Laser Studio Pro 3.0.2 arrive avec **Laser Studio Compagnon**, la gravure sur plusieurs graveuses à la fois et deux nouveaux générateurs.

### Nouveautés
- **Laser Studio Compagnon** : un petit ordinateur (Raspberry Pi ou PC) branché au graveur reçoit les gravures par le réseau et les fait lui-même. On peut fermer Laser Studio pendant la gravure. Ses graveuses et ses caméras s'utilisent depuis Laser Studio comme si elles étaient branchées au poste, et il a sa propre page web. Le paquet `laser-studio-compagnon` est joint à cette version.
- **Graveuses en parallèle** : chaque gravure a son propre onglet de suivi. Pendant qu'une graveuse travaille, on prépare et on lance le job suivant sur une autre. Les gravures en cours sur un Compagnon sont retrouvées au démarrage de Laser Studio.
- **Graver et découper pièce par pièce** (fenêtre « Dupliquer en série ») : chaque pièce est gravée puis découpée avant de passer à la suivante. Une interruption ne fait perdre que la pièce en cours, plus la planche entière.
- Bouton **Centre de la gravure** : le laser s'allume à faible puissance au centre de la gravure, pour repérer le milieu d'une médaille ronde, par exemple.
- Générateur **Guirlande / Prénom** : lettres à suspendre ou prénom à poser sur un socle, avec des dessins ou une image dans les lettres.
- Générateur **Dessous de verre** : rond ou carré, bordures décoratives, texte et image, planche de plusieurs exemplaires.
- **Vue caméra en direct**, dans une fenêtre à part qui peut rester ouverte pendant la gravure.

### Modifications
- Les générateurs utilisent la police **Rubik** par défaut, fournie avec Laser Studio : une même pièce sort pareille sur tous les systèmes.

### Corrections
- Après « Placer l'origine ici », le point de la tête sur l'aperçu 2D revient bien en 0:0.
- Dessous de verre : gravure vectorielle d'une image, bordures du carré arrondi, rangement des planches et avertissements corrigés.

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
