# Vitesse, puissance et passes

Trois réglages décident de ce que le laser fait à la matière. Ils se règlent pour chaque calque, dans
l'étape **Configurer**, et sont mémorisés pour chaque matériau.

## L'idée : une quantité d'énergie

Ce qui compte, c'est **l'énergie reçue par chaque millimètre** de matière. Elle augmente quand :

- la **puissance** monte : le faisceau est plus fort ;
- la **vitesse** baisse : le faisceau reste plus longtemps au même endroit ;
- le nombre de **passes** augmente : le laser repasse au même endroit.

Doubler la puissance ou diviser la vitesse par deux donne à peu près la même énergie. Mais pas tout à
fait le même résultat : une puissance forte et une vitesse rapide marquent plus net, une puissance
faible et une vitesse lente chauffent plus en profondeur et brunissent davantage autour du trait.

## Les trois réglages

**Puissance (%)** : la force du laser, en pourcentage de sa puissance maximale. 100 % correspond à la
valeur `$30` de votre graveur (souvent 1000), réglée dans **Fichier › Paramètres… › Configuration
GRBL**, champ **Valeur S maximale ($30)** : vérifiez qu'elle est la même que celle de la machine, sinon
les pourcentages sont faux. Dans le G-Code, la puissance s'écrit `S` (par exemple `S350` pour 35 %
avec `$30=1000`).

**Vitesse (mm/min)** : la vitesse de la tête pendant qu'elle grave ou découpe. Dans le G-Code, elle
s'écrit `F`. Si elle dépasse la vitesse maximale de la machine (**Paramètres du graveur**), Laser
Studio Pro vous prévient avant d'envoyer.

**Passes** : le nombre de fois où le laser repasse sur le calque. Utile pour découper une matière
épaisse : deux ou trois passes moyennes valent souvent mieux qu'une seule très lente, qui brûle les
bords et risque de faire prendre feu. En découpe (et pour les tracés de marquage ou de perforation), le réglage **Rampe : puissance de la dernière
passe (%)** permet une dernière passe plus douce.

## Ordres de grandeur

Il n'y a pas de valeur universelle : deux graveurs de même puissance affichée ne gravent pas pareil,
et deux planches du même bois non plus. Les **matériaux fournis** (contreplaqué 3 mm, MDF 4 mm,
acrylique 3 mm, ardoise, cuir 2 mm…) donnent des **points de départ**. Pour trouver les vôtres :

1. choisissez le matériau le plus proche dans la liste **Matériau** ;
2. gravez une **matrice de test** (**Outils › Matrice de test**) sur une chute de la même matière :
   une grille de carrés, chacun avec une puissance et une vitesse différentes ;
3. reportez les valeurs du meilleur carré dans le calque, puis enregistrez-les dans votre propre
   profil matériau (**Nouveau profil**).

Le pas à pas complet est dans [Trouver les réglages pour une matière](../guide/trouver-les-reglages.md).

## Les réglages selon le travail

| Travail | Puissance | Vitesse | Passes | À regarder |
|---|---|---|---|---|
| **Gravure** (photo, aplat) | faible à moyenne | rapide | 1 | sombre sans être brûlé, bords nets |
| **Marquage** (trait fin) | faible | moyenne à rapide | 1 | trait visible sans creuser |
| **Découpe** | forte | lente | 1 à plusieurs | la pièce tombe seule, bords peu brûlés |

En gravure, l'**écart entre les lignes** (volet de droite du calque) compte autant que la puissance :
plus il est petit, plus la surface reçoit d'énergie. Il peut suivre automatiquement la taille du
point du laser : voir [Focale et taille du point](focale.md).

## Si le résultat ne va pas

- **Trop clair** : baissez la vitesse ou montez la puissance, par petits pas. Vérifiez la mise au point.
- **Brûlé, bords flous** : montez la vitesse ou baissez la puissance. Vérifiez la mise au point.
- **Angles plus foncés** : utilisez la commande laser **M4 dynamique**, qui baisse la puissance quand
  la tête ralentit (voir [Modes de gravure](../aide/modes-de-gravure.md)).
- **La découpe ne traverse pas** : ajoutez une passe, ou baissez la vitesse.
