# Laser Studio Pro

Laser Studio Pro est plus qu'un logiciel de gravure : c'est un véritable
**studio de création**. Vous y préparez vos images, dessinez ou importez
vos formes, créez des objets prêts à découper (boîtes, puzzles, boules de
Noël, porte-clés…), puis vous pilotez votre graveur laser jusqu'à la pièce
terminée.

Depuis l'application, cette aide s'ouvre dans votre navigateur avec la touche
**F1** ou par le menu **Aide › Documentation**.

Au premier démarrage, la fenêtre **Premiers pas** propose quatre étapes :
choisir votre machine dans le catalogue, vous connecter, faire un homing et
essayer un cadrage. Chaque étape se coche quand elle est faite. Elle revient
tant que « Afficher au démarrage » reste coché, et s'ouvre aussi par
**Aide › Premiers pas**.

Pour poser une question, partager vos gravures ou soutenir le projet,
**Aide › À propos et soutien** réunit l'adresse e-mail du support, le QR code
de la communauté WhatsApp (à scanner avec votre téléphone, ou son lien à
cliquer depuis l'ordinateur) et la page ko-fi.

## ⚠ Avertissement de sécurité

> **Un graveur laser est une machine dangereuse qui ne doit jamais
> fonctionner sans surveillance.**
>
> - Restez à côté de la machine pendant toute la durée du travail : une
>   flamme peut apparaître en quelques secondes. Gardez un extincteur à
>   portée de main.
> - Portez des lunettes de protection adaptées à la longueur d'onde de
>   votre laser, et faites-les porter aux personnes présentes.
> - Aérez ou aspirez les fumées. Ne gravez jamais de PVC ni de vinyle :
>   ils dégagent des gaz toxiques et corrosifs.
> - Vérifiez le tracé dans l'onglet *Graver* avant de
>   lancer un travail.
>
> L'utilisateur reste seul responsable des fichiers envoyés à sa machine.

## Sommaire

**Pour bien démarrer**

- [Visite de l'interface](../interface.md) : ce que vous voyez à l'écran
- [Guide de démarrage](../guide/index.md) : sécurité, premier démarrage, réglage du graveur, premiers
  projets pas à pas
- [Glossaire](../glossaire.md) : les mots du laser et du logiciel

**Préparer un travail**

- [Comment graver une image](graver-une-image.md) : photo, dessin
- [Comment graver ou découper avec une image vectorielle](graver-decouper-vectoriel.md) : l'éditeur
  vectoriel et toutes ses commandes
- [Images vectorielles](images-vectorielles.md) : qu'est-ce qu'un vecteur ?
- [Les outils](outils.md) : bibliothèque, générateurs, série, imbrication…

**Régler et graver**

- [Comprendre les calques et les matériaux](calques-et-materiaux.md)
- [Comprendre les différents modes de gravure](modes-de-gravure.md) : puissance fixe ou variable, surbalayage
- [L'étape Configurer](../reference/configurer.md), [L'étape Graver](../reference/graver.md) et
  [Les paramètres](../reference/parametres.md)
- [La caméra](camera.md), [Les macros](macros.md) et [Graveuses en parallèle](graveuses-en-parallele.md)

**En cas de problème**

- [Journal de diagnostic](journal-de-diagnostic.md), [Erreurs et alarmes GRBL](../materiel/erreurs-grbl.md)
  et [Questions fréquentes](../faq.md)

## Premiers pas

1. **Connectez le graveur** : branchez le câble USB, allumez le graveur, puis cliquez sur
   **Connecter** dans l'étape *Graver* ; faites ensuite l'**Origine** (le homing, le retour de la tête à
   son point de départ) si votre machine a des fins de course.
2. **Mettez votre travail sur le plateau**, dans l'étape *Préparer* : importez une photo, un dessin SVG
   ou DXF, partez d'un modèle, ou dessinez directement.
3. **Dites au laser quoi faire** : chaque élément est sur un calque (gravure, marquage, découpe), dont
   l'étape *Configurer* règle la vitesse et la puissance d'après votre matériau.
4. **Vérifiez l'aperçu** dans l'étape *Graver* : le G-code (les instructions envoyées au graveur) est
   calculé tout seul.
5. **Cadrez** (**F6**) pour voir où le laser va passer, puis **lancez** le travail, et restez à côté.

Si le câble USB est débranché, la pastille passe à « Graveur déconnecté » :
rebranchez, reconnectez-vous et refaites un homing. Si le graveur est éteint
alors que le câble reste branché, elle affiche « Ne répond pas » et les
commandes sont grisées ; tout revient dès que le graveur est rallumé, mais le
homing est à refaire, la position n'étant plus fiable.

À côté du port, choisissez la **vitesse** de la liaison, en bauds :
115 200 convient à la plupart des graveurs, d'autres demandent 250 000 ou
une valeur plus ancienne (9 600 à 57 600). Choisissez-la dans la liste ou
tapez-en une autre ; la dernière qui a marché est retenue.

À la connexion, le logiciel attend jusqu'à 10 secondes que le graveur
réponde, sans le redémarrer. S'il ne répond pas, vérifiez le port, la
vitesse et qu'aucun autre logiciel (LightBurn, LaserGRBL…) n'utilise ce
port.

En cas de problème, **Aide › Journal de diagnostic…** montre votre
installation, le lancement du logiciel et les essais de connexion au
graveur : cliquez sur **Copier** et collez le texte dans votre message au
support. Il ne contient ni vos dessins ni vos fichiers.

Les sections suivantes expliquent les notions utilisées par l'application.

## Les trois façons de travailler au laser

Tout travail au laser repose sur trois opérations.

**La gravure** : le laser balaie une surface, ligne après ligne, et noircit
ou creuse la matière. C'est ainsi que l'on reproduit une photo, un logo
plein ou un texte en aplat.

**La découpe** : le laser suit un contour, lentement et avec beaucoup de
puissance, en une ou plusieurs passes, jusqu'à traverser la matière. C'est
ce qui détache la pièce de la plaque.

**Le marquage** : le laser suit lui aussi un contour, mais avec peu de
puissance. Il laisse un trait fin à la surface, sans traverser : contour
décoratif, repère d'assemblage, ligne de pliage…

## Les calques

Dans Laser Studio Pro, ces trois opérations sont réalisées par des
**calques** (*layers*). Chaque élément de votre travail est rangé sur un
calque, et c'est le calque qui dit au laser comment le traiter.

Trois calques de base existent toujours : **Gravure**, **Découpe** et
**Marquage**. Ils ne peuvent pas être supprimés (on les désactive s'ils ne
servent pas). Vous pouvez en ajouter d'autres, par exemple deux gravures
plus ou moins foncées.

Chaque calque a ses réglages, dans l'onglet *Configurer*. La liste montre
l'essentiel ; le volet de droite montre les autres réglages du calque choisi,
seulement ceux qui servent dans son mode (cliquez sur une ligne pour le
choisir) :

![L'onglet Configurer](images/onglet-calques.jpg)

| Réglage           | Rôle |
|-------------------|------|
| Mode              | *Gravure remplie*, *Découpe* ou *Marquage (contour)* |
| Puissance (%)     | Force du laser. Plus elle est élevée, plus la trace est profonde |
| Vitesse (mm/min)  | Vitesse de la tête. Plus elle est lente, plus le laser chauffe la matière |
| Passes            | Nombre de fois où le travail est répété, utile pour découper une matière épaisse |
| Actif             | Un calque décoché n'est pas envoyé au graveur |
| Écart entre les lignes | Volet, gravure remplie : distance entre deux lignes de gravure (voir ci-dessous) |
| Surbalayage       | Volet, gravure remplie : la tête dépasse un peu du dessin pour graver à vitesse constante |
| Commande laser    | Volet : *M3 fixe*, *M4 dynamique* ou *Auto* (voir ci-dessous) |

**Le remplissage.** En gravure remplie, la surface est couverte de lignes
parallèles. Le *pas de remplissage* est l'écart entre ces lignes : trop
grand, on voit des rayures ; trop petit, on brûle la matière et le travail
est plus long. Il peut être lié à la taille du point du laser : il se met
alors à jour tout seul quand vous changez de lentille ou de focale.

**Puissance continue ou adaptative.** En mode *M3 fixe*, le laser garde la
même puissance tout le temps. En mode *M4 dynamique*, il adapte sa
puissance à la vitesse réelle de la tête : dans les angles, où la tête
ralentit, il chauffe moins, ce qui évite les points brûlés. *Auto* reprend
le choix fait dans **Fichier › Paramètres › Configuration GRBL**.

**L'ordre des calques** compte : ils sont exécutés de haut en bas. Placez
la découpe en dernier, pour que la pièce ne bouge pas pendant la gravure.

Pour aller plus loin : [Comprendre les calques et les
matériaux](calques-et-materiaux.md) et [Comprendre les différents modes de
gravure](modes-de-gravure.md).

## Les trois onglets principaux

Les trois onglets sont des boutons dans l'en-tête, en haut de la fenêtre. Sur
la même rangée, à droite, une petite barre d'outils : **Ouvrir un projet**,
**Estimer** le temps de gravure, puis le **plein écran** (F11). Le G-Code se
calcule tout seul en ouvrant **Graver** ; pour le lancer à la main : menu
*Job* › *Générer* (F5). Le reste est dans les menus (**Estimer** et la **file d'attente** sont
aussi dans le menu *Job*) et dans la recherche (F3). Clic droit sur la barre :
**Personnaliser la barre d'outils…** pour y mettre les icônes de votre choix.
Au-delà de cinq, les suivantes passent dans le menu **…** au bout de la barre.
Une barre déjà personnalisée garde ses icônes.

**Préparer** : l'éditeur. Importez un fichier
SVG, DXF ou une image (photo, dessin, logo), ajoutez du texte et des formes, arrangez le tout sur le
plateau, puis attribuez chaque élément à un calque de gravure, de découpe
ou de marquage. Voir [Comment graver ou découper avec une image
vectorielle](graver-decouper-vectoriel.md) et [Comment graver une
image](graver-une-image.md) ; pour comprendre ce qu'est un
dessin vectoriel, lisez la page [Images vectorielles](images-vectorielles.md).
Au-dessus du dessin, la barre d'édition suit l'objet choisi ; à droite
restent toujours visibles le zoom (**−** et **+**), l'interrupteur **Vue
laser**, la liste **Matériau** et le menu **Affichage** (fond caméra,
accroche).

La liste **Matériau** de **Préparer** est la même que la liste **Profil
matériau** de **Configurer** : choisir un matériau à l'un des deux endroits
le choisit aussi à l'autre et applique ses réglages aux calques. Le canevas
de **Préparer** reste neutre ; l'aperçu de **Graver** montre la gravure aux
couleurs du matériau (il l'indique dans son cadre **Affichage**), et les
images que vous n'avez jamais retouchées reçoivent le **préréglage
d'image** qu'il propose, comme celles importées ensuite. Le matériau est
enregistré dans le projet et retrouvé au démarrage suivant.

**Configurer** : la gestion des calques et des **profils
matériaux**. Un profil matériau (bois, bambou, cuir, verre, ardoise…)
regroupe les réglages de tous les calques pour ce support. Créez un profil
par matière, ajustez chaque calque, puis il suffit de choisir la matière
pour retrouver les bons réglages. Les profils s'exportent et s'importent
pour les partager. Voir [Comprendre les calques et les
matériaux](calques-et-materiaux.md).

**Graver** : l'aperçu du G-Code généré, la position du job sur le
plateau et la durée estimée, avant de lancer la gravure. La légende de
l'aperçu (déplacements, traits gravés, segments de chaque calque) est dans
le cadre **Affichage** de la colonne de droite.

En tête de sa colonne de droite, le bloc **Lancement** a un seul bouton,
dont le texte dit ce qu'il reste à faire : **Connecter**, **Origine**
(seulement si la machine gère le homing et qu'il n'est pas fait),
**Calculer le G-Code**, **Cadrer**, puis
**Lancer** ; pendant une gravure, **Pause** ou **Reprendre**, et
**Déverrouiller** en cas d'alarme. Il fait exactement ce que font les
boutons du panneau du bas, avec la même confirmation de sécurité avant de
lancer. À l'étape **Cadrer**, le petit bouton **Lancer sans cadrer** sert à
regraver une pièce déjà en place. À l'étape **Origine**, le petit bouton
**Passer l'origine** n'envoie rien au graveur et passe à l'étape suivante :
sans origine, le zéro du job est la position de la tête à la mise sous
tension du graveur, ou celle posée par **Placer l'origine ici** (cadre
*Jobs*). Ce choix vaut jusqu'à la déconnexion, une alarme ou une perte de
position ; l'origine est ensuite redemandée. Le cadrage est redemandé dès que la
position du job ou le G-Code change. Quand il change de rôle (sauf pour
**Pause**), le bouton reste inactif un court instant, pour qu'un double clic
ne fasse rien de plus ; et un clic ne fait jamais que ce qu'annonçait le
bouton au moment du clic.

Le G-Code se calcule tout seul quand la page **Graver** est affichée et qu'il
manque ou ne correspond plus au dessin, puis un court instant après chaque
changement (dessin, calques, réglages, position). Ce calcul ne fait que
remplir l'aperçu : il ne cadre, n'envoie et ne déplace jamais rien. Revenir
sur **Graver** sans rien avoir changé ne recalcule rien, et un G-Code importé
ou retouché à la main n'est jamais remplacé. Pendant le calcul, **Annuler**
l'arrête aussitôt et garde le G-Code d'avant ; il ne repart alors qu'au
prochain changement. Le calcul part quelle que soit sa durée, même pour une
grande photo : la barre de progression le suit.
Rien ne se calcule tout seul pendant une gravure. Un job interrompu qui
attend sa reprise n'empêche pas le calcul : sa reprise garde le G-Code tel
qu'il est parti. Une question du calcul (vitesse au-delà de la limite, tracés en
double) s'affiche dans le bloc au lieu d'ouvrir une fenêtre : le bouton de
calcul la pose ; votre réponse vaut ensuite pour la même situation jusqu'à
la fermeture. Un dessin vide affiche **Rien à graver**.

Un G-Code périmé (le dessin ou les réglages ont changé depuis son calcul) ou
en cours de calcul ne part jamais au graveur, ni par le bouton, ni par le
menu, la file d'attente, **Répéter** ou le Compagnon. Seule la reprise d'un job
interrompu (**F8**, **Reprendre le job**) renvoie le G-Code tel qu'il était
parti : un G-Code recalculé n'aurait plus le point d'arrêt à la même ligne.

Après une alarme, un arrêt d'urgence ou une coupure en pleine gravure, le
bloc mène à la reprise dans l'ordre que la sécurité impose : **Déverrouiller**
s'il y a une alarme, **Origine** si la position est perdue (obligatoire ici :
sans elle, la fin du job serait gravée décalée ; une origine passée avant
l'incident est redemandée), puis **Reprendre le job**, qui fait exactement
comme **F8** (reprise au point d'arrêt, avec la confirmation et le compte à
rebours). Tant que la reprise n'est pas possible, une note rappelle qu'un job
attend. Le petit bouton **Abandonner la reprise** ramène le bloc au parcours
normal sans rien envoyer, avec de nouveau **Passer l'origine** ; la reprise
reste possible par **F8** jusqu'au prochain envoi.

Si vous changez un réglage après l'arrêt (luminosité d'une image, puissance
d'un calque, position…), le G-Code se recalcule comme d'habitude et le gros
bouton reprend le parcours normal (**Cadrer**, **Lancer**) : une nouvelle
gravure, depuis le début, avec vos nouveaux réglages. **Reprendre le job**
reste proposé juste en dessous, avec une phrase qui le rappelle : il repart
au point d'arrêt avec les réglages d'avant. Lancer la nouvelle gravure
abandonne la reprise de l'ancienne.

Quand rien ne peut partir, le bloc dit pourquoi : graveur non connecté, en
alarme ou occupé, ou G-Code à **Recalculer** parce que le dessin ou les
réglages ont changé depuis le calcul. Si le calcul s'arrête (rien à graver,
objets sur un calque désactivé, surbalayage qui sortirait du plateau), la
raison s'affiche en rouge dans le bloc (la page **Graver** s'ouvre si vous
avez lancé le calcul depuis une autre page), avec un bouton vers la page où la
régler (*Préparer*, *Configurer* ou *Configuration GRBL*) ; elle reste aussi
dans la barre d'état et le journal, et s'efface au calcul suivant ou dès
que le dessin ou les réglages changent. Les questions de sécurité (vitesse
au-delà de la limite de la machine, confirmation et compte à rebours avant
l'envoi) restent des fenêtres.

D'autres onglets s'ouvrent depuis le menu *Outils* et se ferment par leur
croix : *Vectorisation d'image* (une image devient un dessin vectoriel),
*Séparation couleur / verre* et *Gravure en relief*. Voir aussi
[La vectorisation d'image](../reference/vectorisation.md),
[La séparation couleur / verre](../reference/separation-couleur-verre.md) et
[La gravure en relief](../reference/gravure-en-relief.md).

**Le panneau du bas**, comme celui de VS Code, n'apparaît que sous l'étape
**Graver** :
**Graveur** (connexion, déplacements de la tête, lancement et suivi du
travail), **Console G-Code** et **File d'attente**. Replié, il ne montre
que ses onglets ; un clic sur l'un d'eux, **Ctrl+J** ou
un clic sur la pastille du graveur, en bas à droite (son état y est écrit :
« Prêt », « En marche », « Alarme »… ; pendant des gravures lancées dans
leurs onglets, « 1 gravure en cours » ou « N gravures en cours », ajouté à
l'état de la graveuse du panneau s'il en tient une autre), le déplie, en passant à l'étape
**Graver** s'il le faut. Il est
déplié la première fois qu'on passe à **Graver**, et se déplie tout seul quand une gravure démarre et en cas d'alarme.

## Le G-code

Une fois tout réglé, il reste à **générer le G-code** : Laser Studio Pro
transforme l'image et les éléments vectoriels en commandes GRBL, la langue
que comprend votre graveur laser (déplacements, vitesse, puissance). Avant
de lancer le travail, vérifiez le tracé dans l'onglet *Graver* : vous y voyez le chemin du laser et la durée estimée.

Le bouton **Simuler** (▶, à droite de l'aperçu) rejoue le parcours du laser
en une quinzaine de secondes, dans l'ordre où il sera gravé.

**Cadrer** fait faire à la tête le tour du travail, laser allumé à 0,5 %
pour voir le parcours sans marquer la matière : le rectangle qui contient
tout le travail (**F6**), ou le tour au plus près de ce qui sera gravé ou
découpé, creux compris (**Maj+F6**, après avoir généré le G-code). Si le point
ne s'allume pas, augmentez la **Puissance du cadrage** dans *Configuration
GRBL* (1 ou 2 %).

**Centre de la gravure** (le point blanc dans un rond) allume le laser à la
même puissance, immobile au centre de ce qui sera gravé ou découpé, en X et
en Y : pratique pour retrouver le milieu d'une médaille ronde et y poser
la pièce. Le laser s'éteint tout seul au bout de 30 secondes, ou d'un second
clic sur le bouton.

Survolez un bouton : son infobulle donne aussi son raccourci clavier.

Vous ne trouvez pas une action ? Tapez **F3** ou **Ctrl+Maj+P** (ou *Aide ›
Rechercher une action…*), puis quelques lettres de son nom, sans vous soucier
des accents. La liste dit où chaque action se trouve et donne son raccourci ;
choisissez avec les flèches, **Entrée** lance, **Échap** ferme. Une action
grisée est impossible pour l'instant : la raison est écrite à côté. Ce qui
déplace le graveur ou allume le laser n'est jamais lancé d'ici : Entrée vous
montre le bouton, à vous de cliquer.

Le menu **Job** regroupe les raccourcis : **F5** générer, **F6** et
**Maj+F6** cadrer, **Ctrl+Entrée** envoyer au laser, **F7** pause, **F8**
reprise (après une pause ou un arrêt), **F9** arrêt d'urgence.

Dès qu'un graveur est connecté (USB ou Compagnon), le bouton rouge
**ARRÊT D'URGENCE** apparaît en haut à droite de la fenêtre, sur les trois
pages. Un clic fait exactement comme **F9** : le graveur s'arrête tout de
suite, et les gravures des onglets de suivi aussi. Il garde toujours sa
taille, quelle que soit la largeur de la fenêtre.

Chaque gravure lancée a son onglet, en haut à côté des étapes. Dès qu'il y
en a plus d'une, elles sont regroupées derrière un seul bouton
**Gravures (N) ▾** : son menu liste chaque gravure avec son avancement, et
un clic ouvre son onglet ; la croix à côté du bouton ferme la gravure
affichée.

Pendant une gravure, un bouton **Pause** apparaît juste à gauche, lui aussi
sur toutes les pages. Comme l'arrêt d'urgence, il vaut pour TOUTES les
gravures en cours, celles des onglets de suivi comprises : un clic les met
toutes en pause, et le bouton devient **Reprendre** ; un second clic les
reprend toutes. Si certaines tournent encore et d'autres sont déjà en pause,
il affiche **Pause** : la mise en pause passe d'abord. Il ne fait rien
d'autre (ni cadrage, ni lancement, ni reprise d'un job interrompu : celle-ci
reste au bloc *Lancement* et à **F8**). Une gravure qui n'a pas encore
démarré sur un Compagnon ne peut pas encore être mise en pause.

À sa gauche, une pastille dit en un mot l'état du graveur : **Connecté**,
**En gravure** (avec le pourcentage), **En pause**, **Alarme**, **Ne répond
pas**, **Reconnexion…**, **Origine en cours** ou **Occupé**. Elle montre
aussi une gravure lancée dans un onglet de suivi (USB ou Compagnon) ; s'il y
en a plusieurs, la première, et son infobulle compte les autres. L'infobulle
donne la machine et le port ; un clic ouvre **Graver**, ou l'onglet de la
gravure suivie. Elle disparaît quand aucun graveur n'est connecté.

Après la confirmation, un **compte à rebours** de 5 secondes laisse le temps
de mettre vos lunettes de protection, avec un bip doux à chaque seconde :
**Annuler** (ou Échap) arrête tout. Sa durée se règle dans *Configuration
GRBL* (0 pour le désactiver, sur une machine fermée par exemple).

Pendant une gravure, un homing ou un cadrage, un bouton rouge **Arrêt
d'urgence** reste dans la barre d'outils, même panneau du graveur replié.

Si vous changez un réglage après avoir généré le G-code, la barre d'état
affiche **⚠ G-Code à régénérer** (cliquez dessus pour régénérer), et l'ancien
G-code n'est plus envoyé tant qu'il n'est pas recalculé.

Dans les panneaux de réglages, la molette fait défiler le panneau : elle ne
modifie un champ qu'après un clic dedans.

Au clavier, **Tab** passe d'un champ ou d'un bouton au suivant : celui qui a
le focus est entouré (ou souligné pour un onglet), et **Espace** l'active.

Si un travail s'arrête avant la fin (alarme, arrêt, coupure de courant), le
bouton vert de reprise (**F8**) ou **Reprendre le job** (cadre Jobs du
panneau du graveur) le relance là où il s'était arrêté, dans un nouvel
onglet de gravure : la tête revient laser éteint au point exact de l'arrêt, puis
continue. Après une coupure de courant, ce point n'a pas pu être relu : les
derniers traits avant l'arrêt sont alors regravés. Après une alarme (arrêt
d'urgence compris), faites d'abord un homing ou déverrouillez le graveur
(`$X`) : la reprise vous le rappelle tant que ce n'est pas fait.

Avant l'envoi, une seule fenêtre réunit l'avertissement de sécurité, les
points à vérifier (lignes à risque, graveur sans homing, dépassement du plateau)
et la question. Les réussites (projet enregistré, G-code exporté, fichier
importé…) s'affichent simplement dans la barre d'état.

Les projets s'enregistrent avec l'extension **.lsp** (Fichier ›
Enregistrer). **Ctrl + S** (ou le bouton Enregistrer) enregistre sans
question, à la place du fichier du projet ; la boîte d'enregistrement ne
s'ouvre que pour un projet jamais enregistré. Pour **renommer** un projet,
changez son nom en haut de la fenêtre : Ctrl + S l'enregistre sous ce
nouveau nom, dans le même dossier (l'ancien fichier reste), et **Entrée**
dans le nom ouvre la boîte d'enregistrement, ce nom proposé, pour choisir
un autre dossier. Les anciens projets en .json s'ouvrent toujours ; leur
prochain enregistrement écrit un .lsp du même nom, à côté, sans toucher à
l'ancien fichier. Un projet .lsp glissé sur la fenêtre
s'ouvre directement, et un double-clic sur un .lsp dans le gestionnaire de
fichiers ouvre Laser Studio Pro avec ce projet.

**Ctrl + Maj + S** (Fichier › Enregistrer le projet sous…) choisit un autre
nom ou un autre dossier ; annuler ne change rien au projet. **Ctrl + N**
(Fichier › Nouveau projet) repart d'un plateau vide : le dessin, les guides,
les paramètres de croquis, le nom du projet, les étapes d'annulation et le
G-code généré s'effacent, les décalages du job reviennent à zéro et le point
d'ancrage reprend celui du profil machine ; la machine, les calques, les matériaux et les réglages du
relief restent. Une gravure en cours continue.

Si le projet a changé depuis son dernier enregistrement, Laser Studio Pro
propose de l'enregistrer avant un nouveau projet, une ouverture ou la
fermeture : **Oui** l'enregistre, **Non** abandonne les changements,
**Annuler** ne touche à rien. Un projet inchangé, ou vide et jamais
enregistré, ne pose pas de question. Ouvrir un projet efface les étapes
d'annulation et le G-code du précédent ; un projet illisible laisse le
vôtre comme il était.

Un G-code venu d'un autre logiciel qui modifierait la configuration du
graveur (`$130=…`, `$RST=*`) ou dépasserait la puissance maximale n'est
envoyé qu'après votre confirmation, lignes en cause affichées.

Après quelques gravures sur la même machine, la durée estimée est recalée
sur les durées réelles (« recalé sur N gravures »).

Dans le G-code, la puissance et la vitesse d'un calque s'écrivent par
exemple `S1000 F3000` : `S` est la puissance du laser, `F` la vitesse de
déplacement en mm/min.

> ⚠ **Avant chaque lancement** : la machine est surveillée, les lunettes
> sont portées, l'aspiration fonctionne.
