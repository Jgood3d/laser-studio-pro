**Décaler le contour d'un texte donne un contour lisse.** Les courbes étaient aplaties à 1 mm près et chaque lettre
décalée à part : on obtenait de gros polygones sans rapport avec les lettres. Le contour suit maintenant les lettres à
quelques centièmes de millimètre près, calculé en une fraction de seconde même sur un tracé importé très détaillé, coins arrondis sur toutes les formes (un rectangle aussi), et les lettres qui se rejoignent ne font plus qu'un contour (sur un texte, une seule base
qui les entoure toutes). Choisir un autre objet pendant l'édition des nœuds fait aussi sortir de l'édition, en gardant
les modifications. Code : `vector/path_ops.py`, `ui/vector_editor/canvas.py`. Tests : `test_canvas_outils.py`.
