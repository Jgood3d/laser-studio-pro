**Un réglage changé après l'arrêt d'une gravure est bien pris en compte.** Après une gravure arrêtée avant la fin, changer
un réglage (la luminosité d'une image, par exemple) ne recalculait plus le G-Code, et le bouton « Reprendre le job » renvoyait
l'ancien. Le calcul automatique se fait maintenant comme d'habitude, et le bouton du bloc de lancement mène une nouvelle
gravure avec les nouveaux réglages. « Reprendre le job » reste proposé en second bouton, avec une phrase qui le dit : il
repart au point d'arrêt avec le G-Code tel qu'il était parti (comme F8). Sans changement de réglage, rien ne change.
Code : `models/launch_step.py`, `controllers/launch.py`, `controllers/auto_compute.py`,
`ui/tabs/preview_2d/launch_box.py`. Tests : `test_launch.py`, `test_auto_compute.py`.
