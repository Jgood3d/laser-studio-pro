**Porte-clés : la fenêtre ne fige plus pendant le calcul de l'aperçu.** L'aperçu se calcule à part, après une courte
pause dans la frappe : seul le dernier réglage est calculé, et « Calcul de l'aperçu… » s'affiche s'il dure. La fenêtre
s'ouvre sans attendre le calcul du dernier modèle, et « Importer » reprend la pièce de l'aperçu au lieu de la
recalculer.
Code : `tools/keychain/dialog.py`, `ui/widgets/background_preview.py` (`BackgroundPreview` de `plugin_ui`).
Tests : `test_background_preview.py`, `test_keychain_dialog.py`.
