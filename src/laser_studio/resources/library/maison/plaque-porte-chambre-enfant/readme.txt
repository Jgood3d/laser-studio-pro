================================================================================
  PLAQUE DE PORTE DE CHAMBRE D'ENFANT
  Modèle de la bibliothèque Laser Studio Pro
================================================================================

Technique    : Gravure + découpe laser
Taille       : 160 × 60 mm

--------------------------------------------------------------------------------
  PRÉSENTATION
--------------------------------------------------------------------------------

Plaque à fixer ou à suspendre à la porte d'une chambre d'enfant : un motif
gravé à gauche, le prénom à droite, et un trou à chaque extrémité (3,5 mm)
pour deux vis ou un ruban.

Le motif se choisit dans cette fiche (choix « Motif ») : étoiles, lune,
nuage ou cœur.

Le prénom se saisit dans cette fiche (champ « Prénom »), avec sa police et sa
taille. La police par défaut, Dancing Script, est fournie avec Laser Studio
Pro : elle est disponible sur tous les ordinateurs. Pour un prénom long,
réduire la taille (20 mm par défaut) : il doit tenir entre le motif et le
trou de droite.


--------------------------------------------------------------------------------
  GRAVER ET DÉCOUPER AVEC LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. Dans cette fiche, choisir le motif et saisir le prénom. L'onglet
     « Aperçu » montre la plaque telle qu'elle sera importée.

  2. Cliquer sur « Importer dans l'éditeur vectoriel ». La plaque arrive sur
     deux calques :
       - Gravure : le motif et le prénom (le prénom reste un texte
         modifiable dans l'éditeur vectoriel) ;
       - Découpe : le contour et les deux trous.

  3. Dans l'onglet « Calques », choisir le profil matériau de votre
     planche (ou régler vitesse, puissance et passes de chaque calque).
     Exemples pour du contreplaqué de 3 mm (à tester sur une chute) :
       - Gravure : 2000–3000 mm/min, 30–50 %
       - Découpe : 500–800 mm/min, 80–100 %, passes selon l'épaisseur

  4. Vérifier que « Ordre de découpe sûr » est coché (Paramètres →
     Configuration GRBL) : la gravure est faite avant la découpe, et les
     trous avant le contour. Ainsi, la plaque ne bouge pas avant la fin.

  5. Cliquer sur « GÉNÉRER LE G-CODE », contrôler le parcours dans l'onglet
     « Visualisation 2D G-Code », positionner la planche (« Cadrage »), puis
     « ENVOYER AU LASER ».

  Pour plusieurs enfants : importer la plaque, puis « Dupliquer en série »,
  changer chaque prénom, et « Imbrication auto » pour les répartir.


--------------------------------------------------------------------------------
  FINITION
--------------------------------------------------------------------------------

  - Poncer doucement les bords, puis passer une huile ou un vernis sans
    solvant (chambre d'enfant : vérifier qu'il convient aux jouets).
  - Peindre le motif et le prénom avec une peinture à l'eau, sur le bois
    gravé, pour les faire ressortir.
  - Fixer avec deux vis à tête plate de 3 mm, ou passer un ruban dans les trous.


--------------------------------------------------------------------------------
  POLICE
--------------------------------------------------------------------------------

  Dancing Script, de Impallari Type, sous licence SIL Open Font License 1.1
  (texte dans resources/fonts/OFL-DancingScript.txt).
