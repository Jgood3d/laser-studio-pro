**Préparer : bouton Cadrer, Convertir en tracé, contour agrandi au clavier.** À côté du zoom − et +, **Cadrer** (touche 4 ; en AZERTY, la
touche « ' 4 » de la rangée du haut, avec ou sans Maj) montre toutes les pièces de la scène, ou tout le plateau sur un canevas vide. **Convertir en tracé**, dans la barre
d'édition quand un texte est choisi, en fait un tracé aux nœuds modifiables, à la même place, trous des lettres gardés.
**Ctrl + )** et **Ctrl + (** agrandissent ou rétrécissent de 1 mm le contour de l'objet choisi, comme la base d'un
porte-clés : le premier appui le crée, les suivants modifient le même contour, toujours recalculé depuis l'objet.
Code : `vector/path_ops.py`, `controllers/path_actions.py`, `ui/vector_editor/navigation.py`. Tests :
`test_canvas_outils.py`.
