**Réglages dans un dossier à part : `--config-dir`.** Lancée avec `--config-dir DOSSIER` (ou la variable
d'environnement `LASER_STUDIO_CONFIG_DIR`), l'application range tous ses réglages et ses données (sauvegarde
automatique, préréglages, journaux, file d'attente) dans ce dossier, sur tous les systèmes, sans lire ni modifier
les réglages habituels. Un dossier vide donne un premier démarrage : pratique pour essayer une nouvelle version,
faire une démonstration ou repartir de zéro sans rien perdre. Les vidéos de présentation s'en servent.
Code : `core/preferences.py`, `core/paths.py`, `main.py`. Tests : `test_preferences.py`.
