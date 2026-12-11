**Contrôle des tracés avant la génération.** Les tracés en double (coupés deux fois) et les tracés presque fermés (bouts à moins de 0,5 mm) sont signalés par calque ; on peut retirer les doublons du G-Code ou générer tel quel. Le dessin n'est pas modifié.
Code : `vector/path_checks.py`, `controllers/job.py`. Tests : `test_path_checks.py`.
