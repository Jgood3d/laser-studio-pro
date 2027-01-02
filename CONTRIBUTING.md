# Contribuer à Laser Studio Pro

Ce document est destiné aux développeurs : organisation du code, compilation, tests et outils de vérification. Pour installer et utiliser l’application, voir le [README](https://github.com/Jgood3d/laser-studio-pro/blob/Dev/README_FR.md).

Les règles de contribution (mise à jour du dépôt, modèle / vue / contrôleur, PEP 8, documentation à mettre à jour, vérifications avant un commit) sont détaillées dans [`.claude/skills/contribuer/SKILL.md`](https://github.com/Jgood3d/laser-studio-pro/blob/Dev/.claude/skills/contribuer/SKILL.md). Le rôle de chaque dossier et de chaque fichier est dans [ARCHITECTURE.md](ARCHITECTURE.md), la compilation dans [BUILD.md](BUILD.md).

## Structure du projet

> **Glossaire** : chaque objet du code (`VectorDocument`, `WorkArea`, `DocumentItems`, `JobParams`…) expliqué en une phrase, avec son fichier, en tête d’[ARCHITECTURE.md](ARCHITECTURE.md#0-glossaire).

Le code suit la disposition `src/` recommandée pour les projets Python (voir `pyproject.toml`) :

- `src/laser_studio/` — l’application Laser Studio ; les chemins ci-dessous lui sont relatifs ;
- `src/laser_common/` — code partagé par Laser Studio, Stencil Studio et le futur Compagnon, indépendant d’eux et sans PyQt6 : `files.py` (écriture sûre des fichiers de données), `grbl/` (dialogue avec le graveur : `connection.py`, `LaserUSBController`, connexion série ; `streaming.py`, envoi d'un job : tampon de GRBL, lecture des réponses ; `workers.py`, envoi, sondage, commandes et reconnexion en arrière-plan ; `commands.py`, `macros.py`, `ports.py`, `journal.py` (données personnelles masquées), et `simulator.py`, `SimulatedGrblSerial`, graveur simulé de `LASER_STUDIO_SIMULATION`), `gcode/` (analyse d'un G-Code produit : `timing.py`, `stats.py`, `framing.py`), `camera/` (`capture.py` : webcams, partagé avec le Compagnon), `power.py` (blocage de la mise en veille pendant une gravure), `cancel.py` (arrêt propre d'un long calcul dans un thread) ;
- `src/laser_compagnon/` — Laser Studio Compagnon, serveur HTTPS sur mini-PC qui grave à la place du poste (`python -m laser_compagnon serve`) : `app.py` (API APIFlask sous `/api/1/`, Swagger, authentification par token), `announce.py` (annonce sur le réseau local, mDNS), `auth.py` et `auth_store.py` (appairage, tokens hachés, rôles), `files.py` et `files_api.py` (fichiers G-Code envoyés), `cameras.py` et `cameras_api.py` (caméras : photo, flux MJPEG), `jobs.py` et `jobs_api.py` (gravures : lancement, suivi, arrêts, reprise, historique), `control.py` et `control_api.py` (pilotage : origine, JOG, cadrage…), `admin_api.py` et `macros.py` (console, réglages GRBL, macros, état du système, journaux, arrêt ou redémarrage de l'ordinateur), `events.py` et `events_api.py` (flux d'événements temps réel, SSE), `machines.py` et `machines_api.py` (graveuses : validation, connexion, état ; graveur simulé avec `LASER_STUDIO_SIMULATION`), `tls.py` (certificat HTTPS et empreinte), `config.py` (`config.toml`, identifiant du Compagnon), `web.py`, `web_password.py` et `web/` (page web : session par cookie, page HTML / CSS / JS sans étape de construction), `server.py` (Gunicorn), `cli.py` (`serve`, `pair`, `tokens`, `revoke`, `fingerprint`, `set-password`) ; paquets `.deb` et RPM dans `packaging/compagnon/` ; sans PyQt6, dépendances dans `requirements-compagnon.txt`, hors du paquet Laser Studio ;
- `src/laser_studio_plugins/` — plugins, un sous-paquet par type : `tools/` contient un dossier par outil de l’éditeur vectoriel (bibliothèque, boîte, puzzle, boules de Noël, porte-clés, dessous de verre, guirlande, Stencil Studio — sa page vient de `stencil_studio/ui/qt/`), dont le `__init__.py` déclare `PLUGIN` et le `build.py` fabrique les pièces ; il y a aussi sa fenêtre (`dialog.py`), son calcul (`geometry.py`, sans Qt) et ses traductions (`texts.py`). Un plugin n’importe de l’application que `laser_studio.plugin_api` et `laser_studio.plugin_ui`. Pour ajouter un outil, voir `tools/menu_tools_puzzle.md` ;
- `src/stencil_studio/` — Stencil Studio, sous-application ouverte depuis le menu Outils. Calcul (`core/`, un module par métier…), modèles (`models/`), contrôleurs (`controllers/`), interface (`ui/qt/` : page Qt posée dans la fenêtre des générateurs par l’outil `stencil`) ;
- `tests/`, `tools/`, `packaging/`, `docs/` à la racine du dépôt ;
- `videos/` — scénarios Markdown des vidéos de présentation (`videos/scenarios/`), tournées et montées par `tools/videos/tourner.py` dans `build/videos/` (voir `videos/README.md`).

On lance l’application avec `python main.py` depuis le dépôt, ou `python -m laser_studio` après `pip install -e .`.

### Point d’entrée
- `main.py` (racine du dépôt) — lance l’application sans installation ; `main.py` dans `src/laser_studio/` contient le démarrage (`main()`)
- `plugin_api.py` et `plugin_loader.py` — outils de l’éditeur vectoriel en plugins : `ToolPlugin` décrit un outil (avec les helpers communs), `plugin_loader` trouve au démarrage chaque dossier de `src/laser_studio_plugins/tools/` ; la liste obtenue est lue par la fenêtre des générateurs, le menu Outils et la barre d’outils ; un outil à texte dessine son texte avec `text_path` (la hauteur demandée est celle des majuscules, la même dans tous les outils), une planche d’images avec le module prêté `sheet_raster`
- `core/` — socle sans interface : `version.py` (version de l’application), `paths.py` (chemins, ressources), `constants.py` (valeurs fixes : liens, tailles), `debug_log.py` (journal de débogage de la gravure, et journal de diagnostic en mémoire affiché par `ui/dialogs/diagnostic_log.py`, Aide › Journal de diagnostic)
- `models/` — modèles de données, des `QObject` qui préviennent de chaque changement par des signaux : `layers.py` (`LayersModel` : la liste des calques et leurs réglages ; chaque modification est écrite dans le journal de débogage avec l’ancienne et la nouvelle valeur), `machine.py` (`MachineConfig` : plateau, spot, limites), `sheet.py` (`SheetConfig` : feuille posée sur le plateau, taille du canevas), `grbl.py` (`GrblConfig` : commande laser, S-Max, homing, surbalayage, G-Code de début et de fin, réglages `$$`), `materials.py` (`MaterialsModel` : les matériaux et le matériau choisi, qui suit chaque changement de calque), `image_settings.py` (`ImageSettings` : réglages de tramage d’une image du canevas, et `project_values` pour l’image des anciens projets), `job_placement.py` (`JobPlacement` : origine, décalage, lignes/mm (qui suivent la focale, `follow_focal`) et optimisation du chemin, lus par la génération et enregistrés dans les projets), `machine_state.py` (état du graveur — prêt, alarme, homing, job… — et la seule table de ce qu’on peut lui envoyer dans chaque état ; les boutons du panneau du graveur s’activent d’après elle), `settings.py` (base des réglages nommés), `layer_modes.py` (codes des modes de calque, `engrave_fill` / `cut` / `mark`, et conversion des anciens libellés français), `change_log.py` (journal : une ligne par changement, une seule à la fin d’une saisie au clavier) ; les champs des pages de réglages y sont liés par `ui/binding.py`

### Composants autonomes
- `compagnon/` — dialogue avec Laser Studio Compagnon, sans Qt : `client.py` (client HTTPS de l’API, empreinte du certificat vérifiée), `discovery.py` (découverte mDNS, `zeroconf` facultatif), `known.py` (Compagnons appairés), `camera.py` (caméra d’un Compagnon vue comme une webcam : la fenêtre Caméra et ses assistants passent par `CameraController.open_capture`)
- `ui/vector_editor/` — éditeur vectoriel : canevas `VectorCanvasView` (assemble le plateau gradué et le fond caméra `scene_layers.py`, les éléments des objets `document_items.py`, le zoom `navigation.py`, les raccourcis `shortcuts.py`, les règles `rulers.py` et les guides `guides.py` ; repère et grille sans Qt dans `vector/work_area.py`) et ses outils de la souris (`tools/`, contrat commun dans `tools/base.py` ; cadre de transformation `tools/transform_frame.py`, outil Modifier `tools/modify.py` sur les retouches de `vector/path_edit.py`, cadre et lasso `tools/selecting.py`, texte tapé sur le canevas `tools/text_typing.py`, vue laser `laser_view.py` (calculée par `controllers/laser_view.py`, contrôle de géométrie `vector/geometry_check.py`), cotes tapées `tools/dimensions.py`, accroche `tools/snapping.py` sur les cibles de `vector/snap_targets.py`), liste des objets à droite (`objects_panel.py`, `ObjectsPanel` : ordre, groupes, opérations booléennes), menu du clic droit (`context_menu.py`), accueil du canevas vide (`empty_hint.py`), boîtes de saisie (texte, médaille, calque, taille du groupe ; les formes se dessinent avec les outils de la souris) ; objets du dessin dans `models/vector_objects.py` (dont `GroupObject`, groupe qui garde ses objets ; opérations booléennes dans `vector/boolean_ops.py`)
- `controllers/workers.py` — threads (QThread) : traitement de l’image (calcul dans `image/dithering.py`), envoi du G-Code (travail fait par `laser_common/grbl/workers.py`, sans Qt), génération dans un thread
- `ui/widgets/` — petits widgets réutilisables : `ZoomableGraphicsView`, `HistoryLineEdit` (historique de commandes), `AutoHideLabel` (libellé à masquage automatique), `FloatingToolBar` (barre flottante posée sur une zone : comparaison des tramages et image originale, créer et dessiner dans l’éditeur vectoriel, séparation, vectorisation ; les barres d’édition des onglets sont des barres verticales fixes contre la colonne de droite), `FullscreenWindow` (fenêtre « Plein écran » qui accueille un onglet), `SliderWithButtons` (curseur entre deux boutons « - » / « + », avec sa valeur), `StartHint` (carte d’accueil d’une zone vide : canevas vectoriel, onglet image sans image), `BackgroundPreview` (aperçu d’un générateur calculé dans un fil à part, sans figer la fenêtre), `form_controls` (`Section`, `ChoiceButtons`, `with_slider` : section repliable, choix en boutons, curseur à côté d’un champ, pour les fenêtres des générateurs), `LayerPicker` (calque de destination d’un outil, dernier choix retenu pour tous les outils), `screen_fit` (`fit_to_screen` : fenêtre bornée à l’écran disponible, barre de titre comprise), `SideDrawer` (colonne de droite repliable en tiroir, Ctrl+B : Préparer et Graver)
- `ui/fonts.py` — polices embarquées (`resources/fonts/`, licences libres), enregistrées au démarrage pour être disponibles sur tous les systèmes (Dancing Script, police manuscrite, et Rubik en normal et en gras, titres des médailles et des totems de la bibliothèque et police par défaut des générateurs : `TEXT_FONT`)
- `ui/utils.py` — utilitaires partagés par les éléments d’interface (icônes dessinées, images nettes en haute résolution)
- `ui/splashscreen/` — `StartupSplash`, écran de démarrage (affichage réel sous Wayland, durée minimale)
- `ui/app/qt_messages.py` — filtre des avertissements de Qt sans conséquence (Wayland)
- `ui/app/error_guard.py`, `ui/dialogs/error_report.py` — filet anti-plantage : exception non rattrapée journalisée sans fermer l’application, fenêtre non bloquante avec « Copier le rapport »
- `ui/app/theme.py` — thèmes de l’interface (sombre, clair, Dusk, Warm : palette et feuille de style), pack d’icônes Breeze embarqué
- `image/` — traitement d’image sans Qt : `dithering.py` (taille de gravure, tons, netteté, négatif et tramage de l’image à graver ; vignettes de comparaison), `gain_test.py` (grille du test du gain de point), `filters.py` (netteté), `size.py` (taille d’origine d’après la résolution), `resolution.py` (lignes/mm, DPI, focale et qualité de l’écart entre les lignes), `matrix.py` (matrice de test à partir d’une image), `separation.py` (calculs de séparation couleur / verre), `vectorize.py` (conversion PNG/JPEG → SVG)
- `vector/` — géométrie vectorielle :
  - `vector/boolean_ops.py` — opérations booléennes des groupes de l’éditeur (union, différence, intersection, exclusion, division en régions), sans widget
  - `vector/path_edit.py` — retouches de tracés sans Qt : ajuster, prolonger, congé, chanfrein
  - `vector/guide_lines.py` — guides horizontaux, verticaux ou inclinés du canevas (format du projet, projection), sans Qt
  - `vector/sketch.py` — croquis paramétrique (contraintes, cotes, paramètres, résolution), numpy sans Qt ; édition au canevas dans `ui/vector_editor/tools/sketch_edit.py`
  - `vector/shape_helpers.py` — trous de vis, cercles concentriques, rectangle à encoches, sans Qt
  - `vector/path_cleanup.py` — simplifier, lisser, inverser, point de départ, fermer les trous, sans Qt ; `vector/region_fill.py` — zone fermée par des traits autour d'un clic (mode « Région » de l'outil Modifier)
  - `vector/fill_rule.py` — soudure des parties d'un même objet qui se recouvrent (texte d'office, « Souder » pour un tracé) : plus de trou à la gravure remplie
  - `vector/geometry_check.py` — contrôle de la géométrie par objet (hors plateau, tracé ouvert à remplir, plus fin que le spot, doublon, découpes croisées), sans Qt
  - `vector/text_fields.py` — texte variable ({date}, {heure}, {annee}, {n}), sans Qt
  - `vector/svg_tree_import.py`, `vector/svg_style.py` — import SVG du bouton « Importer », conforme à la spécification : groupes et textes gardés, calque d’après la couleur, objets blancs et cachés sur le calque « Ignoré »
  - `vector/order.py` — ordre de découpe sûr (gravure avant découpe, intérieur avant extérieur)
  - `vector/nesting.py` — imbrication automatique des pièces sur une feuille (sans Qt) ; `vector/nesting_apply.py` reporte le résultat sur les objets (sans canevas)
  - `vector/nudge.py` — pas de déplacement aux flèches du clavier (sans Qt)
  - `vector/text_follow.py` — texte posé sur le contour d’un objet, textes de médaille
  - `vector/group_transform.py` — sélection traitée comme un groupe (redimensionner, quart de tour, calque)
  - `vector/dxf.py` — lecteur DXF texte (sans Qt, sans dépendance)
  - `vector/importers.py` — passerelle vers les objets de l’éditeur vectoriel (DXF, gabarit, plaques, décor)
  - `vector/svg_import.py` — modèles de la bibliothèque : options en sous-calques, textes remplaçables (même dans un masque), zones image, aperçu de la fiche ; l’import passe par `vector/svg_tree_import.py` (`import_library_svg`), comme le bouton « Importer »
  - `vector/library_image.py` — image à graver d'un modèle de la bibliothèque : recadrée sur sa zone (`data-image`), en niveaux de gris, limitée à la forme de la zone
  - `vector/font.py` — `VectorFont`, police vectorielle des étiquettes texte
- `i18n/` — système de traduction multilingue : `texts/` (les textes dans chaque langue, un module par zone : app, vector, plate3d, generators, camera, image, machine, materials), `translations.py` (les assemble), `errors.py` (message d'une erreur de générateur), `language.py` (langue choisie, `tr()`)

### Fenêtre principale
- `ui/app/main_window.py` — fenêtre principale, sans mixin : assemblage (modèles, contrôleurs partagés, builder de chaque partie de l’interface, objets de `ui/app/`), fermeture, glisser-déposer, messages
- `ui/…/builder.py` — un builder par partie de l’interface (onglets, éditeur vectoriel, panneau machine, pages de réglages) : crée la vue et sa logique et les relie, avec ses dépendances en paramètres
- `ui/statusbar/` — barre d’état (`StatusBar` : messages d’information, progression de la génération)
- `ui/app/menu/` — menu et barre d’outils : `AppActions` (toutes les actions et leurs signaux), `AppMenuBar` et un fichier par menu (Fichier, Job — raccourcis F5 à F8 —, Outils, Aide ; « Paramètres… » et l’historique sont dans Fichier), `AppToolBar`
- `controllers/app_update.py`, `core/update_check.py` — annonce des nouvelles versions du logiciel et de la bibliothèque (une question par jour au plus à GitHub, case dans Langue et thème)
- `controllers/first_steps.py` — Premiers pas au premier démarrage (`FirstStepsController` : catalogue, connexion, homing, cadrage), fenêtre dans `ui/dialogs/first_steps/`
- `controllers/window.py` — contrôleur de la fenêtre (`WindowController`), qui fait ouvrir ses fenêtres par `ui/app/window_forms.py` (`WindowForms`) : abonnement aux signaux du menu et de la barre d’outils, thème, langue, aide, caméra, fenêtres de réglages, résolution et focale, Stencil Studio
- `ui/app/window_state.py` — ce que la fenêtre enregistre et restaure (`WindowState`) : réglages machine, champs d’un profil machine, état d’un projet, recopie automatique des calques dans le matériau choisi
- `ui/app/file_open.py` — projet `.lsp` ouvert depuis le système (double-clic, « Ouvrir avec », Finder) ; l'association est déclarée dans `packaging/` (Linux `.mime.xml` et `.desktop`, Windows `setup.iss`, macOS `.spec`)
- `ui/app/header.py` — en-tête de la fenêtre (`AppHeader`) : badge LSP, nom du projet modifiable, étapes en boutons à la place de la barre d’onglets (émet `step_requested`, `close_requested`, `name_edited`)
- `models/action_search.py`, `controllers/action_search.py`, `ui/app/search_entries.py`, `ui/dialogs/action_search.py` — recherche d’une action par son nom (F3) : correspondance sans Qt, ouverture et lancement, relevé des actions de la fenêtre (menus, boutons, réglages), fenêtre. Une action ajoutée à `AppActions`, un outil ou un réglage y apparaissent seuls ; une commande ajoutée à `VectorEditorController.commands()` sans bouton se nomme dans `ui/vector_editor/command_catalog.py` (un test le rappelle). Un bouton qui déplace le graveur ou allume le laser n’y est que montré, jamais actionné
- `ui/app/tabs.py` — onglets du centre (`MainTabs`, dont `bind_header` qui les montre en boutons dans l’en-tête) : affichage, croix des onglets ouverts par le menu Outils (`set_closable`), plein écran, séparateurs mémorisés
- `ui/app/job_display.py` — affichage des résultats du job et de l’état du graveur (`JobDisplay`) : console, statistiques, aperçu 2D, position, suivi de l’envoi
- `ui/app/image_actions.py` — « Pivoter », « Supprimer » et miroirs de la barre d’outils, sur l’image de l’onglet affiché (`ImageToolbarActions`)
- `ui/help/` — `open_documentation(page)` : ouvre une page du site de documentation (`core/constants.DOC_URL`) dans le navigateur (F1, Aide › Documentation, bouton « ? » des outils)
- `ui/about/` — fenêtre « À propos et soutien » (`AboutDialog`, `AboutBannerPixmap`) : présentation, puis support par e-mail, communauté WhatsApp (QR code et lien) et ko-fi
- `ui/buy_me_a_coffee/` — bouton ko-fi de la barre d’outils (`BuyMeACoffeeButton`)
- `ui/machine/` — `MachinePanel`, panneau machine sous les onglets : assemble le G-Code envoyé, la connexion, le pilotage et les actions de job, puis la barre de progression ; `set_status(état, x, y, z)` répartit l’état (cadre Connexion) et la position (sous le pilotage)
- `ui/machine/connection/` — panneau « Connexion » `ConnectionPanel` : port (modèle partagé avec la page des matériaux), actualisation, connexion, état GRBL et console directe (émet `refresh_requested`, `connect_requested`, `unlock_requested`, `command_submitted`)
- `ui/machine/status/` — `MachineStateView` (état GRBL coloré, « Déverrouiller » en alarme) et `AxisPositionRow` (X / Y / Z sur une ligne, sous le pilotage)
- `ui/machine/controls/` — panneau de pilotage `JogControlPanel` : jog, homing, curseurs de pas et de vitesse, commandes temps réel, envoi du job (émet des signaux) ; les commandes temps réel et l’envoi du job sont `RealtimeCommands`
- `ui/machine/job_actions/` — panneau `JobActionsPanel` : cadrage, zéro, aller au zéro, répétition (émet des signaux ; accueillera les macros)
- `ui/machine/console/` — console directe `DirectConsolePanel` (sans cadre, dans le panneau Connexion) : commande GRBL tapée à la main, historique (émet `command_submitted`)
- `ui/settings/machine_params/` — page « Paramètres du graveur » `MachineParamsPage` : profils machine, lit, spot, limites (émet `focal_changed`, `bed_size_changed`…)
- `ui/settings/grbl_config/` — page « Configuration GRBL » `GrblConfigPage` : commande laser, surbalayage, décalage aller/retour, G-Code de début et de fin, réglages GRBL complets (émet `read_settings_requested`, `scan_offset_changed`…) ; le cadre « Réglages GRBL complets » est `GrblSettingsBox`
- `ui/settings/test_matrix/` — page « Matrice de test » `TestMatrixPage` : réglages de la grille, test à partir d’une image avec l’aperçu `TilePicker` (émet `generate_requested`…, fournit `matrix_params()`) ; le cadre « Test à partir d’une image » est `ImageTestGroup`
- `ui/vector_editor/image/` — réglages d’une image du canevas (ancien onglet « Graver une image ») : `ImageSettingsPanel` (réglages photo, matière `MaterialComboBox`, tramage, résolution `ResolutionBox` ; émet `processing_changed`, `material_changed`, `resolution_changed`…), ses boutons branchés par `settings_actions.py`, fenêtres « Recadrer » (`CropDialog`) et « Effet BD » (`CartoonFilterDialog`) ; ce que l’utilisateur change va à l’image par `controllers/image_object_actions.py`
- `ui/machine/job_position/` — cadre « Position du job » `JobPositionBox` (origine du repère et décalage X / Y, liés au modèle `JobPlacement` par `bind_placement`), à droite de l’aperçu 2D
- `ui/machine/sent_gcode/` — suivi du G-Code envoyé `SentGcodeLog` (file et envoi direct), à gauche du panneau machine
- `ui/tabs/png2svg/` — onglet « Vectorisation d’image » `Png2SvgTab` : widget de conversion PNG/JPEG → SVG `PngToSvgWidget` (utilise le module `converter`) et son aperçu `ZoomableSvgView` (émet `send_to_vector_requested`, `image_changed`)
- `ui/tabs/separation/` — onglet « Séparation couleur / verre » `SeparationTab` : plaque, recadrage, calques noir et couleur, simulation, aperçus, glisser-déposer (émet `tone_changed`, `preview_changed`, `image_dropped`…), affiche ce que lui envoie `SeparationController` (`controllers/separation.py` : image source, tonalité envoyée à « Graver une image », calque couleur, aperçus, export, réglages du verre) ; réglages dans `models/separation.py` (`SeparationSettings`)
- `ui/tabs/preview_2d/` — onglet « Visualisation 2D du G-Code » `Preview2DTab` : graphique de l’aperçu du G-Code (modèle `gcode/preview.py`), point de position de la tête, traits déjà gravés en rouge pendant un job, options d’affichage (émet `plot_clicked` en mm, `display_options_changed`), et à droite une colonne étroite : `JobPositionBox`, puis `JobStatsPanel` : lignes, puissance moyenne et temps estimé du job (`set_stats`)
- `ui/tabs/console/` — onglet « Console / G-Code » `ConsoleTab` du panneau du bas : console du G-Code généré ou importé (les messages vont dans la barre d’état)
- `ui/app/bottom_panel.py` — `BottomPanel` : panneau du bas façon VS Code (onglets Graveur, Console G-Code, File d’attente), montré sous l’étape « Graver » seulement, replié ou déplié (Ctrl+J, clic sur la pastille du graveur), déplié tout seul pendant une gravure ou en alarme ; état mémorisé
- `ui/tabs/job_queue/` — onglet « File d’attente » `JobQueueTab` (onglet du panneau du bas, ouvert aussi par le bouton de la barre d’outils) : jobs à enchaîner (émet `run_requested`, `reordered`…) ; le G-Code envoyé est suivi dans le panneau machine (`SentGcodeLog`)
- `ui/tabs/layers/` — onglet « Calques » `LayersTab` : barre des profils matériaux (liste, nouveau, supprimer, exporter, importer ; pas de bouton « Enregistrer », le matériau choisi suit chaque changement de calque ; un matériau mémorise les réglages des calques, voir `controllers/materials.py`), puis la liste des calques (`LayerManagerWidget`, `ui/tabs/layers/layer_table.py`, vue abonnée au modèle `LayersModel`), dont il relaie `layers_changed`
- `controllers/vector_editor.py` — actions de l’éditeur vectoriel (`VectorEditorController` : insertion, modification, sélection, placement d’un dessin importé), avec ses actions spécialisées : import SVG / DXF / Stencil Studio (`vector_import.py`), groupes (`grouping_actions.py`), retouches d'un tracé entier (`path_actions.py`), transformations chiffrées (`transform_actions.py`), formes toutes prêtes (`shape_actions.py`), croquis paramétrique (`sketch_actions.py`), sélection et ordre d'empilement (`selection_actions.py`), texte sur contour et médaille (`text_follow_actions.py`), liste des objets (`object_list_actions.py`, arbre des groupes dans `vector/object_tree.py`), images du canevas (`image_object_actions.py`), ton de la séparation posé sur le canevas (`separation_image.py`) sur le modèle `models/vector_document.py` ; le canevas et le panneau des propriétés sont dans `ui/vector_editor/`, les fenêtres de saisie derrière `ui/vector_editor/forms.py` (`EditorForms`)
- `laser_common/gcode/stats.py`, `models/job_history.py`, `controllers/job_history.py`, `ui/dialogs/job_history/` — historique des gravures (Outils › Historique des gravures…) : chaque job envoyé, durée réelle et estimée, issue, statistiques du G-Code
- `controllers/generators.py` — générateurs (`GeneratorsController` : boîte, puzzle, boules de Noël, porte-clés, gabarit) ; `controllers/layout.py` — imbrication et duplication en série (`LayoutController`)
- `gcode/` — génération du G-Code sans Qt (job, image, calques vectoriels, matrice de test, motif aller/retour) et modèle de l’aperçu 2D (`preview.py`), parcours du cadrage (`laser_common/gcode/framing.py` : rectangle, ou tour au plus près de chaque pièce) ; les réglages d’un job forment un objet figé à champs nommés (`params.py`, `JobParams`) : un nom mal écrit ou disparu lève une erreur ; `controllers/job.py` (`JobController`) prépare et lance le job, exporte et importe le G-Code ; `controllers/auto_compute.py` le calcule tout seul à l'ouverture de « Graver » (états dans `models/auto_state.py`)
- `controllers/compagnon.py`, `ui/settings/compagnon_page.py` — appairage de Laser Studio Compagnon (page de Fichier › Paramètres) et liste de ses machines ; `controllers/remote_machine.py` — une machine du Compagnon utilisée comme graveur (`MachineConnection` en mode distant) ; `controllers/compagnon_files.py`, `ui/tabs/compagnon/` — onglet « Compagnon » du panneau du bas (fichiers, gravure directe, historique, reprise) ; `controllers/job_follow.py`, `ui/tabs/job_follow.py`, `ui/app/follow_tabs.py`, `controllers/pause_all.py` (Pause / Reprendre de l’en-tête pour toutes) — gravures en parallèle : un onglet de suivi par gravure lancée sur une machine d’un Compagnon
- `controllers/engraver.py` — pilotage du graveur (`EngraverController` : ports, connexion, jog, cadrage, envoi des jobs, configuration `$$`) ; commandes GRBL dans `laser_common/grbl/commands.py` (sans Qt) ; le dialogue avec GRBL (port série, threads) est dans `controllers/machine_connection.py`
- `controllers/` — contrôleurs, objets Python ordinaires qui ont remplacé les mixins : `machine_connection.py` (`MachineConnection` : port série, threads de dialogue avec GRBL, état « référencé », lecture de `$$`, envoi du job ; sans boîte de dialogue, la fenêtre s’abonne à ses signaux), `png2svg.py` (`Png2SvgController` : SVG de l’onglet PNG→SVG vers l’éditeur vectoriel), `matrix_image.py` (`MatrixImageController` : matrice de test à partir d’une image), `job_queue.py` (`JobQueueController` : file d’attente de jobs, et `Engraver`, ce que la file demande au graveur), `machine_profiles.py` (`MachineProfilesController` : profils machine, leurs actions et la mémoire continue des calques ; chaque page fournit ses champs par `profile_values()` / `apply_profile_values()`), `layer_memory.py` (mémoire des calques par machine : réglages des calques enregistrés dans chaque profil et réappliqués au modèle des calques), `materials.py` (`MaterialsController` : profils matériaux, et la liste par défaut `DEFAULT_MATERIALS_DB`), `project.py` (`ProjectController` : enregistrement et ouverture de projet, projets récents, sauvegarde automatique ; l’état du projet est lu et réappliqué par `WindowState`, `capture_project` / `restore_project` dans `ui/app/window_state.py`)
- `ui/dialogs/generators/` — fenêtre unique des générateurs `GeneratorsDialog` (bibliothèque et générateurs : liste en deux groupes avec descriptions, réduite aux icônes sur une fenêtre étroite, en-tête avec aide et plein écran, page de l'outil, pied commun Réinitialiser / état / Annuler / Importer) ; `page_state.py` : `PageState`, contrat facultatif d'une page d'outil (prêté aux plugins par `plugin_ui`)
- `documentation/aide/outil-*.md` — une page d'aide par outil de la fenêtre des générateurs, sur le site de la documentation ; `ToolPlugin.help_page` donne son lien relatif (« aide/outil-boite/ »)
- `models/machine_catalog.py`, `resources/machines/`, `ui/dialogs/machine_catalog/` — catalogue des machines (Paramètres du graveur › Depuis le catalogue…) : graveurs GRBL du commerce avec les valeurs publiées par leur constructeur et leurs sources, un YAML par marque ; crée un profil machine
- `src/laser_studio_plugins/tools/library/` — bibliothèque de modèles, en plugin (Outils → Bibliothèque…, bouton du canevas vide) : catalogue des dossiers `resources/library/<catégorie>/<modèle>/` (`catalog.py`, sans Qt), `build.py` (page « Bibliothèque » de la fenêtre des générateurs, import sur les calques de même rôle), page `LibraryDialog` (grille, catégories, recherche, tri, taille des aperçus) avec la fiche `LibraryDetails` dans la même page (réglages, aperçu calculé dans un fil, à propos du modèle), `builders.py` et un module par modèle paramétrique programmé, `drawing.py` et `formula.py` (sans Qt) pour ceux décrits par un `drawing.json` ; bibliothèque téléchargée (bouton « Mettre à jour… ») : `package.py` (manifeste et zip), `download.py`, `installed.py` (sans Qt) et `update_dialog.py`. Comment ajouter un modèle : `resources/library/README.md`
- `nesting_apply.py`, `ui/dialogs/nesting/` — imbrication dans l’éditeur vectoriel (objets ⇄ algorithme, sans canevas, et fenêtre de réglage `NestingDialog`)
- `ui/dialogs/dither_comparison/` — fenêtre de comparaison des algorithmes de tramage `DitherComparisonDialog` (vignettes calculées par `image/dithering.comparison_thumbnails`, via `ImageObjectActions`)
- `ui/settings/window.py` — `SettingsWindow`, fenêtres « Paramètres » et « Matrice de test » ouvertes depuis les menus
- `ui/settings/categories.py` — `SettingsCategories` : pages « Paramètres du graveur », « Configuration GRBL » et « Langue et thème » réunies dans la fenêtre « Paramètres », liste des catégories à gauche
- `ui/settings/appearance.py` — page « Langue et thème » `AppearancePage`, reliée aux actions de langue et de thème
- `ui/settings/macros_page.py` — page « Macros » `MacrosPage` : l'éditeur des macros posé dans la fenêtre Paramètres (Enregistrer / Annuler les modifications)

### Signaux des pages et des panneaux

Les pages, onglets et panneaux de `ui/` ne contiennent pas de logique : ils émettent des signaux (ce que l’utilisateur demande, avec des valeurs métier : mm, mm/min, %), et reçoivent leur état par des méthodes `set_…`. La fenêtre (`main_window.py`) les construit et abonne la logique à leurs signaux.

Nommage : un signal de demande `x_requested` appelle la fonction `x()` (`save_project_requested` → `save_project`, `emergency_stop_requested` → `emergency_stop`) ; un signal d’état `y_changed` ou `y_selected` appelle `_on_y_changed()` ou une fonction qui dit ce qu’elle fait (`profile_selected` → `_on_machine_profile_selected`). La carte `docs/architecture/signaux.png` (`tools/signal_map.py`) montre toutes les paires.

**Pages de réglages** (fenêtre Fichier › Paramètres…, `ui/settings/`) :

| Page | Signaux émis | État reçu / lu |
| --- | --- | --- |
| `MachineParamsPage` — Paramètres du graveur | `profile_selected(int)`, `new_profile_requested`, `update_profile_requested`, `delete_profile_requested`, `bed_size_changed(largeur_mm, profondeur_mm)`, `focal_changed(spot_mm)`, `max_speed_changed(mm_min)` | champs `profile_combo`, `bed_width_spin`, `bed_height_spin`, `focal_spin`, `max_speed_spin`, `accel_spin` |
| `TestMatrixPage` — Matrice de test | `generate_requested`, `choose_image_requested`, `use_loaded_image_requested`, `image_test_toggled(bool)` | `set_lines_mm()`, `set_source_image()`, `set_image_test_checked()` ; fournit `matrix_params()`, `tile_settings()`, `is_engraving()`, `image_test_enabled()` |
| `GrblConfigPage` — Configuration GRBL | `bidir_test_requested`, `scan_offset_changed(mm)`, `read_settings_requested`, `send_settings_requested`, `export_settings_requested`, `import_settings_requested`, `link_settings_to_profile_requested` | champs `laser_cmd_combo`, `smax_spin`, `homing_check`, `overscan_check`, `overscan_mode_combo`, `scan_offset_spin`, `grbl_settings_edit`… |

**Onglets** (`ui/tabs/`) :

| Onglet | Signaux émis | État reçu / lu |
| --- | --- | --- |
| `ImageSettingsPanel` — réglages d’une image du canevas (panneau des propriétés de l’éditeur) | `processing_changed`, `material_changed(clé)`, `material_save_requested`, `material_delete_requested`, `resolution_changed(float)`, `configure_focal_requested`, `filter_requested(str)`, `undo_requested`, `redo_requested` | champs `brightness_slider`, `algorithm_combo`, `as_is_check`, `lines_per_mm_spin`, `resolution_stack`… |
| `Png2SvgTab` — Vectorisation d’image | `send_to_vector_requested(svg)`, `image_changed` | `converter` (widget de conversion : `image_path`, `rotate_image()`, `clear_image()`) |
| `LayersTab` — Calques | `layers_changed` | `refresh()`, `refresh_focal_quality()`, `link_all_to_focal()` |
| `Preview2DTab` — Visualisation 2D du G-Code | `display_options_changed`, `plot_clicked(x_mm, y_mm)` | `plot_widget` (la génération y dessine), `set_bed(largeur, profondeur)` (plateau), `position_marker`, cases `flip_check`, `negative_check`, `hide_rapid_check`, `optimize_path_check` |
| `ConsoleTab` — Console / G-Code | (aucun) | `console_edit` |
| `JobQueueTab` — File d’attente | `add_current_requested`, `remove_selected_requested`, `clear_requested`, `run_requested`, `reordered` | `add_job()`, `set_jobs()`, `job_names()`, `set_status()`, `set_run_enabled()` |

**Panneau machine** (sous les onglets, `ui/machine/`) :

| Panneau | Signaux émis | État reçu |
| --- | --- | --- |
| `JogControlPanel` — pilotage, position X / Y / Z en bas | `jog_requested(dx_mm, dy_mm, vitesse_mm_min)`, `home_requested`, `pause_requested`, `resume_requested`, `reset_requested`, `emergency_stop_requested`, `send_job_requested` | `set_connected(bool)`, `set_max_speed(mm_min)`, `set_position(x, y, z)` |
| `JobActionsPanel` — actions de job | `frame_requested`, `set_work_zero_requested`, `go_to_work_zero_requested`, `repeat_job_requested` | `set_connected(bool)`, `set_repeat_enabled(bool)` |
| `ConnectionPanel` — connexion, état GRBL, console directe | `refresh_requested`, `connect_requested`, `unlock_requested`, `command_submitted(commande)` | `set_connected(bool)`, `set_state(état)`, `ports_combo` |
| `DirectConsolePanel` — console directe (dans Connexion) | `command_submitted(commande)` | `set_connected(bool)` |
| `JobPositionBox` — position du job (à droite de l’aperçu 2D) | (aucun : origine et décalage sont dans `JobPlacement`) | `origin_combo`, `offset_x_spin`, `offset_y_spin`, `bind_placement(placement)` |
| `SentGcodeLog` — G-Code envoyé | (aucun) | `clear_lines()`, `append_lines(lignes)`, `mark_end(terminé)` |
| `MachinePanel` — assemble les panneaux ci-dessus | (ceux de ses panneaux) | `set_connected(bool)`, `set_status(état, x, y, z)` |

**Boîtes et fenêtres** (`ui/dialogs/`, `ui/widgets/`) :

| Fenêtre | Signaux émis | État reçu |
| --- | --- | --- |
| `DitherComparisonDialog` — comparaison des algorithmes de tramage | `algorithm_chosen(nom)` | vignettes tramées, à la construction |
| `FullscreenWindow` — plein écran d’un onglet | `content_released` (le contenu retourne dans les onglets) | le contenu, à la construction ; `show_maximized()` |

Le menu et la barre d’outils de la fenêtre passent par `AppActions` (`ui/app/menu/actions.py`), qui émet un signal par action : `save_project_requested`, `settings_window_requested(page)`, `theme_selected(code)`, `generate_requested`, `send_job_requested`, `frame_requested`, `frame_contour_requested`, `pause_requested`, `resume_requested` (menu Job), `gcode_export_requested(extension)`, `gcode_console_toggled(bool)`, `puzzle_generator_requested`…

### Qualité
Le code est écrit en anglais : noms de fonctions, de classes et de variables, docstrings (style Google, avec `Args:`, `Returns:` et `Raises:`, que reprend la référence du code) et commentaires, tests compris. Les textes affichés passent par `tr()` dans les quatre langues ; la documentation du site, les messages de commit et les descriptions de MR restent en français. Les commentaires encore en français seront traduits dans un chantier à part ; d'ici là, tout commentaire écrit ou modifié l'est en anglais. Un nom français existant ne se renomme que dans un changement dédié, jamais s'il est enregistré chez l'utilisateur ou s'il fait partie de l'API des plugins.

- `tests/` — tests automatiques (G-Code, fin de job, calibrage, séparation couleur/verre, sauvegardes, reset/référencement, calques par machine, traductions) ; un nouveau fichier commence par `import support  # noqa: F401` (tests/support.py : chemins, affichage hors écran, français, réglages isolés ; `support.qapp()` pour la QApplication ; `LSP_TESTS_EXHAUSTIFS=1` lance les parcours complets des tests lents)
- `tools/check_translations.py` — rapport sur les traductions (clés inutilisées, textes en dur, valeurs identiques ; bloquant si un texte tutoie)
- `tools/run_tests.py` — lance la suite de tests, répartie sur plusieurs processus (`--jobs 1` : un seul ; `--pattern "test_library*.py"` : seulement ces fichiers), polices embarquées chargées d'abord (comme l'application) ; avec `--strict` (CI), échoue si un test est ignoré pour une autre raison que l’environnement (import cassé qui passerait inaperçu)
- `tools/test_in_container.sh` — la même suite dans l’image Fedora de `packaging/containers/fedora-tests/` (podman ou docker), sur le dépôt monté en lecture seule
- `tools/check_ui_attributes.py` — détecte les widgets utilisés mais jamais construits (fichier resté à l’ancienne version)
- `tools/signal_map.py` — carte des signaux (qui émet quoi, qui branche, quelle fonction s’exécute), dans `docs/architecture/signaux.svg` et `.png` ; régénérée à chaque version par `tools/release.py`
- `tools/release.py` — prépare une version : numéros de version, CHANGELOG fait des fragments de `changelog.d/`, spec RPM, fiche AppStream, brouillons des notes de version (voir `BUILD.md`)
- `tools/screenshots.py` — captures d’écran de tous les onglets, pages de réglages et boîtes de dialogue, dans `docs/screenshots/` (thème Sombre par défaut, `--theme` et `--language` pour un autre thème ou une autre langue)
- `tools/library_release.py` — publie la bibliothèque de modèles sur GitHub sans nouvelle version du logiciel (zip, `SHA256SUMS`, manifeste), lancé par `.github/workflows/library.yml` (voir `BUILD.md`)
- `tools/library_photo.py` — photo d’un modèle paramétrique de la bibliothèque (rendu 3D monté et éclaté, dans le dossier du modèle) ; demande numpy, Pillow et mapbox-earcut
- `tools/build_docs.py` — construit le site de documentation (Zensical, pages dans `documentation/`, configuration `zensical.toml`) ou le sert en local (voir plus bas)

## Compilation (PyInstaller)

Les scripts de compilation sont dans `packaging/` : `windows/build.bat` (et `windows/setup.iss` pour l’installateur), `linux/build-linux.sh` et `macos/build_macos.sh`. Le détail est dans [`BUILD.md`](BUILD.md).

Les images de l’application sont dans le dossier `resources/` : `laser_studio_pro.ico` (ou `laser_studio_pro_256.png` / `laser_studio_pro_512.png`), `laser_studio_pro_banner.png` et `buy_me_a_coffee.png`, ainsi que le pack d’icônes Breeze (`icons/breeze/`, LGPL-3, utilisé quand le système n’a pas de thème d’icônes, et pour les barres flottantes, recoloré dans la couleur du thème par `ui.utils.palette_icon`). Elles sont cherchées dans `resources/` à côté de l’exécutable (ou directement à côté, ancien emplacement), puis dans le bundle PyInstaller. Pour les embarquer, ajoutez `--add-data "resources;resources"` (Windows) ou `--add-data "resources:resources"` (Linux) à la commande PyInstaller. Supprimez `build/`, `dist/` et `LaserStudioPro.spec` avant de recompiler pour que les nouvelles ressources soient prises en compte.

## Développement / validation

Vérifier la syntaxe Python :

```bash
py -m py_compile src/laser_studio/i18n/translations.py src/laser_studio/i18n/texts/*.py src/laser_studio/ui/app/main_window.py
```

Lancer les tests automatiques (bibliothèque standard uniquement, aucune dépendance supplémentaire) :

```bash
QT_QPA_PLATFORM=offscreen python tools/run_tests.py --strict
```

Ou la même suite dans un conteneur Fedora, sans rien installer sur le poste à part podman (ou docker) :
la première fois, l’image se construit (une minute environ, 2 Go), ensuite le cache la réutilise.
Le dépôt est monté en lecture seule et rien n’est monté depuis le dossier personnel : les préférences
(`~/.config/LaserStudioPro`) ne sont jamais touchées. La sortie complète reste dans un fichier
temporaire dont le chemin s’affiche à la fin.

```bash
tools/test_in_container.sh              # construit l'image puis lance la suite
tools/test_in_container.sh --no-build   # sans reconstruire
tools/test_in_container.sh --shell      # un shell dans le conteneur, dépôt sur /src
```

La CI construit la même image le 1er et le 15 du mois (`.github/workflows/image-fedora.yml`) : elle
lance la suite dedans, puis la publie sur `ghcr.io/jgood3d/laser-studio-pro-tests` (`fedora-NN` et
`latest`) ; `.github/workflows/tests-fedora.yml` s’en sert sur chaque MR quand la variable de dépôt
`TESTS_FEDORA` vaut `true`.

Puis l’analyse statique, comme la CI (PEP 8 en lignes de 120 caractères, réglages dans `pyproject.toml`) :

```bash
ruff check src tools tests main.py
```

Vérifier qu’aucun widget n’est utilisé sans être construit (utile après avoir remplacé plusieurs fichiers) :

```bash
python tools/check_ui_attributes.py
```

Contrôler les traductions (rapport détaillé) :

```bash
python tools/check_translations.py
```

Voir la carte des signaux à jour pendant un travail sur l’interface (`--list` pour la version texte). Ne pas commiter l’image régénérée : `tools/release.py` la refait à chaque version, ce qui évite les conflits de fusion entre branches :

```bash
python tools/signal_map.py
```

Refaire les captures d’écran (les fenêtres s’ouvrent quelques secondes ; `--offscreen` pour capturer sans écran, sans emojis ni icônes du système) :

```bash
python tools/screenshots.py
```

### Site de documentation

Le site de documentation est construit par [Zensical](https://zensical.org). Ses pages, dans `documentation/`, reprennent surtout des textes qui vivent ailleurs, par une ligne d’inclusion `--8<-- "fichier"` ou `--8<-- "fichier:section"` : le README (section entre marqueurs `<!-- --8<-- [start:…] -->` et `[end:…]`), le guide de démarrage (un chapitre par page), les notes de version, ce document… Modifiez donc le texte à sa source ; dans `documentation/`, on ne touche qu’à la navigation (`zensical.toml`) et aux pages propres au site. L’accueil (`index.md`, qui sert aussi de page de téléchargement), l’installation (`installation.md`) et l’aide sont écrits directement dans `documentation/` (images de l’aide dans `documentation/aide/images/`) ; l’aide, dans `documentation/aide/`, est la page que F1 et le bouton « ? » des outils ouvrent dans le navigateur. Une fonction nouvelle ou modifiée dans l’interface se documente dans sa page du site, dans la même pull request ; elle est en ligne à la publication suivante.

Le site existe en quatre langues. Le français est complet ; `documentation/en/`, `de/` et `es/` ne traduisent pour l’instant que l’accueil et l’installation, et renvoient au français pour le reste. Chaque traduction est construite comme un petit site à part (servi dans `en/`, `de/`, `es/`), avec la configuration de `zensical.toml` adaptée par `build_docs.py` ; son menu suit simplement ses pages. Une modification de l’accueil ou de l’installation se reporte dans les trois traductions. Pour traduire une nouvelle page, ajoutez-la dans le dossier de la langue, sous le même nom de fichier que la page française : le sélecteur de langue de l’en-tête y mène alors directement.

La « Référence du code » (menu Contribuer, en anglais) est tirée des docstrings par mkdocstrings, qui lit les sources sans les importer : à chaque lancement, `build_docs.py` écrit une page par module des paquets listés dans `PAQUETS_REFERENCE` (`documentation/code/`, ignoré par git, sauf `reference.md`). Une fonction, une classe ou une méthode publique de ces paquets a sa docstring, en anglais (les commentaires restent en français) ; ruff l’exige (règles D100 à D104) dans tout `src/`, `stencil_studio` compris, et contrôle qu’une rubrique `Args:` décrit tous les paramètres (règle D417).

```bash
python tools/build_docs.py          # construit le site dans build/documentation/ (ouvrir index.html)
python tools/build_docs.py serve    # le sert sur http://localhost:8000, rechargé à chaque modification
python tools/build_docs.py zip      # version hors ligne : build/laser-studio-pro-documentation.zip
```

Le script installe Zensical, à la version de `requirements-docs.txt`, dans son propre environnement (`build/docs-venv/`), et copie dans `documentation/` les images du dépôt (Zensical les veut à côté des pages), dont les captures et photos de `docs/` que montre la page d’accueil. La construction échoue sur un lien, une ancre ou un fichier inclus introuvable : c’est aussi ce que vérifie la CI (workflow `docs.yml`), qui publie le site construit en artefact, puis sur GitHub Pages depuis `main` seulement. Sous Windows : `py tools/build_docs.py`.

`zip` construit une copie à ouvrir sans serveur, par un double-clic sur `index.html` (pour l’envoyer à quelqu’un, par exemple) : liens en `…/index.html` (`use_directory_urls = false`) et sans navigation instantanée, dans `build/documentation-hors-ligne/`, avec un `LISEZ-MOI.txt`. La recherche n’y fonctionne pas : le navigateur l’interdit aux pages ouvertes depuis un fichier. La configuration hors ligne est dérivée de `zensical.toml` à chaque fois (fichier temporaire `zensical-hors-ligne.toml`, supprimé ensuite).

### Variables d’environnement

| Variable | Effet |
| --- | --- |
| `LASER_STUDIO_SIMULATION` | Simule un graveur GRBL 1.1, pour tester l’application sans machine. La valeur est le facteur de vitesse : `1` en temps réel, `20` vingt fois plus vite. |
| `LASER_STUDIO_DEBUG` | Journalise la gravure (file d’attente, envoi du G-Code, port série) : étapes et erreurs dans le terminal, détail ligne par ligne dans `gravure_debug.log`. |

Les deux variables sont désactivées si elles sont absentes, vides ou à `0`.

**Simulation.** Lancez l’application avec la variable :

```bash
LASER_STUDIO_SIMULATION=20 python main.py
```

Un port « SIMULATION - Graveur simulé » apparaît en tête de la liste des ports. Connectez-vous dessus comme à une vraie machine : le graveur simulé répond aux réglages (`$$`, modifiables avec `$N=valeur`), au homing (`$H`), au déverrouillage (`$X`) et au jog, exécute le G-Code en respectant les vitesses, et réagit à la pause (`!`), à la reprise (`~`) et au reset (Ctrl+X, avec `ALARM:3` si la machine bougeait). Pour simuler une machine sans homing, envoyez `$22=0` depuis la console. Dans l’historique des gravures, la durée réelle d’une gravure simulée est multipliée par le facteur de vitesse (une gravure de 3 min à `20` compte pour 1 h, la durée sur la machine simulée) et la ligne est marquée « simulation ×20 ».

**Journal de débogage.** Lancez l’application avec la variable :

```bash
LASER_STUDIO_DEBUG=1 python main.py
```

Le fichier `gravure_debug.log` est réécrit à chaque lancement, dans le dossier de données de l’application : `~/.local/share/LaserStudioPro/` sous Linux, `%APPDATA%\LaserStudioPro\` sous Windows, `~/Library/Application Support/LaserStudioPro/` sous macOS.

Les deux variables se combinent, par exemple pour suivre en détail un job envoyé au graveur simulé :

```bash
LASER_STUDIO_SIMULATION=20 LASER_STUDIO_DEBUG=1 python main.py
```
