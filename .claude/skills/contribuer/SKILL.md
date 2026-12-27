---
name: contribuer
description: Règles pour modifier Laser Studio Pro (code, traductions, documentation, ressources) - mettre le dépôt à jour avant tout changement (gh repo sync ou git pull), coder dans src/, respecter modèle / vue / contrôleur, suivre PEP 8, mettre la documentation à jour, vérifier avant de commiter. À suivre dès qu'une demande touche un fichier du dépôt, même petite (« corrige », « ajoute », « change le texte », « fais un commit »), et surtout quand Julien, qui débute avec git, travaille sur le dépôt.
---

# Contribuer à Laser Studio Pro

Julien, propriétaire du dépôt (Jgood3d sur GitHub), n'est pas développeur et
apprend git. Parle-lui simplement, en français, sans jargon, et explique en une
phrase ce que fait chaque commande git avant de la lancer. Quand quelque chose
cloche (retard, conflit, fichier écrasé), corrige-le calmement, sans reproche.

Le dépôt de référence est `Jgood3d/laser-studio-pro`. Les branches de travail
partent de `Dev` et y reviennent par une pull request.

## 1. Mettre le dépôt à jour, avant tout changement

Pourquoi : un commit fait depuis une copie trop ancienne remet en place des
fichiers que d'autres ont déplacés ou supprimés, et efface leur travail sans
que personne ne s'en aperçoive. Un hook (`.claude/hooks/verifier-depot-a-jour.sh`)
refuse d'ailleurs toute modification tant que la branche est en retard.

À faire au début de chaque tâche, avant de toucher un fichier :

1. **Repérer les remotes.** `git remote -v` : le dépôt principal est celui dont
   l'adresse contient `Jgood3d/laser-studio-pro` (souvent `origin`, parfois
   `upstream` chez un contributeur). On l'appelle `<principal>` ci-dessous.
2. **Vérifier qu'il n'y a pas de travail en cours.** `git status`. S'il y a des
   fichiers modifiés et pas encore commités, montre-les à Julien et demande-lui
   ce qu'il veut en faire (les commiter d'abord, en général). Ne lance jamais
   `git stash`, `git reset`, `git checkout -- <fichier>` ni `git clean` sans son
   accord : ces commandes peuvent faire disparaître son travail.
3. **Récupérer la branche distante.**
   - Si `gh` est installé et connecté (`gh auth status` répond sans erreur) :
     `gh repo sync --source Jgood3d/laser-studio-pro --branch <branche>`.
     Jamais `--force` : il écraserait les commits locaux.
   - Sinon : `git pull --ff-only <principal> <branche>`.
   - Si la commande refuse parce que les deux côtés ont avancé (« diverging »,
     « not possible to fast-forward ») : explique la situation à Julien, puis,
     avec son accord, `git pull --no-rebase <principal> <branche>`.
4. **Récupérer Dev.** Si la branche n'est pas `Dev` (ni `main`) :
   `git fetch <principal>` puis `git merge <principal>/Dev`. En cas de conflit,
   montre les fichiers concernés, explique les deux versions et choisis avec
   Julien ; pour un fichier que `Dev` a découpé ou supprimé, c'est presque
   toujours la version de `Dev` qu'il faut garder, en y reportant ses ajouts.
5. **Si sa pull request est déjà fusionnée** (`gh pr list --head <branche>
   --state merged`), propose plutôt une branche neuve :
   `git switch -c <nouvelle-branche> <principal>/Dev`.

Sans réseau, le hook laisse passer : préviens Julien que le dépôt n'a pas pu
être vérifié. S'il demande explicitement de travailler sans mise à jour, tu
peux écrire `date +%s > .git/claude-verif-a-jour` (valable 15 minutes).

## 2. Coder dans `src/`

- Le code de l'application vit dans `src/laser_studio/`, celui de Stencil
  Studio dans `src/stencil_studio/`, et ce qu'ils partagent dans
  `src/laser_common/`. Tout nouveau fichier Python va là, dans le dossier qui
  correspond à son rôle (voir la section 3).
- Les outils de l'éditeur vectoriel (boîte, puzzle, porte-clés…) sont des
  plugins : un dossier par outil dans `src/laser_studio_plugins/tools/`. Pour
  créer, modifier ou déplacer un outil, suis le skill `plugins` (règles de
  séparation entre l'application et ses plugins).
- À la racine, seuls restent `main.py` (qui ajoute `src/` au chemin), les
  `tests/`, les `tools/`, le `packaging/` et la documentation : pas de code
  de l'application à la racine, sinon il manque dans les paquets (RPM, pip).
- Ressources (images, polices, icônes, bibliothèque de modèles) :
  `src/laser_studio/resources/`, chargées avec `find_resource`.
- Ne recrée pas un fichier supprimé et ne copie pas un fichier depuis une autre
  copie du projet (archive, autre dossier, ancienne version) : repars du
  fichier actuel et applique-lui la modification.

## 3. Modèle / vue / contrôleur

Le projet quitte progressivement les mixins (classes qui partagent toutes le
`self` de la fenêtre) pour séparer trois rôles. Tout nouveau code suit ce
découpage ; on n'ajoute pas de nouveau mixin ni de logique dans `main_window.py`.

| Rôle | Où | Ce qu'il fait | Ce qu'il ne fait pas |
|---|---|---|---|
| Calcul pur | `gcode/`, `image/`, `vector/`, `camera/`, et `src/laser_common/` (dont `grbl/`) | géométrie, G-Code, traitement d'image, commandes GRBL | aucun import de PyQt6 (sauf exceptions déjà notées dans ARCHITECTURE.md) ; testable sans écran |
| Modèle | `models/` | les données et leur état (`QObject` qui émet un signal quand elles changent : `VectorDocument`, `LayersModel`, `MachineConfig`…) | pas de widget, pas de boîte de dialogue |
| Vue | `ui/` (onglets `ui/tabs/`, dialogues `ui/dialogs/`, widgets `ui/widgets/`, éditeur `ui/vector_editor/`) | affiche le modèle, émet des signaux quand l'utilisateur agit | pas de calcul métier, pas d'accès au port série ni aux fichiers du projet |
| Contrôleur | `controllers/` | reçoit les signaux de la vue, agit sur le modèle et les services (graveur, job, projet) | ne construit pas de widget ; les questions à l'utilisateur passent par `self.dialogs` (`UserDialogs`) |

En pratique :
- Un contrôleur est un objet ordinaire qui reçoit ce dont il a besoin à sa
  création (modèle, vue, fonctions) ; il ne va pas chercher des attributs de la
  fenêtre principale au hasard.
- La vue et le contrôleur se parlent par signaux Qt (`pyqtSignal`), branchés là
  où ils sont créés.
- Toute modification de géométrie sur le canevas appelle `push_undo_snapshot()`
  avant de changer quoi que ce soit (annuler / refaire).
- Tout texte affiché passe par `tr("clé")`, avec la clé dans les quatre langues
  de `src/laser_studio/i18n/texts/` (fr, en, de, es), dans le module de la zone
  concernée (vector, box, machine, image…) ; pour un outil déjà déplacé dans
  son dossier de plugin, dans son `texts.py`.
- Un seul style de libellé, dans les quatre langues :
  - majuscule au premier mot seulement (« Temps estimé », pas « Temps Estimé ») ;
    les noms propres gardent la leur (G-Code, GRBL, Laser Studio Pro) ;
  - l'unité entre parenthèses avant les deux-points : « Largeur (mm) : » ;
  - en français, une espace avant « : », « ; », « ? » et « ! », des guillemets
    « », et « … » en un seul caractère ; pas d'espace avant les deux-points en
    anglais, en allemand ni en espagnol ;
  - pas de mot anglais dans un texte français quand le mot français existe
    (« Décalage X », pas « Offset X ») ;
  - réutiliser un libellé qui existe déjà (`git grep '"fr": "Largeur :"'`)
    plutôt que d'en créer un presque pareil ;
  - ne pas changer un libellé marqué comme relu dans les anciens projets
    (commentaire au-dessus de la clé) : c'est une valeur enregistrée.
- Avant d'ajouter une méthode, cherche si elle existe déjà ailleurs
  (`git grep "def nom_de_la_methode"`) : pas de doublon entre l'ancien et le
  nouveau code.

`ARCHITECTURE.md` décrit le rôle de chaque dossier et de chaque fichier :
lis la partie concernée avant de créer un fichier.

## 4. PEP 8, autant que possible

- Noms : `snake_case` pour les fonctions, méthodes et variables,
  `CamelCase` pour les classes, `MAJUSCULES` pour les constantes.
- Le code s'écrit en anglais : noms de fonctions, de classes, de variables et
  de constantes, docstrings (style Google : `Args:`, `Returns:`, `Raises:`),
  commentaires, docstrings des tests. Restent en français, ou dans les quatre
  langues : les textes affichés (par `tr()`), la documentation du site, les
  messages de commit et les descriptions de MR. Un nom français existant ne se
  renomme pas en passant : seulement dans un changement dédié, et jamais s'il
  est enregistré dans un projet, un réglage ou un fichier de l'utilisateur, ou
  s'il fait partie de l'API des plugins.
  ruff contrôle les docstrings de tout `src/`, `stencil_studio` compris :
  présence (D100 à D104) et paramètres d'une rubrique `Args:` (D417).
- Lignes de 120 caractères au plus (la règle du projet, plus souple que les 79
  de PEP 8), indentation de 4 espaces, deux lignes vides entre les fonctions
  de premier niveau.
- Imports en tête de fichier, un par ligne, sans `import *` ; un import placé
  dans une fonction (pour accélérer le démarrage, ou éviter une boucle) porte
  un commentaire qui dit pourquoi.
- Pas de `except:` nu : attraper une exception précise.
- Les commentaires expliquent pourquoi plutôt que ce que fait la ligne. Des
  commentaires encore en français restent du code existant : en anglais pour
  tout commentaire écrit ou modifié.
- N'en profite pas pour reformater des fichiers entiers : seul le code que tu
  touches suit ces règles, pour que les changements restent lisibles.

Si `ruff` ou `pycodestyle` est installé, lance-le sur les fichiers modifiés
(`ruff check --line-length 120 <fichiers>` ou
`pycodestyle --max-line-length=120 <fichiers>`) et corrige ce qui concerne
tes lignes.

## 5. Mettre la documentation à jour

Dans le même commit que le code, selon ce qui change :

| Changement | Fichier |
|---|---|
| Nouveauté ou correction visible par l'utilisateur | un fichier à soi dans `changelog.d/` : `<sujet>.ajoute.md`, `.modifie.md` ou `.corrige.md` (voir `changelog.d/README.md`) ; ne pas écrire dans `CHANGELOG.md`, rempli à la publication |
| Nouveau fichier, fichier déplacé ou rôle changé | `ARCHITECTURE.md` (arborescence et tableau des rôles) et la liste « Structure du projet » de `CONTRIBUTING.md` |
| Changement du `README.md` (anglais, présentation, installation, captures) | la même chose dans `README_FR.md`, en français |
| Nouvelle fonction ou fonction modifiée dans l'interface | sa page du site de documentation, `documentation/aide/*.md` (F1 l'ouvre dans le navigateur ; vérifier avec `python tools/build_docs.py build`) |
| Nouveau texte d'interface | clés dans `i18n/texts/<zone>.py` (ou le `texts.py` du plugin), dans les quatre langues |

Écris pour l'utilisateur dans `changelog.d/` et l'aide (ce qu'il voit et ce
qu'il peut faire), pour le développeur dans ARCHITECTURE.md.

## 6. Vérifier avant de commiter

1. Tests : `QT_QPA_PLATFORM=offscreen python tools/run_tests.py --strict`
   (sous Windows : `set QT_QPA_PLATFORM=offscreen` puis
   `py tools/run_tests.py --strict`). Comme la CI ; il charge nos polices
   avant le premier test (sinon, sous Fedora, le Rubik du système vide les
   textes de certains tests). Ajoute un test pour ce que tu as corrigé ou
   ajouté, dans `tests/`.
2. `python tools/check_ui_attributes.py` (attributs utilisés mais jamais créés)
   et `python tools/check_translations.py` (clés manquantes).
3. **Rien de supprimé n'est revenu.** Compare ce qui va être commité aux
   fichiers supprimés auparavant :
   ```bash
   git diff --cached --name-only --diff-filter=A > /tmp/ajoutes.txt
   git log --diff-filter=D --name-only --format= | sort -u | grep -Fxf /tmp/ajoutes.txt
   ```
   Une ligne affichée = un fichier supprimé qui revient : demande à Julien si
   c'est voulu avant de continuer.
4. **Pas de grosse suppression inattendue.** `git diff --cached --numstat` : un
   fichier avec beaucoup de lignes supprimées alors que la demande ne le
   justifie pas signale souvent une ancienne version qui en écrase une
   récente. Regarde le diff de ce fichier avant de commiter.
5. Commit : message en français, au format `type(zone): résumé`
   (`feat`, `fix`, `refactor`, `docs`, `test`, `chore`), avec un corps qui
   explique pourquoi. Pousse seulement si Julien le demande, puis propose la
   pull request vers `Dev` (`gh pr create --base Dev`).
