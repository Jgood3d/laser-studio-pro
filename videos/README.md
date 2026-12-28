# Vidéos de présentation

Les vidéos de présentation de Laser Studio Pro se tournent toutes seules à partir d'un **scénario en Markdown** :
un outil lance l'application sur un écran virtuel, y fait les gestes du scénario avec le vrai pointeur, filme
l'écran, puis monte la vidéo : cartes d'ouverture, de chapitre, avant/après et de fin, capture du logiciel avec le
texte de l'étape dessous, raccourcis clavier affichés, zooms, cadres, accélérations, musique et voix off de
synthèse (facultative, voir « Voix off »). Le résultat est prêt
pour YouTube : MP4 H.264 1920 × 1080 à 30 images/s, son AAC, sous-titres `.srt` et description avec les chapitres
minutés (`-description.txt`).

- `videos/scenarios/` : les scénarios (`.md`), un par vidéo, numérotés dans l'ordre de la série
  (`01-prise-en-main.md`, `02-outil-bibliotheque.md`…) ; leurs traductions sont dans un sous-dossier par langue,
  sous le même nom (`videos/scenarios/en/01-prise-en-main.md`, voir « Vidéos dans une autre langue ») ;
- `videos/medias/` : les images ouvertes pendant les tournages, libres de droits (`SOURCES.md`) ;
- `videos/reglages-neutres.ini` : les réglages de départ de l'application pendant un tournage ;
- `tools/videos/` : les outils (`tourner.py` qui fait tout, `lecteur.py`, `touches.py`, `pilote.py`,
  `gestes.py`, `montage.py`), et `upload.py` qui envoie les vidéos sur YouTube ;
- les vidéos produites vont dans `build/videos/` (ignoré par git) : elles ne vont **jamais** dans le dépôt.

## Prérequis

Sous Linux, en plus de l'environnement Python du projet :

- **Xvfb** (écran virtuel) : `sudo dnf install xorg-x11-server-Xvfb` (Fedora) ou `sudo apt install xvfb` ;
- **xdotool** (clics et touches) : `sudo dnf install xdotool` ou `sudo apt install xdotool` ;
- **ffmpeg** (film et montage) : `sudo dnf install ffmpeg` (RPM Fusion) ou `sudo apt install ffmpeg`.

Le tournage n'utilise jamais votre écran ni vos réglages : l'application tourne sur un écran virtuel (`:99` par
défaut), avec un dossier de réglages neuf (option `--config-dir` de l'application), supprimé à la fin.

## Tourner une vidéo

```bash
python tools/videos/tourner.py videos/scenarios/graver-un-rectangle.md
```

La vidéo arrive dans `build/videos/graver-un-rectangle.mp4`, avec `graver-un-rectangle.srt` et
`graver-un-rectangle-description.txt` (titre, chapitres « 0:00 … » à coller dans YouTube, lien du dépôt). Un
scénario qui n'a que des cartes se monte sans rien filmer. Options :

| Option | Rôle |
|---|---|
| `--sortie DOSSIER` | dossier des vidéos (par défaut `build/videos/`, et `build/videos/<langue>/` pour un scénario dans une autre langue que le français) |
| `--ecran :98` | autre écran virtuel, si `:99` est déjà pris |
| `--sans-montage` | filmer seulement (film brut et timeline dans `build/videos/<nom>-tournage/`) |
| `--explorer` | capture de l'écran et liste des widgets visibles au démarrage, pour écrire un scénario |
| `--delai 300` | durée maximale du tournage, en secondes |

Pour remonter sans retourner (changer la musique ou le thème) :

```bash
python tools/videos/montage.py build/videos/graver-un-rectangle-tournage build/videos/essai.mp4 --musique musique.ogg
```

Avec `--scenario`, le remontage relit le scénario : l'en-tête (titre, sous-titre, voix, locuteur, débit…), les
textes affichés, les textes dits et les cartes. Pratique pour corriger un texte ou essayer une autre voix sans
refilmer (le temps du montage seul, deux à trois minutes pour la prise en main) :

```bash
python tools/videos/montage.py build/videos/01-prise-en-main-tournage build/videos/01-prise-en-main.mp4 \
    --scenario videos/scenarios/01-prise-en-main.md
```

Les étapes doivent rester les mêmes qu'au tournage : une étape ou une carte ajoutée, retirée ou changée de
nature (carte ↔ étape filmée), ou une action modifiée, demande de retourner.

En cas d'erreur, le tournage s'arrête avec le numéro de ligne du scénario ; `erreur.png` (capture de l'écran) et
`widgets-erreur.txt` (widgets visibles et leur texte) sont dans le dossier du tournage.

## Vidéos dans une autre langue

Une vidéo anglaise a son propre scénario, traduit, dans `videos/scenarios/en/` sous le même nom que le scénario
français. Seuls les textes changent : en-tête `langue: en` (l'application est alors filmée en anglais), titres,
textes affichés, lignes `voix:` et libellés des actions, écrits **tels que l'application anglaise les affiche**
(textes de `src/laser_studio/i18n/texts/`, clé `"en"`). Le vocabulaire des actions (`cliquer`, `onglet`,
`touche`…) et les titres des cartes (`ouverture`, `chapitre`, `avant/après`, `fin`) restent en français.
Les nombres des champs suivent la langue du système, pas celle de l'application : sous un système français, une
vidéo anglaise affiche « 300,00 mm », et c'est ce libellé qu'il faut écrire. Quand un libellé traduit devient
ambigu (deux éléments « None » à l'écran), un geste `python` placé à côté du scénario prend le relais
(`videos/scenarios/en/gestes_boule.py`). `tests/test_video_scenarios.py` vérifie que chaque traduction garde les
étapes et les actions du scénario français.

```bash
python tools/videos/tourner.py videos/scenarios/en/01-prise-en-main.md
```

La vidéo arrive dans `build/videos/en/`, à part des vidéos françaises ; la description YouTube et le crédit de la
voix sont en anglais. Les vidéos anglaises utilisent la voix `en_US-mike-medium` (voir « Voix off »).

## Format d'un scénario

```markdown
---
titre: Graver un rectangle en 1 minute
sous-titre: Laser Studio Pro · démonstration en mode simulation
langue: fr
simulation: 20
---

## Créer des formes

> 1. Créer des formes : « Dessiner texte et formes »

- cliquer « Dessiner texte et formes »
- outil Rectangle
- tracer de 100,130 à 200,70 mm
- touche Ctrl+Z
```

### En-tête

Entre deux lignes `---`, une clé par ligne (`clé: valeur`) :

| Clé | Rôle |
|---|---|
| `titre` | titre d'ouverture (obligatoire) |
| `sous-titre` | sous le titre |
| `langue` | langue de l'application et des noms de touches : `fr` (par défaut), `en`, `de`, `es` |
| `simulation` | vitesse du graveur simulé (`LASER_STUDIO_SIMULATION`, 20 par défaut) |
| `theme` | thème de l'application et des incrustations (`new_dusk` par défaut, voir `ui/app/theme.py`) |
| `musique` | fichier audio mixé sous la vidéo (chemin relatif au scénario), facultatif |
| `reglages` | réglages de départ à la place de `videos/reglages-neutres.ini` (chemin relatif au scénario) |
| `style` | `cadre` (par défaut) : capture réduite sur fond sombre, texte de l'étape dessous ; `plein` : capture plein écran, texte dans un bandeau |
| `voix` | voix de Piper pour la voix off : un nom (`fr_FR-upmc-medium`, cherché dans `~/.local/share/piper-voices/`) ou le chemin d'un `.onnx` ; par défaut `LSP_PIPER_VOIX`, sinon `fr_FR-upmc-medium` |
| `locuteur` | numéro du locuteur, pour une voix à plusieurs locuteurs (`fr_FR-upmc-medium` en a 2 : 0 « jessica », 1 « pierre ») ; par défaut `LSP_PIPER_LOCUTEUR`, sinon 1 |
| `debit` | débit de la voix off, de 0,5 à 2 : `1.2` parle 20 % plus vite, `0.9` plus lentement ; par défaut `LSP_PIPER_DEBIT`, sinon 1.1 |
| `pause-phrases` | silence entre deux phrases d'une même ligne de voix, en secondes (0 à 2) : `0.3` (par défaut) laisse respirer l'écoute, `0` enchaîne |

### Étapes et textes

- `## Titre` commence une séquence filmée ; `## 2. Titre` lui donne un numéro ;
- les lignes `> …` sont le texte de l'étape. Style `cadre` : sous la capture, le numéro en couleur d'accent, le
  titre en gras et ces lignes en gris (la précision), chacun sur deux lignes au plus, coupées au mot d'après la
  largeur réelle du texte dans la police Rubik. Un texte trop long pour deux lignes est écrit plus petit (jusqu'à
  70 %), puis coupé par « … » (le montage le signale) : `tests/test_video_scenarios.py` vérifie que tous les
  textes des scénarios tiennent en deux lignes sans réduction. Style `plein` : ces lignes seules, dans un bandeau
  en bas de l'image ;
- les lignes `voix: …` sont le texte dit par la voix off au début de l'étape ou de la carte (voir « Voix off ») ;
- `## ouverture`, `## chapitre N`, `## avant/après` et `## fin` sont des cartes (voir plus bas) ;
- le reste (prose, `# Titre`, commentaires `<!-- … -->`) est ignoré.

### Actions

Une action par ligne `- …`. Les libellés s'écrivent entre guillemets « », **tels qu'ils s'affichent**, dans la
langue du scénario (un retour à la ligne du bouton devient une espace). Les coordonnées sont en mm sur le plateau,
avec un point pour les décimales (la virgule sépare X et Y).

| Action | Effet |
|---|---|
| `cliquer « libellé »` | clic sur le bouton, la carte, l'onglet, l'élément de liste ou l'entrée de menu ouvert qui porte ce libellé ; à défaut, sur le cadre de groupe (« Connexion »), la liste déroulante (sa valeur affichée : « Personnalisé ») ou le champ (« 100,0 mm ») qui l'affiche, ou, en dernier, le widget dont l'infobulle, le texte d'invite ou le texte de bouton commence par ce libellé suivi d'un mot entier (« Homing » pour « Homing ($H) », « Importer » pour « Importer 6 pièces ») ; la même recherche sert à `survoler`, `zoomer sur` et `encadrer`, et un élément caché en bas d'un panneau défilant est d'abord amené à l'écran |
| `cliquer menu « Outils » › « Générateurs » › « Boîte »` | ouvre le menu de la barre puis chaque sous-menu, et clique la dernière entrée |
| `cliquer au plateau X,Y mm` | clic en un point du plateau de l'éditeur vectoriel (premier point d'une forme…) |
| `onglet Configurer` | change d'onglet (Préparer, Configurer, Graver, ou un onglet par son texte) |
| `outil Rectangle` | choisit un outil de l'éditeur par son nom (texte ou infobulle du bouton) |
| `tracer de X,Y à X,Y mm` | clic-glisser sur le plateau |
| `taper « texte »` | tape le texte au clavier (cotes d'une forme, nom…) ; sans lettres accentuées, que xdotool perd sur l'écran virtuel (« Noé » devient « No ») |
| `touche Ctrl+Z` | envoie un raccourci ; affiché dans un badge (voir plus bas) |
| `sélectionner le calque « Découpe »` | choisit la ligne de ce calque dans un tableau (onglet Configurer) |
| `survoler « libellé »` | amène le pointeur sur l'élément, sans cliquer |
| `survoler le plateau X,Y mm` | amène le pointeur sur un point du plateau |
| `pause N s` | attend N secondes (`pause 1.5 s`) |
| `attendre « libellé » visible` | attend que l'élément apparaisse (60 s au plus) |
| `accélérer ×N` / `vitesse normale` | la suite est accélérée N fois au montage (signalé par « ×N »), jusqu'à `vitesse normale` |
| `graver jusqu'à la fin` | sur l'onglet Graver : Connecter, Origine, Cadrer, Lancer, confirmation, compte à rebours, suivi de la gravure, boîte de fin fermée ; un texte incrusté par étape |
| `zoomer sur « libellé »` | zoom avant animé sur l'élément (position donnée par l'application), jusqu'à `dézoomer` |
| `dézoomer` | retour animé à l'écran entier |
| `encadrer « libellé »` | cadre ambré arrondi autour de l'élément, jusqu'à l'étape suivante |
| `bandeau en haut` / `bandeau en bas` | place le bandeau de texte de cette étape et des suivantes (en haut pour ne pas cacher le bas de l'écran) |
| `ouvrir le fichier « ../medias/photo.jpg »` | dans la boîte « Ouvrir » déjà affichée, choisit ce fichier (chemin relatif au scénario), copié d'abord dans un dossier neutre pour ne rien montrer de votre arborescence |
| `python module:fonction` | échappatoire, rare : appelle `fonction(gestes)` d'un module placé à côté du scénario (voir `tools/videos/gestes.py`) |

Une action inconnue, un libellé introuvable à l'écran ou une touche inconnue arrêtent le tournage avec le numéro
de ligne du `.md`. Le lecteur se vérifie sans écran : `tests/test_video_scenarios.py` lit tous les scénarios.

### Cartes

Une carte est un plan monté, sans rien filmer, sur fond sombre (police Rubik, accent bleu-vert, précisions en
gris). Les chemins des images sont relatifs au scénario ; une image absente donne une carte sans image, texte au
milieu (le montage le signale). Le titre d'une carte peut mettre des mots *entre étoiles* en couleur d'accent.

| Titre | Carte | Lignes possibles |
|---|---|---|
| `## ouverture : Une image *en couleur*` | titre gras sur la moitié gauche, sous-titre gris (`>`), photo sur la moitié droite avec un zoom lent | `image chemin`, `durée N s` (4 s) |
| `## chapitre 2 : Exporter` | grand numéro en accent, titre, précision (`>`) ; texte d'un côté, photo de l'autre | `image chemin`, `image à gauche` (à droite par défaut), `durée N s` (3 s) |
| `## avant/après` | deux photos et leurs légendes, un rideau glisse de l'une à l'autre | `avant « légende » chemin`, `après « légende » chemin` (obligatoires), `durée N s` (5 s) |
| `## fin` | bannière de Laser Studio Pro, « Gratuit et open source », adresse du dépôt | `durée N s` (4 s) ; `## fin : autre texte` et `>` remplacent les deux lignes |

Sans carte d'ouverture, la vidéo commence par une ouverture faite de l'en-tête (titre, sous-titre), sans image.
Les chapitres de la description YouTube sont les cartes d'ouverture et de chapitre s'il y en a au moins trois,
sinon les étapes filmées ; YouTube demande au moins 10 s entre deux chapitres, les plus serrés sont sautés.

```markdown
## ouverture : Graver un rectangle *en 1 minute*
> Au laser, avec Laser Studio Pro
- image photos/rectangle.jpg

## 4. Les réglages du calque
> Le rectangle est sur le calque Découpe : puissance, vitesse, passes
- onglet Configurer
- sélectionner le calque « Découpe »
- zoomer sur « Découpe »
- pause 2.5 s
- dézoomer

## avant/après
- avant « La gravure seule » ../../docs/result-black-layer.jpg
- après « Avec la couleur » ../../docs/result-ambient.jpg

## fin
```

### Touches

Les noms s'écrivent en français ou en anglais, reliés par `+` : `Ctrl`, `Maj` (`Shift`), `Alt`, `Entrée`
(`Enter`), `Échap` (`Esc`), `Tab`, `Espace`, `Retour arrière`, `Suppr`, `Haut`, `Bas`, `Gauche`, `Droite`,
`Début`, `Fin`, `F1` à `F12`, et toute touche d'un caractère (`Z`, `4`, `+`).

## Voix off

Une voix de synthèse peut lire un texte au début de chaque étape et de chaque carte. Le texte est dans le
scénario, en lignes `voix: …` (plusieurs lignes à la suite sont dites l'une après l'autre) :

```markdown
## 1. Le canevas vide

> Au lancement, Laser Studio Pro s'ouvre sur l'onglet Préparer
voix: Au démarrage, le plateau est vide.
voix: Le logiciel vous propose alors plusieurs façons de commencer.

- pause 1.5 s
```

Au montage, chaque texte devient un fichier WAV (gardé dans `build/videos/voix/`, refait seulement si le texte,
la voix ou un réglage changent), placé 0,4 s après le début de son étape ou de sa carte. Si la voix dure plus
longtemps que l'étape, la dernière image de l'étape reste figée le temps qu'il faut (une carte est allongée) :
une phrase n'est jamais coupée ni recouverte par la suivante. La musique éventuelle baisse pendant que la voix
parle. Les sous-titres `.srt` reprennent le texte dit, et la description YouTube se termine par le crédit de la
voix (et, pour une voix à partage identique comme `fr_FR-upmc-medium`, par la licence CC BY-SA 4.0 de la vidéo,
voir plus bas). Sans ligne `voix:`, rien ne change (piste silencieuse ou musique seule).

Conseils d'écriture : des phrases courtes, au vouvoiement, qui disent ce qui se passe à l'écran sans répéter le
texte affiché mot pour mot ; pas de sigle à épeler sans besoin. « G-Code », « GRBL », « SVG » sont lus lettre à
lettre correctement, « mm » et « % » sont lus en entier. Les marques d'italique ou de code (`*`, `` ` ``)
sont retirées du texte dit (sinon Piper lirait « astérisque ») ; les sous-titres gardent le texte tel quel.

### Installer Piper

Piper ([piper-tts](https://github.com/OHF-Voice/piper1-gpl)) s'installe dans un environnement Python à part,
**pas** dans celui du projet :

```bash
python3 -m venv ~/.local/share/piper-venv
~/.local/share/piper-venv/bin/pip install piper-tts
```

Attention : sous Fedora, la commande `piper` du système est un autre logiciel (réglage des souris, libratbag) ;
les outils n'appellent donc jamais `piper` par le PATH, seulement `~/.local/share/piper-venv/bin/piper`.

Puis la voix (le modèle `.onnx` et sa configuration `.onnx.json`), depuis
[rhasspy/piper-voices](https://huggingface.co/rhasspy/piper-voices) :

```bash
mkdir -p ~/.local/share/piper-voices && cd ~/.local/share/piper-voices
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/upmc/medium/fr_FR-upmc-medium.onnx
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/fr/fr_FR/upmc/medium/fr_FR-upmc-medium.onnx.json
```

`fr_FR-upmc-medium` (voix par défaut) a deux locuteurs, « jessica » (0) et « pierre » (1) ; les vidéos utilisent
« pierre » (locuteur 1, par défaut), avec un débit de 1,1 et 0,3 s entre les phrases : c'est la voix la mieux
comprise à l'écoute. Elle vient des corpus UPMC Jessica et Pierre
([marytts/upmc-pierre-data](https://github.com/marytts/upmc-pierre-data)), sous licence **CC BY-SA 4.0** :
l'attribution est obligatoire, et le partage dans les mêmes conditions aussi. Une vidéo qui contient cette voix est
donc elle-même publiée sous **CC BY-SA 4.0** : la description YouTube se termine d'office par le crédit de la voix
et par une ligne qui l'indique (YouTube ne propose que la licence CC BY : la ligne de la description précise la
licence exacte).

Pour les vidéos anglaises, `en_US-mike-medium` (masculine, américaine, un seul locuteur : `locuteur: 0`), du jeu
de données [OHF-Voice/voice-datasets](https://github.com/OHF-Voice/voice-datasets), sous licence **CC0** (aucune
condition ; le crédit figure quand même dans la description). C'est, parmi les voix anglaises masculines
publiables, la mieux reconnue par une reconnaissance vocale ; les autres ont une licence non commerciale
(`en_US-ryan`, `en_US-hfc_male`, `en_GB-alan`) ou à partage identique (`en_GB-northern_english_male`) :

```bash
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/mike/medium/en_US-mike-medium.onnx
curl -LO https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/mike/medium/en_US-mike-medium.onnx.json
```

`fr_FR-siwis-medium` (féminine, une seule locutrice enregistrée en studio, jeu de données SIWIS, CC BY 4.0) reste
utilisable avec `voix: fr_FR-siwis-medium` et `locuteur: 0` ; certaines phrases y sont moins compréhensibles.
`fr_FR-mls-medium` (125 locuteurs, Multilingual LibriSpeech, CC BY 4.0) est déconseillée : enregistrée à partir
de livres audio, elle bredouille sur les phrases courtes (« Bienvenue dans Laser Studio Pro. »), quel que soit le
locuteur. Pour une autre voix, voyez sa fiche (`MODEL_CARD`) sur piper-voices.

### Réglages

| Réglage | Rôle | Par défaut |
|---|---|---|
| `LSP_PIPER` | exécutable de Piper | `~/.local/share/piper-venv/bin/piper` |
| `voix:` (en-tête), sinon `LSP_PIPER_VOIX` | voix : nom dans `~/.local/share/piper-voices/` ou chemin d'un `.onnx` | `fr_FR-upmc-medium` |
| `locuteur:` (en-tête), sinon `LSP_PIPER_LOCUTEUR` | numéro du locuteur | `1` |
| `debit:` (en-tête), sinon `LSP_PIPER_DEBIT` | débit de parole, de 0,5 à 2 (option `--length-scale` de Piper) | `1.1` |
| `pause-phrases:` (en-tête) | silence entre deux phrases, en secondes (option `--sentence-silence` de Piper) | `0.3` |

Si un scénario a des voix et que Piper ou la voix manquent, `tourner.py` s'arrête **avant** de filmer, avec ce
qui manque et un renvoi à cette section (`montage.py` aussi, pour un remontage).

## Raccourcis affichés, à la manière de Blender

Chaque `touche …` (et chaque `taper « … »`, en un bloc) affiche un badge en bas de la capture (au-dessus du
bandeau en style `plein`) : les touches en « keycaps »
(`Ctrl` `+` `Z`), dans la langue du scénario (Ctrl, Maj, Entrée, Échap en français ; Ctrl, Shift, Enter, Esc
en anglais), suivies du nom de l'action quand l'application le connaît (« Ctrl + Z · Annuler »). Le badge
apparaît en fondu et disparaît après 1,5 s ; des touches rapprochées s'empilent (trois au plus, la plus récente
en bas, les précédentes estompées), une même touche répétée devient « ×2 ».

Un clic sur un bouton ou une entrée de menu qui a un raccourci clavier affiche aussi ce raccourci
(« F5 · Générer », « R · Rectangle ») : les spectateurs apprennent les raccourcis en regardant.

## Réglages pendant le tournage

L'application démarre avec un dossier de réglages neuf (`--config-dir`), où `videos/reglages-neutres.ini` est
copié comme `UIConfig.ini` (format INI de Qt : clés de `[General]`, sous-clés dans leur section, par exemple
`[first_steps]` `show_at_launch=false`). La langue et le thème de l'en-tête passent devant. Rien n'est lu ni
écrit dans les réglages de la personne qui tourne la vidéo. Les boîtes « Ouvrir » sont celles de Qt (jamais la
boîte du bureau, qui montrerait vos signets) et s'ouvrent dans un dossier temporaire neutre (`lsp-videos`), où
`ouvrir le fichier` copie le fichier demandé.

Les images des scénarios sont dans `videos/medias/`, avec leur origine, leur auteur et leur licence dans
`videos/medias/SOURCES.md` : seulement des médias libres (domaine public, CC0), sans personne reconnaissable.

## Envoyer sur YouTube

`tools/videos/upload.py` envoie les vidéos sur la [chaîne Laser Studio Pro](https://www.youtube.com/@LaserStudioPro),
avec leur titre, leur description, leur langue, leurs sous-titres et leur vignette (l'image du titre). Elles arrivent en **privé** : on les relit dans
YouTube Studio, puis on les publie à la main ; ou bien `--publier-le` laisse YouTube les rendre publiques à la date
donnée, une par jour. Au-delà de trois vidéos publiées en peu de temps, YouTube peut couper
les notifications aux abonnés pendant 24 heures.

Les bibliothèques de Google s'installent dans un environnement Python à part, **pas** dans celui du projet :

```bash
python3 -m venv ~/.local/share/youtube-venv
~/.local/share/youtube-venv/bin/pip install google-api-python-client google-auth-oauthlib
```

Il faut aussi, une seule fois, un projet dans la [console Google Cloud](https://console.cloud.google.com) où
« YouTube Data API v3 » est activée, et un identifiant OAuth de type « Application de bureau », enregistré dans
`~/.config/lsp-videos/client_secret.json` (jamais dans le dépôt). Le premier envoi affiche une adresse à ouvrir
dans une fenêtre de navigation privée : s'y connecter et choisir la chaîne Laser Studio Pro. Le script refuse
toute autre chaîne.

La connexion se fait avec le compte Google du **propriétaire** de la chaîne : un accès donné dans YouTube Studio
(gestionnaire, éditeur) [ne permet pas de passer par l'API](https://support.google.com/youtube/answer/9481328).

```bash
~/.local/share/youtube-venv/bin/python tools/videos/upload.py build/videos --essai
~/.local/share/youtube-venv/bin/python tools/videos/upload.py build/videos --playlist "Tutoriels"
```

| Option | Rôle |
|---|---|
| vidéos ou dossiers | les `.mp4` à envoyer ; d'un dossier, toutes les vidéos qui ont leur description |
| `--essai` | montrer ce qui serait envoyé, sans se connecter |
| `--visibilite` | `private` (par défaut), `unlisted` (non répertoriée) ou `public` |
| `--publier-le "2026-12-29 18:00"` | rendre la première vidéo publique à cette date (heure locale), les suivantes à la suite ; les dates déjà prises ou passées sont sautées |
| `--intervalle JOURS` | jours entre deux vidéos (1 par défaut, 0 : toutes à la même date) |
| `--licence` | `youtube` (standard, par défaut en français : la voix est en CC BY-SA) ou `creativeCommon` (Creative Commons - Attribution, par défaut dans les autres langues) |
| `--playlist TITRE` | ajouter les vidéos à cette playlist, créée si besoin (une langue à la fois) |

La langue vient du dossier : `en` ou un nom qui finit par `-en` pour l'anglais, sinon le français. Une confirmation
est demandée avant l'envoi. En cas de coupure ou de limite atteinte, relancer la même commande : elle n'envoie que ce
qui manque (`~/.config/lsp-videos/uploads.json`). Une vidéo déjà mise à la main sur la chaîne, reconnue à son titre ou
à son nom de fichier, est laissée telle quelle. Une vidéo refaite n'est pas renvoyée : YouTube ne remplace pas un
fichier ; il faut supprimer l'ancienne sur YouTube et sa ligne dans `uploads.json`, et la nouvelle change d'adresse.
