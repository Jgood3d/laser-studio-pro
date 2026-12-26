# L'étape Configurer

**Configurer** dit au laser **quoi faire** de chaque élément (les calques) et **avec quelle force**
(le matériau). On y vient après avoir préparé son dessin, avant de graver.

![L'étape Configurer : la liste des calques à gauche, les réglages du calque choisi à droite](../images/screenshots/05-onglet-configurer.png)

## En haut : le matériau

- **Profil matériau** : la matière sur laquelle vous gravez (contreplaqué 3 mm, MDF 4 mm, acrylique
  3 mm, ardoise / carrelage, cuir 2 mm…, ou vos propres profils). C'est le même choix que la liste
  **Matériau** de **Préparer** : changer l'un change l'autre. Choisir un matériau applique d'un coup sa
  puissance, sa vitesse, ses passes et son écart entre les lignes à tous les calques ; le dessin, lui,
  ne change pas.
- **Couleurs** : la couleur de la matière et celle de la gravure, pour que l'aperçu de **Graver** ressemble
  au résultat.
- Les icônes à droite : **Nouveau profil…**, **Supprimer le profil**, **Exporter les profils (.json)…**
  et **Importer des profils (.json)…**, pour sauvegarder ou partager vos réglages.

Vos réglages sont enregistrés automatiquement dans le profil choisi, machine par machine.

## À gauche : la liste des calques

Une ligne par calque, exécutés **de haut en bas** :

| Colonne | Rôle |
|---|---|
| **Couleur** | la couleur des éléments de ce calque sur le canevas |
| **Nom** | « Gravure », « Découpe », « Marquage », ou le nom que vous lui donnez |
| **Mode** | **Gravure remplie** (balayage ligne par ligne), **Découpe**, **Marquage (contour)** ou **Perforation** (traits et vides, pour plier ou détacher) |
| **Puissance (%)**, **Vitesse (mm/min)**, **Passes** | la force du laser, voir [Vitesse, puissance et passes](../comprendre/vitesse-puissance-passes.md) |
| **Actif** | un calque désactivé n'est pas envoyé au graveur |

Les boutons à droite de la liste ajoutent un calque, suppriment celui qui est choisi (les trois calques
de base ne se suppriment pas, ils se désactivent) et le montent ou le descendent. Placez la découpe en
dernier : la pièce ne doit pas bouger pendant la gravure.

## À droite : les réglages du calque choisi

Cliquez sur une ligne : le volet de droite montre les autres réglages de ce calque, **seulement ceux qui
servent dans son mode**. Changer le mode ne fait perdre aucun réglage.

- Gravure remplie : **Écart entre les lignes (mm)**, **Sens des lignes**, **Surbalayage**, **Graver objet
  par objet** ;
- Découpe : **Ponts de maintien**, **Compenser la saignée (mm)**, **Arc d'entrée et de sortie** (voir
  [Le kerf](../comprendre/kerf.md)) ;
- Perforation : **Longueur d'un trait (mm)** et **Longueur d'un vide (mm)** ;
- Découpe, marquage et perforation : **Rampe : puissance de la dernière passe (%)** ;
- pour tous : **Commande laser** (**Auto (global)**, **M4 dynamique** ou **M3 fixe**, voir
  [Modes de gravure](../aide/modes-de-gravure.md)) et **Air assist (soufflage)**, qui allume le soufflage
  pendant le calque.

## Pour aller plus loin

- [Comprendre les calques et les matériaux](../aide/calques-et-materiaux.md) : le détail de chaque
  réglage, et ce qui est propre à chaque matériau.
- [Trouver les réglages pour une matière](../guide/trouver-les-reglages.md) : la matrice de test.
