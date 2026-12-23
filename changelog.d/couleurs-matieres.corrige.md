**Un matériau fourni qui porte des couleurs garde son préréglage d'image.** Un profil fourni enregistré avec des couleurs (importé, ou recréé sous le même nom) ne proposait plus son préréglage d'image : sur *Acrylique 3mm*, une photo importée n'avait alors pas le négatif, et la gravure sortait en négatif (ce que l'aperçu de *Graver* montrait). Il garde désormais le préréglage de sa matière (fond noir et négatif pour l'acrylique noir).
Code : `controllers/materials.py`. Tests : `test_controllers.py`.

**L'onglet d'une gravure en cours montre les couleurs du matériau.** Son aperçu restait sur le fond clair par défaut, même avec l'acrylique noir ; il prend maintenant les couleurs du matériau choisi au lancement, comme « Graver ».
Code : `ui/app/follow_tabs.py`, `ui/app/main_window.py`. Tests : `test_job_follow.py`.
