**Porte-clés : le champ en cause est encadré en rouge, et l'aperçu ne disparaît plus sur une erreur.** Une valeur qui
empêche de fabriquer la pièce (trou plus grand que l'anneau, image illisible, hauteur hors limites…) est encadrée en
rouge, dans tous les thèmes, et sa section se déplie si elle était repliée. L'aperçu garde la dernière pièce valide,
estompée, sous le message ; l'encadré disparaît dès que la valeur redevient bonne.
Code : `tools/keychain/dialog.py` (`ERROR_FIELDS`), `ui/app/theme.py` (propriété `error`).
Tests : `test_keychain_sections.py`.
