================================================================================
  ÉTIQUETTE CADEAU - PRÉNOM
  Modèle de la bibliothèque Laser Studio Pro
================================================================================

Technique    : Gravure + découpe laser
Taille       : 20 × 50 mm

--------------------------------------------------------------------------------
  PRÉSENTATION
--------------------------------------------------------------------------------

Étiquette à accrocher à un cadeau : un trou pour la ficelle en haut, un
décor ajouré en bas, et un prénom gravé dans la longueur.

Le décor se choisit dans cette fiche (choix « Décor ») : paquet cadeau ou
sapin.

Le prénom se saisit dans cette fiche (champ « Prénom »), avec sa police et sa
taille. La police par défaut, Dancing Script, est fournie avec Laser Studio
Pro : elle est disponible sur tous les ordinateurs. Pour un prénom long,
réduire la taille : il doit tenir entre le trou et le paquet.


--------------------------------------------------------------------------------
  GRAVER ET DÉCOUPER AVEC LASER STUDIO PRO
--------------------------------------------------------------------------------

  1. Dans cette fiche, saisir le prénom. L'onglet « Aperçu » montre
     l'étiquette telle qu'elle sera importée.

  2. Cliquer sur « Importer dans l'éditeur vectoriel ». L'étiquette arrive
     sur deux calques :
       - Gravure : le prénom (gravure remplie), qui reste un texte
         modifiable dans l'éditeur vectoriel ;
       - Découpe : le contour, le trou et le décor ajouré.

  3. Dans l'onglet « Calques », choisir le profil matériau de votre
     planche (ou régler vitesse, puissance et passes de chaque calque).
     Exemples pour du contreplaqué de 3 mm (à tester sur une chute) :
       - Gravure : 2000–3000 mm/min, 30–50 %
       - Découpe : 500–800 mm/min, 80–100 %, passes selon l'épaisseur

  4. Vérifier que « Ordre de découpe sûr » est coché (Paramètres →
     Configuration GRBL) : la gravure est faite avant la découpe, et les
     ajours avant le contour. Ainsi, l'étiquette ne bouge pas avant la fin.

  5. Cliquer sur « GÉNÉRER LE G-CODE », contrôler le parcours dans l'onglet
     « Visualisation 2D G-Code », positionner la planche (« Cadrage »), puis
     « ENVOYER AU LASER ».

  Pour toute la famille : importer l'étiquette, puis « Dupliquer en série »
  ou une importation par prénom, et « Imbrication auto » pour les répartir.


--------------------------------------------------------------------------------
  FINITION
--------------------------------------------------------------------------------

  - Passer une ficelle ou un ruban dans le trou.
  - Les petits morceaux du décor sont fins : découper sur une planche bien
    plate, et poncer doucement.


--------------------------------------------------------------------------------
  POLICE
--------------------------------------------------------------------------------

  Dancing Script, de Impallari Type, sous licence SIL Open Font License 1.1
  (texte dans resources/fonts/OFL-DancingScript.txt).
