**Stencil Studio (nouvelle version) : les réglages en pourcentage gardent leur valeur.** Changer la marge du sujet, la taille du voisinage ou le zoom dans la colonne les mettait à 0. Un fichier de réglages venu d'ailleurs est aussi ramené dans les bornes de chaque réglage.
Code : `stencil_studio/ui/qt/settings_column.py`, `stencil_studio/spec.py`. Tests : `test_stencil_qt_page.py`.
