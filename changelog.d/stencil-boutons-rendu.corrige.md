**Stencil Studio : les boutons de l'onglet Rendu ne sont plus tronqués.** Quand la place manque (écran à 125 %, fenêtre réduite), « Plaque », « Assemblé », « Caisson »… passent sur deux lignes au lieu d'être coupés.
Code : `stencil_studio/ui/qt/page.py`, `ui/widgets/form_controls.py`. Tests : `test_stencil_qt_page.py`.
