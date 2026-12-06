## [3.0.3] — 2026-12-06

Laser Studio Pro 3.0.3 apporte la **gravure en relief** pour les lasers diode, le sens de balayage réglable par calque, l'export du dessin en SVG et DXF, et un paquet pour RHEL 10 et ses dérivés.

### Nouveautés
- **Gravure en relief** (nouvel onglet) : une image en niveaux de gris devient une carte de profondeur, gravée couche par couche à vitesse et puissance constantes, sans axe Z. La matrice de test a un mode **Relief** (un escalier de paliers) pour mesurer la profondeur retirée à chaque passe.
- **Sens de balayage réglable par calque** : la gravure remplie peut être balayée à 0°, 45°, 90°, 135° ou à n'importe quel angle.
- **Exporter le dessin vectoriel en SVG ou en DXF** (Fichier › Exporter le dessin vectoriel), un calque par calque, aux dimensions du plateau.
- **Imbrication** : les petites pièces se rangent dans les vides des lettres, les pièces se serrent les unes contre les autres, et une arête commune à deux pièces n'est coupée qu'une fois.
- **Publipostage** : liste de prénoms importée depuis un fichier CSV (Excel, LibreOffice, Google Sheets), dans « Dupliquer en série » et les générateurs.
- **Images raster liées à leurs pièces** : une image gravée suit sa pièce quand on la déplace, la tourne ou l'imbrique. Les générateurs proposent aussi leur propre tramage de l'image.
- **Paquet pour RHEL, CentOS Stream, Rocky Linux et AlmaLinux 10**, dans le dépôt Copr. L'AppImage tourne maintenant aussi sous RHEL 9 et ses dérivés.

### Modifications
- Au premier démarrage, l'interface s'affiche dans la **langue du système** (français, anglais, allemand ou espagnol), sinon en anglais.
- Les réglages de la **caméra** et des **Compagnons** rejoignent la fenêtre **Fichier › Paramètres**.
- **Stencil Studio** n'est plus préchargé au démarrage : il s'ouvre en moins d'une seconde au premier clic.

### Corrections
- Découpe en plusieurs passes : le point de départ change à chaque passe, au lieu de brûler toujours au même endroit.
- Paquet Fedora : la construction ne dépend plus de `zeroconf` (elle échouait pour la 3.0.2).

Le détail complet est dans le [CHANGELOG](CHANGELOG.md).
