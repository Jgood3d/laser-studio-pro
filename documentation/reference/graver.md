# L'étape Graver

**Graver** montre ce que le laser va faire, place le travail sur le plateau et pilote le graveur. Le
G-Code s'y calcule tout seul, sans bouton à cliquer.

![L'étape Graver : l'aperçu du trajet du laser, la colonne de droite et le panneau du graveur en bas](../images/screenshots/06-onglet-graver.png)

## L'aperçu

Au centre, l'**aperçu 2D du trajet du laser** : le travail sur le plateau, à sa vraie place, aux
couleurs du matériau choisi. Il se recalcule un court instant après chaque changement (dessin, calques,
réglages, position) ; pendant le calcul, **Annuler** l'arrête et garde le G-Code d'avant.

À droite de l'aperçu, la loupe **+** et **−** zoome, et le bouton **Simuler** (▶) rejoue le parcours du
laser en une quinzaine de secondes, dans l'ordre où il sera gravé.

## La colonne de droite

**Lancement.** Un seul gros bouton, dont le texte dit ce qu'il reste à faire : **Connecter**,
**Origine** (le homing), **Cadrer**, puis **Lancer** ; pendant une gravure, **Pause** ou **Reprendre** ;
**Déverrouiller** en cas d'alarme ; **Reprendre le job** après un arrêt. Quand rien ne peut partir, une
phrase dit pourquoi, avec un bouton vers la page où corriger. Deux petits boutons servent parfois :
**Lancer sans cadrer** (regraver une pièce déjà en place) et **Passer l'origine** (graveur sans homing,
voir [Origine et cadrage](../comprendre/origine-et-cadrage.md)).

**Affichage.** Le matériau de l'aperçu, et des interrupteurs : **Inverser l'aperçu**, **Aperçu en
négatif**, **Masquer les déplacements rapides**. Dessous, la légende : déplacements, surbalayage, ce qui
est déjà gravé pendant l'envoi, segments de chaque calque.

**Position du job sur le plateau.** **Point d'ancrage** (**Bas-Gauche (0,0)** ou **Centre**) et
**Décalage X / Y (mm)** : où le travail sera gravé (voir
[Origine et cadrage](../comprendre/origine-et-cadrage.md)).

**Génération.** **Optimiser le chemin** : l'ordre des tracés est choisi pour limiter les déplacements à
vide.

En dessous, les **statistiques** du travail : nombre de lignes, dimensions, **temps estimé**. Après
quelques gravures sur la même machine, l'estimation est recalée sur les durées réelles.

La petite flèche **»** en haut de la colonne, ou **Ctrl+B**, la replie pour donner toute la largeur à
l'aperçu.

## Le panneau du bas

Il n'apparaît que sous **Graver**. **Ctrl+J**, ou un clic sur l'un de ses onglets, le déplie ou le
replie ; il se déplie tout seul quand une gravure démarre et en cas d'alarme.

**Graveur**

- **G-Code envoyé** : les lignes s'y affichent au fur et à mesure de leur envoi.
- **Connexion** : le port, la vitesse de la liaison (115 200 bauds pour la plupart des graveurs), le
  bouton pour actualiser la liste des ports, **Port introuvable ?** (ⓘ), et **Connecter GRBL**. Le champ
  du dessous envoie une commande GRBL tapée à la main (`$$`, `$H`, `$X`…).
- **Commandes et mouvements manuels** : les flèches déplacent la tête du **Pas (mm)** choisi, à la
  **Vitesse** choisie ; la maison lance le homing. Dessous, la position de la tête en X, Y et Z.
- **Jobs** : cadrer, cadrer au plus près, **Centre de la gravure**, **Placer l'origine ici**, aller à
  l'origine, répéter le dernier travail, reprendre un travail interrompu, puis un bouton par **macro**
  (et celui qui ouvre leur réglage). L'infobulle de chaque bouton donne son nom.

**Console / G-Code** : toutes les réponses du graveur, dont les messages d'erreur (`error:N`,
`ALARM:N` : voir [Erreurs et alarmes GRBL](../materiel/erreurs-grbl.md)).

**File d'attente** : plusieurs travaux à graver l'un après l'autre.

**Compagnon** : les travaux envoyés à un [Compagnon](../compagnon.md), pour graver à distance.

## Lancer une gravure

1. Posez la matière, faites la **mise au point** ([Focale](../comprendre/focale.md)).
2. **Cadrer** (F6) : la tête fait le tour du travail, laser à peine allumé. Ajustez, recadrez.
3. Lunettes, aspiration, puis **Lancer** (ou **Ctrl+Entrée**). Une seule fenêtre récapitule la sécurité et
   ce qui pose éventuellement problème (dépassement du plateau, graveur sans homing…) ; confirmez.
4. Un **compte à rebours** de 5 secondes, avec un bip à chaque seconde, laisse le temps de mettre vos
   lunettes ; **Annuler** (ou Échap) arrête tout. Sa durée se règle dans la **Configuration GRBL**.
5. La gravure s'ouvre dans **son propre onglet**, à côté de **Graver**, avec son avancement et les
   boutons **Pause**, **Arrêter** et **Arrêt d'urgence**. **Graver** reste libre pour préparer la suite.

Un G-Code qui ne correspond plus au dessin n'est **jamais** envoyé au graveur. Le bouton rouge
**ARRÊT D'URGENCE** (ou **F9**), en haut de la fenêtre dès qu'un graveur est connecté, arrête toutes les
gravures. La suite est dans [Pendant la gravure](../guide/pendant-la-gravure.md).

## Pour aller plus loin

L'aide détaillée décrit chaque cas du bloc **Lancement** (reprise après une alarme, questions du
calcul, G-Code importé…) : voir [Les trois onglets principaux](../aide/index.md#les-trois-onglets-principaux).
