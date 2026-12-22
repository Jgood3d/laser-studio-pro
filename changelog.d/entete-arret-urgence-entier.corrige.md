**Le bouton d'arrêt d'urgence de l'en-tête reste entier, quel que soit le thème.** Le thème impose aux boutons une
largeur minimale de 44 px et leur donne leurs marges après coup : à 1366 px, l'en-tête pouvait garder la largeur
d'avant le thème et rogner le bouton de plus de 20 px alors qu'il y avait la place. Le bouton recale maintenant sa
largeur minimale à chaque changement de style ou de police. Code : `ui/app/header.py`. Tests : `test_job_follow.py` (le
titre du dernier onglet de gravure est vérifié par son infobulle, car il est raccourci au milieu quand la police est
large) ; `test_main_window.py` (en-tête à 1366 px) n'échouait que lorsqu'un test précédent avait appliqué le thème.
