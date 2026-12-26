"""Plugins of Laser Studio Pro, one subpackage per type of plugin (tools/: tools of the vector editor).

Rule: a plugin depends on the application (laser_studio.plugin_api), never the reverse. The application names no
plugin: it discovers them at startup (laser_studio/plugin_loader.py).
"""
