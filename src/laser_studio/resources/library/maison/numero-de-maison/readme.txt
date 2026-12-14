================================================================================
  NUMÉRO DE MAISON
  Modèle de la bibliothèque Laser Studio Pro
================================================================================

Technique    : Gravure + découpe laser
Taille       : 130 × 80 mm

--------------------------------------------------------------------------------
  PRÉSENTATION
--------------------------------------------------------------------------------

Plaque de numéro à fixer sur une façade, un portail ou une boîte aux
lettres : un grand numéro, une ligne de texte dessous (nom de famille, rue,
nom de la maison) et deux trous de fixation de 4 mm.

La forme se choisit dans cette fiche (choix « Forme ») : rectangle arrondi,
ovale ou octogone.

Le numéro (champ « Numéro ») et la ligne de texte (champ « Nom ou rue »)
se saisissent dans cette fiche, avec leur police et leur taille. La police
par défaut, Rubik gras, est fournie avec Laser Studio Pro : elle est
disponible sur tous les ordinateurs. Le numéro fait 40 mm de haut de police :
il tient jusqu'à 3 chiffres ; pour 4 chiffres, réduire sa taille à 30 mm
environ.


--------------------------------------------------------------------------------
  GRAVER ET DÉCOUPER AVEC LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. Dans cette fiche, choisir la forme et saisir le numéro et le texte.
     L'onglet « Aperçu » montre la plaque telle qu'elle sera importée.

  2. Cliquer sur « Importer dans l'éditeur vectoriel ». La plaque arrive sur
     deux calques :
       - Gravure : le numéro et le texte (qui restent modifiables dans
         l'éditeur vectoriel) ;
       - Découpe : le contour et les deux trous.

  3. Dans l'onglet « Calques », choisir le profil matériau de votre
     planche (ou régler vitesse, puissance et passes de chaque calque).
     Exemples pour du contreplaqué de 4 à 6 mm (à tester sur une chute) :
       - Gravure : 2000–3000 mm/min, 40–60 %
       - Découpe : 300–600 mm/min, 90–100 %, plusieurs passes

  4. Vérifier que « Ordre de découpe sûr » est coché (Paramètres →
     Configuration GRBL) : la gravure est faite avant la découpe, et les
     trous avant le contour.

  5. Cliquer sur « GÉNÉRER LE G-CODE », contrôler le parcours dans l'onglet
     « Visualisation 2D G-Code », positionner la planche (« Cadrage »), puis
     « ENVOYER AU LASER ».


--------------------------------------------------------------------------------
  FINITION POUR L'EXTÉRIEUR
--------------------------------------------------------------------------------

  - Une plaque posée dehors doit être protégée : poncer, puis appliquer un
    vernis marin ou une lasure extérieure sur toutes les faces et les
    tranches, y compris dans les trous. Prévoir de la renouveler.
  - Peindre le numéro avant le vernis pour qu'il ressorte (peinture extérieure).
  - Fixer avec des vis inox ou des vis laitonnées à tête plate de 3,5 mm.
    Un contreplaqué « extérieur » ou « marine » résiste bien mieux à l'humidité.


--------------------------------------------------------------------------------
  POLICE
--------------------------------------------------------------------------------

  Rubik, des auteurs du projet Rubik, sous licence SIL Open Font License 1.1
  (texte dans resources/fonts/OFL-Rubik.txt).
