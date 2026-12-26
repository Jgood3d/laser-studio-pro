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
- image ../../docs/screenshots/11-page-configuration-grbl.png

## 1. Le graveur

> Fichier › Paramètres… : profils de machine, dimensions du plateau, taille du spot

- cliquer menu « Fichier » › « Paramètres… »
- pause 1 s
- zoomer sur « Caractéristiques du laser »
- pause 3 s
- dézoomer

## 2. Le catalogue des machines

> « Depuis le catalogue… » remplit tout d'après le modèle de votre graveur

- encadrer « Depuis le catalogue… »
- pause 2 s

## 3. La configuration GRBL

> Commande laser M4 (dynamique) ou M3 (fixe), valeur S maximale ($30), puissance du cadrage

- cliquer « Configuration GRBL »
- pause 1 s
- zoomer sur « Commande laser : »
- pause 3 s
- dézoomer

## 4. Le compte à rebours

> Quelques secondes, avec un bip, entre la confirmation et le début de la gravure

- encadrer « 5 s »
- pause 2 s

## 5. Le surbalayage

> Le laser dépasse un peu chaque ligne, puissance coupée : les bords de la gravure restent nets

- zoomer sur « Activer le surbalayage (overscan) »
- pause 2 s
- encadrer « 2,5 mm »
- pause 2.5 s
- dézoomer

## 6. Le décalage des lignes retour

> Si les bords sont dédoublés en aller-retour, ce décalage les recale ; un test l'aide à le trouver

- zoomer sur « Décalage lignes retour : »
- pause 3 s
- dézoomer

## 7. L'axe rotatif

> Pour graver un objet cylindrique : axe, entraînement, diamètre

- cliquer « Axe rotatif (objet cylindrique) »
- pause 1 s
- zoomer sur « Axe du rotatif »
- pause 2.5 s
- dézoomer
- cliquer « Axe rotatif (objet cylindrique) »

## 8. Les réglages GRBL complets

> Les réglages $$ se lisent depuis la machine, s'envoient, s'exportent ou se lient au profil

- zoomer sur « Réglages GRBL complets ($$) »
- pause 3 s
- dézoomer

## 9. La caméra

> Une webcam au-dessus du plateau : calibration de l'objectif, alignement par AprilTags

- cliquer « Caméra »
- pause 1 s
- zoomer sur « Préparer la calibration »
- pause 3 s
- dézoomer

## 10. L'alimentation

> Empêcher la mise en veille pendant une gravure

- cliquer « Alimentation »
- pause 2 s
- touche Échap

## 11. Le surbalayage d'un calque

> Dans Configurer, chaque calque de gravure remplie a son surbalayage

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

- onglet Graver
- pause 2 s
- zoomer sur « Affichage »
- pause 3 s
- dézoomer

## fin
