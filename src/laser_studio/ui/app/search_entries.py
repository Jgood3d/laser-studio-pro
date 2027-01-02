"""What the action search (F3) offers: gathered at each opening from the menus, toolbars, buttons and settings pages
of the window, which remain the only source (a menu, tool or setting added there is there at once). Each entry
triggers the original action or button, through the same path as a click.

Safety rule: the search does not move the engraver nor switch the laser on. For these commands, Enter shows
"Graver" and circles the button, without pressing it: it remains to click. A button added to the engraver panel
follows this rule as long as it is not listed in `_machine`.

    entries = SearchEntries(window).all()            # models/action_search.Entry
"""
import re

from PyQt6.QtGui import QAction, QKeySequence
from PyQt6.QtWidgets import QAbstractButton, QCheckBox, QLabel

from laser_studio.controllers.window import SETTINGS_CATEGORIES
from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms
from laser_studio.models.action_search import SETTING, Entry
from laser_studio.models.layers import layer_label
from laser_studio.ui.utils import highlight
from laser_studio.ui.vector_editor import command_catalog as catalog
from laser_studio.ui.vector_editor.shortcuts import command_shortcut

MACHINE_REASONS = {ms.DISCONNECTED: "disconnected", ms.ALARM: "alarm", ms.UNRESPONSIVE: "unresponsive",
                   ms.READY: "unavailable"}


def clean(text):
    """Name without leading pictogram, nor shortcut in brackets, nor colon at the end ("🔁 Répéter", "Zoom avant
    (Ctrl++)", "Puissance du cadrage : ").

    Args:
        text: label of an action, button or field.

    Returns:
        The bare name, without pictogram, shortcut or final colon.
    """
    text = re.sub(r"^[^\w«(+]+", "", text.replace("&", "").replace("\n", " "))
    return re.sub(r"\s*\((?:Ctrl|Strg|F\d)[^)]*\)+$|\s*:\s*$", "", text).strip()


def path(*places):
    """Join the cleaned place names with " › ".

    Args:
        places: names of the places, from the outermost.

    Returns:
        The location, such as "Menu › Item".
    """
    return " › ".join(clean(place) for place in places)


def button_name(button):
    """Text of the button, or the beginning of its tooltip (before the explanations).

    Args:
        button: button to name.

    Returns:
        Its cleaned text, or the first part of its tooltip if it has none.
    """
    return clean(button.text() or re.split(r"\s?: |\n", button.toolTip())[0])


def _shortcut(action):
    return action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)


class SearchEntries:
    """`window`: FullLaserStudio, built."""

    def __init__(self, window):
        self.window = window
        self._state = None                # state of the editor, read once during the survey

    def all(self):
        """All entries, with the reason for those which are impossible right now.

        Returns:
            The list of search entries, each with `reason` "" or why it is unavailable.
        """
        self._state = self._editor_state()
        try:
            entries = self._collect()
            for entry in entries:
                entry.reason = entry.why()
        finally:
            self._state = None            # at launch time, the state is read again
        return entries

    def _editor_state(self):
        return catalog.EditorState(self.window.vector_canvas, self.window.vector_editor.align_reference)

    def _collect(self):
        return [*self._steps(), *self._menus(), *self._app_actions(), *self._editor(), *self._configure(),
                *self._machine(), *self._preview(), *self._settings()]

    # -- helpers

    @staticmethod
    def _action(action, place, name=None, before=None, disabled="unavailable"):
        """Entry of a QAction: `before()` first shows the tab where it acts; `disabled`: reason to give when it is
        greyed out (key "search.why.…").

        Args:
            action: QAction to trigger.
            place: location shown.
            name: name shown, None for the text of the action.
            before: function run before triggering, to show the tab, or None.
            disabled: suffix of the "search.why.…" key used when the action is disabled.

        Returns:
            The entry.
        """
        def run():
            if before is not None:
                before()
            action.trigger()

        return Entry(name or clean(action.text()), place, run, _shortcut(action),
                     lambda: "" if action.isEnabled() else tr(f"search.why.{disabled}"),
                     checked=action.isChecked(), source=action)

    def _show_editor(self):
        self.window.tabs.show(self.window.tab_vector_editor)

    def _show_graver(self):
        self.window.tabs.show(self.window.tab_vector_2d)

    # -- window

    def _steps(self):
        """The steps of the header (and the open tabs), then the pages of the bottom panel."""
        view, tabs, panel = self.window.main_tabs_view, self.window.tabs, self.window.bottom_panel
        for index in range(view.count()):
            if view.isTabVisible(index):
                tab = view.widget(index)
                yield Entry(view.tabText(index), tr("search.place.steps"), lambda tab=tab: tabs.show(tab), source=tab)
        for index, key in enumerate(panel.keys):
            if key != "queue":                                       # already the "File d'attente" (queue) action
                yield Entry(panel.bar.tabText(index), path(tr("ui.tab_2d_preview"), tr("menu.view.bottom_panel")),
                            lambda key=key: tabs.show_bottom_page(key))

    def _menus(self):
        seen = set()                                                 # an action in two menus: listed once
        for action in self.window.app_menu_bar.actions():
            for entry in self._menu(action.menu(), [action.menu().title()]):
                if entry.source is None or entry.source not in seen:
                    seen.add(entry.source)
                    yield entry

    def _menu(self, menu, places):
        actions = self.window.app_actions
        for action in menu.actions():
            if action.menu() is not None:
                yield from self._menu(action.menu(), [*places, action.menu().title()])
            elif action.isSeparator() or action in (actions.version, actions.search) \
                    or action.text() == tr("project.no_recent"):
                continue                                             # nothing to run
            elif action in self._graver_targets():
                yield self._show_machine(clean(action.text()), path(*places), self._graver_targets()[action], action)
            else:
                # In a submenu, the entry alone (".gcode") does not say what it does.
                disabled = "unavailable"
                if action in actions.gcode_export_actions.values():
                    disabled = "no_gcode"
                elif action is actions.emergency_stop:
                    disabled = self._machine_state()
                yield self._action(action, path(*places),
                                   f"{clean(places[-1])} › {action.text()}" if len(places) > 1 else None,
                                   disabled=disabled)

    def _app_actions(self):
        """Actions of AppActions absent from the menus: toolbar, shortcut only, language, theme, images."""
        actions, in_menus = self.window.app_actions, set(self._menu_actions(self.window.app_menu_bar))
        toolbar = self.window.main_toolbar.actions()
        themes = {**dict.fromkeys(actions.language_actions.values(), "menu.language"),
                  **dict.fromkeys(actions.theme_actions.values(), "menu.theme")}
        for action in actions.findChildren(QAction):
            if action in in_menus:
                continue
            if action in themes:
                yield self._action(action, path(tr("menu.settings"), tr("settings.appearance")),
                                   f"{tr(themes[action])} › {action.text()}")
            elif action in actions.image_actions:
                yield self._action(action, tr("search.place.image_tabs"), disabled="no_tab_image")
            else:
                # Not in the bar: the page where it can be put back.
                yield self._action(action, tr("settings.toolbar") if action in toolbar
                                   else path(tr("menu.settings"), tr("settings.toolbar")))

    def _menu_actions(self, menu):
        for action in menu.actions():
            yield action
            if action.menu() is not None:
                yield from self._menu_actions(action.menu())

    # -- "Préparer" (prepare)

    def _editor(self):
        tab, canvas = self.window.tab_vector_editor, self.window.vector_canvas
        step = tr("ui.tab_vector_editor")
        for tool, action in tab.draw_buttons.items():
            place = path(step, tr("search.place.tools"))
            entry = self._action(action, place, before=self._show_editor)
            entry.shortcut = command_shortcut(tool or "select")
            yield entry
            for mode in action.menu().actions() if action.menu() is not None else ():
                yield self._action(mode, path(step, tr("search.place.tools"), action.text()), before=self._show_editor)
        for name in catalog.COMMANDS:
            yield Entry(clean(catalog.label(name)), path(step, *catalog.place(name)),
                        lambda name=name: (self._show_editor(), tab.command.emit(name)),
                        catalog.shortcut(name), lambda name=name: (self._state or self._editor_state()).why(name),
                        source=name)
        for layer in self.window.layer_manager.layers:
            yield Entry(f"{tr('vector.assign_to_layer')} › {layer_label(layer)}", path(step, tr(catalog.MENU)),
                        lambda layer=layer.id: (self._show_editor(), canvas.layer_requested.emit(layer)),
                        why=lambda: "" if canvas.items.selected() else tr("search.why.no_selection"))
        for key, kind in (("vector.ctx_square", "Carré"), ("vector.ctx_circle", "Cercle"),
                          ("vector.ctx_point", "Point"), ("vector.ctx_screw", "Vis")):
            yield Entry(f"{tr('vector.ctx_add_shape')} › {tr(key)}", path(step, tr(catalog.MENU)),
                        lambda kind=kind: (self._show_editor(),
                                           canvas.shape_requested.emit(kind, *self._view_centre())))
        yield Entry(clean(tr("vector.add_guide")), path(step, tr(catalog.MENU)),
                    lambda: (self._show_editor(), canvas.guide_requested.emit(-1, *self._view_centre())))
        original = self._action(tab.show_original_action, path(step, tr("search.place.edit_bar")),
                                before=self._show_editor)
        original.why = lambda: (self._state or self._editor_state()).why_image()
        yield original
        view = tr("vector.view_menu")
        for action in self._menu_actions(tab.snap_menu):
            if action.text() and action.menu() is None:
                titles = [action.parent().title()] if action in tab.snap_choices.values() else []
                yield self._action(action, path(step, view, tr("snap.menu"), *titles), before=self._show_editor)
        for box, place in ((tab.snap_check, (view, tr("snap.menu"))),
                           (tab.laser_view_check, (tr("search.place.top_row"),))):
            yield Entry(clean(box.text()), path(step, *place),
                        lambda box=box: (self._show_editor(), box.click()), checked=box.isChecked(), source=box)
        for action in (tab.camera_toggle, tab.camera_refresh, tab.camera_settings):
            yield self._action(action, path(step, view), before=self._show_editor)

    def _view_centre(self):
        canvas = self.window.vector_canvas
        return canvas.scene_to_mm(canvas.mapToScene(canvas.viewport().rect().center()))

    # -- "Configurer" (configure)

    def _configure(self):
        tab = self.window.layers_tab
        for action in tab.findChildren(QAction):
            if action.text() and not action.isCheckable():            # checkable: Qt's "show the bar"
                yield self._action(action, tr("tab.layers"), before=lambda: self.window.tabs.show(tab))

    # -- "Graver" (engrave)

    def _graver_targets(self):
        """Commands of the Job menu which move the engraver or switch the laser on -> the button to show."""
        panel, job = self.window.machine_panel, self.window.app_actions.job_actions
        _generate, frame, frame_contour, send, _pause, resume = job
        buttons = panel.job_actions_panel.buttons
        return {frame: buttons["frame"], frame_contour: buttons["frame_contour"], send: self.window.launch_box.button,
                resume: panel.jog_panel.realtime_commands.realtime_buttons[1]}

    def _show_machine(self, name, place, button, action=None):
        """Entry which shows `button` in "Graver", without pressing it."""
        launch = button is self.window.launch_box.button

        def run():
            if launch:
                self._show_graver()
            else:
                self.window.tabs.show_bottom_page("machine")
            highlight(button)
            # The tab left may have left the keyboard on a "Graver" button: Space would press it.
            if self.window.focusWidget() is not None:
                self.window.focusWidget().clearFocus()

        shortcut = _shortcut(action) if action else ""
        # The launch block says itself what is missing: showing it is always possible.
        return Entry(name, place, run, shortcut, (lambda: "") if launch else lambda: self._machine_reason(button),
                     shows=True, source=action or button)

    def _machine_reason(self, button):
        panel = self.window.machine_panel
        if button.isEnabled() and button.isVisibleTo(panel):
            return ""
        return tr(f"search.why.{self._machine_state()}")

    def _machine_state(self):
        return MACHINE_REASONS.get(self.window.connection.state, "busy")

    def _machine(self):
        panel = self.window.machine_panel
        connection, jog, jobs = panel.connection_panel, panel.jog_panel, panel.job_actions_panel
        pause, resume, _reset, stop = jog.realtime_commands.realtime_buttons
        # Already in the Job menu, or pointless here (arrows: the whole frame; "Envoyer": a command to type).
        known = {pause, resume, stop, jog.send_button, jobs.buttons["frame"], jobs.buttons["frame_contour"],
                 *jog.jog_buttons, *connection.console.findChildren(QAbstractButton)}
        # Move nothing and light nothing: run directly.
        direct = {connection.connect_button, connection.refresh_button, connection.help_button,
                  jobs.buttons["macros"]}
        for button in panel.findChildren(QAbstractButton):
            if button in known:
                continue
            place = path(tr("ui.tab_2d_preview"), tr("panel.machine"))
            # The text of a macro button is shortened: its tooltip starts with the whole name.
            name = button.toolTip().split("\n")[0] if button in jobs.macro_buttons else button_name(button)
            if button in direct:
                yield Entry(name, place, lambda button=button: (self.window.tabs.show_bottom_page("machine"),
                                                                button.click()),
                            why=lambda button=button: self._machine_reason(button), source=button)
            else:
                yield self._show_machine(name, place, button)
        yield Entry(jog.title(), path(tr("ui.tab_2d_preview"), tr("panel.machine")),
                    lambda: (self.window.tabs.show_bottom_page("machine"), highlight(jog)), shows=True, source=jog)

    def _preview(self):
        tab = self.window.tab_vector_2d
        for action in tab.options_toolbar.actions():
            if not action.isSeparator():
                name = clean(re.split(r"\s?: ", action.toolTip())[0])
                yield self._action(action, tr("ui.tab_2d_preview"), name, before=self._show_graver)
        yield from self._fields(tab.side_panel, tr("ui.tab_2d_preview"), self._show_graver)

    # -- settings

    def _settings(self):
        controller = self.window.window_controller
        for kind, (page, title) in controller.settings_pages.items():
            def show(kind=kind):
                controller.show_settings_window(kind)
            if kind in SETTINGS_CATEGORIES:
                yield Entry(tr(title), tr("menu.settings"), show, kind=SETTING, source=kind)
                yield from self._fields(page, path(tr("menu.settings"), tr(title)), show)
            else:                                                     # test matrix: its window is in "Outils"
                yield from self._fields(page, path(tr("menu.tools"), tr(title)), show)

    @staticmethod
    def _fields(page, place, show):
        """Visible settings of `page`: fields preceded by their label, and check boxes. Enter shows the setting,
        without changing its value.

        Args:
            page: widget whose visible settings are listed.
            place: location shown for them.
            show: function that shows the page.

        Yields:
            One entry per labelled field and per check box.
        """
        fields = [(label.text(), label.buddy()) for label in page.findChildren(QLabel)
                  if label.buddy() is not None and not isinstance(label.buddy(), QLabel)]
        fields += [(box.text(), box) for box in page.findChildren(QCheckBox) if box.text()]
        for text, field in fields:
            if field.isVisibleTo(page):
                yield Entry(clean(text), place, lambda field=field: (show(), highlight(field, focus=True)),
                            kind=SETTING, shows=True, source=field)
