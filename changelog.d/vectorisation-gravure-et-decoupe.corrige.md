**Vectorisation d'image : le remplissage repart sur le calque de gravure.** Depuis l'importeur structuré, tout ce que
l'onglet « Vectorisation d'image » envoyait à l'éditeur arrivait sur le premier calque de découpe, même en rendu
« Remplissage (gravure) » : l'objet était alors découpé au lieu d'être gravé. Les surfaces noires vont maintenant sur
le calque de gravure et le rouge sur celui de découpe, comme avec le bouton « Importer ». Le rendu « Contour » et la
« Ligne centrale » restent sur le calque de découpe, car ce sont des traits à suivre. Code : `controllers/png2svg.py`.
