# Les paramètres

**Fichier › Paramètres…** ouvre une fenêtre qui réunit les réglages du logiciel : la liste des
catégories à gauche, la page choisie à droite. La fenêtre n'empêche pas de travailler : vous pouvez la
laisser ouverte à côté. Elle s'ouvre aussi par **F3** : tapez le nom d'une page (« macros »,
« caméra »…).

## Paramètres du graveur

![La page Paramètres du graveur : profils de machine, dimensions, laser, limites](../images/screenshots/10-page-parametres-du-graveur.png)

- **Profils de machine** : un profil par graveur, avec **+ Nouvelle machine**, **Depuis le catalogue…**
  (les [graveurs connus](../materiel/graveurs-compatibles.md)), **Mettre à jour** et **Supprimer**.
  Choisir un profil charge ses dimensions.
- **Dimensions du graveur** : **Largeur du lit (X)** et **Profondeur du lit (Y)**, la zone de travail
  réelle. Elles dessinent le plateau dans **Préparer** et **Graver**.
- **Caractéristiques du laser** : **Taille du spot (focale)**, qui sert à proposer l'écart entre les lignes
  (voir [Focale et taille du point](../comprendre/focale.md)).
- **Limites de la machine (pour information)** : **Vitesse maximale** et **Accélération**. Elles servent à
  vous prévenir si un calque va trop vite et à estimer la durée ; elles ne changent pas les réglages de
  GRBL.

## Configuration GRBL

![La page Configuration GRBL](../images/screenshots/11-page-configuration-grbl.png)

- **Commande laser** : **M4 dynamique** (conseillé pour une diode) ou **M3 fixe**, la valeur par défaut
  des calques réglés sur **Auto** (voir [Modes de gravure](../aide/modes-de-gravure.md)).
- **Valeur S maximale ($30)** : doit être la même que le réglage `$30` du graveur (souvent 1000), sinon
  les pourcentages de puissance sont faux.
- **Puissance du cadrage** (0,5 % par défaut) et **Compte à rebours avant la gravure** (5 s ; 0 le
  désactive).
- Les interrupteurs : **Inclure $H (prise d'origine au départ)**, **Activer le surbalayage**, **Ordre de
  découpe sûr** (graver avant de découper, l'intérieur avant l'extérieur), **Graver et découper pièce par
  pièce**, **Couper une seule fois les arêtes communes**.
- Le **surbalayage** (mode, valeur) et le **Décalage lignes retour**, avec **Générer le test
  aller/retour** pour le régler si les lignes gravées dans un sens et dans l'autre ne tombent pas pile.
- **Axe rotatif (objet cylindrique)** : pour graver un verre ou une bouteille, avec l'axe qui le remplace,
  l'entraînement (mandrin ou rouleaux), les diamètres et la course pour un tour.
- **G-Code de début** et **G-Code de fin** : ajoutés au début et à la fin de chaque travail.
- **Réglages GRBL complets ($$)** : **Lire depuis la machine** récupère tous les réglages `$0` à `$132`
  du graveur ; **Envoyer à la machine** les écrit (avec prudence) ; **Exporter…** et **Importer…** les
  sauvegardent ; **Lier au profil machine actif** les attache au profil choisi.

## Macros

![La page Macros](../images/screenshots/12-page-macros.png)

Une **macro** envoie quelques lignes de G-Code d'un clic, depuis le cadre **Jobs** du panneau du graveur
(graveur connecté, jamais pendant une gravure). Pour chacune : un **Nom**, une **Infobulle**, **Demander
confirmation avant l'envoi**, les **Profils machine** où elle apparaît (aucune case cochée : toutes les
machines) et le **G-Code**. **Enregistrer** valide la liste ; **Importer…** et **Exporter…** la partagent
(fichier `macros.yaml`).

## Caméra

Pour une webcam placée au-dessus du plateau : choix de l'**Appareil**, **Calibrer l'objectif…** et
**Aligner sur le plateau…** (deux assistants, avec des feuilles à imprimer), puis **Afficher la caméra dans
l'éditeur**, qui pose l'image du plateau sous le dessin de **Préparer** pour placer le travail sur la
pièce.

## Laser Studio Compagnon

Les [Compagnons](../compagnon.md) appairés (**Oublier**, **Redémarrer…**, **Éteindre…**), et l'appairage
d'un nouveau Compagnon : le choisir dans la liste trouvée sur le réseau ou saisir son adresse, vérifier
l'empreinte de son certificat, puis saisir le code à 6 chiffres qu'il affiche.

## Langue et thème

![La page Langue et thème](../images/screenshots/13-page-langue-et-theme.png)

- **Langue** : français, anglais, allemand ou espagnol, appliquée au prochain démarrage.
- **Thème de l'interface** : **Sombre**, **Sombre bleu pétrole** ou **Clair**.

## Alimentation

**Empêcher la mise en veille** de l'ordinateur, pour ne pas couper la liaison USB pendant une longue
gravure : **Pendant une gravure** (par défaut, file d'attente comprise), **Tant que le graveur est
connecté** ou **Jamais**. **Garder aussi l'écran allumé** empêche en plus l'écran de s'éteindre.

## Barre d'outils

Les boutons de la petite barre de l'en-tête, en haut de la fenêtre : à gauche toutes les commandes,
groupées par menu, avec une recherche ; à droite les boutons de la barre, dans l'ordre. **Ajouter**,
**Retirer**, **Monter**, **Descendre**, un **Séparateur**, ou **Rétablir par défaut**. Un clic droit sur la
barre, **Personnaliser la barre d'outils…**, ouvre aussi cette page.

## La matrice de test

**Outils › Matrice de test** a sa propre fenêtre : elle grave une grille de carrés, chacun avec une
puissance et une vitesse différentes (ou un nombre de passes), pour trouver les réglages d'une matière.
Voir [Trouver les réglages pour une matière](../guide/trouver-les-reglages.md). Son mode **Relief**
sert à la [gravure en relief](gravure-en-relief.md#trouver-la-vitesse-la-puissance-et-la-profondeur-par-passe).

![La fenêtre Matrice de test](../images/screenshots/14-page-matrice-de-test.png)
