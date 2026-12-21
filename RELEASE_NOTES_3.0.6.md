## [3.0.6] — 2026-12-20

Laser Studio Pro 3.0.6 se connecte de nouveau aux **graveurs sans axe Z** comme la Longer Ray5, renforce l'**arrêt d'urgence**, et simplifie le lancement : dans « Graver », **un seul bouton dit la suite**.

### Nouveautés
- **Bloc de lancement dans « Graver »** : un seul bouton mène de Connecter à Origine, Calculer, Cadrer puis Lancer, et sert ensuite à mettre en pause ou à reprendre. « Passer l'origine » et « Lancer sans cadrer » restent possibles.
- **Reprise d'une gravure interrompue** : après une alarme, un arrêt d'urgence ou une coupure, le bloc guide jusqu'à « Reprendre le job ». Cela marche aussi pour une gravure lancée sur un Compagnon, et depuis l'onglet de suivi.
- **État du graveur dans l'en-tête** : connecté, en gravure avec le pourcentage, en pause, en alarme…
- **Rechercher une action par son nom** : **F3** ou **Ctrl + Maj + P**, puis quelques lettres. La liste donne l'endroit et le raccourci de chaque action.
- **Nouveau projet** (Ctrl + N) et **Enregistrer le projet sous…** (Ctrl + Maj + S).
- **Ciseaux** (S) dans l'éditeur vectoriel : un clic coupe un tracé, Maj + clic retire un segment entier.
- **Édition des nœuds au clavier, comme dans Blender** : G déplace, S rapproche ou éloigne, R tourne, M fusionne, Ctrl + X dissout. Les nœuds d'un objet s'éditent sans dégrouper.
- **Couper, dégrouper et voir tout le plateau au clavier** : Ctrl + X, Ctrl + Maj + G et Ctrl + 0.
- **Bibliothèque** : horloge personnalisable, banc coffre, boîte lumineuse LED à texte découpé, support bloc-note et stylo. Certains modèles ont des dimensions réglables ou une zone pour graver votre image, que vous cadrez à la souris. La fiche d'un modèle s'ouvre en plein écran.

### Modifications
- **Arrêt d'urgence dans l'en-tête** : le bouton rouge est visible sur toutes les pages dès qu'un graveur est connecté.
- **Union, Différence, Intersection et Exclusion donnent un seul tracé**. Avec Maj + clic, on obtient le groupe modifiable d'avant.
- **Import SVG : le blanc posé sur une gravure la creuse**, comme à l'écran.
- **Le Compagnon vérifie chaque reprise** : si la position a été perdue, il demande une nouvelle prise d'origine.
- **Les problèmes du calcul s'affichent dans le bloc de lancement**, sans fenêtre qui surgit.
- **Groupe ouvert plus clair** : le reste du dessin est estompé. L'accroche à la grille rejoint le menu Accroche.

### Corrections
- **Graveurs sans axe Z (Longer Ray5…)** : la connexion tient. Laser Studio Pro les croyait muets juste après la connexion.
- **Après un arrêt d'urgence, plus rien ne part au graveur**, et pendant une prise d'origine par USB l'arrêt agit en une seconde environ.
- **Les journaux ne contiennent plus de données personnelles** : mot de passe et nom du Wi-Fi, adresses IP et MAC, nom d'utilisateur. Ceux des versions précédentes peuvent les contenir : ne les publiez pas.
- **Grands dessins et photos** : beaucoup moins d'attentes pour choisir, grouper, unir, glisser ou enregistrer.
- **Import SVG plus fidèle** : textes sur plusieurs lignes, espacement des lettres, traits épais des icônes.
- **Un travail non enregistré ne se perd plus en ouvrant un projet** : l'application propose de l'enregistrer.
- **Regarder les nœuds d'une forme ou d'un texte ne les change plus en tracé**, et un groupe ouvert se referme toujours.
- **Petits écrans** : la page « Graver » défile et l'accueil n'est plus coupé.

**Laser Studio Compagnon passe en version 1.0.0** : si vous en utilisez un, mettez-le à jour aussi pour profiter de l'arrêt d'urgence renforcé et de la reprise vérifiée.

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
