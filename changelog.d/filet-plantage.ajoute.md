**Filet anti-plantage : une erreur inattendue ne ferme plus Laser Studio Pro.** L'erreur est notée dans le journal
avec sa trace complète et une fenêtre, qui ne bloque pas le travail et ne s'affiche qu'une fois quand plusieurs
erreurs se suivent, propose « Copier le rapport » (version, système, trace, sans données personnelles) et l'accès au
journal de diagnostic. Après une fermeture brutale, le lancement suivant le signale de la même façon. Deux fichiers
restent dans le dossier des données pour le support : `errors.log` (avertissements et erreurs, 1 Mo, trois anciens
gardés) et `crash_trace.previous.log` (trace du dernier plantage). Code : `ui/app/error_guard.py`,
`core/debug_log.py`. Tests : `test_error_guard.py`.
