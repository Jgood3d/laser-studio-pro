"""Catalogue and configuration of the main toolbar.

Customizable actions have a stable identifier (stored in the preferences). The fixed widgets (Generate the
G-Code, Emergency stop, ko-fi) are not in this list: they are always present according to the safety /
readability rules described in issue #190.
"""

from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import tr
from laser_studio.plugin_loader import tool_plugins

# QSettings key (UIConfig).
PREF_KEY = "toolbar/actions"

# Identifier reserved for a separator in the bar.
SEPARATOR = "separator"

# Default bar, reduced: it fits in the header row. Full screen adds itself on the right
# (AppToolBar.rebuild); everything else is in the menus and the search (F3).
DEFAULT_ACTIONS = (
    "open_project",
    "estimate",
    "camera_live",
)

# Old default bar (up to 3.0.6): saved as is, it was not chosen by
# the user and gives way to the reduced bar; any other saved list is kept.
OLD_DEFAULT_ACTIONS = (
    "quit",
    SEPARATOR,
    "save_project",
    "open_project",
    SEPARATOR,
    "machine_params",
    SEPARATOR,
    "test_matrix",
    "stencil_studio",
    "separation",
    "png2svg",
    SEPARATOR,
    "estimate",
    SEPARATOR,
    "job_queue",
    "fullscreen",
)

# Actions offered to the user, grouped by menu (display order).
# Each entry: (id, translation key of the label).
# The icon is read from the matching QAction at display time.
CATALOG = (
    ("file", "menu.file", (
        ("quit", "menu.file.quit"),
        ("save_project", "menu.file.save_project"),
        ("open_project", "menu.file.open_project"),
    )),
    ("settings", "menu.settings", (
        ("machine_params", "menu.file.settings"),
        ("camera", "menu.tools.camera"),
    )),
    ("tools", "menu.tools", (
        ("focus_laser", "menu.tools.focus_laser"),
        ("test_matrix", "tab.test_matrix"),
        ("separation", "sep.tab_title"),
        ("png2svg", "png2svg.tab_title"),
        ("relief", "relief.tab_title"),
        ("vector_import", "menu.tools.import_vector"),
        *((tool.toolbar_id, tool.menu_title) for tool in tool_plugins() if tool.toolbar),
        ("history", "menu.tools.history"),
    )),
    ("job", "menu.job", (
        ("estimate", "gcode.estimate"),
        ("gcode_import", "gcode.import"),
        ("camera_live", "menu.tools.camera_live"),
    )),
    ("view", "menu.view", (
        ("job_queue", "menu.view.job_queue"),
        ("fullscreen", "ui.vector_fullscreen"),
        ("bottom_panel", "menu.view.bottom_panel"),
    )),
)

# Buttons of older versions saved under another identifier: the web Stencil Studio became the "stencil" tool.
RENAMED_ACTION_IDS = {"stencil_studio": "generator_stencil"}

# Set of all valid action identifiers (excluding the separator).
KNOWN_ACTION_IDS = frozenset(
    action_id
    for _group, _title, actions in CATALOG
    for action_id, _label in actions
)


def catalog_label(action_id):
    """Translated label of an action of the catalogue, or None if unknown.

    Args:
        action_id: identifier of the catalogue, or SEPARATOR.

    Returns:
        The translated label, or None if the identifier is unknown.
    """
    if action_id == SEPARATOR:
        return tr("toolbar.separator")
    for _group, _title, actions in CATALOG:
        for aid, key in actions:
            if aid == action_id:
                return tr(key)
    return None


def action_for_id(actions, action_id):
    """Return the QAction of AppActions matching `action_id`, or None.

    Args:
        actions: AppActions holding the QActions.
        action_id: identifier of the catalogue.

    Returns:
        The QAction, or None if unknown or if the tool is not installed.
    """
    mapping = {
        "quit": actions.quit,
        "save_project": actions.save_project,
        "open_project": actions.open_project,
        "machine_params": actions.machine_params_window,
        "focus_laser": actions.focus_laser,
        "test_matrix": actions.test_matrix_window,
        "separation": actions.separation_tab,
        "png2svg": actions.png2svg_tab,
        "relief": actions.relief_tab,
        "vector_import": actions.vector_import,
        **{tool.toolbar_id: actions.generator_actions.get(tool.key) for tool in tool_plugins()},
        "camera": actions.camera,
        "camera_live": actions.camera_live,
        "history": actions.history,
        "estimate": actions.estimate,
        "gcode_import": actions.gcode_import,
        "job_queue": actions.job_queue,
        "fullscreen": actions.fullscreen,
        "bottom_panel": actions.bottom_panel,
    }
    return mapping.get(action_id)


def load_toolbar_actions():
    """Ordered list of identifiers (actions + 'separator') read from the preferences.

    Filters out unknown identifiers (future or old versions) and falls back to the default configuration if the
    list is empty or missing.

    Returns:
        The list of identifiers of the bar, never empty.
    """
    raw = ui_preferences().get_list(PREF_KEY)
    if not raw or tuple(str(item) for item in raw) == OLD_DEFAULT_ACTIONS:
        return list(DEFAULT_ACTIONS)
    cleaned = []
    for item in raw:
        item = RENAMED_ACTION_IDS.get(str(item), str(item))
        if item == SEPARATOR or (item in KNOWN_ACTION_IDS and item not in cleaned):
            cleaned.append(item)
    return cleaned or list(DEFAULT_ACTIONS)


def save_toolbar_actions(action_ids):
    """Save the configuration of the bar (list of identifiers).

    Args:
        action_ids: identifiers to save, unknown ones being dropped.

    Returns:
        The list actually saved.
    """
    cleaned = [
        item for item in action_ids
        if item == SEPARATOR or item in KNOWN_ACTION_IDS
    ]
    ui_preferences().set(PREF_KEY, cleaned)
    return cleaned


def reset_toolbar_actions():
    """Restore the default bar and save it.

    Returns:
        The default list of identifiers, now saved.
    """
    default = list(DEFAULT_ACTIONS)
    ui_preferences().set(PREF_KEY, default)
    return default
