# Erreurs et alarmes GRBL

Le graveur répond à chaque ligne que Laser Studio Pro lui envoie. Quand quelque chose ne va pas, il
répond par un code : `error:N` (une ligne refusée) ou `ALARM:N` (la machine se met en sécurité). Cette
page dit ce que veut dire chaque code et quoi faire.

Les codes ci-dessous sont ceux de **GRBL 1.1**, la version de la plupart des graveurs à diode. Les
variantes (grblHAL, cartes ESP32, firmwares maison de certains constructeurs) gardent en général les
mêmes numéros, mais peuvent en ajouter : en cas de doute, la notice du constructeur fait foi.

## Où voir le message ?

- Dans l'étape **Graver**, panneau du bas, onglet **Console / G-Code** : chaque réponse du graveur y est
  écrite. Une erreur pendant une gravure apparaît sous la forme `!!! ERREUR GRBL : error:N`.
- La pastille d'état, en haut de la fenêtre, et le panneau **Graveur** affichent **Alarme** quand le
  graveur est en alarme.
- **Aide › Journal de diagnostic…** garde la trace des connexions et des erreurs, à joindre à une
  [demande d'aide](../obtenir-de-l-aide.md).

## Ce que fait Laser Studio Pro

**Une erreur (`error:N`) pendant une gravure** arrête le travail : Laser Studio Pro met le graveur en
pause puis le réinitialise, pour qu'il n'exécute pas la suite déjà envoyée (le graveur garde une
petite réserve de lignes d'avance). Le message `>>> Erreur GRBL : machine arrêtée` l'indique dans la
console. La position de la tête peut alors être perdue : un nouveau homing est proposé avant la
gravure suivante, et **Reprendre le job** (ou **F8**) permet de repartir du point d'arrêt
([Pendant la gravure](../guide/pendant-la-gravure.md)).

**Une alarme (`ALARM:N`)** bloque le graveur : il refuse tout déplacement et tout G-Code tant qu'il
n'est pas déverrouillé. Laser Studio Pro refuse aussi d'envoyer un travail ou de déplacer la tête, et
le bloc **Lancement** de **Graver** propose **Déverrouiller** (la commande `$X`), puis **Origine** (le
homing). Le déverrouillage reste toujours un geste volontaire : une alarme peut signaler un vrai
problème mécanique. **Regardez la machine avant de déverrouiller.**

Laser Studio Pro évite aussi certaines erreurs avant qu'elles arrivent : par exemple, si votre graveur
n'a pas de homing (`$22=0`), la case **Inclure $H (prise d'origine au départ)** est décochée et
grisée, pour que GRBL ne refuse pas le travail avec `error:5`.

## Les alarmes

| Code | Ce que ça veut dire | Quoi faire |
|---|---|---|
| `ALARM:1` | **Fin de course touchée** pendant un mouvement (limites matérielles). La position est sans doute perdue. | Vérifiez que rien ne bloque la tête et que le travail tient dans le plateau, puis **Déverrouiller** et refaites un homing. |
| `ALARM:2` | **Limites logicielles** : le mouvement demandé sort de la zone de travail connue du graveur. La position est gardée. | Le travail dépasse du plateau : vérifiez sa position dans **Graver** et la taille du plateau dans les **Paramètres du graveur**. Puis **Déverrouiller**. |
| `ALARM:3` | **Réinitialisation pendant un mouvement** (arrêt d'urgence, reset). La position est sans doute perdue. | C'est normal après un **arrêt d'urgence (F9)**. **Déverrouiller**, puis homing, puis **Reprendre le job** si besoin. |
| `ALARM:4` | Sonde : elle n'était pas dans l'état attendu au départ. | Concerne les machines à sonde (rare sur un graveur laser). Vérifiez la sonde et son câblage. |
| `ALARM:5` | Sonde : elle n'a rien touché dans la course prévue. | Comme ci-dessus. |
| `ALARM:6` | Homing interrompu par une réinitialisation. | Relancez le homing sans l'interrompre. |
| `ALARM:7` | Homing interrompu : porte de sécurité ouverte. | Fermez le capot ou la porte, puis relancez le homing. |
| `ALARM:8` | Homing : la tête n'a pas réussi à se dégager de la fin de course. | Vérifiez le contacteur et son câble. Le réglage `$27` (distance de dégagement) est peut-être trop faible. |
| `ALARM:9` | Homing : **fin de course introuvable** dans la distance de recherche. | Vérifiez les contacteurs et leurs câbles. Un graveur **sans fins de course** ne sait pas faire de homing : désactivez-le (voir [Régler le graveur](../guide/regler-le-graveur.md), § 3.3). |

## Les erreurs les plus courantes

| Code | Ce que ça veut dire | Quoi faire |
|---|---|---|
| `error:1` | Une ligne ne commence pas par une lettre de commande. | Souvent un G-Code venu d'un autre logiciel, ou du texte tapé dans la console. Vérifiez le fichier ; avec un G-Code de Laser Studio Pro, recalculez-le. |
| `error:2` | Nombre mal écrit ou manquant. | Comme ci-dessus. |
| `error:3` | Commande `$` inconnue de ce graveur. | La commande tapée dans la console n'existe pas sur ce firmware. |
| `error:5` | **Homing désactivé** sur ce graveur (`$22=0`), mais un homing (`$H`) a été demandé. | Décochez **Inclure $H** dans **Fichier › Paramètres… › Configuration GRBL**, ou activez le homing (`$22=1`) si la machine a des fins de course. |
| `error:8` | Commande `$` refusée : le graveur n'est pas au repos (gravure en cours, pause). | Attendez la fin du travail, ou arrêtez-le, avant de lire ou d'écrire les réglages. |
| `error:9` | **G-Code refusé : le graveur est en alarme** (ou en déplacement manuel). | **Déverrouiller** ou faites un homing, puis relancez. |
| `error:15` | Déplacement manuel au-delà des limites du plateau. | Déplacez la tête moins loin, ou faites un homing pour que le graveur connaisse sa position. |
| `error:20` | Commande G-Code non prise en charge. | Souvent un G-Code prévu pour une autre machine (fraiseuse, imprimante 3D). |
| `error:22` | Vitesse d'avance (`F`) non définie. | Fichier G-Code incomplet : recalculez-le, ou ajoutez une vitesse. |
| `error:33` | Cible de mouvement invalide (souvent un arc mal défini). | Recalculez le G-Code ; si le fichier vient d'ailleurs, refaites-le dans son logiciel d'origine. |

## Les autres codes d'erreur

Ceux-ci apparaissent rarement avec un G-Code produit par Laser Studio Pro. Ils signalent le plus
souvent un fichier venu d'un autre logiciel, une commande tapée à la main, ou un réglage de la carte.

| Code | Ce que ça veut dire |
|---|---|
| `error:4` | Valeur négative là où seule une valeur positive est permise. |
| `error:6` | Durée d'impulsion des moteurs trop courte (`$0` inférieur à 3 µs). |
| `error:7` | Lecture de la mémoire de la carte (EEPROM) impossible : réglages remis par défaut. Relisez et vérifiez la configuration (**Lire depuis la machine**). |
| `error:10` | Limites logicielles impossibles sans homing activé. |
| `error:11` | Ligne trop longue. |
| `error:12` | Fréquence des pas trop élevée (au-delà de 30 kHz) : vitesse trop haute pour ce réglage. |
| `error:13` | Porte de sécurité ouverte. |
| `error:14` | Ligne de démarrage ou d'information trop longue pour la mémoire. |
| `error:16` | Commande de déplacement manuel mal formée. |
| `error:17` | Mode laser impossible : la sortie de puissance (PWM) n'est pas disponible. |
| `error:21` | Deux commandes incompatibles sur la même ligne. |
| `error:23` | Valeur entière attendue. |
| `error:24` | Deux commandes qui demandent chacune des axes sur la même ligne. |
| `error:25` | Même mot répété sur une ligne. |
| `error:26` | Axes attendus mais absents. |
| `error:27` | Numéro de ligne invalide. |
| `error:28` | Une valeur demandée par la commande manque. |
| `error:29` | Repère de travail G59.x non pris en charge. |
| `error:30` | G53 n'est permis qu'avec G0 et G1. |
| `error:31` | Axes présents sans commande qui les utilise. |
| `error:32` | Arc sans axe dans le plan choisi. |
| `error:34` | Rayon d'arc invalide. |
| `error:35` | Arc sans décalage dans le plan choisi. |
| `error:36` | Valeurs présentes mais inutilisées sur la ligne. |
| `error:37` | Correction de longueur d'outil non affectée au bon axe. |
| `error:38` | Numéro d'outil trop grand. |

## Le graveur ne répond pas du tout ?

Ce n'est pas un code GRBL : la pastille affiche **Ne répond pas**, ou la connexion échoue. Voir
[Graveurs compatibles](graveurs-compatibles.md#tester-son-graveur)
(port, vitesse de la liaison, autre logiciel qui utilise le port) et
[Ça ne marche pas, que faire](../guide/depannage.md).

*Source des codes : la documentation publique de GRBL 1.1 (projet gnea/grbl, fichiers
`error_codes_en_US.csv` et `alarm_codes_en_US.csv`), reformulée en français.*
