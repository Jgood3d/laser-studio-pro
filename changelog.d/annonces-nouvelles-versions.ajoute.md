**Être prévenu des nouvelles versions.** Au démarrage, un message au-dessus des onglets annonce une nouvelle version de
Laser Studio Pro ; en haut de la bibliothèque, un autre annonce de nouveaux modèles. Ils ne bloquent rien, se ferment
d'un clic et ne reviennent pas pour la même version. Laser Studio Pro pose la question à GitHub une fois par jour au
plus, n'envoie rien sur vous, et n'installe rien tout seul. Pour ne plus être prévenu : **Fichier › Paramètres… ›
Langue et thème**, « Prévenir quand une nouvelle version est disponible ».
Code : `core/update_check.py`, `controllers/app_update.py`, `laser_common/https.py`. Tests : `test_update_check.py`.
