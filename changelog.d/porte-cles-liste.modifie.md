**Porte-clés : une liste des porte-clés à fabriquer, avec l'aperçu de toute la planche.** Le champ « un prénom par
ligne », le nombre d'exemplaires « × » et le bouton « Ajouter ce modèle à la planche » laissent place à un seul
tableau : une ligne par prénom (ou par image), avec son nombre d'exemplaires. « Ajouter », « Retirer », « Coller une
liste » et « Importer un CSV… » le remplissent ; les réglages (police, hauteur, bordure, mode, anneau…) valent pour
toutes les lignes. Avec plusieurs porte-clés, l'aperçu montre enfin la planche entière, exemplaires compris, rangée
comme elle sera posée, et le bouton dit ce qu'il fait (« Poser 10 porte-clés »). Les prénoms et l'image déjà
enregistrés sont repris dans la liste à la mise à jour.
Code : `tools/keychain/rows.py`, `tools/keychain/dialog.py`, `tools/keychain/build.py`, `tools/keychain/sheet.py`,
`plugin_ui.py`. Tests : `test_keychain_list.py`, `test_keychain_dialog.py`, `test_keychain_sections.py`,
`test_generators_controller.py`.
