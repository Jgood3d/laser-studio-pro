## [3.0.5] — 2026-12-14

Version corrective : elle porte le paquet Fedora (Copr), qui n'a pas pu être construit en 3.0.4, et corrige un plantage à la fermeture.

### Corrections
- **Paquet Fedora : les textes en Rubik ne sont plus vides** : médailles, numéro de maison, prénoms des modèles et textes des générateurs s'affichent et se gravent de nouveau. Le paquet garde sa propre copie de la police Rubik, celle de Fedora étant illisible.
- **Plus d'arrêt brutal en fermant l'application juste après son lancement** : le préchargement de la bibliothèque, en arrière-plan les premières secondes, ne fait plus planter la fermeture.

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
