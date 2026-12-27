---
titre: Paramètres avancés et *surbalayage*
sous-titre: GRBL, graveur, caméra, alimentation · Laser Studio Pro
langue: fr
simulation: 20
style: cadre
---

# Paramètres avancés et surbalayage

La fenêtre Paramètres en détail : la taille du spot, la configuration GRBL (commande laser, S max, puissance du
cadrage, compte à rebours, surbalayage, décalage des lignes retour, axe rotatif, réglages $$), la caméra et
l'alimentation. Puis le surbalayage sur un calque de gravure et ce qu'il change dans l'aperçu.

Durée estimée : 3 min 30 s.

## ouverture : Paramètres avancés et *surbalayage*

> Régler la machine une fois pour toutes
voix: Passons aux paramètres avancés.
voix: Ils se règlent une fois pour toutes.
- image ../../docs/screenshots/11-page-configuration-grbl.png

## 1. Le graveur

> Fichier › Paramètres… : profils de machine, dimensions du plateau, taille du spot
voix: Dans le menu Fichier, Paramètres.
voix: On y décrit le graveur : taille du plateau, taille du point laser.

- cliquer menu « Fichier » › « Paramètres… »
- pause 1 s
- zoomer sur « Caractéristiques du laser »
- pause 3 s
- dézoomer

## 2. Le catalogue des machines

> « Depuis le catalogue… » remplit tout d'après le modèle de votre graveur
voix: Le plus simple : choisir votre graveur dans le catalogue.
voix: Tout se remplit tout seul.

- encadrer « Depuis le catalogue… »
- pause 2 s

## 3. La configuration GRBL

> Commande laser M4 (dynamique) ou M3 (fixe), valeur S maximale ($30), puissance du cadrage
voix: La configuration GRBL règle la commande du laser et sa puissance maximale.

- cliquer « Configuration GRBL »
- pause 1 s
- zoomer sur « Commande laser : »
- pause 3 s
- dézoomer

## 4. Le compte à rebours

> Quelques secondes, avec un bip, entre la confirmation et le début de la gravure
voix: Un compte à rebours, avec un bip, laisse quelques secondes avant le départ.

- encadrer « 5 s »
- pause 2 s

## 5. Le surbalayage

> Le laser dépasse un peu chaque ligne, puissance coupée : les bords de la gravure restent nets
voix: Le surbalayage fait dépasser chaque ligne, laser coupé.
voix: Les bords de la gravure restent bien nets.

- zoomer sur « Activer le surbalayage (overscan) »
- pause 2 s
- encadrer « 2,5 mm »
- pause 2.5 s
- dézoomer

## 6. Le décalage des lignes retour

> Si les bords sont dédoublés en aller-retour, ce décalage les recale ; un test l'aide à le trouver
voix: Si les bords paraissent dédoublés, ce décalage les recale.
voix: Un motif de test aide à le trouver.

- zoomer sur « Décalage lignes retour : »
- pause 3 s
- dézoomer

## 7. L'axe rotatif

> Pour graver un objet cylindrique : axe, entraînement, diamètre
voix: Pour graver un objet rond, comme un verre, réglez l'axe rotatif.

- cliquer « Axe rotatif (objet cylindrique) »
- pause 1 s
- zoomer sur « Axe du rotatif »
- pause 2.5 s
- dézoomer
- cliquer « Axe rotatif (objet cylindrique) »

## 8. Les réglages GRBL complets

> Les réglages $$ se lisent depuis la machine, s'envoient, s'exportent ou se lient au profil
voix: Tous les réglages GRBL se lisent depuis la machine, et peuvent être sauvegardés.

- zoomer sur « Réglages GRBL complets ($$) »
- pause 3 s
- dézoomer

## 9. La caméra

> Une webcam au-dessus du plateau : calibration de l'objectif, alignement par AprilTags
voix: Une webcam au-dessus du plateau montre la pièce, une fois calibrée.

- cliquer « Caméra »
- pause 1 s
- zoomer sur « Préparer la calibration »
- pause 3 s
- dézoomer

## 10. L'alimentation

> Empêcher la mise en veille pendant une gravure
voix: Et l'ordinateur ne se met pas en veille pendant une gravure.

- cliquer « Alimentation »
- pause 2 s
- touche Échap

## 11. Le surbalayage d'un calque

> Dans Configurer, chaque calque de gravure remplie a son surbalayage
voix: Retour dans Configurer : chaque calque de gravure a son propre surbalayage.

- cliquer « Dessiner texte et formes »
- outil Rectangle
- tracer de 80,140 à 200,70 mm
- touche Échap
- outil Sélection
- cliquer au plateau 140,140 mm
- cliquer « Découpe [Découpe] »
- cliquer « Gravure [Gravure remplie] »
- onglet Configurer
- sélectionner le calque « Gravure »
- zoomer sur « Surbalayage »
- pause 3 s
- dézoomer

## 12. Dans l'aperçu

> L'aperçu de Graver montre les segments de surbalayage, en dehors du rectangle
voix: L'aperçu montre ces dépassements, de part et d'autre du rectangle.

- onglet Graver
- pause 2 s
- zoomer sur « Affichage »
- pause 3 s
- dézoomer

## fin

voix: Laser Studio Pro est gratuit et open source. À vous de graver !
