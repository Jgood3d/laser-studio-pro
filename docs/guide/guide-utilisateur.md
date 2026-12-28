---
# En-tête pour la compilation en PDF : pandoc -d pdf.yaml (voir pdf.yaml).
lang: fr
papersize: a4
mainfont: "Noto Sans"
fontsize: 10pt
margin:
  x: 2cm
  y: 2cm
---

![](../../src/laser_studio/resources/laser_studio_pro_banner.png)

# Laser Studio Pro — Guide de démarrage

<!-- Les marqueurs « --8<-- » découpent ce guide en pages pour le site de documentation
(documentation/guide/, voir ARCHITECTURE.md) ; ils n'apparaissent ni sur GitHub ni dans le PDF. -->

<!-- --8<-- [start:intro] -->

Vous n'avez jamais gravé ? Ce guide vous accompagne pas à pas : régler votre graveur une fois pour toutes, comprendre les calques et les matériaux, puis réaliser vos premières pièces à travers des exemples concrets.

Chaque chapitre « Comment… » se suit de bout en bout, dans l'ordre. Gardez le logiciel ouvert à côté et faites les étapes en même temps.

<!-- --8<-- [end:intro] -->

**Au sommaire**

1. [La sécurité avant tout](#1-la-sécurité-avant-tout)
2. [Premier démarrage](#2-premier-démarrage)
3. [Régler son graveur, une fois pour toutes](#3-régler-son-graveur-une-fois-pour-toutes)
4. [Comprendre les calques et les matériaux](#4-comprendre-les-calques-et-les-matériaux)
5. [Comment trouver les bons réglages pour une matière](#5-comment-trouver-les-bons-réglages-pour-une-matière)
6. [Comment graver une photo](#6-comment-graver-une-photo)
7. [Comment créer une médaille, de la bibliothèque à la gravure](#7-comment-créer-une-médaille-de-la-bibliothèque-à-la-gravure)
8. [Comment faire un porte-clés avec un prénom](#8-comment-faire-un-porte-clés-avec-un-prénom)
9. [Pendant la gravure (pause, arrêt, reprise)](#9-pendant-la-gravure-pause-arrêt-reprise)
10. [Ça ne marche pas, que faire](#10-ça-ne-marche-pas-que-faire)
11. [Raccourcis clavier](#11-raccourcis-clavier)

---

## 1. La sécurité avant tout

<!-- --8<-- [start:securite] -->

Un graveur laser est une **machine dangereuse**. Le faisceau brûle la matière : c'est ce qui grave, mais c'est aussi ce qui peut déclencher un feu ou blesser les yeux en une fraction de seconde. Ces règles ne sont pas des précautions de principe : chacune évite un accident réel.

**À chaque gravure**

- **Ne quittez jamais la machine des yeux.** Une flamme peut apparaître en quelques secondes, surtout en découpe. Restez à côté du début à la fin.
- **Portez des lunettes de protection** prévues pour la longueur d'onde de votre laser (indiquée par le constructeur, souvent 445 à 455 nm pour une diode bleue). Des lunettes de soleil ne protègent pas. Faites-en porter aux personnes présentes.
- **Aérez ou aspirez les fumées.** La gravure dégage des fumées et des particules : travaillez dans une pièce ventilée, idéalement avec une extraction vers l'extérieur.
- **Gardez un extincteur à portée de main** (CO₂ ou poudre) et ne laissez rien d'inflammable autour de la machine.
- **Connaissez l'arrêt d'urgence** : la touche **F9**, ou le bouton rouge **ARRÊT D'URGENCE**, en haut de la fenêtre dès qu'un graveur est connecté. Le laser s'éteint aussitôt, et toutes les gravures en cours s'arrêtent.

**Les matières à ne jamais graver**

| Matière | Pourquoi |
|---|---|
| PVC, vinyle, simili-cuir en PVC | Dégage du chlore : gaz toxique et corrosif, qui abîme aussi la machine |
| Polycarbonate (Lexan) | Brûle mal, jaunit, dégage des fumées nocives |
| ABS | Fond et dégage des fumées toxiques |
| Fibre de verre, fibre de carbone | Poussières et fumées dangereuses |
| Tout ce dont vous ignorez la composition | Dans le doute, abstenez-vous |

> **Le logiciel vous le rappelle.** Au démarrage, puis avant chaque gravure, une fenêtre de sécurité demande confirmation. Prenez le temps de la lire : elle liste aussi ce qui pose problème dans le travail à envoyer.

<!-- --8<-- [end:securite] -->

---

## 2. Premier démarrage

<!-- --8<-- [start:demarrage] -->

Au premier lancement, après l'avertissement de sécurité, la fenêtre **Premiers pas** s'ouvre. Elle propose les quatre étapes qui font que votre premier travail sera gravé au bon endroit :

![La fenêtre Premiers pas : quatre étapes, chacune avec son bouton et son état](images/01-premiers-pas.png)

1. **Choisir sa machine** : le logiciel connaît la taille de votre plateau et votre laser.
2. **Se connecter** au graveur.
3. **Faire un homing** : la tête apprend sa position exacte.
4. **Essayer un cadrage** : la tête fait le tour du travail, laser presque éteint, pour vérifier l'emplacement.

Chaque étape se coche (« ✓ Fait ») quand elle est réussie. Vous pouvez les faire maintenant ; le chapitre suivant les détaille. La fenêtre revient à chaque démarrage tant que **Afficher au démarrage** reste coché, et s'ouvre aussi par le menu **Aide › Premiers pas…**.

Ensuite, tout se passe dans trois étapes, en haut de la fenêtre :

- **Préparer** : vous dessinez, importez une image ou partez d'un modèle ;
- **Configurer** : vous choisissez le matériau et réglez les calques ;
- **Graver** : vous vérifiez l'aperçu, cadrez et lancez la gravure.

Les outils ouverts depuis le menu **Outils** (gravure en relief, vectorisation, séparation) ajoutent leur bouton à droite des étapes. Dès que deux sont ouverts, ils sont réunis sous un seul bouton **Outils (N)**, dont le menu ouvre chacun : l'en-tête et le bouton **ARRÊT D'URGENCE** restent entiers, même sur un petit écran.

Quand une barre d'outils manque de place, les boutons qui ne tiennent plus sont rangés sous la double flèche **»** au bout de la barre : cliquez-la pour les retrouver.

Sur un petit écran (moins de 900 pixels de haut, par exemple un portable 15" réglé à 125 ou 150 %), l'interface se resserre d'elle-même pour laisser plus de place au dessin : champs et cadres plus compacts, boutons de la barre d'édition en icônes seules quand leurs noms ne tiennent plus (le nom s'affiche au survol), et l'aide de l'outil actif sur une ligne dans la barre d'état, en bas de la fenêtre (entière au survol). Les menus **Fichier**, **Job**, **Outils** et **Aide** passent derrière le bouton **☰**, à gauche du badge **LSP** ; leurs raccourcis clavier (Ctrl+S, F5…) marchent comme avant. Sur un écran de moins de 1600 pixels de large, la colonne de droite de **Préparer** est un peu plus étroite.

Dans **Préparer** et **Graver**, la colonne de droite se replie comme un tiroir : cliquez la petite flèche **»** en haut à droite de la colonne, ou appuyez sur **Ctrl+B**. Le dessin ou l'aperçu prend alors toute la largeur, il ne reste qu'une fine bande à droite ; sa flèche **«** (ou Ctrl+B) rouvre la colonne à sa largeur d'avant. Le logiciel s'en souvient au prochain démarrage.

Vous ne trouvez pas une commande ? Appuyez sur **F3** et tapez quelques lettres de son nom.

<!-- --8<-- [end:demarrage] -->

---

## 3. Régler son graveur, une fois pour toutes

<!-- --8<-- [start:graveur] -->

Ces réglages se font **une seule fois** par machine. Ensuite, vous n'y touchez plus.

### 3.1 Choisir sa machine dans le catalogue

Dans **Premiers pas**, cliquez sur **Ouvrir le catalogue** (ou **Fichier › Paramètres… › Paramètres du graveur › Depuis le catalogue…**).

![Le catalogue des machines : marque, modèle, et ce que publie le constructeur](images/02-catalogue-des-machines.png)

1. Trouvez votre marque et votre modèle (la recherche en haut aide).
2. Vérifiez la surface de travail affichée à droite.
3. Cliquez sur **Créer le profil**.

Votre graveur n'est pas dans la liste ? Pas de problème : dans **Paramètres du graveur**, cliquez sur **+ Nouvelle machine** et saisissez vous-même la **largeur** et la **profondeur** de la zone de travail (dans la documentation du constructeur) et la **taille du spot**.

![Paramètres du graveur : profil, dimensions de la zone de travail, taille du spot](images/03-parametres-du-graveur.png)

> **La taille du spot** est le diamètre du point de lumière du laser une fois bien mis au point (souvent 0,08 à 0,1 mm pour une diode). Laser Studio Pro s'en sert pour proposer le bon nombre de lignes par millimètre en gravure.

### 3.2 Se connecter au graveur

1. **Allumez le graveur** et branchez-le à l'ordinateur en **USB**.
2. Dans **Premiers pas**, cliquez sur **Connecter**. L'étape **Graver** s'ouvre, avec le panneau **Graveur** en bas de la fenêtre ; vous pouvez aussi y choisir le port et cliquer sur **Connecter**. Ce panneau n'apparaît que sous **Graver** : **Ctrl+J** le déplie ou le replie. Sur un petit écran (fenêtre de moins de 850 pixels de haut, par exemple un portable réglé à 125 ou 150 %), il reste replié quand vous ouvrez **Graver** pour laisser la place à l'aperçu ; il se déplie de lui-même à la connexion, pendant une gravure, en cas d'alarme ou d'un clic sur la pastille d'état.
3. Quand la connexion réussit, l'état du graveur s'affiche dans le panneau : **Prêt**. En haut de la fenêtre, une pastille indique **Connecté**, et le bouton rouge **ARRÊT D'URGENCE** apparaît à côté.

![Graveur connecté : l'étape Graver, avec le panneau du bas (connexion, déplacements manuels, état « Prêt »)](images/05-graveur-connecte.png)

**Le port n'apparaît pas ?**

- Sous **Windows**, il peut manquer le pilote USB de la carte du graveur (souvent un pilote « CH340 » ou « CP210x », fourni par le constructeur). Le bouton **Port introuvable ?** (à côté de la liste des ports) explique quoi installer.
- Sous **Linux**, votre utilisateur doit faire partie du groupe `dialout` : `sudo usermod -aG dialout $USER`, puis fermez et rouvrez votre session.
- Essayez un autre câble USB : certains câbles ne servent qu'à la charge et ne transmettent pas de données.

À la connexion, Laser Studio Pro lit la configuration du graveur et vous prévient si un réglage important pose problème (mode laser désactivé, homing absent…).

### 3.3 Faire un homing (ou s'en passer)

Le **homing** envoie la tête contre ses butées (les « fins de course ») pour qu'elle connaisse sa position exacte. C'est ce qui garantit qu'une pièce placée au coin du plateau sera gravée au coin du plateau.

- Votre graveur a des fins de course : cliquez sur **Homing** (dans Premiers pas, sur l'icône maison du panneau Graveur, ou sur **Origine** dans le bloc **Lancement** de l'étape **Graver**). La tête part vers son origine puis s'arrête. Faites-le **à chaque mise sous tension**.
- Votre graveur **n'a pas de fins de course** : le logiciel le détecte à la connexion et l'annonce (« homing non supporté »). Il n'envoie alors plus jamais la commande de homing. Placez simplement la tête à la main au coin avant gauche avant d'allumer le graveur : ce sera l'origine.

### 3.4 La configuration GRBL

Votre graveur fonctionne avec **GRBL**, un petit programme qui reçoit les ordres de déplacement. Ses réglages se trouvent dans **Fichier › Paramètres… › Configuration GRBL**.

![Configuration GRBL : commande laser, puissance maximale, surbalayage, G-Code de début et de fin](images/04-configuration-grbl.png)

Pour commencer, graveur connecté, cliquez sur **Lire depuis la machine** (cadre **Réglages GRBL complets ($$)**) : le logiciel récupère les vrais réglages de la machine. Vérifiez ensuite que **Valeur S maximale ($30)** est la même que le réglage `$30` lu (souvent 1000) : elle sert à calculer les pourcentages de puissance.

Laissez les autres réglages par défaut tant que tout fonctionne :

- **Commande laser M4** (puissance dynamique) : la puissance s'adapte à la vitesse réelle, les coins ne sont pas brûlés. C'est le bon choix pour une diode.
- **Ordre de découpe sûr** : coché. Le logiciel grave avant de découper, et découpe l'intérieur d'une pièce avant son contour, pour que rien ne bouge en cours de route.

### 3.5 La mise au point (focale)

Le laser doit être à la **bonne hauteur** au-dessus de la matière : c'est ce qui donne un point fin et une gravure nette. Chaque graveur a sa méthode (cale fournie, molette, distance indiquée dans la notice) : suivez celle du constructeur, et **refaites-la à chaque changement d'épaisseur de matière**. Une gravure floue ou large vient presque toujours d'une mise au point oubliée.

### 3.6 Le cadrage : vérifier l'emplacement avant de graver

Avant chaque gravure, **cadrez** : la tête fait le tour du travail avec le laser à peine allumé (0,5 % de la puissance), juste assez pour voir le point lumineux sans marquer la matière.

- **F6**, ou le bouton **Cadrer** du bloc **Lancement** (étape **Graver**) : le rectangle qui contient tout le travail.
- **Maj+F6** : le tour au plus près de chaque pièce, utile pour une forme ronde ou découpée.

Si la pièce dépasse de la matière, décalez la matière (ou le travail) et recadrez. Le point lumineux n'apparaît pas ? Augmentez **Puissance du cadrage** dans la Configuration GRBL (1 ou 2 % suffisent sur certaines diodes).

<!-- --8<-- [end:graveur] -->

---

## 4. Comprendre les calques et les matériaux

<!-- --8<-- [start:calques] -->

Deux notions travaillent ensemble, dans l'étape **Configurer** :

- les **calques** disent **quoi faire** : graver, découper ou marquer ;
- le **matériau** dit **avec quelle force** : on ne découpe pas du contreplaqué de 3 mm comme du cuir.

![L'étape Configurer : un calque par action, avec sa puissance, sa vitesse et ses passes pour le matériau choisi](images/06-calques-et-materiaux.png)

**Les trois calques de base**

| Calque | Couleur | Ce que fait le laser |
|---|---|---|
| **Gravure** | bleu | Remplit les surfaces, ligne par ligne (photos, textes pleins, logos) |
| **Découpe** | rouge | Suit les contours à forte puissance et faible vitesse, pour traverser la matière |
| **Marquage** | vert | Suit les contours à faible puissance : un trait fin, sans creuser |

Chaque élément de votre travail est rangé sur un calque, et sa couleur à l'écran vous dit ce que le laser en fera. Les calques sont exécutés de haut en bas : la gravure d'abord, la découpe à la fin.

**Les réglages d'un calque**

- **Puissance (%)** : la force du laser. Plus elle est haute, plus la marque est sombre et profonde.
- **Vitesse (mm/min)** : la vitesse de la tête. Plus elle est lente, plus le laser reste longtemps au même endroit, donc plus il brûle.
- **Passes** : combien de fois le laser repasse. Pour découper une matière épaisse, deux passes moyennes valent souvent mieux qu'une seule très lente.

Ces réglages, avec le **mode** et la case **Actif**, sont dans la liste des calques. Cliquez sur un calque : le volet de droite montre ses autres réglages, seulement ceux qui servent dans son mode (écart entre les lignes pour une gravure, ponts pour une découpe…). Pour débuter, vous n'avez pas besoin d'y toucher.

**Le matériau**

En haut de l'onglet, la liste **Profil matériau** propose des matières de départ. C'est le même choix que la liste **Matériau** de l'étape **Préparer** : changer l'une change l'autre, et le matériau est enregistré avec le projet. Les matériaux proposés : contreplaqué 3 mm, MDF 4 mm, acrylique 3 mm, ardoise, cuir 2 mm… Choisir un matériau change d'un coup la puissance, la vitesse et les passes de tous les calques ; votre dessin, lui, ne change pas. Ces valeurs sont des **points de départ** : chaque laser est différent, le chapitre suivant explique comment trouver les vôtres.

Sur le canevas de **Préparer**, les dessins gardent la couleur de leur calque (une photo s'y montre aux couleurs de son préréglage d'image, voir le chapitre 6) ; c'est l'aperçu de **Graver** qui montre toute la gravure aux couleurs du matériau.

Créez vos propres matériaux avec le bouton **Nouveau profil** (la première icône à droite de la liste) : « Bambou 4 mm », « Cuir de mon fournisseur »… Donnez-lui un nom, la couleur de la matière et celle de la gravure, pour que l'aperçu de **Graver** lui ressemble. Vos réglages y sont enregistrés automatiquement, machine par machine.

<!-- --8<-- [end:calques] -->

---

## 5. Comment trouver les bons réglages pour une matière

<!-- --8<-- [start:reglages] -->

**Exemple : vous voulez graver sur des planchettes de bouleau, et vous ne savez pas quelle puissance choisir.**

La méthode sûre, c'est la **matrice de test** : le logiciel grave une grille de petits carrés, chacun avec une puissance et une vitesse différentes. Vous regardez le résultat et vous choisissez.

![La matrice de test : plages de puissance et de vitesse, taille et espacement des carrés](images/07-matrice-de-test.png)

1. Ouvrez **Outils › Matrice de test**.
2. Choisissez une **plage de puissances** (**Puissance minimale** et **maximale**, par exemple de 10 à 60 %) et une **plage de vitesses** (par exemple de 1 000 à 4 000 mm/min). Les carrés sont étiquetés avec leurs valeurs.
3. Cliquez sur **GÉNÉRER MATRICE DE TEST** : l'étape **Graver** s'ouvre et montre la matrice.
4. Posez une **chute de la même matière** sur le plateau, faites la mise au point (§ 3.5) et cadrez (**Cadrer** dans le bloc **Lancement**, ou F6).
5. Cliquez sur **Lancer** et **restez à côté**.
6. Regardez le résultat :
   - pour une **gravure**, choisissez le carré le plus beau : sombre sans être brûlé, avec des bords nets ;
   - pour une **découpe**, cherchez la vitesse la plus rapide qui traverse proprement (retournez la chute pour vérifier) ;
   - pour un **marquage**, la puissance la plus faible qui laisse un trait bien visible.
7. Reportez la puissance et la vitesse de ce carré dans le calque correspondant (étape **Configurer**), dans votre matériau.

> **Astuce** : la matrice peut aussi graver un morceau de votre propre image dans chaque carré. C'est le meilleur moyen de choisir les réglages d'une photo.

<!-- --8<-- [end:reglages] -->

---

## 6. Comment graver une photo

<!-- --8<-- [start:photo] -->

**Exemple : « Je n'ai jamais gravé, je veux graver la photo de mon chien sur une planchette en bois de 10 × 10 cm. »**

### Étape 1 — Choisir une bonne photo

Une photo **bien contrastée**, avec un sujet net et un fond simple, donne les meilleurs résultats. Évitez les photos sombres ou floues : la gravure ne rattrape pas une mauvaise photo.

### Étape 2 — Charger la photo

1. Ouvrez l'étape **Préparer** (en haut de la fenêtre). Choisissez d'abord votre matériau dans la liste **Matériau**, en haut à droite du canevas : la photo recevra tout de suite le préréglage d'image qui lui convient (étape 4).
2. Sur le canevas vide, cliquez sur **Importer un fichier** (ou sur le gros bouton **Importer SVG / DXF / image**, au-dessus du canevas), ou glissez simplement le fichier dans la fenêtre. Les formats PNG, JPEG, BMP, WebP et TIFF sont acceptés.

![Le canevas vide de Préparer : importer un fichier, dessiner, ou partir d'un modèle](images/17-accueil-du-canevas.png)

La photo devient un objet du canevas. Sélectionnée, elle montre ses réglages dans le panneau des propriétés, à droite, et ses boutons dans la barre au-dessus du canevas (recadrer, pivoter, retourner, supprimer…).

![La photo sur le canevas : l'aperçu tramé, ses réglages à droite](images/14-photo-reglages.png)

### Étape 3 — Donner la taille

Dans le **panneau des propriétés**, à droite, sous les réglages de l'image, saisissez la **Largeur** voulue en millimètres (ici 100), ou tirez les poignées de la photo. Laissez fermée la petite chaîne à droite des champs **Largeur** et **Hauteur** (**Conserver le ratio**) : la hauteur suit, la photo n'est pas déformée.

> **Commencez petit.** Une photo de 30 cm demande plusieurs heures ; une de 10 cm, une demi-heure environ. Le temps estimé s'affiche en bas à droite de la fenêtre dès que le G-Code est calculé ; le bouton **Estimer** (le chronomètre, en haut de la fenêtre) le donne aussi, sans tout calculer.

### Étape 4 — Choisir le préréglage d'image

Dans les réglages de la photo, la liste **Préréglage d'image** propose des réglages de départ par matière. Si vous avez choisi le matériau avant d'importer la photo, elle a déjà le sien ; sinon, choisissez :

- **Bois clair**, **Cuir** ou **Liège** : le laser noircit ce qu'il brûle ;
- **Ardoise**, **Aluminium anodisé**, **Verre peint noir**… : le laser éclaircit, et le logiciel inverse la photo (**Inverser les couleurs (négatif)**) pour que le résultat lui ressemble.

### Étape 5 — Régler l'image

Ajustez **Luminosité**, **Contraste** et **Gamma** en regardant la photo sur le canevas ; un peu de **Netteté** (20 à 40) fait ressortir les détails, les yeux d'un portrait par exemple. Chaque réglage s'annule avec **Ctrl+Z**.

Sur du bois, un aperçu légèrement **plus clair** que ce que vous voulez est souvent juste : le bois fonce à la gravure.

### Étape 6 — Choisir le tramage

Un laser ne fait pas de gris : à chaque point, il grave ou non. Le **tramage** imite les nuances par la densité des points, comme une photo dans un journal.

- **Floyd-Steinberg** : le bon choix pour une première photo.
- **Jarvis, Judice & Ninke** ou **Stucki** : un grain plus fin, très bien pour les portraits.
- **Seuil Simple (Binaire)** : noir ou blanc, sans nuance, pour un logo ou un texte.

Le tramage se choisit dans la liste **Algorithme**, dans les réglages de la photo. Vous hésitez ? Le bouton **Algorithme de tramage**, dans la barre au-dessus du canevas quand la photo est sélectionnée, montre votre photo avec chaque tramage : cliquez sur celle qui vous plaît.

### Étape 7 — Vérifier le calque

La photo est gravée avec les réglages de son calque (en mode *Gravure remplie*, **Gravure** par défaut), choisi dans le panneau des propriétés. Vérifiez dans l'étape **Configurer** que le bon **matériau** est choisi, et la puissance trouvée au chapitre 5.

### Étape 8 — Vérifier dans Graver

Ouvrez l'étape **Graver** : le G-Code se calcule tout seul, sans bouton à cliquer, et se recalcule après chaque changement. Vous voyez ce que le laser va faire, aux couleurs du matériau choisi, la position sur le plateau, le nombre de lignes et le **temps estimé**. Une grande photo est plus longue à calculer : le calcul part quand même tout seul, et **Annuler** l'arrête si besoin.

![L'étape Graver : le travail sur le plateau, sa position et ses statistiques](images/15-photo-apercu-2d.png)

Le bouton **Simuler** (▶, à droite de l'aperçu) rejoue le parcours du laser en une quinzaine de secondes.

### Étape 9 — Placer, cadrer, graver

En haut à droite de **Graver**, le bloc **Lancement** a un seul gros bouton, dont le texte dit ce qu'il reste à faire : **Connecter**, **Origine** (le homing), **Cadrer**, puis **Lancer**. Suivez-le :

1. Posez la planchette sur le plateau, faites la **mise au point** (§ 3.5).
2. Cliquez sur **Cadrer** (ou F6) : la tête fait le tour de la photo. Ajustez la planchette si besoin, recadrez.
3. Mettez vos **lunettes**, lancez l'aspiration.
4. Cliquez sur **Lancer** (ou **Ctrl+Entrée**). Une seule fenêtre récapitule la sécurité et ce qui pose éventuellement problème ; lisez-la, puis confirmez.

![Avant chaque gravure, une seule fenêtre de confirmation](images/12-confirmation-avant-gravure.png)

5. Un **compte à rebours** de 5 secondes, avec un bip doux à chaque seconde, vous laisse le temps de mettre vos lunettes. **Annuler** (ou Échap) arrête tout.

![Le compte à rebours : le temps de mettre ses lunettes de protection](images/12b-compte-a-rebours.png)

6. La gravure s'ouvre dans son propre onglet, à côté de **Graver**. **Restez à côté** pendant toute la gravure : dans l'onglet, le tracé rouge montre ce qui est déjà gravé, avec l'avancement en pourcentage.

Une fois la gravure finie, attendez quelques secondes que la fumée retombe avant d'ouvrir le capot ; nettoyez la surface avec un chiffon légèrement humide pour enlever la suie.

<!-- --8<-- [end:photo] -->

---

## 7. Comment créer une médaille, de la bibliothèque à la gravure

<!-- --8<-- [start:medaille] -->

**Exemple : votre club organise la « Régate de printemps 2026 », il vous faut des médailles en contreplaqué de 3 mm, avec le nom de la compétition, gravées puis découpées.**

### Étape 1 — Ouvrir la bibliothèque

Dans l'étape **Préparer**, sur le canevas vide, cliquez sur **Partir d'un modèle**, puis **Bibliothèque de modèles**. Vous pouvez aussi cliquer sur **Générateurs**, en haut à gauche du canevas, puis **Bibliothèque** dans la liste de gauche, ou passer par **Outils › Bibliothèque…**.

![La bibliothèque : des modèles prêts à graver, rangés par catégorie](images/08-bibliotheque.png)

### Étape 2 — Choisir et personnaliser le modèle

Double-cliquez sur **Médaille sportive — modèle 1**. Sa fiche s'ouvre :

![La fiche du modèle : forme, résultat, motif et textes, avec l'aperçu qui suit vos choix](images/09-fiche-du-modele.png)

1. Choisissez la **forme** (hexagonale ou ronde), le **résultat** (1re, 2e, 3e place ou étoile) et le **motif** (aviron, natation, course, vélo…).
2. Dans **Textes**, remplacez « Compétition de XXXX » par le nom de votre compétition. Si le texte déborde, choisissez une autre police ou baissez sa taille (en mm, à droite de la police) : l'aperçu se met à jour.
3. Cliquez sur **Importer dans l'éditeur vectoriel** : la médaille arrive dans **Préparer**.

### Étape 3 — Vérifier la médaille dans l'éditeur

La médaille arrive sur la grille, à sa taille réelle (8 cm environ). Les parties à **graver** sont en bleu, le **contour à découper** et le trou du ruban en rouge.

![La médaille dans l'éditeur : la gravure en bleu, la découpe en rouge](images/10-medaille-dans-l-editeur.png)

- Pour la déplacer, faites-la glisser ; pour la redimensionner, utilisez **Largeur** et **Hauteur** dans les propriétés, à droite.
- Vous ne la voyez plus en entier ? Le bouton **Cadrer toutes les pièces**, à côté du zoom − et +, en haut à droite du canevas (ou la touche **4**), montre tout le dessin.
- Il vous en faut dix ? Sélectionnez-la, puis, dans la barre au-dessus du canevas, **Disposer › Dupliquer en série…** : les exemplaires sont rangés sur la plaque. Pour faire tenir le maximum de pièces sur une plaque, **Disposer › Imbrication auto**.

### Étape 4 — Choisir le matériau

En haut à droite du canevas de **Préparer**, dans la liste **Matériau** (ou dans l'étape **Configurer**, à **Profil matériau** : c'est le même choix), prenez le matériau de votre plaque (ici *Contreplaqué 3mm*), avec les réglages vérifiés grâce à la matrice de test (chapitre 5) : le calque **Gravure** pour le décor, le calque **Découpe** pour traverser les 3 mm.

### Étape 5 — Vérifier dans Graver

Ouvrez l'étape **Graver** : le travail se calcule tout seul et s'affiche aux couleurs du contreplaqué. Vérifiez la position de la médaille sur le plateau et le temps estimé.

![L'étape Graver : la médaille aux couleurs du matériau, le bloc Lancement en haut à droite](images/11-medaille-apercu-2d.png)

### Étape 6 — Graver puis découper

1. Posez la plaque, faites la **mise au point**, **cadrez** avec **Maj+F6** : la tête fait le tour exact de la médaille.
2. Lunettes, aspiration, puis **Lancer** dans le bloc **Lancement** (ou **Ctrl+Entrée**) ; lisez la fenêtre de sécurité, confirmez : le compte à rebours de 5 secondes démarre. La gravure s'ouvre dans son propre onglet, à côté de **Graver** : vous la suivez là, et **Graver** reste libre pour préparer la suivante.
3. Le laser grave d'abord le décor, puis découpe le trou du ruban et enfin le contour : la pièce ne se détache qu'à la toute fin, sans bouger pendant la gravure.

![Gravure en cours dans son onglet : le tracé rouge avance ; Pause et l'arrêt d'urgence sont aussi en haut de la fenêtre](images/13-gravure-en-cours.png)

4. **Surveillez la découpe de près** : c'est le moment où une flamme peut apparaître. Si c'est le cas, appuyez sur **F9**.
5. À la fin, laissez refroidir quelques secondes, puis sortez la médaille. Si elle tient encore par endroits, ne forcez pas : la découpe manquait de puissance. Ajoutez une passe au calque **Découpe** pour la prochaine fois.

> **Une matière chère ?** Passez d'abord le contour sur le calque **Marquage** et gravez : le laser trace un trait léger au lieu de traverser. Vous vérifiez la position sans rien gâcher.

<!-- --8<-- [end:medaille] -->

---

## 8. Comment faire un porte-clés avec un prénom

<!-- --8<-- [start:porte-cles] -->

**Exemple : un porte-clés en bois au prénom « Emma », pour un cadeau.**

1. Dans l'étape **Préparer**, sur le canevas vide, cliquez sur **Partir d'un modèle**, puis **Porte-clés**. Vous pouvez aussi cliquer sur **Générateurs**, en haut à gauche du canevas, puis **Porte-clés** dans la liste de gauche, ou passer par **Outils › Générateur de porte-clés…**.

![Le générateur de porte-clés : la liste des prénoms, les réglages par section, et l'aperçu en direct](images/16-generateur-porte-cles.png)

2. En haut, la liste des porte-clés contient une ligne par prénom. Double-cliquez sur « Emma » et tapez votre prénom.
3. Dans la section **Texte**, choisissez une **Police** (une police manuscrite donne des lettres reliées) et la **Hauteur** du texte. Un clic sur le titre d'une section la replie ou la déplie.
4. Dans la section **Anneau**, choisissez la **Position** de l'anneau (**Gauche**, **Droite**, **Haut** ou **Aucun**) et ses **Diamètres**.
5. Cliquez sur **Importer** : le prénom est sur le calque **Gravure**, le contour et l'anneau sur le calque **Découpe**.
6. Plusieurs prénoms ? Cliquez sur **Ajouter** pour chaque nouvelle ligne, ou sur **Coller une liste** (un prénom par ligne, copiés depuis un texte ou un tableur) ; la colonne **Exemplaires** donne le nombre de chaque. Les réglages valent pour toutes les lignes, l'aperçu montre toute la planche, et le bouton devient **Poser N porte-clés**.
7. Choisissez le matériau, ouvrez **Graver**, cadrez avec **Maj+F6**, et **Lancer** (ou **Ctrl+Entrée**) pour graver, comme pour la médaille.

> **D'autres générateurs** sont sur le même principe, dans **Partir d'un modèle**, **Générateurs** ou le menu **Outils** : boîte à encoches à assembler, puzzle, boule de Noël, dessous de verre, guirlande de prénoms.
>
> **Un puzzle à partir d'une photo** : importez la photo, sélectionnez-la, puis ouvrez **Puzzle** : il prend la taille et la place de la photo (le bouton **Caler sur l'image** le refait à tout moment). Choisissez le nombre de pièces (**Par nombre** : 24, 48, 100, 300 ou **Autre…**), la forme des ergots, puis **Importer** : la découpe se pose juste sur la photo. **Image dessous** montre la photo sous la découpe dans l'aperçu.

![Le générateur de puzzle, calé sur une photo : nombre de pièces, forme des ergots, et l'aperçu avec l'image dessous](images/18-generateur-puzzle.png)

<!-- --8<-- [end:porte-cles] -->

---

## 9. Pendant la gravure (pause, arrêt, reprise)

<!-- --8<-- [start:pendant] -->

Chaque gravure lancée a son propre onglet, à côté de **Graver** : l'aperçu, l'avancement, et les boutons **Pause**, **Arrêter** et **Arrêt d'urgence**. Pendant une gravure, un bouton **Pause** apparaît aussi en haut de la fenêtre, à gauche de l'arrêt d'urgence, quelle que soit la page affichée.

Quand une gravure se termine sans erreur, son onglet affiche **La gravure s'est terminée avec succès**. Cliquez sur **OK** : l'onglet se ferme et la graveuse est libre pour la gravure suivante.

| Je veux… | Je fais… |
|---|---|
| Mettre en pause (remettre la matière en place, vérifier) | Le bouton **Pause** en haut de la fenêtre : il met en pause toutes les gravures en cours et devient **Reprendre** ; un second clic les reprend. Ou **Pause** dans l'onglet de la gravure. |
| Arrêter tout de suite (flamme, erreur, mauvaise position) | **F9**, ou le bouton rouge **ARRÊT D'URGENCE** en haut de la fenêtre : il arrête toutes les gravures |
| Reprendre un travail interrompu (arrêt d'urgence, coupure, erreur) | Dans l'onglet de la gravure, **Reprendre depuis Graver**, puis suivez le bloc **Lancement** jusqu'à **Reprendre le job** (ou **F8**) |

**Reprendre après un arrêt.** Après un arrêt d'urgence, le graveur se met en **alarme** : par sécurité, il ne connaît plus sa position. Dans l'onglet de la gravure arrêtée, cliquez sur **Reprendre depuis Graver** : l'onglet se ferme et l'étape **Graver** s'ouvre. Le bloc **Lancement** vous guide dans l'ordre : **Déverrouiller**, **Origine** (le homing, si votre graveur a des fins de course), puis **Reprendre le job**. La tête revient, laser éteint, au point exact de l'arrêt, et le travail continue sans double passage. Ne déplacez pas la pièce entre-temps.

![Après un arrêt d'urgence : le bloc Lancement propose Déverrouiller, et rappelle qu'un job interrompu attend](images/13b-reprise-dans-graver.png)

Vous avez changé un réglage après l'arrêt (la luminosité de la photo, la puissance d'un calque…) ? Le gros bouton lance alors une **nouvelle gravure**, depuis le début, avec les nouveaux réglages. **Reprendre le job** reste proposé juste en dessous : il repart au point d'arrêt, avec les réglages d'avant.

Plusieurs gravures en même temps (plusieurs graveurs) ? Leurs onglets sont regroupés derrière un seul bouton **Gravures (N)** : son menu donne l'avancement de chacune et ouvre son onglet.

<!-- --8<-- [end:pendant] -->

---

## 10. Ça ne marche pas, que faire

<!-- --8<-- [start:depannage] -->

**Le port du graveur n'apparaît pas dans la liste.**
Voir le § 3.2 : pilote USB sous Windows, groupe `dialout` sous Linux, câble USB de données.

**La gravure s'arrête juste après le début, avec un message d'erreur.**
Regardez l'onglet **Console / G-Code** du panneau du bas (étape **Graver**) : la réponse du graveur y est écrite (`error:…` ou `ALARM:…`). Une alarme après un déplacement signale souvent un travail qui sort de la zone de travail : vérifiez la taille du plateau dans les Paramètres du graveur et la position du travail dans l'étape **Graver**. Le sens de chaque code est expliqué sur le site de documentation, page [Erreurs et alarmes GRBL](https://jgood3d.github.io/laser-studio-pro/materiel/erreurs-grbl/).

**Le graveur est en « Alarme ».**
Faites un homing, ou cliquez sur **Déverrouiller** (dans le bloc **Lancement** de **Graver**, ou dans le panneau Graveur). Une alarme signale parfois un vrai problème (fin de course touchée, choc) : regardez la machine avant de déverrouiller.

**Le bouton du bloc Lancement ne propose pas Lancer.**
Il dit ce qui manque : graveur à connecter, origine à faire, cadrage à faire, calcul en cours… Si le calcul s'arrête (rien à graver, objets sur un calque désactivé), la raison s'affiche en rouge dans le bloc, avec un bouton vers la page où corriger.

**La gravure est décalée sur la matière.**
Faites un homing après chaque mise sous tension, et cadrez (F6) avant chaque gravure.

**La gravure est trop claire.**
Baissez la vitesse ou montez la puissance du calque, par petits pas. Vérifiez aussi la mise au point.

**La gravure est brûlée, noire, avec des bords flous.**
Montez la vitesse ou baissez la puissance. Une gravure large et floue vient souvent de la mise au point.

**La découpe ne traverse pas.**
Ajoutez une passe au calque **Découpe**, ou baissez sa vitesse. Vérifiez la mise au point : en découpe, elle compte encore plus.

**Un message parle de « G-Code à régénérer », ou le bouton dit « Recalculer le G-Code ».**
Vous avez changé le dessin ou un réglage depuis le dernier calcul. Ouvrez **Graver** : le G-Code s'y recalcule tout seul. Pas d'inquiétude : un G-Code qui ne correspond plus au dessin n'est jamais envoyé au graveur.

**Je ne trouve pas une commande.**
Appuyez sur **F3** et tapez quelques lettres de son nom : la liste dit où elle se trouve et donne son raccourci.

**Il me faut plus de détails.**
L'aide complète s'ouvre dans votre navigateur avec la touche **F1** : chaque onglet et chaque outil y sont décrits.

<!-- --8<-- [end:depannage] -->

---

## 11. Raccourcis clavier

<!-- --8<-- [start:raccourcis] -->

| Touche | Action |
|---|---|
| **F1** | Aide (dans le navigateur) |
| **F3** (ou **Ctrl+Maj+P**) | Rechercher une action par son nom |
| **F5** | Calculer le G-Code tout de suite (menu *Job › Générer le G-Code*) et ouvrir **Graver** |
| **F6** | Cadrer (rectangle autour du travail) |
| **Maj+F6** | Cadrer au plus près des pièces |
| **Ctrl+Entrée** | Envoyer au laser (comme **Lancer**) |
| **F7** | Mettre la gravure en pause (comme **Pause**) |
| **F8** | Reprendre le job interrompu (comme **Reprendre le job**) |
| **F9** | Arrêt d'urgence, pour toutes les gravures |
| **Ctrl+Z / Ctrl+Maj+Z** | Annuler / refaire |
| **Ctrl+N** | Nouveau projet |
| **Ctrl+S / Ctrl+O** | Enregistrer / ouvrir un projet |
| **Ctrl+Maj+S** | Enregistrer le projet sous… |
| **Ctrl+J** | Afficher ou replier le panneau du bas (étape **Graver**) |
| **Ctrl+B** | Replier ou déplier la colonne de droite (étapes **Préparer** et **Graver**), ou la liste des outils dans la fenêtre des générateurs |
| **Alt+F**, **Alt+J**, **Alt+O**, **Alt+A** | Ouvrir le menu Fichier, Job, Outils ou Aide (aussi derrière ☰ sur un petit écran) |
| **F11** | Plein écran |
| **Ctrl+Q** | Quitter |

**Sur le canevas de Préparer**

| Touche | Action |
|---|---|
| **4** | Cadrer toutes les pièces (montrer tout le dessin) |
| **Ctrl+D** | Dupliquer la sélection |
| **Ctrl+G / Ctrl+Maj+G** | Grouper / dégrouper |
| **Ctrl+)** / **Ctrl+(** | Agrandir / rétrécir de 1 mm le contour de l'objet choisi (le premier appui crée le contour) |
| **Suppr** | Supprimer la sélection |
| **Ctrl+C / Ctrl+X / Ctrl+V** | Copier / couper / coller (à côté de l'original) |
| **Ctrl+Maj+V** | Coller à la même place que l'original |
| **Ctrl+0** | Voir tout le plateau |
| **Ctrl+L** | Simplifier le tracé (moins de nœuds) |
| **Ctrl+Maj+C** | Convertir en tracé (texte ou forme) |
| **Ctrl+Maj+M** | Transformer… (déplacement, échelle, rotation chiffrés) |
| **Alt++ / Alt+- / Alt+\* / Alt+^** | Union / différence / intersection / exclusion des objets choisis |
| **Maj+H / Maj+V / Maj+R** | Miroir gauche-droite / miroir haut-bas / quart de tour |
| **[** / **]** | Pivoter de 15° vers la gauche / la droite |
| **X** | Ligne de construction (jamais gravée), ou la rendre normale |
| **Origine / Fin** | Mettre tout dessus / tout dessous |
| **Ctrl+Alt+flèche** | Aligner sur le bord correspondant |
| **F4** | Recapturer la caméra (image du plateau sous le dessin) |
| **V**, **N**, **R**, **P**, **C**, **E**, **L**, **B**, **M**, **K**, **S**, **T** | Outils : sélection, nœuds, rectangle, polygone, cercle, ellipse, trait, courbe, mesure, modifier, ciseaux, texte |

**Dans la fenêtre des générateurs**

| Touche | Action |
|---|---|
| **F1** | Aide de l'outil affiché |
| **F11** | Plein écran |
| **Ctrl+Page suiv.** / **Ctrl+Page préc.** | Outil suivant / précédent |

Survolez un bouton : son infobulle donne aussi son raccourci. Tous les raccourcis du canevas, nœuds et croquis compris, sont dans l'aide (**F1**), page « Comment graver ou découper avec une image vectorielle », section « Référence des commandes ».

<!-- --8<-- [end:raccourcis] -->

---

*Laser Studio Pro est un logiciel libre (GNU GPL v3), fait par des passionnés de gravure laser pour des passionnés de gravure laser.*
