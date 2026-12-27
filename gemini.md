# Laser Studio Pro — guide des assistants IA

Application de bureau (Python, PyQt6) pour piloter un graveur laser GRBL : gravure d'images, découpe et gravure
vectorielles, générateurs de pièces (boîte, puzzle, porte-clés…). Le **Compagnon** est un service web qui pilote le
graveur sur le réseau ; **Stencil Studio** fabrique des pochoirs, seul ou depuis l'application.

## Arborescence

```
main.py                    point d'entrée (ajoute src/ au chemin)
src/laser_studio/          l'application (controllers/, models/, ui/, gcode/, image/, vector/, camera/,
                           compagnon/, core/, i18n/, resources/)
src/laser_common/          partagé avec le Compagnon, sans Qt (grbl/, gcode/, camera/)
src/laser_compagnon/       le Compagnon (serveur et page web)
src/laser_studio_plugins/  les outils de l'éditeur vectoriel, un dossier chacun dans tools/
src/stencil_studio/        Stencil Studio
tests/  tools/  packaging/  documentation/
```

## Modèle / vue / contrôleur

- `models/` : les données et leurs signaux, sans widget.
- `ui/` : affiche le modèle et émet des signaux, sans calcul métier ni accès au port série.
- `controllers/` : relient les deux, sans construire de widget.
- `gcode/`, `image/`, `vector/`, `camera/`, `laser_common/` : calcul, testable sans écran (exceptions Qt notées
  dans `ARCHITECTURE.md`).
- Un plugin n'importe de l'application que `laser_studio.plugin_api` et `plugin_ui`.
- Pas de nouveau mixin. Tout texte affiché passe par `tr()`, dans les quatre langues (fr, en, de, es).

## Langue

- Le code est en anglais : noms (fonctions, classes, variables, constantes), docstrings au style Google
  (`Args:`, `Returns:`, `Raises:`), commentaires, tests compris.
- Restent en français : les textes affichés (dans les quatre langues par `tr()`), la documentation du site, les
  messages de commit et les descriptions de MR.
- Un nom français existant ne se renomme que dans un changement dédié, jamais s'il est enregistré chez
  l'utilisateur (projet, réglages) ou s'il fait partie de l'API des plugins.

## Vérifications avant un commit

```bash
ruff check src tools tests main.py
QT_QPA_PLATFORM=offscreen python tools/run_tests.py --strict
python tools/check_translations.py
python tools/check_ui_attributes.py
```

Une nouveauté ou correction visible va dans un fragment de `changelog.d/` (voir son `README.md`), pas dans
`CHANGELOG.md`.

## Pour en savoir plus

- `ARCHITECTURE.md` : rôle de chaque dossier et fichier.
- `CONTRIBUTING.md` : structure, signaux, développement.
- `.claude/skills/` : règles à suivre (`contribuer` pour toute modification, `plugins` pour les outils, `publier`,
  `orchestrer`).
