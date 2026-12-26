"""Laser Studio Compagnon: small HTTPS server installed on a mini PC (Raspberry Pi, Windows) connected to the
engravers and cameras. It receives G-Code from Laser Studio through a versioned REST API (/api/1/) and engraves
by itself. See the specification document.

Without PyQt6 nor laser_studio: only laser_common is shared (tests/test_laser_common_sans_qt.py).

- app: APIFlask application (create_app) and entry points of the API;
- config: configuration (config.toml) and unique identifier of the Compagnon;
- cli: laser-compagnon command (python -m laser_compagnon).
"""

__version__ = "1.0.0"
# Version de l'API : préfixe /api/<API_VERSION>/, changée seulement pour un changement incompatible.
API_VERSION = 1
# Possibilités ajoutées sans changement incompatible (donc sans changer API_VERSION, qui changerait aussi le préfixe
# des adresses et couperait les clients existants) : un client les lit dans /discover avant de s'y fier.
# resume_checks : reprise refusée sans nouvelle prise d'origine (homing_required) et une seule fois (already_resumed).
FEATURES = ["resume_checks"]
