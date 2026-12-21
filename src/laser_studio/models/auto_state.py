"""États du calcul automatique du G-Code, montrés dans le bloc de lancement (controllers/auto_compute.py). Chacun,
sauf NONE et QUESTION, a son texte (i18n « launch.auto.<état> »)."""

NONE = ""                         # rien à dire : G-Code à jour, ou qui ne vient pas du dessin
COMPUTING = "computing"           # calcul en cours, que l'on peut annuler
LONG = "long"                     # calcul trop long pour partir tout seul
CANCELLED = "cancelled"           # annulé : repart au prochain changement
BURNING = "burning"               # une gravure est en cours : le calcul attend sa fin
QUESTION = "question"             # une question attend l'utilisateur : posée dans le bloc comme un problème
EMPTY = "empty"                   # le dessin est vide
