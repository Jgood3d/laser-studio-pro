# Changelog — Laser Studio Pro

Toutes les modifications notables du projet sont documentées ici.
Format inspiré de [Keep a Changelog](https://keepachangelog.com/fr/) —
versionnage sémantique (`MAJEUR.MINEUR.CORRECTIF`).

Les changements pas encore publiés sont dans [`changelog.d/`](https://github.com/Jgood3d/laser-studio-pro/tree/Dev/changelog.d), un fichier par
changement ; `python tools/release.py --apercu` les montre comme ils apparaîtront ici.

## [3.0.9] — 2026-12-27

### Corrigé
**Porte-clés et dessous de verre : ils s'ouvrent de nouveau dans la version installée.** Deux modules manquaient dans l'application compilée (« No module named 'laser_studio.vector.plate_texture' » et « sheet_raster ») : la page du porte-clés ne s'affichait pas et l'aperçu du dessous de verre restait vide. Tous les modules de l'application sont maintenant embarqués sous Windows, Linux et macOS, et la compilation s'arrête si l'un d'eux manque.
Code : `packaging/pyinstaller/LaserStudioPro.spec`, `packaging/macos/LaserStudioPro.spec`, `packaging/pyinstaller/bundle_filter.py`. Tests : `test_bundle_filter.py`.

## [3.0.8] — 2026-12-27

### Ajouté
**Bibliothèque : jeu des fentes réglable pour les assemblages.** Le chevalet photo, le cadre éclairé, la lampe télé et le banc coffre ont un réglage « Jeu des fentes » (0,1 mm par défaut), ajouté à l'épaisseur dans chaque fente et retenu d'un modèle à l'autre ; tous les assemblages acceptent la même épaisseur de bois, de 2,5 à 6 mm. Une dimension tapée est arrondie au pas du réglage.

**Bibliothèque : recherche par mots, tri et catégories qui comptent.** Chaque mot tapé est cherché séparément, sans tenir compte des accents ; les catégories affichent le nombre de résultats et se grisent quand elles n'en ont pas ; un tri « Récents d'abord » ou par nom s'ajoute, et une recherche sans résultat propose d'effacer la recherche. Les assemblages (lampe, banc, cadre éclairé, boîte lumineuse) ont leur photo en vignette, et « Supports » rejoint la catégorie « Bureau ».

**Bibliothèque : options et notices traduites.** Les noms des options, des textes et des réglages des modèles (« Prénom », « Forme », « Motif »…) s'affichent en anglais, en allemand et en espagnol, comme les notices de montage des assemblages (chevalet, support bloc-note, lampe télé, banc coffre, boîte lumineuse).

**Fond caméra : préréglages de correction par épaisseur de pièce.** La fenêtre « Réglages du fond caméra… » (menu Affichage de l'éditeur vectoriel) mémorise une correction X / Y pour chaque épaisseur entière de 1 à 20 mm. Choisir une épaisseur, dans le champ ou dans la liste « Préréglage » (qui montre la correction de chaque épaisseur déjà réglée), charge sa correction ; corriger X ou Y met le préréglage à jour. « Estimer les autres épaisseurs » prolonge la correction affichée aux épaisseurs encore à zéro, proportionnellement à l'épaisseur (point de départ à affiner) ; « Remettre cette épaisseur à zéro » efface un préréglage. Les champs acceptent maintenant deux décimales (pas de 0,05 mm). Une fois le fond posé, le menu Affichage et les infobulles des boutons caméra montrent les réglages appliqués (« 5 mm · X +2.25 · Y +1.7 »), et la barre d'état le message de la pose, pour voir que la correction est bien prise en compte.

**Code QR dans l'éditeur vectoriel.** Outils › Code QR… transforme un lien, un texte ou les accès d'un réseau Wi-Fi en un objet vectoriel à graver : modules voisins fusionnés en contours propres, prêt pour le remplissage de gravure. Réglages : taille (zone de silence comprise), correction d'erreur L / M / Q / H, zone de silence, inversion (fond gravé, pour une matière que la gravure éclaircit : ardoise, métal anodisé, bois foncé) et calque de gravure. L'aperçu montre le code sur sa plaque ; un avertissement signale des modules de moins de 0,8 mm ou une zone de silence de moins de 4 modules, et le code est relu comme par un téléphone. Le mot de passe Wi-Fi n'est pas gardé dans les réglages.
Code : `laser_studio_plugins/tools/qrcode/`, encodeur partagé avec Stencil Studio (`plugin_api.qr_code`). Tests : `test_qrcode_geometry.py`, `test_qrcode_tool.py`.

Compagnon : l'alimentation du Raspberry est surveillée. Une ligne d'état permanente en haut de la page web indique « Alimentation : OK » avec la tension quand le Raspberry la mesure (Pi 5) ; en cas de sous-tension ou de bridage (chargeur ou câble insuffisant, cause fréquente de coupures USB et Wi-Fi en pleine gravure), elle devient un bandeau rouge. `/system` expose un indicateur `power`, l'événement `system.warning` (`power_low`) est relayé dans la console de Laser Studio Pro.

**Convertir en tracé pour toutes les formes, les croquis et les groupes, avec Ctrl+Maj+C.** Le bouton de la barre d'édition, jusqu'ici réservé au texte, apparaît pour tout objet convertible : texte, rectangle, ellipse, polygone, étoile, spirale, croquis, et groupe (ses objets sont convertis, sous-groupes compris, le groupe et son opération restent). Position, taille, rotation, miroirs, calque et trous des lettres sont conservés, toute la sélection se convertit en une seule étape d'annulation, et les tracés et images sélectionnés sont laissés tels quels. La commande est aussi dans **Plus › Tracé** et dans la recherche d'actions (F3).
Code : `vector/path_ops.py`, `controllers/path_actions.py`. Tests : `test_canvas_outils.py`.

Un objet se déplace maintenant en cliquant n'importe où dans son contour fermé (marquage, découpe, objet importé de la bibliothèque), pas seulement sur son trait : plus besoin de zoomer pour viser la ligne d'un petit objet. Le curseur devient une croix fléchée au survol. Un trait ou un objet plus petit sous la souris reste prioritaire, et un contour qui couvre plus de la moitié du plateau ne se saisit pas par l'intérieur, pour que le cadre de sélection puisse en partir.

**Dessous de verre : l'aide complète.** La page d'aide décrit la forme, la bordure et ses limites, le trou, le texte et sa réduction, l'image, la série et les messages.
Code : `documentation/aide/outil-dessous-de-verre.md`.

**Documentation : caméra, macros, graveuses en parallèle, journal de diagnostic, série CSV, gabarit, texte sur un contour.** Sept pages d'aide, en français, anglais, allemand et espagnol, décrivent la calibration et l'alignement de la caméra (fond caméra, épaisseur de la matière, correction du décalage, vue en direct), les macros et leur fichier `macros.yaml`, le suivi de plusieurs graveuses en parallèle, le journal de diagnostic (son contenu, comment l'envoyer, le journal détaillé), la duplication en série avec une liste CSV, le gabarit de placement et le texte qui suit un contour (cercle, médaille). La page « Les outils » y renvoie ; elle disait à tort que le fond caméra redemande l'épaisseur à chaque actualisation et, dans les traductions, que la vue caméra en direct est dans le menu Outils (elle est dans le menu Job).

**Site de documentation : nouvelles pages, et un début en anglais, allemand et espagnol.** Le site s'enrichit d'une visite de l'interface (captures refaites), de questions fréquentes, des erreurs et alarmes GRBL expliquées code par code, des graveurs compatibles (Elegoo Phecda 10 W et 20 W, Longer Ray5), de pages « Comprendre » (vitesse, puissance et passes ; focale ; kerf ; origine et cadrage), des étapes Configurer et Graver, des paramètres, et d'une page pour obtenir de l'aide. Un sélecteur de langue mène à l'accueil et à l'installation traduits en anglais, en allemand et en espagnol ; les autres pages restent en français pour l'instant. La page Installation explique comment passer l'avertissement de Windows : les fichiers Windows ne sont pas signés.

**Documentation : gravure en relief, vectorisation, séparation couleur / verre, glossaire, mise à jour.** Trois pages de référence expliquent chaque réglage de la gravure en relief, de la vectorisation d'image et de la séparation couleur / verre, avec un exemple pas à pas et les pièges à éviter. Un glossaire explique en une ou deux phrases les mots de la gravure laser (GRBL, G-Code, homing, kerf, tramage, overscan…). Une page « Mettre à jour, désinstaller » décrit, pour chaque système, comment passer à une nouvelle version ou désinstaller, où sont gardées les préférences et les données, et comment repartir de zéro.

**Référence du code sur le site de documentation.** Pour les développeurs, une page par module (classes, fonctions et signatures), tirée des docstrings et mise à jour à chaque version. En anglais.
Code : `tools/build_docs.py`, `zensical.toml`.

**Toute la documentation en anglais, en allemand et en espagnol.** Le guide de démarrage, les pages « Comprendre », l'aide détaillée, les pages des outils (que le bouton « ? » ouvre), le matériel, la FAQ et « Obtenir de l'aide » sont traduits, avec un menu dans la langue choisie et les mêmes noms de menus et de boutons que l'application. Le sélecteur de langue tombe sur la même page. Seuls le journal des modifications et la section Contribuer restent en français : une courte page renvoie vers eux.
Code : `tools/build_docs.py`, `documentation/en|de|es/`. Tests : `test_build_docs.py`.

**Filet anti-plantage : une erreur inattendue ne ferme plus Laser Studio Pro.** L'erreur est notée dans le journal
avec sa trace complète et une fenêtre, qui ne bloque pas le travail et ne s'affiche qu'une fois quand plusieurs
erreurs se suivent, propose « Copier le rapport » (version, système, trace, sans données personnelles) et l'accès au
journal de diagnostic. Après une fermeture brutale, le lancement suivant le signale de la même façon. Deux fichiers
restent dans le dossier des données pour le support : `errors.log` (avertissements et erreurs, 1 Mo, trois anciens
gardés) et `crash_trace.previous.log` (trace du dernier plantage). Code : `ui/app/error_guard.py`,
`core/debug_log.py`. Tests : `test_error_guard.py`.

Gravure d'image : nouveau filtre **Fusain** dans la liste « Appliquer un filtre », à côté d'« Effet BD ». Il transforme l'image en dessin au fusain, avec trois curseurs réglés en direct : rayon du trait, noirceur et estompage (la part des tons de la photo qui remplit les ombres). Un seul filtre à la fois ; les réglages sont enregistrés avec le projet, et les projets plus anciens s'ouvrent sans filtre.

**Bibliothèque : toutes les notices de montage traduites.** Les 24 modèles qui n'avaient qu'une notice en français (porte-clefs, totems et médailles sportifs, support de téléphone, cadres photo, arbre de vie, horloge, numéro de maison, plaque de porte, boules de Noël, étiquette cadeau, faire-part de naissance) ont maintenant leur notice en anglais, en allemand et en espagnol, affichée dans la langue de l'application. Les notices françaises ont aussi été remises à jour avec les libellés actuels de l'interface (onglets « Configurer » et « Graver », boutons « Importer », « Calculer le G-Code », « Cadrer » et « Lancer »).

**La colonne de droite de Préparer et de Graver se replie comme un tiroir.** Un clic sur la petite flèche « » » en haut à droite de la colonne, ou Ctrl+B, la replie en une fine bande : le dessin ou l'aperçu prend toute la largeur (à 1280 × 672, le canevas de Préparer passe de 821 à 1161 pixels de large). La flèche « « » de la bande, ou Ctrl+B, la rouvre à sa largeur d'avant, et le logiciel s'en souvient au prochain démarrage.
Code : `ui/widgets/side_drawer.py`, `ui/vector_editor/tab.py`, `ui/tabs/preview_2d/tab.py`. Tests : `test_petits_ecrans.py`.

Recadrage d'image : une liste « Format » (Libre, proportions de l'image, carré 1:1, 5:4, 4:3, 3:2, 16:9, personnalisé) remplace la case « Garder les proportions », avec un bouton « Pivoter le format » (paysage / portrait). Choisir un format place aussitôt le plus grand cadre possible, centré ; il reste verrouillé quand on trace, déplace ou redimensionne le cadre, qui ne sort jamais de l'image. Corrige aussi deux défauts : un cadre aux proportions gardées perdait son format au bord de l'image, et tirer un coin déplaçait le coin opposé.

**Réglages dans un dossier à part : `--config-dir`.** Lancée avec `--config-dir DOSSIER` (ou la variable
d'environnement `LASER_STUDIO_CONFIG_DIR`), l'application range tous ses réglages et ses données (sauvegarde
automatique, préréglages, journaux, file d'attente) dans ce dossier, sur tous les systèmes, sans lire ni modifier
les réglages habituels. Un dossier vide donne un premier démarrage : pratique pour essayer une nouvelle version,
faire une démonstration ou repartir de zéro sans rien perdre. Les vidéos de présentation s'en servent.
Code : `core/preferences.py`, `core/paths.py`, `main.py`. Tests : `test_preferences.py`.

**Stencil Studio rejoint les outils.** La nouvelle version de Stencil Studio est un outil comme la boîte, le puzzle ou le porte-clés : elle apparaît dans la liste de la fenêtre des générateurs, avec le même en-tête, le même pied (« Réinitialiser / Annuler / Importer ») et le bouton « ? » qui ouvre sa page d'aide. On l'ouvre aussi par Outils › « Stencil Studio (nouvelle version)… » ou depuis la barre d'outils. Ses contours arrivent dans l'éditeur rangés sur leurs calques (découpe, cadre, gravure, une plaque par calque pour un multicouche), et **Ctrl+Z** annule l'ajout d'un coup. L'image et les réglages sont gardés comme pour les autres outils, ceux de l'essai précédent compris. L'entrée « Stencil Studio (nouvelle version, essai) » disparaît ; la version web reste dans Outils › « Stencil Studio », inchangée.
Code : `laser_studio_plugins/tools/stencil/`, `plugin_api.stencil_export_objects`, `controllers/vector_import.py` (`stencil_objects`). Tests : `test_stencil_qt_page.py`, `test_tool_plugins.py`, `test_main_window.py`, `test_settings_windows.py`.

**Stencil Studio (nouvelle version) : les finitions de la version actuelle.** Ponts manuels tracés sur le pochoir (on peut maintenant les déplacer en les glissant), guides du low poly, accroche et texte dans l'anneau ; **Ctrl+Z** annule aussi les ponts et les guides. Une rubrique repliée « Caisson lumineux » ajoute à l'import les pièces du caisson et le test de souplesse, posés à droite de la plaque, et enregistre le gabarit du diffuseur en PDF. « Mes réglages » garde vos réglages sous un nom, et « Image du canevas » reprend l'image posée dans l'éditeur, comme le puzzle.
Code : `stencil_studio/ui/qt/page.py`, `stencil_studio/ui/qt/previews.py`, `stencil_studio/core/export.py`, `laser_studio_plugins/tools/stencil/`. Tests : `test_stencil_qt_page.py`, `test_stencil_import.py`.

**Stencil Studio (nouvelle version) : ce qui manquait encore de l'ancienne version.** Recherche dans les réglages ; ↺ remet un réglage changé à sa valeur de départ et « • » signale sa rubrique ; chaque rendu (trame, lignes, low poly, code QR, relief en couches) a son style prêt à l'emploi ; vues **Matière**, **Original** et **Superposition** dans l'onglet Rendu ; statistiques complètes sous les onglets (seuil, pièces supprimées, part du sujet, résumé du caisson…). Le caisson et le test de flexibilité s'enregistrent aussi seuls, en SVG ou en DXF. « Mes réglages » s'exportent et s'importent, et un fichier de réglages (avec le cadre et le sujet) s'enregistre et se recharge au format de la version précédente.
Code : `stencil_studio/ui/qt/page.py`, `stencil_studio/ui/qt/settings_column.py`, `laser_studio/ui/widgets/form_controls.py` (`Section.set_modified`). Tests : `test_stencil_qt_page.py`, `test_form_controls.py`.

**Stencil Studio : une nouvelle version, à côté de l'actuelle.** Le Studio prend la présentation des outils (Boîte, Puzzle…) : une colonne de réglages courte (Image, Rendu, Forme et taille, Détails, Solidité ; le reste replié, « Réglages avancés » à part), trois onglets d'aperçu (Photo pour le cadre et le sujet, Pochoir, Rendu en bois rétroéclairé) et le pied commun « Réinitialiser / Annuler / Importer ». Le style se choisit en boutons et d'office d'après l'image (photo : Portrait, dessin : Trait, logo : Silhouette). L'aperçu montre ce qui part : détails trop petits retirés en orange, attaches trop fines en bleu, avec le bouton qui corrige (« Les garder avec des ponts », « Les élargir ») ; les attaches plus fines que le plus petit détail sont élargies d'office. Les réglages et l'image sont gardés d'une ouverture à l'autre. La version actuelle reste dans le menu, inchangée.
Code : `stencil_studio/ui/qt/`, `stencil_studio/core/quality.py`, `laser_studio_plugins/tools/stencil/`. Tests : `test_stencil_qt_page.py`, `test_stencil_fabrication.py`, `test_main_window.py`.

**Stencil Studio (nouvelle version) : relief en couches complet.** La pipette choisit les couleurs des plaques en cliquant sur la photo, une plaque se change d'un clic sur sa couleur et les flèches changent leur ordre. À l'import, chaque plaque arrive sur son propre calque, de sa couleur. L'onglet Rendu montre aussi les plaques empilées, et la couleur de la lumière se choisit à côté du rétroéclairage.
Code : `stencil_studio/ui/qt/layer_colors.py`, `stencil_studio/ui/qt/page.py`. Tests : `test_stencil_qt_page.py`, `test_stencil_import.py`.

**Vidéos de présentation sur YouTube.** Aide › Vidéos (YouTube) ouvre la chaîne Laser Studio Pro dans le navigateur. Sur le site de documentation, la vidéo de prise en main se regarde depuis l'accueil et le guide de démarrage, et la chaîne est citée dans « Obtenir de l'aide » et en pied de page.
Code : `core/constants.py`, `ui/help/__init__.py`, `ui/app/menu/`. Tests : `test_about_dialog.py`.

**Un dessin plus grand que le plateau se grave sur plusieurs plateaux.** Quand un modèle de la bibliothèque, une boîte ou un autre générateur (ou un SVG / DXF importé) dépasse du plateau, l'éditeur propose de répartir ses pièces sur 2 plateaux ou plus, ou de les ranger sur un seul si cela suffit. Une barre au-dessus du canevas passe de l'un à l'autre ; « Tout mettre en file d'attente » calcule tous les plateaux. À la fin de chacun, la file attend que vous ayez changé la matière et confirmé. Pour un dessin déjà présent : Disposer › « Répartir sur plusieurs plateaux… ». Les plateaux sont enregistrés dans le projet, et Ctrl+Z annule la répartition.
Code : `vector/plates.py`, `controllers/plates.py`, `ui/vector_editor/plates_bar.py`, `models/vector_document.py`, `controllers/job_queue.py`, `controllers/job_follow.py`. Tests : `test_plates.py`, `test_job_follow.py`.

**Bibliothèque : bac de rangement à façade basse** (catégorie Bureau). Un bac ouvert en cinq pièces assemblées par des tenons courts, dont les côtés descendent en pente vers l'avant. Longueur, largeur, hauteurs avant et arrière, pente, tenons, jeu et épaisseur du bois (2,5 à 6 mm) se règlent dans la fiche ; les tenons se répartissent tout seuls. La fiche montre un rendu 3D monté et éclaté.
Code : `laser_studio_plugins/tools/library/bac_rangement.py`, `tools/library_photo.py`, `resources/library/bureau/bac-rangement/`. Tests : `test_library_builders.py`.

**Bibliothèque : marque-page personnalisable** (catégorie Bureau). Un marque-page de 140 x 50 mm en dix formes : rectangle arrondi, pointe, onglet, arche, ruban, étiquette, crayon, chat, cœur et fusée. La fiche reçoit une photo ou un dessin, un prénom et un message, avec trois dispositions, un liseré gravé simple ou double et un trou de 3 à 6 mm pour un ruban.
Code : `laser_studio_plugins/tools/library/marque_page.py`, `tools/library_photo.py`, `resources/library/bureau/marque-page-personnalisable/`. Tests : `test_library_builders.py`.

### Modifié
**Aide en ligne dans la langue du logiciel.** F1, Aide › Documentation et le bouton « ? » des outils ouvrent la documentation en anglais, en allemand ou en espagnol quand l'interface est dans cette langue.

**L'aide s'ouvre dans le navigateur, sur le site de la documentation.** La touche F1 et le menu Aide › Documentation ouvrent l'aide en ligne (https://jgood3d.github.io/laser-studio-pro/aide/), et le bouton « ? » (ou F1) de la fenêtre des générateurs ouvre la page de l'outil affiché. L'aide n'est plus embarquée dans l'application : elle est toujours à jour et se lit avec la recherche et les images du site.
Code : `ui/help/`, `core/constants.py` (`DOC_URL`). Tests : `test_tool_plugins.py`, `test_generators_window.py`, `test_main_window.py`.

**Bibliothèque : la fiche s'ouvre dans la page.** Plus de seconde fenêtre : la fiche d'un modèle remplace la grille, et « ‹ Tous les modèles » (ou Alt+Gauche) y revient. Les réglages sont rangés en sections repliables (modèle, matière, dimensions, décor, prénoms, textes, images, à propos), l'aperçu se calcule sans figer la fenêtre et indique la taille et le nombre de pièces, et un avertissement signale un modèle plus grand que le plateau, sans empêcher l'import. La fenêtre retient la catégorie, la recherche, le tri et le dernier modèle.

**Bibliothèque : auteurs, licence et origine de chaque modèle.** La fiche affiche, dans son onglet « Licence » à côté de l'aperçu, les auteurs, la licence avec une phrase qui dit ce qu'elle vous permet, l'origine du dessin et les crédits (pictogrammes, police). Un modèle sans auteur connu est attribué à Laser Studio Pro, sous CC BY-SA 4.0 comme le reste de la bibliothèque. LaserGRBL est cité dans le README comme logiciel de référence dont Laser Studio Pro s'inspire.

**Boîte : aide complétée et textes repris.** La page d'aide montre les six couvercles en image et explique les cotes intérieures, la mesure du kerf sur un peigne d'essai, les préréglages, les décors et l'imbrication. Les chiffres de la page suivent la langue (« 100,0 × 70,0 mm » en français), les libellés ont tous leurs deux-points, et « Envergure du papillon » devient « Taille du motif », quel que soit le motif.
Code : `documentation/aide/outil-boite.md`, `tools/box/texts.py`. Tests : `test_box_dialog.py`.

**Boîte : la fenêtre ne fige plus, même pour une grande boîte.** La boîte se calcule en arrière-plan, après une courte pause de frappe, et la vue 3D seulement quand son onglet est affiché. Le calcul lui-même est bien plus rapide : 0,13 s au lieu de 4 s pour 20 × 20 cloisons, 25 ms au lieu de 1,1 s pour une boîte de 600 mm. Une boîte mesure au plus 1 000 mm de côté (2 000 mm figeaient la fenêtre 47 s). « Importer » reprend la boîte déjà calculée.
Code : `tools/box/dialog.py` (`BackgroundPreview`), `tools/box/geometry.py` (`rectilinear_loops`, `_label_spot`, `MAX_SIZE`). Tests : `test_box_dialog.py`, `test_box_generator.py`.

**Boîte : les décors se modifient sur place et se placent à la souris.** Plus d'étape « Ajouter ce décor » : « + Texte » crée une ligne où l'on tape le texte, qui n'est donc plus perdu ; « + Image SVG… » ajoute un dessin. La face se choisit dans la liste ou d'un clic dans le plan de découpe, et le décor se glisse dans l'aperçu (les champs X / Y restent pour la précision). Un décor posé sur une face absente est signalé sous l'aperçu.
Code : `tools/box/dialog.py`, `tools/box/preview.py`. Tests : `test_box_dialog.py`.

**Boîte : page refaite, comme celles du puzzle et du porte-clés.** Les réglages sont rangés en sections repliables (boîte, matière, couvercle, compartiments, gravure et décor, pieds, calques), avec un résumé à côté du titre replié. Le couvercle se choisit parmi six boutons, et seuls ses réglages s'affichent. « Partir de » applique un modèle dès qu'on le choisit (boîte simple, bijoux, thé ou les vôtres) ; « ⋯ » enregistre ou supprime les vôtres, en demandant avant de remplacer. Le plan de découpe se zoome ; une ligne d'état donne les cotes, les pièces, la planche et le plateau, et « À prévoir » la tige et les aimants. Une erreur s'écrit sous le champ en cause, avec la correction en un clic (« Mettre 18,0 mm »).
Code : `tools/box/dialog.py`, `tools/box/preview.py`, `tools/box/labels.py`, `ui/widgets/form_controls.py` (`ChoiceButtons(columns=…)`). Tests : `test_box_dialog.py`.

**Boîte : une planche plus grande que le plateau propose l'imbrication.** La ligne d'état prévient avant l'import ; l'import reste permis, les pièces arrivent sélectionnées et le message propose « Imbrication auto » pour les ranger sur le plateau.
Code : `tools/box/build.py` (`fits_bed`), `plugin_api.py` (`ToolContext.select`). Tests : `test_box_dialog.py`.

**Boîte : la vue 3D est celle des autres générateurs.** Elle reprend la vue des plaques (rotation, molette, matière, export PNG) ; le veinage suit maintenant chaque planche dans l'espace, et l'échelle ne bouge plus quand on ouvre le couvercle ou qu'on éclate la boîte.
Code : `ui/widgets/plate_3d_view.py` (`Plate3DView(order=…, grain=…)`, `set_faces(…, extent)`), `tools/box/model_3d.py` (`extent`, `grain_lines`) ; `tools/box/preview_3d.py` et le code mort de `geometry.py` retirés. Tests : `test_box_dialog.py`, `test_box_generator.py`.

**Boule de Noël : page refaite.** Les modèles sont dans un bandeau en haut de la page, dessinés avec votre prénom (plus de fenêtre « Modèles… » à part). Les réglages sont rangés en rubriques (Prénom, Boule, Motif, Remplissage, Calques et feuille) et ceux qui n'ont pas d'effet sont cachés ; le choix gravé ou découpé, les barres et l'accroche se font par boutons, les libellés sont plus clairs (« Hauteur des lettres », « Position verticale »). L'aperçu se zoome, a sa légende et dit la taille de la boule et les ponts ajoutés. Il se calcule en arrière-plan, comme les vignettes des modèles : la fenêtre ne fige plus.
Code : `tools/ornament/dialog.py`. Tests : `test_ornament_dialog.py`.

**Boule de Noël : série de prénoms vérifiée avant l'import.** Avec plusieurs prénoms, une liste dit l'état de chacun (✓, ponts ajoutés, lettres trop petites, prénom trop long…) et un clic montre sa boule. Les boules se calculent pendant la saisie : poser 100 boules prend un instant au lieu de près de 2 secondes figées. Elles sont rangées sur des feuilles de la taille choisie au lieu d'une planche sans fin ; si la série en prend plus d'une, les boules sont sélectionnées et le message propose « Imbrication auto », sans question à fermer. Chaque boule arrive sur le canevas en un groupe.
Code : `tools/ornament/batch.py`, `build.py`, `dialog.py`. Tests : `test_ornament_solidity.py`, `test_ornament_dialog.py`.

**L'aperçu de « Graver » se calcule toujours tout seul, même pour un dessin long à calculer.** Plus besoin de cliquer sur « Calculer le G-Code » pour une grande photo : le calcul part à l'ouverture de « Graver » et après chaque changement, avec sa barre de progression ; « Annuler » l'arrête toujours.
Code : `controllers/job.py`, `controllers/auto_compute.py`. Tests : `test_auto_compute.py`.

Éditeur vectoriel : le bouton « Conserver le ratio » (chaîne à droite de Largeur et Hauteur) est fermé dès la première utilisation et garde le dernier choix d'une session à l'autre, au lieu de repartir ouvert à chaque démarrage.

**Dessous de verre : page refaite, choix en boutons et alertes qui proposent la correction.** Forme, bordure, trou (aucun, au bord, au centre), contenu et gravure de l'image se choisissent d'un clic sur des boutons ; la taille, la profondeur et le nombre de motifs, la hauteur du texte et la taille de l'image ont un curseur. Le champ du texte montre 3 lignes, la police, le gras et l'italique tiennent sur une ligne, et l'espacement, les décalages, la rotation et les tons de l'image passent dans « Plus de réglages ». L'aperçu se zoome et dit sous lui la taille et le nombre de dessous ; le texte qui sort de la pièce ou tombe sur le trou y est en rouge, la bordure trop fine en orange. Une alerte sous la rubrique en cause propose la correction en un clic : « Réduire le texte », « Mettre le trou au bord », « Passer à 33 motifs ». Les réglages enregistrés se rechargent tels quels.
Code : `tools/coaster/dialog.py`, `tools/coaster/generator.py`. Tests : `test_coaster_rules.py`.

**Dessous de verre : réglages rangés en rubriques, options sans effet cachées.** Forme et bordure, trou, gravure, texte, image, série, calques : chaque groupe a son cadre, comme dans la guirlande. Les parties texte ou image n'apparaissent que si on les grave. Dans l'aperçu, les lettres comme le O restent creuses.
Code : `tools/coaster/dialog.py`. Tests : `test_coaster_rules.py`.

**Dessous de verre : une seule section « Série », avec l'aperçu de la planche.** Les lignes du texte, les modèles, les exemplaires, la feuille et l'écart sont réglés au même endroit, et un onglet « Série » montre la planche telle qu'elle sera posée. Le rangement garde le meilleur placement entre une grille et l'imbrication : 6 ronds de 90 mm au lieu de 5 sur une feuille de 300 × 200 mm. Les exemplaires qui ne tiennent pas sont annoncés avant la pose et posés sur une 2ᵉ feuille.
Code : `tools/coaster/sheet.py`, `dialog.py`. Tests : `test_coaster_sheet.py`.

**Site de documentation : l'accueil devient la page de téléchargement.** Il présente le logiciel en quelques captures et photos, donne le bon fichier pour chaque système, dit quels graveurs sont compatibles et propose un parcours « Premiers pas ». La page Installation est refaite système par système, avec les pièges du premier lancement (avertissement de Windows, application non signée sous macOS, FUSE pour l'AppImage, groupe `dialout` sous Linux). L'ancienne page de présentation (`presentation/`) est retirée, et les notes de la 3.0.7 apparaissent dans « Nouveautés ».
Code : `documentation/index.md`, `documentation/installation.md`, `tools/build_docs.py`.

**Une gravure terminée le dit, et libère la graveuse d'un clic.** Quand une gravure se termine sans erreur, son onglet affiche « La gravure s'est terminée avec succès » ; « OK » ferme l'onglet, et la graveuse est aussitôt disponible pour une autre gravure.

**Guirlande / Prénom : page refaite.** Le type se choisit par deux boutons en haut (« Guirlande à suspendre », « Prénom à poser ») ; les réglages sont rangés en rubriques repliables qui résument leurs réglages, les trous, le socle et les pièces se choisissent par boutons, une phrase explique chaque socle, et le champ du texte montre trois lignes. Sous l'aperçu, la taille de l'ensemble, le nombre de pièces et s'il tient sur le plateau ; plus grand, le plateau apparaît en pointillé et une alerte propose de couper la ligne la plus longue. Les lettres sans place pour un trou proposent « Mettre des oreilles ». L'aperçu se zoome, montre les ponts ajoutés en vert et se calcule en arrière-plan : la page ne fige plus, même avec les trous dans la lettre (environ 7 fois plus rapides). À l'import, les avertissements suivent la notification au lieu d'une fenêtre, et un ensemble plus grand que la feuille est sélectionné, prêt pour l'imbrication auto. Les réglages enregistrés se rechargent tels quels.
Code : `tools/garland/dialog.py`, `generator.py`, `layout.py`, `build.py` ; `Alert` dans `ui/widgets/form_controls.py`. Tests : `test_garland_dialog.py`, `test_garland_layout.py`.

**La hauteur du texte est celle des majuscules, dans tous les outils à texte.** Le dessous de verre, la boule de Noël et le porte-clés suivent maintenant la règle de la guirlande : 12 mm demandés donnent un « H » de 12 mm gravé, quelle que soit la police. Les réglages déjà enregistrés sont convertis une seule fois : les pièces gardent la même taille de texte.
Code : `vector/text_outline.py` (`plugin_api.text_path`), `tools/coaster`, `tools/ornament`, `tools/keychain`. Tests : `test_text_height_rule.py`.

- **Menu Outils** : les générateurs (bibliothèque, boîte, puzzle, boule de Noël, porte-clés, dessous de verre, guirlande) sont rangés dans un sous-menu **Générateurs**, une entrée par outil.
- **Vue caméra en direct** : elle passe du menu Outils au menu **Job**, à côté de la pause et de la reprise, et a son bouton par défaut dans la barre d'outils.

**Les pages des outils se ressemblent davantage.** La police, « Gras » et « Italique » sont sur une même ligne, avec les mêmes interrupteurs, dans le porte-clés, la boule de Noël, le dessous de verre et la guirlande ; « Italique » est grisé quand la police n'a pas d'italique, au lieu de pencher les lettres à la main. Les onglets de l'aperçu s'appellent partout « Plan » et « 3D » (la boîte aussi), et la vue 3D ne se calcule que quand on l'ouvre. La boule de Noël et le dessous de verre ont des rubriques repliables comme les autres outils (l'état replié est gardé) ; les libellés du dessous de verre finissent par « : », la légende de la boule prend une majuscule. Le dessous de verre utilise l'alerte commune des autres outils, et les avertissements de la boîte et de la bibliothèque prennent l'ambre du thème.
Code : `ui/widgets/form_controls.py` (`FontRow`, `PlanAnd3DTabs`), `vector/plate_shapes.py`. Tests : `test_form_controls.py`.

**Plus de place pour le dessin sur un petit écran.** Quand l'écran offre moins de 900 pixels de haut (portable 15" réglé à 125 ou 150 %, écran 1366 × 768), l'interface prend d'elle-même une densité compacte : champs, cadres, onglets et barres d'outils plus serrés, sans rien à régler. La barre d'édition de Préparer passe en icônes seules quand ses noms ne tiennent plus (le nom reste au survol) : plus aucun bouton ne disparaît sous « » ». L'aide de l'outil actif quitte le dessous du canevas pour la barre d'état, sur une ligne (entière au survol). À 1280 × 672, le canevas passe de 759 × 410 à 769 × 460 pixels et tous les outils du rail restent visibles. Rien ne change sur un grand écran.
Code : `ui/app/theme.py`, `ui/vector_editor/tab.py`, `ui/statusbar/status_bar.py`. Tests : `test_petits_ecrans.py`.

**Encore un peu de place pour le dessin sur un petit écran.** Sous 900 pixels de haut, les menus Fichier, Job, Outils et Aide passent derrière un bouton ☰, à gauche du badge LSP : la barre de menus ne prend plus de hauteur, et les raccourcis clavier des menus (Ctrl+S, F5…) marchent comme avant. Sous 1600 pixels de large, la colonne de droite de Préparer passe de 420 à 340 pixels, et les colonnes de l'œil, du cadenas et du laser de la liste des objets se resserrent à la largeur de leur icône, pour laisser la place aux noms. À 1280 × 672, le canevas passe à 849 × 485 pixels (759 × 410 avant ces changements). Rien ne change sur un grand écran.
Code : `ui/app/header.py`, `ui/app/menu/menu_bar.py`, `ui/vector_editor/tab.py`, `ui/vector_editor/objects_panel.py`. Tests : `test_petits_ecrans.py`.

**Porte-clés et dessous de verre : une seule façon de composer la planche d'images.** Les deux outils posent leurs images raster sur la feuille avec le même code, et les fichiers temporaires sont effacés à la fermeture.
Code : `vector/sheet_raster.py`, `tools/keychain/sheet.py`, `tools/coaster/sheet.py`. Tests : `test_coaster_sheet.py`, `test_keychain_sheet.py`.

**L'onglet « Séparation couleur / verre » prend l'allure des outils.** Les réglages sont rangés en rubriques qui se replient (Plaque de verre, Recadrage, Calque noir, Calque couleur, Simulation du rétroéclairage) ; chaque curseur a son champ, où l'on tape la valeur, avec la virgule et l'unité (« Saturation (%) : 140 », « Diffusion de la lumière (mm) : 0,15 ») ; le cadrage et le support se choisissent sur des boutons. Les quatre aperçus (Original, Gravure, Impression, Simulation) se choisissent par des boutons en haut de la zone, qui se zoome comme celle des générateurs, avec la taille de la plaque et des fichiers dessous. En bas, toujours visibles : **Réinitialiser**, l'état (« Calcul… ») et **Exporter les fichiers d'impression…**. La colonne n'a plus de barre de défilement horizontale. Les réglages sont gardés d'une fois sur l'autre. Le curseur, le bouton, le message et l'en-tête du G-Code de la grille de test disent tous « Engraissement du point ». L'image du canevas porte un nom traduit (« Separation » en anglais…) ; celle d'un ancien projet est toujours reconnue. F1 sur l'onglet ouvre sa page d'aide.
Code : `ui/tabs/separation/`, `controllers/separation.py`, `controllers/separation_image.py`, `models/separation.py`. Tests : `test_separation_tab.py`, `test_separation_controller.py`, `test_separation_engine.py`, `test_separation_image.py`.

**Stencil Studio : calques des plaques temporaires.** En relief en couches, chaque plaque arrive sur un calque de la couleur choisie à la pipette. Ces calques ne sont pas mémorisés pour la machine : ils disparaissent au démarrage suivant (un projet enregistré les garde).

**Porte-clés et Stencil Studio partagent le détourage par IA par le contrat des outils.** Le porte-clés passe par `plugin_api.subject_mask` au lieu d'importer Stencil Studio : rien ne change à l'écran.
Code : `plugin_api.py`, `laser_studio_plugins/tools/keychain/image.py`. Tests : `test_keychain_image.py`.

**L'anglais devient la langue de référence du projet.** Le `README.md` affiché sur GitHub est désormais en anglais, et sa version française s'appelle `README_FR.md` ; chacun renvoie vers l'autre et donne les mêmes informations (installation par système, documentation, chaîne YouTube, licence, soutien). La documentation anglaise du site a été relue page par page pour dire la même chose que la documentation française. Le paquet RPM installe les deux README.
Fichiers : `README.md`, `README_FR.md`, `documentation/en/`, `packaging/fedora/laser-studio-pro.spec`.

**Stencil Studio : une seule version, en fenêtre Qt, et une installation plus légère.** L'ancienne version web de Stencil Studio (une page affichée par un navigateur Chromium embarqué, QtWebEngine) est retirée. Outils › **Stencil Studio…** ouvre la version Qt de la fenêtre des générateurs, qui la remplace avec les mêmes réglages et les mêmes calculs ; un bouton « Stencil Studio » déjà placé dans la barre d'outils ouvre désormais cette version. Laser Studio Pro n'a plus besoin de QtWebEngine : les paquets (pip, Debian, Fedora) ne le demandent plus et l'exécutable perd environ 250 Mo une fois installé. L'action « Stencil Studio » du clic droit sur l'icône du menu des applications (Linux) et le lancement seul dans le navigateur (`python -m stencil_studio`) disparaissent avec la version web.
Code : `ui/app/menu/`, `controllers/window.py`, `main.py`, `stencil_studio/`, `packaging/`. Tests : `test_toolbar_defaults.py`, `test_bundle_filter.py`, `test_stencil_api.py`, `test_stencil_spec.py`.

### Corrigé
**« Gravure en relief » peut de nouveau être ajoutée à la barre d'outils.** L'action existait dans le menu Outils mais manquait au catalogue de Paramètres > Barre d'outils : elle n'y était pas proposée, et une barre qui la contenait la perdait au chargement. Elle est maintenant dans le groupe « Outils », après la vectorisation d'image.

**Bibliothèque : les boules vectorisées s'importent plus vite.** Les quatre boules de Noël tirées d'une image (banderole, cerf et sapins, prénom découpé) sont simplifiées à 0,05 mm, sans différence visible : leurs fichiers pèsent quinze fois moins, et l'onglet « Fichier SVG » de la boule « prénom découpé », que Qt tronquait, s'affiche en entier. Les deux boules « cerf et sapins » s'appellent maintenant « variante 1 » et « variante 2 ».

**Bibliothèque : ménage des modèles.** Les fichiers jamais lus (sauvegarde de la lampe télé, photos et aperçus inutilisés du banc coffre) sont retirés, les deux porte-clefs sportifs ne gardent plus de chemin personnel laissé par Inkscape, et la licence des pictogrammes Material Symbols n'est plus copiée dans trois dossiers mais rangée une fois à la racine de la bibliothèque. Les paquets Debian et Fedora déclarent la bibliothèque sous CC BY-SA 4.0, avec ses exceptions.

**Bibliothèque : ouverture et fiche plus rapides.** Les vignettes se calculent une à une hors de l'interface, sans bloquer la grille ni la recherche ; un modèle paramétrique n'est plus recalculé à chaque frappe pour les mêmes dimensions, et l'image choisie pour une zone n'est plus relue à chaque affichage.

Générateur de boîte, couvercle à charnière vivante : le coin arrière haut des parois gauche et droite est maintenant arrondi comme l'extérieur de la zone qui plie, au lieu de dépasser en angle droit. Le plan de découpe et l'aperçu 3D le montrent.

**Boîte : en cotes intérieures, la hauteur saisie est enfin la place utile sous le couvercle.** Pour une boîte ouverte, la boîte faisait 3 mm de trop ; avec un couvercle posé (rebord) ou coulissant, il manquait 3 mm sous le couvercle : une boîte à cartes était trop basse. La hauteur va maintenant du fond jusque sous la plaque, son rebord ou la plaque coulissante, et jusqu'au bord pour une boîte ouverte. La charnière vivante n'est pas modifiée.
Code : `tools/box/geometry.py` (`inner_height_extra`). Tests : `test_box_generator.py` (hauteur mesurée sur la boîte montée, pour chaque couvercle).

**Boîte : les réglages sont de nouveau retenus dès qu'un décor est posé, et une pièce n'est plus qu'un objet.** Avec un texte ou un SVG sur une face, aucun réglage de la boîte n'était gardé pour la fenêtre suivante ; ils le sont, décors compris. Chaque pièce arrive sur le canevas en un seul objet, trous et fentes de charnière compris (46 objets au lieu de 966 pour une boîte à 20 × 20 cloisons) : elle se déplace d'un clic. Le message de fin s'affiche dans la barre d'état au lieu d'une fenêtre à fermer, et signale un décor posé sur une face que la boîte n'a pas.
Code : `tools/box/build.py`, `tools/box/geometry.py` (`BoxDecor.to_dict` / `from_dict`), `plugin_api.py` (`format_numbers`). Tests : `test_box_dialog.py`, `test_box_generator.py`, `test_generators_controller.py`.

**Boule de Noël : plus rien ne tombe à la découpe.** Le point d'un i, un accent, un tréma, un trait d'union ou une lettre qui ne touche rien sont reliés au reste de la boule par des ponts de 1,5 mm (case « Relier les points et les accents », cochée par défaut) : sur 40 prénoms courants, 19 perdaient un morceau, plus aucun. Les ponts sont dessinés en vert dans l'aperçu ; case décochée, ce qui tomberait est dessiné en ambre et un avertissement propose de relier, de prendre deux barres ou de graver le prénom.
Code : `tools/ornament/region.py`. Tests : `test_ornament_solidity.py`.

**Boule de Noël : attaches plus solides.** La paroi autour du trou de la ficelle grandit avec la boule (au moins 1,8 mm, 3 % du diamètre au-delà : 12 mm pour une boule de 400 mm au lieu de 1,7). Les étoiles et le flocon « Étoile » suspendus sont tenus par leur corps et non plus par leur pointe, et la flamme des bougies garde au moins 1,2 mm de bois autour de son évidement. Un prénom trop petit est signalé sans bloquer l'import (lettres découpées sous 4 mm, gravées sous 3 mm), comme un caractère que la police ne sait pas dessiner (émoji).
Code : `tools/ornament/geometry.py`, `motifs.py`, `region.py`. Tests : `test_ornament_solidity.py`.

**Le bouton de calcul de l'onglet Graver s'appelle « Calculer le G-Code ».** Il s'appelait « Calculer l'aperçu » (et « Recalculer l'aperçu ») alors qu'il calcule le G-Code, dont l'aperçu n'est que l'affichage ; on ne comprenait pas qu'il fallait le cliquer pour que la gravure soit prête quand le dessin est long à calculer. Les messages du bloc Lancement (« Calcul du G-Code en cours… », « le G-Code du dessin sera calculé à la fin ») suivent, dans les quatre langues.

**Boutons des boîtes de dialogue traduits.** Les boutons standard (Oui, Non, Annuler…) des confirmations s'affichaient en anglais ; ils suivent maintenant la langue de l'interface.

**La description de la sélection suit la taille saisie.** Après avoir changé la largeur ou la hauteur dans le panneau des propriétés, la ligne qui décrit l'objet (par exemple « Image gravée (300.0 × 199.2 mm) ») gardait l'ancienne taille jusqu'à la sélection suivante. Elle se met à jour aussitôt.

**Dessous de verre : des messages qui donnent la limite.** Chaque réglage refusé dit la plage à respecter, et les champs s'arrêtent aux mêmes bornes. De nouveaux avertissements signalent un texte qui passe à moins de 1 mm du trou et les caractères que la police ne dessine pas (un émoji, par exemple). Une notification donne, après la pose, le nombre de dessous et la taille de l'ensemble. L'avertissement prend la couleur du thème, lisible sur chacun.
Code : `tools/coaster/texts.py`, `build.py`, `ui/app/theme.py`. Tests : `test_coaster_rules.py`.

**Dessous de verre : aperçu plus rapide.** L'aperçu se calcule dans un fil à part, avec « Calcul… » s'il tarde ; l'image raster d'un modèle est préparée une seule fois pour toutes ses pièces de la série.
Code : `tools/coaster/dialog.py`.

**Dessous de verre : plus rien de gravé hors de la pièce, plus rien de fragile.** Un texte trop long rétrécit pour garder 1,5 mm de bois autour de lui (case « Réduire si le texte dépasse », cochée par défaut) et un avertissement le dit s'il descend sous 4 mm. Le trou au bord garde toujours 2 mm de bois au-dessus de lui, quelle que soit la bordure. Le nombre de motifs s'arrête à ce qui tient pour la profondeur choisie, et l'aperçu montre en orange les zones où il reste moins de 1,5 mm de matière. Une image vectorielle est rognée à 1 mm du bord.
Code : `tools/coaster/generator.py`, `image.py`. Tests : `test_coaster_rules.py`.

**Comparaison des tramages : le choix se voit dans le panneau.** Un clic sur une vignette de la fenêtre « Algorithme de tramage » appliquait bien l'algorithme à l'image, mais la liste « Algorithme » du panneau gardait l'ancien. Elle montre maintenant l'algorithme choisi. Le bouton « Jarvis, Judice & Ninke » s'affichait « Jarvis, Judice _Ninke » : il est écrit en entier.

**Guirlande et prénom à poser : rien ne tombe, rien ne se touche.** Les morceaux détachés sont maintenant reliés sur la pièce entière, et plus seulement à l'intérieur d'une lettre : en prénom à poser, le trait d'union de « Jean-Baptiste », l'apostrophe de « l'Été », « = » et « ÷ » tiennent à l'embase par un pont (la case « Relier » les retire). Les oreilles de deux lettres étroites voisines (« lil » de « Maximilien », gros trous sur de petites lettres) ne se chevauchent plus : l'écart se compte depuis l'oreille quand elle déborde de la lettre ; le contour épaissi ne fait plus toucher deux lignes. Un trou percé dans la lettre garde toujours au moins 1,6 mm de matière autour ; sans place, la lettre n'a pas de trou et l'alerte propose « Oreille au-dessus de la lettre ». En semis ajouré, deux dessins restent à 1,6 mm l'un de l'autre au moins.
Code : `vector/path_ops.py` et `plugin_api.py` (`bridge_islands`, aide commune des ponts), `laser_studio_plugins/tools/garland/`. Tests : `test_bridge_islands.py`, `test_garland_fabrication.py`, `test_garland_layout.py`.

**Guirlande : des messages justes.** Une police qui ne donne aucun contour (le Rubik italique de Fedora) affiche « police illisible » au lieu de « Saisissez au moins une lettre. » ; les caractères absents de la police (émoji) sont signalés au lieu de disparaître sans un mot ; une écriture fine (Dancing Script à 20 mm) déclenche l'alerte « lettres fines » ; « Italique » est grisé quand la police n'a pas d'italique ; l'écart entre les lettres d'une guirlande ne descend plus sous 1 mm dans le champ ; les erreurs de luminosité et de contraste ont leur texte.
Code : `laser_studio_plugins/tools/garland/` (`generator.py`, `dialog.py`, `texts.py`). Tests : `test_garland_fabrication.py`, `test_garland_dialog.py`.

Gravure d'image : « Afficher l'originale » montre de nouveau l'effet des réglages de la photo (luminosité, contraste, gamma, netteté) et, désormais, du filtre Effet BD ou Fusain ; seuls le négatif et le tramage sont laissés de côté.

**F1 ouvre la bonne page d'aide, et le journal de diagnostic suit la langue.** F1 mène à sa page depuis les pages
Caméra et Macros des Paramètres et depuis les fenêtres Dupliquer en série, Gabarit de placement et Journal de
diagnostic. L'en-tête de `macros.yaml` donne l'adresse de l'aide des macros. La description de l'installation, en tête
du journal, est dans la langue de l'interface. Tests : `test_help_links.py`.

**Alt + lettre ouvre les menus.** Les titres de la barre de menus n'avaient pas de lettre soulignée : Alt+F (Fichier), Alt+J (Job), Alt+O (Outils) et Alt+A (Aide) ouvrent maintenant leur menu, dans les quatre langues (en anglais Alt+F, J, T, H ; en allemand Alt+D, J, W, H ; en espagnol Alt+A, T, H, Y). Sur un petit écran, où les menus sont rangés derrière le bouton ☰, ces touches marchent aussi.
Code : `i18n/texts/app.py`. Tests : `test_settings_windows.py`, `test_petits_ecrans.py`.

**Sur un petit écran ou un portable réglé à 125 ou 150 %, tout reste dans l'écran.** Avec le graveur connecté et plusieurs outils ouverts (gravure en relief, vectorisation, séparation), la fenêtre devenait plus large que l'écran et le bouton ARRÊT D'URGENCE sortait à moitié à droite : dès deux outils ouverts, ils sont maintenant réunis sous un seul bouton « Outils (N) » dans l'en-tête, dont le menu ouvre chacun. Les fenêtres Paramètres, Recadrer une image et À propos ne dépassent plus de l'écran, et les boutons de la fenêtre Texte ne passent plus sous son bord. Quand une barre d'outils manque de place, la double flèche « » » qui donne accès aux boutons rangés est enfin visible, dans tous les thèmes. Dans Graver, le panneau du bas n'est plus déplié d'office dans une fenêtre de moins de 850 pixels de haut : l'aperçu garde la place (il s'ouvre toujours à la connexion, pendant une gravure, en cas d'alarme ou d'un clic sur la pastille).
Code : `ui/app/header.py`, `ui/widgets/screen_fit.py`, `ui/app/theme.py`, `ui/app/tabs.py`. Tests : `test_petits_ecrans.py`.

**Boutons coupés sur un petit écran.** Dans la fenêtre de la Boîte, les boutons « Charger », « Enregistrer » et « Supprimer » des préréglages, coupés à 1366 pixels et moins, sont maintenant sur deux rangées. Le bouton 🔗 de la taille du spot (étape Configurer) n'est plus plus étroit que son icône, et la liste des ports du panneau Graveur garde assez de place pour lire le nom du port.
Code : `laser_studio_plugins/tools/box/dialog.py`, `ui/tabs/layers/layer_table.py`, `ui/machine/connection/panel.py`.

Fermer la fenêtre du porte-clés ou du puzzle pendant le calcul de son aperçu pouvait faire planter l'application.

**L'application ne plante plus en se fermant.** Environ une fermeture sur quatre se terminait par une erreur de segmentation, dans le nettoyage de fin de PyQt, une fois la fenêtre déjà fermée (aucun travail perdu, mais un rapport de plantage du système). L'application se termine maintenant juste avant ce nettoyage, après avoir écrit ses préférences, ses sauvegardes et effacé ses fichiers temporaires.

Les réglages du fond caméra (épaisseur, correction X/Y, préréglages par épaisseur) et la caméra choisie sont maintenant bien mémorisés : ils étaient écrits dans un magasin QSettings sans nom d'application, qui ne conserve rien (surtout sous Windows).

**La séparation couleur / verre ne fige plus la fenêtre.** Le chargement de la photo, la tonalité envoyée au canevas, les aperçus et l'export se calculent en arrière-plan : changer l'engraissement ou la taille de la plaque bloquait la fenêtre près d'une seconde, charger une photo plus d'une seconde, exporter deux secondes. Le support repasse à « Personnalisé » dès qu'on bouge la saturation, la clarté ou la diffusion. Une alerte prévient avant l'export quand la plaque ne tient pas sur une feuille A4 (pas de PDF), avec le bouton **Ramener au format A4**. L'outil demande avant d'écraser les fichiers d'un export précédent, et avant de remplacer le G-Code affiché dans « Graver » par la grille de test. Plus de lignes de diagnostic dans la console à chaque calcul.
Code : `controllers/separation.py`, `controllers/separation_image.py`. Tests : `test_separation_controller.py`.

**Stencil Studio : le relief en couches ne s'ouvre plus sur une erreur.** La bordure s'élargit d'elle-même pour porter les trous de repérage au lieu d'afficher « La bordure est trop étroite pour les trous de repérage ». Vaut pour les deux versions du Studio.
Code : `stencil_studio/core/pipeline.py`. Tests : `test_stencil_qt_page.py`.

**Stencil Studio : le relief en couches garde vraiment les couleurs dominantes.** Avec une photo nuancée, « Couleurs dominantes » passait sans le dire en séparation par tons : aspect bois, ni couleurs ni flèches pour changer l'ordre. Le choix est maintenant toujours respecté, les couleurs sont cherchées dans toute la photo (sauf sujet isolé ou fond à part), et l'onglet Rendu montre chaque plaque dans sa couleur (vues Plaque et Assemblé). L'ordre automatique revient avec une nouvelle image ou quand on inverse les zones claires et sombres.
Code : `stencil_studio/core/pipeline.py`, `stencil_studio/core/render.py`, `stencil_studio/ui/qt/page.py`. Tests : `test_stencil_qt_page.py`, `stencil_studio/selftest.py`.

**Stencil Studio : la gravure d'un pochoir en plusieurs couches reste en place quand l'œillet agrandit la plaque.** Quand la languette de l'œillet ajoutait une marge à droite ou en bas, la gravure de la plaque de devant était décalée de toute cette marge, et ne tombait plus sur le motif.
Code : `stencil_studio/core/pipeline.py`. Tests : `test_stencil_layer_engraving.py`.

**Stencil Studio : plaques claires gardées à l'import.** Une plaque de couleur claire (beige, blanc, jaune) était prise pour du blanc qui creuse la gravure et disparaissait du canevas.

**Stencil Studio calcule plus vite.** Les ponts se placent deux à trois fois plus vite (même nombre de ponts, mêmes détails retirés, aucun morceau qui tombe) et une grande photo n'est plus recadrée depuis l'original à chaque réglage : un aperçu passe de 0,6 à 0,3 s environ, et de 0,9 à 0,3 s pour une photo de 6 000 px. Profite aussi à la version actuelle du Studio.
Code : `stencil_studio/core/plate.py`, `stencil_studio/models/session.py`. Tests : `test_stencil_fabrication.py`.

**Stencil Studio (nouvelle version) : les réglages en pourcentage gardent leur valeur.** Changer la marge du sujet, la taille du voisinage ou le zoom dans la colonne les mettait à 0. Un fichier de réglages venu d'ailleurs est aussi ramené dans les bornes de chaque réglage.
Code : `stencil_studio/ui/qt/settings_column.py`, `stencil_studio/spec.py`. Tests : `test_stencil_qt_page.py`.

**Stencil Studio (nouvelle version) : le code QR montre ses réglages dès qu'on le choisit sans image.** Les réglages du pochoir restaient affichés jusqu'au réglage suivant.
Code : `stencil_studio/ui/qt/page.py`. Tests : `test_stencil_qt_page.py`.

**Une file d'attente envoyée au Compagnon ne reste plus bloquée sur un job très court.** Un job fini en moins d'un quart de seconde passait inaperçu : l'onglet de suivi le croyait toujours en cours et ne lançait jamais le job suivant. Le Compagnon annonce maintenant la fin de chaque gravure, même très brève, et Laser Studio vérifie qu'un job n'est pas déjà fini au moment où son lancement est confirmé.

**Survoler un calque ne le choisit plus.** Dans le tableau des calques, passer la souris sur la liste du mode ou sur un champ d'un autre calque pouvait le choisir, sans clic : le calque réglé changeait sous la souris. Seul un clic (ou Tab au clavier) choisit maintenant un calque.

**Noms des tramages traduits, et un seul nom pour le graveur en allemand.** Les tramages descriptifs (« Seuil simple (binaire) », « Niveaux de gris », Bayer « ordonné », Sierra Lite « rapide ») s'affichent maintenant dans la langue de l'interface : réglages de l'image, comparaison des algorithmes, dessous de verre, porte-clés et guirlande. Les noms propres (Floyd-Steinberg, Stucki, Atkinson…) ne changent pas. Les projets, préférences et matières déjà enregistrés se rouvrent avec le même tramage. En allemand, le graveur s'appelle partout « Lasergravierer » (au lieu de « Gravierer », « Graviergerät » ou « Graveur » selon les textes), et un graveur muet est « Reagiert nicht » partout.
Code : `image/dithering.py` (`algorithm_label`), `i18n/texts/image.py`, `i18n/texts/machine.py`. Tests : `test_image_tab.py`.

**Éditeur vectoriel : textes traduits qui restaient en français.** Dans une interface en anglais, en allemand ou en espagnol, la description de la sélection (« 2 objects selected — Area… », texte, forme, élément SVG importé), le nom des formes dans la liste des objets (« Regular polygon », « Star »…) et les guillemets autour d'un texte suivent maintenant la langue ; le bouton « Import SVG / DXF / image (or drag & drop) » affiche bien son « & ». L'étiquette « 0,0 (origine) » du plateau, qui n'apportait rien, est retirée.
Code : `ui/vector_editor/properties_panel.py`, `ui/vector_editor/objects_panel.py`, `ui/vector_editor/scene_layers.py`. Tests : `test_english_labels.py`.

**Bibliothèque : l'auteur des modèles tirés de fichiers DXF est indiqué.** Les fiches du bac de rangement, du chevalet photo, du support bloc-note et stylo, de la lampe télé rétro, du banc coffre et du marque-page citent maintenant Julien (Jgood3d) comme auteur et source des dessins, au lieu de « source à préciser ». Le message proposé par le marque-page (« Bonne lecture ») suit la langue de l'interface.
Code : `laser_studio_plugins/tools/library/catalog.py`, `laser_studio_plugins/tools/library/dialog.py`, `resources/library/*/*/info.json`. Tests : `test_library_metadata.py`, `test_library_parametric.py`.

**Plusieurs plateaux : finitions.** À l'import, « Remplacer » ne vide plus que le plateau affiché, comme l'annonce la question ; les autres plateaux restent. Un puzzle avec sa photo n'est jamais réparti sur plusieurs plateaux : la photo et la découpe restent ensemble. Quand la file d'attente s'arrête, seuls les plateaux déjà gravés en sont retirés : les jobs ajoutés à la main restent, comme avant. Sans onglet de gravure, la question « Changez la matière » entre deux plateaux ne bloque plus la fenêtre : l'arrêt d'urgence d'un autre graveur reste accessible.
Code : `controllers/vector_editor.py`, `laser_studio_plugins/tools/puzzle/build.py`, `controllers/job_queue.py`, `ui/user_dialogs.py`, `ui/tabs/job_follow.py`. Tests : `test_plates.py`, `test_puzzle_image.py`, `test_controllers.py`.

**Un caractère que la police ne connaît pas n'est plus gravé en rectangle vide.** Sur un ordinateur sans police d'émojis, un « 🎄 » dans le texte d'un dessous de verre, d'une boule de Noël, d'une guirlande ou d'un porte-clés devenait un petit rectangle, sans avertissement. Il est maintenant laissé de côté, et les outils qui signalent les caractères absents le signalent aussi dans ce cas.
Code : `vector/text_outline.py`, `laser_studio_plugins/tools/garland/generator.py`. Tests : `test_text_height_rule.py`.

## [3.0.7] — 2026-12-23

### Ajouté
**Alignement caméra : graver le tag ou son contour.** Dans l'assistant d'alignement, une liste permet de choisir ce que le laser grave pour les AprilTags : « le tag » (ses cases noires, comme avant) ou « le contour du tag » (cases blanches et anneau d'une case autour, le tag restant en matière et se lisant en négatif), pensé pour le bois et les matières qui noircissent. Les coins détectés sont les mêmes dans les deux cas. Code : `camera/workspace_alignment.py` (`apriltag_engrave_polygons(…, negative)`), `controllers/camera.py`, `ui/dialogs/camera/align_wizard.py`.

**Bibliothèque : arbre de vie à prénoms** (catégorie Maison). Arbre de vie ajouré de 190 mm (disque, deux oiseaux, feuilles et racines) où l'on grave de 1 à 10 prénoms dans des cartouches, ellipse ou cœur. Deux modes, au choix dans la fiche : cartouches intégrés à l'arbre (le cartouche devient de la matière, l'ajour qu'il recouvre est redessiné autour de lui ; emplacements fixes remplis dans l'ordre) ou cartouches à coller, découpés à part sous l'arbre, sans emplacement précis. Chaque prénom (contenu, police, taille) se règle dans la fiche. Les emplacements et les ajours modifiés sont calculés une fois pour toutes : aucun calcul géométrique à l'exécution.
Code : `laser_studio_plugins/tools/library/arbre_de_vie.py` et `arbre_de_vie_data.py` (inscrit dans `builders.py`), `resources/library/maison/arbre-de-vie-prenoms/`. Tests : `test_library_tree_of_life.py`, `test_library_builders.py`.

**Bibliothèque : horloge personnalisable en 200, 220 ou 250 mm, et décor intérieur.** Le diamètre du cadran se choisit dans la fiche, 250 mm (comme avant), 220 mm (image de 140 mm, chiffres à 70 %) ou 200 mm. Le 200 mm n'est pas le 250 mm réduit de 20 % : la zone de l'image y garde 130 mm (120 mm à l'échelle) et ce sont les chiffres qui rapetissent le plus (55 % de leur taille) ; décor extérieur, traits, accroche et pieds gardent leurs distances au bord. Un nouveau choix « Décor intérieur » (aucun, filet simple, double filet) grave un cercle entre l'image et les repères, en plus du décor extérieur. Pour lui faire de la place, les chiffres du 250 mm sont repoussés de 3 mm vers l'extérieur (même taille, mêmes formes).
Code : `catalog.py` et `dialog.py` (`choices` : liste de valeurs d'une dimension), `laser_studio_plugins/tools/library/horloge.py` (`_LAYOUTS`, `_numerals_for`, `_rings`), `resources/library/maison/horloge-personnalisable/` (fiche, readme, SVG). Tests : `test_library_clock.py`, `test_library_image.py`.

**Le G-Code se calcule tout seul à l'ouverture de « Graver ».** Quand le G-Code manque ou ne correspond plus au dessin, il est calculé dès que la page « Graver » s'affiche, puis un court instant après chaque changement ; **Annuler** l'arrête aussitôt et garde le G-Code d'avant. Un dessin trop long à calculer (une grande photo) attend un clic sur **Calculer l'aperçu**, avec sa durée estimée. Rien ne se calcule tout seul pendant une gravure, un G-Code importé ou retouché n'est jamais remplacé, et le calcul n'ouvre aucune fenêtre : ses questions s'affichent dans le bloc de lancement. Un dessin vide affiche « Rien à graver ».
Code : `controllers/auto_compute.py`, `controllers/job.py`, `gcode/compute_time.py`, `laser_common/cancel.py`. Tests : `test_auto_compute.py`.

**Fond caméra : actualisation d'un clic et réglages d'épaisseur et de décalage.** Dans l'éditeur vectoriel, « Fond caméra » affiche simplement l'image et « Actualiser l'image caméra » la rafraîchit, sans poser de question : bouton à côté du zoom et touche **F4** (il n'était que dans le menu Affichage). Un nouveau « Réglages du fond caméra… » (menu Affichage) donne l'**épaisseur de l'objet** et une **correction du décalage X / Y** (mm ; X positif vers la droite, Y positif vers le haut) pour affiner le fond ; elles sont mémorisées, reprises par l'actualisation et par le bouton « Actualiser » des réglages de la caméra, puis le fond est actualisé pour voir l'effet. 0 / 0 ne change rien. Code : `camera/workspace_alignment.py` (`warp_to_bed(offset_mm=…)`), `controllers/camera.py`, `controllers/window.py`, `ui/vector_editor/tab.py`.

**Préparer : bouton Cadrer, Convertir en tracé, contour agrandi au clavier.** À côté du zoom − et +, **Cadrer** (touche 4 ; en AZERTY, la
touche « ' 4 » de la rangée du haut, avec ou sans Maj) montre toutes les pièces de la scène, ou tout le plateau sur un canevas vide. **Convertir en tracé**, dans la barre
d'édition quand un texte est choisi, en fait un tracé aux nœuds modifiables, à la même place, trous des lettres gardés.
**Ctrl + )** et **Ctrl + (** agrandissent ou rétrécissent de 1 mm le contour de l'objet choisi, comme la base d'un
porte-clés : le premier appui le crée, les suivants modifient le même contour, toujours recalculé depuis l'objet.
Code : `vector/path_ops.py`, `controllers/path_actions.py`, `ui/vector_editor/navigation.py`. Tests :
`test_canvas_outils.py`.

**Couleurs de chaque matériau, profils fournis compris.** Le bouton **Couleurs…**, à côté de la liste des profils dans *Configurer*, change la couleur de la matière et celle de la gravure dans l'aperçu de *Graver* pour le matériau choisi (un acrylique blanc ou rouge au lieu du noir, par exemple). L'aperçu suit aussitôt, les couleurs sont enregistrées dans le profil et partent avec l'export ; **Rétablir** remet les couleurs d'origine. Elles ne changent ni le G-Code ni le préréglage d'image d'un matériau fourni.
Code : `controllers/materials.py`, `ui/user_dialogs.py`, `ui/tabs/layers/`. Tests : `test_controllers.py`.

**Nouveau site de documentation.** https://jgood3d.github.io/laser-studio-pro/ réunit en un seul endroit l'installation sur chaque système, le guide de démarrage chapitre par chapitre, l'aide détaillée (celle de la touche F1), les outils et générateurs, le Compagnon et les notes de chaque version. Le site a une recherche, un thème clair ou sombre qui suit celui de votre système, et se lit aussi sur téléphone. L'ancienne page de présentation, avec sa galerie et ses réalisations, reste accessible depuis l'accueil.
Code : `documentation/`, `zensical.toml`, `tools/build_docs.py`, `.github/workflows/docs.yml`. Tests : `test_build_docs.py`.

**Gravure remplie « objet par objet ».** Nouveau réglage de calque (case « Graver objet par objet », calques de gravure) : au lieu de balayer tout le calque ligne par ligne, chaque objet, ou paquet d'objets qui se chevauchent, est gravé l'un après l'autre, en passant à chaque fois au plus proche. La tête ne traverse plus le plateau entre des objets éloignés (AprilTags aux quatre coins, petites pièces dispersées) : sur quatre carrés de 40 mm aux coins d'un plateau de 400 mm, le trajet total passe d'environ 144 m à 33 m, pour le même gravé. Désactivé par défaut, enregistré avec le calque et les profils. Code : `gcode/vector.py`, `vector/order.py` (`object_batches`), `models/layers.py`, `ui/tabs/layers/layer_table.py`.

**Une photo choisie directement dans le générateur de puzzle.** « Choisir une image… » (section Taille du puzzle) prend une photo sur le disque : elle s'affiche sous la découpe dans l'aperçu, le puzzle se cale dessus, et « Importer » pose l'image et la découpe ensemble sur le canevas, calées l'une sur l'autre, en une seule étape d'annulation. Elle prime sur l'image du canevas pour ce puzzle et se retire d'un clic ; elle est retenue pour la prochaine ouverture (fichier disparu : la fenêtre s'ouvre sans image, sans erreur). Une grosse photo est lue sans figer la fenêtre.
Code : `laser_studio_plugins/tools/puzzle/`, `plugin_api.py` (`image_file_preview`, `image_file_filter`, `ToolContext.image_object`), `controllers/vector_import.py` (`image_file_object`). Tests : `test_puzzle_image.py`.

**« Découper autour… » : un contour de découpe autour d'un objet ou d'une image.** Clic droit sur la sélection (ou groupe « Tracés et textes » de la barre d'édition, ou menu « Plus ») : on tape la marge en mm, et un contour fermé est créé sur le calque de découpe, l'objet restant sur son calque. Un objet vectoriel (forme, tracé fermé, texte) est entouré de sa forme, trous bouchés ; une image au choix de sa silhouette (la pièce si l'image est découpée, sinon le sujet repéré sur le fond) ou d'un rectangle aux coins francs, qui suit la rotation et les miroirs. Sans sujet repérable, le rectangle est utilisé. Une seule étape d'annulation. Code : `controllers/path_actions.py`, `vector/image_outline.py`, `vector/path_ops.py`.

### Modifié
**Un G-Code périmé ou en cours de calcul ne part plus du tout.** Avant, l'envoi d'un G-Code périmé demandait seulement une confirmation ; il est maintenant refusé par tous les chemins (bouton, F8, menu, file d'attente, « Répéter », Compagnon), comme tout envoi pendant un calcul. « Répéter » refuse aussi un G-Code remplacé depuis par un calcul plus récent. Le bouton du bloc de lancement reste inactif un court instant à chaque changement de rôle (sauf « Pause »), et la fenêtre ne se fige plus au début d'un gros calcul.
Code : `controllers/engraver.py`, `ui/tabs/preview_2d/launch_box.py`, `main.py`. Tests : `test_auto_compute.py`, `test_launch.py`.

**« Réinitialiser » marche aussi pour la boîte et la boule de Noël ; l'aperçu du dessous de verre et de la guirlande suit le thème.** Dans la fenêtre des générateurs, « Réinitialiser » remet les réglages d'une boîte neuve (dimensions, couvercle, gravure, cloisons, pieds ; les décors, les calques et la matière de l'aperçu 3D restent) et ceux d'une boule neuve (dimensions, accroche, motifs, remplissage ; les prénoms, la police, les calques et la feuille restent). Une boîte ou une boule impossible est dite en rouge en bas de la fenêtre, comme pour les autres outils, et « Importer » reste grisé jusqu'à la correction. Le fond de l'aperçu du dessous de verre et de la guirlande prend la couleur du thème, comme celui de la boule et du porte-clés, au lieu d'un gris foncé fixe. Dans l'aperçu du porte-clés, la molette zoome sur le point sous la souris, comme dans celui du puzzle.
Code : `ui/widgets/preview_pane.py` (`ZoomablePreview`, `PreviewPane`, prêtés par `plugin_ui`), `ui/dialogs/generators/dialog.py` (ancien chemin des boutons OK cachés retiré), pages de la boîte, de la boule, de la bibliothèque, du puzzle, du porte-clés, du dessous de verre et de la guirlande. Tests : `test_preview_pane.py`, `test_ornament_dialog.py`, `test_box_dialog_smoke.py`, `test_generators_window.py`, `test_tool_plugins.py`, `test_library.py`, `test_library_parametric.py`, `test_puzzle_preview.py`, `test_keychain_sections.py`.

**Fenêtre des générateurs refaite : outils décrits, mêmes boutons pour tous, aide de chaque outil.** La liste de gauche range les outils en deux groupes, « Modèles » (la bibliothèque) et « Créer » (les générateurs), chacun avec un nom court et une ligne qui le décrit ; quand la fenêtre est étroite (moins de 1400 pixels, sur un écran de portable), elle ne garde que les icônes, avec le nom et la description en infobulle, et laisse la place aux réglages. En haut, l'outil affiché, sa description, un bouton « ? » (ou F1) qui ouvre sa page d'aide, et le plein écran en simple icône (F11 reste). En bas, pour tous les outils : « Réinitialiser » à gauche, l'état de l'aperçu ou l'erreur en rouge au milieu (« Importer » reste grisé jusqu'à la correction), « Annuler » et « Importer » à droite. Ctrl+Page suivante et Ctrl+Page précédente passent d'un outil à l'autre. Chaque outil a désormais sa page dans l'aide (F1) et sur le site de la documentation.
Code : `ui/dialogs/generators/dialog.py`, `ui/dialogs/generators/page_state.py` (`PageState`, prêté par `plugin_ui`), `plugin_api.py` (`short_title`, `description`, `help_page` de `ToolPlugin`), `ui/vector_editor/forms.py`, pages du puzzle, du porte-clés, du dessous de verre et de la guirlande, `resources/doc/fr/outil-*.md`, `zensical.toml`. Tests : `test_generators_window.py`, `test_tool_plugins.py`, `test_puzzle_preview.py`, `test_puzzle_interface.py`, `test_keychain_sections.py`, `test_keychain_dialog.py`.

**Un accueil plus simple sur le canevas vide : commencer ou reprendre.** Trois choix au lieu de onze : *Importer un fichier* (SVG, DXF ou image), *Dessiner* (l'accueil s'efface pour dessiner texte et formes) et *Partir d'un modèle*, un menu qui réunit la bibliothèque de modèles et les générateurs. Dessous, les quatre derniers projets avec leur date (« hier », « il y a 4 jours ») et *Ouvrir un autre projet…*. *Vectoriser une image* reste en haut de l'éditeur et à l'import d'une image. La question posée à l'import quand l'éditeur contient déjà des objets ne change pas.
Code : `ui/vector_editor/empty_hint.py`, `ui/widgets/start_hint.py`. Tests : `test_vector_editor_tab.py`.

**La barre d'édition de Préparer suit l'objet choisi.** Elle passe en haut du canevas, avec des noms écrits, et ne montre que ce qui sert : sans sélection, Générateurs, Annuler, Refaire et Disposer ; une forme ou un texte, Modifier, Pivoter, Dupliquer, Tracés et textes, Supprimer ; deux objets, Combiner (union, différence, intersection, exclusion, diviser, avec l'aperçu au survol) ; une image, ses propres actions, qui remplacent la barre flottante de l'image. Le menu « Plus » réunit toutes les autres actions de la sélection. Les gros boutons Importer et Vectoriser ne restent que sur un canevas vide. À droite, toujours visibles : les boutons de zoom − et +, l'interrupteur « Vue laser » et un menu « Affichage » qui réunit le fond caméra et l'accroche. « Tout supprimer » passe au clic droit dans le vide, avec les zooms, et reste dans la recherche (F3). La colonne d'icônes à droite du canevas disparaît : la liste des objets gagne sa place.
Code : `ui/vector_editor/tab.py`, `ui/vector_editor/context_menu.py`, `ui/vector_editor/command_catalog.py`, `ui/vector_editor/builder.py`, `ui/app/search_entries.py`, `ui/app/theme.py`. Tests : `test_vector_editor_tab.py`, `test_vector_editor_controller.py`, `test_vector_zoom.py`, `test_image_objects.py`, `test_widget_widths.py`.

**Barre d'outils réduite, sur la rangée de l'en-tête.** Par défaut, elle ne garde que *Ouvrir un projet*, *Estimer* (avec son icône de chronomètre) et le plein écran, et rejoint l'en-tête : le dessin gagne une rangée. Le bouton *Générer le G-Code* disparaît : « Graver » calcule tout seul, et le calcul reste dans le menu *Job* (F5) et la recherche. *Quitter*, *Paramètres*, les outils et la file d'attente restent dans les menus (*Estimer* et *File d'attente* entrent dans le menu *Job*) et dans la recherche (F3). La barre reste personnalisable ; au-delà de cinq icônes, les suivantes passent dans un menu « … ». Une barre déjà personnalisée garde ses icônes ; l'ancienne barre par défaut, jamais modifiée, laisse place à la nouvelle.
Code : `ui/app/menu/toolbar_config.py`, `ui/app/menu/toolbar.py`, `ui/app/menu/job_menu.py`, `ui/app/main_window.py`, `ui/app/theme.py`, `ui/app/menu/actions.py`. Tests : `test_toolbar_defaults.py`, `test_settings_windows.py`, `test_main_window.py`.

**Clic droit plus court sur le canevas.** Sur une sélection, huit lignes seulement (Couper, Copier, Coller, Dupliquer, Calque, Ordre, une ligne propre à l'objet, Supprimer). « Grouper » s'écrit en un mot, une image propose « Recadrer l'image » et plus « Texte de médaille ». Les autres actions restent dans la recherche F3.
Code : `ui/vector_editor/context_menu.py`, `vector/text_follow.py`. Tests : `test_canvas_groups_and_menu.py`, `test_canvas_tools.py`.

**« Configurer » : l'essentiel dans la liste, le reste dans un volet qui suit le calque choisi.** La liste des calques n'a plus que sept colonnes (couleur, nom, mode, puissance, vitesse, passes, actif) au lieu de dix-huit : *Actif* n'est plus caché hors de l'écran. Le volet de droite montre les autres réglages du calque choisi, avec des libellés en mots, et seulement ceux qui servent dans son mode : ponts, saignée et arcs pour la découpe, écart et sens des lignes et surbalayage pour la gravure remplie, traits et vides pour la perforation. Aucun réglage n'est perdu, et changer le mode change les réglages montrés. Un calque ajouté est choisi tout de suite, et le calque choisi le reste quand on le monte ou le descend.
Code : `ui/tabs/layers/layer_table.py`. Tests : `test_layers_model.py`.

**Une icône par usage.** Dix commandes qui partageaient une icône avec une autre en ont maintenant une à elles : *Partir d'un modèle*, *Dessiner*, la médaille, la guirlande, le dessous de verre, la boule de Noël, le groupe des générateurs, *Comparer les tramages*, *Vectoriser une image* (bouton et menu) et le groupe *Arranger*. Les nouvelles icônes viennent de Breeze, avec leur version cyan pour le thème Cortex.
Code : `resources/icons/`, `ui/vector_editor/tab.py`, `ui/vector_editor/empty_hint.py`, `ui/app/menu/actions.py`, plugins `coaster`, `garland`, `ornament`. Tests : `test_bundled_icons.py`.

**Un seul matériau, choisi dans Préparer ou Configurer.** La liste « Matériau » de Préparer, à côté de « Affichage », est la même que « Profil matériau » de Configurer : changer l'une change l'autre et applique les réglages aux calques. Le matériau est enregistré dans le projet. Le canevas de Préparer reste neutre ; l'aperçu de « Graver » montre la gravure aux couleurs du matériau (sa liste « Matière » devient une indication). Un nouveau profil a deux couleurs à choisir, la matière et la gravure, gardées à l'export et à l'import. Dans le panneau d'une image, « Matière » devient « Préréglage d'image » ; les images jamais retouchées reçoivent le préréglage proposé par le matériau, comme celles importées ensuite.
Code : `controllers/materials.py`, `controllers/image_object_actions.py`, `controllers/vector_import.py`, `ui/user_dialogs.py`, `ui/vector_editor/tab.py`, `ui/tabs/preview_2d/tab.py`, `ui/app/window_state.py`, `ui/app/main_window.py`, `i18n/texts/`. Tests : `test_controllers.py`, `test_image_objects.py`, `test_image_materials.py`, `test_main_window.py`.

**Retouches visuelles.** Les chiffres des champs numériques ne collent plus au bord gauche, et les libellés des formulaires se centrent sur leur champ. Relief, Séparation et Vectorisation ont le même gros bouton « Charger une image (ou glisser-déposer) », et leur barre pivoter / supprimer n'apparaît qu'avec une image. Les pictogrammes « ↻ », « ↶ », « ↷ », « 🔁 » et « 🧩 » quittent les textes : l'icône suffit. La légende de l'aperçu de Graver passe dans le cadre Affichage de la colonne de droite, où elle n'est plus coupée et ne cache plus le dessin. L'interrupteur « Vue laser » ne touche plus le bouton voisin (menu Affichage) dans Préparer.
Code : `ui/app/theme.py`, `ui/utils.py`, `ui/tabs/relief/tab.py`, `ui/tabs/separation/tab.py`, `ui/tabs/png2svg/widget.py`, `ui/app/main_window.py`, `ui/tabs/preview_2d/tab.py`, `i18n/texts/`. Tests : `test_job_tabs.py`, `test_form_alignment.py`, `test_main_window.py`.

**Porte-clés : aperçu avec légende en couleurs, zoom et dimensions.** La longue phrase « rouge = découpe… » laisse la
place à des pastilles de couleur, selon le mode (découpe, gravure ou contour, lettres découpées, image gravée). Les
loupes, la molette ou Ctrl++ / Ctrl+- zooment, l'aperçu se déplace à la souris, et « Cadrer » (ou un double-clic)
revient à la pièce entière. Sous l'aperçu : « Aperçu à jour » ou « Calcul de l'aperçu… », et les dimensions. Une
image absente ou illisible donne un message court avec le seul nom du fichier (« Image introuvable : logo.png ») ;
le détail technique va au journal.
Code : `tools/keychain/dialog.py`, `tools/keychain/image.py`. Tests : `test_keychain_sections.py`,
`test_keychain_image.py`.

**Porte-clés : la fenêtre ne fige plus pendant le calcul de l'aperçu.** L'aperçu se calcule à part, après une courte
pause dans la frappe : seul le dernier réglage est calculé, et « Calcul de l'aperçu… » s'affiche s'il dure. La fenêtre
s'ouvre sans attendre le calcul du dernier modèle, et « Importer » reprend la pièce de l'aperçu au lieu de la
recalculer.
Code : `tools/keychain/dialog.py`, `ui/widgets/background_preview.py` (`BackgroundPreview` de `plugin_ui`).
Tests : `test_background_preview.py`, `test_keychain_dialog.py`.

**Porte-clés image : régler l'anneau, la bordure ou le décalage ne relit plus l'image.** L'image et la silhouette de
l'objet, détourage IA compris, sont gardées pour les quatre dernières images : seul un changement du fichier, de la
détection ou du seuil les refait. Avec le détourage IA, chaque cran ne relance plus l'IA.
Code : `tools/keychain/image.py`. Tests : `test_keychain_image.py`.

**Porte-clés : le champ en cause est encadré en rouge, et l'aperçu ne disparaît plus sur une erreur.** Une valeur qui
empêche de fabriquer la pièce (trou plus grand que l'anneau, image illisible, hauteur hors limites…) est encadrée en
rouge, dans tous les thèmes, et sa section se déplie si elle était repliée. L'aperçu garde la dernière pièce valide,
estompée, sous le message ; l'encadré disparaît dès que la valeur redevient bonne.
Code : `tools/keychain/dialog.py` (`ERROR_FIELDS`), `ui/app/theme.py` (propriété `error`).
Tests : `test_keychain_sections.py`.

**Porte-clés : libellés courts, boutons côte à côte, « Poser la planche » visible.** Dans chaque section, les libellés
vont à l'essentiel (« Bordure », « Hauteur », « Position »…). Le mode (gravé, 2 couches, lettres à coller) et la
position de l'anneau se choisissent sur des boutons côte à côte, le gras et l'italique avec « G » et « I ». Aucun texte
ne parle plus d'un bouton « OK » absent de la fenêtre : quand des modèles attendent sur la planche du dessous de verre,
« Importer » devient « Poser la planche ».
Code : `tools/keychain/dialog.py`, `tools/keychain/widgets.py`, `tools/coaster/dialog.py`,
`ui/dialogs/generators/dialog.py`. Tests : `test_keychain_sections.py`.

**Porte-clés : une liste des porte-clés à fabriquer, avec l'aperçu de toute la planche.** Le champ « un prénom par
ligne », le nombre d'exemplaires « × » et le bouton « Ajouter ce modèle à la planche » laissent place à un seul
tableau : une ligne par prénom (ou par image), avec son nombre d'exemplaires. « Ajouter », « Retirer », « Coller une
liste » et « Importer un CSV… » le remplissent ; les réglages (police, hauteur, bordure, mode, anneau…) valent pour
toutes les lignes. Avec plusieurs porte-clés, l'aperçu montre enfin la planche entière, exemplaires compris, rangée
comme elle sera posée, et le bouton dit ce qu'il fait (« Poser 10 porte-clés »). Les prénoms et l'image déjà
enregistrés sont repris dans la liste à la mise à jour.
Code : `tools/keychain/rows.py`, `tools/keychain/dialog.py`, `tools/keychain/build.py`, `tools/keychain/sheet.py`,
`plugin_ui.py`. Tests : `test_keychain_list.py`, `test_keychain_dialog.py`, `test_keychain_sections.py`,
`test_generators_controller.py`.

**Porte-clés : l'aperçu se calcule en quelques centièmes de seconde.** La plaque (bordure, ponts, anneau) est
maintenant calculée sur une image, comme pour le porte-clés image : 16 à 50 ms au lieu de 0,2 à 6 s selon le prénom, et
de 4 à 20 s avec la police manuscrite. Le contour suit les lettres à quelques centièmes de millimètre près ; le
prénom gravé reste le tracé exact de la police. Le porte-clés image calcule sa bordure de la même façon (160 ms de
moins à chaque réglage), et la pose d'une planche est un peu plus rapide.
Code : `tools/keychain/generator.py`, `image.py`, `sheet.py`. Tests : `test_keychain_plaque.py`.

**Porte-clés : réglages rangés en sections repliables.** Texte (ou Image et Gravure), Plaque, Anneau, Planche et
Calques : un clic sur le titre replie ou déplie la section, et la fenêtre s'en souvient. Les réglages qu'on ajuste à
l'œil (hauteur, espacement, bordure, luminosité, contraste, seuil, lissage) ont un curseur à côté de leur champ, les
deux diamètres de l'anneau tiennent sur une ligne, et les champs de la planche ont enfin un libellé. La fenêtre des
générateurs tient sur un écran de 1366 × 768.
Code : `tools/keychain/dialog.py`, `tools/keychain/widgets.py`, `ui/widgets/plate_3d_view.py`.
Tests : `test_keychain_sections.py`.

**L'aperçu du puzzle montre enfin le vrai puzzle.** Il dessinait toujours un carré de 2 × 2 pièces et un ergot seul, quels que soient les réglages. Il montre maintenant le puzzle entier aux réglages choisis (taille, pièces en largeur et en hauteur, style, forme des ergots), contour en rouge et coupes entre pièces en bleu, avec le nombre de pièces et leur taille en dessous. On peut zoomer (boutons, molette, Ctrl++ / Ctrl+-), déplacer la vue et cadrer d'un double-clic. Le calcul se fait en arrière-plan : la fenêtre reste fluide même à 2 500 pièces. Un réglage impossible (pièces trop petites) est signalé tout de suite dans la fenêtre, champ encadré en rouge et « Importer » grisé, au lieu d'un message après la fermeture. « Importer » pose exactement le puzzle de l'aperçu.
Code : `laser_studio_plugins/tools/puzzle/` (dialog.py, build.py, `__init__.py`, texts.py). Tests : `test_puzzle_preview.py`.

**La fenêtre du puzzle est plus simple à régler.** Les réglages sont rangés en sections repliables : taille, pièces, forme des pièces, découpe et position. On peut choisir un nombre de pièces (24, 48, 100, 300 ou un autre) : la grille la plus proche de pièces carrées est calculée et affichée. La forme des ergots (le mot remplace « tenon ») se règle au curseur, en % de la pièce, et un seul curseur « Irrégularité » remplace « Position aléatoire » et « Variation de taille ». Le « Tirage » du puzzle est affiché, « Autre tirage » en propose un autre avec les mêmes réglages. La largeur du trait du laser se règle enfin (« Découpe et position »). « Caler sur l'image » reprend la taille et la place de l'image du canevas à tout moment. Avec une image, l'aperçu peut la montrer sous la découpe et numéroter les pièces. Les nombres des messages d'erreur prennent la virgule, et la fenêtre suit les couleurs du thème clair. Les réglages déjà enregistrés sont repris.
Code : `laser_studio_plugins/tools/puzzle/` (dialog.py, geometry.py, build.py, `__init__.py`, texts.py), `plugin_api.py` (`ToolContext.image_picture`), `controllers/image_object_actions.py` (`picture`), `i18n/errors.py`, `ui/widgets/form_controls.py`. Tests : `test_puzzle_interface.py`, `test_puzzle_preview.py`.

**Le puzzle ne change plus d'un import à l'autre, et il s'importe plus vite.** Avec les mêmes réglages, « Importer » redonne exactement le même puzzle : le tirage (sens, place et taille des ergots) est gardé avec les réglages de la fenêtre au lieu d'être refait à chaque fois. On peut ainsi refaire une pièce cassée ou découper deux fois le même puzzle. Le calcul et la pose des arêtes sont aussi plus rapides (environ un tiers de temps en moins sur un puzzle de 2 500 pièces), avec un tracé identique.
Code : `laser_studio_plugins/tools/puzzle/` (geometry.py, build.py, dialog.py), `vector/importers.py`, `plugin_api.py`. Tests : `test_puzzle_engine.py`.

**Pause / Reprendre de l'en-tête, pour toutes les gravures.** Un bouton **Pause** apparaît à gauche de l'arrêt d'urgence pendant une gravure, sur toutes les pages. Comme l'arrêt d'urgence, il vaut pour toutes les gravures en cours, onglets de suivi compris (USB, ou Compagnon par son API) : un clic les met toutes en pause et il devient **Reprendre**, un second clic les reprend toutes ; s'il en reste une qui tourne, il propose d'abord la pause. Il ne peut rien faire d'autre (ni cadrer, ni lancer, ni reprendre un job interrompu), même cliqué juste au moment où l'étape change. « Graver » sert à préparer et lancer ; chaque gravure lancée part dans son propre onglet, et la graveuse occupée ne peut plus être reconnectée au panneau tant que son onglet est ouvert.
Code : `controllers/pause_all.py`, `models/launch_step.py`, `controllers/launch.py`, `controllers/job_follow.py`, `controllers/engraver.py`, `ui/app/header.py`, `ui/app/main_window.py`. Tests : `test_launch.py`, `test_job_follow.py`, `test_engraver_controller.py`, `test_ux_safety.py`.

**Reprise d'une gravure USB dans un onglet de gravure.** La reprise (F8, ou « Reprendre le job » après « Reprendre depuis Graver ») part dans un nouvel onglet de gravure, comme un envoi : l'aperçu garde le job entier avec les lignes déjà gravées, et l'historique des gravures note « reprise ligne N ». Les vérifications restent celles d'avant (alarme, origine, position à l'arrêt, confirmation, compte à rebours) et une reprise ne se lance qu'une fois.
Code : `controllers/engraver.py`, `controllers/job_follow.py`, `controllers/job_history.py`, `ui/dialogs/job_history/dialog.py`. Tests : `test_engraver_controller.py` (graveur simulé : interruption, reprise, fin), `test_job_history.py`, `test_job_follow.py`.
**Une file d'attente, un seul onglet de gravure.** « Lancer la file » envoie toute la file dans un seul onglet de gravure, sur la graveuse USB ou du Compagnon : il montre le job en cours et sa place (« Job 2/5 »), son état, et s'arrête au premier échec. La graveuse reste occupée, grisée, jusqu'à la fin de la file.
Code : `controllers/job_queue.py`, `controllers/job_follow.py`, `controllers/engraver.py`, `ui/tabs/job_follow.py`, `ui/app/follow_tabs.py`, `ui/tabs/job_queue/builder.py`. Tests : `test_controllers.py`, `test_job_follow.py` (Compagnon et USB simulés), `test_engraver_controller.py`.

**En-tête : plusieurs gravures regroupées, arrêt d'urgence toujours entier.** Dès qu'il y a plus d'un onglet de gravure, ils sont regroupés derrière un seul bouton « Gravures (N) ▾ » dont le menu liste chaque gravure avec son avancement et ouvre son onglet. Le bouton ARRÊT D'URGENCE garde sa taille, quelle que soit la largeur de la fenêtre.
Code : `ui/app/header.py`, `ui/app/tabs.py`. Tests : `test_job_follow.py`, `test_main_window.py` (1, 2 et 3 gravures à 1366 px).

**Barre d'état : les gravures en cours.** Pendant une gravure lancée dans son onglet, la barre d'état affiche « 1 gravure en cours » (ou « N gravures en cours ») au lieu de « Graveur déconnecté » ; si le panneau est connecté à une autre graveuse, elle garde son état et ajoute les gravures en cours.
Code : `ui/statusbar/status_bar.py`, `ui/app/main_window.py`. Tests : `test_status_bar.py`, `test_engraver_controller.py`.

**Vectorisation d'image : la simplification démarre à 0.** Le tracé suit ainsi l'image au plus près dès l'ouverture, sans
lisser les détails ; le réglage reste modifiable de 0 à 10. Les autres outils qui vectorisent une image (sous-bocks,
porte-clés) gardent leurs réglages. Code : `ui/tabs/png2svg/widget.py`.

**L'interface vouvoie partout.** Les messages, infobulles et aides qui tutoyaient encore l'utilisateur passent au vouvoiement, sans changer de sens : « Vérifie que… » devient « Vérifiez que… », « Veux-tu la récupérer ? » devient « Voulez-vous la récupérer ? ». L'allemand et l'espagnol suivent la même forme polie (Sie, usted). Le contrôle des traductions refuse maintenant tout nouveau texte qui tutoie.
Code : `i18n/texts/`, `texts.py` des outils boîte, boule de Noël et puzzle, `tools/check_translations.py`. Tests : `test_translations.py`.

### Corrigé
**L'aperçu 2D d'une photo tramée garde ses nuances.** Sur une grande pièce, chaque point de tramage noircissait un pixel trop large de l'aperçu : la photo paraissait presque entièrement brûlée. L'aperçu suit maintenant la finesse des lignes gravées.
Code : `gcode/preview.py` (`_power_grid`). Tests : `test_preview_model.py`.

**Boule de Noël : le message des lots parle du bouton « Importer ».** Il disait « au clic sur OK », un bouton absent de
la fenêtre des générateurs.
Code : `tools/ornament/texts.py`. Tests : `test_keychain_sections.py` (aucun texte d'outil ne parle d'« OK »).

**Décaler le contour d'un texte donne un contour lisse.** Les courbes étaient aplaties à 1 mm près et chaque lettre
décalée à part : on obtenait de gros polygones sans rapport avec les lettres. Le contour suit maintenant les lettres à
quelques centièmes de millimètre près, calculé en une fraction de seconde même sur un tracé importé très détaillé, coins arrondis sur toutes les formes (un rectangle aussi), et les lettres qui se rejoignent ne font plus qu'un contour (sur un texte, une seule base
qui les entoure toutes). Choisir un autre objet pendant l'édition des nœuds fait aussi sortir de l'édition, en gardant
les modifications. Code : `vector/path_ops.py`, `ui/vector_editor/canvas.py`. Tests : `test_canvas_outils.py`.

**« Configurer » : la ligne ne change plus au survol, volet et boutons mieux placés.** Une ligne de la liste des calques n'est choisie que par un clic ou au clavier (Tab), plus quand Qt rend le focus tout seul (fenêtre réactivée, menu fermé). Les boutons pour ajouter, supprimer, monter et descendre un calque sont collés à droite de la liste, et les réglages du volet restent alignés en haut quel que soit le mode.
Code : `ui/tabs/layers/layer_table.py`, `ui/tabs/layers/tab.py`. Tests : `test_layers_model.py`, `test_layers_tab.py`.

**Windows : la console n'affiche plus les avertissements de polices au démarrage.** Qt écrivait une ligne
« DirectWrite: CreateFontFaceFromHDC() failed » par vieille police bitmap du système (Fixedsys, Terminal, MS Sans
Serif…) dès que le programme listait les polices. Ces messages étaient sans conséquence et sont écartés ; les autres
erreurs de polices restent affichées. Code : `ui/app/qt_messages.py`.

**Un matériau fourni qui porte des couleurs garde son préréglage d'image.** Un profil fourni enregistré avec des couleurs (importé, ou recréé sous le même nom) ne proposait plus son préréglage d'image : sur *Acrylique 3mm*, une photo importée n'avait alors pas le négatif, et la gravure sortait en négatif (ce que l'aperçu de *Graver* montrait). Il garde désormais le préréglage de sa matière (fond noir et négatif pour l'acrylique noir).
Code : `controllers/materials.py`. Tests : `test_controllers.py`.

**L'onglet d'une gravure en cours montre les couleurs du matériau.** Son aperçu restait sur le fond clair par défaut, même avec l'acrylique noir ; il prend maintenant les couleurs du matériau choisi au lancement, comme « Graver ».
Code : `ui/app/follow_tabs.py`, `ui/app/main_window.py`. Tests : `test_job_follow.py`.

**Le bouton d'arrêt d'urgence de l'en-tête reste entier, quel que soit le thème.** Le thème impose aux boutons une
largeur minimale de 44 px et leur donne leurs marges après coup : à 1366 px, l'en-tête pouvait garder la largeur
d'avant le thème et rogner le bouton de plus de 20 px alors qu'il y avait la place. Le bouton recale maintenant sa
largeur minimale à chaque changement de style ou de police. Code : `ui/app/header.py`. Tests : `test_job_follow.py` (le
titre du dernier onglet de gravure est vérifié par son infobulle, car il est raccourci au milieu quand la police est
large) ; `test_main_window.py` (en-tête à 1366 px) n'échouait que lorsqu'un test précédent avait appliqué le thème.

**L'export SVG garde les groupes.** Fichier › Exporter le dessin vectoriel en SVG écrit désormais le dessin tel qu'il est : chaque groupe reste un groupe, avec son nom, dans l'ordre du dessin, et chaque tracé garde la couleur de son calque. Réimporté dans Laser Studio Pro, le fichier redonne les mêmes groupes, les mêmes noms et les mêmes calques. Le texte est exporté en courbes ; les images ne sont toujours pas exportées (un message le signale). Le SVG n'est plus rangé en calques Inkscape ; l'export DXF reste rangé par calque.
Code : `vector/export.py` (`ExportShape`, `ExportGroup`, `svg_text`), `controllers/vector_export.py` (`collect_tree`). Tests : `test_vector_export.py`, `test_vector_export_qt.py` (aller-retour export puis import).

**F7 et F8 mettent de nouveau en pause et reprennent la gravure.** Depuis que chaque gravure part dans son propre onglet, ces touches n'agissaient plus pendant une gravure. Elles font maintenant comme le bouton Pause de l'en-tête : F7 met en pause toutes les gravures en cours, F8 les reprend ; sans gravure en pause, F8 reprend toujours un job interrompu dans « Graver ».
Code : `controllers/pause_all.py` (`pause`, `resume`), `ui/app/main_window.py`. Tests : `test_launch.py`.

**Les listes déroulantes montrent de nouveau leur flèche.** Dans les thèmes Sombre et Clair, la petite flèche des
listes (police, mode, position de l'anneau, matériau…) avait disparu : rien n'indiquait qu'on pouvait les dérouler.
Elle est revenue, grisée sur une liste désactivée. Code : `ui/app/theme.py`. Test : `test_theme.py`.

**La fenêtre des générateurs s'ouvre trois fois plus vite, et les listes de polices montrent chaque police.** Ouvrir la fenêtre sur le porte-clés ou la guirlande, ou passer pour la première fois à un outil qui écrit du texte, prenait près d'une seconde : la liste des polices se remesurait entière plusieurs fois pendant la construction de la page. Elle ne mesure plus que les lignes affichées, et chaque nom s'y écrit enfin dans sa police (le thème l'en empêchait), toutes les lignes à la même hauteur. Dans la fenêtre des générateurs, « Annuler » n'est plus écrit « Cancel », l'outil choisi n'a plus de cadre pointillé, et Tab passe de la liste aux réglages puis aux boutons du bas. L'infobulle du bouton « Générateurs » cite tous les outils, plus seulement quatre.
Code : `ui/widgets/font_combo.py` (`FamilyDelegate`), `ui/dialogs/generators/dialog.py`, `ui/vector_editor/tab.py`. Tests : `test_font_combo.py`, `test_generators_window.py`, `test_vector_editor_tab.py`.

**Les outils de la fenêtre des générateurs n'oublient plus vos réglages.** Ils n'étaient gardés qu'après « Importer », et disparaissaient tous au redémarrage. Les réglages de chaque outil sont maintenant gardés quelle que soit la façon de fermer la fenêtre (Annuler, Échap, croix) et d'un lancement à l'autre ; la fenêtre rouvre sur le dernier outil affiché, même sans import, à la taille et à la place où vous l'avez laissée (ramenée sur un écran branché si le sien a disparu). Le calque de découpe et le calque de gravure choisis à la main sont repris par tous les outils (seule la boîte s'en souvenait), et chaque outil propose sinon le premier calque du bon mode. Des réglages illisibles, par exemple d'une ancienne version, sont ignorés : l'outil repart de ses valeurs par défaut.
Code : `controllers/generators.py`, `ui/vector_editor/forms.py`, `ui/dialogs/generators/dialog.py`, `ui/widgets/layer_picker.py` (`LayerPicker`, prêtée par `plugin_ui`), dialogues des six outils. Tests : `test_generators_controller.py`, `test_generators_window.py`, `test_layer_picker.py`.

**Gravure objet par objet : un objet dans le trou d'un anneau n'est plus fondu avec lui.** Les objets étaient regroupés dès que leurs boîtes englobantes se chevauchaient : un grand anneau (médaille, cadre) dont la boîte contient tout ce qui est à l'intérieur entraînait tous les objets dans un seul lot, et la gravure repassait en balayage de tout le calque. Le regroupement se fait maintenant sur le recouvrement réel des contours (côtés qui se coupent, ou objet dans la matière de l'autre) : un objet posé dans le trou de l'anneau, des lettres, des points sur un cercle restent chacun leur lot. Les objets qui se recouvrent vraiment restent balayés ensemble. Code : `vector/order.py` (`groups_overlap`, `object_batches`).

**Listes de polices : « Rubik » au lieu de « Rubik [NONE] ».** Quand une police existe deux fois (la nôtre et celle
du système, comme le Rubik sous Fedora), les listes de polices affichaient le nom de la fonderie entre crochets.
Chaque police n'apparaît plus qu'une fois, sous son nom, dans toutes les listes : texte et médaille de l'éditeur,
porte-clés, dessous de verre, guirlande, boule de Noël, boîte et bibliothèque.
Code : `ui/widgets/font_combo.py` (`FontComboBox`, aussi dans `plugin_ui`). Tests : `test_font_combo.py`.

**Photos, gros G-Code et grands tracés plus rapides, démarrage plus court.** Le G-Code d'une grande photo se calcule deux fois plus vite, pour le même G-Code au caractère près et la même durée estimée. Importer un gros fichier G-Code ne fige plus la fenêtre : l'aperçu se prépare en arrière-plan, « Lecture du G-Code… » s'affiche dans la barre d'état pendant ce temps, puis le fichier s'affiche. Un tracé de dizaines de milliers de nœuds se redessine dix fois plus vite (relâcher la souris après l'avoir déplacé, zoomer, le survoler). La fenêtre principale se charge un peu plus vite : deux bibliothèques ne sont plus chargées qu'à leur première utilisation.
Code : `laser_common/gcode/timing.py` (`estimate_seconds` calculé d'un bloc avec NumPy), `gcode/raster.py` et `gcode/common.py` (`LaserMoves.moves_x`), `gcode/preview.py`, `controllers/job.py` (signal `reading`) et `controllers/workers.py` (`PreviewWorker`), `ui/app/job_display.py` et `ui/statusbar/status_bar.py` (`show_busy`), `ui/vector_editor/item.py` (trait des très gros tracés), `image/dithering.py` et `ui/vector_editor/tools/node_gesture.py` (imports à la première utilisation). Tests : `test_timing.py`, `test_gcode_package.py`, `test_job_controller.py`, `test_status_bar.py`, `test_many_objects.py`, `test_startup_imports.py`.

**Porte-clés : l'anneau touche toujours la pièce, et plus de contour en trop.** L'anneau était posé contre le cadre de
la pièce : avec une lettre penchée ou un îlot, il pouvait flotter à côté et tomber à la découpe. Il est maintenant
rapproché jusqu'à mordre la pièce elle-même, pour le prénom comme pour l'image. Un contour parasite dans le « o » de
« Léo » à 40 mm, qui aurait été découpé, et les miettes laissées par la police manuscrite ont disparu.
Code : `tools/keychain/generator.py`, `image.py`. Tests : `test_keychain_plaque.py`.

**Porte-clés : les lettres et mots trop écartés restent attachés à la pièce.** Avec une petite bordure ou de grands
espaces (« Emma » avec 1 mm de bordure, une phrase aux mots espacés), des lettres ou des mots formaient des pièces à
part, qui tombaient à la découpe. Case « Relier » cochée, chacun est maintenant rattaché à la pièce par un pont, au plus
court ; le point d'un « i » descend droit sur sa lettre. Le porte-clés image relie ses morceaux détachés de la même
façon, par le chemin le plus court au lieu d'un trait vers le centre de l'image.
Code : `tools/keychain/image.py`, `generator.py`. Tests : `test_keychain_plaque.py`.

**Un réglage changé après l'arrêt d'une gravure est bien pris en compte.** Après une gravure arrêtée avant la fin, changer
un réglage (la luminosité d'une image, par exemple) ne recalculait plus le G-Code, et le bouton « Reprendre le job » renvoyait
l'ancien. Le calcul automatique se fait maintenant comme d'habitude, et le bouton du bloc de lancement mène une nouvelle
gravure avec les nouveaux réglages. « Reprendre le job » reste proposé en second bouton, avec une phrase qui le dit : il
repart au point d'arrêt avec le G-Code tel qu'il était parti (comme F8). Sans changement de réglage, rien ne change.
Code : `models/launch_step.py`, `controllers/launch.py`, `controllers/auto_compute.py`,
`ui/tabs/preview_2d/launch_box.py`. Tests : `test_launch.py`, `test_auto_compute.py`.

**Les tags de calibration de la caméra arrivent de nouveau dans l'éditeur.** Dans l'assistant d'alignement de la
caméra, « Ajouter les tags à l'éditeur » (et le gabarit de pose) ne faisait plus rien depuis la 3.0.2 : les AprilTags
sont de nouveau posés sur le calque de gravure, aux positions exactes du plateau. Code : `controllers/window.py`.
Test : `test_main_window.py`.

**Vectorisation d'image : le remplissage repart sur le calque de gravure.** Depuis l'importeur structuré, tout ce que
l'onglet « Vectorisation d'image » envoyait à l'éditeur arrivait sur le premier calque de découpe, même en rendu
« Remplissage (gravure) » : l'objet était alors découpé au lieu d'être gravé. Les surfaces noires vont maintenant sur
le calque de gravure et le rouge sur celui de découpe, comme avec le bouton « Importer ». Le rendu « Contour » et la
« Ligne centrale » restent sur le calque de découpe, car ce sont des traits à suivre. Code : `controllers/png2svg.py`.

## [3.0.6] — 2026-12-20

Laser Studio Compagnon passe en version 1.0.0.

### Ajouté
**Bibliothèque : banc coffre** (catégorie Meubles). Petit banc en contreplaqué avec rangement sous l'assise : deux côtés profilés, avant, dessous, dossier courbe avec zone de gravure « Nom » et couvercle pivotant. L'épaisseur du bois se règle de 2,5 à 6 mm (pas de 0,1 mm) : les tenons et mortaises restent alignés : l'avant et le dossier entrent dans des encoches au ras du bord des côtés, le dessous dans des trous fermés, et le trou de pivot s'agrandit pour laisser passer les pattes du couvercle, qui sont en retrait du bord arrière. La fiche montre le banc monté et en vue éclatée.
Code : `laser_studio_plugins/tools/library/builders.py` (`banc_coffre`), `resources/library/meubles/banc-coffre/`. Tests : `test_library_builders.py`.

**Bibliothèque : boîte lumineuse LED à texte découpé** (catégorie Lampes). Six pièces en contreplaqué (dessus, dessous, deux faces, deux côtés) assemblées par des doigts sur toutes les arêtes, pour un ruban LED : le texte est découpé dans le dessus et la lumière passe par les lettres. L'épaisseur du bois se règle de 3 à 5 mm (pas de 0,1 mm), ainsi que la longueur, la largeur et la hauteur, avec un trou de câble facultatif au centre de la face arrière ; les doigts suivent l'épaisseur. Le texte (contenu, police, taille) se change dans la fiche, et les lettres fermées (a, e, o, p, d, b, g, q, 0, 4, 6, 8, 9) reçoivent des ponts de pochoir pour que leur centre ne tombe pas à la découpe : un texte rouge du calque Cut peut porter `data-stencil-bridge` (fraction de la taille) et `data-stencil-bridge-min` (mm), et l'import calcule les mêmes ponts que l'action « Ponts de pochoir » de l'éditeur. La fiche montre une photo de la boîte montée et en vue éclatée. Une dimension d'`info.json` sans `unit` garde « mm », une chaîne vide n'affiche aucune unité. Outil de développement `tools/library_photo.py` : produit cette photo (rendu 3D monté et éclaté) pour un modèle paramétrique.
Code : `laser_studio/vector/svg_tree_import.py` (ponts de pochoir), `laser_studio_plugins/tools/library/builders.py` (`boite_led_pieces`, `boite_led_placement`, `boite_led_svg`), `resources/library/lampes/boite-lumineuse-led/`, `tools/library_photo.py`. Tests : `test_library_builders.py`.

**Bibliothèque : fiche d'un modèle en plein écran, réglages défilants.** Bouton « Plein écran (F11) » (F11 aussi ; Échap en sort sans fermer la fiche). Les réglages du modèle (options, dimensions, textes, images) sont dans une zone défilante : la fiche ne dépasse plus de l'écran et le cadrage de l'image, en bas du panneau, reste atteignable (la fiche y défile d'elle-même quand on choisit une image). La zone de cadrage est plus grande.
Code : `laser_studio_plugins/tools/library/dialog.py`, `image_view.py`, `texts.py`. Tests : `test_library_image.py`.

**Bibliothèque : horloge personnalisable (catégorie Maison).** Cadran de 250 mm avec trou de mécanisme dont le diamètre se règle dans la fiche (8 mm par défaut, 4 à 20 mm), formes (rond, carré arrondi, octogone), repères des heures (traits, chiffres arabes ou romains, aucun), décor (filets, perles), accroche murale, prénom et message gravés réglables, et pieds dont les fentes suivent l'épaisseur du contreplaqué (2,8 à 6 mm, pas de 0,1 mm).
Fichiers : `resources/library/maison/horloge-personnalisable/` ; générateur sans Qt : `laser_studio_plugins/tools/library/horloge.py` (inscrit dans `builders.py`). Tests : `test_library_clock.py`.

**Bibliothèque : image à graver dans un modèle.** Une forme portant l'attribut `data-image="Nom"` réserve une zone : la fiche propose « Choisir une image… » (et « Retirer »), l'aperçu montre l'image, et à l'import elle est recadrée, passée en niveaux de gris, limitée à la forme de la zone et ajoutée comme image gravée. Première utilisation : l'horloge personnalisable (zone ronde de 150 mm). Convention documentée dans `resources/library/README.md`.
Code : `vector/library_image.py`, `vector/svg_import.py` (`find_image_slots`), `vector/svg_tree_import.py` (`import_library_svg`), plugin `library` (fiche, aperçu, import). Tests : `test_library_image.py`.

**Bibliothèque : cadrage de l'image dans sa zone.** Une fois l'image choisie, la fiche montre la zone (sa forme, le reste de l'image assombri) : on fait glisser l'image pour la placer et on zoome à la molette (autour du pointeur) ou au curseur, de 0,5 (l'image entière, marges blanches non gravées) à 8 ; double-clic ou « Recentrer » pour revenir à l'image qui remplit la zone. L'aperçu et l'import utilisent le même cadrage (`library_image.crop_window`). `images` accepte un nom de fichier seul ou un `ImageChoice` (fichier, zoom, position).
Code : `vector/library_image.py`, `laser_studio_plugins/tools/library/image_view.py` (nouveau), `dialog.py`, `plugin_api.py` (`library_image`). Tests : `test_library_image.py`.

**Bibliothèque : support bloc-note et stylo, aux dimensions réglables.** Nouveau modèle « Support bloc-note et stylo » (catégorie Bureau) : un dessus évidé (ouverture pour le bloc-note, fente pour le stylo) et un fond plein, avec le prénom et la date en champs de la fiche (texte, police, taille). Premier modèle **paramétrique** de la bibliothèque : la fiche propose la largeur et la hauteur du bloc-note et la largeur et la longueur de la fente du stylo, la plaque s'adapte (marges et bandes de texte conservées) et l'aperçu suit chaque changement ; un bouton « Dimensions par défaut » revient au départ. Les valeurs par défaut sont celles des fichiers DXF d'origine (plaque 130 × 170 mm, bloc 78 × 78 mm, fente 12,5 × 140 mm).
Un modèle déclare ses dimensions dans un bloc `parametric` de son `info.json` (voir `resources/library/README.md`) ; le dessin est calculé par un générateur du programme, jamais par du code placé dans le dossier d'un modèle.
Code : `laser_studio_plugins/tools/library/` (`builders.py`, `parametric.py`, `catalog.py`, `dialog.py`, `build.py`, `thumbnails.py`, `texts.py`). Tests : `test_library_parametric.py`.

**État du graveur dans l'en-tête.** Une pastille, à gauche de l'arrêt d'urgence, dit en un mot où en est le graveur, avec un point de couleur : Connecté, En gravure (avec le pourcentage), En pause, Alarme, Ne répond pas, Reconnexion…, Origine en cours, Occupé. Elle montre aussi une gravure suivie (USB ou Compagnon), la première s'il y en a plusieurs. Un clic ouvre « Graver », ou l'onglet de la gravure suivie ; l'infobulle donne la machine et le port. Sa largeur ne change pas avec l'état, et elle n'interroge pas le graveur plus souvent.
Code : `models/engraver_badge.py`, `controllers/engraver_badge.py`, `ui/app/header.py`. Tests : `test_engraver_badge.py`, `test_launch.py`.

**Bloc de lancement dans « Graver ».** En tête de la colonne de droite, un seul bouton dit la suite : Connecter, Origine (si la machine gère le homing), Calculer, Cadrer, Lancer, puis Pause / Reprendre pendant la gravure et Déverrouiller en cas d'alarme ; « Lancer sans cadrer » permet de regraver une pièce déjà en place. Il appelle les mêmes actions que les boutons du panneau du bas, qui restent, avec la même confirmation de sécurité ; le cadrage est redemandé quand la position ou le G-Code change, « Lancer » reste inactif un court instant quand il apparaît, et un clic ne fait que l'action affichée au moment du clic.
Code : `models/launch_step.py`, `controllers/launch.py`, `ui/tabs/preview_2d/launch_box.py`. Tests : `test_launch.py`.

**« Passer l'origine » dans le bloc de lancement.** À l'étape Origine, un petit bouton passe à l'étape suivante sans rien envoyer au graveur (pour une machine qu'on place à la main) ; l'explication rappelle que le zéro est alors la position de la tête à la mise sous tension ou celle posée par « Placer l'origine ici ». Le choix vaut jusqu'à la déconnexion, une alarme ou une perte de position, et n'est pas enregistré.
Code : `controllers/launch.py`, `ui/tabs/preview_2d/launch_box.py`. Tests : `test_launch.py`.

**Reprendre depuis Graver une gravure interrompue sur un Compagnon.** Connecté à une machine d'un Compagnon dont la dernière gravure a été interrompue, le panneau Graveur la propose à la reprise : le bloc Lancement mène à Déverrouiller, Origine, puis « Reprendre le job », avec la même confirmation et le même F8, et c'est le Compagnon qui la reprend. L'onglet de suivi d'une gravure interrompue du Compagnon a lui aussi « Reprendre depuis Graver » (pas pour une gravure annulée), qui connecte le panneau à la machine. Un refus du Compagnon (origine à refaire, gravure déjà reprise) s'affiche avec ce qu'il faut faire. Avec un Compagnon trop ancien pour vérifier la reprise, Laser Studio exige lui-même l'origine, aussi tant que les réglages de la machine ne sont pas lus, et propose de le mettre à jour. Côté USB aussi, un job interrompu attend l'origine tant que les réglages $$ ne sont pas lus. Les textes de l'onglet Compagnon vouvoient.
Code : `controllers/engraver.py`, `controllers/remote_machine.py`, `controllers/compagnon.py`, `ui/tabs/job_follow.py`, `ui/app/follow_tabs.py`, `ui/app/main_window.py`. Tests : `test_compagnon_graveur.py`, `test_job_follow.py`.

**Reprise d'un job interrompu depuis le bloc Lancement.** Après une alarme, un arrêt d'urgence ou une coupure en pleine gravure, le bloc propose dans l'ordre Déverrouiller, Origine (« Passer l'origine » reste possible), puis « Reprendre le job » (l'origine ne peut pas être passée pendant une reprise : la fin du job serait gravée décalée), qui fait exactement comme F8, avec la même confirmation et le même compte à rebours. Une note rappelle qu'un job attend tant que la reprise n'est pas possible. « Abandonner la reprise » ramène au parcours normal sans rien envoyer ; F8 peut encore reprendre le job jusqu'au prochain envoi.
Code : `models/launch_step.py`, `controllers/launch.py`, `ui/tabs/preview_2d/launch_box.py`. Tests : `test_launch.py`.

**Éditer les nœuds d'un objet d'un groupe, sans dégrouper.** Outil Nœuds (N), puis un clic sur le trait de l'objet : ses nœuds s'éditent sur place, et le groupe reste un groupe. Une union ou une différence est recalculée à la fin, au lieu d'être fondue en un seul tracé ; « Aplatir en tracé » (clic droit) reste là pour cela.
Code : `controllers/grouping_actions.py` (`edit_nodes_at`, `finish_direct_edit`), `vector/path_ops.py` (`nearest_in_group`), `ui/vector_editor/canvas.py`. Tests : `test_open_group.py`.

**Édition des nœuds au clavier, comme dans Blender.** G déplace les nœuds choisis avec la souris, G G les fait glisser le long du tracé, S les rapproche ou les éloigne, X ou Y limite le geste à un axe. B coupe un coin, et la molette ajoute des points pour l'arrondir. X supprime (le tracé s'ouvre), Ctrl+X dissout (il reste fermé), M fusionne deux nœuds au milieu, sur le premier ou sur le dernier. R tourne, O fait suivre les nœuds voisins en douceur, E prolonge une extrémité, F relie deux extrémités, L choisit tout un tracé, P détache les nœuds choisis en un nouvel objet et Ctrl+R divise un segment. Une valeur tapée remplace la souris : G X 10 déplace de 10 mm, S X 0 aligne. Clic ou Entrée valide, clic droit ou Échap annule.
Code : `ui/vector_editor/tools/node_gesture.py`, `ui/vector_editor/tools/node_edit.py` (`key`), `vector/bezier_nodes.py` (`slide_node`), `vector/path_edit.py` (`bevel`), `vector/path_cleanup.py` (`merge_nodes`, `link_ends`). Tests : `test_canvas_tools.py`, `test_bezier_nodes.py`, `test_path_edit.py`, `test_path_cleanup.py`.

**Nouveau projet et Enregistrer sous.** Fichier › Nouveau projet (Ctrl+N) repart d'un plateau vide, sans l'ancien G-Code et avec les décalages du job à zéro et le point d'ancrage du profil machine, en gardant la machine, les calques et les matériaux. Fichier › Enregistrer le projet sous… (Ctrl+Maj+S) choisit un autre nom ou un autre dossier.
Code : `controllers/project.py` (`new`), `ui/app/window_state.py` (`clear_project`), `controllers/job.py` (`clear`), `ui/app/menu/`. Tests : `test_project_unsaved.py`.

**Rechercher une action par son nom.** **F3** ou **Ctrl+Maj+P** (ou Aide › Rechercher une action…) ouvre un champ où taper ce qu'on cherche, sans se soucier des accents ni des majuscules ; des mots voisins suffisent (« couper » trouve aussi les ciseaux). La liste donne pour chaque action l'endroit où elle se trouve et son raccourci : menus, outils, dessin, clic droit, commandes du graveur et réglages. Flèches et Entrée pour lancer, Échap pour revenir où l'on était. Une action impossible reste affichée, en gris, avec la raison (« aucun objet choisi », « graveur non connecté »). Ce qui déplace le graveur ou allume le laser (envoyer, cadrer, homing, macros…) n'est jamais lancé d'ici : Entrée montre le bouton à cliquer dans « Graver ».
Code : `models/action_search.py`, `controllers/action_search.py`, `ui/app/search_entries.py`, `ui/dialogs/action_search.py`, `ui/vector_editor/command_catalog.py`. Tests : `test_action_search.py`.

**Reprendre depuis l'onglet de suivi une gravure USB interrompue.** Après un arrêt, une alarme ou une coupure, l'onglet de suivi propose « Reprendre depuis Graver » : il se ferme comme par sa croix, rend le graveur au panneau du bas avec son point d'arrêt, et ouvre Graver, où le bloc Lancement mène à Déverrouiller, Origine, puis « Reprendre le job » (F8). C'est refusé, avec la raison, si le panneau tient un autre graveur ou si le port n'est pas encore rouvert, car le job serait perdu. Le réglage d'origine ($22) lu avant l'envoi revient avec le graveur, sans relecture : l'origine est bien redemandée.
Code : `ui/tabs/job_follow.py`, `ui/app/follow_tabs.py`, `ui/app/main_window.py`, `ui/app/tabs.py`, `controllers/engraver.py`. Tests : `test_job_follow.py`, `test_engraver_controller.py`.

**Ciseaux : Maj + clic retire un segment d'un coup.** Dans l'éditeur vectoriel (SVG, DXF…), Maj + clic avec les ciseaux (S) enlève directement le segment ou la courbe sous le curseur, jusqu'au nœud ou au croisement le plus proche de chaque côté, comme Ajuster dans Fusion 360. Le clic simple coupe toujours au point cliqué. Au survol avec Maj, le morceau qui partira s'affiche en rouge ; une étape d'annulation.
Code : `ui/vector_editor/tools/modify.py` (`_plan_segment_removal`). Test : `test_canvas_tools.py`.

**Ciseaux dans l'éditeur vectoriel.** Nouveau bouton « Ciseaux » dans la barre d'outils de gauche (ou la touche S) : un clic coupe un tracé au point visé, sans intersection nécessaire. Un trait ouvert devient deux objets (le plus court est sélectionné, Suppr pour l'enlever) ; un contour fermé s'ouvre en ce point (fente de 0,02 mm, puis un second clic sépare les morceaux). Au survol, un trait rouge marque l'endroit de la coupe ; le curseur prend la forme de ciseaux ; une étape d'annulation par coupe.
Code : `ui/vector_editor/tools/modify.py`, `vector/path_edit.py` (`break_at`, `break_mark`). Tests : `test_canvas_tools.py`, `test_path_edit.py`.

**Couper, dégrouper et voir tout le plateau au clavier.** Dans l'éditeur vectoriel, Ctrl+X coupe les objets choisis, Ctrl+Maj+G les dégroupe et Ctrl+0 montre tout le plateau (avec ou sans Maj sur un clavier AZERTY). Dans les nœuds, Ctrl+X dissout toujours. L'infobulle de chaque outil donne sa lettre.
Code : `ui/vector_editor/shortcuts.py`, `ui/vector_editor/canvas.py`, `ui/vector_editor/navigation.py` (`show_plate`), `controllers/vector_editor.py` (`cut_selected`). Tests : `test_vector_shortcuts.py`.

### Modifié
**Accroche à la grille dans le menu Accroche.** Dans Préparer, la case « Accroche à la grille » et son pas rejoignent le bas du menu **Accroche**, avec les autres accroches ; la barre au-dessus du canevas ne garde que ce menu et « Vue laser ».
Code : `ui/vector_editor/tab.py`. Tests : `test_vector_editor_tab.py`.

**Arrêt d'urgence dans l'en-tête, dès qu'un graveur est connecté.** Le bouton rouge « ARRÊT D'URGENCE » est en haut à droite de la fenêtre sur les trois pages, en USB comme avec un Compagnon, et plus seulement dans la barre d'outils pendant une gravure (la barre d'outils peut être masquée, pas l'en-tête). Un clic fait exactement comme F9 : il arrête le graveur et les gravures des onglets de suivi. Il est caché quand aucun graveur n'est connecté.
Code : `ui/app/header.py`, `ui/app/menu/actions.py`, `ui/app/menu/toolbar.py`. Tests : `test_ux_safety.py`, `test_engraver_controller.py`.

**Bibliothèque : boule de Noël « prénom découpé ».** Nouveau dessin de meilleure qualité (une seule fenêtre ajourée). La barre qui porte le prénom n'est plus dessinée : elle est calculée à l'import d'après la taille du prénom saisie dans la fiche (attributs `data-weld-bar` et `data-weld-bar-min` sur le texte bleu, documentés dans `resources/library/README.md`).
Code : `vector/library_weld.py` (`BarSpec`), `vector/svg_tree_import.py`, `vector/svg_import.py`. Tests : `test_library_weld.py`.

**Union, Différence, Intersection et Exclusion fusionnent en un seul tracé.** Comme dans Inkscape, les boutons booléens de la barre d'édition, leurs raccourcis (Alt + +, Alt + -…) et le clic droit › Combiner donnent directement un seul tracé, avec un seul ensemble de nœuds, sur le calque de l'objet du dessous. Avec Maj + clic, on obtient le groupe combiné modifiable d'avant.
Code : `controllers/grouping_actions.py`, `ui/vector_editor/tab.py`, `ui/vector_editor/context_menu.py`. Tests : `test_vector_editor_controller.py`.

**Le Compagnon vérifie lui-même chaque reprise de gravure.** Une gravure interrompue dont la position a été perdue (arrêt d'urgence, coupure, erreur du graveur) n'est reprise qu'après une nouvelle prise d'origine ; seule une machine dont les réglages lus disent qu'elle n'en a pas ($22=0) reprend sans elle, et dans le doute (réglages illisibles) l'origine est exigée. Une gravure ne se reprend qu'une fois, même si deux postes, ou la page web et Laser Studio, cliquent en même temps. Ces refus protègent tous les clients ; la page web du Compagnon dit quoi faire et n'affiche plus « Reprendre » pour une gravure déjà reprise. Une gravure lancée dans la même seconde qu'une autre apparaît bien la première dans l'historique. Le Compagnon annonce ces vérifications dans `/discover` (`features`), sans changer la version de son API.
Code : `laser_compagnon/jobs.py`, `laser_compagnon/jobs_api.py`, `laser_compagnon/app.py`, `laser_compagnon/__init__.py`, `laser_compagnon/web/app.js`. Tests : `test_compagnon_gravures.py`, `test_compagnon_api.py`.

**Les problèmes du calcul s'affichent dans le bloc Lancement, plus en fenêtre.** « Rien à graver », objets sur un calque désactivé (le calque est nommé) et surbalayage qui sortirait du plateau s'affichent dans le bloc (la page Graver s'ouvre si le calcul a été lancé d'ailleurs), avec un bouton vers Préparer, Configurer ou Configuration GRBL ; ils restent dans la barre d'état et le journal, et s'effacent au calcul suivant ou dès que le dessin ou les réglages changent. Le bloc dit aussi pourquoi rien ne peut partir : graveur non connecté ou occupé, et « Recalculer » quand le G-Code ne correspond plus au dessin. Les questions de sécurité (vitesse trop haute, confirmation et compte à rebours) restent des fenêtres.
Code : `controllers/job.py`, `controllers/launch.py`, `models/launch_step.py`, `ui/tabs/preview_2d/launch_box.py`. Tests : `test_job_controller.py`, `test_launch.py`.

**Groupe ouvert plus clair.** Pendant qu'un groupe est ouvert (double-clic), le reste du dessin est estompé et ne se clique plus. Ce qui est dessiné ou collé entre dans le groupe, et un groupe dans le groupe s'ouvre aussi.
Code : `models/vector_document.py` (`open_group`, `is_outside`), `ui/vector_editor/item.py` (`set_outside`), `ui/vector_editor/document_items.py`. Tests : `test_open_group.py`.

**Import SVG : le blanc posé sur une gravure la creuse.** Un texte blanc sur un bandeau noir, le centre blanc d'une icône : la gravure ressort comme à l'écran, sans rien faire. Les deux objets forment une Différence, que l'on peut dégrouper ; le texte reste modifiable. Un blanc qui ne recouvre aucune gravure va toujours sur le calque « Ignoré ».
Code : `vector/svg_tree_import.py` (`hollow`), `vector/boolean_ops.py` (`_united` : union deux par deux, bien plus rapide avec beaucoup d'objets), `controllers/stencil_import.py`. Tests : `test_svg_tree_import.py`.

**Ciseaux : le morceau entre deux coupes est déjà sélectionné.** Quand on coupe un trait une seconde fois, le morceau compris entre les deux coupes devient un objet à part, déjà sélectionné : Suppr l'enlève directement, sans passer par « Dégrouper ». Avant, l'outil choisissait le morceau le plus court, ce qui pouvait être un simple bout de trait et non celui du milieu. Sur un groupe ou un tracé composé, seul le contour coupé se sépare : ses trous restent avec lui (une lettre ou une plaque percée garde sa forme), et les autres objets du groupe ne changent pas.
Code : `ui/vector_editor/tools/modify.py` (`_replace_cut`, `_released`), `vector/path_edit.py` (`family`). Test : `test_canvas_tools.py`.

### Corrigé
**Accueil du canevas entier sur un petit écran.** Les gros boutons pour commencer (Préparer, Relief) passent sur plusieurs lignes quand la place manque, au lieu d'être coupés sur les bords.
Code : `ui/widgets/start_hint.py`. Tests : `test_vector_editor_tab.py`.

**Après un arrêt d'urgence, plus rien ne part au graveur.** Une ligne de la gravure, ou la suite d'un cadrage ou d'une macro, pouvait encore être envoyée juste après l'arrêt. L'envoi est maintenant coupé net, aussi pour une gravure en train d'être lancée sur le Compagnon. Et pendant une prise d'origine par USB, l'arrêt n'attend plus la fin du mouvement : il part en une seconde environ.
Code : `laser_common/grbl/connection.py` (`last_reset`), `laser_common/grbl/workers.py`, `laser_compagnon/jobs.py`, `laser_compagnon/control.py`, `controllers/remote_machine.py`. Tests : `test_emergency_stop_order.py`.

**Bibliothèque : corrections de trois modèles.** Lampe télé rétro : le champ « Nom » est maintenant gravé dans la bande de droite de la façade, entre les boutons ronds et les boutons rectangulaires, au lieu de tomber dans la fenêtre de l'écran (matière découpée). Cadre photo 10x15 éclairé : la profondeur minimale passe à 17 mm (elle est relevée d'elle-même à 2 × épaisseur + 7 mm), car avec du bois de 5 mm et 15 mm de profondeur les côtés et le dessus se recoupaient ; la catégorie s'appelle « Cadres photo » dans les quatre langues. Support bloc-note et stylo : le nombre de motifs décoratifs baisse quand le bloc-note est petit, pour garder 2 mm entre deux motifs au lieu de les superposer, et le réglage « motif » n'affiche plus « mm ». Une dimension de `info.json` peut avoir une `unit` vide.
Code : `laser_studio_plugins/tools/library/` (`builders.py`, `catalog.py`, `dialog.py`), `resources/library/` (fiches, readme, `cadres/_category.json`). Tests : `test_library_builders.py`.

**Une fenêtre qui répond mieux avec les grands dessins et les photos.** Glisser un tracé de plusieurs milliers de nœuds est fluide. La sauvegarde automatique ne fige presque plus la fenêtre. Passer la souris sur les boutons Union, Différence… ne bloque plus rien : l'aperçu s'affiche quand elle s'y arrête, et un message prévient si la sélection est trop complexe pour un aperçu. Le G-Code d'une grande photo s'affiche bien plus vite et prend moins de mémoire ; la console ne se remplit que si vous l'ouvrez, et le G-Code envoyé au laser ne change pas.
Code : `ui/vector_editor/item.py` (`place`, `keep_drawing`), `ui/vector_editor/tools/moving.py`, `laser_common/files.py` (`background_json`), `models/vector_objects.py` (`deferred_dict`), `controllers/project.py`, `controllers/grouping_actions.py` (`preview_operation`), `vector/boolean_ops.py` (`curves`), `gcode/preview.py` (tableaux NumPy), `ui/tabs/console/tab.py`. Tests : `test_many_objects.py`, `test_atomic_write.py`, `test_controllers.py`, `test_vector_editor_controller.py`, `test_job_tabs.py`, `test_preview_model.py`.

**Moins d'attentes avec les grands dessins.** Tout choisir, supprimer, grouper ou dégrouper un millier d'objets est presque immédiat, au lieu de bloquer la fenêtre plusieurs minutes. Le survol avec « Ajuster », l'union de nombreux objets et l'import d'une grande photo sont aussi bien plus rapides. Un projet qui contient une photo est enregistré un peu moins compressé (environ 10 % plus gros).
Code : `ui/vector_editor/document_items.py`, `ui/vector_editor/objects_panel.py`, `models/vector_document.py` (`remove_all`, `objects_leaving`), `vector/path_edit.py` (`crossings`), `vector/bezier_nodes.py` (`restore_curves`), `vector/boolean_ops.py` (`_united`), `gcode/raster_objects.py`. Tests : `test_many_objects.py`.

**Page « Graver » lisible sur un petit écran.** La colonne de droite (affichage, position du job, génération, statistiques) défile quand la hauteur manque, au lieu d'écraser ses cadres, et le bouton « Connecter » montre toujours son texte entier : sur un écran étroit, c'est la liste des ports qui se resserre.
Code : `ui/tabs/preview_2d/tab.py`, `ui/machine/connection/panel.py`, `ui/machine/panel.py`. Tests : `test_job_tabs.py`, `test_jog_panel.py`.

**Graveurs sans axe Z (Longer Ray5…) : la connexion tient.** Certains graveurs n'annoncent que les positions X et Y. Laser Studio Pro les croyait muets moins d'une seconde après la connexion, et plus rien n'était possible. Ils sont maintenant lus normalement, avec le bon décalage d'origine. Plus largement, un graveur qui répond sous une forme inattendue n'est plus déclaré muet : si sa position est illisible, des tirets s'affichent à la place des nombres. Sur le Compagnon, la prise d'origine n'est plus refusée aux graveurs dont le réglage `$22` vaut autre chose que 0 ou 1.
Code : `laser_common/grbl/connection.py` (`parse_status_line`, `update_last_status`, `query_status`), `laser_compagnon/machines.py`, `laser_compagnon/jobs.py`, `laser_compagnon/control.py`. Tests : `test_grbl_tolerance.py`.

**Groupe ouvert qui ne se refermait plus.** Éditer les nœuds d'une forme, ou annuler, pendant qu'un groupe était ouvert le défaisait pour de bon ; un projet enregistré à ce moment-là le perdait, et une union ouverte était gravée objet par objet. Annuler pendant l'édition des nœuds la poursuit maintenant sur le même tracé.
Code : `models/vector_document.py` (`close_group`, `closed_objects`), `controllers/grouping_actions.py`, `ui/vector_editor/tools/node_edit.py` (`_document_reset`), `controllers/job.py`. Tests : `test_open_group.py`.

**Import SVG : la pièce gravée ressemble au fichier.** Les lignes d'un texte ne se superposent plus, l'espacement des lettres, les exposants, les tailles de police en points et le texte écrit après un mot en gras sont gardés. Les traits noirs épais des petits dessins (icônes) restent ronds au lieu de devenir des polygones. Les fichiers d'Illustrator enregistrés avec ses données propres s'importent. Quand une partie du dessin ne peut pas être lue (image, dégradé, motif, pointe de flèche, texte sur un tracé), un message le dit ; le message d'import ne parle plus d'objets masqués quand il n'y en a pas.
Code : `vector/svg_import.py` (`_text_runs`, `_text_glyphs`, `_stroke_outline`), `vector/svg_tree_import.py`, `controllers/vector_import.py`. Tests : `test_svg_tree_import.py`.

**Couleurs du thème partout.** Les boutons inactifs (Pause, Reprise, Envoyer… sans graveur connecté, « Envoyer vers l'éditeur » sans image) prennent la couleur discrète du thème au lieu d'un gris clair qui attirait l'œil, et toute icône d'un bouton inactif s'estompe dans les quatre thèmes (elle restait foncée en clair, claire en sombre) ; le conseil du plateau vide de « Graver » est lisible en thème clair et s'affiche au milieu du plateau, loin des axes, y compris après « Nouveau » ; la Vectorisation montre son aperçu sur le fond du thème (le dessin reste sur une feuille blanche) et son bouton « Envoyer vers l'éditeur » aux couleurs du bouton principal.
Code : `ui/utils.py`, `ui/app/theme.py` (style des icônes désactivées), `ui/tabs/preview_2d/tab.py`, `ui/tabs/png2svg/`. Tests : `test_accessibility.py`, `test_job_tabs.py`, `test_png2svg_tab.py`.

**Les journaux ne contiennent plus de données personnelles.** Certains graveurs (Longer Ray5, cartes ESP32) envoient le mot de passe du Wi-Fi en clair à la connexion, et il se retrouvait dans le journal de diagnostic que l'on copie pour demander de l'aide. Il est maintenant remplacé par des étoiles, comme le nom du réseau, les adresses IP et MAC, et votre nom d'utilisateur dans les chemins de fichiers, dans Laser Studio Pro comme dans le Compagnon. Les journaux enregistrés ou partagés avec une version précédente les contiennent encore.
Code : `laser_common/grbl/journal.py`, `core/debug_log.py`, `laser_compagnon/cli.py`. Tests : `test_journal_private_data.py`.

**Regarder les nœuds d'une forme ou d'un texte ne les change plus en tracé.** Entrer dans les nœuds puis en sortir sans rien modifier laisse l'objet identique, sans étape d'annulation ni G-Code à régénérer. Modifié, il devient un tracé qui garde son nom, sa place dans la pile, son calque, son verrou et ses ponts ; Annuler rend l'objet d'origine. Pour un texte, la ligne d'aide avertit qu'il ne se retapera plus au clavier. Modifier les nœuds d'un tracé marque aussi le G-Code comme à régénérer.
Code : `models/vector_document.py` (`convert`, `restore_converted`), `vector/path_ops.py` (`as_path`), `ui/vector_editor/tools/node_edit.py`, `controllers/job.py`. Tests : `test_nodes_unchanged.py`.

**Un travail non enregistré ne se perd plus en ouvrant un projet.** Ouvrir un projet (menu, projets récents, fichier déposé) remplaçait le dessin sans prévenir : Laser Studio Pro propose maintenant de l'enregistrer, comme à la fermeture, et seulement si quelque chose a changé. Annuler après une ouverture ne ramène plus le dessin du projet précédent, dont le G-Code est effacé lui aussi, un projet abîmé ne vide plus celui en cours, et une session récupérée garde sa sauvegarde automatique jusqu'à l'enregistrement.
Code : `controllers/project.py` (`is_modified`, `confirm_leave`), `ui/app/window_state.py` (`restore_project`), `models/vector_document.py` (`load`, `clear_history`). Tests : `test_project_unsaved.py`, `test_controllers.py`, `test_quit_autosave.py`.

**Réglages du graveur reçus en partie : l'origine reste exigée.** Si la réponse du graveur était coupée à la connexion, il pouvait être pris pour une machine sans prise d'origine, et une gravure interrompue reprise sur une position incertaine. Une réponse incomplète n'est plus retenue ; le Compagnon relit les réglages à la prochaine occasion.
Code : `laser_common/grbl/commands.py` (`read_grbl_settings`). Tests : `test_grbl_tolerance.py`.

**« Rien à graver » au lieu d'un G-Code vide.** Générer un dessin vide, ou dont les objets sont tous sur des calques désactivés ou sur le calque « Ignoré », affiche « Rien à graver » avec la marche à suivre, et reste sur la page en cours au lieu de passer à « Graver » sans rien dire.
Code : `controllers/job.py`. Tests : `test_job_controller.py`.

**Textes remis à jour.** Le relief renvoie à l'onglet « Configurer » (et non plus « Calques »), la taille du plateau ne cite plus l'onglet « Dimensions & Origine » disparu, la légende de l'aperçu dit « Surbalayage » comme Configurer (et « sobrebarrido » partout en espagnol), et « Reset GRBL » perd son « (Ctrl+X) », qui n'est pas un raccourci du clavier.
Code : `i18n/texts/`.

**Raccourcis de l'éditeur vectoriel sans surprise.** Ctrl+Maj+G groupait au lieu de dégrouper ; de même, Ctrl+Maj+D, I et L ne font plus l'action de Ctrl+D, I et L. Suppr, Ctrl+Z, Ctrl+D ou Ctrl+G agissent aussi quand la liste des objets est active ; sur un objet d'un groupe, Suppr n'y retire que cet objet, comme sa poubelle, et sa ligne reste choisie. Pendant un tracé, Ctrl avec un chiffre ou un signe n'est plus pris pour une cote.
Code : `ui/vector_editor/shortcuts.py`, `ui/vector_editor/tab.py` (`eventFilter`), `ui/vector_editor/canvas.py`, `controllers/object_list_actions.py` (`delete_rows`), `ui/vector_editor/objects_panel.py` (`keep_inner_rows`). Tests : `test_vector_shortcuts.py`.

**Bouton « Ajuster » entier dans la Vectorisation.** Le bouton qui cadre l'aperçu SVG n'est plus limité à 60 pixels : son texte s'affiche en entier dans les quatre langues.
Code : `ui/tabs/png2svg/widget.py`. Tests : `test_png2svg_tab.py`.

## [3.0.5] — 2026-12-14

### Corrigé
**Paquet Fedora : les textes en Rubik ne sont plus vides.** Médailles, numéro de maison, prénoms des modèles et générateurs utilisent la police Rubik ; celle du paquet `google-rubik-fonts` de Fedora est illisible pour Qt et donnait des textes vides. Le paquet garde maintenant sa propre copie de Rubik, comme sous EL10.
Code : `packaging/fedora/laser-studio-pro.spec`. Tests : `test_bundled_fonts.py`, `test_library_weld.py`.

**Plus d'arrêt brutal en fermant l'application juste après son lancement.** Le préchargement de la bibliothèque, qui tourne en arrière-plan les premières secondes, pouvait être interrompu en plein calcul et faire planter la fermeture. L'application attend maintenant qu'il ait fini.
Code : `controllers/generators.py`. Tests : `test_generators_controller.py`.

## [3.0.4] — 2026-12-14

### Ajouté
**Accroche plus complète.** Une pièce déplacée se cale au même écart que deux pièces voisines, le rayon d'accroche se règle (petit, moyen, grand) et la grille magnétique peut être isométrique ou polaire. Les guides peuvent être inclinés, et un double-clic sur un guide permet de taper sa position et son angle (clic droit > *Ajouter un guide…* pour en poser un au point voulu).

**Accroche, règles et guides.** Le dessin s'accroche maintenant aux milieux, aux centres, aux quadrants des cercles et aux intersections, en plus des extrémités, avec un symbole et le nom du point près du curseur ; il s'aligne aussi sur la verticale ou l'horizontale de ces points (ligne en pointillés). Un menu « Accroche » choisit les cibles, Ctrl les coupe. En déplaçant des objets, leurs bords et leur centre se calent sur ceux des autres. Des règles en mm bordent le canevas : on en tire des guides, enregistrés avec le projet et jamais gravés.

**Bouton « Canevas vide » sur l'accueil de l'éditeur vectoriel.** Les gros boutons affichés au centre d'un canevas vide gênaient pour dessiner : « Canevas vide » les efface. Ils reviennent quand le canevas est de nouveau vidé.
Code : `ui/vector_editor/empty_hint.py`. Tests : `test_vector_editor_tab.py`.

**Aligner et choisir plus finement.** L'alignement se fait sur la sélection, sur le premier objet choisi ou sur le plateau (bouton **⋯** sous les propriétés), et la répartition peut suivre un écart tapé. **Alt + clic** choisit l'objet du dessous, et l'objet survolé s'éclaire.

**Durée de la simulation réglable dans la Visualisation 2D.** Un bouton sous « Simuler » passe de 15 s à 45 s puis 120 s, pour suivre l'ordre de coupe.
Code : `ui/tabs/preview_2d/tab.py`.

**Bibliothèque : « Boule de Noël - prénom découpé ».** Boule ajourée (branches, houx, pommes de pin, lune, flocons) dont le prénom, à saisir dans la fiche, reste en matière dans la fenêtre, posé sur la barre du milieu. Nouvelle convention de la bibliothèque : un texte écrit en bleu est soudé, c'est-à-dire laissé en matière dans les ouvertures qu'il recouvre (les lettres sont épaissies de 0,35 mm).
Code : `vector/library_weld.py`, `vector/svg_tree_import.py`. Tests : `test_library_weld.py`.

**Huit modèles pour la bibliothèque : maison, naissance et cadres photo.** Trois nouvelles catégories. « Maison » : une plaque de porte de chambre d'enfant (160 × 60 mm, motif au choix : étoiles, lune, nuage ou cœur, et prénom) et un numéro de maison (130 × 80 mm, rectangle arrondi, ovale ou octogone, numéro et ligne de texte). « Naissance » : une carte à plat (prénom en grand, décor étoiles, nuages ou lune, date, heure, poids, taille et ville), un mobile à accrocher à un ruban (lune, ourson ou nuage avec le prénom) et une carte multi-couches (fond gravé du prénom et des informations, face avant avec une fenêtre en étoile, cœur, nuage ou ourson). « Cadres photo » : un cadre à pied ajouré avec support arrière et deux équerres emboîtées sans colle (bois de 3, 4 ou 5 mm), un cadre à deux couches (fond avec fenêtre au format de la photo et couche décorative de fleurs ajourées), et un cadre à fenêtre ronde ou en cœur ; prénom et date gravés, format de la photo au choix (10 × 15, 13 × 18 ou 15 × 20 cm, portrait ou paysage). Traduits en français, anglais, allemand et espagnol.
Code : `resources/library/maison/`, `naissance/`, `cadres/`. Test : `test_library_modeles_famille.py`.

**Booléens plus directs et outil Modifier.** Union, différence, intersection et exclusion ont leurs boutons dans la barre d'édition et leurs raccourcis (Alt + +, Alt + -, Alt + \*, Alt + ^). Nouveau : **Diviser** (Alt + /) découpe des objets qui se chevauchent en toutes leurs zones, et **Aplatir en tracé** fige un groupe combiné. L'outil **Modifier** (K) retouche les tracés au clic, avec un aperçu en rouge : ajuster un morceau entre deux croisements, prolonger un trait jusqu'au contour suivant, congé et chanfrein sur un coin (ou tous avec Maj), décalage réglé à la souris.

**Cadre de transformation sur le canevas.** La sélection a maintenant un cadre à poignées : les coins et les milieux changent la taille (Maj garde les proportions, Alt part du centre), le rond du haut la fait tourner (Maj : par pas de 15°), avec la taille ou l'angle affichés pendant le geste. Maj+H et Maj+V font un miroir, Maj+R un quart de tour, [ et ] tournent de 15°. Un cadenas dans la liste des objets verrouille un objet (gabarit, image de fond) : il ne se clique plus sur le canevas ; clic droit › Tout déverrouiller pour les libérer.

**Coller une image.** Une capture d'écran ou une image copiée dans un autre logiciel se colle dans l'éditeur vectoriel par **Ctrl + V** : elle arrive au centre de la vue, à sa taille d'origine, sur le calque de gravure.

**Éteindre ou redémarrer un Compagnon à distance.** Deux boutons, **Redémarrer…** et **Éteindre…**, dans *Fichier › Paramètres › Laser Studio Compagnon*, pour le Compagnon choisi dans la liste des Compagnons appairés, après confirmation. Réservé à un poste appairé avec un code administrateur (`sudo laser-compagnon pair --admin`), et refusé pendant une gravure : l'arrêt couperait le laser au milieu de la pièce. Côté Compagnon, nouveau point d'API `POST /api/1/system/power` (`poweroff` ou `reboot`, administrateur), documenté dans Swagger ; sous Linux, la règle polkit du paquet permet maintenant ces deux actions à l'utilisateur du service. Code : `laser_compagnon/admin_api.py`, `packaging/compagnon/50-laser-studio-compagnon.rules`, `controllers/compagnon.py` (`power`), `ui/settings/compagnon_page.py`. Tests : `test_compagnon_admin.py`, `test_compagnon_appairage.py`. Traduit en français, anglais, allemand et espagnol.

**Laser Studio Compagnon s'installe aussi sous Fedora et RHEL 10** (Rocky Linux, AlmaLinux, CentOS Stream 10) : nouveau paquet RPM `laser-studio-compagnon`, construit dans le même dépôt Copr que Laser Studio (`sudo dnf install laser-studio-compagnon`, puis `sudo systemctl enable --now laser-studio-compagnon`). Même service que le paquet Debian : utilisateur dédié, HTTPS, certificat créé à l'installation, règle polkit contre la mise en veille, mise à jour refusée pendant une gravure. Caméras : installer `python3-opencv` en plus. Code : `packaging/compagnon/laser-studio-compagnon.spec`, `.copr/Makefile`. Détails : `packaging/compagnon/README.md`.

**Contrôles ajoutés à la confirmation de lancement.** Gravure qui dépasse du plateau (hors axe rotatif), objets sur un calque désactivé, petits contours intérieurs (moins de 10 mm) découpés sans pont.
Code : `gcode/preflight.py`, `controllers/job.py` (`launch_notes`), `controllers/engraver.py`. Tests : `test_preflight.py`.

**Contrôle des tracés avant la génération.** Les tracés en double (coupés deux fois) et les tracés presque fermés (bouts à moins de 0,5 mm) sont signalés par calque ; on peut retirer les doublons du G-Code ou générer tel quel. Le dessin n'est pas modifié.
Code : `vector/path_checks.py`, `controllers/job.py`. Tests : `test_path_checks.py`.

**Aperçu de la forme et cotes tapées pendant le tracé.** La forme en cours s'affiche remplie de la couleur du calque, en rouge si elle sort du plateau, avec ses cotes à côté du curseur. Taper un nombre fixe la cote active (largeur, hauteur, rayon, profondeur, longueur ou angle), Tab ou « x » passe à la suivante, Entrée applique ; la souris règle les cotes qui ne sont pas tapées. Les unités (mm, cm, m, in, °) et les calculs (« 120/4 », « 1in+3 ») sont acceptés, pour les formes comme pour le trait, la courbe et la mesure.

**Dessiner directement en croquis.** Le bouton **+ Croquis** ouvre un croquis vide : le Trait, le Rectangle, le Polygone et le Cercle dessinent dedans, les traits se raccrochent aux points touchés et deviennent horizontaux ou verticaux s'ils le sont presque. Les contraintes se posent désormais avec **Maj** + lettre, les lettres seules restant aux outils.

**Croquis paramétrique.** Un dessin à traits droits et cercles devient un croquis (clic droit › *Rendre paramétrique*) : contraintes (horizontal, vertical, parallèles, perpendiculaires, même longueur, au milieu, point fixé), cotes qui pilotent la forme, et paramètres nommés (`epaisseur = 3`) dont dépendent les cotes. Ce qui peut encore bouger est en bleu, comme dans Fusion 360.

**Étiquette cadeau dans la bibliothèque.** Un nouveau modèle de Noël : une étiquette de 20 × 50 mm, avec un trou pour la ficelle, un paquet ajouré et un prénom gravé dans la longueur. Un texte pivoté dans un SVG importé reste désormais un texte modifiable, pivoté du même angle, au lieu d'arriver couché et trop grand.

**Étiquette cadeau : choix du décor.** Le décor ajouré de l'étiquette cadeau de la bibliothèque se choisit dans sa fiche : paquet cadeau ou sapin.

**Nouvelles formes.** Le Trait sait tracer des arcs tangents (touche **A**), l'outil Polygone dessine une spirale, et le clic droit ajoute un point de perçage, un trou de vis (M2 à M8), des cercles concentriques autour d'un cercle ou des encoches d'emboîtement sur un rectangle.

**Nouvelles formes et modes de tracé.** Le rectangle se trace maintenant d'un coin à l'autre (le mode 3 points, pour un rectangle incliné, reste disponible) ; nouveaux modes : fente (oblong), étoile, cercle par 2 ou 3 points, arc par 3 points. Ils se choisissent au menu du bouton (clic maintenu) ou en retapant la lettre de l'outil. Les rectangles, polygones et étoiles ont un rayon des coins dans les propriétés, l'étoile son nombre de branches et son rayon intérieur. La touche X fait d'un objet une ligne de construction : en pointillés, elle accroche le dessin mais n'est jamais gravée.

**Les images s'importent dans l'éditeur vectoriel, avec les réglages et les boutons de « Graver une image ».** Le bouton Importer de l'éditeur (et le glisser-déposer sur le canevas) accepte maintenant les images PNG, JPEG, BMP, WebP et TIFF : l'image devient un objet du canevas, à sa taille d'origine, sur le calque de gravure, à déplacer, tourner et redimensionner comme un tracé. Sélectionnée, elle montre dans le panneau des propriétés les mêmes réglages que l'onglet « Graver une image » (tons, netteté, effet BD, matières, négatif, algorithme, image déjà tramée, résolution), et une barre en haut du canevas reprend ses boutons (recadrer, pivoter, miroirs, réinitialiser, supprimer, comparer les algorithmes, afficher l'originale). Chaque image garde ses réglages, enregistrés avec le projet ; le canevas la montre tramée et la gravure les applique.
Code : `controllers/image_object_actions.py`, `controllers/vector_import.py`, `image/dithering.apply_settings`, `models/vector_objects.RasterObject`, `ui/vector_editor/properties_panel.py`, `ui/vector_editor/builder.py`. Tests : `test_image_objects.py`, `test_raster_object_model.py`, `test_vector_editor_controller.py`, `test_vector_groups.py`.

**Journal de diagnostic dans le menu Aide.** Aide › Journal de diagnostic… montre la version, le système, le lancement du logiciel et les essais de connexion au graveur (ports vus, réponse de la machine, erreurs). Le bouton Copier le met dans le presse-papiers, à coller dans un message au support. Il ne contient ni dessins ni fichiers, et reste actif sans la variable LASER_STUDIO_DEBUG.
Code : `core/debug_log.py`, `ui/dialogs/diagnostic_log.py`. Tests : `test_grbl_connect_handshake.py`.

**Accroche et touches pour placer les nœuds.** En édition des nœuds, un nœud glissé s'accroche aux autres nœuds, milieux, centres, intersections, guides et à la grille magnétique, avec le repère d'alignement rose. Maj le garde sur un axe, Ctrl coupe l'accroche, Alt sur une poignée la bouge seule, et les flèches déplacent les nœuds choisis (Maj : 10 mm, Alt : 0,1 mm).
Code : `ui/vector_editor/tools/node_edit.py`, `ui/vector_editor/tools/snapping.py`, `ui/vector_editor/canvas.py`. Tests : `test_canvas_tools.py`.

**Plusieurs nœuds à la fois et lissage automatique, comme dans Inkscape.** En édition des nœuds, **Maj + clic** ajoute ou retire un nœud du choix, un cadre tiré dans le vide choisit les nœuds qu'il contient et **Ctrl + A** les choisit tous ; glisser l'un d'eux les déplace ensemble, et Suppr comme les boutons de la barre des nœuds s'appliquent à tous (les boutons de segment visent les segments entre deux nœuds choisis, ou à défaut ceux qui touchent le nœud choisi). Nouveau bouton **Lissage automatique** : poignées alignées, chacune au tiers de la distance au voisin, replacées quand le nœud ou un voisin bouge ; tirer une poignée à la main en fait un nœud doux. Code : `vector/bezier_nodes.py`, `ui/vector_editor/tools/node_edit.py`, `ui/vector_editor/canvas.py` ; icône Breeze `node-type-auto-smooth` ajoutée au pack embarqué. Tests : `test_bezier_nodes.py`, `test_canvas_tools.py`, `test_vector_editor_controller.py`. Traduit en français, anglais, allemand et espagnol.

**Poignées de courbe et types de nœud, comme dans Inkscape.** En édition des nœuds, un clic sur un nœud le choisit et montre ses poignées de courbe, et celles de ses voisins de son côté : les glisser change la forme de la courbe. Une barre apparaît en haut du canevas pendant l'édition des nœuds, pour le nœud choisi : **nœud dur** (poignées indépendantes, pour un angle), **nœud doux** (poignées alignées ; sur un coin, des poignées apparaissent et l'arrondissent), **nœud symétrique** (alignées et de même longueur), et les deux segments qui le touchent **en droites** ou **en courbes**. Supprimer un nœud (Suppr) garde maintenant la forme de la courbe au mieux, au lieu de tirer un trait droit entre ses voisins. Le type d'un nœud n'est pas enregistré : il est déduit de la forme à la réouverture. Code : `vector/bezier_nodes.py`, `ui/vector_editor/tools/node_edit.py`, `ui/vector_editor/tab.py` ; icônes Breeze `node-type-cusp`, `node-type-smooth`, `node-type-symmetric`, `node-segment-line` et `node-segment-curve` ajoutées au pack embarqué. Tests : `test_bezier_nodes.py`, `test_canvas_tools.py`, `test_vector_editor_controller.py`, `test_vector_groups.py`. Traduit en français, anglais, allemand et espagnol.

**Position des nœuds dans les propriétés.** En édition des nœuds, les champs X et Y des propriétés montrent la position des nœuds choisis, et une valeur tapée les y place. Avec plusieurs nœuds de positions différentes, la valeur du premier s'affiche en rouge ; en taper une les met tous dessus, ce qui les aligne d'un coup.
Code : `ui/vector_editor/properties_panel.py`, `ui/vector_editor/tools/node_edit.py`. Tests : `test_canvas_tools.py`.

**Entrée dans le nom du projet l'enregistre.** Après avoir tapé le nom du projet en haut de la fenêtre, Entrée ouvre la boîte d'enregistrement avec ce nom proposé. Quitter le champ autrement change seulement le nom.
Code : `ui/app/header.py`, `ui/app/main_window.py`. Tests : `test_main_window.py`.

**Outils Courbe de Bézier et Trait dans l'éditeur vectoriel.** Deux nouveaux boutons dans la barre de gauche du canevas : un clic pose chaque point, Entrée termine le tracé (Retour arrière retire le dernier point, Échap abandonne). Chaque point posé est marqué, avec ses poignées pour une courbe, et l'aperçu suit le curseur ; un clic sur le premier point, qui passe en bleu au survol, ferme la forme. Le trait relie les points par des droites ; la courbe passe par les points en restant lisse. L'outil reste actif après Entrée ; chaque Entrée suivante bascule entre la sélection (l'objet tracé reste choisi) et l'édition de ses nœuds, pour en tirer les poignées. Avec tous les outils de dessin, Entrée sans tracé en cours ramène à la sélection, puis ouvre les nœuds de la forme (rectangle, cercle, ellipse compris), et le bouton de l'outil se décoche aussi après Échap. Ctrl enfoncé pendant le tracé, chaque segment reste horizontal ou vertical ; Maj enfoncé, chaque point se cale sur la grille (pas de la grille magnétique) ; les deux ensemble avancent droit, de pas en pas. Un clic droit sur un trait ou une courbe ouverte propose « Fermer la forme », qui relie le dernier point au premier.
Code : `ui/vector_editor/tools/path_draw.py`, `vector/bezier_nodes.py`. Tests : `test_canvas_tools.py`, `test_bezier_nodes.py`.

**Gravure en relief : étirer le contraste (point noir / point blanc) et ignorer le fond.** Nouveau cadre « Image » dans l'onglet. « Étirer le contraste automatiquement » (ou point noir et point blanc réglés à la main) : les gris sous le point noir deviennent le plus profond, ceux au-dessus du point blanc la surface, le reste est étalé entre les deux. Utile pour une carte de profondeur dont aucun point n'est vraiment blanc : sans cela, la première couche grave toute la surface. « Ignorer le fond (le laisser intact) » : seul le sujet de l'image est gravé, ce qui l'entoure reste à la surface ; marge réglable autour du sujet (négative pour rogner un halo). Le sujet est repéré par son détail, même sur un fond non uni. Code : `image/relief.py` (`subject_mask`, `fit_mask`, `auto_points`, `stretch_levels`), `models/relief.py`, `controllers/relief.py`, `ui/tabs/relief/tab.py`. Tests : `test_relief.py`. Traduit en français, anglais, allemand et espagnol.

**Gravure en relief : courbe de profondeur mesurée.** Nouveau champ « Profondeurs mesurées (mm) » : les profondeurs lues sur la matrice de test pour 1, 2, 3… passes. Si elles sont valides (au moins 2 nombres croissants), la carte du relief est linéaire en millimètres : une couche par mesure, une passe par couche ; couches, passes par couche, courbe et épaisseur par passe sont alors déduites des mesures et grisées, et la profondeur maximale est la dernière mesure. Code : `image/relief.py` (`parse_depths`, `to_levels_measured`), `models/relief.py`, `controllers/relief.py`, `ui/tabs/relief/tab.py`, `ui/binding.py` (champs texte). Tests : `test_relief.py`. Traduit en français, anglais, allemand et espagnol.

**Gravure en relief : découpe en forme de silhouette de l'image.** Nouvelle forme de découpe, en plus du rectangle et du cercle / ellipse : le contour du sujet de l'image, agrandi de la marge. Le sujet est repéré par son détail (et ses bords) : ça marche aussi quand le fond n'est pas uni (noir dans les coins, dégradé gris ailleurs, comme sur une carte de profondeur) ; le plus grand objet est retenu et ses trous sont remplis. Sur une image unie, la génération s'arrête avec un message. Code : `image/relief.py` (`silhouette_outline`), `gcode/relief.py`, `controllers/job.py`, `controllers/relief.py`. Tests : `test_relief.py`. Traduit en français, anglais, allemand et espagnol.

**Gravure en relief : découpe autour du relief (rectangle ou cercle / ellipse).** Nouveau cadre « Découpe » dans l'onglet : case « Découper autour du relief », forme (rectangle de la taille du relief, ou cercle / ellipse inscrit, un cercle si la taille est carrée) et marge en mm. La découpe est ajoutée à la fin du G-Code, après toutes les couches gravées (la pièce ne bouge plus quand elle est coupée), avec les réglages du premier calque de découpe : vitesse, puissance, passes, compensation du kerf, ponts de maintien, arcs d'entrée. Sans calque de découpe, ou si le contour sort du plateau, la génération s'arrête avec un message. Code : `gcode/relief.py` (`relief_cut_polygon`, paramètre `cut`), `models/relief.py`, `controllers/job.py`, `controllers/workers.py`, `ui/tabs/relief/tab.py`, `i18n/texts/relief.py`. Tests : `test_relief.py`.

**Gravure en relief : matrice de test « Relief affiné ».** Deuxième temps de la matrice de test en relief : la case « Relief affiné (autour d'un réglage) » demande la vitesse et la puissance trouvées avec la première matrice, l'écart de chacune (± %) et la largeur d'une bande de passes (mm). La grille se resserre autour de ce réglage et chaque case est large (paliers x largeur de bande), pour que chaque bande, de 1 à N passes, se mesure facilement à la jauge. Le clic sur une case reprend toujours sa vitesse et sa puissance. Code : `gcode/test_matrix.py` (cases rectangulaires), `ui/settings/test_matrix/page.py`. Tests : `test_relief.py`. Traduit en français, anglais, allemand et espagnol.

**Gravure en relief : le sens des lignes s'inverse à chaque passe.** Les lignes d'une passe vont déjà tour à tour de gauche à droite puis de droite à gauche ; mais chaque passe repartait du même côté, donc les mêmes lignes étaient brûlées dans le même sens à chaque passe, ce qui marque la matière. Maintenant chaque passe repart de l'autre côté (réglage par défaut « Sens inversé à chaque passe »). Nouveau réglage « Sens des lignes » pour choisir : sens inversé à chaque passe, toujours le même, alterné 0° / 90° (hachures croisées) ou tournant 0° / 45° / 90° / 135° (les sens inclinés sont plus longs à graver). Code : `gcode/raster.py` (`reverse`), `gcode/relief.py` (`HATCH_MODES`), `controllers/workers.py`, `controllers/job.py`, `ui/tabs/relief/tab.py`. Tests : `test_relief.py`. Traduit en français, anglais, allemand et espagnol.

**Gravure en relief : temps estimé dans l'onglet.** Le résumé sous les réglages donne, avec le nombre de passes, le temps de gravure estimé avant de générer (longueur gravée et surbalayage de chaque passe, sans les accélérations ni la découpe) ; le temps exact reste celui du G-Code généré. Code : `gcode/relief.py` (`relief_estimate`), `controllers/relief.py`, `ui/tabs/relief/tab.py`. Tests : `test_relief.py`. Traduit en français, anglais, allemand et espagnol.

**Retouches de tracé et booléens plus complets.** Clic droit > *Tracé* : simplifier (Ctrl + L), lisser, inverser le sens, fermer les trous entre des bouts presque joints (un DXF importé trait par trait devient un contour fermé), contour du trait. Le bouton *Point de départ* de la barre des nœuds choisit où le laser entre dans un contour, et *Décaler le contour* fait plusieurs copies d'un coup. Côté booléens : aperçu du résultat au survol des boutons, *Percer avec l'objet du dessus*, *Couper avec le trait*, remplissage d'une région fermée par des traits qui se croisent (outil Modifier > *Remplir une région*), et un double-clic sur un groupe l'ouvre pour modifier ses objets (Échap le referme).

**Dissoudre ou diviser un segment.** En édition des nœuds, le clic droit sur un segment le choisit et propose, en plus de Supprimer (toujours la touche Suppr) : Dissoudre, qui retire ses deux nœuds sans ouvrir le contour, et Diviser, qui ajoute des nœuds à intervalles réguliers ; la molette en règle le nombre, Entrée valide et Échap annule.
Code : `ui/vector_editor/tools/node_edit.py`, `ui/vector_editor/canvas.py`, `ui/vector_editor/context_menu.py`. Tests : `test_canvas_tools.py`.

**Segments en édition des nœuds.** Un clic sur le trait entre deux nœuds choisit ce segment avec ses deux nœuds (Maj + clic : plusieurs) ; il s'épaissit en bleu. Le glisser le déplace, et Suppr ou clic droit › Supprimer le segment le retire : un contour fermé s'ouvre à cet endroit, un tracé ouvert s'y coupe en deux. Les boutons droite / courbe de la barre des nœuds s'appliquent aussi au segment choisi.
Code : `vector/bezier_nodes.py`, `ui/vector_editor/tools/node_edit.py`. Tests : `test_bezier_nodes.py`, `test_canvas_tools.py`.

**Sélection et ordre plus rapides.** Le cadre de sélection tiré vers la droite choisit les objets entièrement dedans, tiré vers la gauche ceux qu'il touche (deux couleurs, comme dans les logiciels de CAO). Alt + glisser dans le vide trace un lasso. Tab passe d'un objet au suivant. Clic droit › Sélectionner : objets de même calque, type ou taille, inverser (Ctrl + I), tracés ouverts. Ordre d'empilement au clavier (Origine, Fin, Page préc., Page suiv.), collage sur place (Ctrl + Maj + V), alignement au clavier (Ctrl + Alt + flèches, Ctrl + Alt + C).

**Largeur et hauteur de n'importe quelle sélection dans l'éditeur vectoriel, avec « conserver le ratio ».** Le panneau des propriétés n'affichait la largeur et la hauteur que pour une forme dessinée (rectangle, ellipse…). Il les affiche maintenant pour tout objet (tracé importé, texte, image, groupe) et pour plusieurs objets à la fois, et on les modifie au clavier : l'ensemble change de taille, coin bas-gauche fixe, positions relatives gardées. Un bouton chaîne à droite des deux valeurs conserve le ratio : la hauteur suit la largeur, et inversement ; avec un texte sur un cercle ou le long d'un tracé dans la sélection, il reste coché (un tel texte ne s'étire pas en largeur). Une forme seule garde sa taille propre et son point d'ancrage, comme avant. Une modification s'annule en une fois (Ctrl+Z). Code : `ui/vector_editor/properties_panel.py`, `ui/vector_editor/tab.py`, `controllers/vector_editor.py` (`resize_selection`) ; icônes Breeze `edit-link` et `remove-link` ajoutées au pack embarqué (chaîne fermée ou barrée selon l'état du bouton). Tests : `test_vector_editor_controller.py`, `test_vector_groups.py`. Traduit en français, anglais, allemand et espagnol.

**Réglages d'un texte dans le panneau des propriétés.** Un texte sélectionné montre, sous sa position, son texte, sa police, gras et italique, sa taille, l'espacement des lettres et son étirement horizontal (en %), modifiables sans ouvrir sa fenêtre et appliqués à chaque frappe : le canevas, la description, la largeur et la hauteur suivent ; à l'inverse, changer la hauteur d'un texte (ou sa largeur avec le ratio conservé) change sa taille de police, et changer sa largeur sans le ratio l'étire horizontalement (lettres plus larges ou plus étroites, même hauteur ; nouveau réglage `stretch_x` du texte, 100 % pour les projets existants). Un texte sur un cercle ou le long d'un tracé ne s'étire pas. Toute la saisie du texte (jusqu'à Entrée ou la sortie du champ) s'annule en une fois (Ctrl+Z), comme les chiffres tapés à la suite dans un même champ ; un texte vidé est refusé. La disposition (arc, texte sur un tracé) et les préréglages restent dans la fenêtre Texte (double-clic). Code : `ui/vector_editor/properties_panel.py`, `ui/vector_editor/tab.py`, `controllers/vector_editor.py` (`set_text_properties`). Tests : `test_vector_editor_controller.py`, `test_vector_groups.py`, `test_text_stretch.py`.

**Texte variable, pochoirs, détails trop fins.** Un texte peut contenir `{date}`, `{heure}`, `{annee}` ou `{n}` (numéro de l'exemplaire dans *Dupliquer en série*), remplacés au dessin et à la gravure. Le clic droit pose des **ponts de pochoir** qui retiennent l'intérieur des lettres fermées. La vue laser signale les détails plus fins que le spot du laser.

**Transformations plus précises.** Le cadre de transformation a un point d'ancrage à glisser (centre de rotation et d'Alt), incline la sélection avec Ctrl sur le milieu d'un côté, et accepte une valeur tapée pendant le geste (« 55 », « 30° », puis Entrée). Nouveau : **Transformer…** (Ctrl+Maj+M) pour déplacer, mettre à l'échelle, tourner et incliner avec des valeurs, en plusieurs copies si besoin, et **Mettre à l'échelle d'après la mesure** pour remettre un plan importé à la bonne cote.

**Décaler le contour et Réseau circulaire dans l'éditeur vectoriel.** « Décaler le contour… » ajoute le contour décalé (positif : vers l'extérieur, négatif : vers l'intérieur ; les trous vont dans l'autre sens). « Réseau circulaire… » copie la sélection sur un cercle (nombre, rayon, arc, copies qui tournent ou non). Barre d'édition et clic droit.
Code : `vector/kerf.py` (`offset_contours`), `vector/path_ops.py`, `vector/circular_array.py`, `vector/circular_apply.py`. Tests : `test_circular_array.py`.

**Vitesse de connexion au choix.** À côté du port du graveur, une liste propose les vitesses courantes (9600 à 921600 bauds, 115200 par défaut), et accepte une autre valeur tapée au clavier. La dernière vitesse qui a permis de se connecter est retenue.
Code : `laser_common/grbl/ports.py`, `ui/machine/connection/panel.py`, `controllers/engraver.py`. Tests : `test_grbl_connect_handshake.py`, `test_engraver_controller.py`.

**Vue laser, texte tapé sur le canevas et ponts à la souris.** La case « Vue laser » montre sur le dessin le trait que suivra la machine (kerf compris, ouvert aux ponts), l'ordre et le sens de découpe, et cerne de rouge les problèmes : objet hors du plateau, tracé ouvert sur un remplissage, objet en double, contours de découpe croisés. L'outil Texte (T) s'utilise directement sur le canevas : un clic, on tape, Entrée. L'outil Modifier gagne un mode « Pont de maintien » : un clic pose un pont sur un contour, un glisser le déplace, un clic le retire.

### Modifié
**Une seule fenêtre « À propos et soutien » dans le menu Aide.** Les entrées À propos, Support, Rejoindre la communauté WhatsApp et Buy me a coffee sont réunies : la fenêtre présente le logiciel (bannière, version, licence), puis trois cartes pour écrire au support (bouton e-mail et copie de l'adresse), rejoindre la communauté WhatsApp (QR code et lien) et offrir un café sur ko-fi. Le menu Aide passe de sept entrées à quatre.
Code : `ui/about/dialog.py`. Tests : `test_about_dialog.py`.

**Barre d'outils de l'éditeur réordonnée.** D'abord les outils qui agissent sur le dessin (Sélection, Nœuds, Croquis), puis, après un séparateur, ceux qui ajoutent (Texte, puis les formes).
Code : `ui/vector_editor/tab.py`. Tests : `test_vector_editor_tab.py`.

**La bibliothèque s'ouvre tout de suite.** Avant, la fenêtre n'apparaissait qu'après le calcul de toutes les vignettes (environ une seconde, plus sur un ordinateur lent, la première fois). Maintenant elle s'ouvre aussitôt et les vignettes arrivent l'une après l'autre ; elles sont en plus gardées sur disque (dossier `library-thumbnails` des données de l'utilisateur), donc aux lancements suivants elles sont déjà là. Une vignette n'est recalculée que si le fichier SVG du modèle change.
Code : `laser_studio_plugins/tools/library/dialog.py`. Tests : `test_library.py`.

**La bibliothèque est prête dès son ouverture.** Ses vignettes sont calculées en arrière-plan quelques secondes après le démarrage de l'application : la fenêtre s'ouvre ensuite sans attendre, même quand la bibliothèque grossit. Les boutons du bas de la fenêtre des outils ne touchent plus la poignée de redimensionnement.

**Le bouton Croquis est un interrupteur.** Dans la barre de gauche de l'éditeur vectoriel, un clic ouvre un croquis vide, un second clic en sort. Le bouton reste enfoncé tant qu'un croquis est ouvert, quelle que soit la façon d'y être entré (double-clic, « Rendre paramétrique ») : on voit d'un coup d'œil si l'on est en mode croquis.

**Un clic droit plus court, selon ce qui est cliqué.** Sur un objet, le menu ne montre que ce qui s'applique à lui, et range les entrées moins courantes en sous-menus (Tracé, Transformer, Ordre, Dupliquer ; Diviser et Percer dans Combiner). Dans le vide, il propose d'ajouter une forme ou un guide. En édition des nœuds, il ne montre que les actions du nœud ou du segment cliqué, qu'il choisit.
Code : `ui/vector_editor/context_menu.py`, `ui/vector_editor/canvas.py`, `ui/vector_editor/tools/node_edit.py`. Tests : `test_canvas_groups_and_menu.py`, `test_canvas_tools.py`.

**Double-clic sur un tracé : édition des nœuds.** Dans l'éditeur vectoriel, un double-clic sur un tracé (SVG importé, image vectorisée, forme ou texte déjà convertis en tracé) passe directement en édition de ses nœuds, au lieu d'ouvrir la fenêtre des propriétés SVG ; un message rappelle les gestes (glisser un point, double-clic sur un trait pour en ajouter, Suppr pour en retirer). **Entrée** termine l'édition, comme **Échap**. Comme dans Inkscape, un bouton **Nœuds** rejoint la flèche **Sélection** en tête de la barre d'outils du canevas : il passe le tracé sélectionné en édition de ses nœuds, ou attend qu'on clique sur un tracé ; la flèche en ressort ; il reste coché pendant toute l'édition, quelle que soit la façon d'y être entré. Les propriétés du tracé restent dans **Modifier** (barre d'édition, clic droit). Un double-clic sur un texte ouvre toujours sa fenêtre Texte, sur une forme sa fenêtre Forme : une forme n'est pas convertie en tracé sans le demander. Code : `controllers/vector_editor.py` (`edit_object`), `ui/vector_editor/canvas.py`. Tests : `test_vector_editor_controller.py`. Traduit en français, anglais, allemand et espagnol.

**Nouvel en-tête : le nom du projet et les étapes en boutons.** En haut de la fenêtre, au-dessus de la barre d'outils, le badge LSP, le nom du projet, modifiable d'un clic (il est proposé à l'enregistrement et gardé dans le projet), et dessous le fichier et la taille du plateau. Les onglets laissent la place à des boutons « Préparer », « Configurer », « Graver » ; un outil ouvert depuis le menu Outils (relief, vectorisation, séparation) ou le suivi d'une gravure ajoute son bouton, avec une croix pour le fermer. Le panneau du bas (Graveur, Console G-Code, File d'attente) n'apparaît plus que sous « Graver », déplié par défaut ; Ctrl+J, la pastille du graveur ou une alarme y ramènent. La barre d'outils de l'éditeur devient une colonne fixe à gauche du canevas, l'outil choisi surligné. Code : `ui/app/header.py`, `ui/app/tabs.py` (`bind_header`), `ui/app/theme.py`, `controllers/project.py`, `ui/vector_editor/tab.py`. Tests : `test_job_follow.py`, `test_main_window.py`, `test_controllers.py`. Traduit en français, anglais, allemand et espagnol.

**Ctrl + S enregistre sans question.** Un projet déjà enregistré est réécrit à la place de son fichier, sous le nom tapé en haut de la fenêtre : changer ce nom est la façon de renommer le projet (l'ancien fichier reste, et un nom déjà pris demande confirmation). La boîte d'enregistrement s'ouvre pour un projet jamais enregistré, ou par Entrée dans le nom du projet.
Code : `controllers/project.py`, `ui/app/main_window.py`. Tests : `test_controllers.py`.

**Les projets ont leur extension : .lsp.** Fichier › Enregistrer propose un fichier .lsp, et l'ajoute si le nom est tapé sans extension. Fichier › Ouvrir montre les projets .lsp et les anciens .json, qui s'ouvrent toujours ; à leur prochain enregistrement, un .lsp du même nom est proposé à côté, sans toucher à l'ancien fichier. Un projet .lsp glissé sur la fenêtre s'ouvre directement, et un double-clic sur un .lsp ouvre Laser Studio Pro avec ce projet : le type de fichier est déclaré par les paquets Linux (RPM, deb, AppImage), l'installateur Windows et l'application macOS, avec l'icône du logiciel.
Code : `controllers/project.py`, `ui/app/main_window.py`, `ui/app/file_open.py`, `packaging/`. Tests : `test_controllers.py`, `test_file_open.py`.

**Les formes se dessinent depuis la barre d'outils du canevas.** La fenêtre « + Forme » disparaît : la barre de gauche propose directement **Rectangle**, **Polygone** (nouveau : polygone régulier tracé depuis son centre), **Cercle** et **Ellipse** ; **Ctrl** enfoncé, l'ellipse devient un cercle. Le nombre de côtés d'un polygone se change dans les propriétés, sous la liste des objets, comme sa taille et sa position ; un double-clic sur une forme le rappelle. La ligne n'est plus proposée (le **Trait** la remplace) ; les anciens projets qui en contiennent s'ouvrent toujours. La bibliothèque quitte la barre de gauche (menu **Outils** et accueil du canevas vide) ; **Fond caméra** et **Actualiser l'image caméra** passent au bout de la barre d'icônes de droite. Code : `ui/vector_editor/tab.py`, `ui/vector_editor/tools/drawing.py`, `ui/vector_editor/properties_panel.py`, `controllers/vector_editor.py` (`set_selected_sides`). Tests : `test_canvas_tools.py`, `test_vector_editor_controller.py`, `test_vector_editor_tab.py`. Traduit en français, anglais, allemand et espagnol.

**Éditeur vectoriel : les gravures remplies se voient en gris, et un objet entouré d'une découpe se sélectionne d'un clic.** Avant, un objet répondait au clic sur toute la surface que ferme son tracé : le contour de découpe d'un porte-clés, au-dessus du texte qu'il entoure, attrapait chaque clic sur les lettres, et le texte était presque impossible à sélectionner. Maintenant l'intérieur d'un objet en gravure remplie est grisé (gris moyen translucide, il brûle) et répond au clic ; un objet en découpe, marquage ou perforation ne répond qu'à quelques pixels de son trait, quel que soit le zoom. Le cadre de sélection et la place des objets ne changent pas. Code : `ui/vector_editor/item.py`. Tests : `test_vector_hit_area.py`.

**Édition des nœuds : les courbes restent des courbes.** Avant, l'édition des nœuds découpait chaque courbe en dizaines de petites droites, et l'enregistrement du projet faisait de même : une courbe rouverte n'en était plus une, et une ellipse montrait des dizaines de points. Maintenant le mode nœuds montre les vrais nœuds d'un tracé (quatre pour une ellipse, quelques-uns par lettre d'un texte converti) ; glisser un nœud déplace aussi ses poignées de courbe, et un double-clic sur une courbe y ajoute un nœud sans la déformer. Le projet enregistre les courbes telles quelles ; un projet enregistré avant se rouvre comme avant, et un projet enregistré maintenant s'ouvre encore dans les versions précédentes (courbes aplaties). Première étape vers les poignées de courbe à glisser, comme dans Inkscape. Code : `vector/bezier_nodes.py`, `vector/bezier_path.py`, `ui/vector_editor/tools/node_edit.py`, `models/vector_objects.py`. Tests : `test_bezier_nodes.py`, `test_canvas_tools.py`.

**Les onglets suivent les étapes du travail : « Préparer », « Configurer », « Graver ».** L'onglet « Graver une image » disparaît : les images s'importent dans l'éditeur (ancien « Graver une image vectorielle », devenu « Préparer »), avec les mêmes réglages et les mêmes boutons. « Calques » devient « Configurer » et « Visualisation 2D du G-Code » devient « Graver ». « Gravure en relief » s'ouvre maintenant depuis le menu Outils et se ferme par sa croix, comme la vectorisation et la séparation. Le ton à graver de « Séparation couleur / verre » arrive sur le canevas comme une image, avec les réglages du verre (fond noir, négatif, miroir) ; la simulation suit ses réglages. Un ancien projet qui contenait une image la retrouve sur le canevas, avec ses réglages. La puissance et la vitesse d'une image restent celles de son calque ; deux images qui se chevauchent gravent deux fois la zone commune.
Code : `controllers/separation_image.py`, `controllers/separation.py`, `controllers/image_object_actions.py` (`frame`, `legacy_image_object`), `ui/app/main_window.py`, `ui/app/window_state.py`, `ui/app/menu/actions.py`, `ui/tabs/separation/builder.py`, `i18n/texts/app.py`. Tests : `test_separation_image.py`, `test_main_window.py`, `test_settings_windows.py`, `test_resolution_sync.py`.

**L'outil Ligne laisse sa place au Trait.** Il faisait doublon : une ligne se trace maintenant avec le Trait (deux clics, puis Entrée ; Ctrl enfoncé pour la garder horizontale ou verticale). Une ligne ajoutée par + Forme ou par le clic droit › Ajouter une forme est elle aussi créée comme un trait ; + Forme garde la saisie de sa longueur et de sa position. Les lignes des projets existants s'ouvrent comme avant.
Code : `ui/vector_editor/tab.py`, `ui/vector_editor/tools/drawing.py`, `controllers/vector_editor.py`. Tests : `test_canvas_tools.py`, `test_vector_editor_controller.py`.

**Mêmes touches pour tous les outils de l'éditeur vectoriel.** Échap annule ce qui est commencé, puis revient à la sélection, puis désélectionne tout (dans les nœuds : les nœuds choisis, puis la sortie). Entrée valide, Retour arrière ou Ctrl+Z retire le dernier point d'un tracé, le clic droit et le double-clic terminent un trait ou une courbe, Espace maintenu déplace la vue sans lâcher le tracé. Chaque outil a sa lettre : V, N, R, P, C, E, L, B, M, T. Sous le canevas, une ligne dit ce que l'outil attend et quelles touches servent.

**Maj, Alt et Ctrl ont le même sens dans tous les outils.** Maj contraint : un carré, un cercle, des angles par pas de 15° pour les traits, les courbes, la base d'un rectangle et le polygone, un déplacement sur un seul axe ; il remplace Ctrl pour faire un cercle avec l'ellipse et pour tracer droit. Alt dessine l'ellipse depuis son centre, le cercle et le polygone depuis un bord, et laisse une copie quand on déplace des objets. Ctrl coupe l'accroche et la grille le temps du geste. Le polygone suit le curseur (un sommet sous la souris). La grille magnétique place aussi les points des tracés et des formes. Maj + clic ajoute à la sélection comme Ctrl + clic, Maj + molette fait défiler horizontalement. Un simple clic sur un objet n'ajoute plus d'étape d'annulation.

### Corrigé
**La matière choisie dans l'onglet Préparer est de nouveau reprise par l'aperçu 2D.** Choisir « Bois clair » (ou une autre matière fournie) dans les réglages d'une image de l'éditeur vectoriel affiche le même fond de matière dans la visualisation 2D ; seule la liste de l'ancien onglet « Graver une image » y était reliée.
Code : `ui/app/main_window.py`.

**L'aperçu des outils de dessin suit le curseur.** Avec l'outil Ligne, l'aperçu ne bougeait qu'en gardant le bouton enfoncé, et le repère d'accroche aux extrémités ne s'affichait pas au survol : le canevas reçoit maintenant les mouvements de la souris sans bouton.
Code : `ui/vector_editor/canvas.py`. Tests : `test_canvas_tools.py`.

**La bibliothèque s'ouvre plus vite.** La première ouverture prend environ un tiers du temps d'avant, et les suivantes sont immédiates : les vignettes ne sont plus recalculées à chaque fois. La fiche d'un modèle à prénom découpé suit aussi la saisie bien plus vite.

**Un Compagnon allumé après Laser Studio apparaît dans la liste des graveurs.** Avant, les graveuses des Compagnons appairés n'étaient lues qu'au démarrage de Laser Studio : un Compagnon allumé ensuite restait absent de la liste des ports, même avec le bouton d'actualisation, jusqu'au redémarrage de Laser Studio. Maintenant les Compagnons appairés sont relus toutes les 30 secondes et à chaque clic sur le bouton d'actualisation à côté de la liste des ports ; un Compagnon qui ne répond pas à son adresse habituelle est cherché sur le réseau (il a pu changer d'adresse). La liste n'est remise à jour que si quelque chose a changé. Code : `controllers/compagnon.py` (`rediscover`, `watch`), `ui/app/main_window.py`. Tests : `test_compagnon_appairage.py`.

**Connexion au graveur plus sûre, comme LaserGRBL.** Le port s'ouvre sans redémarrer la carte du graveur, GRBL est remis à zéro (Ctrl-X), puis interrogé jusqu'à sa première réponse, 10 secondes au plus, au lieu d'une attente fixe de 2 secondes. Les cartes ESP32 lentes à démarrer (Longer Ray5…) se connectent mieux, et un graveur muet donne un message clair au lieu d'une connexion qui n'en est pas une.
Code : `laser_common/grbl/connection.py`. Tests : `test_grbl_connect_handshake.py`.

**Ce que l'onglet « Graver une image » faisait encore, repris par les images du canevas.** Le test « à partir d'une image » de la matrice de test reprend l'image sélectionnée sur le canevas (ou la seule image du canevas), à sa taille et avec ses réglages ; il ne trouvait plus d'image depuis le retrait de l'onglet. Cocher « Image déjà tramée » sur une image qui n'est pas en noir et blanc prévient de nouveau, dans la barre d'état, qu'elle sera seuillée. Le tramage « par défaut » des outils (porte-clés, dessous de verre, guirlande) devient « Le dernier choisi » : celui choisi en dernier pour une image, comme à l'import. La résolution par défaut des images (matrice de test, relief) suit la focale du laser. Les textes qui renvoyaient à l'onglet retiré sont corrigés, et les avis sur la « planche en une seule image » sont retirés : chaque pièce porte sa propre image.
Code : `controllers/image_object_actions.py` (`matrix_image`, `matrix_settings`, `warn_if_not_binary`, `remembered_algorithm`), `models/image_settings.processing_params`, `plugin_api.raster_algo`, `ui/app/main_window.py`, `ui/app/window_state.py`. Tests : `test_image_objects.py`.

**Import SVG : les courbes restent des courbes.** Un tracé rempli avec la règle « nonzero » (celle par défaut des SVG, donc de la plupart des fichiers Inkscape) était converti en règle pair-impair par Qt, qui aplatissait toutes ses courbes en petits segments droits : un dessin de 1 400 courbes arrivait avec plus de 80 000 nœuds, lourd à éditer et à afficher. Maintenant la conversion n'a lieu que si les deux règles remplissent vraiment une surface différente (contours qui se recouvrent dans le même sens), ce qui est comparé sur une petite image ; sinon le tracé garde ses courbes. Code : `vector/svg_tree_import.py` (`even_odd_equivalent`, `_rules_differ`). Test : `test_svg_tree_import.py`.

**macOS : l'application démarre de nouveau, avec Stencil Studio.** Elle s'arrêtait au lancement, car le moteur web de Qt (PyQt6-WebEngine) n'était pas embarqué dans l'application macOS. Il l'est maintenant, avec Stencil Studio, son détourage par IA, les macros (YAML) et la recherche des Compagnons sur le réseau, comme sous Windows et Linux. Et si le moteur web manque malgré tout, l'application démarre quand même : Stencil Studio s'ouvre alors dans le navigateur.

**Plantage en édition des nœuds ou d'un croquis.** Le dessin des nœuds et celui du croquis changeaient de taille avec le zoom sans le signaler : la vue pouvait ensuite dessiner un élément déjà détruit, et l'application se fermait d'un coup. Leur taille est maintenant recalculée proprement après chaque zoom.
Code : `ui/vector_editor/tools/node_edit.py`, `ui/vector_editor/tools/sketch_edit.py`. Tests : `test_canvas_tools.py`.

**Le plateau remplit l'éditeur vectoriel à l'ouverture.** Il était cadré avant que la fenêtre ait sa taille définitive et restait tout petit au milieu du canevas ; il est maintenant recadré dès le premier affichage.
Code : `ui/vector_editor/canvas.py`. Tests : `test_canvas_parts.py`.

**Préparer : l'aperçu d'une image montre la matière choisie.** Une image sur « Bois clair » apparaît comme du bois gravé (fond brun clair, zones gravées en brun foncé), comme dans la visualisation 2D, au lieu d'un négatif orange sur fond sombre. Une matière sombre (ardoise, acrylique noir…) garde un fond sombre et des zones gravées claires ; sans matière choisie, le fond suit le réglage clair / noir de l'image.
Code : `ui/vector_editor/item.py`, `gcode/raster_objects.py` (`preview_bgra(…, material=)`).

**Préparer : le négatif se voit dans l'aperçu d'une image.** Avec une matière qui passe en négatif (verre peint noir, ardoise, acrylique noir…) ou en cochant « Inverser les couleurs », l'image apparaît inversée par rapport à la photo, comme sur une matière claire ; une matière sombre a ses deux couleurs (fond et gravure) échangées pour que le négatif ne se compense plus avec la brûlure claire.
Code : `ui/vector_editor/item.py`.

**Préparer : les réglages d'une image ne se chevauchent plus.** Quand la hauteur manque (écran à l'échelle agrandie, police plus grande), les lignes Luminosité, Contraste, Gamma, Matière, Algorithme… se superposaient dans le panneau « Propriétés de l'objet sélectionné ». La colonne de droite (liste des objets et propriétés) défile maintenant verticalement et garde la taille de ses réglages.
Code : `ui/vector_editor/tab.py`.

**Matrice de test en relief : les étiquettes de vitesse et de puissance ne s'affichaient pas dans l'aperçu 2D.** Tout le G-Code de la matrice en relief était reconstitué en une seule image tramée (passes additionnées) : les lettres, tracées en traits non horizontaux et d'une seule passe, y étaient écrasées et disparaissaient. Maintenant les étiquettes forment un groupe à part, toujours dessiné en traits (matrice en gravure et en relief). Code : `gcode/preview.py` (`KIND_LABEL`), `ui/tabs/preview_2d/tab.py`. Test : `test_preview_model.py`.

**Gravure en relief : les lignes/mm suivent celles de « Graver une image ».** Avant, le champ de l'onglet n'était repris qu'à la création, puis restait indépendant : la matrice de test en relief (lignes/mm de « Graver une image », donc de la focale du profil machine) et le relief gravé pouvaient avoir deux résolutions différentes. Maintenant le champ est repris automatiquement à chaque changement (focale du profil machine, DPI ou lignes/mm), comme dans la matrice de test, et n'est plus modifiable dans l'onglet. Code : `ui/tabs/relief/builder.py`, `ui/tabs/relief/tab.py`.

**Gravure en relief : l'origine et le décalage X / Y se règlent dans l'onglet.** Le cadre « Position du job sur le plateau » (origine, décalage X, décalage Y) est ajouté sous la taille ; il est lié au placement du job, comme celui de la Visualisation 2D : les deux cadres restent identiques. Code : `ui/tabs/relief/tab.py`, `ui/tabs/relief/builder.py`.

**Les réglages de « Gravure en relief » sont enregistrés dans le projet.** Taille, couches, passes, courbe de profondeur mesurée, découpe autour du relief… reviennent à la réouverture d'un projet ; un ancien projet reprend les valeurs par défaut. L'image source et les lignes/mm (celles du placement) ne sont pas enregistrées.
Code : `models/relief.py`, `ui/app/window_state.py`. Tests : `test_relief.py`.

**Séparation couleur / verre : Annuler ne crée plus une seconde image.** Après un Ctrl+Z, la tonalité suivante créait une nouvelle image « Séparation » sur le canevas au lieu de mettre à jour la première ; elle est maintenant retrouvée. Les mises à jour rapprochées de la tonalité (un curseur glissé dans la Séparation) ne font qu'une étape d'annulation.
Code : `controllers/separation_image.py`. Tests : `test_separation_image.py`.

**Dupliquer en série retrouve le prénom d'un modèle de la bibliothèque.** Le texte rangé dans un groupe (les modèles de la bibliothèque arrivent en groupes « Cut » et « Engrave ») est de nouveau proposé pour la liste des prénoms, au lieu du message « Aucun texte dans la sélection ».

**Plus de trou à la gravure quand un objet se recouvre lui-même.** Des lettres serrées qui se touchent, une étoile tracée d'un seul trait qui se recoupe ou des morceaux joints qui se chevauchent laissaient une zone non gravée là où ils se recouvrent. Les textes sont maintenant soudés d'office, et un tracé se soude par un clic droit > **Souder les parties qui se recouvrent**. Les trous voulus (l'intérieur d'un « o », un anneau) restent vides.

**Temps estimé : les images du canevas comptent pour leur vraie surface.** Le temps affiché avant la gravure compte maintenant, pour chaque image, les lignes réellement balayées (le blanc des bords est sauté, comme à la gravure), avec le surbalayage et l'accélération du graveur. Avant, il ne comptait que l'image de l'ancien onglet « Graver une image ». La résolution du job suit toujours la focale du profil machine. Code : `controllers/job.py`, `gcode/raster_objects.swept_row_lengths`, `models/job_placement.follow_focal`. Tests : `test_time_estimate.py`, `test_main_window.py`.

**Une union garde ses courbes, et le bouton Nœuds agit sur un groupe combiné.** Une opération booléenne (union, différence, intersection, exclusion) remplaçait les courbes par une suite de petits points : passées en édition des nœuds, elles n'avaient plus de poignées. Les courbes des objets sont maintenant retrouvées dans le résultat. Le bouton Nœuds de la barre du canevas, qui ne faisait rien sur un groupe combiné, le change en tracé ; Entrée sur le tracé ou le groupe combiné sélectionné fait de même.
Code : `vector/boolean_ops.py`, `vector/bezier_nodes.py` (`restore_curves`), `controllers/vector_editor.py`. Tests : `test_bezier_nodes.py`, `test_canvas_tools.py`.

**Le zoom à la molette suit la souris dans l'éditeur.** Le point du dessin sous le pointeur reste sous le pointeur pendant le zoom : on recadre en zoomant, au lieu de zoomer sur le milieu de la vue. Les loupes et Ctrl++ / Ctrl+- zooment toujours sur le milieu.
Code : `ui/vector_editor/navigation.py`, `ui/vector_editor/canvas.py`. Tests : `test_canvas_parts.py`.

## [3.0.3] — 2026-12-06

### Modifié
**L'AppImage tourne aussi sous RHEL, Rocky Linux et AlmaLinux 9.** Elle est maintenant construite dans un conteneur Rocky Linux 9 (glibc 2.34) au lieu d'Ubuntu 22.04 (glibc 2.35) ; elle reste compatible avec Ubuntu 22.04+, Debian 12+ et les Fedora récentes. Installation sous RHEL 9 (AppImage ou pip avec Python 3.12) : `README.md`.
**Caméra et Compagnons rejoignent la fenêtre Paramètres.** Les fenêtres *Outils › Caméra…* et *Outils › Laser Studio Compagnon…* deviennent les pages **Caméra** et **Laser Studio Compagnon** de **Fichier › Paramètres**, avec les autres réglages. Caméra : choix de l'appareil, état, feuilles à imprimer, assistants de calibration et d'alignement, image dans l'éditeur vectoriel, comme avant ; les webcams ne sont interrogées qu'au premier affichage de la page ; le bouton Caméra de la barre d'outils (catalogue « Paramètres ») ouvre cette page. Compagnon : Compagnons appairés, recherche sur le réseau (relancée à chaque affichage de la page), vérification de l'empreinte et code d'appairage, comme avant. Les deux entrées disparaissent du menu Outils ; *Outils › Vue caméra en direct…* reste. La fenêtre Paramètres s'ouvre un peu plus grande (1320 px de large, jusqu'à 1000 px de haut) et ne descend plus sous 720 px de haut, pour que ces deux pages tiennent sans ascenseur. Code : `ui/settings/camera_page.py` (`CameraPage`, ex-`ui/dialogs/camera/dialog.py`), `ui/settings/compagnon_page.py` (`CompagnonPage`, ex-`ui/dialogs/compagnon/`), `controllers/window.py` (`SETTINGS_CATEGORIES`, `camera_controller`). Traduit en français, anglais, allemand et espagnol.

**Stencil Studio n'est plus préchargé au démarrage.** Avant, trois secondes après l'ouverture de Laser Studio Pro, Stencil Studio chargeait en arrière-plan ses modules, son modèle d'IA et sa page dans une fenêtre invisible, même chez qui ne l'ouvre jamais (un navigateur intégré caché restait en mémoire). Maintenant tout se charge au premier clic sur *Outils › Stencil Studio* : le message de chargement s'affiche moins d'une seconde sur un PC récent, et les ouvertures suivantes sont immédiates. Le modèle d'IA de détourage se charge au premier détourage. Code : `stencil_studio/controllers/studio.py`, `stencil_studio/ui/dialog.py`, `controllers/window.py`.

**Au premier démarrage, l'interface s'affiche dans la langue du système.** Avant, elle s'ouvrait toujours en français. Maintenant Laser Studio Pro prend la première langue préférée du système qu'il sait afficher (français, anglais, allemand ou espagnol), sous Linux (`LANGUAGE`, `LANG`), Windows et macOS (préférences de langue) ; sinon l'anglais. Une langue déjà choisie dans le menu reste celle qui s'affiche. Code : `i18n/language.py` (`system_language`). Test : `test_system_language.py`.

**Une dépendance de moins : scikit-image.** La vectorisation « ligne centrale » (PNG→SVG) utilise maintenant l'amincissement d'OpenCV (module `ximgproc`), suivi du retrait des marches d'escalier : même tracé qu'avant. En contrepartie, OpenCV s'installe en variante contrib : `opencv-contrib-python-headless` remplace `opencv-python-headless` (`pyproject.toml`, `requirements-*.txt`, macOS). Installation existante : `pip uninstall opencv-python-headless scikit-image` puis `pip install -r requirements-linux.txt` (ou `-windows`). `scipy`, qui n'arrivait qu'avec scikit-image, est désormais écrit dans les fichiers `requirements`. Paquets Fedora et Debian : `python3-opencv` contient déjà ces modules, `python3-skimage` n'est plus demandé (scikit-image n'existe pas dans EPEL 10). Code : `image/vectorize.py` (`_skeletonize`). Test : `test_vectorize_skeleton.py`.

### Corrigé
**Paquet Fedora (Copr) : les tests passent sans zeroconf.** Le test d'appairage du Compagnon dépendait de `zeroconf` (recherche des Compagnons sur le réseau), qui n'est qu'une dépendance facultative du paquet : la construction de la 3.0.2 échouait sur Copr. La recherche est maintenant simulée dans ce test. Test : `test_compagnon_appairage.py`.

**L'exécutable Windows et l'AppImage plantaient au démarrage** (`No module named 'laser_studio_plugins'`) depuis le passage des outils en plugins : le spec PyInstaller partagé ne trouvait pas les plugins à embarquer. Test : `test_bundle_filter.py`.

**Découpe en plusieurs passes : le départ change à chaque passe.** Avant, chaque passe d'un calque de découpe repartait du même point de chaque contour : le départ et l'arrivée (là où la tête accélère, ralentit, et où le contour se referme sur lui-même) recevaient toute l'énergie de toutes les passes, d'où une marque brûlée à cet endroit. Maintenant la passe *k* sur *n* repart de *k/n* du périmètre, ramené au milieu du côté droit où il tombe (jamais dans un coin) ; la première passe garde son départ. Les arcs d'entrée/sortie suivent le nouveau départ (recalculés à chaque passe, avec leur place disponible). Sans effet à une seule passe, sur les tracés ouverts, les tronçons de ponts, le marquage et la perforation. Le G-Code le signale (`; Départ décalé à chaque passe`). Code : `vector/contour.py` (`restart_at`), `vector/lead.py` (`lead_context`, `origins`), `gcode/vector.py`. Tests : `test_cut_lead.py`.

### Ajouté
**Sens de balayage réglable par calque.** Nouvelle colonne « Sens » dans le tableau des calques : la gravure remplie peut être balayée à 0° (horizontal, comme avant), 45°, 90°, 135° ou à n'importe quel angle saisi. Le surbalayage, l'aller/retour et le décalage des lignes retour suivent l'angle ; l'image principale et les images liées aux pièces aussi (les images liées sont tournées avant le tramage). L'aperçu 2D et l'estimation de durée en tiennent compte. À 0°, le G-Code est identique à celui d'avant ; les anciens projets s'ouvrent à 0°. Code : `gcode/scan_frame.py`, `gcode/raster.py`, `gcode/vector.py`, `gcode/preview.py`, `ui/tabs/layers/layer_table.py`. Test : `test_scan_angle.py`. Traduit en français, anglais, allemand et espagnol.

**Choix du tramage dans les générateurs.** Porte-clés, Dessous de verre et Guirlande / Prénom : quand l'image est gravée en raster, une liste « Tramage de l'image » propose le tramage de « Graver une image » (par défaut, comme avant) ou un autre algorithme (Floyd-Steinberg, Jarvis, Stucki, Atkinson, Sierra, Bayer, seuil, niveaux de gris…). Le choix est mémorisé dans les réglages du générateur. Traduit en français, anglais, allemand et espagnol.

**Paquet pour RHEL, CentOS Stream, Rocky Linux et AlmaLinux 10** : le dépôt Copr couvre aussi EPEL 10 (x86_64 et aarch64), avec `python3-pyqtgraph` et `python3-svg-path` qui manquent à EPEL 10. Installation : `README.md`, section « RHEL, CentOS Stream, Rocky Linux et AlmaLinux 10 ». Sans détection du sujet par IA (`onnxruntime` absent d'EPEL 10).

Les générateurs **Dessous de verre** et **Guirlande / Prénom** peuvent maintenant être ajoutés à la barre d'outils (Paramètres › Barre d'outils), comme les autres générateurs, et ont leur bouton sur l'accueil du canevas vide de l'éditeur vectoriel.

**Gravure en relief (diode GRBL).** Nouvel onglet **Gravure en relief**, entre « Gravure image » et « Gravure vectorielle ». Sans axe Z, le relief se grave par couches : l'image en niveaux de gris devient une carte de profondeur (2 à 64 couches, courbe gamma, lissage, inversion) et chaque passe grave les points dont la profondeur atteint la couche k, à vitesse et puissance constantes ; passes par couche réglables, couches vides ignorées, soufflage d'air respecté. L'aperçu 2D additionne les passes. **Matrice de test** : nouveau mode « Relief » (escalier de 2 à 12 paliers) pour mesurer la profondeur par passage ; un clic sur une case reporte vitesse et puissance dans l'onglet. Code : `image/relief.py`, `gcode/relief.py` (purs), `models/relief.py`, `controllers/relief.py`, `ui/tabs/relief/`, `gcode/test_matrix.py`. Test : `test_relief.py`. Traduit en français, anglais, allemand et espagnol. Les réglages du relief ne sont pas encore enregistrés dans le projet.

**Imbrication : vides des lettres, pièces jointives, arêtes communes.** Fenêtres *Imbrication* et *Dupliquer en série* (mode imbrication). (1) **Ranger les petites pièces dans les vides des lettres** : le creux d'une pièce découpée (rond d'un O, ventre d'un D) reçoit les pièces plus petites qui y tiennent, avant la feuille ; seuls les contours d'un calque de DÉCOUPE font des creux (une gravure posée sur la pièce n'en fait jamais) et un creux plus étroit que « Vide minimal » (6 mm par défaut : trou d'accroche d'un porte-clés) reste libre. Activé par défaut ; la précision « Précise » (0,5 mm) laisse entrer des pièces plus justes. (2) **Pièces jointives** : après le rangement, chaque pièce est poussée contre ses voisines (calcul exact sur les contours, pas sur la grille) à « Écart des pièces jointives » près, proposé d'après le kerf du calque de découpe ; les pièces rangées dans un creux, et celles qui en reçoivent, ne bougent pas. (3) **Couper une seule fois les arêtes communes** (nouveau réglage du projet, aussi dans *Configuration GRBL*, comme « pièce par pièce ») : une arête que deux contours de découpe partagent n'est coupée qu'une fois, après la compensation du kerf ; le premier contour garde son tracé fermé, les suivants deviennent des tracés ouverts (donc sans ponts ni arcs d'entrée), et le G-Code le signale (`; Arêtes communes coupées une seule fois`). Sans effet pièce par pièce. Marche aussi pour un puzzle ou un pavage. Avec un kerf, mettre l'écart des pièces jointives au kerf : les deux traits de coupe se confondent et chaque pièce garde ses cotes. Code : `vector/nesting.py` (creux, `_compact`), `vector/merge_edges.py` (pur), `vector/nesting_apply.py`, `vector/serial_apply.py`, `controllers/layout.py`, `gcode/vector.py`. Tests : `test_nesting_voids_touch.py`, `test_merge_edges.py`. Traduit en français, anglais, allemand et espagnol.

**Publipostage : importer une liste de prénoms depuis un CSV.** Bouton **Importer un CSV…** sous la zone « un prénom par ligne » de *Dupliquer en série* (donc depuis n'importe quel modèle de l'éditeur : sélection, bibliothèque, générateur déjà posé) et des générateurs **Porte-clés**, **Dessous de verre** et **Boule de Noël**. Fichier Excel / LibreOffice / Google Sheets / texte, séparé par `;` `,` tabulation ou `|`, en UTF-8 (avec ou sans BOM) ou Windows-1252 ; en-tête détecté (« Prénom », « Name »…), choix de la colonne, aperçu, retrait des doublons (casse et accents ignorés), limite de 500 pièces annoncée. Une pièce par prénom. Code : `vector/csv_names.py` (pur), `ui/widgets/csv_import.py`. Test : `test_csv_names.py`. Traduit en français, anglais, allemand et espagnol.
**Exporter le dessin vectoriel en SVG ou en DXF** (Fichier › Exporter le dessin vectoriel). Le dessin de l'éditeur sort tel qu'il serait gravé : un calque par calque de LSP (nom et couleur conservés), en mm, aux dimensions du plateau. SVG : fichier SVG 1.1 standard, titré du nom du fichier, un groupe par calque (calques Inkscape), courbes de Bézier et texte conservés, gravure remplie en pair-impair (les trous restent des trous), découpe et marquage en traits fins de 0,1 mm ; le fichier se réimporte dans LSP sur les bons calques (noir = gravure, rouge = découpe, vert = marquage : la couleur d'un calque que l'import ne relirait pas comme tel, comme le bleu de la gravure, sort dans la couleur conventionnelle de son mode). DXF : format R12, le plus largement lu (LightBurn, LibreCAD, QCAD, Inkscape, AutoCAD), un POLYLINE par tracé, courbes aplaties à 0,01 mm. Les objets sur le calque « Ignoré » et ceux d'un calque désactivé ne sont pas exportés ; les images gravées (raster) non plus, et l'utilisateur en est prévenu. Code : `vector/export.py` (sans Qt), `controllers/vector_export.py`. Traduit en français, anglais, allemand et espagnol.

**Images raster liées à leurs pièces** (nouvel objet « Image gravée », `RasterObject`). Une image raster n'est plus unique et fixe dans « Graver une image » : elle est liée à son groupe vectoriel, donc elle se déplace, pivote, se retourne et s'imbrique avec sa pièce (elle ne compte pas dans le contour : les lettres s'imbriquent comme avant). Chaque image est gravée par le moteur raster existant (balayage, surbalayage, aller/retour, niveaux de gris ou tramage), à sa place et avec la rotation de la pièce : elle est rééchantillonnée sur la grille de gravure puis tramée (algorithme de « Graver une image » ou propre à l'objet), sans jamais déborder de la pièce. Elle est enregistrée dans le projet (PNG), visible dans l'éditeur (ce qui brûle, dans la couleur de gravure), comptée dans l'estimation de durée et dans le contrôle de surbalayage. La guirlande / prénom en raster crée une image par lettre ; le porte-clés et le dessous de verre (pièce seule, lot ou planche) donnent à chaque pièce sa part de l'image, liée à sa plaque avec son texte : on peut déplacer ou tourner une pièce de la planche, l'image la suit (porte-clés 2 couches ou lettres à coller : l'image suit la plaque du fond). Les anciens contrôles de décalage de l'image fixe disparaissent. Code : `models/vector_objects.py` (RasterObject), `gcode/raster_objects.py` (pur), `vector/layer_data.py` (extraction), `vector/garland_raster.py` (découpe par pièce).

## [3.0.2] — 2026-12-04

### Ajouté
**Graveuses en parallèle** : « Envoyer au laser » ouvre un onglet de suivi pour la gravure (aperçu 2D, progression, pause, reprise, arrêt, arrêt d'urgence) et libère le panneau Graveur : on prépare le job suivant et on le lance sur une autre graveuse, sans limite de nombre ni de Compagnons. Une graveuse dont l'onglet est ouvert est grisée dans la liste des ports. Au démarrage, chaque gravure en cours sur un Compagnon (lancée avant la fermeture de Laser Studio, depuis un autre poste ou depuis la page web) rouvre son onglet, avec les lignes déjà gravées. L'arrêt d'urgence de la barre d'outils (F9) arrête toutes les gravures. Graveur USB : la liaison passe à l'onglet sans rouvrir le port, et revient au panneau à la fin avec le point de reprise.

Générateur **Dessous de verre** (Outils) : rond ou carré à coins arrondis, bordure lisse, dentelle, engrenage ou vague, trou de suspension au choix ; texte, image ou les deux, gravés en vectoriel ou en raster ; aperçu 2D et 3D ; planche de plusieurs dessous de verre (un par ligne de texte), rangée sur le plateau.

**Graver et découper pièce par pièce** : nouvelle case dans la fenêtre **Dupliquer en série** et dans *Configuration GRBL*. Chaque pièce (un contour découpé et tout ce qu'il contient : trous, gravures, textes) est gravée puis découpée avant de passer à la suivante, de bas en haut, au lieu de graver toute la plaque avant la première découpe : une interruption ne fait plus perdre que la pièce en cours. Le choix est enregistré dans le projet et retrouvé à sa réouverture (décoché pour un ancien projet). Traduit en français, anglais, allemand et espagnol.

Bouton **Centre de la gravure** (actions du job, icône d'un point blanc dans un rond) : le laser s'allume à la puissance du cadrage (0,5 % par défaut), immobile au centre de la gravure et de la découpe, en X et en Y, pour repérer ce centre sur la pièce (le milieu d'une médaille ronde, par exemple). Il s'éteint au bout de 30 s au plus, ou d'un second clic. Sur une graveuse d'un Compagnon, c'est le Compagnon qui l'éteint (nouvelle route `POST /api/1/machines/{m}/point`, et `point/off`). Traduit en français, anglais, allemand et espagnol.

Générateur **Guirlande / Prénom** (Outils › Guirlande / Prénom…). Mode *guirlande* : un texte sur une ou plusieurs lignes, chaque lettre est une pièce avec 1 ou 2 trous d'accroche alignés sur la ficelle (oreille ronde reliée à la lettre, trous toujours à la même hauteur par ligne). Mode *prénom à poser* : mot d'une seule pièce ou lettres séparées, sur une embase encochée à l'épaisseur du contreplaqué (+ jeu) qui reçoit des pieds en croix, ou sur un socle plat à fentes (tenons). Dessin dans les lettres : étoiles, points, cœurs, flocons ou fichier SVG, un par lettre ou en semis, gravé ou découpé (ajouré). Points et accents (i, ë…) reliés à leur lettre. Trous d'accroche au choix : *oreille* au-dessus de la lettre (ficelle) ou *trou percé dans la lettre* pour relier les lettres entre elles (placé dans la matière, avec un avertissement si une lettre est trop fine). Le dessin peut aussi être une **image** (photo, logo, dessin), tracée comme pour les porte-clés. Disposition **« Recouvre la lettre »** pour une image ou un SVG : le dessin remplit la lettre (ou toute la ligne), s'agrandit de 10 à 1000 % et ce qui dépasse est coupé au bord de la lettre ; décalage X / Y réglable ; toujours gravé, en vectoriel ou en **raster** : en raster, l'image (niveaux de gris, blanche hors des lettres et de leurs trous) est chargée dans « Graver une image » pour être tramée avec la matière et l'algorithme choisis, et la découpe est calée dessus. Prénom à poser : nouveau socle **« Encoche sous chaque lettre »** (sans barre) : chaque lettre a sa ou ses encoches au bas, posées là où il y a de la matière (jambages d'un A ou d'un H), et ses pieds en croix ; pieds et socles plats rangés serrés sous le texte, sans dépasser sa largeur. Socle plat : option **Barre sous les lettres** (décochée : le tenon part directement de la lettre, sans barre ; lettres séparées). Aperçu : l'image raster en **filigrane** (corrigé : il restait vide en mode raster) sur les lettres, et un onglet **3D** (pièces à plat, image visible). Porte-clés et dessous de verre gravés en **raster** : l'image est maintenant visible dans l'aperçu 3D (posée sur le dessus de la plaque). Les fenêtres de générateurs passent en **plein écran** (bouton ou F11) et leur colonne de réglages n'est plus coupée. Code dans `vector/garland_layout.py` (géométrie pure, testée) et `vector/garland_generator.py` (Qt) et `vector/garland_raster.py` (image raster, pure).

**Laser Studio Compagnon** : nouvelle fenêtre **Outils › Laser Studio Compagnon…** pour appairer Laser Studio à un Compagnon, le petit ordinateur (Raspberry Pi…) branché au graveur qui recevra les gravures par le réseau et les fera lui-même. Les Compagnons du réseau local sont trouvés automatiquement (sinon, on saisit leur adresse) ; l'empreinte du certificat est affichée pour être comparée à celle du Compagnon, puis le code à 6 chiffres donné par `sudo laser-compagnon pair` termine l'appairage. Laser Studio vérifie ensuite le certificat à chaque connexion. Les graveuses branchées au Compagnon apparaissent ensuite dans la liste des ports (« Compagnon Atelier / Phecda ») et se pilotent comme un graveur USB : position en direct, déplacements, prise d'origine, cadrage rectangulaire, pause, arrêt d'urgence. « Envoyer au laser » transmet le G-code au Compagnon, qui grave lui-même : on peut fermer Laser Studio pendant la gravure. En se reconnectant à une graveuse qui grave (depuis ce poste ou un autre), Laser Studio retrouve la gravure : son G-Code, téléchargé depuis le Compagnon, s'affiche dans l'aperçu 2D avec ce qui est déjà gravé, puis l'avancement, la pause, l'arrêt et la fin sont suivis comme pour une gravure lancée d'ici. **Gravures en parallèle** : « Envoyer au laser » sur une graveuse d'un Compagnon ouvre un onglet de suivi pour cette gravure (aperçu 2D du G-Code avec la tête et les traits déjà gravés, progression, pause, reprise, arrêt, arrêt d'urgence), et le panneau Graveur se libère pour préparer et lancer le job suivant sur une autre graveuse, du même Compagnon ou d'un autre, sans limite de nombre. Une graveuse dont l'onglet est ouvert est grisée dans la liste des ports ; fermer l'onglet d'une gravure pas finie demande confirmation (elle continue sur le Compagnon). L'arrêt d'urgence de la barre d'outils (F9) arrête toutes les gravures suivies. Un graveur USB a aussi son onglet de suivi : il reçoit la liaison série déjà ouverte (l'origine est gardée), l'onglet ne se ferme qu'une fois la gravure finie ou arrêtée, puis le graveur revient connecté dans le panneau, prêt à reprendre une gravure interrompue. Au démarrage, chaque gravure déjà en cours sur un Compagnon rouvre son onglet de suivi ; se connecter à une graveuse qui grave ouvre aussi l'onglet de sa gravure. Nouvel onglet **Compagnon** dans le panneau du bas : fichiers présents sur le Compagnon (colonne « Aperçu » avec la miniature de l'aperçu 2D, date, dimensions, lignes, durée estimée ; « Envoyer au laser » joint lui aussi la miniature et la durée estimée), envoi du G-Code actuel **sans le graver** (« Envoyer le G-Code actuel » : nom demandé, durée estimée et miniature de l'aperçu 2D jointes), gravure directe d'un fichier sur une de ses machines (après confirmation), renommage (bouton « Renommer… » ou double-clic), suppression, historique des gravures et reprise d'une gravure interrompue. Caméras du Compagnon : elles apparaissent dans **Outils › Caméra…** (« Compagnon Atelier / Webcam ») et s'utilisent comme une webcam du poste, avec la calibration de l'objectif, l'alignement sur le plateau et le fond caméra de l'éditeur vectoriel ; côté Compagnon, photo et flux vidéo MJPEG, capture seulement quand quelqu'un regarde. Cadrage au plus près des pièces (permis à tout poste appairé), console, macros, lecture et écriture des réglages GRBL passent aussi par le Compagnon (console, macros et réglages réservés aux postes appairés en administrateur, `laser-compagnon pair --admin`). Un graveur en pause hors gravure (état « Hold », par exemple dès la connexion) en sort par « Reprendre » (page web, Laser Studio, `POST /api/1/machines/{m}/resume`) ; ses réglages GRBL, refusés par GRBL pendant la pause, sont lus ensuite (avant, `$H` restait dans la gravure d'une machine sans prise d'origine et la faisait échouer). Page web du Compagnon : macros (confirmation si elles allument le laser), console et état du système (disque, température) pour l'administrateur. Côté Compagnon : la **mise en veille du PC** (et la fermeture du capot d'un portable) est bloquée pendant une gravure, qu'elle coupait net (règle polkit installée par le paquet) ; journal tournant dans `/var/lib/laser-compagnon/logs`, archive des journaux (`GET /api/1/logs`) et mise à jour du paquet refusée pendant une gravure. Traduit en français, anglais, allemand et espagnol.

**Vue caméra en direct** : nouvelle fenêtre **Outils › Vue caméra en direct…** (aussi disponible dans la barre d'outils) qui affiche en continu l'image de la caméra choisie dans Outils › Caméra…, webcam du poste ou caméra d'un Compagnon. Fenêtre à part, redimensionnable, qu'on peut garder ouverte pendant la gravure ; correction de la déformation de l'objectif si elle est calibrée ; taille et images par seconde affichées ; caméra allumée seulement tant que la fenêtre est ouverte. Traduit en français, anglais, allemand et espagnol.

### Modifié
Les générateurs (guirlande, porte-clés, dessous de verre, boule de Noël) utilisent la police **Rubik** par défaut, fournie avec Laser Studio, au lieu de « Sans Serif », remplacée par une police différente sur chaque système : une même pièce sort maintenant pareille partout. Rubik Regular est ajoutée à côté du Rubik Bold, pour que la case « Gras » change vraiment la pièce. Les polices fournies sont chargées avant tout affichage, pour ne plus laisser passer devant une police du système du même nom. Les réglages déjà enregistrés gardent leur police.

### Corrigé
Après **« Placer l'origine ici »** (G92 X0 Y0, anciennement « Zéro de travail »), le point rouge de la tête sur l'aperçu 2D revient en 0:0, comme la position affichée sous le pilotage : la position machine renvoyée par GRBL (MPos) est maintenant corrigée du décalage d'origine (WCO). « Aller au zéro » devient « Aller à l'origine ». Traduit en français, anglais, allemand et espagnol.

Dessous de verre : la **gravure vectorielle d'une image** ne produisait rien (le résultat de la vectorisation était passé tel quel au lieu de son texte SVG, l'erreur était avalée) ; elle suit maintenant les proportions de l'image (plus de déformation, même taille que le raster), est rognée par la découpe et le trou, et la vectorisation est gardée en mémoire (bouger ou zoomer l'image ne la refait plus). Le mode « ligne centrale » est vraiment ignoré, et le transparent d'un PNG détouré est traité comme du blanc en raster d'une pièce seule comme sur la planche.

Dessous de verre : les **bordures décoratives d'un carré arrondi** (dentelle, engrenage, vague, perlé) sont réparties sur tout le périmètre, côtés droits compris, et non plus entassées dans les quatre coins ; les dents d'engrenage sont exactement moitié-moitié ; un coin de rayon 0 ne produit plus de points en double.

Dessous de verre : « tout garder dedans » tient compte de la forme (cercle, coins arrondis) et du décalage de l'image ; le trou en bord ne dépend plus de la profondeur de bordure quand la bordure est lisse ; un lot (un dessous par prénom) est rangé comme une planche, avec l'écart choisi et les dimensions du plateau, et ses pièces sont en ordre de lecture ; une planche déjà rangée n'est plus rangée une seconde fois à la pose (images raster mal alignées sur les pièces tournées) ; l'aperçu raster d'un lot montre bien chaque pièce ; la résolution du raster d'une pièce seule est bornée comme celle de la planche (plus de risque de saturer la mémoire avec une grande image) ; les copies d'une planche sont comptées avant d'être créées ; les images composées temporaires sont supprimées à la fermeture.

Dessous de verre : avertissements affichés (sous l'aperçu et après la pose) quand le texte dépasse de la pièce ou touche le trou, quand la vectorisation échoue ou que la gravure ne peut pas être rognée ; l'étiquette « Aperçu » n'affichait que sa clé ; le texte de débogage en français de la boîte d'alignement est retiré ; le mode de gravure choisi n'est plus écrasé en passant de l'image à texte + image ; « Réinitialiser » remet aussi la police, les exemplaires et l'écart. Réglages sans effet retirés (inversion, source du masque, seuil, lissage, remplissage) avec leurs textes. Traduit en français, anglais, allemand et espagnol.

## [3.0.1] — 2026-11-30

### Ajouté
Porte-clés : **planche** de plusieurs modèles (prénoms, images vectorielles ou raster) rangés ensemble par l'imbrication, depuis le générateur : « Ajouter ce modèle à la planche » (la fenêtre reste ouverte, on change de modèle et on recommence), puis OK (« Poser la planche »), avec exemplaires et écart. Chaque gravure suit sa découpe ; les images raster sont assemblées en UNE image pour « Graver une image », tournée comme chaque pièce, donc alignée sur les découpes. Traduit en français, anglais, allemand et espagnol.

Porte-clés d'après une image : nouvelle détection **Détourage IA + texte (contraste)**, qui complète le détourage IA par le texte fin et les traits qu'il oublie (slogan d'un logo), sur fond uni ou en dégradé.

Porte-clés : champ **Décalage du job** (X / Y, en mm) dans la fenêtre du générateur. Il règle « Position du job » de l'aperçu 2D depuis le porte-clés et déplace d'un bloc l'image raster et les objets vectoriels (découpe, gravure vectorielle), sans changer leur alignement ; il part de la valeur actuelle et n'est appliqué qu'à l'import (rien ne change si l'import est annulé ou refusé). Traduit en français, anglais, allemand et espagnol.

Porte-clés d'après une **image** (photo, logo, dessin) : nouveau menu « Source » (prénom / image) dans le générateur de porte-clés. Le contour de découpe se règle avant l'import : silhouette de l'objet (canal alpha d'un PNG détouré, sinon contraste avec le fond, seuil réglable, ou détourage par IA de Stencil Studio si onnxruntime est installé ; lissage ; morceaux détachés reliés), enveloppe convexe, ou cadre de l'image (rectangle, rectangle arrondi, ovale) pour les photos et images pleine page ; bordure réglable, vides comblés, anneau soudé comme pour un prénom ; décalage X / Y de l'image dans la découpe ; bouton « Réinitialiser » dans le générateur de porte-clés (remet les réglages par défaut, garde le prénom ou l'image). L'image est gravée soit en **vectoriel** (vectorisée comme dans l'onglet PNG → SVG, en remplissage), soit en **raster** (l'image, complétée de blanc autour de l'objet, couvre toute la pièce et est chargée dans « Graver une image » ; la découpe est posée pile dessus, dans l'éditeur vectoriel comme dans le rendu 2D, sans coordonnées négatives ; remplace l'image déjà chargée après confirmation ; un seul porte-clés à la fois), soit pas du tout (silhouette seule). Aperçu 2D et 3D, « Inverser » pour un logo clair sur fond sombre. Traduit en français, anglais, allemand et espagnol.

### Modifié
Générateurs (guirlande, porte-clés, dessous de verre, boule de Noël) : police **Rubik** par défaut, fournie avec Laser Studio en normal et en gras. La même pièce sort sur tous les systèmes ; « Sans Serif », la police d'avant, était remplacée par une police différente sous Windows, macOS et chaque distribution Linux. Les réglages déjà enregistrés gardent leur police.

Bibliothèque : les modèles sportifs « modèle 1 » (médaille, porte-clé, totem) passent sous licence **CC BY-SA 4.0**, comme les modèles 2 : usage commercial permis, en citant les auteurs et en partageant à l'identique (avant : usage personnel et associatif seulement). Condition pour entrer dans les dépôts Fedora.

### Corrigé
Graveur perdu hors gravure (issue #196) : câble USB débranché, l'application s'en aperçoit maintenant en moins de 2 s, ferme le port et repasse en « Graveur déconnecté », boutons grisés et message dans la console (avant, l'état restait « Prêt » et la position figée). Graveur éteint alors que la carte USB reste alimentée : état « Ne répond pas » (orange) au bout de quelques secondes, commandes grisées sauf « Déconnecter », puis retour automatique dès qu'il répond de nouveau. Dans les deux cas, le homing est à refaire (l'étape « Se connecter » des Premiers pas redevient « À faire ») ; le point de reprise d'un travail interrompu est gardé. Pendant une gravure, rien ne change (arrêt et reconnexion automatique). Traduit en français, anglais, allemand et espagnol.

Porte-clés d'après une image, gravure raster : l'image couvrait tout le rectangle de la pièce et brûlait aussi hors de la découpe (coins autour d'une silhouette, trou d'anneau). Elle est maintenant blanchie (donc non gravée) en dehors de la découpe, dans « Graver une image » comme dans l'aperçu du générateur.

Détourage IA (Stencil Studio, porte-clés d'après une image) : `onnxruntime` figure maintenant dans `requirements-linux.txt`, `requirements-windows.txt` et `requirements_principal.txt` (optionnel), dans l'extra `[ai]` de `pyproject.toml` et dans les modules embarqués de l'exécutable PyInstaller ; sans lui, le message « Le détourage IA n'est pas disponible » s'affichait.

Fenêtre des générateurs : en mode porte-clés d'après une image, la liste des réglages (plus longue) agrandissait la fenêtre au-delà de l'écran et le bouton « Importer » n'était plus visible. Les réglages du porte-clés défilent maintenant dans leur colonne ; « Réinitialiser », « Importer » et « Annuler » restent toujours affichés.

## [3.0.0] — 2026-11-26

### Ajouté
Porte-clés : troisième mode **Lettres à coller**, dans le nouveau menu « Mode » (qui remplace la case « 2 couches ») à côté de « Classique » et « 2 couches ». Il génère deux pièces côte à côte : la plaque avec le prénom **gravé** (le repère pour placer les lettres) et, à droite, les **lettres seules, découpées**, à coller sur la gravure. L'aperçu 3D montre les lettres posées sur la plaque. Le choix du mode est mémorisé. Le mode « 2 couches » est renommé « fond + dessus évidé » pour le distinguer. Traduit en français, anglais, allemand et espagnol.

Aperçu 3D des porte-clés et des boules de Noël, comme pour les boîtes : un onglet « 3D » à côté du plan, avec le choix de la matière (contreplaqué, bouleau, chêne, noyer, MDF, acrylique noir ou transparent) et l'épaisseur de la plaque. Le prénom gravé apparaît dans la couleur du bois brûlé (clair sur l'acrylique noir) ; le porte-clés à 2 couches montre le fond plein sous la plaque du dessus, dont le prénom est découpé de part en part. Glisser pour tourner, molette pour zoomer, double-clic pour revenir à la vue de départ, export en PNG. La matière et l'épaisseur sont mémorisées avec les autres réglages. Traduit en français, anglais, allemand et espagnol.

Empêcher la mise en veille pendant une gravure (issue #185) : page **Alimentation** dans Paramètres (à côté de Langue et thème) — pendant une gravure (défaut), tant que le graveur est connecté, ou jamais. Case optionnelle pour garder aussi l'écran allumé. Windows (`SetThreadExecutionState`), macOS (`caffeinate`), Linux (logind / systemd-inhibit). Le blocage est toujours levé à la fin du job, à la déconnexion, à la fermeture de l'application, et automatiquement si le processus est tué.

Barre d'outils personnalisable (issue #190) : page « Barre d'outils » dans Paramètres pour ajouter, retirer et réordonner les boutons (y compris les générateurs : porte-clés, boîte, puzzle…), séparateurs, recherche et rétablissement par défaut. Clic droit sur la barre › Personnaliser…, clic droit sur un bouton › Retirer. Le bouton Générer le G-Code, l'arrêt d'urgence et le bouton de soutien restent toujours présents. Configuration mémorisée dans les préférences.

Guide de démarrage pour les débutants (docs/guide/guide-utilisateur.md, à compiler en PDF) : sécurité, premier réglage du graveur, calques et matériaux, matrice de test, puis des exemples pas à pas avec captures d'écran (graver une photo, une médaille de la bibliothèque jusqu'à la gravure, un porte-clés), et le dépannage.

Compte à rebours avant la gravure : après la confirmation, une fenêtre laisse 5 secondes pour mettre ses lunettes de protection, avec un anneau qui se vide, un bip doux à chaque seconde et un accord au départ du laser. Annuler (ou Échap) arrête tout. La durée se règle par machine dans Configuration GRBL (0 pour le désactiver). Aussi avant la reprise d'un travail et le lancement de la file d'attente.

Premiers pas : au premier démarrage, une fenêtre propose quatre étapes pour graver au bon endroit dès le premier travail : choisir sa machine dans le catalogue, se connecter, faire un homing, essayer un cadrage. Chaque étape a son bouton et se coche quand le graveur l'a faite. La fenêtre revient à chaque démarrage tant que « Afficher au démarrage » reste coché, et s'ouvre aussi par Aide › Premiers pas.

Communauté WhatsApp : Aide › Rejoindre la communauté WhatsApp affiche un QR code à scanner avec le téléphone, et en dessous le lien à cliquer pour rejoindre la communauté depuis l'ordinateur.

Aperçu 2D : deux nouvelles matières dans la liste « Matière » : « Carrelage blanc peint en noir » (le laser enlève la peinture et laisse voir l'émail blanc) et « Carrelage blanc + blanc de titane » (trait sombre sur fond blanc). Traduites en français, anglais, allemand et espagnol.

Graver une image : la liste « Matière » propose douze matières avec des préréglages de correction de l'image (fond, négatif, luminosité, contraste, gamma, netteté, algorithme de tramage) : bois clair, cuir, liège, ardoise, aluminium anodisé, inox (avec produit de marquage), acrylique transparent et noir, verre, verre peint noir, carrelage blanc peint en noir et carrelage blanc + blanc de titane. La puissance et la vitesse n'en font pas partie (elles restent dans le calque). Le bouton « + » enregistre les réglages actuels comme matière à soi, le bouton « − » supprime une matière de l'utilisateur ; les matières fournies ne sont jamais modifiées (le même nom crée une matière à soi). Les matières de l'utilisateur sont dans le fichier image_materials.json du dossier de données ; les projets mémorisent la matière choisie. Choisir une matière affiche aussi la même matière dans l'aperçu 2D (sept matières y sont ajoutées : cuir, liège, aluminium anodisé, inox, acrylique transparent, verre, verre peint noir) ; les matières de l'utilisateur laissent l'aperçu tel quel. Les entrées « Fond noir » et « Fond clair » disparaissent de la liste : chaque matière règle le fond, et « Inverser les couleurs » reste modifiable à la main ; tant qu'aucune matière n'est choisie, la liste affiche « Choisir une matière… » (les anciens projets s'ouvrent comme avant).

Arrêt d'urgence toujours accessible : pendant une gravure, un homing ou un cadrage, un gros bouton rouge « Arrêt d'urgence » s'affiche dans la barre d'outils, même panneau du graveur replié ; la touche F9 (menu Job) fait de même. Le laser s'éteint et le travail est abandonné.

G-Code à régénérer : quand un réglage change après la génération (calque, taille, position, image, objet du dessin, configuration GRBL), la barre d'état affiche « ⚠ G-Code à régénérer » (un clic régénère), et l'envoi au laser ou l'ajout à la file demande confirmation avant de partir avec l'ancien G-Code. Un G-Code importé n'est pas concerné.

Cadrage visible et au plus près : la tête fait le tour du travail laser allumé à 0,5 % du S-Max (assez pour voir le point sans marquer ; réglable par machine dans Configuration GRBL, « Puissance du cadrage », pour une diode qui ne s'allume qu'à 1 ou 2 %), d'après le G-Code qui sera gravé (image et calques vectoriels). Deux modes : le rectangle qui contient tout le travail (X max, Y max, retour à X0 puis Y0 ; F6), et le tour au plus près de chaque pièce, creux compris (forme en L, étoile), à 1 mm près (nouveau bouton, Maj+F6). Sans G-Code, le rectangle reprend le cadre de l'image.

Reprendre un travail interrompu : après une alarme, un arrêt ou une coupure, le bouton « Reprendre » (⏩, panneau du graveur) relance le travail là où il s'est arrêté. La tête revient laser éteint au point exact où elle s'est arrêtée (position relue au graveur une fois arrêté, avant tout homing), avec la puissance, la vitesse et le mode du G-Code à ce point : seul le reste du trait en cours est gravé, sans décalage ni double passage. Si la position n'a pas pu être lue (coupure de courant), la reprise repart des derniers traits que le graveur avait en mémoire, regravés plutôt que laissés en trou.

Air assist par calque : une colonne « Air » dans le tableau des calques allume le soufflage (M8) pendant le calque et l'éteint (M9) ensuite, pour la gravure d'image comme pour les calques vectoriels. Décochée par défaut ; enregistrée avec le projet et le profil machine.

Simulation dans la Visualisation 2D : le bouton « Simuler » (▶) rejoue le parcours du laser en une quinzaine de secondes, dans l'ordre du G-Code.

Menu Job et raccourcis clavier : F5 générer, F6 cadrer, Maj+F6 cadrer au plus près, Ctrl+Entrée envoyer au laser, F7 pause, F8 reprise.

Durée estimée recalée sur les gravures réelles : après trois gravures terminées sur la même machine, l'estimation est corrigée d'après l'écart entre durées estimées et réelles de l'historique (« recalé sur N gravures »).

Axe rotatif (objet cylindrique : gobelet, bouteille, stylo…) : un groupe « Axe rotatif » dans Configuration GRBL (case, axe Y ou A, mandrin ou rouleaux, diamètre de l'objet, diamètre des rouleaux, course de Y pour un tour). Le motif reste dessiné à plat ; à l'envoi, à l'enregistrement du G-Code et au cadrage, les déplacements en Y deviennent ceux du rotatif. Rotatif branché sur Y : Y est multiplié par `course par tour / (π × diamètre)`. Axe dédié A : le mot Y devient un mot A en degrés. La vitesse est corrigée à chaque déplacement pour que la surface avance à la vitesse demandée. L'aperçu, les contrôles et la durée estimée restent à plat ; la position de la tête (axe Y) est reconvertie sur l'aperçu. Un motif plus haut que le tour de l'objet est refusé. La confirmation de lancement rappelle que l'axe rotatif est actif, et la case est décochée à chaque démarrage. Les arcs G2/G3 et les pouces ne sont pas pris en charge (envoi refusé). La reprise d'un travail interrompu reconvertit la position de la tête (axe Y) ; sur un axe A, elle repart quelques lignes avant l'arrêt. Réglages de l'axe, de l'entraînement et des dimensions enregistrés dans le profil machine.

Rampe de puissance par passe : une colonne « Rampe (%) » dans le tableau des calques (case à cocher et puissance de la dernière passe, 100 % par défaut), active pour les calques de découpe, de perforation et de marquage. La puissance passe linéairement de celle du calque (première passe) à la puissance finale : 4 passes de 40 % à 100 % donnent 40, 60, 80 et 100 %. Utile pour une première passe douce (carton, mousse, bois fin : moins de flammes et de carbonisation) puis la pleine puissance. Le commentaire de chaque passe du G-Code indique sa puissance. Sans effet avec une seule passe. Case décochée par défaut : un ancien projet ne change pas. Réglages enregistrés avec le projet, le matériau et le profil machine.

Mode de calque « Perforation » (découpe en pointillé) : un nouveau mode dans la liste des modes, et une colonne « Perforation (mm) » (longueur d'un trait | longueur d'un vide, 2,0 et 1,0 mm par défaut) active pour ce mode. Le laser coupe le tracé par traits séparés de vides : ligne de pliage, ligne à déchirer, pièce gardée attachée. Le motif est ajusté à la longueur du tracé pour finir juste : un tracé fermé fait un nombre entier de périodes, un tracé ouvert (ligne de pliage) commence et finit par un trait ; un tracé plus court qu'un trait est coupé en entier. Les passes s'appliquent. Le kerf, les ponts de maintien et les arcs d'entrée et de sortie restent propres au mode Découpe. Un projet enregistré avec ce mode n'est pas relu par une version antérieure (le mode y est inconnu). Réglages enregistrés avec le projet, le matériau et le profil machine.

Entrée et sortie en arc à la découpe : une colonne « Arc (mm) » dans le tableau des calques (case à cocher et rayon, 1,0 mm par défaut), active pour les calques de découpe. Le laser s'allume sur la chute, à côté du contour, le rejoint par un quart de cercle tangent et repart de la même façon à la fin : la marque du perçage et du démarrage tombe dans la chute et non sur le bord de la pièce. La chute est à l'extérieur d'une pièce et à l'intérieur d'un trou. Un arc n'est posé que s'il a la place : sinon le rayon est réduit, le contour est repris du milieu de son plus long côté (coin de trou), puis coupé sans arc et signalé dans le G-Code. Sans effet sur les tracés ouverts ni sur les contours à ponts de maintien. Case décochée par défaut : un ancien projet ne change pas. Réglages enregistrés avec le projet, le matériau et le profil machine. L'aperçu 2D ignore les arcs pour dessiner la matière.

Compensation du kerf à la découpe : une colonne « Kerf (mm) » dans le tableau des calques (case à cocher et largeur de la saignée, 0,15 mm par défaut), active pour les calques de découpe. Les contours extérieurs sont décalés vers l'extérieur et les trous vers l'intérieur de la moitié du kerf, pour que les pièces et les trous gardent les cotes du dessin ; fonctionne pour tout objet (SVG importé, dessin, texte), pas seulement la boîte et le puzzle. Les tracés ouverts ne changent pas. Un contour plus fin que le décalage (petit trou) est coupé tel quel et signalé dans le G-Code. Case décochée par défaut : un ancien projet ne change pas. Réglages enregistrés avec le projet, le matériau et le profil machine.

Ponts de maintien à la découpe : une colonne « Ponts » (case à cocher et nombre par contour, 4 par défaut) et une colonne « Larg. pont (mm) » dans le tableau des calques, actives pour les calques de découpe. Décocher la case désactive les ponts sans perdre le nombre ni la largeur. Le laser laisse non coupés des tronçons répartis à égale distance sur chaque contour extérieur fermé, et la pièce reste attachée à la plaque jusqu'à la fin du job. Pas de pont sur les trous ni sur les tracés ouverts ; un contour trop petit en reçoit moins, ou aucun. Case décochée par défaut : un ancien projet ne change pas. Réglages enregistrés avec le projet, le matériau et le profil machine. L'aperçu 2D garde la matière dessinée à l'intérieur d'un contour à ponts (sauf avec un seul pont).

Barre d'état : à droite, une pastille colorée donne l'état du graveur (comme le panneau machine) avec la position X / Y de la tête, ou « Graveur déconnecté » ; la durée estimée du dernier G-Code généré y reste affichée.

Thème « New Dusk » (Fichier › Paramètres… › Langue et thème) : les couleurs gris-bleu doux de Dusk, modernisées : interface à plat, onglets soulignés par l'accent, coins arrondis, barres de défilement fines, icônes d'une seule couleur et police Inter (ou celle de l'interface du système). Le canevas de l'éditeur vectoriel, l'aperçu de l'image et la visualisation 2D prennent ses couleurs. « New Dusk Blue Petrol » garde les mêmes améliorations sur un bleu pétrole inspiré du Solarized Dark de VS Code. Sa version claire, « New Dawn », reprend les gris doux du thème Clair plutôt qu'un blanc pur, plus reposant pour les yeux, avec les mêmes icônes d'une seule couleur. Les icônes suivent maintenant un changement de thème sans redémarrer.

Import SVG : le dessin arrive tel que votre logiciel de dessin le montre. Les calques et groupes du fichier deviennent des groupes de la liste des objets, avec leur nom ; chaque objet va sur un calque d'après sa couleur (noir : gravure, rouge : découpe, vert : marquage, avec une tolérance sur la teinte) ; un objet blanc arrive sur le calque « Ignoré » (pour évider une forme, on fait une Différence) ; les textes restent modifiables ; ce qui est caché dans le fichier arrive sur le calque « Ignoré », d'où la tête laser de la liste des objets le fait réapparaître. Lecture conforme à la spécification SVG : styles en cascade (feuille `<style>` comprise) et héritage, visibilité, opacité, règle de remplissage, `<use>`, `<symbol>`, `<switch>`, `<svg>` imbriqué, toutes les couleurs CSS, détourages (`clipPath`) et masques (`mask`), traits en pointillés (`stroke-dasharray`, découpés en tirets), longueurs avec unité ou en pourcentage dans les attributs (`10mm`, `50%`, `2em`), propriété CSS `transform` avec `transform-origin`. Les fichiers d'Inkscape antérieurs à 0.92 (90 px par pouce) et d'Adobe Illustrator (72 px par pouce) gardent leur taille réelle.

Liste des objets de l'éditeur vectoriel : un œil devant chaque objet, groupes compris, le masque sur le canevas (il reste gravé), et une tête laser en deuxième colonne le met sur le calque « Ignoré » : plus affiché, ni gravé ni découpé. L'objet retient son calque ; un nouveau clic le lui rend, avec ses réglages. Sur un groupe, chaque objet retrouve son propre calque. Un objet masqué ou ignoré se choisit dans la liste (contour gris en pointillés) pour lui donner un autre calque. Une poubelle au bout de chaque ligne supprime l'objet, ou le retire de son groupe. Clic droit sur plusieurs objets sélectionnés dans la liste : Groupe, Union, Différence, Intersection, Exclusion, Dégrouper.

Éditeur vectoriel : liste des objets à droite du canevas, à la manière de Blender. Elle montre les objets du dessus de la pile vers le dessous, avec leur calque ; un clic sélectionne l'objet (plusieurs avec Maj ou Ctrl), un double-clic le renomme. Ses propriétés (position, rotation, calque, taille) s'affichent juste en dessous, plutôt qu'en bas de la page. Boutons pour monter ou descendre un objet, grouper et dégrouper.

Éditeur vectoriel : les groupes gardent leurs objets entiers. Un objet groupé garde son calque et son remplissage, et un texte redevient un texte modifiable une fois dégroupé (avant, grouper fusionnait tout en un seul tracé sur un seul calque).

Éditeur vectoriel : opérations booléennes **Union**, **Différence**, **Intersection** et **Exclusion** (bouton « Combiner » de la liste des objets, ou clic droit › Combiner). Le groupe ne grave plus qu'une surface, sur le calque de l'objet du dessous : une différence évide l'objet du dessous de la forme de ceux du dessus. L'ordre des objets dans le groupe se change avec Monter et Descendre.

Paramètres du graveur : bouton « Depuis le catalogue… », qui crée le profil d'un graveur GRBL du commerce (Elegoo Phecda, Ortur Laser Master 3, Sculpfun S9 et S30 Pro Max, Creality Falcon, Longer Ray5, xTool D1 Pro, Atomstack A5 Pro). Surface de travail, taille du point et vitesse maximale publiées par le constructeur, avec les liens vers ses documents ; une valeur qu'il ne publie pas n'est pas inventée. Rien n'est envoyé au graveur. On peut ajouter ses propres modèles dans le dossier `machines/` des données (format : `resources/machines/README.md`).

Historique des gravures (**Outils › Historique des gravures…**) : chaque job envoyé au graveur, direct ou depuis la file d'attente, y est noté à sa fin, avec la date, l'issue (terminée, arrêtée, erreur GRBL), la durée réelle et la durée estimée avec leur écart, la distance gravée, le nombre de lignes et la machine. Export CSV pour un tableur. Gardé sur l'ordinateur, dans `historique-gravures.jsonl`.

Graver une image : bouton « Recadrer » dans la barre flottante des aperçus. On trace le cadre à garder sur l'image entière (déplacer, redimensionner par les coins et les bords, proportions gardées au choix, « Toute l'image » pour revenir en arrière) ; la taille gravée suit le cadre, à la même échelle.

Debian et Ubuntu : paquet `.deb` (Debian 13 et plus récentes, Ubuntu 25.04 et plus récentes), avec les bibliothèques Python du système : `sudo apt install ./laser-studio-pro_<version>_all.deb`. Joint à chaque release ; construit par `packaging/debian/build-deb.sh`.

Graver une image et Visualisation 2D G-Code : loupes « Zoom avant » et « Zoom arrière » dans la barre flottante (aussi Ctrl++ et Ctrl+-), zoom centré sur la vue. Dans « Graver une image », l'originale et le rendu tramé zooment ensemble.

Graver une image : liste « Appliquer un filtre » avec un effet bande dessinée, à la manière du filtre « Bande dessinée » de GIMP, qui noircit le bord des traits avant le tramage. Choisir « Effet BD » ouvre une fenêtre avec le rayon du masque (en mm sur la pièce) et le pourcentage de noir : l'aperçu suit les curseurs en direct, « Annuler » remet l'image d'avant. Enregistré dans le projet.

Graver une image : le bouton « Charger Image » est plus grand, avec une image au-dessus du texte, pour être trouvé du premier coup.

Macros : vos propres boutons de commandes G-code, sous les actions de job (décaler la tête, origine machine, pointeur…). **Outils › Macros…** ou le bouton à droite des actions de job ouvre l'éditeur : nom, infobulle, confirmation, profils machine où la macro apparaît, G-code. Une macro part seulement graveur connecté et jamais pendant un job ; si elle allume le laser, elle est marquée d'un ⚠ et toujours confirmée (Non par défaut). Enregistrées dans `macros.yaml`, exportables et importables (nouvelle dépendance : PyYAML).

Caméra, alignement sur le plateau :

- 4 AprilTags de 40 mm aux coins du plateau par défaut (au lieu de 9 de 20 mm), à 20 mm du bord ; l'orientation d'un tag collé n'a plus d'importance. L'homographie utilise les 4 coins de chaque tag.
- Détection renforcée (affinage des coins, contraste renforcé, image agrandie ×2 si des tags manquent) ; les tags gravés sur une matière sombre peinte (en négatif) sont reconnus.
- L'assistant fait 2 à 3 captures et fusionne les tags vus : le portique peut en cacher une partie, il suffit de le déplacer entre deux captures. Il affiche la taille d'une case en pixels (6 px ou plus recommandé) et propose le choix de la résolution de la caméra (la correction de distorsion suit la résolution).
- Gabarit des tags imprimés : un cadre de 40×40 mm (taille du tag) marqué au laser à la position de chaque tag, avec son numéro ; le carré à découper de la feuille imprimée a la même taille. Un alignement incohérent (tag trop grand ou trop petit une fois ramené en mm, erreur supérieure à 5 mm) est refusé.
- Éditeur vectoriel : interrupteur « Fond caméra » et bouton « Actualiser l'image caméra » dans la barre de gauche, sans passer par la fenêtre Caméra.

Éditeur vectoriel : loupes « Zoom avant » et « Zoom arrière » dans la barre d'édition, aussi par Ctrl++ et Ctrl+- (zoom centré sur le milieu de la vue).

Linux : entrée de menu traduite (français, anglais, allemand, espagnol), avec un raccourci vers Stencil Studio (clic droit sur l'icône). Sous Wayland, la fenêtre est rattachée à cette entrée : le dock affiche l'icône de Laser Studio Pro. Fiche AppStream (description, captures d'écran, versions) pour GNOME Logiciels, Discover et les autres logithèques.

Fedora : paquet RPM dans le dépôt Copr `alemorvan/laser-studio-pro` (Fedora 43, 44 et 45, x86_64 et aarch64) : `sudo dnf copr enable alemorvan/laser-studio-pro` puis `sudo dnf install laser-studio-pro`.

Éditeur vectoriel : bouton « Tout supprimer » dans la barre d'édition (après confirmation, annulable par Ctrl+Z).

Bibliothèque de modèles (Outils → Bibliothèque…, icône « Bibliothèque » de la barre de gauche de l'éditeur vectoriel) :

- Modèles prêts à graver ou découper, rangés par catégorie, avec recherche et taille des aperçus réglable (colonnes adaptées à la largeur de la fenêtre).
- Aperçus calculés à partir du SVG, tels que la pièce sortira de la machine (matière, trous, gravure) ; dans la fiche, ils suivent les options et les textes saisis.
- Fiche de chaque modèle : aperçu, fichier SVG et photo éventuelle en grand (zoom à la molette), taille, auteur, licence, notice, choix des variantes (ex. niveau du brevet) et textes à modifier avant l'import (contenu, police et taille ; ex. nom de la régate).
- Import dans l'éditeur vectoriel : découpe, gravure et marquage chacun sur son calque, textes modifiables ; le blanc n'est pas gravé (creusé dans la gravure).
- Convention des modèles (`resources/library/README.md`) : calques `Cut` (rouge), `Engrave` (noir) et `Mark` (bleu, facultatif) ; options en sous-calques d'un groupe, un seul visible, le nom du sous-calque étant celui de l'option.
- Premiers modèles : totems sportifs modèle 1 (pictogrammes Material Symbols) et modèle 2 (pictogrammes OpenMoji, CC BY-SA 4.0), titre et sous-titre à saisir, médailles sportives modèle 1 (aviron, basket-ball ou pictogrammes Material Symbols) et modèle 2 (pictogrammes OpenMoji, CC BY-SA 4.0) — hexagonales ou rondes, 1, 2, 3 ou étoile, nom de la compétition — boule de Noël avec prénom, et porte-clefs sportifs modèle 1 (aviron, basket-ball ou pictogrammes Material Symbols) et modèle 2 (pictogrammes OpenMoji, CC BY-SA 4.0).
- Import : dans `Engrave`, les traits sont gravés avec leur épaisseur (pictogrammes dessinés au trait).
- Polices embarquées (`resources/fonts/`, chargées au démarrage) : Dancing Script (police manuscrite) et Rubik (titres des médailles et des totems), sous licence OFL, disponibles sur tous les systèmes pour les textes des modèles.

Générateur de boîte :

- Aperçu en direct dans la fenêtre : les panneaux tels qu'ils seront découpés, avec les fentes de cloison et la position du décor, mis à jour à chaque réglage.
- Types de couvercle : à doigts (comme avant), posé avec rebord intérieur, coulissant (rainure dans les parois gauche et droite, façade abaissée), ou aucun (boîte ouverte).
- Cloisons : nombre réglable dans la largeur (X) et la profondeur (Y), compartiments égaux, languettes dans des fentes des parois et du fond, emboîtement à mi-hauteur quand elles se croisent.
- Jeu d'ajustement pour les assemblages libres (couvercle, rainure, cloisons), séparé du kerf.

### Modifié
Thèmes réduits à quatre, mieux finis : **Sombre** (l'ancien New Dusk, thème par défaut), **Sombre bleu pétrole** (ancien New Dusk Blue Petrol), **Clair** (ancien New Dawn) et **Cortex** (l'ancien Jarvis, renommé : un nom libre d'utilisation). Les thèmes Sombre (classique), Clair (classique), Dusk, Warm dim, Neon laser et Rétro 80 sont retirés : si l'un d'eux était choisi, l'application ouvre le plus proche (Sombre, ou Clair pour l'ancien thème clair).

Exécutable Windows : ses propriétés (onglet Détails) donnent le nom « Laser Studio Pro » et la version, première étape pour signer le binaire et ne plus avoir l'avertissement de Windows SmartScreen (voir CODE_SIGNING.md).

Barre d'édition de l'éditeur vectoriel allégée : 12 boutons au lieu de 19. Les outils plus rares sont rangés dans deux boutons à menu nommés, où chacun apparaît avec son nom écrit : **Disposer** (dupliquer en série, imbrication auto, gabarit de placement) et **Tracés et textes** (exploser en segments, éditer les nœuds, texte sur un tracé, texte de médaille).

Navigation au clavier visible : le bouton, l'onglet, la case, le bouton radio ou le curseur qui a le focus (touche Tab) est entouré ou souligné dans tous les thèmes ; le cadre de focus avait disparu avec le style moderne. Le texte secondaire (titres des cadres, onglets inactifs, barre d'état) est un peu plus clair dans les thèmes Sombre, Dusk, New Dusk et New Dusk Blue Petrol pour atteindre le contraste recommandé (WCAG AA).

Raccourcis visibles là où on les cherche : les boutons de l'éditeur vectoriel affichent leur raccourci dans l'infobulle (Supprimer (Suppr), Dupliquer (Ctrl+D)…), d'après la même table que le clavier, et les boutons du panneau du graveur aussi : Pause (F7), Arrêt d'urgence (F9), Envoyer au laser (Ctrl+Entrée). Leurs infobulles ne sont plus en majuscules.

État du graveur dans votre langue : la pastille de la barre d'état et le panneau du graveur affichent « Prêt », « En marche », « En pause », « Alarme »… au lieu des mots GRBL en anglais (« Idle », « Run », « Hold », « Alarm »), avec les mêmes couleurs.

Une seule fenêtre avant de graver : l'avertissement de sécurité, les points à vérifier (G-Code à régénérer, lignes à risque, graveur sans homing) et la question « Lancer la gravure ? » arrivent ensemble, au lieu de plusieurs fenêtres à la suite. Même chose pour « Reprendre ».

Les réussites ne bloquent plus l'écran : projet enregistré ou ouvert, G-Code exporté, SVG ou DXF importé, vectorisation exportée, générateur terminé, matériaux exportés ou importés, configuration GRBL envoyée s'affichent dans la barre d'état, sans fenêtre à fermer. Les erreurs et la fin d'une gravure gardent leur fenêtre.

Libellés harmonisés en français, anglais, allemand et espagnol : majuscule au premier mot seulement (« Temps estimé »), espace avant les deux-points en français (« Largeur (mm) : »), plus de mots anglais dans l'interface française (« Décalage X » au lieu de « Offset X », « Valeur S maximale » au lieu de « S-Max Value »). La fenêtre du générateur de puzzle, le menu de l'aperçu d'image et la commande laser de la matrice de test sont maintenant traduits.

La molette ne change plus une valeur par accident : sur un champ numérique, une liste ou un curseur qu'on n'a pas cliqué, elle fait défiler le panneau au lieu de modifier la puissance ou la vitesse au passage de la souris. Après un clic dans le champ, la molette le règle comme avant.

Visualisation 2D environ cinq fois plus rapide à dessiner sur une grosse image (1,2 s -> 0,23 s pour 500 000 lignes), image identique. La console se remplit d'un gros G-Code en tâche de fond, sans figer l'interface (lecture seule le temps du remplissage). Le panneau du bas démarre toujours replié : au lancement, le graveur n'est pas encore connecté.

Position du job réunie dans un seul cadre : l'ancrage de l'origine et le décalage (Offset X / Y) se règlent ensemble dans « Position du job sur le plateau », à droite de la Visualisation 2D, là où l'on voit le job sur le plateau ; le décalage n'est plus dans « Graver une image ». « Optimiser le chemin » quitte le cadre « Affichage » pour un cadre « Génération » : la case change l'ordre des tracés du G-Code généré, pas l'aperçu.

Visualisation 2D : le plateau de la machine est dessiné en pointillés, et la vue est cadrée dessus tant qu'aucun job n'est généré (au lieu d'axes de -1 à 1). Changer une option d'affichage (inverser, négatif, matière, déplacements rapides) redessine l'aperçu environ deux fois plus vite sur un gros job, et l'aperçu d'un job généré est préparé pendant la génération.

« Graver une image » sans image : une carte au centre invite à glisser-déposer un fichier ou à ouvrir une image, comme le canevas vide de l'éditeur vectoriel. La barre « Gravure : 0 % » du panneau du graveur n'apparaît plus que pendant un envoi. L'onglet « Calques (Layers) » s'appelle « Calques ».

Panneau du graveur : les boutons s'activent d'après l'état du graveur. Pendant une gravure ou un homing, seuls Pause, Reprise, Reset et Arrêt d'urgence restent actifs ; en alarme, le homing, le déverrouillage et la console restent disponibles, mais plus les déplacements ni l'envoi d'un job ; déconnecté, tout est grisé. Le bouton de connexion est grisé pendant une gravure. Un raccourci qui tente quand même une action dit pourquoi elle est refusée (graveur occupé, ou en alarme).

Génération du G-Code d'une image plus rapide : environ deux fois moins de temps pour une image en noir et blanc très détaillée (30 % de moins en niveaux de gris). Le G-Code produit ne change pas.

L'ancienne « découpe SVG » autour de l'image, qui n'était plus proposée mais revenait avec un ancien projet qui l'avait cochée, est supprimée : elle traçait au laser un trait entre deux contours d'un même chemin (un « O », une forme avec un trou). Les calques de découpe font ce travail.

Barre d'outils du haut allégée : les outils de l'éditeur vectoriel (bibliothèque, import, générateurs) restent dans l'éditeur et le menu Outils. « Visualisation 2D G-Code » suit la disposition des autres onglets : ses options d'affichage (matière, miroir, négatif, déplacements rapides, optimisation du chemin) passent dans un cadre « Affichage » de la colonne de droite, les loupes dans une barre verticale ; dans « Calques », la barre des actions devient verticale, à droite du tableau. Les aperçus des générateurs, le recadrage de l'image et le bouton de sortie du plein écran prennent les couleurs du thème.

Éditeur vectoriel : un bouton « Vectoriser une image » à côté d'« Importer SVG / DXF » ouvre l'onglet Vectorisation. Après un import, la vue se cadre sur le dessin importé sans trop zoomer sur un petit dessin ; dans « Graver une image », chaque nouvelle image remplit l'aperçu (rendu tramé comme originale), qui suit la taille de la fenêtre tant qu'on ne zoome pas soi-même.

Onglets à la manière de VS Code (thème New Dusk) : bande d'onglets, séparateurs fins, onglet actif de la couleur de la zone de travail, plus de petites flèches de défilement. « Séparation Couleur / Verre » et « Vectorisation d'image » ont une croix pour se refermer (le menu Outils les rouvre). Les panneaux latéraux (propriétés, listes de catégories) prennent la couleur de la barre latérale de VS Code. L'onglet Graveur du panneau du bas est plus compact (le bouton de connexion rejoint la ligne du port, boutons de déplacement un peu plus petits).

Panneau du bas, comme celui de VS Code : ses onglets Graveur (connexion, déplacements, lancement et suivi), Console G-Code et File d'attente restent sous les onglets de travail, sur tous les onglets. Replié, il ne montre que ses onglets ; il se déplie d'un clic sur l'un d'eux, avec **Ctrl+J**, par un clic sur la pastille du graveur de la barre d'état, et tout seul quand une gravure démarre ou qu'une alarme survient. La console G-Code et la file d'attente quittent les onglets principaux.

Éditeur vectoriel épuré : une seule barre flottante sur le canevas (la sélection en tête, puis créer et dessiner). La barre d'édition (avec l'imbrication automatique) passe à droite du canevas, contre la liste des objets ; l'alignement apparaît sous les propriétés dès que deux objets sont sélectionnés. Un canevas vide propose de gros boutons : importer un fichier, dessiner une forme, ouvrir la bibliothèque, vectoriser une image, et un par générateur (boîte, puzzle, boule de Noël, porte-clés).

Générateurs : la bibliothèque, la boîte, le puzzle, la boule de Noël et le porte-clés partagent une fenêtre, avec leur liste à gauche, les réglages au milieu et l'aperçu à droite. Le menu Outils l'ouvre sur le générateur choisi, l'icône « Générateurs » de la barre d'édition sur le dernier utilisé, Outils › Bibliothèque… et le bouton « Bibliothèque » de l'éditeur sur la bibliothèque. Le menu Affichage disparaît (Ctrl+J reste). Un seul couple de boutons « Importer » / « Annuler » sert aux quatre générateurs.

Thème New Dusk : les cases à cocher deviennent des interrupteurs.

Paramètres : une seule fenêtre pour tous les réglages, avec la liste des catégories à gauche (Paramètres du graveur, Configuration GRBL, Macros, Langue et thème). L'éditeur des macros y devient la page « Macros » (le bouton des actions de job l'ouvre) ; l'historique des gravures passe dans le menu Fichier. Elle s'ouvre par **Fichier › Paramètres…**, juste au-dessus de « Quitter » : le menu Paramètres disparaît.

Onglet « Graver une image » disposé comme l'éditeur vectoriel : le gros bouton vert « Charger Image » en haut (identique à « Importer SVG / DXF », qui annonce lui aussi le glisser-déposer), la barre d'outils verticale à droite de l'aperçu, et les propriétés de l'image à droite, affichées une fois l'image chargée.

Thème New Dusk : icônes d'une seule couleur, comme dans VS Code (les icônes à plusieurs teintes sont redessinées au trait).

Bibliothèque de modèles : les modèles sont importés comme avec le bouton « Importer » (calque d'après la couleur, groupes et textes gardés). Le blanc ne creuse plus la gravure : les pictogrammes en réserve des médailles, totems et porte-clés sont devenus de vraies Différences, et le texte « Compétition de XXXX » des médailles est un masque du bandeau, toujours remplaçable dans la fiche. Les options non choisies n'arrivent plus dans l'éditeur. Le marquage d'un modèle se dessine en vert.

Éditeur vectoriel : « Pivoter 90° » de la barre d'édition fait tourner tous les objets sélectionnés (avant : seulement le premier), comme le clic droit. « Texte le long d'un objet » du clic droit ouvre ensuite les réglages du texte, comme le bouton.

Import SVG : les arcs des tracés sont convertis en courbes exactes ; dans un fichier à petite unité (viewBox de 0 à 1), un cercle devenait un polygone grossier.

Import SVG : le cadrage du `viewBox` respecte `preserveAspectRatio` (centré sans déformation par défaut, comme les navigateurs) ; un document aux proportions différentes de son `viewBox` était étiré.

Opérations booléennes des groupes (union, différence…) : les courbes sont calculées au centième de millimètre (un cercle de 5 mm s'écartait de 0,1 mm).

Éditeur vectoriel : changer le calque d'un groupe le change pour tous les objets du groupe.

Barres d'outils flottantes : partout les mêmes icônes que dans l'éditeur vectoriel (annuler, refaire, pivoter, miroirs, supprimer…), et annuler / refaire puis les loupes toujours au bout, à droite.

Graver une image : « Algorithme de tramage » et « Afficher l'originale » passent dans une barre flottante à gauche de l'aperçu ; le bandeau au-dessus des aperçus disparaît, l'image gagne en hauteur.

Graveur simulé (`LASER_STUDIO_SIMULATION`) : dans l'historique des gravures, la durée réelle est multipliée par le facteur de vitesse de la simulation, pour être comparable à la durée estimée ; la gravure est marquée « simulation ×N ».

Durée estimée des gravures : calculée comme GRBL planifie ses déplacements, au lieu de « distance ÷ vitesse + 15 % ». Elle compte les déplacements rapides G0, l'accélération de chaque déplacement, le ralentissement dans les virages et aux demi-tours, et la limite du tampon de GRBL sur les images très fines. Elle utilise les réglages lus avec « Lire la config » ($110/$111, $120/$121, $11), sinon la vitesse maximale et l'accélération de « Paramètres du graveur ». L'estimation rapide (« Estimer ») compte aussi l'accélération à chaque ligne de l'image.

Marge de l'image et des dessins importés : au lieu de 10 mm fixes en X et en Y, la distance de surbalayage, en X seulement, quand il est activé (aucune marge sinon). Avec un décalage du job à 0, l'image démarre donc au bord gauche du plateau, surbalayage compris. Dans la Visualisation 2D, le fond de la matière ne déborde plus sous l'origine.

Éditeur vectoriel : quand il contient déjà des objets, un import (fichier SVG / DXF, bibliothèque, générateurs de boîte, de puzzle, de boule de Noël et de porte-clés, vectorisation, Stencil Studio) demande quoi faire du nouveau dessin : l'ajouter sans toucher aux objets, supprimer les objets présents, l'ajouter à leur droite ou au-dessus. Le puzzle garde sa position calée sur l'image, sauf à droite ou au-dessus. Ctrl+Z annule le tout d'un coup.

Stencil Studio : quand la détection du sujet par IA manque, le message propose la commande `dnf install` sous Fedora (Python du système), `pip install` ailleurs.

La case « Avec couvercle » devient une liste « Couvercle ». Les anciens réglages mémorisés restent lus.

Profils matériaux : plus de bouton « Enregistrer ». Le matériau choisi reprend aussitôt chaque modification d'un calque.

Modes des calques : enregistrés sous un code indépendant de la langue (`engrave_fill`, `cut`, `mark`) dans les projets, les profils machine et les commentaires du G-Code, au lieu du libellé français. Les anciens projets, profils et G-Code sont relus et convertis. Un projet enregistré avec cette version n'est plus lu correctement par une version antérieure (les modes y reviennent à « Découpe »).

Génération du G-Code : sortie des threads (`workers.py`) et de `vector_layers.py` dans un paquet `gcode/` sans Qt, testé seul. Le G-Code produit est identique, vérifié au caractère près sur 35 jobs (images binaires et en niveaux de gris, M3 / M4, surbalayage, décalage retour, découpe SVG, calques vectoriels, matrices de test, motif aller/retour).

Préparation du job (paramètres, contrôles avant génération, lancement, estimation, export et import du G-Code, matrice de test, motif aller/retour) : sortie de la fenêtre dans un contrôleur `JobController`, testé sans fenêtre. Les boîtes de dialogue passent par `UserDialogs`. Comportement inchangé.

Aperçu 2D : lecture du G-Code, choix image ou traits, fond de matière, image reconstituée et suivi de la gravure en direct dans un modèle sans Qt (`gcode/preview.py`), dessin dans l'onglet Visualisation 2D. La fenêtre perd le mixin `GcodeGenerationMixin`. Dessin identique, vérifié élément par élément sur 47 aperçus.

Graveur : connexion, pilotage, envoi des jobs et configuration GRBL sortis de la fenêtre dans un contrôleur `EngraverController` ; commandes GRBL rassemblées dans `grbl/commands.py` (sans Qt). La fenêtre perd le mixin `LaserControlMixin`. Comportement inchangé ; parcours complet testé avec le graveur simulé.

Contrôleurs (projet, matériaux, profils machine, file d'attente, matrice à partir d'une image, vectorisation, bibliothèque, caméra) : leurs boîtes de dialogue passent par `UserDialogs`, transmis par la fenêtre, au lieu d'ouvrir `QMessageBox` / `QFileDialog` / `QInputDialog` eux-mêmes. Mêmes questions, mêmes boutons ; les contrôleurs se testent sans fenêtre.

Éditeur vectoriel : `vector_layers.py` (4 300 lignes) découpé en modules, sans changer le code : objets du dessin (`models/vector_objects.py`), canevas et boîtes de saisie (`ui/vector_editor/`), tableau des calques (`ui/tabs/layers/layer_table.py`), import SVG classique (`vector/svg_extract.py`), conversion pour le G-Code (`vector/layer_data.py`). `vector_layers.py` réexporte tous les noms pour le code existant.

Éditeur vectoriel : la liste des objets, l'historique d'annulation et le presse-papiers sortent du canevas dans un modèle `VectorDocument` (`models/vector_document.py`), testable sans canevas ; grouper, dégrouper, exploser et convertir en tracé dans `vector/path_ops.py`. Le canevas devient une vue du document. Comportement inchangé.

Éditeur vectoriel : `vector_editing_mixin.py` remplacé par un contrôleur `VectorEditorController` (`controllers/vector_editor.py`) : import SVG / DXF, insertion et modification, alignement, imbrication, série, gabarit et générateurs agissent sur le document, avec des boîtes de dialogue simulables dans les tests. Panneau des propriétés dans `ui/vector_editor/properties_panel.py`, calculs d'alignement, de répartition et d'ancrage dans `vector/arrange.py`. Comportement inchangé, vérifié pas à pas sur 33 actions de l'éditeur.

Séparation couleur / verre : `separation_mixin.py` supprimé. L'ouverture, la rotation et le retrait de l'image, le rafraîchissement des aperçus et l'export passent dans `SeparationController`, avec des boîtes de dialogue simulables dans les tests ; l'onglet `SeparationTab` affiche lui-même aperçus, nom du fichier et résolution ; le test du gain de point rejoint `JobController`, à côté du motif aller/retour. Comportement inchangé, vérifié dans la fenêtre (chargement, aperçus, rotation, test du gain, export, suppression).

Graver une image : `image_processing_mixin.py` supprimé, la fenêtre n'hérite plus que de `WindowControllerMixin`. Le traitement et le tramage sortent de `workers.py` dans `image/dithering.py`, sans Qt (pixels identiques, vérifiés sur 144 traitements et 60 vignettes de comparaison) ; la grille du test du gain de point dans `image/gain_test.py`. Chargement, rotation, retrait, proportions, traitement dans un thread et comparaison des algorithmes passent dans un contrôleur `ImageController` ; la résolution (lignes/mm, DPI, focale) est tenue à jour par le cadre `ResolutionBox` lui-même, qui prend la focale transmise par les Paramètres Machine au lieu de la relire dans le modèle. Comportement inchangé, vérifié dans la fenêtre.

Fenêtre principale : `WindowControllerMixin` remplacé par des objets, la fenêtre n'hérite plus d'aucun mixin. Les onglets (affichage, onglets facultatifs du menu Affichage, plein écran, panneau du bas, séparateurs) passent dans `MainTabs` (`ui/app/tabs.py`), l'affichage des résultats du job et de l'état du graveur dans `JobDisplay` (`ui/app/job_display.py`), « Pivoter », « Supprimer » et les miroirs de la barre d'outils dans `ImageToolbarActions` (`ui/app/image_actions.py`) ; `WindowController` garde les menus, le thème, la langue, l'aide, la caméra, les fenêtres de réglages, la résolution et les outils de dessin. Ce qui s'enregistre et se restaure (réglages machine au démarrage et à la fermeture, champs d'un profil machine, état d'un projet, recopie des calques dans le matériau choisi) passe dans `WindowState` (`ui/app/window_state.py`). Les menus sont abonnés une fois toute la fenêtre construite. Comportement inchangé, vérifié dans la fenêtre (onglets, plein écran, panneau du bas, génération, barre d'outils de l'image, outils de dessin, réglages, focale, thème).

Stencil Studio : découpé comme Laser Studio en modèles (`models/` : photo et repères, réglages enregistrés), contrôleurs (`controllers/` : API de calcul, fenêtre dans Laser Studio) et interface (`ui/` : page web, fenêtre Qt, fenêtre séparée, couleurs) ; le serveur local est dans `server.py`, la police et le modèle de détourage dans `resources/`. Les réponses de l'API sont identiques (vérifié sur 38 requêtes). Le Studio n'importe plus rien de Laser Studio : il reçoit ses couleurs, sa langue et ses messages, et annonce ses exports. Seul, il se lance par `python -m stencil_studio`. Le rangement de ses exports dans les calques passe dans `controllers/stencil_import.py` côté Laser Studio, par le modèle des calques. Copies inutiles des traductions supprimées.

Fenêtre principale : déplacée dans `ui/app/main_window.py` et réduite à l'assemblage (1 077 → 466 lignes). Chaque partie de l'interface a son builder (`ui/…/builder.py`) qui crée la vue et sa logique et les relie, sans connaître la fenêtre. L'onglet de l'éditeur vectoriel devient une vue à part (`ui/vector_editor/tab.py`, `VectorEditorTab`), ses actions et le choix de l'outil de dessin passent par `VectorEditorController`. Les alias historiques des champs (`spin_w`, `chk_homing`, `txt_console`…) sont supprimés : on lit la page ou le modèle (`size_mm()`, `bind_settings()`, `ConsoleTab.gcode()`…). La zone de travail de l'éditeur suit directement le modèle de la machine. Comportement inchangé, vérifié dans la fenêtre.

Préférences : toutes les lectures et écritures des réglages mémorisés (thème, langue, onglets, séparateurs, projets récents, dernier port, profils machine, caméra…) passent par `core/preferences.py`, qui convertit les valeurs relues et écrit tout de suite. Les tests utilisent des préférences en mémoire au lieu de simuler QSettings. `grbl/` n'importe plus Qt, et un test vérifie qu'aucun dossier de calcul n'importe QtWidgets.

Tests : la vraie fenêtre est vérifiée hors écran par `tests/test_main_window.py` (onglets et plein écran, panneau du bas, outils de dessin, barre d'outils de l'image, génération et affichage du G-Code, résolution et focale, thème et langue, fermeture, projet, export de Stencil Studio), avec des préférences en mémoire.

Fondations : `vector_layers.py` (réexportations de l'ancien éditeur vectoriel) supprimé, chacun importe depuis le vrai module ; l'ancien nom `LayerManager` disparaît au profit de `LayersModel`. `workers.py` devient `controllers/workers.py`, sans ses réexportations. `WindowController` ne va plus chercher d'attributs de la fenêtre par leur nom : pages de réglages et onglets du menu Outils lui sont inscrits, la résolution est branchée sur la matrice de test et la Séparation à leur création.

Éditeur vectoriel : le canevas (`canvas.py`, 2 430 → 1 000 lignes) confie ses outils de la souris à des objets à part (`ui/vector_editor/tools/` : accroche, dessin, mesure, nœuds, déplacement, poignée du texte sur contour), qui gardent chacun leur état ; le menu du clic droit, le texte sur contour et les opérations sur une sélection groupée ont aussi leurs fichiers. Comportement inchangé, vérifié pas à pas sur 51 interactions souris et clavier et 30 opérations du document ; nouveaux tests avec de vrais événements souris et clavier.

Robustesse : les erreurs qui disparaissaient sans trace (sauvegarde automatique du projet et de la file d'attente, lecture de `$$`, clic sur la matrice de test, objets illisibles à l'annulation ou au collage, élément SVG illisible à l'import, aperçu de la bibliothèque…) sont écrites dans le journal de débogage ; les autres silences sont expliqués, et un test empêche les nouveaux `except Exception` muets. Les tests qui construisent la fenêtre n'écrivent plus dans les réglages de l'utilisateur.

### Corrigé
Graveur sans homing : un G-Code généré avant la connexion gardait le « $H » du début (« Inclure $H » est coché par défaut), que GRBL refusait (error:5) : le travail s'arrêtait juste après le premier déplacement. Quand le graveur n'a pas de homing ($22 à 0 ou absent), le $H n'est plus envoyé, et la console l'indique ; le G-Code affiché ne change pas.

Aperçu 2D : un G-Code importé sans repère de calque (par exemple celui de LaserGRBL) qui ressemble à un balayage s'affichait toujours en vert, quelle que soit la matière choisie. Il prend maintenant la couleur de brûlure de la matière, comme une gravure d'image, et le carré de la légende suit.

« Reprendre » après un arrêt d'urgence : le bouton restait grisé sans explication, car le graveur passe en alarme. Il reste cliquable et explique qu'il faut d'abord faire un homing ou déverrouiller ($X) ; ensuite, la reprise repart au point exact de l'arrêt. Le bouton vert de reprise (F8), qu'on cherche naturellement après un arrêt, relance aussi le travail interrompu (il n'envoyait que la reprise après pause, sans effet). La fenêtre « Job interrompu » l'indique, sans l'icône ⏩ que sa police n'affichait pas. À la reprise, la Visualisation 2D garde le job entier et le tracé rouge déjà gravé, qui continue d'avancer (elle n'affichait plus que le reste du job, mal rendu).

Éditeur vectoriel : changer la taille du plateau (autre profil machine, Paramètres du graveur) laissait les objets dessinés au mauvais endroit, décalés en hauteur, jusqu'au prochain redessin ; ils restent maintenant à leur place sur le plateau.

Sécurité : un G-Code (fichier d'un autre logiciel, console retouchée) qui modifierait la configuration du graveur ($130=…, $RST=*, $N0=…) ou demanderait une puissance au-delà du S-Max n'est envoyé ou ajouté à la file qu'après confirmation, lignes en cause affichées. Un projet dont l'image dépasse 89 millions de pixels est refusé avant d'être décodé, au lieu de saturer la mémoire. F7 et F8 (pause, reprise) sont sans effet graveur déconnecté.

Éditeur vectoriel : le bouton « Fond caméra » a de nouveau son icône (elle manquait dans les icônes livrées avec l'application, comme celle du menu Caméra).

Visualisation 2D pendant une gravure : le tracé « déjà gravé » ne prend plus d'avance sur le laser quand le G-Code (importé ou retouché dans la console) contient des commentaires indentés ou des lignes qui ne sont pas du G-Code ; l'aperçu compte les lignes comme l'envoi au graveur.

Pendant une gravure, plus rien ne peut s'intercaler dans l'envoi : « Envoyer au laser » pendant la file d'attente, « Répéter », les flèches de déplacement, la console, le cadrage, le homing ou la lecture des réglages $$ sont refusés avec le message « Graveur occupé ». Avant, une commande glissée au milieu d'un job pouvait l'arrêter net (position perdue), et un second envoi mélangeait ses lignes avec celles du premier.

Le homing n'est compté comme fait qu'une fois réussi : s'il finit en alarme (fin de course non atteinte), s'il est refusé ou s'il n'a pas pu partir, l'avertissement « machine non référencée » réapparaît avant la gravure.

Éditeur vectoriel : la liste « Calque » des propriétés n'est plus coupée ; le bouton « Connecter GRBL » non plus.

Thème New Dusk : le texte de la barre d'avancement de la gravure (« Gravure : 42 % ») n'est plus rogné.

Thèmes : les flèches des champs numériques s'affichaient en petits carrés ; ce sont maintenant des chevrons à la couleur du thème. Les boutons « Générer le G-code » et « Importer SVG / DXF » prennent les couleurs du thème (le second n'est plus vert).

Gravure saccadée : la tête ne s'arrête plus à chaque allumage du laser. Le G-Code envoyait la puissance sur des lignes à part (« M4 S500 », « S0 », « M5 » autour de chaque segment ou de chaque contour), et GRBL vide son tampon de mouvements à chaque ligne de ce genre : la tête marquait un temps d'arrêt à chaque allumage et à chaque extinction, et la gravure durait bien plus que la durée estimée (calques vectoriels, découpe, matrice de test, image en M3). La puissance voyage maintenant sur chaque mouvement, la commande laser n'est envoyée qu'une fois et M5 à la fin. Le G-Code est aussi plus compact (mots inchangés non répétés, nombres sans zéros inutiles, espaces et commentaires non envoyés) : deux à trois fois moins d'octets sur la liaison série, qui n'est plus en retard sur la gravure dans les zones denses d'une image. Ce qui est gravé ne change pas.

Configuration GRBL : seuls les réglages numériques ($110=6000…) sont importés et envoyés à la carte, sans leur commentaire. Un fichier de réglages ne peut plus effacer la configuration ($RST=*), ajouter une ligne exécutée au démarrage de la carte ($N0=…, qui pouvait allumer le laser), déplacer la tête ($J=…) ni la mettre en veille.

Stencil Studio : son serveur local n'accepte plus que sa propre page (nom d'hôte et jeton vérifiés). Un site web ouvert dans un navigateur pendant que Laser Studio Pro tourne pouvait effacer les préréglages du Studio ou lire l'image chargée.

Récupération après plantage : si la sauvegarde automatique ne peut pas être ouverte, elle est gardée pour un nouvel essai (elle était supprimée).

Générateur de boîte : un décor SVG est lu comme par « Importer » (transformations des groupes, cadrage du `viewBox`, unités ; éléments cachés et contenu de `<defs>` écartés). Un SVG d'Inkscape dont les calques sont décalés arrivait en morceaux mal placés.

Préréglages du générateur de boîte : enregistrés sans risque de perte (un disque plein ou un arrêt en cours d'écriture laisse l'ancien fichier intact).

Stencil Studio : le modèle de détourage téléchargé est vérifié (empreinte SHA-256) ; un fichier corrompu n'est plus gardé en cache, ce qui bloquait la détection du sujet pour de bon.

Durées estimées : une seule présentation partout (« 46 s », « 3 min 12 s », « 2 h 05 min », unités traduites), avec des heures au-delà d'une heure. La matrice de test et le motif aller/retour ajoutent maintenant la même marge de 15 % (accélérations) que les jobs ; l'estimation rapide (« Estimer ») reste sans marge (#119).

Puissance des matrices de test et de la découpe SVG autour de l'image : arrondie au plus proche, comme partout ailleurs. Avec S-Max = 255, une case à 10 % grave en S26, comme un calque réglé à 10 % (elle gravait en S25). La découpe SVG autour de l'image suit la commande laser (M3 / M4) du calque de découpe, sinon celle de la Configuration GRBL, comme les calques vectoriels : elle envoyait toujours M3 (#118).

Macros : le bouton « Macros… » du panneau des actions de job reste actif graveur déconnecté (on prépare ses macros sans graveur branché) ; dans l'éditeur, les boutons de la liste sont en colonne et leurs libellés lisibles en entier.

Envoi d'un job : une réponse « ERROR: » (renvoyée par certains clones de GRBL) arrivant pendant l'attente des derniers « ok » arrête maintenant la machine, comme pendant le reste de l'envoi ; elle était ignorée.

Titre de la fenêtre principale traduit (il restait en anglais quelle que soit la langue).

Stencil Studio : l'autotest (`selftest.py`) échouait. Ses tests de séparation par couleur dataient d'avant le passage automatique aux tons pour les photos ombrées et d'avant la règle « le nombre de plaques demandé est toujours respecté » avec la pipette ; ils utilisent maintenant une image en aplats, comparent les couleurs avec une tolérance, et vérifient aussi ces deux règles. Il est lancé par la suite de tests (`tests/test_stencil_selftest.py`).

Stencil Studio : les calques créés pour un pochoir multicouche (`LAYER_n`) n'apparaissaient pas tout de suite dans l'onglet Calques et n'étaient pas mémorisés dans le profil de la machine : ils passent maintenant par le modèle des calques. Le message « Chargement de Stencil Studio… » suit la langue de l'application (il restait en français). La fenêtre séparée (repli quand le moteur web ne peut pas être chargé) affiche bien la page.

Caméra : le fond de l'éditeur vectoriel est de nouveau redressé sur tout le plateau (l'image apparaissait minuscule et déplacée : la projection `warp_to_bed` utilisait la matrice dans le mauvais sens).

Stencil Studio : quand l'import d'un fichier exporté vers Laser Studio échouait (aucun calque, fichier illisible…), l'import standard prévu en secours plantait lui aussi, et le fichier n'arrivait jamais dans l'éditeur vectoriel. Il passe maintenant par l'import de l'éditeur vectoriel, qui explique le problème.

Gravure remplie des calques vectoriels avec surbalayage : entre deux lettres proches (ou deux objets séparés de moins de deux fois le surbalayage), la tête dépassait la lettre puis revenait en arrière pour reprendre son élan avant la suivante. La ligne est maintenant gravée d'une traite, laser éteint entre les lettres, avec le surbalayage aux deux bouts seulement (comme la gravure d'image). Les zones gravées sont inchangées.
La gravure d'une image utilisait parfois une ancienne puissance (30 %) au lieu de celle du calque de gravure, après un changement de profil machine.

Installation et compilation :

- numpy 2 (au lieu de numpy 1.26) : l'application s'installe avec Python 3.10 à 3.14, donc avec le Python fourni par les distributions récentes (Debian 13, Fedora 41+, Ubuntu 25.04+), sans installer Python 3.12 à côté.
- OpenCV sans interface graphique (`opencv-python-headless`) et fichiers Qt inutilisés retirés de l'exécutable : environ 170 Mo de moins une fois installé.

## [2.5.0] — 2026-11-01

### Ajouté
Stencil Studio : intégration d'un nouvel espace de travail complet dédié à la création et à l'optimisation de pochoirs et de designs vectoriels et matriciels avancés :

Trame par point et par ligne : conversion artistique de vos images en motifs de points ou de lignes tramés prêts pour la gravure.

Effet Low Poly : transformation géométrique automatisée d'images en polygones pour des rendus modernes et stylés.

Générateur de boîte complète avec éclairage : conception automatisée de boîtiers sur mesure intégrant des logements et passages optimisés pour l'éclairage LED, les alimentations et l'assemblage par encoches.

Outils de personnalisation et d'export direct vers le flux de travail de Laser Studio Pro.

Accès direct Stencil Studio : ajout d'un bouton dédié dans la barre de menus principale pour un lancement instantané de l'outil.

### Modifié
Interface et Navigation : réorganisation de la barre de menus pour intégrer harmonieusement les accès rapides aux différents studios et outils de configuration.

## [2.4.0] — 2026-10-20

### Ajouté
- **Imbrication automatique (nesting)** : le bouton « 🧩 Imbrication auto » de l'éditeur vectoriel range les pièces sélectionnées (ou tous les objets des calques actifs) sur une feuille aux dimensions voulues pour gaspiller le moins de matière possible. Les pièces sont placées de la plus grande à la plus petite, en bas à gauche d'abord, avec la forme réelle des contours (une petite pièce se glisse dans le creux d'un « L ») ; rotations au choix (aucune, 0°/90°, par quarts de tour, tous les 45°), écart entre pièces, marge au bord de la feuille et précision de la grille réglables. Un trou ou un détail gravé reste avec sa pièce et tourne avec elle (regroupement par inclusion). Les pièces qui n'ont pas trouvé de place restent où elles sont et sont comptées. Annulable avec Ctrl+Z. Mesuré : 40 pièces sur 400 x 400 mm en moins d'une seconde à la précision normale.
- **Ordre de découpe sûr** (réglage « Configuration GRBL », activé par défaut, enregistré dans le projet) : les calques de gravure et de marquage passent avant les calques de découpe, et dans un calque de découpe les contours intérieurs (trous, détails) sont coupés avant ceux qui les contiennent. La pièce ne bouge ni ne bascule avant que ses détails soient faits. Décoché, le G-Code reste strictement identique à celui des versions précédentes.
- **Netteté dans les réglages photo** (Image / Filtres, après le gamma) : accentuation des contours avant le tramage (0 à 100), proportionnelle à la résolution de gravure, prise en compte par l'annulation, le projet, la comparaison des algorithmes de tramage et l'onglet Séparation. À 0, le résultat est identique à avant.
- **Tests** : ordre de découpe, imbrication (aucune collision, espacement et marges, rotations, emboîtement dans les creux, groupes rigides), netteté, et un contrôle qui détecte tout nom utilisé sans être importé. La suite compte 329 tests.

### Modifié
- **Menus** : « Paramètres Machine », « Machine & Profils », « Configuration GRBL » et « Matrice de test » sont dans la barre de menus, dans cet ordre, entre « Fichier » et « Langue ». Chacun ouvre une fenêtre non modale dont la taille et la position sont mémorisées ; le bouton « Enregistrer comme focale machine » ouvre la fenêtre « Paramètres Machine ». La colonne de gauche ne garde que Image / Filtres, Dimensions & Origine et Calques.
- **Homing automatique** : coché d'office dans « Configuration GRBL ».
- **Image insérée à sa taille d'origine** (et non plus à 100 mm d'office) : d'après la résolution enregistrée dans le fichier (PNG, JPEG...), 96 DPI à défaut ; réduite, proportions conservées, si elle dépasse la zone de travail de la machine (un message l'indique dans la console).
- **Éditeur vectoriel : flèches du clavier** pour déplacer la sélection de 1 mm (Maj : 10 mm ; Alt : 0,1 mm), objets groupés ensemble ; une touche maintenue ne compte que pour un « Annuler ». Sans sélection, les flèches font défiler la vue comme avant.

### Corrigé
- **Gravure vectorielle en remplissage : zones non gravées aux croisements.** Tous les contours d'un calque étaient mélangés dans une seule règle « pair-impair » : deux objets qui se chevauchent (traits qui se croisent, lettres rapprochées, formes superposées) s'annulaient là où ils se recouvrent et laissaient un vide. Chaque objet garde maintenant sa propre règle (ses trous sont conservés), puis les objets sont réunis.
- **Gravure vectorielle en remplissage : contours en escalier et petits traits cassés.** Le décalage aller/retour (Configuration GRBL) ne s'appliquait qu'aux images : les lignes de remplissage parcourues en sens retour restaient décalées de deux fois le retard du laser. Il s'applique maintenant aussi au remplissage vectoriel ; règle-le avec le test aller/retour. À 0, le G-Code est inchangé.

### Migration
- Aucun format n'est cassé : la netteté vaut 0 et l'ordre de découpe sûr est activé par défaut pour les anciens projets (voir la note ci-dessus : décoche-le pour retrouver l'ancien ordre exact).

Fichiers modifiés :
app_utils.py, workers.py, image_processing_mixin.py, ui_setup_mixin.py, project_io_mixin.py, gcode_generation_mixin.py,
vector_layers.py (remplissage, flèches), vector_editing_mixin.py, settings_window.py, i18n.py — nouveaux modules : image_filters.py, image_size.py, vector_order.py, vector_nudge.py, nesting.py,
nesting_apply.py, nesting_dialog.py — nouveaux tests : tests/

## [2.3.0] — 2026-10-11

### Ajouté
- **Import DXF dans l'éditeur vectoriel** : le bouton « Importer SVG / DXF » (et le glisser-déposer d'un fichier `.svg` ou `.dxf` sur la fenêtre) accepte maintenant les DXF texte (ASCII). Lecteur intégré, sans dépendance : lignes, polylignes (avec arrondis), cercles, arcs, ellipses, splines, et blocs (`INSERT`, imbriqués, avec rotation, échelle, symétrie et réseaux). Les unités du fichier (`$INSUNITS`) sont converties en mm. Les lignes séparées qui se touchent sont réunies en contours (fermés si le contour se referme), ce qui permet de graver en remplissage ou de découper proprement. Chaque tracé devient un objet indépendant sur le calque par défaut. Les éléments non gérés (textes, hachures, cotes…) sont ignorés et listés après l'import ; les DXF binaires sont refusés avec un message explicite.
- **Générateur de boîte à encoches** (bouton « 📦 Générateur de boîte » de l'éditeur vectoriel) : dimensions X, Y, Z extérieures ou intérieures, épaisseur du matériau, compensation du trait (kerf), largeur de doigt, couvercle ou boîte ouverte, espace entre les pièces. Crée les panneaux sur le calque de découpe, disposés sur la zone de travail, et un décor optionnel (texte ou fichier SVG, taille, position) gravé sur les faces de ton choix. Les panneaux s'emboîtent sans chevauchement ni trou, vérifié en 3D pour de nombreuses combinaisons de dimensions. Annulable avec Ctrl+Z. La fenêtre défile sur les écrans peu hauts : le résumé et les boutons Valider / Annuler restent toujours visibles en bas.
- **Décalage aller/retour** (Paramètres G-Code, à côté du surbalayage) : la mécanique et le délai d'allumage du laser font que les lignes gravées en balayage retour tombent à côté de celles de l'aller, ce qui rend les contours verticaux flous. Un réglage en mm (-2,00 à +2,00) décale les lignes retour ; il est mémorisé dans le profil de la machine active.
  Le bouton **« Générer le test aller/retour »** crée un motif de 17 colonnes numérotées (de -0,40 à +0,40 mm, par pas de 0,05) : la colonne au bord le plus droit donne la valeur à saisir. Réglé à 0, le G-Code est strictement identique à celui des versions précédentes.
- **Assistant de calibrage du gain de point** (onglet Séparation Couleur / Verre, bouton « Tester le gain de point… ») : génère une grille à graver sur le verre, avec une ligne par valeur du curseur « Gain de point » (0, 5, 10, 15, 20) et 11 colonnes de 0 % (peinture intacte) à 100 % (verre dégagé), à la résolution, vitesse et puissance actuelles et en miroir si le miroir est actif. On repère la ligne dont les cases passent régulièrement du noir au clair et on règle le curseur dessus.
- **Tests automatiques** : fin de job (faux GRBL), moteur de séparation (recadrage, gain de point, calque couleur, simulation du rétro-éclairage, PDF 1:1), écrivain de fichiers en arrière-plan, autosave, décalage aller/retour et motifs de calibrage, registre tu/vous des traductions. La suite compte 245 tests.

- **Outil `tools/check_ui_attributes.py`** : détecte un widget ou une méthode privée utilisé dans un fichier mais construit dans aucun (typiquement un `ui_setup_mixin.py` resté à l'ancienne version alors que `image_processing_mixin.py` a été mis à jour : `AttributeError` au moment où la ligne est atteinte). Un test le lance sur tout le projet.

### Modifié
- **« Machine & Profils » et « Configuration GRBL »** : ces deux réglages, propres à la machine, quittent la colonne de gauche et passent dans la barre de menus, entre « Fichier » et « Langue ». Un clic ouvre une fenêtre non modale (la fenêtre reste ouverte pendant que tu travailles) dont la taille et la position sont mémorisées. Les messages d'avertissement sur le surbalayage parlent désormais du menu « Configuration GRBL » au lieu d'un onglet.
- **Barre d'outils de l'éditeur vectoriel sur deux lignes** : « + Texte », « + Forme », « Importer SVG / DXF », « Générateur de boîte » et « Plein écran » en haut ; « Modifier sélection », « Pivoter », « Dupliquer », « Supprimer », « Annuler » et « Refaire » dessous. Les libellés ne sont plus tronqués (une seule ligne de 11 boutons demandait environ 1 500 px).
- **Bouton « Générer le G-Code »** : hauteur réduite (marge intérieure de 3 px au lieu de 10 px).
- **Fin de job** : l'application n'annonce « terminé » qu'une fois GRBL revenu à l'état Idle (GRBL répond « ok » dès qu'il a accepté une ligne, pas quand le mouvement est fini). Tant que la machine est en mouvement, l'attente n'a pas de limite ; une alarme, une absence de réponse de GRBL (8 s) ou un arrêt demandé la terminent comme non propre. Les erreurs GRBL reçues en fin de job sont consignées dans la console.
- **Sauvegardes hors du fil de l'interface** : l'encodage PNG de l'image, le JSON et l'écriture disque de l'autosave et de la file d'attente se font dans un thread à part (mesuré : environ 0,6 s pour une image de 3000 px et 1,3 s à 5000 px ; jusqu'à 0,4 s à chaque modification d'une file de 60 Mo). L'application attend la fin des écritures à la fermeture, et un échec (disque plein…) est signalé une fois dans la console au lieu d'être ignoré.
- **Traductions** : les boîtes de dialogue de l'éditeur vectoriel (Redimensionner, Modifier le texte, Insérer une forme : 28 textes) suivent maintenant la langue choisie ; le tutoiement est harmonisé en français, allemand et espagnol (38 textes), avec un test qui empêche le retour du vouvoiement.

### Corrigé
- **Largeur de la colonne de gauche** : deux causes empêchaient de régler sa largeur avec le séparateur. (1) La liste « Matière » (Image / Filtres) imposait la largeur de son libellé le plus long (62 caractères en français, 85 en allemand) : elle a maintenant une largeur minimale courte, sa liste ouverte reste assez large pour tout lire, et un test signale toute liste à textes longs sans réglage de taille. (2) Le centre n'avait pas de largeur minimale explicite : la barre d'outils de l'éditeur vectoriel (11 boutons, environ 1 500 px) lui imposait une très grande largeur minimale, et la colonne de gauche ne pouvait plus être élargie. Le centre a maintenant une largeur minimale de 480 px ; plus étroit, il serre simplement ses boutons.
- **Arrêt pendant un job** : un Reset ou un Arrêt d'urgence était rapporté comme une fin normale (message « Terminé », et la file d'attente enchaînait sur le job suivant). C'est désormais une interruption.
- **Port fermé en fin d'envoi** : une liaison perdue pendant l'attente des derniers « ok » n'est plus rapportée comme une fin propre.
- **Surbalayage en pourcentage** : le mode « Pourcentage » n'était pas reconnu en anglais, allemand et espagnol (la distance fixe était utilisée à la place). Il l'est dans toutes les langues.

- **Résolution de gravure de l'onglet Séparation** : le libellé « Résolution de gravure : … DPI » restait figé sur 254 DPI (valeur par défaut) dès qu'on réglait la résolution en DPI ou d'après la focale, car ces deux modes modifient le champ lignes/mm sans émettre de signal. Il suit maintenant toujours Image & Filtres, y compris au démarrage, et la tonalité de l'image chargée est renvoyée quand la résolution change.
- **Changement de machine** : les réglages de calques de la nouvelle machine pouvaient être remplacés par ceux de l'ancienne juste avant d'être appliqués (des signaux émis pendant le changement de focale déclenchaient l'enregistrement). Les calques du profil sont maintenant lus avant tout changement, et l'enregistrement automatique est suspendu pendant l'opération.

### Migration
- Aucun format n'est cassé : le décalage aller/retour vaut 0 par défaut et les anciens profils machine, projets et files d'attente se chargent comme avant.

Fichiers modifiés :
app_utils.py, workers.py, gcode_generation_mixin.py, ui_setup_mixin.py, machine_profiles_mixin.py,
separation_mixin.py, project_io_mixin.py, job_queue_mixin.py, vector_layers.py, vector_editing_mixin.py, i18n.py —
nouveaux modules : dxf_import.py, vector_import.py, box_generator.py, box_dialog.py, settings_window.py — nouveaux tests : tests/

## [2.2.0] — 2026-10-04

### Ajouté
- **Image / Filtres — sélecteur « Matière »** : liste placée juste au-dessus de « Inverser Couleurs ».
  « Fond noir » (aluminium anodisé, verre peint, ardoise, acrylique noir : le laser éclaircit ce qu'il brûle) active l'inversion ; « Fond clair » (bois, carton, cuir : le laser noircit ce qu'il brûle) la désactive.
  Le sélecteur ne fait que cocher/décocher « Inverser Couleurs » : la case reste modifiable à la main et le miroir reste indépendant.
  Le choix est enregistré dans le projet (un ancien projet le déduit de son inversion), pris en compte par Annuler/Rétablir, et remis sur « fond clair » par la réinitialisation des réglages image.
  L'alerte de confirmation avant gravure d'une image rappelle la matière, par exemple « Matière : fond noir (négatif activé) » ; elle reflète l'état réel de la case et signale donc une incohérence. Traduit en FR / EN / DE / ES.
- **Calques — réglages mémorisés par machine** : mode, puissance, vitesse, passes, pas de remplissage (et son lien à la focale) et état actif de chaque calque sont rangés dans le profil de la machine active.
  Enregistrement 0,6 s après chaque modification et à la fermeture (donc aussi après un plantage) ; restauration complète des calques au démarrage (noms, couleurs, calques ajoutés).
  En changeant de machine en cours de session, seuls les réglages de l'autre machine sont appliqués, aux calques existants (par identifiant puis par position) : aucun calque n'est ajouté, supprimé ni renommé, pour que les objets du canevas restent rattachés à leur calque. « Nouvelle machine » et « Mettre à jour » incluent les calques. Les anciens profils sans calques mémorisés ne changent rien.
- **Onglet « Séparation Couleur / Verre »** : à partir d'une image couleur, produit le calque noir à graver (tonalité envoyée à Image / Filtres, qui applique luminosité, contraste, gamma, tramage et résolution), le calque couleur à imprimer à la même taille physique, une simulation du rétro-éclairage, et un PDF A4 à l'échelle 1:1 avec repères de coin. Réglages : recadrage, gain de point, miroir à l'impression.
  À l'import, les réglages « verre » (matière fond noir, négatif, miroir horizontal) sont appliqués puis restitués au chargement d'une image classique.
- **Tests automatiques** (dossier `tests/`, `python -m unittest discover tests -v`) : génération du G-code d'image rejouée comme GRBL, écriture atomique, reset/référencement, mémorisation des calques par machine, contrôle des traductions.
- **Outil `tools/check_translations.py`** : rapport sur les clés jamais utilisées, les textes d'interface écrits en dur, les valeurs identiques entre langues et le mélange tutoiement/vouvoiement.

### Modifié
- **Éditeur vectoriel — vue** : la vue se cadre et se centre automatiquement sur le SVG importé (import SVG et PNG → SVG) ainsi qu'à l'entrée et à la sortie du plein écran. Le zoom s'ajuste à l'objet (plafonné pour les très petits objets).
- **Interface — panneau du bas** : le panneau Position machine / Jog / Commandes / Console GRBL n'est affiché que dans « Visualisation 2D G-Code », « Console / G-Code » et « File d'attente ». Il reste visible tant qu'un job est en cours, quel que soit l'onglet (Pause, Reset et Arrêt d'urgence toujours accessibles). Sa hauteur réglée est mémorisée.
- **RESET / ARRÊT D'URGENCE** : les deux boutons passent par une seule fonction commune.
- **Traductions** : message de fin de file d'attente et description de la fenêtre « À propos » désormais traduits ; deux clés définies en double dans `i18n.py` supprimées.

### Corrigé
- **Gravure d'image — puissance appliquée au mauvais segment** : à chaque changement de puissance, le G-code envoyait le déplacement jusqu'à la frontière avec la puissance du segment *suivant* (GRBL applique le `S` d'une ligne à son propre déplacement). Une ligne sur deux, les zones à conserver étaient gravées et celles à graver épargnées ; en balayage retour (droite → gauche), la frontière était en plus décalée d'un pixel (motif en peigne). Corrigé et couvert par un test qui rejoue le G-code.
- **Reset / Arrêt d'urgence en mouvement** : GRBL perd sa position lorsqu'il est réinitialisé alors que la machine bouge. Le statut « référencé » est maintenant retiré (un message l'indique dans la console) et un nouveau homing est demandé avant le job suivant. Un reset fait machine à l'arrêt ne change rien.
- **Sauvegardes** : l'autosave, la file d'attente et la sauvegarde manuelle du projet s'écrivent maintenant de façon atomique (fichier temporaire puis remplacement) ; un plantage, une coupure ou un disque plein en cours d'écriture ne laisse plus un fichier tronqué.
- **Chargement de projet** : l'état mémorisé par l'onglet Séparation est réinitialisé ; charger ensuite une image dans Images / Tramage ne remet plus à tort l'ancien négatif, miroir et matière par-dessus ceux du projet.
- **Homing (`$H`)** : la réponse n'est plus coupée au bout de 2 s pendant que la machine se déplace (délai porté à 90 s pour les commandes `$H…`).
- **File d'attente** : noms de jobs désormais uniques (deux jobs ajoutés dans la même seconde empêchaient de sauvegarder le nouvel ordre après un glisser-déposer) ; la barre de progression ne divise plus par zéro.
- **Console GRBL** : la flèche Bas n'efface plus ce que tu es en train de taper.
- **Interface** : un libellé à masquage automatique sans parent ne s'affiche plus comme une fenêtre isolée avant sa mise en page.
- **Aperçu 2D** : quand « Aperçu en négatif » est décoché, la gravure noire était illisible sur le fond sombre. Elle est maintenant simulée sur un fond clair (matériau), avec les découpes et contours toujours visibles par-dessus.

### Migration
- Aucun format n'est cassé : les projets, profils machine et files d'attente existants se chargent normalement (les clés ajoutées, `material_bg` et `layers`, ont une valeur de repli).
- Au premier lancement, les calques gardent leurs valeurs par défaut jusqu'à la première fermeture de l'application (les profils existants n'ont pas encore de calques mémorisés).
- Les G-codes d'image générés avec une version antérieure sont à régénérer (voir la correction de la puissance par segment).

Fichiers modifiés :
app_utils.py, workers.py, image_processing_mixin.py, ui_setup_mixin.py, project_io_mixin.py,
gcode_generation_mixin.py, laser_control_mixin.py, job_queue_mixin.py, machine_profiles_mixin.py,
usb_controller.py, widgets_extra.py, separation_mixin.py, i18n.py — nouveaux : tests/, tools/

## [2.1.0] — 2026-09-28

### Ajouté
- **Éditeur vectoriel — sélection multiple** : Ctrl + clic gauche ajoute un objet à la sélection (ou le retire s'il y est déjà). Le déplacement groupé fonctionne ensuite sur tout le groupe.
- **Éditeur vectoriel — regroupement** : clic droit → « Regrouper en un seul objet » (ou Ctrl+G) fusionne les objets sélectionnés en un seul tracé, à leur position exacte, déplaçable et redimensionnable d'un bloc. Annulable avec Ctrl+Z.
- **Calques — ordre modifiable** : boutons « ▲ Monter » / « ▼ Descendre ». L'ordre de la liste est l'ordre d'exécution des calques dans le G-Code (ex. gravure avant découpe).
- **Onglet Machine — aide aux drivers USB** : indication discrète avec liens officiels pour installer le driver du contrôleur (CH340, CP210x, FTDI) et rappel Linux (groupe `dialout`). Traduit en FR / EN / DE / ES.
- **Aperçu 2D — bouton de soutien** : petit bouton (logo) dans la barre d'outils, ouvre la page Ko-fi dans le navigateur. Nouvelle ressource `buy_me_a_coffee.png` à embarquer dans le build (`--add-data`).

### Modifié
- **Matrice de test (gravure)** : le champ « Lignes/mm » reprend automatiquement la valeur de l'onglet Image / Filtres (champ grisé, mise à jour en direct, quel que soit le mode de saisie : lignes/mm, DPI ou focale).
- **Image / Filtres** : la ligne « Écart : … » n'est plus affichée que pour signaler un réglage trop fin (< 0,9× la focale, risque de surgravure) ; masquée quand l'écart est correct ou recommandé.

### Corrigé
- **Matrice de test** : le champ « Puissance Min » (gravure) / « Puissance Unique » (découpe) existait mais n'était jamais affiché dans le formulaire.
- **Éditeur vectoriel** : Ctrl + clic n'ajoutait pas l'objet cliqué à la sélection existante.
- **Interface** : espace vide sous le bouton « Générer le G-Code » (les libellés de progression de génération se masquent maintenant quand ils sont vides ; même correction dans les deux autres onglets concernés).

### Build
- Ajouter `--add-data "buy_me_a_coffee.png;."` (Windows) / `--add-data "buy_me_a_coffee.png:."` (Linux) aux commandes PyInstaller.
- Supprimer `build/`, `dist/` et `LaserStudioPro.spec` avant de rebuilder, pour que le nouveau fichier de ressource soit bien pris en compte.

## [V2.0.0]

feat: Éditeur Vectoriel (redo/alignement/accroche), file d'attente persistante, GRBL complet, matériaux par machine, JPEG (v2.0.0)

## Ajouté :
- Éditeur Vectoriel : vrai Refaire (Ctrl+Y), alignement multi-objets
  (gauche/centre/droite, haut/milieu/bas) et distribution avec espacement
  égal (dès 3 objets, extrémités fixes), accroche à la grille pendant un
  déplacement (pas réglable en mm, préserve l'agencement relatif d'une
  sélection multiple en n'accrochant que l'objet réellement cliqué).
- File d'attente : réordonnancement des jobs par glisser-déposer, et
  persistance complète entre deux sessions (sauvegardée à chaque
  modification, restaurée au démarrage).
- Profils machine : import/export complet des réglages GRBL ($$) —
  lecture depuis la machine, envoi (avec confirmation, écrit en EEPROM),
  export/import en fichier texte ; capturés automatiquement par "Nouvelle
  Machine"/"Mettre à jour" comme le reste du profil.
- Base de matériaux (`materials_db`) propre à chaque profil machine —
  une nouvelle machine hérite de la liste active à sa création,
  personnalisable ensuite sans affecter les autres profils.
- Onglet PNG/JPEG → SVG (renommé) : accepte maintenant le JPEG en plus
  du PNG (le pipeline de conversion le gérait déjà nativement), glisser-
  déposer direct d'un fichier, et collage presse-papiers (Ctrl+V,
  pratique pour une capture d'écran).
- app_utils.py : nouvelle fonction get_autosave_dir() — dossier
  utilisateur toujours accessible en écriture (~/.local/share sous
  Linux, %APPDATA% sous Windows) pour l'autosave de projet et la file
  d'attente, plutôt que le dossier de l'exécutable (pouvait être en
  lecture seule une fois installé).

## Corrigé :
- Plantage au lancement (ImportError: get_autosave_dir) sur une
  installation où project_io_mixin.py avait déjà été mis à jour pour
  utiliser ce nouveau dossier utilisateur, sans que la fonction existe
  encore côté app_utils.py.

Fichiers modifiés :
app_utils.py, vector_layers.py, vector_editing_mixin.py, ui_setup_mixin.py,
i18n.py, job_queue_mixin.py, main_window.py, laser_control_mixin.py,
machine_profiles_mixin.py, png2svg_widget.py, project_io_mixin.py

## [1.7.0] - 2026-09-21

## Ajouté

Puissance minimum réglable dans la matrice de test (le champ existait déjà côté génération, il manquait sa ligne dans le formulaire).
Liaison focale automatique par calque (onglet Calques) : bouton 🔗/🎯 par calque pour lier son pas de remplissage à la taille du spot laser, avec pastille de qualité colorée.
Notification sonore de fin de job (2 bips), en plus du message déjà affiché.
Bouton de déverrouillage GRBL ($X) apparaissant automatiquement en état Alarm, toujours avec confirmation avant envoi.
Cases "Aperçu en négatif" et "Masquer les déplacements rapides G0" cochées par défaut.

## Corrigé

Focale (Paramètres Machine) : Lignes/mm, DPI et pastille de qualité d'Image & Filtres se recalculent systématiquement, quel que soit le mode de résolution actif.
Changement de profil machine : force le même rafraîchissement, qui ne se déclenchait pas si la nouvelle focale coïncidait avec l'ancienne.
Liaison focale par calque : posait le drapeau "lié" sans jamais appliquer la valeur de la focale au pas de remplissage.
Plein écran "Images / Tramage" : superposition visuelle du panneau de réglages par-dessus l'onglet réellement actif à la fermeture.
Aperçu image : régression de lenteur due à un cache de rendu mal adapté à un contenu changeant en permanence.
Windows : texte d'aide de "Paramètres Machine" pouvant dépasser l'espace disponible et bloquer le glisseur des séparateurs.

## [1.6.0]

feat: DRO temps réel, plein écran étendu, corrections rendu 2D (v1.6.0)

### Ajouté :
- Plein écran pour les onglets Images/Tramage, Visualisation 2D G-Code et
  Console/G-Code (même principe que l'Éditeur Vectoriel et PNG -> SVG).
- Plein écran Images/Tramage : panneau de réglages du tramage affiché à
  côté des aperçus, pour un retour en direct sans sortir du plein écran.
- DRO (position machine en temps réel) : état GRBL (Idle/Run/Hold/Alarm)
  et position X/Y/Z en direct, en jog comme en cours de job.
- Marqueur de position en direct sur l'aperçu 2D G-Code pendant le
  streaming.

### Corrigé :
- Éditeur Vectoriel : 3 messages restaient codés en dur en français au
  lieu de suivre la langue choisie.
- Aperçu 2D G-Code : les déplacements G1 à puissance nulle étaient
  affichés dans la couleur de la gravure réelle, rendant les deux
  indiscernables (visible entre les carrés de la matrice de test) ;
  affichés maintenant en gris pointillé, comme les G0.
- Couleur par défaut de la matrice de test / G-code importé : vert plus
  lumineux et contrasté (#00ff88 au lieu de #00cc66).
- Démarrage : la demande de restauration de sauvegarde automatique
  s'affichait avant que la fenêtre soit visible ; différée jusqu'à
  l'affichage réel de la fenêtre (évite un dialogue invisible bloqué en
  arrière-plan).

Fichiers modifiés :
usb_controller.py, workers.py, laser_control_mixin.py, job_queue_mixin.py,
gcode_generation_mixin.py, ui_setup_mixin.py, i18n.py, main_window.py,
vector_editing_mixin.py, app_utils.py

## [1.5.0]

### Ajouté
- **Utilitaire de conversion PNG vers SVG (Vectorisation)** :
  - Outil intégré permettant de transformer directement des images matricielles (PNG) en tracés vectoriels SVG.
  - Réglages fins de vectorisation : ajustement du seuil de tolérance (Noir/Blanc), simplification et lissage des contours, et filtrage du bruit.
  - Aperçu instantané du rendu vectoriel avant insertion dans le projet de découpe ou gravure.

## 🚀 Release v1.4.1

### ✨ Améliorations & Ergonomie

* **Positionnement dynamique à la souris :** Possibilité de sélectionner et de déplacer l'intégralité d'un fichier SVG directement sur le plan de travail.
* **Ajustement de précision (Offset X / Y) :** Ajout des contrôles de décalage X et Y pour affiner la position exacte de vos éléments vectoriels au millimètre près.

---
*Cette version apporte plus de souplesse dans la manipulation des calques vectoriels et accélère la préparation de vos projets.*

## [1.4.0]

### Ajouté
- **Traduction quasi complète de l'application** (Français, Anglais,
  Allemand, Espagnol) : quasiment toutes les boîtes de dialogue, messages
  d'erreur/confirmation et libellés de boutons de l'ensemble des onglets
  utilisent désormais le système `i18n.py` — 319 chaînes traduites au
  total, vérifiées une à une contre le dictionnaire (aucune clé manquante).

### Corrigé
- `1.3.1` : corrections du rendu 2D pour les calques vectoriels/texte/SVG
  (voir détails ci-dessous) et adresse e-mail Support mise à jour
  (`laserstudiopro.support@proton.me`).
- Coquille `QQMessageBox` (au lieu de `QMessageBox`) dans
  `laser_control_mixin.py`, qui aurait fait planter l'appli au clic sur
  "Connecter" sans port COM sélectionné.
- `UnboundLocalError` au démarrage : `legacy_svg_box` était utilisé avant
  sa création dans `ui_setup_mixin.py` (ordre des blocs corrigé).
- Rendu 2D des calques vectoriels/texte/SVG : plusieurs calques classés à
  tort comme "balayage raster" étaient fusionnés dans une seule image,
  produisant un rendu incohérent. Chaque calque raster est maintenant
  reconstruit séparément, teinté avec sa propre couleur.

## [1.3.0]

### Ajouté
- **Vérification du mode laser GRBL ($32)** à la connexion USB : avertit si
  ce réglage n'est pas activé (l'optimisation du G-Code en mode M4 suppose
  ce mode actif pour couper le laser pendant les déplacements rapides).
- **Sauvegarde automatique périodique** du projet en cours (toutes les
  5 minutes), avec proposition de récupération au démarrage suivant en cas
  de fermeture inattendue.
- **Historique des commandes manuelles** dans la console GRBL : flèches
  Haut/Bas pour rappeler les dernières commandes tapées.
- **Projets récents** : nouveau sous-menu dans Fichier pour rouvrir vite un
  projet déjà utilisé.
- **File d'attente de jobs** : empiler plusieurs G-Codes à envoyer au laser
  les uns après les autres, sans reconfigurer manuellement entre chaque.
- **Clic sur une case de la matrice de test** (aperçu 2D) : applique
  directement sa puissance/vitesse (ou nombre de passes) aux réglages de
  gravure/découpe courants.
- **Export/import des profils matériaux** en fichier `.json` séparé,
  partageable entre utilisateurs d'une machine similaire.

### Corrigé
- `load_project` utilisait par erreur la boîte de dialogue "Enregistrer"
  au lieu de "Ouvrir" pour choisir le fichier projet à charger.

## [1.2.0]

### Ajouté
- Début du support multilingue : nouveau menu **Langue** (entre Fichier
  et Aide) permettant de choisir Français ou English. Le changement
  s'applique au prochain démarrage de l'application.
- Nouveau module `i18n.py` : dictionnaire de traduction centralisé et
  fonction `tr()`, sans dépendance externe.
- Traduits pour l'instant : les menus Fichier/Langue/Aide et les 7 noms
  d'onglets du panneau de réglages. Le reste de l'interface (champs,
  boutons, messages) sera traduit progressivement dans les prochaines
  versions.

## [1.1.0]

### Ajouté
- Menu Aide → **Support** : contact par e-mail pour suggestions/problèmes.
- Menu Aide → **Buy me a coffee** : lien vers la page Ko-fi.
- Onglet **Image & Filtres** : valeurs numériques affichées en direct à
  côté des sliders Luminosité / Contraste / Gamma.
- Nouveau sélecteur **Résolution** (Lignes/mm, DPI, ou Focale laser) avec
  synchronisation automatique dans les deux sens entre les trois, plus
  un indicateur de qualité coloré comparant l'écart de lignes réglé à la
  focale du laser configurée.
- Nouveau champ **Taille du spot (focale)** dans Paramètres Machine,
  avec accès rapide depuis l'onglet Image et sauvegarde par profil.
- Bouton **"→ Enregistrer comme focale machine"** pour synchroniser un
  réglage Lignes/mm ou DPI choisi manuellement vers la focale machine
  (avec confirmation).
- Le mode de résolution, la valeur Lignes/mm et la valeur DPI sont
  désormais mémorisés d'une session à l'autre.

### Corrigé
- Bannière et icône introuvables une fois l'application compilée en
  exécutable (`.exe` / binaire Linux) : recherche désormais à la fois à
  côté de l'exécutable et dans le bundle PyInstaller.
- Zones transparentes d'un PNG importé gravées en noir au lieu d'être
  traitées comme du blanc (canal alpha mal géré à la conversion en
  niveaux de gris).
- Surbalayage (overscan) de la gravure d'image gravé à la puissance du
  premier pixel de la ligne au lieu d'une puissance nulle.
- G-Code de gravure allégé en mode laser dynamique (M4) : la commande de
  mode et l'arrêt laser n'étaient plus renvoyés à chaque ligne quand ce
  n'est pas nécessaire (le mode M3 reste inchangé, ligne par ligne).
- Matrice de test : étiquette "VITESSE" tracée à l'envers (bug
  d'orientation du texte vertical), lettres O/M/B/R/D manquantes dans la
  police vectorielle, position en X parfois négative des titres
  "VITESSE"/"PUISSANCE"/"NOMBRE DE PASSES", contour du carré regravé en
  double après le remplissage raster en mode Gravure.
- Arrondi des étiquettes de puissance/vitesse de la matrice de test :
  utilisation d'un arrondi arithmétique standard au lieu de l'arrondi
  bancaire de Python (ex: S625 affichait 62 % au lieu de 63 %).
- Aperçu d'un G-Code importé (ex: depuis LaserGRBL) : rendu en blocs de
  couleur pleins au lieu de l'image réelle, chevauchement/écrasement des
  motifs les uns sur les autres, effet de bandes horizontales, et aperçu
  illisible tant qu'on n'avait pas zoomé fortement.
- Résolution (Lignes/mm, DPI, Focale) pas toujours correctement
  synchronisée avec la focale machine à l'ouverture de l'application.
- Boîte "Buy me a coffee" affichant le code HTML brut au lieu du lien
  cliquable.

## [1.0.0]

### Ajouté
- Version initiale : découpage de `app.py` (fichier unique) en modules
  distincts (mixins par thème, workers, police vectorielle, calques
  vectoriels, etc.) pour faciliter la maintenance et le travail à
  plusieurs, sans changement de fonctionnalité.
