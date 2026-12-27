## [3.0.8] — 2026-12-27

Laser Studio Pro 3.0.8 **ne se ferme plus sur une erreur inattendue**, **répartit un dessin trop grand sur plusieurs plateaux**, ajoute le **code QR** et la **conversion en tracé de toutes les formes** à l'éditeur, refait la **boîte**, la **boule de Noël**, la **guirlande** et le **dessous de verre**, intègre **Stencil Studio** aux outils, et traduit **toute la documentation** en anglais, en allemand et en espagnol. L'installation est aussi **plus légère** d'environ 250 Mo.

### Nouveautés
- **Un dessin plus grand que le plateau se grave sur plusieurs plateaux** : l'éditeur propose de répartir les pièces d'un modèle, d'une boîte ou d'un SVG trop grand, une barre passe d'un plateau à l'autre, et la file d'attente attend le changement de matière entre deux plateaux.
- **Filet anti-plantage** : une erreur inattendue ne ferme plus le logiciel. Une fenêtre propose de copier le rapport (sans données personnelles) et d'ouvrir le journal ; une fermeture brutale est signalée au lancement suivant.
- **Code QR** (menu Outils) : un lien, un texte ou les accès d'un réseau Wi-Fi deviennent un objet prêt à graver, avec un avertissement si les modules sont trop petits et une relecture comme par un téléphone. « Inverser » sert pour les matières que la gravure éclaircit (ardoise, métal anodisé).
- **Convertir en tracé** pour tout objet : rectangle, ellipse, polygone, étoile, croquis, groupe et texte, avec **Ctrl+Maj+C**. L'objet garde sa place, sa taille et son calque.
- **Un objet se saisit en cliquant à l'intérieur de son contour**, plus seulement sur son trait.
- **Stencil Studio rejoint les outils**, dans une nouvelle version intégrée au logiciel : relief en couches, ponts, caisson, réglages enregistrés, recherche dans les réglages.
- **Gravure d'image** : nouveau filtre **Fusain**, et une liste **Format** (1:1, 4:3, 16:9…) pour recadrer.
- **Fond caméra** : une correction mémorisée pour chaque épaisseur de pièce, de 1 à 20 mm.
- **Bibliothèque** : un marque-page personnalisable en dix formes (image, prénom, message), un bac de rangement à façade basse, réglable, recherche par mots, tri, jeu des fentes réglable pour les assemblages, options et notices de montage traduites.
- **La colonne de droite se replie** (Ctrl+B) pour laisser toute la largeur au dessin.
- **Compagnon** : l'alimentation du Raspberry Pi est surveillée, avec une alerte en cas de sous-tension.
- **Documentation** : tout le site en anglais, en allemand et en espagnol, de nouvelles pages (caméra, macros, graveuses en parallèle, série CSV, gabarit, glossaire, mise à jour…), et une référence du code pour les développeurs.
- **Vidéos de présentation** : Aide › Vidéos (YouTube) ouvre la chaîne Laser Studio Pro, et la vidéo de prise en main se regarde depuis la documentation.
- **Un dossier de réglages à part** (`--config-dir`), pour essayer une version ou faire une démonstration sans toucher à ses réglages.

### Modifications
- **Stencil Studio n'existe plus qu'en fenêtre Qt** : l'ancienne version web et le navigateur embarqué sont retirés, ce qui allège l'installation d'environ 250 Mo.
- **Le README principal est en anglais**, avec sa version française dans `README_FR.md`.
- **Boîte, boule de Noël, guirlande et dessous de verre refaits** sur le modèle du puzzle et du porte-clés : réglages rangés, alertes qui proposent la correction, aperçu de la planche, calcul sans figer la fenêtre.
- **Menu Outils** : les générateurs sont rangés dans un sous-menu **Générateurs**.
- **L'aide s'ouvre sur le site de la documentation**, dans la langue du logiciel.
- **Une gravure terminée le dit**, et libère la graveuse d'un clic.
- **Plus de place pour le dessin sur un petit écran.**
- **La hauteur du texte est celle des majuscules**, dans tous les outils à texte.
- **Séparation couleur / verre** : l'onglet prend l'allure des outils.

### Corrections
- **L'application ne plante plus en se fermant**, ni quand on ferme une fenêtre d'outil pendant le calcul de son aperçu.
- **Les réglages du fond caméra et la caméra choisie sont bien mémorisés.**
- **Sur un portable réglé à 125 ou 150 %, tout reste dans l'écran**, et Alt + lettre ouvre les menus.
- **F1 ouvre la bonne page d'aide**, et les boutons des boîtes de dialogue sont traduits.
- **Boîte** : la hauteur utile saisie est respectée, et les coins de la charnière vivante sont arrondis.
- **Boule de Noël, guirlande et dessous de verre** : plus rien ne tombe ni ne casse à la découpe.
- **Stencil Studio** : le relief en couches respecte les couleurs dominantes et l'ordre des plaques se change, la gravure d'un pochoir en couches reste en place avec l'œillet, et le calcul est plus rapide.
- **« Afficher l'originale »** montre de nouveau l'effet des réglages de la photo.
- **Une file d'attente envoyée au Compagnon ne reste plus bloquée** sur un job très court.
- **Survoler un calque ne le choisit plus.**
- **Un émoji que l'ordinateur ne sait pas dessiner** n'est plus gravé en petit rectangle vide dans le texte des outils.
- **Dans une interface en anglais, allemand ou espagnol**, les noms des formes et la description de la sélection ne restent plus en français.
- **Bibliothèque** : les modèles tirés de fichiers DXF citent leur auteur, Julien (Jgood3d).

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
