**L'aperçu de « Graver » se calcule toujours tout seul, même pour un dessin long à calculer.** Plus besoin de cliquer sur « Calculer le G-Code » pour une grande photo : le calcul part à l'ouverture de « Graver » et après chaque changement, avec sa barre de progression ; « Annuler » l'arrête toujours.
Code : `controllers/job.py`, `controllers/auto_compute.py`. Tests : `test_auto_compute.py`.
