# Visite de l'interface

Laser Studio Pro tient dans une seule fenêtre. Tout le travail suit trois étapes, de gauche à droite :
**Préparer** le dessin, **Configurer** les calques et le matériau, **Graver**. Cette page fait le tour
de ce que vous voyez à l'écran.

![La fenêtre de Laser Studio Pro, étape Préparer : une photo tramée sur le plateau](images/screenshots/04-onglet-preparer.png)

## L'en-tête

La bande du haut reste la même sur toutes les étapes.

- **Les menus** **Fichier**, **Job**, **Outils** et **Aide** (**Alt+F**, **Alt+J**, **Alt+O**, **Alt+A**).
  Sur un petit écran, ils passent derrière le bouton **☰**.
- **Le badge LSP et le nom du projet**. Dessous, son état (« Pas encore enregistré ») et la taille du
  plateau de la machine choisie. Pour renommer le projet, changez simplement son nom ici.
- **Les étapes** **Préparer**, **Configurer** et **Graver**. Les outils ouverts depuis le menu **Outils**
  (gravure en relief, vectorisation d'image, séparation couleur / verre) ajoutent leur bouton à droite ;
  à partir de deux, ils sont réunis sous un seul bouton **Outils (N)**.
- **Une petite barre d'outils** : **Ouvrir un projet** et **Estimer** le temps de gravure, sans tout
  calculer. Un clic droit dessus la personnalise.
- **À droite** : le **plein écran** (F11) et la tasse qui ouvre la page de soutien du projet.

Dès qu'un graveur est connecté, l'en-tête montre aussi une **pastille d'état** (Connecté, En gravure,
Alarme…) et le bouton rouge **ARRÊT D'URGENCE** (**F9**), toujours visible. Pendant une gravure, un bouton
**Pause** apparaît à côté ; chaque gravure lancée a son propre onglet, à côté des étapes.

## Préparer : le dessin

C'est l'éditeur, montré ci-dessus.

- **Au-dessus du canevas** : **Générateurs** (les [outils](aide/outils.md) qui fabriquent boîtes, puzzles,
  porte-clés…), annuler et refaire, **Disposer** (dupliquer en série, imbrication automatique…).
  Quand un objet est choisi, la barre montre ses propres boutons. À droite restent le **zoom**,
  l'interrupteur **Vue laser** (le trajet réel du laser sur le dessin), la liste **Matériau** et le menu
  **Affichage** (fond caméra, accroche).
- **À gauche**, les outils de dessin : sélection, nœuds, ligne, texte, tracé, formes, mesure,
  ciseaux… Survolez un bouton : son infobulle donne son nom et son raccourci.
- **Au centre**, le **canevas** : le plateau de votre machine, à l'échelle, avec ses règles en
  millimètres. Glissez-y une photo, un SVG ou un DXF, ou partez d'un modèle.
- **À droite**, la liste des **Objets** (visibilité, verrou, calque de chacun) et, quand un objet est
  choisi, ses propriétés : taille, position, réglages de l'image… **Ctrl+B** replie cette colonne.
- **En bas**, la barre d'état : l'aide de l'outil actif, le **temps estimé** et l'état du graveur.

Voir [Graver ou découper en vectoriel](aide/graver-decouper-vectoriel.md) et
[Graver une image](aide/graver-une-image.md).

## Configurer : les calques et le matériau

![L'étape Configurer](images/screenshots/05-onglet-configurer.png)

Le **profil matériau** en haut, la liste des **calques** (Gravure, Découpe, Marquage…) avec leur mode,
leur puissance, leur vitesse et leurs passes, et à droite les autres réglages du calque choisi. Voir
[L'étape Configurer](reference/configurer.md).

## Graver : l'aperçu et le graveur

![L'étape Graver](images/screenshots/06-onglet-graver.png)

Au centre, l'**aperçu** du trajet du laser. À droite, le bloc **Lancement** (un seul bouton qui dit la
suite : Connecter, Origine, Cadrer, Lancer), l'affichage, la position du travail sur le plateau et le
temps estimé. En bas, le **panneau du graveur** : connexion, déplacements manuels, actions de job,
console, file d'attente. Voir [L'étape Graver](reference/graver.md).

## Les fenêtres à connaître

- **Premiers pas** (au premier démarrage, et **Aide › Premiers pas…**) : choisir sa machine, se
  connecter, faire un homing, essayer un cadrage.

    ![La fenêtre Premiers pas](images/screenshots/23-boite-premiers-pas.png)

- **Fichier › Paramètres…** : la machine, GRBL, les macros, la caméra, le Compagnon, la langue et le
  thème, l'alimentation, la barre d'outils. Voir [Les paramètres](reference/parametres.md).
- **Aide › À propos et soutien…** : e-mail du support, communauté WhatsApp, page de soutien. Voir
  [Obtenir de l'aide](obtenir-de-l-aide.md).
- **Aide › Journal de diagnostic…** : ce qu'il faut joindre à une demande d'aide.

## Trouver une commande

Vous ne savez plus où est une commande ? Appuyez sur **F3** (ou **Ctrl+Maj+P**) et tapez quelques
lettres de son nom, sans vous soucier des accents : la liste dit où elle se trouve et donne son
raccourci. Les principaux raccourcis sont dans [Raccourcis clavier](guide/raccourcis.md).

## Sur un petit écran

Sur un écran de moins de 900 pixels de haut (un portable 15 pouces réglé à 125 ou 150 %, par exemple),
l'interface se resserre d'elle-même : menus derrière **☰**, champs plus compacts, boutons de la barre
d'édition en icônes seules, panneau du graveur replié tant qu'il ne sert pas. **Ctrl+B** (colonne de
droite) et **Ctrl+J** (panneau du bas) donnent encore plus de place au dessin.
