# Graveurs compatibles

Laser Studio Pro pilote les graveurs et découpeuses laser qui fonctionnent avec **GRBL** et se
branchent à l'ordinateur en **USB**. C'est le cas de la plupart des graveurs à diode vendus pour
les particuliers et les ateliers.

## GRBL, en deux mots

**GRBL** est un petit programme gratuit, installé dans la carte électronique du graveur. Il reçoit
de l'ordinateur des lignes de texte, le **G-Code** (« va en X 10 Y 20 », « allume le laser à 50 % »),
et les transforme en mouvements de moteurs et en puissance du laser. Laser Studio Pro prépare ce
G-Code à partir de vos dessins et de vos photos, puis l'envoie ligne par ligne à GRBL.

Comme beaucoup de constructeurs utilisent GRBL (ou une variante compatible, comme grblHAL ou les
cartes ESP32 qui l'imitent), un même logiciel peut piloter des machines de marques différentes.

## Comment savoir si votre graveur marche avec Laser Studio Pro ? { #tester-son-graveur }

Votre graveur a de bonnes chances de marcher si l'une de ces phrases est vraie :

- sa notice parle de **GRBL**, ou de **LaserGRBL** comme logiciel conseillé ;
- il fonctionne avec **LightBurn** en choisissant un appareil de type « GRBL » ;
- il se branche en **USB** et apparaît comme un port série (COM3, `/dev/ttyUSB0`…).

Pour en être sûr, le plus simple est d'essayer :

1. [installez Laser Studio Pro](../installation.md), branchez et allumez le graveur ;
2. dans le panneau **Graveur** de l'étape **Graver**, choisissez le port et cliquez sur
   **Connecter** (voir [Régler le graveur](../guide/regler-le-graveur.md)) ;
3. si l'état passe à **Prêt**, votre graveur parle GRBL. À la connexion, Laser Studio Pro lit sa
   configuration et vous prévient si un réglage important pose problème (mode laser désactivé,
   homing absent…).

Le graveur ne répond pas ? Vérifiez la **vitesse** de la liaison à côté du port (115 200 bauds
convient à la plupart des graveurs, d'autres demandent 250 000 ou une valeur plus ancienne), et
qu'aucun autre logiciel (LightBurn, LaserGRBL…) n'utilise déjà le port. **Aide › Journal de
diagnostic…** montre les essais de connexion : c'est ce qu'il faut joindre à une
[demande d'aide](../obtenir-de-l-aide.md).

## Graveurs essayés

Ces graveurs ont été utilisés avec Laser Studio Pro par l'équipe ou par des utilisateurs. Les
caractéristiques viennent du **catalogue des machines** intégré au logiciel, qui ne reprend que ce
que publie le constructeur (fiche produit, manuel), avec ses sources.

Les **graveurs de référence** de l'équipe sont l'**Elegoo Phecda 10 W** et l'**Elegoo Phecda 20 W** :
c'est sur eux que Laser Studio Pro est essayé en premier.

| Graveur | Zone de travail | Taille du point | Vitesse maximale | Laser | Remarques |
|---|---|---|---|---|---|
| **Elegoo Phecda 10 W** | 400 × 400 mm | 0,06 × 0,06 mm | X 25 000, Y 18 000 mm/min | diode 10 W, 455 nm | graveur de référence de l'équipe |
| **Elegoo Phecda 20 W** | 400 × 400 mm | 0,07 × 0,13 mm | X 25 000, Y 18 000 mm/min | diode 20 W, 455 nm | graveur de référence de l'équipe |
| **Longer Ray5** | 400 × 400 mm (version 10 W) | 0,06 × 0,06 mm (version 10 W) | 10 000 mm/min (version 10 W) | diode, 455 nm | graveur à deux axes, sans Z : voir ci-dessous |

Pour la Longer Ray5, le catalogue ne connaît que la version 10 W ; les autres versions se créent
avec **+ Nouvelle machine**, à partir des dimensions de leur notice.

**Les graveurs à deux axes (sans Z).** Certains graveurs, comme la Longer Ray5, n'ont pas de moteur
pour monter ou descendre la tête, et ne donnent leur position qu'en X et Y. Jusqu'à la version 3.0.5,
Laser Studio Pro les croyait muets juste après la connexion. Depuis la **3.0.6**, ils sont lus
normalement : utilisez au moins cette version. La Ray5 (comme d'autres cartes ESP32) est aussi lente à
démarrer : Laser Studio Pro attend jusqu'à 10 secondes sa première réponse à la connexion.

## Les autres graveurs du catalogue

Le catalogue connaît d'autres modèles GRBL du commerce : Atomstack, Creality, Elegoo, Longer,
Ortur, Sculpfun et xTool (modèles GRBL comme le D1 Pro). Choisir son modèle règle d'un coup la
taille du plateau, la taille du point et la vitesse maximale :

- au premier démarrage, dans la fenêtre **Premiers pas**, bouton **Ouvrir le catalogue** ;
- ou dans **Fichier › Paramètres… › Paramètres du graveur › Depuis le catalogue…**.

Rien n'est envoyé au graveur : seul le profil de la machine est créé dans Laser Studio Pro. Ces
modèles n'ont pas tous été essayés par l'équipe ; s'ils parlent GRBL en USB, ils doivent marcher.

Votre machine n'y est pas ? Dans **Paramètres du graveur**, cliquez sur **+ Nouvelle machine** et
saisissez la largeur et la profondeur de la zone de travail, et la taille du point, d'après la notice.
Les plus à l'aise peuvent aussi décrire leur machine dans un fichier YAML, dans le dossier
`machines/` des données de l'application (format décrit dans
[le dépôt](https://github.com/Jgood3d/laser-studio-pro/blob/Dev/src/laser_studio/resources/machines/README.md)).

Votre graveur marche bien avec Laser Studio Pro et n'est pas dans le tableau ? Dites-le-nous
([Obtenir de l'aide](../obtenir-de-l-aide.md)) : il rejoindra la liste.

## Ce qui n'est pas pris en charge

- Les lasers **CO2 à contrôleur Ruida** (ou Trocen, TopWisdom) : ils ne parlent pas GRBL.
- Les lasers **galvo** (à miroirs, souvent pour le marquage du métal) et les lasers **fibre** à
  contrôleur EZCAD.
- Les graveurs qui ne se pilotent que par leur propre application ou par le réseau, comme les xTool
  récents (S1, F1…).
- La connexion directe en **Wi-Fi** ou par le réseau : Laser Studio Pro parle au graveur par le câble
  USB. Pour graver à distance, le [Compagnon](../compagnon.md) (un Raspberry Pi ou un PC branché au
  graveur) fait le lien.

## Voir aussi

- [Erreurs et alarmes GRBL](erreurs-grbl.md) : ce que veulent dire les messages du graveur.
- [Régler le graveur, une fois pour toutes](../guide/regler-le-graveur.md).
