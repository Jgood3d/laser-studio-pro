**Listes de polices : « Rubik » au lieu de « Rubik [NONE] ».** Quand une police existe deux fois (la nôtre et celle
du système, comme le Rubik sous Fedora), les listes de polices affichaient le nom de la fonderie entre crochets.
Chaque police n'apparaît plus qu'une fois, sous son nom, dans toutes les listes : texte et médaille de l'éditeur,
porte-clés, dessous de verre, guirlande, boule de Noël, boîte et bibliothèque.
Code : `ui/widgets/font_combo.py` (`FontComboBox`, aussi dans `plugin_ui`). Tests : `test_font_combo.py`.
