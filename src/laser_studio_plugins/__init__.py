"""Plugins de Laser Studio Pro, un sous-paquet par type de plugin (tools/ : outils de l'éditeur vectoriel).

Règle : un plugin dépend de l'application (laser_studio.plugin_api), jamais l'inverse. L'application ne cite
aucun plugin par son nom : elle les découvre au démarrage (laser_studio/plugin_loader.py).
"""
