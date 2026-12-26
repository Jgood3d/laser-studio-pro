# La gravure en relief

La gravure en relief creuse la matière plus ou moins profond selon l'image : un visage, un blason, un
paysage sortent du bois en volume, au lieu d'être simplement dessinés en surface.

## Le principe

Un laser à diode n'a pas de profondeur réglable : à vitesse et puissance égales, il retire à peu près
la même épaisseur à chaque passage. Laser Studio Pro grave donc le relief **par couches**, comme une
imprimante 3D à l'envers :

- l'image, en niveaux de gris, sert de **carte de profondeur** : par défaut, le noir est le plus
  profond et le blanc reste à la surface ;
- ces gris sont rangés en un nombre de **couches** que vous choisissez ;
- la passe 1 grave tout ce qui doit descendre d'au moins une couche, la passe 2 tout ce qui doit
  descendre d'au moins deux couches, et ainsi de suite. Un point de la couche 5 est gravé 5 fois.

Le meilleur point de départ est une **carte de profondeur** (*depth map*) : une image en gris faite
pour cela, que l'on trouve sur les sites de modèles ou que fabriquent certains logiciels de 3D. Une
photo ordinaire marche aussi, mais ses ombres et ses reflets deviennent des creux et des bosses.

## Où le trouver

Menu **Outils › Gravure en relief**. L'outil s'ouvre comme une étape de plus, à droite de **Préparer**,
**Configurer** et **Graver**, dans l'en-tête de la fenêtre. Sa croix le referme ; le menu **Outils** le
rouvre.

L'écran a trois parties :

- à gauche, l'**Image source** ;
- au centre, le **Relief calculé** : clair = surface, sombre = profond. Glissez pour vous déplacer,
  molette pour zoomer ;
- à droite, la colonne des réglages, de haut en bas.

Pour charger l'image : bouton **Charger une image (ou glisser-déposer)**, bouton **Ouvrir une image**
au milieu de l'aperçu vide, ou glissez le fichier sur la fenêtre. La barre au-dessus de l'aperçu
permet de pivoter l'image ou de la retirer.

## Les réglages

Chaque réglage montre une explication quand on laisse la souris dessus. L'aperçu se met à jour à
chaque changement.

### Taille

| Réglage | Ce qu'il fait |
|---|---|
| **Largeur (mm)** et **Hauteur (mm)** | La taille du relief sur la pièce. |
| **Conserver le ratio** | Coché, changer une dimension change l'autre pour garder les proportions de l'image. |
| **Lignes par mm (gravure)** | L'écart entre deux lignes de gravure. Grisé : il est repris de la taille du point du laser (voir [Focale et taille du point](../comprendre/focale.md)). |

Juste dessous, le cadre **Position du job sur le plateau** (**Point d'ancrage**, **Décalage X**,
**Décalage Y**) place le relief sur le plateau. Ce sont les mêmes réglages que pour un travail
ordinaire : voir [Origine, homing et cadrage](../comprendre/origine-et-cadrage.md).

### Image

| Réglage | Ce qu'il fait |
|---|---|
| **Étirer le contraste automatiquement** | Les points les plus sombres deviennent le plus profond, les plus clairs la surface, le reste est étalé entre les deux. Utile pour une carte de profondeur dont aucun point n'est vraiment blanc : sans cela, la première couche grave toute la surface. |
| **Point noir** et **Point blanc** | Réglage à la main du même principe, de 0 (noir) à 255 (blanc) : jusqu'au point noir, c'est le plus profond ; à partir du point blanc, c'est la surface, non gravée. |
| **Ignorer le fond (le laisser intact)** | Seul le sujet est gravé ; ce qui l'entoure reste à la surface, même s'il est sombre. Le sujet est repéré par son détail : cela marche même si le fond n'est pas uni. |
| **Marge autour du sujet (mm)** | Avec la case précédente : la distance gravée au-delà du bord du sujet. Une valeur négative rogne le bord, utile si un halo sombre entoure le sujet. |

### Profondeur

| Réglage | Ce qu'il fait |
|---|---|
| **Couches** | Le nombre de couches de profondeur (de 2 à 64). Plus de couches : un relief plus fin, mais un travail plus long. |
| **Passes par couche** | Chaque couche est gravée ce nombre de fois de suite : on creuse plus profond sans ajouter de couches. Au-delà de quelques passes, la matière noircit et le laser creuse de moins en moins. |
| **Profondeur par passe (mm)** | L'épaisseur retirée par un passage, mesurée sur votre matière (voir plus bas). Elle sert seulement à afficher la **profondeur maximale estimée** ; 0 veut dire « inconnue ». |
| **Courbe de profondeur** | 1 : la profondeur suit le gris de l'image. Au-dessus de 1, seuls les tons les plus sombres creusent ; en dessous de 1, les tons moyens creusent déjà beaucoup. |
| **Lissage (mm)** | Un léger flou qui adoucit les marches entre deux couches. 0 : aucun. |
| **Inverser (le clair est le plus profond)** | Pour une carte de hauteur faite à l'envers, par exemple celle d'un moule ou d'un creux. |
| **Profondeurs mesurées (mm)** | Facultatif. Les profondeurs relevées sur la matrice de test en relief pour 1 passe, 2 passes, 3 passes…, séparées par des espaces (par exemple `0,05 0,11 0,16 0,20`). Avec ces mesures, couches, passes par couche et courbe sont déduites des mesures : le relief suit vraiment les millimètres, même si le laser creuse de moins en moins. |

Sous ce cadre, une ligne indique la profondeur maximale estimée, puis l'état des mesures saisies
(aucune, prises en compte, ou illisibles : il faut au moins deux nombres croissants).

### Laser

| Réglage | Ce qu'il fait |
|---|---|
| **Vitesse (mm/min)** et **Puissance (%)** | Identiques à chaque passe. Trouvez-les avec la matrice de test en relief : la profondeur d'une passe dépend de la matière. |
| **Sens des lignes** | Le sens de gravure d'une passe à l'autre. **Sens inversé à chaque passe** (le choix proposé) répartit la chaleur et évite les traces. **Toujours dans le même sens**, **Alterné 0° / 90° (hachures croisées)** et **Tournant 0° / 45° / 90° / 135°** existent aussi ; les deux derniers sont plus longs à graver. |

### Découpe

| Réglage | Ce qu'il fait |
|---|---|
| **Découper autour du relief** | Une fois toutes les couches gravées, découpe un contour autour du relief. |
| **Forme** | **Rectangle**, **Cercle / ellipse** ou **Silhouette de l'image** (le contour du sujet). |
| **Marge (mm)** | La distance entre le bord du relief et la découpe. |

La vitesse, la puissance, les passes, la compensation du kerf, les ponts et les arcs d'entrée de cette
découpe sont ceux du **calque de découpe**, réglé dans l'étape **Configurer** (voir
[L'étape Configurer](configurer.md) et [Le kerf](../comprendre/kerf.md)). Sans calque en mode Découpe,
un message vous demande d'en ajouter un.

### Le bas de la colonne

Une ligne résume le travail : nombre de couches utilisées, nombre de passes et **temps estimé**
(sans les accélérations ni la découpe). Le bouton **Générer le G-Code du relief** calcule les passes et
les affiche dans l'étape **Graver**. L'envoi au laser se fait ensuite comme pour toute gravure : voir
[L'étape Graver](graver.md).

## Trouver la vitesse, la puissance et la profondeur par passe

La matrice de test a un mode prévu pour le relief : **Outils › Matrice de test**, mode **Relief**.

1. Chaque case de la matrice est un petit **escalier** : sa première bande est gravée une fois, la
   deuxième deux fois, et ainsi de suite jusqu'au nombre de **Paliers de l'escalier**.
2. Gravez la matrice sur une chute de votre matière.
3. Choisissez la case dont le fond est propre et les marches nettes. Dans l'aperçu de l'étape
   **Graver**, un clic sur cette case reprend sa vitesse et sa puissance dans la gravure en relief.
4. Mesurez la profondeur de chaque marche (jauge de profondeur ou pied à coulisse) : la première
   donne la **Profondeur par passe**, toutes ensemble forment les **Profondeurs mesurées**.

Le second temps, **Relief affiné (autour d'un réglage)**, grave une grille resserrée autour du
réglage trouvé, avec des bandes assez larges pour être mesurées facilement. Voir aussi
[La matrice de test](parametres.md#la-matrice-de-test).

## Exemple : un blason en relief dans du contreplaqué

1. **Outils › Gravure en relief**, puis chargez la carte de profondeur du blason.
2. **Largeur (mm)** : 80. La hauteur suit.
3. Le fond de l'image est gris foncé ? Cochez **Étirer le contraste automatiquement**, ou **Ignorer le
   fond (le laisser intact)**.
4. **Couches** : 10 ; **Passes par couche** : 1.
5. Avec la matrice de test en relief, vous avez trouvé 2 000 mm/min à 80 % et 0,08 mm par passe :
   saisissez ces valeurs. La profondeur maximale estimée s'affiche : 0,80 mm.
6. Regardez l'aperçu : le blason doit sortir en clair, les creux en sombre. Sinon, essayez **Inverser**.
7. Cochez **Découper autour du relief**, forme **Silhouette de l'image**, marge 2 mm.
8. Cliquez sur **Générer le G-Code du relief**, vérifiez le trajet dans **Graver**, faites un cadrage,
   puis lancez.

## Pièges et conseils

- **Rien n'est gravé** : à vos réglages, aucun point n'atteint la première couche. Vérifiez
  **Inverser**, la **Courbe de profondeur** et le **Point blanc**.
- **Toute la surface est creusée** : votre image n'a pas de vrai blanc. Cochez **Étirer le contraste
  automatiquement** ou baissez le **Point blanc**.
- **Le relief est bien moins profond que prévu** : la matière noircie arrête le laser. Ajoutez des
  passes avec prudence, ou saisissez les **Profondeurs mesurées**, qui en tiennent compte.
- **Le travail est long** : c'est normal, chaque couche est une gravure complète. Le temps estimé
  s'affiche avant de lancer ; moins de couches ou un relief plus petit le réduisent.
- **La fumée et la chaleur** : beaucoup de passes au même endroit chauffent la pièce. Un soufflage
  (air assist) aide, et la surveillance reste indispensable (voir les
  [règles de sécurité](../guide/securite.md)).
- **Le bois clair et homogène** (tilleul, érable, contreplaqué de bouleau) donne des reliefs plus
  réguliers qu'un bois aux veines marquées.
