# Questions fréquentes

## Le logiciel

### Laser Studio Pro est-il vraiment gratuit ?

Oui : gratuit, sans compte, sans publicité, sans version payante cachée. C'est un logiciel libre, sous
licence GNU GPL version 3 ou ultérieure : vous pouvez l'utiliser, le copier, l'étudier et le modifier.
La page d'accueil explique [pourquoi il le restera](index.md#gratuit).

### Sur quels systèmes fonctionne-t-il ?

Windows 10 et 11, macOS (Apple Silicon et Intel), et Linux : Fedora, RHEL et ses dérivés, Debian,
Ubuntu, et les autres distributions par l'AppImage. Voir [Installation](installation.md).

### Faut-il une connexion à internet ?

Non. Laser Studio Pro fonctionne entièrement hors ligne, et n'envoie aucune donnée (pas de
télémétrie). Il ne se connecte à internet que dans trois cas, tous facultatifs :

- la détection du sujet par IA de Stencil Studio télécharge son modèle la première fois ;
- la bibliothèque de modèles se met à jour depuis GitHub, seulement quand vous cliquez sur
  **Télécharger** dans [sa fenêtre de mise à jour](aide/outil-bibliotheque.md#mettre-a-jour) ;
- une fois par jour au plus, il demande à GitHub s'il existe une nouvelle version du logiciel ou de
  nouveaux modèles, et affiche un message. Rien n'est envoyé sur vous, et rien ne s'installe tout seul.
  Pour le couper : **Fichier › Paramètres… › Langue et thème**, décochez **Prévenir quand une nouvelle
  version est disponible**.

La touche **F1** ouvre cette documentation en ligne ; une version à lire hors ligne peut être produite
depuis le dépôt (`python tools/build_docs.py zip`).

### En quelles langues est l'interface ?

Français, anglais, allemand et espagnol. Au premier lancement, l'interface prend la langue du
système (l'anglais si elle n'est pas parmi les quatre). Elle se change dans **Fichier › Paramètres… ›
Langue et thème** ; elle s'applique au prochain démarrage.

### Pourquoi Windows ou macOS affichent-ils un avertissement à l'installation ?

Parce que les fichiers ne sont pas signés numériquement : un certificat de signature coûte cher, et
les programmes qui en offrent aux logiciels libres demandent un projet déjà très connu. L'application
n'est pas dangereuse pour autant, à condition de la télécharger depuis la
[page des versions publiées](https://github.com/Jgood3d/laser-studio-pro/releases/latest) du projet.
La page [Installation](installation.md) explique comment passer l'avertissement de
[Windows](installation.md#windows) et de [macOS](installation.md#macos).

### Où sont enregistrés mes réglages ?

- **Vos projets** (`.lsp`) : là où vous les enregistrez.
- **Les préférences** (machine, calques, matériaux, langue, thème…) : dans le dossier de configuration
  de votre système (`~/.config/LaserStudioPro/` sous Linux, la base de registre sous Windows, les
  préférences de l'utilisateur sous macOS).
- **Les données** (sauvegarde automatique du projet, file d'attente, historique des gravures, macros,
  vos propres machines) : `%APPDATA%\LaserStudioPro\` sous Windows,
  `~/Library/Application Support/LaserStudioPro/` sous macOS, `~/.local/share/LaserStudioPro/` sous
  Linux.

Les profils matériaux s'exportent et s'importent en `.json` (étape **Configurer**), et les macros en
`.yaml` (**Paramètres › Macros**) : pratique pour changer d'ordinateur ou partager ses réglages.
Voir aussi [Mettre à jour, désinstaller](mettre-a-jour.md#donnees), qui explique aussi comment repartir
de zéro.

## Le graveur

### Mon graveur est-il compatible ?

S'il fonctionne avec **GRBL** et se branche en **USB**, très probablement : c'est le cas de la plupart
des graveurs à diode. Voir [Graveurs compatibles](materiel/graveurs-compatibles.md), qui explique aussi
comment s'en assurer et ce qui n'est pas pris en charge (lasers CO2 Ruida, galvo, fibre).

### Peut-on se connecter au graveur en Wi-Fi ?

Pas directement : Laser Studio Pro parle au graveur par le câble USB. Pour graver à distance, installez
le [Compagnon](compagnon.md) sur un Raspberry Pi (ou un PC) branché au graveur : Laser Studio Pro lui
envoie les travaux par le réseau.

### Le graveur affiche « Alarme », ou un message `error:…`

Voir [Erreurs et alarmes GRBL](materiel/erreurs-grbl.md) : chaque code y est expliqué, avec quoi faire.

### Mon graveur n'a pas de fins de course (pas de homing)

Aucun souci. Laser Studio Pro le détecte à la connexion et n'envoie plus jamais la commande de homing.
Placez la tête à la main au coin avant gauche avant d'allumer le graveur : ce sera l'origine. Voir
[Origine et cadrage](comprendre/origine-et-cadrage.md).

## Les fichiers

### Quels fichiers peut-on importer ?

- Dessins : **SVG** et **DXF**.
- Images : **PNG**, **JPEG**, **BMP**, **WebP** et **TIFF**.
- Projets Laser Studio Pro : **.lsp** (et les anciens projets `.json`).
- G-Code venu d'un autre logiciel (`.gcode`, `.nc`, `.txt`) : **Fichier › Importer un G-Code existant**,
  pour le voir et l'envoyer tel quel.

### Peut-on ouvrir un fichier LightBurn (.lbrn) ?

Non, ce format n'est pas lu. Dans LightBurn, exportez votre dessin en **SVG** ou en **DXF**, puis
importez-le dans Laser Studio Pro. Dans l'autre sens, **Fichier › Exporter le dessin vectoriel** enregistre
votre dessin en SVG ou en DXF.

### Quelle différence avec LightBurn ou LaserGRBL ?

LaserGRBL est un logiciel libre, pour Windows seulement, centré sur l'envoi d'images et de G-Code.
LightBurn est un logiciel payant, très complet, qui pilote aussi les lasers CO2 et galvo. Laser Studio
Pro est libre et gratuit, fonctionne sous Windows, macOS et Linux, et réunit dans un seul logiciel la
préparation des photos, un éditeur vectoriel, des outils qui fabriquent des objets (boîtes, puzzles,
porte-clés…) et le pilotage du graveur. Il ne pilote que les graveurs GRBL.

## La gravure

### Quels réglages de puissance et de vitesse choisir ?

Choisissez d'abord votre matériau dans la liste **Matériau** : il donne des valeurs de départ. Puis
gravez une **matrice de test** sur une chute de la même matière pour trouver les vôtres : voir
[Trouver les réglages](guide/trouver-les-reglages.md) et
[Vitesse, puissance et passes](comprendre/vitesse-puissance-passes.md).

### La gravure est floue, ou la découpe ne traverse pas

Une gravure floue ou large vient presque toujours de la mise au point : voir
[Focale et taille du point](comprendre/focale.md). Pour la découpe, ajoutez une passe ou baissez la
vitesse. D'autres cas sont dans [Ça ne marche pas, que faire](guide/depannage.md).

### La pièce découpée n'a pas les bonnes cotes

Le laser enlève une fine bande de matière : c'est le **kerf**. Voir [Le kerf](comprendre/kerf.md) pour
le mesurer et le compenser.

## Le projet

### Comment signaler un problème ou proposer une idée ?

Voir [Obtenir de l'aide](obtenir-de-l-aide.md) : e-mail du support, communauté WhatsApp, et page des
tickets du projet sur GitHub.

### Comment soutenir le projet ?

En le faisant connaître, en partageant vos gravures dans la communauté, en signalant les problèmes… ou
en offrant un café aux développeurs par la page [ko-fi](https://ko-fi.com/jb3dlaser) (le bouton à la
tasse, en haut à droite de la fenêtre, ou **Aide › À propos et soutien…**).

Un mot vous échappe ? Voir le [Glossaire](glossaire.md).
