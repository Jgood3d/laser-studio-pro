"""Laser Studio Compagnon : petit serveur HTTPS installé sur un mini-PC (Raspberry Pi, Windows) branché aux
graveuses et caméras. Il reçoit le G-Code de Laser Studio par une API REST versionnée (/api/1/) et grave
lui-même. Voir le cahier des spécifications.

Sans PyQt6 ni laser_studio : seul laser_common est partagé (tests/test_laser_common_sans_qt.py).

- app : application APIFlask (create_app) et points d'entrée de l'API ;
- config : configuration (config.toml) et identifiant unique du Compagnon ;
- cli : commande laser-compagnon (python -m laser_compagnon).
"""

__version__ = "0.1.0"
# Version de l'API : préfixe /api/<API_VERSION>/, changée seulement pour un changement incompatible.
API_VERSION = 1
# Possibilités ajoutées sans changement incompatible (donc sans changer API_VERSION, qui changerait aussi le préfixe
# des adresses et couperait les clients existants) : un client les lit dans /discover avant de s'y fier.
# resume_checks : reprise refusée sans nouvelle prise d'origine (homing_required) et une seule fois (already_resumed).
FEATURES = ["resume_checks"]
