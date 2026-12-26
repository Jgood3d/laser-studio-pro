"""Discovery of the plugins at startup: each folder of laser_studio_plugins/tools/ is a vector editor tool, whose
__init__.py declares `PLUGIN = ToolPlugin(...)`. The resulting list is read by the generators window
(ui/vector_editor/forms.py), the Tools menu (ui/app/menu/actions.py), the toolbar (ui/app/menu/toolbar_config.py)
and GeneratorsController.

The translations of a plugin (`PLUGIN.texts`) are added to those of the application when it is retained. A broken
plugin (import error, PLUGIN missing or malformed, key or translation key already taken) is noted in the log and
set aside: it never blocks startup.
"""
import importlib
import pkgutil
from functools import cache

from laser_studio.core.debug_log import get_logger
from laser_studio.i18n.translations import add_texts
from laser_studio.plugin_api import ToolPlugin

log = get_logger()

TOOLS_PACKAGE = "laser_studio_plugins.tools"


def discover(package_name, plugin_type):
    """The `plugin_type` plugins found in the subfolders of the `package_name` package, sorted by `order`.

    Args:
        package_name: dotted name of the package to search.
        plugin_type: class of the plugins wanted.

    Returns:
        A tuple of plugins.
    """
    package = importlib.import_module(package_name)
    found = {}
    for module in pkgutil.iter_modules(package.__path__):
        if not module.ispkg:
            continue
        name = f"{package_name}.{module.name}"
        try:
            plugin = importlib.import_module(name).PLUGIN
        except Exception:      # un plugin cassé, quelle que soit l'erreur, ne doit pas bloquer le démarrage
            log.exception("Plugin %s écarté : chargement impossible", name)
            continue
        if not isinstance(plugin, plugin_type):
            log.error("Plugin %s écarté : PLUGIN n'est pas un %s", name, plugin_type.__name__)
        elif plugin.key in found:
            log.error("Plugin %s écarté : clé « %s » déjà prise", name, plugin.key)
        else:
            try:
                add_texts(getattr(plugin, "texts", None) or {}, name)
            except ValueError as e:
                log.error("Plugin %s écarté : %s", name, e)
                continue
            found[plugin.key] = plugin
    return tuple(sorted(found.values(), key=lambda plugin: (plugin.order, plugin.key)))


@cache
def tool_plugins():
    """The vector editor tools, in display order (searched once only).

    Returns:
        A tuple of `ToolPlugin`.
    """
    return discover(TOOLS_PACKAGE, ToolPlugin)


def tool_plugin(key):
    """The tool `key`, or None.

    Args:
        key: key of the tool.

    Returns:
        The `ToolPlugin`, or None.
    """
    return next((tool for tool in tool_plugins() if tool.key == key), None)
