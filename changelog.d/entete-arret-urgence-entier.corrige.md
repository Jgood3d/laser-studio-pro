**Le bouton d'arrêt d'urgence de l'en-tête reste entier avec toutes les polices.** Sa largeur minimale était calculée
avant l'application du thème : avec une police plus large, l'en-tête pouvait l'écraser de quelques pixels. La politique
« taille fixe » suffit, le minimum est retiré. Code : `ui/app/header.py`. Tests : `test_job_follow.py` (le titre du
dernier onglet de gravure est vérifié par son infobulle, car il est raccourci au milieu quand la police est large).
