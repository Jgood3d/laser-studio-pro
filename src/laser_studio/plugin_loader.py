"""Découverte des plugins au démarrage : chaque dossier de laser_studio_plugins/tools/ est un outil de l'éditeur
vectoriel, dont le __init__.py déclare `PLUGIN = ToolPlugin(...)`. La liste obtenue est lue par la fenêtre des
générateurs (ui/vector_editor/forms.py), le menu Outils (ui/app/menu/actions.py), la barre d'outils
(ui/app/menu/toolbar_config.py) et GeneratorsController.

Les traductions d'un plugin (`PLUGIN.texts`) sont ajoutées à celles de l'application quand il est retenu.
Un plugin cassé (erreur à l'import, PLUGIN absent ou mal formé, clé ou clé de traduction déjà prise) est noté
dans le journal et écarté : il ne bloque jamais le démarrage.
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
    """Les plugins `plugin_type` trouvés dans les sous-dossiers du paquet `package_name`, triés par `order`."""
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
    """Les outils de l'éditeur vectoriel, dans l'ordre d'affichage (cherchés une seule fois)."""
    return discover(TOOLS_PACKAGE, ToolPlugin)


def tool_plugin(key):
    """L'outil `key`, ou None."""
    return next((tool for tool in tool_plugins() if tool.key == key), None)
