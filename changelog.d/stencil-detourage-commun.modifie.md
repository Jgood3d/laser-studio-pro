**Porte-clés et Stencil Studio partagent le détourage par IA par le contrat des outils.** Le porte-clés passe par `plugin_api.subject_mask` au lieu d'importer Stencil Studio : rien ne change à l'écran.
Code : `plugin_api.py`, `laser_studio_plugins/tools/keychain/image.py`. Tests : `test_keychain_image.py`.
