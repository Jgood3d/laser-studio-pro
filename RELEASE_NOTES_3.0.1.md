## [3.0.1] — 2026-11-30

Version corrective de Laser Studio Pro 3, avec de nouvelles fonctions pour les porte-clés.

### Nouveautés
- **Porte-clés d'après une image** (photo, logo, dessin) : contour de découpe automatique (silhouette, enveloppe ou cadre), gravure en vectoriel ou en raster, aperçu 2D et 3D.
- **Planche de porte-clés** : plusieurs modèles (prénoms, images) rangés ensemble par l'imbrication, en un seul travail.
- **Détourage IA + texte** : le détourage d'un logo garde aussi son texte fin.
- **Décalage du job** (X / Y) directement dans la fenêtre du générateur de porte-clés.

### Corrections
- **Graveur débranché** : l'application s'en aperçoit en moins de 2 secondes, même hors gravure, et repasse en « Graveur déconnecté ».
- Porte-clés en raster : l'image n'est plus gravée en dehors de la découpe.
- Fenêtre des générateurs : elle ne dépasse plus de l'écran, le bouton « Importer » reste visible.
- Détourage par IA : `onnxruntime` ajouté aux dépendances de chaque système.

### Licences
- Les modèles sportifs de la bibliothèque sont tous sous licence libre **CC BY-SA 4.0**, condition pour entrer dans les dépôts officiels de Fedora.

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
