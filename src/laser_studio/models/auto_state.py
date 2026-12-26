"""States of the automatic G-Code computation, shown in the launch block (controllers/auto_compute.py). Each one,
except NONE and QUESTION, has its text (i18n "launch.auto.<state>").
"""

NONE = ""                         # rien à dire : G-Code à jour, ou qui ne vient pas du dessin
COMPUTING = "computing"           # calcul en cours, que l'on peut annuler
CANCELLED = "cancelled"           # annulé : repart au prochain changement
BURNING = "burning"               # une gravure est en cours : le calcul attend sa fin
QUESTION = "question"             # une question attend l'utilisateur : posée dans le bloc comme un problème
EMPTY = "empty"                   # le dessin est vide
