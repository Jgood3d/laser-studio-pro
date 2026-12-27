---
titre: Comment graver *une image*
sous-titre: Importer une photo, choisir le tramage, graver · graveur simulé
langue: fr
simulation: 40
style: cadre
---

# Comment graver une image

Une photo (chouette effraie, domaine public, voir videos/medias/SOURCES.md) importée sur le canevas, réduite à
60 mm, puis les tramages comparés côte à côte, l'image originale et le préréglage Bois clair. La
gravure est simulée et accélérée.

Durée estimée : 2 min 30 s.

<!-- Photo à fournir : la chouette gravée sur bois (ouverture et avant/après). En attendant, les photos de
gravure de docs/ (gravure-test-*.jpg). -->

## ouverture : Comment graver *une image*

> Une photo, le bon tramage, et c'est parti
voix: Voyons comment graver une image.
voix: Une photo, le bon tramage, et c'est parti.
- image ../../docs/gravure-test-2.jpg

## 1. Importer la photo

> « Importer SVG / DXF / image » : PNG, JPEG, BMP ou WebP (ou glissez le fichier dans la fenêtre)
voix: Importez votre photo, ou glissez-la dans la fenêtre.

- encadrer « Importer SVG / DXF / image (ou glisser-déposer) »
- cliquer « Importer SVG / DXF / image (ou glisser-déposer) »
- ouvrir le fichier « ../medias/chouette-effraie.jpg »
- pause 2 s

## 2. La bonne taille

> L'image remplit le plateau : choisie, elle se règle à droite ; ratio gardé, 60 mm de large
voix: L'image remplit le plateau.
voix: On la sélectionne, puis on règle sa largeur à droite.

- cliquer au plateau 150,100 mm
- pause 1 s
<!-- « Conserver le ratio » est fermé par défaut depuis #411 (préférence vector_keep_ratio) : montré, pas cliqué. -->
- encadrer « Conserver le ratio »
- pause 1 s
- cliquer « 300,00 mm »
- touche Ctrl+A
- taper « 60 »
- touche Entrée
- pause 1 s
- cliquer « Cadrer toutes les pièces »
- pause 1.5 s

## 3. Comparer les tramages

> « Algorithme de tramage » : une vignette par algorithme, avec vos réglages de l'image
voix: Le laser ne grave que des points.
voix: Comparez les tramages : chaque vignette montre un rendu.

- cliquer « Algorithme de tramage »
- pause 2.5 s
- survoler « Floyd-Steinberg »
- pause 1 s
- survoler « Atkinson »
- pause 1 s
- survoler « Bayer 4x4 (ordonné) »
- pause 1 s
- touche Échap
- pause 1 s

## 4. L'algorithme et la résolution

> Atkinson garde des blancs francs ; la résolution suit la taille du spot du laser
voix: Choisissez l'algorithme.
voix: La résolution suit la taille du point laser.

<!-- Un clic sur une vignette de la comparaison choisit bien l'algorithme, mais la liste « Algorithme » du
     panneau n'est pas mise à jour (constaté le 2026-12-26) : la vidéo passe donc par la liste. -->
- cliquer « Floyd-Steinberg »
- pause 0.5 s
- cliquer « Atkinson »
- pause 1.5 s
- zoomer sur « Atkinson »
- pause 2.5 s
- dézoomer

## 5. Comparer avec l'originale

> « Afficher l'originale » : la photo à côté du rendu tramé
voix: Affichez l'originale pour comparer avec le rendu tramé.

- cliquer « Afficher l'originale »
- pause 2.5 s
- cliquer « Afficher l'originale »
- pause 1 s

## 6. Le préréglage du matériau

> Bois clair : fond clair, contraste relevé et tramage Jarvis réglés d'un coup ; le laser noircit ce qu'il brûle
voix: Le préréglage du matériau règle tout d'un coup.
voix: Ici, pour du bois clair.

- cliquer « Choisir un préréglage… »
- cliquer « Bois clair »
- pause 2 s
- encadrer « Jarvis, Judice & Ninke »
- pause 2 s

## 7. Puissance et vitesse

> L'image est sur le calque Gravure : puissance et vitesse se règlent dans Configurer
voix: La puissance et la vitesse se règlent dans l'onglet Configurer.

- onglet Configurer
- sélectionner le calque « Gravure »
- zoomer sur « Gravure »
- pause 2 s
- dézoomer

## 8. Graver

> Aperçu ligne par ligne, puis la gravure (accélérée)
voix: On vérifie l'aperçu, ligne par ligne, puis on grave.
voix: La vidéo est accélérée.

- onglet Graver
- pause 2 s
- accélérer ×8
- graver jusqu'à la fin
- vitesse normale

## avant/après

voix: Et voici le résultat.

- avant « L'image d'origine » ../../docs/gravure-test-original.jpg
- après « Gravée » ../../docs/gravure-test-3.jpg

## fin

voix: Laser Studio Pro est gratuit et open source. À vous de graver !
