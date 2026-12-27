"""Laser Studio Compagnon: small HTTPS server installed on a mini PC (Raspberry Pi, Windows) connected to the
engravers and cameras. It receives G-Code from Laser Studio through a versioned REST API (/api/1/) and engraves
by itself. See the specification document.

Without PyQt6 nor laser_studio: only laser_common is shared (tests/test_laser_common_sans_qt.py).

- app: APIFlask application (create_app) and entry points of the API;
- config: configuration (config.toml) and unique identifier of the Compagnon;
- cli: laser-compagnon command (python -m laser_compagnon).
"""

__version__ = "1.0.0"
# API version: /api/<API_VERSION>/ prefix, changed only for an incompatible change.
API_VERSION = 1
# Capabilities added without an incompatible change (so without changing API_VERSION, which would also change the
# address prefix and cut off existing clients): a client reads them in /discover before relying on them.
# resume_checks: resume refused without a new homing (homing_required) and only once (already_resumed).
FEATURES = ["resume_checks"]
