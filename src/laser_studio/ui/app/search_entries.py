"""Ce que la recherche d'action (F3) propose : relevé à chaque ouverture dans les menus, barres d'outils, boutons et
pages de réglages de la fenêtre, qui restent la seule source (un menu, un outil ou un réglage ajouté y est
aussitôt). Chaque entrée déclenche l'action ou le bouton d'origine, par le même chemin qu'un clic.

Règle de sécurité : la recherche ne déplace pas le graveur et n'allume pas le laser. Pour ces commandes, Entrée
affiche « Graver » et entoure le bouton, sans l'actionner : il reste à cliquer. Un bouton ajouté au panneau du
graveur suit cette règle tant qu'il n'est pas cité dans `_machine`.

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
    """Nom sans pictogramme devant, ni raccourci entre parenthèses, ni deux-points au bout (« 🔁 Répéter »,
    « Zoom avant (Ctrl++) », « Puissance du cadrage : »)."""
    text = re.sub(r"^[^\w«(+]+", "", text.replace("&", "").replace("\n", " "))
    return re.sub(r"\s*\((?:Ctrl|Strg|F\d)[^)]*\)+$|\s*:\s*$", "", text).strip()


def path(*places):
    return " › ".join(clean(place) for place in places)


def button_name(button):
    """Texte du bouton, ou le début de son infobulle (avant les explications)."""
    return clean(button.text() or re.split(r"\s?: |\n", button.toolTip())[0])


def _shortcut(action):
    return action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)


class SearchEntries:
    """`window` : FullLaserStudio, construite."""

    def __init__(self, window):
        self.window = window
        self._state = None                # état de l'éditeur, lu une seule fois pendant le relevé

    def all(self):
        """Toutes les entrées, avec la raison de celles qui sont impossibles en ce moment."""
        self._state = self._editor_state()
        try:
            entries = self._collect()
            for entry in entries:
                entry.reason = entry.why()
        finally:
            self._state = None            # au moment de lancer, l'état est relu
        return entries

    def _editor_state(self):
        return catalog.EditorState(self.window.vector_canvas, self.window.vector_editor.align_reference)

    def _collect(self):
        return [*self._steps(), *self._menus(), *self._app_actions(), *self._editor(), *self._configure(),
                *self._machine(), *self._preview(), *self._settings()]

    # -- aides

    @staticmethod
    def _action(action, place, name=None, before=None, disabled="unavailable"):
        """Entrée d'une QAction : `before()` affiche d'abord l'onglet où elle agit ; `disabled` : raison à donner
        quand elle est grisée (clé « search.why.… »)."""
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

    # -- fenêtre

    def _steps(self):
        """Les étapes de l'en-tête (et les onglets ouverts), puis les pages du panneau du bas."""
        view, tabs, panel = self.window.main_tabs_view, self.window.tabs, self.window.bottom_panel
        for index in range(view.count()):
            if view.isTabVisible(index):
                tab = view.widget(index)
                yield Entry(view.tabText(index), tr("search.place.steps"), lambda tab=tab: tabs.show(tab), source=tab)
        for index, key in enumerate(panel.keys):
            if key != "queue":                                       # déjà l'action « File d'attente »
                yield Entry(panel.bar.tabText(index), path(tr("ui.tab_2d_preview"), tr("menu.view.bottom_panel")),
                            lambda key=key: tabs.show_bottom_page(key))

    def _menus(self):
        for action in self.window.app_menu_bar.actions():
            yield from self._menu(action.menu(), [action.menu().title()])

    def _menu(self, menu, places):
        actions = self.window.app_actions
        for action in menu.actions():
            if action.menu() is not None:
                yield from self._menu(action.menu(), [*places, action.menu().title()])
            elif action.isSeparator() or action in (actions.version, actions.search) \
                    or action.text() == tr("project.no_recent"):
                continue                                             # rien à lancer
            elif action in self._graver_targets():
                yield self._show_machine(clean(action.text()), path(*places), self._graver_targets()[action], action)
            else:
                # Dans un sous-menu, l'entrée seule (« .gcode ») ne dit pas ce qu'elle fait.
                disabled = "unavailable"
                if action in actions.gcode_export_actions.values():
                    disabled = "no_gcode"
                elif action is actions.emergency_stop:
                    disabled = self._machine_state()
                yield self._action(action, path(*places),
                                   f"{clean(places[-1])} › {action.text()}" if len(places) > 1 else None,
                                   disabled=disabled)

    def _app_actions(self):
        """Actions de AppActions absentes des menus : barre d'outils, raccourci seul, langue, thème, images."""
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
                # Absente de la barre : la page où on peut l'y remettre.
                yield self._action(action, tr("settings.toolbar") if action in toolbar
                                   else path(tr("menu.settings"), tr("settings.toolbar")))

    def _menu_actions(self, menu):
        for action in menu.actions():
            yield action
            if action.menu() is not None:
                yield from self._menu_actions(action.menu())

    # -- « Préparer »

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

    # -- « Configurer »

    def _configure(self):
        tab = self.window.layers_tab
        for action in tab.findChildren(QAction):
            if action.text() and not action.isCheckable():            # cochable : « afficher la barre » de Qt
                yield self._action(action, tr("tab.layers"), before=lambda: self.window.tabs.show(tab))

    # -- « Graver »

    def _graver_targets(self):
        """Commandes du menu Job qui déplacent le graveur ou allument le laser -> le bouton à montrer."""
        panel, job = self.window.machine_panel, self.window.app_actions.job_actions
        _generate, frame, frame_contour, send, _pause, resume = job
        buttons = panel.job_actions_panel.buttons
        return {frame: buttons["frame"], frame_contour: buttons["frame_contour"], send: self.window.launch_box.button,
                resume: panel.jog_panel.realtime_commands.realtime_buttons[1]}

    def _show_machine(self, name, place, button, action=None):
        """Entrée qui montre `button` dans « Graver », sans l'actionner."""
        launch = button is self.window.launch_box.button

        def run():
            if launch:
                self._show_graver()
            else:
                self.window.tabs.show_bottom_page("machine")
            highlight(button)
            # L'onglet quitté a pu laisser le clavier à un bouton de « Graver » : Espace l'actionnerait.
            if self.window.focusWidget() is not None:
                self.window.focusWidget().clearFocus()

        shortcut = _shortcut(action) if action else ""
        # Le bloc de lancement dit lui-même ce qui manque : toujours possible de le montrer.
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
        # Déjà au menu Job, ou sans objet ici (flèches : le cadre entier ; « Envoyer » : une commande à taper).
        known = {pause, resume, stop, jog.send_button, jobs.buttons["frame"], jobs.buttons["frame_contour"],
                 *jog.jog_buttons, *connection.console.findChildren(QAbstractButton)}
        # Ne déplacent rien et n'allument rien : lancés directement.
        direct = {connection.connect_button, connection.refresh_button, connection.help_button,
                  jobs.buttons["macros"]}
        for button in panel.findChildren(QAbstractButton):
            if button in known:
                continue
            place = path(tr("ui.tab_2d_preview"), tr("panel.machine"))
            # Le texte du bouton d'une macro est raccourci : son infobulle commence par le nom entier.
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

    # -- réglages

    def _settings(self):
        controller = self.window.window_controller
        for kind, (page, title) in controller.settings_pages.items():
            def show(kind=kind):
                controller.show_settings_window(kind)
            if kind in SETTINGS_CATEGORIES:
                yield Entry(tr(title), tr("menu.settings"), show, kind=SETTING, source=kind)
                yield from self._fields(page, path(tr("menu.settings"), tr(title)), show)
            else:                                                     # matrice de test : sa fenêtre est au menu Outils
                yield from self._fields(page, path(tr("menu.tools"), tr(title)), show)

    @staticmethod
    def _fields(page, place, show):
        """Réglages visibles de `page` : champs précédés de leur libellé, et cases à cocher. Entrée montre le
        réglage, sans changer sa valeur."""
        fields = [(label.text(), label.buddy()) for label in page.findChildren(QLabel)
                  if label.buddy() is not None and not isinstance(label.buddy(), QLabel)]
        fields += [(box.text(), box) for box in page.findChildren(QCheckBox) if box.text()]
        for text, field in fields:
            if field.isVisibleTo(page):
                yield Entry(clean(text), place, lambda field=field: (show(), highlight(field, focus=True)),
                            kind=SETTING, shows=True, source=field)
