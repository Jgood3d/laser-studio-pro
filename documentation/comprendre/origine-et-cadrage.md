# Origine, homing et cadrage

Pour qu'un dessin soit gravé **au bon endroit** sur la matière, le graveur doit savoir où se trouve sa
tête, et vous devez savoir où il va graver. Trois notions y répondent.

## Le homing : la tête apprend sa position

Le **homing** envoie la tête contre ses butées (les **fins de course**), dans un coin du plateau. Arrivée
là, elle connaît sa position exacte : c'est le point 0, 0 de la machine. Une pièce placée au coin du
plateau sera alors gravée au coin du plateau, à chaque fois.

- Faites un homing **à chaque mise sous tension** du graveur, et après une alarme ou un arrêt
  d'urgence : la position n'est alors plus fiable.
- Il se lance par le bouton **Origine** du bloc **Lancement** (étape **Graver**), par l'icône maison du
  panneau **Graveur**, ou dans la fenêtre **Premiers pas**. La case **Inclure $H (prise d'origine au
  départ)** de la **Configuration GRBL** en fait un aussi au début de chaque travail.

**Sans fins de course ?** Certains graveurs n'en ont pas. Laser Studio Pro le détecte à la connexion
(réglage `$22` de GRBL) et n'envoie alors jamais la commande de homing. L'origine est la position de la
tête **à la mise sous tension** du graveur : placez la tête à la main au coin avant gauche avant de
l'allumer.

## L'origine du travail : où le dessin est posé

Dans l'étape **Graver**, le cadre **Position du job sur le plateau** dit où le travail sera gravé :

- **Point d'ancrage** : **Bas-Gauche (0,0)** place le coin bas gauche du travail à l'origine, **Centre**
  y place son centre ;
- **Décalage X (mm)** et **Décalage Y (mm)** déplacent le travail depuis ce point.

L'aperçu montre le travail sur le plateau, à sa vraie place. Laser Studio Pro vous prévient avant
l'envoi si le travail dépasse du plateau.

**Placer l'origine ici.** Dans le cadre **Jobs** du panneau **Graveur**, ce bouton fait de la position
actuelle de la tête le point 0, 0 du travail (commande `G92 X0 Y0`). Pratique sans fins de course, ou
pour graver sur un objet déjà posé : amenez la tête au-dessus du coin voulu avec les flèches de
déplacement, puis cliquez. Avec le point d'ancrage **Centre**, amenez la tête au centre de la pièce.

**Passer l'origine.** À l'étape **Origine** du bloc **Lancement**, ce petit bouton n'envoie rien au
graveur et passe à l'étape suivante : le zéro du travail est alors la position de la tête à la mise
sous tension, ou celle posée par **Placer l'origine ici**. Ce choix vaut jusqu'à la déconnexion, une
alarme ou une perte de position.

## Le cadrage : vérifier avant de graver

Avant chaque gravure, **cadrez** : la tête fait le tour du travail avec le laser à peine allumé (0,5 %
de la puissance par défaut), juste assez pour voir le point lumineux sans marquer la matière.

| Commande | Ce que fait la tête |
|---|---|
| **Cadrer**, **F6** | le tour du rectangle qui contient tout le travail |
| **Cadrer au plus près**, **Maj+F6** | le tour au plus près de ce qui sera gravé ou découpé, utile pour une forme ronde |
| **Centre de la gravure** | le laser reste allumé, immobile, au centre du travail (30 secondes au plus, ou jusqu'au second clic) : pratique pour poser une médaille ronde |

Si la pièce dépasse de la matière, décalez la matière (ou le travail) et recadrez. Le bloc
**Lancement** redemande le cadrage dès que la position du travail ou le G-Code changent ; le petit
bouton **Lancer sans cadrer** sert à regraver une pièce déjà en place.

Le point lumineux n'apparaît pas ? Montez la **Puissance du cadrage** dans **Fichier › Paramètres… ›
Configuration GRBL** : 1 ou 2 % suffisent sur certaines diodes. Mettez vos lunettes de protection, même
pour cadrer.

## Voir aussi

- [Régler le graveur, une fois pour toutes](../guide/regler-le-graveur.md)
- [Pendant la gravure](../guide/pendant-la-gravure.md) : reprendre après un arrêt.
