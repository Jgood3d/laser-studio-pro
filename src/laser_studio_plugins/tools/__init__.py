"""Tools of the vector editor: one folder per tool, whose __init__.py declares `PLUGIN = ToolPlugin(...)`.

Each folder is found at startup by laser_studio/plugin_loader.py: to add a tool, create its folder; to remove it,
delete it.
"""
