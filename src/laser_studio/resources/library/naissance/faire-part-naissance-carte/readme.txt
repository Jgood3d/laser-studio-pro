================================================================================
  FAIRE-PART DE NAISSANCE - CARTE
  Modèle de la bibliothèque Laser Studio Pro
================================================================================

Technique    : Gravure + découpe laser
Taille       : 105 × 150 mm

--------------------------------------------------------------------------------
  PRÉSENTATION
--------------------------------------------------------------------------------

Carte à plat : le prénom en grand au centre, un décor gravé au-dessus (et une
petite frise en bas), puis la date, l'heure, le poids, la taille et la ville
en petit.

Le décor se choisit dans cette fiche (choix « Décor ») : étoiles, nuages ou
lune.

Les textes se saisissent dans cette fiche, chacun avec sa police et sa taille :
Prénom (Dancing Script), puis Date, Heure, Poids, Taille et Ville (Rubik). Pour
une carte sans heure ni ville, supprimer ces textes dans l'éditeur vectoriel
après l'import (sélection, touche Suppr).

--------------------------------------------------------------------------------
  GRAVER ET DÉCOUPER AVEC LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. Dans cette fiche, choisir le décor et saisir les textes. L'onglet
     « Aperçu » montre la pièce telle qu'elle sera importée.

  2. Cliquer sur « Importer dans l'éditeur vectoriel ». Le modèle arrive sur
     deux calques :
       - Gravure : le décor, le prénom et les informations (des textes modifiables dans l'éditeur vectoriel) ;
       - Découpe : le contour de la carte.

  3. Dans l'onglet « Calques », choisir le profil matériau de votre
     planche (ou régler vitesse, puissance et passes de chaque calque).
     Exemples pour du contreplaqué de 3 mm (à tester sur une chute) :
       - Gravure : 2000–3000 mm/min, 30–50 %
       - Découpe : 500–800 mm/min, 80–100 %, passes selon l'épaisseur

  4. Vérifier que « Ordre de découpe sûr » est coché (Paramètres →
     Configuration GRBL) : la gravure est faite avant la découpe, et les
     ouvertures avant le contour.

  5. Cliquer sur « GÉNÉRER LE G-CODE », contrôler le parcours dans l'onglet
     « Visualisation 2D G-Code », positionner la planche (« Cadrage »), puis
     « ENVOYER AU LASER ».

  Pour envoyer la carte à toute la famille : importer le modèle, puis
  « Dupliquer en série » et « Imbrication auto ».

--------------------------------------------------------------------------------
  FINITION
--------------------------------------------------------------------------------

  - Poncer doucement les bords. Colorer la gravure à la peinture à l'eau ou à
    l'encre pour la faire ressortir, ou laisser le bois nu.
  - Un contreplaqué de peuplier ou de bouleau de 3 mm se grave très net.

--------------------------------------------------------------------------------
  POLICES
--------------------------------------------------------------------------------

  Dancing Script, de Impallari Type, et Rubik, des auteurs du projet Rubik,
  sous licence SIL Open Font License 1.1 (textes dans resources/fonts/).
