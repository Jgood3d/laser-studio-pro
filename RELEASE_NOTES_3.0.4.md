## [3.0.4] — 2026-12-14

Laser Studio Pro 3.0.4 corrige le **démarrage sous macOS** et la **connexion aux graveurs lents à répondre** (Longer Ray5…), et apporte un **éditeur vectoriel largement refondu** : images sur le canevas, nouvelles formes, nœuds comme dans Inkscape, croquis paramétrique.

### Nouveautés
- **Les images se placent sur le canevas de l'éditeur vectoriel**, avec leurs réglages de gravure, à côté des formes et des textes. Une image copiée ailleurs se colle par **Ctrl + V**.
- **Nouvelles formes et façons de tracer** : Trait, courbe de Bézier, polygone, étoile, rectangle en trois points, arc, spirale, trous de vis, avec un aperçu et les cotes tapées au clavier pendant le tracé.
- **Accroche, règles et guides** : aux extrémités, milieux, centres et intersections, alignement avec les autres objets, guides inclinés, grilles isométrique et polaire.
- **Cadre de transformation sur le canevas** (taille, rotation, inclinaison), **Transformer…** chiffré, alignement et répartition plus fins.
- **Édition des nœuds comme dans Inkscape** : poignées de courbe, types de nœud, plusieurs nœuds à la fois, segments à déplacer, supprimer, dissoudre ou diviser, position des nœuds tapée dans les propriétés, accroche en les glissant.
- **Croquis paramétrique** : des traits liés par des règles (horizontal, parallèle, même longueur, au milieu…) et des cotes, éventuellement calculées à partir de paramètres nommés ; changer une valeur recalcule tout le dessin.
- **Retouches de tracé** : simplifier, lisser, décaler, souder, couper avec un trait, percer, opérations booléennes et outil Modifier, ponts de pochoir, texte variable (date, numéro d'exemplaire).
- **Bibliothèque** : étiquette cadeau avec décor au choix, boule de Noël au prénom découpé, huit modèles maison, naissance et cadres photo.
- **Gravure en relief** : contraste étiré, courbe de profondeur mesurée, découpe autour du relief, matrice « Relief affiné », temps estimé.
- **Journal de diagnostic** (Aide › Journal de diagnostic) : lancement et connexion au graveur, à copier pour nous l'envoyer en cas de souci. La **vitesse de connexion** se choisit à côté du port.
- **Laser Studio Compagnon** s'éteint ou redémarre à distance, et s'installe aussi sous Fedora et RHEL 10.

### Modifications
- **Les onglets suivent les étapes du travail** : Préparer, Configurer, Graver ; un nouvel en-tête montre le nom du projet.
- **Les projets ont leur extension, `.lsp`**, et s'ouvrent d'un double-clic. **Ctrl + S** enregistre sans question ; pour renommer un projet, changez son nom en haut de la fenêtre. Les anciens projets `.json` s'ouvrent toujours.
- **Mêmes touches dans tous les outils de l'éditeur** (Maj contraint, Alt part du centre, Ctrl coupe l'accroche), une barre d'outils réordonnée et un **clic droit qui ne propose que ce qui s'applique** à ce qui est cliqué.
- **La bibliothèque s'ouvre tout de suite** : ses vignettes sont préparées en arrière-plan.
- **Une seule fenêtre « À propos et soutien »** dans le menu Aide.

### Corrections
- **macOS** : l'application démarre de nouveau, avec Stencil Studio.
- **Connexion au graveur** : la carte n'est plus redémarrée à l'ouverture du port, et le logiciel attend la réponse de la machine (10 secondes au plus) au lieu d'une attente fixe. Les cartes ESP32, comme celle de la Longer Ray5, se connectent mieux.
- **Éditeur vectoriel** : un plantage en édition des nœuds, la molette qui zoome sous la souris, des courbes gardées à l'import SVG et après une union, plus de trou gravé là où un objet se recouvre lui-même.
- **Temps estimé** juste pour les images du canevas, aperçus fidèles à la matière choisie, réglages de la gravure en relief enregistrés dans le projet.

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
