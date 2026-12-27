# Plusieurs graveuses en parallèle

Sur une graveuse d'un Compagnon, **Envoyer au laser** ouvre un onglet de
suivi pour cette gravure, au nom de la graveuse : aperçu 2D de son G-code
avec la tête et les traits déjà gravés, progression, et ses boutons
**Pause** / **Reprendre**, **Arrêter** et **Arrêt d'urgence**. Le panneau
**Graveur** se libère aussitôt : préparez le job suivant, choisissez une
autre graveuse (du même Compagnon ou d'un autre) et lancez-le ; chaque
gravure a son onglet.

Une graveuse dont l'onglet est ouvert est grisée dans la liste des ports :
fermez son onglet (la croix) pour la choisir à nouveau. Fermer l'onglet
d'une gravure pas finie demande confirmation et ne l'arrête pas : elle
continue sur le Compagnon. L'**Arrêt d'urgence** de l'en-tête (F9)
arrête toutes les gravures en cours ; celui d'un onglet n'arrête que la
sienne. De même, **Pause** / **Reprendre** de l'en-tête vaut pour toutes,
celui d'un onglet pour la sienne seulement. Une graveuse occupée par son
onglet ne peut pas être reconnectée au panneau.

**Lancer la file** (onglet *File d'attente* du panneau du bas) envoie toute
la file dans **un seul** onglet de gravure, sur la graveuse du panneau (USB
ou Compagnon) : il montre le job en cours et sa place dans la file
(« Job 2/5 »), son état et sa progression. Chaque job qui se termine bien
lance le suivant ; le premier qui échoue (arrêt, alarme, coupure) arrête
la file, et l'onglet montre où. La graveuse reste occupée, grisée dans la
liste des ports, jusqu'à la fin de la file. Finie, la file se vide ;
arrêtée, elle reste dans l'onglet *File d'attente*.

Quand la file vient d'un dessin réparti sur plusieurs plateaux, elle s'arrête
après chacun : l'onglet affiche **Changez la matière**. Placez la nouvelle
plaque, puis cliquez sur **Matière en place : continuer** ; rien ne démarre
sans ce clic. Si vous arrêtez la file à ce moment, seuls les plateaux qui
restent à graver y sont gardés.

Une gravure USB arrêtée avant la fin (arrêt, alarme, coupure) se reprend
depuis son onglet : **Reprendre depuis Graver** ferme l'onglet, rend le
graveur au panneau du bas avec son point d'arrêt, et ouvre **Graver**, où le
bloc *Lancement* mène à **Déverrouiller**, **Origine**, puis **Reprendre le
job** (F8). La reprise part alors dans un nouvel onglet de gravure : son
aperçu montre le job entier avec les lignes déjà gravées, et l'historique
des gravures note « reprise ligne N ». Une reprise ne se lance qu'une fois.
Le panneau du bas doit être libre (déconnectez d'abord un autre
graveur), et après une coupure il faut attendre que le port soit rouvert.

Une gravure d'un Compagnon **interrompue** (arrêt d'urgence, coupure, erreur
du graveur) se reprend de la même façon : **Reprendre depuis Graver** ferme
l'onglet, connecte le panneau du bas à cette machine et ouvre **Graver**.
Une gravure annulée ne se reprend pas. Plus généralement, connecter le
panneau à une machine d'un Compagnon dont la dernière gravure a été
interrompue la propose à la reprise : même bloc *Lancement*, même
confirmation, même F8. C'est le Compagnon qui reprend la gravure, et il
refuse :

- une reprise sans nouvelle prise d'origine si la position a été perdue :
  faites **Origine**, puis reprenez. Seule une machine dont les réglages
  lus disent qu'elle n'a pas de prise d'origine ($22=0) reprend sans elle,
  avec l'avertissement habituel ; dans le doute (réglages illisibles),
  l'origine est exigée ;
- une seconde reprise de la même gravure, même si deux postes cliquent en
  même temps.

Seule la dernière gravure de la machine est proposée : si une autre a suivi,
la pièce a sans doute changé ; les plus anciennes restent dans l'historique
de l'onglet **Compagnon**. Un Compagnon trop ancien pour faire ces
vérifications est signalé : Laser Studio exige alors lui-même l'origine, et
vous invite à mettre le paquet du Compagnon à jour.

Les gravures déjà en cours sur les Compagnons au démarrage de Laser Studio
(lancées avant de le fermer, ou depuis un autre poste) rouvrent chacune leur
onglet, avec leur G-code téléchargé depuis le Compagnon et ce qui est déjà
gravé. De même, connecter le panneau **Graveur** à une graveuse qui grave
ouvre l'onglet de sa gravure et libère le panneau.

Un graveur USB a lui aussi son onglet de suivi : le panneau **Graveur** lui
passe la liaison série déjà ouverte (sans la rouvrir, l'origine est gardée)
et se libère pour un autre graveur. Ce poste envoie lui-même les lignes :
l'onglet ne se ferme pas tant que la gravure n'est pas finie ou arrêtée, et
quitter Laser Studio l'arrête. En fermant l'onglet, le graveur revient dans
le panneau, toujours connecté ; après un arrêt, **Reprendre** du panneau
repart de là où la gravure s'est arrêtée.
