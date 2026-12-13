================================================================================
  FAIRE-PART DE NAISSANCE - CARTE MULTI-COUCHES
  Modèle de la bibliothèque Laser Studio Pro
================================================================================

Technique    : Gravure + découpe laser, 2 couches
Taille       : 2 pièces de 105 × 150 mm

--------------------------------------------------------------------------------
  PRÉSENTATION
--------------------------------------------------------------------------------

Une carte en deux couches, à superposer :
  - le FOND (à droite à l'import) : le prénom gravé, puis la date, l'heure, le
    poids, la taille et la ville ;
  - la FACE AVANT (à gauche à l'import) : même contour, percé d'une fenêtre
    qui laisse voir le prénom du fond.

La fenêtre se choisit dans cette fiche (choix « Fenêtre ») : étoile, cœur,
nuage ou ourson. Le prénom du fond se place seul au centre de la fenêtre
choisie : changer de fenêtre le replace.

Les textes se saisissent dans cette fiche, chacun avec sa police et sa taille :
Prénom (Dancing Script), puis Date, Heure, Poids, Taille et Ville (Rubik). Pour
une carte sans heure ni ville, supprimer ces textes dans l'éditeur vectoriel
après l'import (sélection, touche Suppr).

--------------------------------------------------------------------------------
  GRAVER ET DÉCOUPER AVEC LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. Dans cette fiche, choisir la fenêtre et saisir les textes. L'onglet
     « Aperçu » montre la pièce telle qu'elle sera importée.

  2. Cliquer sur « Importer dans l'éditeur vectoriel ». Le modèle arrive sur
     deux calques :
       - Gravure : sur le fond, le prénom et les informations ;
       - Découpe : les deux contours et la fenêtre de la face avant.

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

--------------------------------------------------------------------------------
  ASSEMBLAGE
--------------------------------------------------------------------------------

  - Découper les deux pièces dans la même planche, ou la face avant dans une
    autre couleur (bois foncé, carton, papier épais) pour un meilleur contraste :
    importer alors le modèle, et séparer les deux pièces dans l'éditeur.
  - Poser la face avant sur le fond, contours alignés, et coller aux quatre
    coins avec une colle à bois ; pour plus de relief, coller de petites cales
    (1–3 mm) entre les deux.
  - Le prénom est gravé sur le fond, à l'endroit de la fenêtre : vérifier sur
    l'aperçu que le prénom tient bien dans la fenêtre (réduire sa taille
    pour un prénom long).

--------------------------------------------------------------------------------
  POLICES
--------------------------------------------------------------------------------

  Dancing Script, de Impallari Type, et Rubik, des auteurs du projet Rubik,
  sous licence SIL Open Font License 1.1 (textes dans resources/fonts/).
