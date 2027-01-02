"""Machine & Profils et Configuration GRBL : fenêtres ouvertes depuis la barre de menus."""
import importlib
import os
import re
import sys
import types
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.join(REPO, "src", "laser_studio")
import support  # noqa: F401
from ui_source import ui_files, ui_source  # noqa: E402
from job_fakes import memory_preferences  # noqa: E402


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


class AppMenusTests(unittest.TestCase):
    """Menu et barre d'outils (ui/app/menu/) : structure et signaux."""

    @classmethod
    def setUpClass(cls):
        try:
            from laser_studio.ui.app.menu import AppActions, AppMenuBar, AppToolBar
            from laser_studio.i18n import tr
        except ImportError:
            raise unittest.SkipTest("PyQt6 non importable ici") from None
        cls.app = support.qapp()
        cls.tr = staticmethod(tr)
        cls.actions = AppActions()
        cls.menu_bar = AppMenuBar(cls.actions)
        cls.toolbar = AppToolBar(cls.actions)
        # Default bar, not the one customised in the preferences of the machine running the tests.
        from laser_studio.ui.app.menu.toolbar_config import DEFAULT_ACTIONS
        cls.toolbar.rebuild(list(DEFAULT_ACTIONS))

    @staticmethod
    def texts(widget):
        return [a.text() for a in widget.actions() if not a.isSeparator()]

    def record(self, signal):
        received = []
        signal.connect(lambda *args: received.append(args))
        return received

    def test_kofi_button_is_the_last_widget_of_the_toolbar(self):
        from unittest import mock
        from laser_studio.ui.buy_me_a_coffee import BuyMeACoffeeButton
        from laser_studio.ui.buy_me_a_coffee import button as button_module
        last = self.toolbar.widgetForAction(self.toolbar.actions()[-1])
        self.assertIsInstance(last, BuyMeACoffeeButton)
        self.assertEqual(last.toolTip(), self.tr("ui.support_button_tooltip"))
        with mock.patch.object(button_module.QDesktopServices, "openUrl") as open_url:
            last.click()
        self.assertEqual(open_url.call_args[0][0].toString(), button_module.KOFI_URL)

    def test_menu_bar_order_is_file_job_tools_help(self):
        tr = self.tr
        self.assertEqual(self.texts(self.menu_bar),
                         [tr("menu.file"), tr("menu.job"), tr("menu.tools"), tr("menu.help")])

    def test_menu_titles_have_one_alt_letter_each_without_duplicate(self):
        """Alt + lettre : chaque titre de la barre de menus a un « & » devant une lettre, jamais la même lettre deux
        fois dans une langue ; le menu ouvert par Alt + cette lettre est le bon."""
        from laser_studio.i18n.texts.app import TEXTS
        keys = ("menu.file", "menu.job", "menu.tools", "menu.help")
        for language in ("fr", "en", "de", "es"):
            with self.subTest(language=language):
                letters = []
                for key in keys:
                    title = TEXTS[key][language]
                    self.assertEqual(title.count("&"), 1, title)
                    letter = title[title.index("&") + 1]
                    self.assertTrue(letter.isalpha(), title)
                    letters.append(letter.lower())
                self.assertEqual(len(set(letters)), len(letters), letters)

    def test_bottom_panel_action_has_ctrl_j(self):
        # No more View menu: Ctrl+J is a window action.
        from laser_studio.ui.app.menu import AppActions
        a = AppActions()
        self.assertTrue(a.bottom_panel.isCheckable())
        self.assertEqual(a.bottom_panel.shortcut().toString(), "Ctrl+J")
        toggled = self.record(a.bottom_panel_toggled)
        a.bottom_panel.trigger()
        self.assertEqual(toggled, [(True,)])

    def test_fullscreen_sits_just_before_kofi(self):
        # Customisable bar (#190): its icons, the fixed widgets (Generate, spacer), full screen added by
        # itself, and finally ko-fi.
        from laser_studio.ui.buy_me_a_coffee import BuyMeACoffeeButton
        entries = self.toolbar.actions()
        self.assertIn(self.actions.fullscreen, entries)
        index_fs = entries.index(self.actions.fullscreen)
        last = self.toolbar.widgetForAction(entries[-1])
        self.assertIsInstance(last, BuyMeACoffeeButton)
        self.assertLess(index_fs, len(entries) - 1)
        self.assertEqual(self.actions.fullscreen.shortcut().toString(), "F11")
        received = self.record(self.actions.fullscreen_requested)
        self.actions.fullscreen.trigger()
        self.assertEqual(received, [()])

    def test_tool_icons_come_from_the_bundled_pack(self):
        a = self.actions
        for action in (*a.tool_actions, *a.vector_tool_actions, a.fullscreen):
            self.assertFalse(action.icon().isNull(), action.text())

    def test_file_menu_order(self):
        tr, fm = self.tr, self.menu_bar.file_menu
        self.assertEqual(self.texts(fm), [tr("menu.file.new_project"), tr("menu.file.open_file"),
                                          tr("menu.file.add_file"), tr("menu.file.reload_file"),
                                          tr("menu.file.recent_files"), tr("menu.file.open_project"),
                                          tr("menu.file.recent_projects"), tr("menu.file.save_project"),
                                          tr("menu.file.save_project_as"), tr("gcode.import"),
                                          tr("menu.file.save_gcode"), tr("menu.file.export_vector"),
                                          tr("menu.tools.history"),
                                          tr("menu.file.settings"), tr("menu.file.quit")])
        received = self.record(self.actions.gcode_import_requested)
        self.actions.gcode_import.trigger()
        self.assertEqual(received, [()])

    def test_job_queue_in_job_menu(self):
        a = self.actions
        self.assertIn(a.job_queue, self.menu_bar.job_menu.actions())
        # Live camera view: follow the engraving, in the Job menu and no longer in Tools.
        self.assertIn(a.camera_live, self.menu_bar.job_menu.actions())
        self.assertNotIn(a.camera_live, self.menu_bar.tools_menu.actions())
        self.assertEqual(a.job_queue.text(), self.tr("menu.view.job_queue"))
        received = self.record(a.job_queue_requested)
        a.job_queue.trigger()
        self.assertEqual(received, [()])

    def test_save_gcode_submenu_is_enabled_after_generation(self):
        from laser_studio.ui.app.menu import AppActions, AppMenuBar
        a = AppActions()
        menu_bar = AppMenuBar(a)                         # kept: otherwise its menus are destroyed
        submenu = menu_bar.file_menu.gcode_export_menu
        self.assertEqual(submenu.title(), self.tr("menu.file.save_gcode"))
        self.assertEqual(self.texts(submenu), [".gcode", ".nc", ".gc"])
        self.assertFalse(submenu.isEnabled())
        self.assertFalse(any(x.isEnabled() for x in submenu.actions()))
        a.set_gcode_export_enabled(True)
        self.assertTrue(submenu.isEnabled())
        received = self.record(a.gcode_export_requested)
        for action in submenu.actions():
            action.trigger()
        self.assertEqual(received, [(".gcode",), (".nc",), (".gc",)])

    def test_export_vector_submenu_offers_svg_and_dxf_at_any_time(self):
        from laser_studio.ui.app.menu import AppActions, AppMenuBar
        a = AppActions()
        menu_bar = AppMenuBar(a)                         # kept: otherwise its menus are destroyed
        submenu = menu_bar.file_menu.vector_export_menu
        self.assertEqual(submenu.title(), self.tr("menu.file.export_vector"))
        self.assertEqual(self.texts(submenu), ["SVG…", "DXF…"])
        self.assertTrue(all(x.isEnabled() for x in submenu.actions()))     # nothing to generate first
        received = self.record(a.vector_export_requested)
        for action in submenu.actions():
            action.trigger()
        self.assertEqual(received, [("svg",), ("dxf",)])

    def test_settings_and_tools_entries_are_in_their_menu(self):
        tr = self.tr
        # No more Settings menu: "Settings…" (a single window) in File, just before "Quit".
        titles = [action.text() for action in self.menu_bar.actions()]
        self.assertNotIn(tr("menu.settings"), titles)
        self.assertEqual(self.menu_bar.file_menu.actions()[-2:], [self.actions.machine_params_window,
                                                                 self.actions.quit])
        self.assertEqual(self.actions.machine_params_window.text(), tr("menu.file.settings"))
        self.assertEqual(self.texts(self.menu_bar.tools_menu),
                         [tr("menu.tools.focus_laser"), tr("tab.test_matrix"), tr("sep.tab_title"),
                          tr("png2svg.tab_title"), tr("relief.tab_title"),
                          tr("ui.vector_generators")])
        self.assertEqual(self.texts(self.menu_bar.tools_menu.generators_menu),
                         [tr("menu.tools.library"), tr("menu.tools.box"), tr("menu.tools.puzzle"),
                          tr("menu.tools.ornament"), tr("menu.tools.keychain"), tr("menu.tools.coaster"),
                          tr("menu.tools.garland"), tr("menu.tools.stencil"), tr("menu.tools.qrcode")])
        # Engraving history: File menu; macros: Settings window.
        self.assertIn(self.actions.history, self.menu_bar.file_menu.actions())

    def test_toolbar_reuses_the_menu_actions(self):
        # Same QActions as the menu for the buttons present by default (#190): the reduced bar.
        # Camera settings and vector tools are in the catalogue, not in DEFAULT_ACTIONS.
        a = self.actions
        in_toolbar = set(self.toolbar.actions())
        for action in (a.open_project, a.estimate, a.camera_live, a.fullscreen):
            self.assertIn(action, in_toolbar, action.text())
        self.assertNotIn(a.quit, in_toolbar)
        self.assertNotIn(a.camera, in_toolbar)
        # What leaves the bar stays in the menus.
        for menu, action in ((self.menu_bar.file_menu, a.quit), (self.menu_bar.file_menu, a.machine_params_window),
                             (self.menu_bar.job_menu, a.estimate), (self.menu_bar.job_menu, a.job_queue)):
            self.assertIn(action, menu.actions(), action.text())
        # Lightened bar: the vector editor tools stay in the menu and in the editor.
        self.assertFalse(set(a.vector_tool_actions) & in_toolbar)
        tools = self.menu_bar.tools_menu.actions()
        self.assertFalse(any(x.isSeparator() for x in tools))
        # The generators (library included) in the Generators submenu; the import is in the File menu.
        self.assertNotIn(a.vector_import, tools)
        generators = self.menu_bar.tools_menu.generators_menu
        self.assertIn(generators.menuAction(), tools)
        self.assertEqual(generators.actions(), list(a.vector_tool_actions))
        self.assertEqual(len(generators.actions()), len(a.generator_actions))
        self.assertIn(a.save_project, self.menu_bar.file_menu.actions())

    def test_toolbar_order_image_and_gcode(self):
        from PyQt6.QtWidgets import QPushButton
        a = self.actions
        entries = [x for x in self.toolbar.actions() if not x.isSeparator()]
        self.assertLess(entries.index(a.open_project), entries.index(a.estimate))
        self.assertLess(entries.index(a.estimate), entries.index(a.fullscreen))
        # Image actions: floating bar of the image previews.
        for action in (a.image_rotate_left, a.image_rotate_right, a.image_delete):
            self.assertNotIn(action, entries, action.text())
        self.assertNotIn(a.gcode_import, entries)          # moved to the File menu
        # No more "Generate G-Code": "Engrave" computes by itself; the computation stays in the Job menu (F5).
        self.assertEqual([type(b).__name__ for b in self.toolbar.findChildren(QPushButton)], ["BuyMeACoffeeButton"])
        self.assertIn(a.job_actions[0], self.menu_bar.job_menu.actions())
        # The connection to the engraver moved into the machine panel.
        self.assertFalse(hasattr(self.toolbar, "ports_combo"))

    def test_long_toolbar_puts_the_rest_under_more(self):
        """Au-delà de VISIBLE_ACTIONS icônes, la suite va dans le menu « … » : la barre tient dans la rangée de
        l'en-tête, et aucune icône choisie n'est perdue."""
        from PyQt6.QtWidgets import QToolButton
        from laser_studio.ui.app.menu.toolbar import VISIBLE_ACTIONS
        a = self.actions
        ids = ["quit", "separator", "save_project", "open_project", "machine_params", "test_matrix",
               "separation", "png2svg"]
        try:
            self.toolbar.rebuild(ids)
            more = [w for w in self.toolbar.findChildren(QToolButton) if w.text() == "…"]
            self.assertEqual(len(more), 1)
            on_bar = [x for x in self.toolbar.actions() if not x.isSeparator()]
            self.assertIn(a.test_matrix_window, on_bar)                       # the 5th icon
            self.assertEqual(len(set(on_bar) & {a.quit, a.save_project, a.open_project, a.machine_params_window,
                                                a.test_matrix_window}), VISIBLE_ACTIONS)
            self.assertEqual(more[0].menu().actions(), [a.separation_tab, a.png2svg_tab])
        finally:
            from laser_studio.ui.app.menu.toolbar_config import DEFAULT_ACTIONS
            self.toolbar.rebuild(list(DEFAULT_ACTIONS))

    def test_image_actions_are_disabled_until_an_image_is_shown(self):
        from laser_studio.ui.app.menu import AppActions
        a = AppActions()                                 # fresh instance: starting state
        for action in a.image_actions:
            self.assertFalse(action.isEnabled(), action.text())
        a.set_image_actions_enabled(True)
        self.assertTrue(all(x.isEnabled() for x in a.image_actions))

    def test_actions_emit_their_signal(self):
        a = self.actions
        for action, signal, expected in (
                (a.new_project, a.new_project_requested, ()),
                (a.save_project, a.save_project_requested, ()),
                (a.save_project_as, a.save_project_as_requested, ()),
                (a.open_project, a.open_project_requested, ()),
                (a.quit, a.quit_requested, ()),
                (a.test_matrix_window, a.settings_window_requested, ("test_matrix",)),
                (a.separation_tab, a.main_tab_requested, ("tab_separation",)),
                (a.language_actions["en"], a.language_selected, ("en",)),
                (a.theme_actions["new_dawn"], a.theme_selected, ("new_dawn",)),
                (a.image_rotate_right, a.image_rotate_requested, (True,)),
                (a.vector_import, a.vector_import_requested, ()),
                (a.generator_actions["ornament"], a.generator_requested, ("ornament",))):
            received = self.record(signal)
            action.setEnabled(True)
            action.trigger()
            self.assertEqual(received, [expected], action.text())

    def test_recent_projects(self):
        a, file_menu = self.actions, self.menu_bar.file_menu
        file_menu.set_recent_projects([])
        empty = file_menu.recent_projects_menu.actions()
        self.assertEqual([(x.text(), x.isEnabled()) for x in empty], [(self.tr("project.no_recent"), False)])
        file_menu.set_recent_projects(["/tmp/projets/plaque.lsp"])
        (entry,) = file_menu.recent_projects_menu.actions()
        self.assertEqual((entry.text(), entry.toolTip()), ("plaque.lsp", "/tmp/projets/plaque.lsp"))
        received = self.record(a.recent_project_requested)
        entry.trigger()
        self.assertEqual(received, [("/tmp/projets/plaque.lsp",)])

    def test_recent_imported_files(self):
        file_menu = self.menu_bar.file_menu
        self.assertFalse(file_menu.recent_files_menu.actions()[0].isEnabled())
        self.assertFalse(self.actions.reload_file.isEnabled())
        file_menu.set_recent_files(["/tmp/a/logo.svg", "/tmp/b/logo.svg"])
        self.assertTrue(self.actions.reload_file.isEnabled())
        first, second = file_menu.recent_files_menu.actions()
        self.assertEqual((first.text(), second.toolTip()), ("logo.svg", "/tmp/b/logo.svg"))
        received = self.record(self.actions.recent_file_requested)
        second.trigger()
        self.assertEqual(received, [("/tmp/b/logo.svg",)])



class MenuStructureTests(unittest.TestCase):
    def test_image_buttons_are_in_the_editor_only(self):
        src = ui_source()
        # (the text input dialog, in the vector editor, has its own mirror boxes)
        editor = os.path.join("ui", "vector_editor")
        image_src = "\n".join(read(name) for name in ui_files() if not name.startswith(editor))
        self.assertNotIn("chk_mirror", image_src)
        # Undo / redo of an image: panel shortcuts, connected to the canvas undo.
        self.assertIn("self._shortcut(QKeySequence.StandardKey.Undo, self.undo_requested)", src)
        self.assertIn("panel.undo_requested.connect(controller.document.undo)", src)
        self.assertNotIn('QPushButton(tr("img.reset"))', src)      # only that of the toolbar remains
        self.assertNotIn("MachineProfilesPage", src)            # Materials window and connection removed
        for key in ("gcode.estimate", "gcode.import"):   # no longer in the left column
            self.assertEqual(src.count(f'tr("{key}")'), 1, key)

    def test_separation_vectorization_and_relief_tabs_are_hidden_at_startup(self):
        src = ui_source()
        self.assertIn("for tab in (self.tab_separation, self.tab_png2svg, self.tab_relief):\n"
                      "            self.main_tabs_view.setTabVisible(self.main_tabs_view.indexOf(tab), False)", src)
        self.assertIn("self.tabs.set_closable((self.tab_separation, self.tab_png2svg, self.tab_relief))", src)
        self.assertNotIn("tabs.addTab(self.tab_previews", src)       # "Engrave an image": removed

    def test_no_tab_toolbar_left(self):
        """Plus de bandeau d'outils dans les onglets : tout est dans les barres flottantes."""
        src = ui_source()
        self.assertEqual(src.count("TabToolBar"), 0)
        self.assertEqual(src.count("._fullscreen_control"), 0)

    def test_one_fullscreen_button_for_every_tab(self):
        # A single "Full screen", in the main bar next to ko-fi, for the displayed tab.
        src = read(os.path.join("ui", "app", "main_window.py"))
        tabs = read(os.path.join("ui", "app", "tabs.py"))
        body = tabs[tabs.index("def toggle_current_fullscreen"):]
        body = body[:body.index("\n    def ", 10)]
        for call in ("self.open_vector_editor_fullscreen()", 'tr("png2svg.fullscreen_title")',
                     "self.open_fullscreen("):
            self.assertIn(call, body)
        self.assertEqual(src.count("fullscreen_requested.connect"), 1)     # no more button per tab
        self.assertIn("actions.fullscreen_requested.connect(self.tabs.toggle_current_fullscreen)", src)

    def test_preview_options_are_in_the_2d_side_panel(self):
        src = ui_source()
        tab = read(os.path.join("ui", "tabs", "preview_2d", "tab.py"))
        self.assertIn("for check in (self.flip_check, self.negative_check, self.hide_rapid_check):\n"
                      "            form.addRow(check)", tab)
        # The display options are read by the tab itself; "Optimise the path" is linked to the placement,
        # read by the job.
        self.assertIn('bind(self.tab_vector_2d.optimize_path_check, self.placement, "optimize_path")', src)
        self.assertIn("optimize_path=self.placement.optimize_path",
                      read(os.path.join("controllers", "job.py")))
        self.assertNotIn("left_bottom_layout.addWidget(self.chk_", src)

    def test_generate_shows_the_2d_tab_as_soon_as_it_starts(self):
        job = read(os.path.join("controllers", "job.py"))
        start = job[:job.index("        worker.start()")]
        self.assertTrue(start.rstrip().endswith("self.started.emit()"))
        main = read(os.path.join("ui", "app", "main_window.py"))
        self.assertIn("self.job.started.connect(display.generation_started)", main)
        self.assertIn("show_preview=lambda: self.main_tabs_view.setCurrentWidget(self.tab_vector_2d)", main)
        view = read(os.path.join("ui", "app", "job_display.py"))
        view = view[view.index("def generation_started"):]
        view = view[:view.index("\n    def ")]
        self.assertTrue(view.rstrip().endswith("self._show_preview()"))

    def test_machine_panel_scrolls_instead_of_being_crushed(self):
        src = ui_source()
        self.assertIn("center_bottom_scroll.setWidget(self.machine_panel)", src)
        # The scroll area is the "Engraver" tab of the bottom panel.
        self.assertIn('("machine", tr("panel.machine"), center_bottom_scroll)', src)
        self.assertIn("self.center_v_splitter.addWidget(self.bottom_panel)", src)

    def test_sent_gcode_is_followed_in_the_machine_panel(self):
        self.assertNotIn("SentGcodeLog()", read(os.path.join("ui", "tabs", "job_queue", "tab.py")))
        self.assertIn("self.text_edit.setReadOnly(True)",
                      read(os.path.join("ui", "machine", "sent_gcode", "log.py")))
        # A single send launcher (direct and queue): each line sent is added to the follow-up.
        self.assertIn("c.stream_lines_sent.connect(panel.sent_gcode_log.append_lines)",
                      read(os.path.join("ui", "app", "job_display.py")))
        self.assertIn("self.streamer.lines_sent.connect(self.stream_lines_sent)",
                      read(os.path.join("controllers", "machine_connection.py")))
        self.assertIn("sent_log=self.machine_panel.sent_gcode_log", ui_source())
        self.assertIn("start_stream=engraver.start_stream", ui_source())

    def test_import_button_is_the_shared_import_button(self):
        # "Load Image" and "Import SVG / DXF": the same big button (ui.utils.import_button).
        src = ui_source()
        self.assertIn('import_button(tr("ui.vector_import_drop")', src)

    def test_load_image_button_is_on_two_lines(self):
        from laser_studio.i18n import TRANSLATIONS
        for lang, text in TRANSLATIONS["img.load"].items():
            self.assertEqual(text.count("\n"), 1, lang)

    def test_resolution_stack_does_not_stretch(self):
        self.assertIn("self.stack.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)",
                      " ".join(read(os.path.join("ui", "vector_editor", "image", "resolution_box.py")).split())
                      .replace("( ", "(").replace(" )", ")"))

    def test_pages_are_no_longer_tabs_of_the_left_column(self):
        src = ui_source()
        self.assertNotIn("tabs.addTab(tab_mach,", src)
        self.assertNotIn("tabs.addTab(tab_gcode_cfg,", src)
        self.assertIn("self.tab_grbl_config = build_grbl_config_page(", src)

    def test_machine_params_and_test_matrix_are_no_longer_tabs_either(self):
        src = ui_source()
        self.assertNotIn('tabs.addTab(tab_machine_params', src)
        self.assertNotIn('tabs.addTab(tab_matrix', src)
        self.assertIn("self.tab_machine_params, self.machines = build_machine_params_page(", src)
        self.assertIn("self.tab_matrix, self.matrix_image = build_test_matrix_page(", src)

    def test_other_tabs_are_still_there(self):
        src = ui_source()
        # Origin and offset: "Job position" frame, in the "Engrave" tab; Layers: central tab.
        self.assertIn("layout.addWidget(self.job_position_box)", src)
        self.assertIn('layout.addRow(tr("dim.origin"), self.origin_combo)', src)
        self.assertIn('bind(combo, placement, "origin", to_widget=combo.findData', src)   # code, not the label
        for widget in ("self.offset_x_spin", "self.offset_y_spin"):
            self.assertRegex(src, rf"layout\.addRow\(tr\(\"[a-z_.]+\"\), {re.escape(widget)}\)")
        self.assertNotIn('tr("tab.dimensions")', src)
        self.assertNotIn('tr("tab.image_filters")', src)
        self.assertIn('tabs.addTab(self.tab_vector_editor, tr("ui.tab_vector_editor"))', src)
        self.assertIn('tabs.addTab(self.tab_vector_2d, tr("ui.tab_2d_preview"))', src)
        order = [src.index(k) for k in ('tabs.addTab(self.tab_vector_editor, tr("ui.tab_vector_editor"))',
                                         'tabs.addTab(self.layers_tab, tr("tab.layers"))',
                                         'tabs.addTab(self.tab_vector_2d, tr("ui.tab_2d_preview"))')]
        self.assertEqual(order, sorted(order))


class ShowWindowTests(unittest.TestCase):
    """WindowController : fenêtres de réglages (ouvertes par WindowForms), onglets demandés par le menu."""

    def setUp(self):
        try:
            self.mod = importlib.import_module("laser_studio.controllers.window")
            self.forms_mod = importlib.import_module("laser_studio.ui.app.window_forms")
        except ImportError:
            self.skipTest("controllers.window non importable ici")
        self.pages = types.SimpleNamespace(machine_params=object(), grbl=object(), test_matrix=object())

    def make(self, settings_pages=None, main_tabs=None, vector_tab=None):
        # Without a window: the controller receives what it uses.
        if settings_pages is None:
            settings_pages = {"machine_params": (self.pages.machine_params, "tab.machine_params"),
                              "grbl": (self.pages.grbl, "tab.grbl_config")}
        return self.mod.WindowController(
            None, forms=self.forms_mod.WindowForms(None), dialogs=mock.Mock(), tabs=mock.Mock(),
            vector=types.SimpleNamespace(tab=vector_tab), settings_pages=settings_pages, main_tabs=main_tabs)

    class Recorder:
        created = []

        def __init__(self, parent, title, page, key, *a, **k):
            self.args = (title, page, key)
            self.fronted = 0
            type(self).created.append(self)

        def bring_to_front(self):
            self.fronted += 1

    def test_machine_and_grbl_share_one_settings_window(self):
        # "Engraver settings" and "GRBL configuration": one "Settings" window, the list of
        # categories on the left, opened on the requested page.
        obj = self.make()
        obj.forms = mock.Mock()
        obj.show_settings_window("grbl")
        title, pages, current = obj.forms.settings_categories.call_args.args
        self.assertEqual([(key, page) for key, _title, page in pages],
                         [("machine_params", self.pages.machine_params), ("grbl", self.pages.grbl)])
        self.assertEqual(current, "grbl")
        obj.forms.settings_window.assert_not_called()

    def test_the_test_matrix_keeps_its_own_window(self):
        self.Recorder.created = []
        obj = self.make({"test_matrix": (self.pages.test_matrix, "tab.test_matrix")})
        with mock.patch.object(self.forms_mod, "SettingsWindow", self.Recorder):
            obj.show_settings_window("test_matrix")
            obj.show_settings_window("test_matrix")
        self.assertEqual(len(self.Recorder.created), 1)
        self.assertIs(self.Recorder.created[0].args[1], self.pages.test_matrix)
        self.assertEqual(self.Recorder.created[0].fronted, 2)

    def test_missing_page_is_ignored(self):
        self.Recorder.created = []
        obj = self.make(settings_pages={})
        with mock.patch.object(self.forms_mod, "SettingsWindow", self.Recorder):
            obj.show_settings_window("grbl")
        self.assertEqual(self.Recorder.created, [])

    def test_vector_tools_open_the_vector_editor_first(self):
        editor_tab = object()
        obj = self.make(vector_tab=editor_tab)
        calls = []
        obj.tabs.show = lambda tab: calls.append(tab)
        obj.run_in_vector_editor(lambda: calls.append("puzzle"))
        self.assertEqual(calls, [editor_tab, "puzzle"])

    def test_menu_shows_a_tab_by_its_name(self):
        separation = object()
        obj = self.make(main_tabs={"tab_separation": separation})
        obj.show_main_tab("tab_separation")
        obj.tabs.show.assert_called_once_with(separation)
        obj.show_main_tab("tab_inconnu")                       # ignored
        self.assertEqual(obj.tabs.show.call_count, 1)

    def test_dithering_algorithm_is_remembered(self):
        from laser_studio.controllers import image_object_actions as module
        stored = memory_preferences(self)["UIConfig"].values
        self.assertEqual(module.remembered_algorithm(), "Floyd-Steinberg")     # nothing remembered: default
        stored[module.ALGORITHM_SETTING] = "Atkinson"
        self.assertEqual(module.remembered_algorithm(), "Atkinson")
        stored[module.ALGORITHM_SETTING] = "Algorithme disparu"                 # no longer in the list: ignored
        self.assertEqual(module.remembered_algorithm(), "Floyd-Steinberg")
        # Choice in the image list or in the comparison: remembered (ImageObjectActions.choose_algorithm).
        self.assertIn("algo.activated.connect(lambda index: images.choose_algorithm(algo.itemData(index)))",
                      read(os.path.join("ui", "vector_editor", "builder.py")))
        self.assertIn("dialog.algorithm_chosen.connect(on_choose)",
                      read(os.path.join("ui", "vector_editor", "forms.py")))


class ImageToolbarActionsTests(unittest.TestCase):
    """Pivoter / supprimer : l'image de l'onglet affiché (ImageToolbarActions)."""

    def setUp(self):
        try:
            from laser_studio.ui.app.image_actions import ImageToolbarActions
            from job_fakes import FakeDialogs
        except ImportError:
            self.skipTest("PyQt6 non importable ici")
        self.current = None
        self.dialogs = FakeDialogs()
        self.app_actions = mock.Mock()
        self.actions = ImageToolbarActions(self.app_actions, current_tab=lambda: self.current, dialogs=self.dialogs)
        self.previews, self.png2svg, self.separation = object(), object(), object()
        self.image, self.converter, self.sep = mock.Mock(), mock.Mock(), mock.Mock()
        self.image.has_image.return_value = False
        self.sep.has_image.return_value = False
        self.converter.image_path = None
        # Like main_window: each image tab registers itself.
        self.actions.add(self.previews, has_image=self.image.has_image,
                         rotate=lambda cw: (self.image.rotate_right if cw else self.image.rotate_left)(),
                         clear=self.image.clear, confirm_clear=False)
        self.actions.add(self.png2svg, has_image=lambda: bool(self.converter.image_path),
                         rotate=lambda cw: self.converter.rotate_image(90 if cw else -90),
                         clear=self.converter.clear_image)
        self.actions.add(self.separation, has_image=self.sep.has_image,
                         rotate=lambda cw: self.sep.rotate_image(-90 if cw else 90), clear=self.sep.clear)

    def assert_enabled(self, tab, image_actions):
        self.current = tab
        self.actions.update_state()
        self.app_actions.set_image_actions_enabled.assert_called_with(image_actions)

    def test_image_actions_need_an_image_on_the_current_tab(self):
        for tab in (self.previews, self.png2svg, self.separation, object()):
            self.assert_enabled(tab, False)
        self.image.has_image.return_value = True
        self.assert_enabled(self.previews, True)
        self.assert_enabled(self.separation, False)          # the image of another tab does not count
        self.assert_enabled(object(), False)
        self.sep.has_image.return_value = True
        self.assert_enabled(self.separation, True)
        self.converter.image_path = "/tmp/a.png"
        self.assert_enabled(self.png2svg, True)

    def test_toolbar_rotation_targets_the_current_tab(self):
        self.current = self.previews
        self.actions.rotate(True)
        self.image.rotate_right.assert_called_once()
        self.current = self.png2svg
        self.actions.rotate(True)
        self.converter.rotate_image.assert_called_once_with(90)
        self.current = self.separation
        self.actions.rotate(True)
        self.sep.rotate_image.assert_called_once_with(-90)     # PIL: positive = anticlockwise
        self.current = object()
        self.actions.rotate(True)                              # tab without image: nothing
        self.image.rotate_left.assert_not_called()

    def test_delete_asks_first_except_where_the_tab_asks_itself(self):
        self.current = self.previews
        self.actions.delete()
        self.image.clear.assert_called_once()
        self.assertEqual(self.dialogs.kinds(), [])             # ImageController.clear asks for itself
        self.current = self.separation
        self.dialogs.answer = False
        self.actions.delete()
        self.sep.clear.assert_not_called()
        self.dialogs.answer = True
        self.actions.delete()
        self.sep.clear.assert_called_once()
        self.assertEqual(self.dialogs.kinds(), ["confirm_yes_no", "confirm_yes_no"])


class MainTabsTests(unittest.TestCase):
    """Onglets du centre (MainTabs) : affichage, onglets facultatifs, plein écran, séparateurs."""

    def setUp(self):
        try:
            self.mod = importlib.import_module("laser_studio.ui.app.tabs")
        except ImportError:
            self.skipTest("PyQt6 non importable ici")
        self.view = mock.Mock()
        self.view.indexOf.return_value = -1                    # no close button to place during the tests
        self.vector_editor, self.png2svg = object(), object()
        self.preview_splitter = mock.Mock()
        self.tabs = self.mod.MainTabs(
            self.view, mock.Mock(), splitter=mock.Mock(), bottom_panel=mock.Mock(is_collapsed=lambda: False),
            preview_splitter=self.preview_splitter,
            vector_editor=self.vector_editor, recenter_vector_editor=lambda: None, png2svg=self.png2svg)

    def test_show_selects_or_raises_the_fullscreen_window(self):
        tab = mock.Mock()
        self.view.indexOf.return_value = 3
        self.tabs.show(tab)
        self.view.setTabVisible.assert_called_once_with(3, True)    # hidden at startup
        self.view.setCurrentWidget.assert_called_once_with(tab)
        self.view.indexOf.return_value = -1                    # tab opened full screen
        self.tabs.show(tab)
        tab.window().raise_.assert_called_once()

    def test_current_tab_fullscreen_dispatch(self):
        calls = []
        self.tabs.open_vector_editor_fullscreen = lambda: calls.append("vectoriel")
        self.tabs.open_fullscreen = lambda tab, title, close, tab_title, on_restored=None: calls.append(title)
        self.view.tabText.return_value = "Visualisation 2D"
        for tab in (self.vector_editor, self.png2svg, object()):
            self.view.currentWidget.return_value = tab
            self.tabs.toggle_current_fullscreen()
        from laser_studio.i18n import tr
        self.assertEqual(calls, ["vectoriel", tr("png2svg.fullscreen_title"), "Visualisation 2D"])

    def test_preview_2d_splitter_position_is_remembered(self):
        stored = memory_preferences(self)["UIConfig"].values
        self.preview_splitter.sizes.return_value = [900, 0]  # statistics folded: kept
        self.tabs.splitter.sizes.return_value = [600, 200]
        self.tabs.save_splitter_sizes()
        self.assertEqual(stored["preview_2d_side_sizes"], [900, 0])
        self.assertEqual(stored["center_v_splitter_sizes"], [600, 200])
        self.tabs.load_splitter_sizes()
        self.preview_splitter.setSizes.assert_called_once_with([900, 0])
        self.tabs.splitter.setSizes.assert_called_once_with([600, 200])


# --- SettingsWindow with fake Qt widgets ---------------------------------------------------
class FakeQt:
    store = {}

    class QDialog:
        def __init__(self, parent=None):
            self.calls = []
            self._geo = b"geo-initial"
            self.restored = None
            self.parent = parent

        def __getattr__(self, name):
            if name.startswith("__"):
                raise AttributeError(name)
            return lambda *a, **k: self.calls.append(name)

        def saveGeometry(self): return self._geo
        def restoreGeometry(self, value): self.restored = value
        def closeEvent(self, event): self.calls.append("super.closeEvent")
        def done(self, result): self.calls.append("super.done")
        def screen(self): raise AttributeError("pas d'écran dans le test")

    class QScrollArea:
        def __init__(self):
            self.widget = None
            self.resizable = None

        def setWidgetResizable(self, flag): self.resizable = flag
        def setWidget(self, w): self.widget = w

    class QVBoxLayout:
        def __init__(self, parent=None):
            self.widgets = []

        def setContentsMargins(self, *a): pass
        def addWidget(self, w): self.widgets.append(w)


def load_window_module():
    importlib.import_module("laser_studio.core.preferences")    # the real module, before the fake widgets
    fake_core = types.ModuleType("PyQt6.QtCore")
    fake_core.QSize = fake_core.Qt = None              # imported by ui/widgets/screen_fit, without a screen here
    fake_widgets = types.ModuleType("PyQt6.QtWidgets")
    fake_widgets.QDialog = FakeQt.QDialog
    fake_widgets.QScrollArea = FakeQt.QScrollArea
    fake_widgets.QVBoxLayout = FakeQt.QVBoxLayout
    with mock.patch.dict(sys.modules, {"PyQt6.QtCore": fake_core, "PyQt6.QtWidgets": fake_widgets}):
        sys.modules.pop("laser_studio.ui.settings.window", None)
        module = importlib.import_module("laser_studio.ui.settings.window")
    sys.modules.pop("laser_studio.ui.settings.window", None)
    return module


class SettingsWindowTests(unittest.TestCase):
    def setUp(self):
        FakeQt.store = memory_preferences(self)["UIConfig"].values
        self.sw = load_window_module()

    def test_page_is_hosted_in_a_scroll_area_and_window_is_not_modal(self):
        page = object()
        w = self.sw.SettingsWindow(None, "Machine & Profils", page, "machine")
        self.assertIs(w.scroll.widget, page)
        self.assertTrue(w.scroll.resizable)
        self.assertIn("setModal", w.calls)
        self.assertIn("setWindowTitle", w.calls)
        self.assertIn("resize", w.calls)            # fallback without a screen: default size

    def test_an_already_scrollable_page_is_not_wrapped_twice(self):
        page = FakeQt.QScrollArea()
        w = self.sw.SettingsWindow(None, "t", page, "machine_params")
        self.assertIs(w.scroll, page)

    def test_geometry_is_saved_on_close_and_restored_next_time(self):
        w = self.sw.SettingsWindow(None, "t", object(), "grbl")
        self.assertIsNone(w.restored)               # nothing remembered the first time
        w._geo = b"geo-utilisateur"
        w.closeEvent(object())
        self.assertEqual(FakeQt.store["settings_window/grbl/geometry"], b"geo-utilisateur")
        w2 = self.sw.SettingsWindow(None, "t", object(), "grbl")
        self.assertEqual(w2.restored, b"geo-utilisateur")
        other = self.sw.SettingsWindow(None, "t", object(), "machine")
        self.assertIsNone(other.restored)           # a key specific to each window

    def test_done_also_saves_the_geometry(self):
        w = self.sw.SettingsWindow(None, "t", object(), "machine")
        w._geo = b"x"
        w.done(0)
        self.assertEqual(FakeQt.store["settings_window/machine/geometry"], b"x")

    def test_bring_to_front(self):
        w = self.sw.SettingsWindow(None, "t", object(), "machine")
        w.calls.clear()
        w.bring_to_front()
        self.assertEqual(w.calls, ["show", "raise_", "activateWindow"])


class CameraPageTests(unittest.TestCase):
    """Page Caméra des Paramètres : rien n'est construit (ni webcam interrogée) avant son premier affichage."""

    def test_built_once_at_first_show(self):
        try:
            from PyQt6.QtWidgets import QApplication
            from laser_studio.ui.settings.camera_page import CameraPage
        except ImportError:
            self.skipTest("PyQt6 non importable ici")
        QApplication.instance() or QApplication([])
        controller = mock.MagicMock(overlay_thickness_mm=0.0, align_tag_params={}, profile=None)
        controller._bed_size.return_value = (400.0, 400.0)
        controller.list_devices.return_value = []
        controller.status_summary.return_value = "aucune caméra"
        made = []
        page = CameraPage(lambda: made.append(controller) or controller)
        self.assertEqual((made, controller.list_devices.call_count), ([], 0))
        page.show()
        page.hide()
        page.show()
        self.assertEqual((len(made), controller.list_devices.call_count), (1, 1))
        self.assertEqual(page.lbl_status.text(), "aucune caméra")
        page.close()


if __name__ == "__main__":
    unittest.main()
