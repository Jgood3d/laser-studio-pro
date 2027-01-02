"""Actions of the main window, shared by the menu and the toolbar.

A QAction carries the icon, label, shortcut and state (enabled, checked) of a command. The menu and the toolbar
show the same actions: a single place creates them, and a single place emits the signals.
"""

from PyQt6.QtCore import QObject, Qt, pyqtSignal
from PyQt6.QtGui import QAction, QIcon, QKeySequence
from PyQt6.QtWidgets import QApplication, QStyle

from laser_studio.core.version import APP_VERSION
from laser_studio.i18n import SUPPORTED_LANGUAGES, get_current_language, tr
from laser_studio.plugin_loader import tool_plugin, tool_plugins
from laser_studio.ui.utils import palette_icon


def standard_icon(theme_icon, fallback=QStyle.StandardPixmap.SP_FileIcon):
    """Icon of the system theme (freedesktop under Linux), otherwise standard icon of the Qt style, present on all
    platforms.

    Args:
        theme_icon: name of an icon of the system theme.
        fallback: QStyle standard pixmap used if the theme lacks it.

    Returns:
        The icon.
    """
    icon = QIcon.fromTheme(theme_icon)
    if icon.isNull():
        icon = QApplication.style().standardIcon(fallback)
    return icon


def bundled_icon(name, fallback):
    """Icon `name` of the bundled Breeze pack, in the text colour of the theme (see ui.utils.palette_icon),
    otherwise the standard icon `fallback`.

    Args:
        name: icon of the bundled Breeze pack.
        fallback: QStyle standard pixmap used if it is missing.

    Returns:
        The icon, in the text colour of the theme.
    """
    return palette_icon(
        name, QApplication.palette(), QApplication.style().standardIcon(fallback)
    )


# Extensions offered in "Fichier > Enregistrer le G-Code" (File > Save G-Code), one per
# entry.
GCODE_EXPORT_EXTENSIONS = (".gcode", ".nc", ".gc")
# Export formats of the vector drawing (controllers/vector_export.py).
VECTOR_EXPORT_FORMATS = ("svg", "dxf")


class AppActions(QObject):
    """All actions of the menu and toolbar, and their signals.

    AppMenuBar and AppToolBar only arrange these actions. The window (later a controller) subscribes to the
    signals:

        actions = AppActions(window)
        actions.save_project_requested.connect(window.project.save)

    The state goes through set_… methods (language, theme, actions on the image, saving of the G-Code).
    """

    # File
    new_project_requested = pyqtSignal()
    save_project_requested = pyqtSignal()
    save_project_as_requested = pyqtSignal()
    open_project_requested = pyqtSignal()
    recent_project_requested = pyqtSignal(str)  # project path
    recent_file_requested = pyqtSignal(str)  # drawing or image imported before
    open_file_requested = pyqtSignal()       # drawing or image in place of the current drawing
    add_file_requested = pyqtSignal()        # drawing or image next to the current drawing
    reload_file_requested = pyqtSignal()     # new version of the last imported file
    gcode_export_requested = pyqtSignal(str)  # extension : ".gcode"…
    vector_export_requested = pyqtSignal(str)  # format of the vector drawing: "svg", "dxf"
    # Saving the G-Code possible or not (submenu of the File menu)
    gcode_export_enabled_changed = pyqtSignal(bool)
    quit_requested = pyqtSignal()
    # Settings and tools: "machine_params", "grbl",
    # "test_matrix"
    settings_window_requested = pyqtSignal(str)
    language_selected = pyqtSignal(str)  # language code: "fr", "en"…
    theme_selected = pyqtSignal(str)  # theme code: "new_dusk", "new_dawn"…
    main_tab_requested = pyqtSignal(str)  # "tab_separation", "tab_png2svg", "tab_relief"
    focus_laser_requested = pyqtSignal()  # still laser at low power, to focus: on / off
    # Tools of the "Graver une image vectorielle" (engrave a vector image) tab
    vector_import_requested = pyqtSignal()
    # generators window, on "box", "puzzle", "ornament", "keychain", "coaster", "garland"
    generator_requested = pyqtSignal(str)
    camera_requested = pyqtSignal()  # Camera page of the "Paramètres" (settings) window (toolbar)
    camera_live_requested = pyqtSignal()  # live camera view
    history_requested = pyqtSignal()  # engraving history
    # View
    fullscreen_requested = pyqtSignal()  # shown tab in full screen

    job_queue_requested = pyqtSignal()  # queue: its tab in the bottom panel
    bottom_panel_toggled = pyqtSignal(bool)  # True: bottom panel unfolded (Ctrl+J)
    # Help
    documentation_requested = pyqtSignal()
    first_steps_requested = pyqtSignal()
    videos_requested = pyqtSignal()           # YouTube channel of the project, in the browser
    search_requested = pyqtSignal()           # search for an action by its name (F3)
    diagnostic_log_requested = pyqtSignal()   # startup and connection log, to copy for support
    about_requested = pyqtSignal()      # "À propos et soutien" (about): presentation, support, community, ko-fi
    # Image
    image_delete_requested = pyqtSignal()
    image_rotate_requested = pyqtSignal(bool)  # True: clockwise
    # G-code
    estimate_requested = pyqtSignal()
    generate_requested = pyqtSignal()
    gcode_import_requested = pyqtSignal()
    # Job menu (keyboard shortcuts valid in the whole window)
    send_job_requested = pyqtSignal()
    frame_requested = pyqtSignal()
    frame_contour_requested = pyqtSignal()
    pause_requested = pyqtSignal()
    resume_requested = pyqtSignal()
    emergency_stop_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._create_file_actions()
        self._create_settings_actions()
        self._create_view_actions()
        self._create_tools_actions()
        self._create_help_actions(parent)
        self._create_image_actions()
        self._create_gcode_actions()

    # -- state received from the window / controller

    def set_machine_state(self, can_realtime):
        """Emergency stop (F9, and its header button which follows the action): enabled if an engraver can receive a
        real time command or a followed engraving is running (`can_realtime`).

        Args:
            can_realtime: True if an engraver can receive real time commands or a followed engraving runs.
        """
        self.emergency_stop.setEnabled(can_realtime)

    def set_gcode_export_enabled(self, enabled):
        """Saving of the G-Code: enabled once the G-Code is generated.

        Args:
            enabled: True once there is a G-Code to save.
        """
        for action in self.gcode_export_actions.values():
            action.setEnabled(enabled)
        self.gcode_export_enabled_changed.emit(enabled)

    def set_language(self, code):
        """Check the language `code` in the menu.

        Args:
            code: language code, such as "fr" or "en".
        """
        for lang, action in self.language_actions.items():
            action.setChecked(lang == code)

    def set_theme(self, code):
        """Check the theme `code` in the menu.

        Args:
            code: theme code of THEMES.
        """
        for theme, action in self.theme_actions.items():
            action.setChecked(theme == code)

    def set_image_actions_enabled(self, enabled):
        """Delete and rotate: enabled if the tab shows an image.

        Args:
            enabled: True if the displayed tab has an image.
        """
        for action in self.image_actions:
            action.setEnabled(enabled)

    # -- creation

    def _action(self, icon, text, signal=None, *args):
        """QAction of this menu; `signal` (with `args`) emitted on click."""
        action = QAction(icon, text, self)
        if signal is not None:
            action.triggered.connect(lambda _checked=False: signal.emit(*args))
        return action

    def _create_file_actions(self):
        self.new_project = self._action(
            standard_icon(QIcon.ThemeIcon.DocumentNew),
            tr("menu.file.new_project"),
            self.new_project_requested,
        )
        self.new_project.setShortcut(QKeySequence.StandardKey.New)
        self.save_project = self._action(
            standard_icon(
                QIcon.ThemeIcon.DocumentSave,
                QStyle.StandardPixmap.SP_DialogSaveButton,
            ),
            tr("menu.file.save_project"),
            self.save_project_requested,
        )
        self.save_project.setShortcut(QKeySequence.StandardKey.Save)
        self.save_project_as = self._action(
            standard_icon(
                QIcon.ThemeIcon.DocumentSaveAs,
                QStyle.StandardPixmap.SP_DialogSaveButton,
            ),
            tr("menu.file.save_project_as"),
            self.save_project_as_requested,
        )
        # Not StandardKey.SaveAs: empty on some platforms.
        self.save_project_as.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.open_project = self._action(
            standard_icon(
                QIcon.ThemeIcon.DocumentOpen,
                QStyle.StandardPixmap.SP_DialogOpenButton,
            ),
            tr("menu.file.open_project"),
            self.open_project_requested,
        )
        self.open_project.setShortcut(QKeySequence.StandardKey.Open)
        # Drawing or image (SVG, DXF, PNG…): open, add, reload, as in LaserGRBL.
        self.open_file = self._action(bundled_icon("document-import", QStyle.StandardPixmap.SP_FileIcon),
                                      tr("menu.file.open_file"), self.open_file_requested)
        self.add_file = self._action(bundled_icon("list-add", QStyle.StandardPixmap.SP_FileIcon),
                                     tr("menu.file.add_file"), self.add_file_requested)
        self.reload_file = self._action(bundled_icon("view-refresh", QStyle.StandardPixmap.SP_BrowserReload),
                                        tr("menu.file.reload_file"), self.reload_file_requested)
        self.add_file.setEnabled(False)
        self.reload_file.setEnabled(False)
        self.recent_projects_icon = standard_icon(
            QIcon.ThemeIcon.DocumentOpenRecent,
            QStyle.StandardPixmap.SP_FileDialogDetailedView,
        )
        self.quit = self._action(
            standard_icon(
                QIcon.ThemeIcon.ApplicationExit,
                QStyle.StandardPixmap.SP_DialogCloseButton,
            ),
            tr("menu.file.quit"),
            self.quit_requested,
        )
        # StandardKey.Quit is empty on Windows (Alt+F4 is handled by the
        # system there): Ctrl+Q as fallback.
        self.quit.setShortcuts(
            QKeySequence.keyBindings(QKeySequence.StandardKey.Quit)
            or [QKeySequence("Ctrl+Q")]
        )
        self.gcode_export_icon = standard_icon(
            QIcon.ThemeIcon.DocumentSaveAs,
            QStyle.StandardPixmap.SP_DialogSaveButton,
        )
        self.gcode_export_actions = {
            extension: self._action(
                QIcon(), extension, self.gcode_export_requested, extension
            )
            for extension in GCODE_EXPORT_EXTENSIONS
        }
        # Nothing to save before the first generation.
        for action in self.gcode_export_actions.values():
            action.setEnabled(False)
        # The vector drawing can be exported at any time (with nothing to generate first).
        self.vector_export_icon = self.gcode_export_icon
        self.vector_export_actions = {
            fmt: self._action(QIcon(), f"{fmt.upper()}…", self.vector_export_requested, fmt)
            for fmt in VECTOR_EXPORT_FORMATS
        }

    def _create_view_actions(self):
        # Full screen of the shown tab, whichever it is (toolbar,
        # next to the ko-fi button; F11).
        self.fullscreen = self._action(
            bundled_icon("view-fullscreen", QStyle.StandardPixmap.SP_TitleBarMaxButton),
            tr("ui.vector_fullscreen"),
            self.fullscreen_requested,
        )
        self.fullscreen.setShortcut(QKeySequence(Qt.Key.Key_F11))
        # Bottom panel (engraver, G-Code, queue): unfolded or folded, Ctrl+J as in VS Code.
        self.bottom_panel = self._action(QIcon(), tr("menu.view.bottom_panel"))
        self.bottom_panel.setCheckable(True)
        self.bottom_panel.setShortcut(QKeySequence("Ctrl+J"))
        self.bottom_panel.toggled.connect(self.bottom_panel_toggled)
        # Queue (toolbar): its tab in the bottom panel.
        self.job_queue = self._action(
            standard_icon(
                "view-list-details",
                QStyle.StandardPixmap.SP_FileDialogDetailedView,
            ),
            tr("menu.view.job_queue"),
        )
        self.job_queue.triggered.connect(lambda: self.job_queue_requested.emit())

    def _create_settings_actions(self):
        # No QIcon.ThemeIcon entry for these settings: freedesktop icon
        # names.
        self.machine_params_window = self._action(
            standard_icon(
                "preferences-system", QStyle.StandardPixmap.SP_ComputerIcon
            ),
            tr("menu.file.settings"),           # "Paramètres" window (engraver, GRBL, language and theme)
            self.settings_window_requested,
            "machine_params",
        )
        self.language_icon = standard_icon(
            "preferences-desktop-locale", QStyle.StandardPixmap.SP_DirIcon
        )
        current_lang = get_current_language()
        self.language_actions = {}
        for code, label in SUPPORTED_LANGUAGES.items():
            action = self._action(QIcon(), label, self.language_selected, code)
            action.setCheckable(True)
            action.setChecked(code == current_lang)
            self.language_actions[code] = action

        from laser_studio.ui.app.theme import available_themes, current_theme_name

        self.theme_icon = standard_icon(
            "preferences-desktop-theme", QStyle.StandardPixmap.SP_DesktopIcon
        )
        current_theme = current_theme_name()
        self.theme_actions = {}
        for code, label_key in available_themes():
            action = self._action(
                QIcon(), tr(label_key), self.theme_selected, code
            )
            action.setCheckable(True)
            action.setChecked(code == current_theme)
            self.theme_actions[code] = action

    def set_focus_laser_on(self, on):
        """Show whether the focusing laser is on: ticked button, whose text says what the next click does.

        Args:
            on: True if the laser is on.
        """
        self.focus_laser.setChecked(on)
        self.focus_laser.setText(tr("menu.tools.focus_laser_off" if on else "menu.tools.focus_laser"))

    def _create_tools_actions(self):
        self.focus_laser = self._action(
            bundled_icon("laser-focus", QStyle.StandardPixmap.SP_DialogYesButton),
            tr("menu.tools.focus_laser"),
            self.focus_laser_requested,
        )
        self.focus_laser.setCheckable(True)
        # Icons of the bundled Breeze pack, in the theme colour: the desktop
        # icon theme (Adwaita…) does not have most of them.
        # Grid of test squares; "-symbolic": the only variant present
        # in Adwaita.
        self.test_matrix_window = self._action(
            bundled_icon("view-grid-symbolic", QStyle.StandardPixmap.SP_FileDialogListView),
            tr("tab.test_matrix"),
            self.settings_window_requested,
            "test_matrix",
        )
        # Shortcuts to the central tabs opened on demand (see show_main_tab).
        self.separation_tab = self._action(
            bundled_icon("color-management", QStyle.StandardPixmap.SP_DriveNetIcon),
            tr("sep.tab_title"),
            self.main_tab_requested,
            "tab_separation",
        )
        self.png2svg_tab = self._action(
            bundled_icon("path-simplify", QStyle.StandardPixmap.SP_FileIcon),
            tr("png2svg.tab_title"),
            self.main_tab_requested,
            "tab_png2svg",
        )
        self.relief_tab = self._action(
            bundled_icon("games-config-board", QStyle.StandardPixmap.SP_FileDialogContentsView),
            tr("relief.tab_title"),
            self.main_tab_requested,
            "tab_relief",
        )
        self.tool_actions = (
            self.focus_laser,
            self.test_matrix_window,
            self.separation_tab,
            self.png2svg_tab,
            self.relief_tab,
        )

        # Vector editor tools: they open its tab first.
        self.vector_import = self._action(
            bundled_icon("document-import", QStyle.StandardPixmap.SP_FileIcon),
            tr("menu.tools.import_vector"),
            self.vector_import_requested,
        )
        # Direct access to each generator: the generators window, open on its page.
        self.generator_actions = {
            tool.key: self._action(bundled_icon(tool.icon, QStyle.StandardPixmap.SP_DirIcon), tr(tool.menu_title),
                                   self.generator_requested, tool.key)
            for tool in tool_plugins()
        }
        self.camera = self._action(
            bundled_icon("camera-photo", QStyle.StandardPixmap.SP_ComputerIcon),
            tr("menu.tools.camera"),
            self.camera_requested,
        )
        self.camera_live = self._action(
            bundled_icon("camera-video", QStyle.StandardPixmap.SP_MediaPlay),
            tr("menu.tools.camera_live"),
            self.camera_live_requested,
        )
        self.history = self._action(
            bundled_icon("chronometer", QStyle.StandardPixmap.SP_FileDialogInfoView),
            tr("menu.tools.history"),
            self.history_requested,
        )
        # The "getting started" pages (library) first. The import is not listed: its entries are in the File menu, and
        # `vector_import` stays for the toolbar.
        starts = [action for key, action in self.generator_actions.items() if tool_plugin(key).start]
        self.vector_tool_actions = (
            *starts,
            *(action for action in self.generator_actions.values() if action not in starts),
        )
        # The live camera view (follow the engraving) is in the Job menu. The engraving history is in
        # the File menu; macros and camera settings (self.camera, kept for the toolbar)
        # in the "Paramètres" window.

    def _create_help_actions(self, parent):
        # Version: application icon (defined in main.py).
        window_icon = (
            parent.windowIcon()
            if hasattr(parent, "windowIcon")
            else QApplication.windowIcon()
        )
        self.version = self._action(
            window_icon, f"{tr('menu.help.version')} {APP_VERSION}"
        )
        self.version.setEnabled(False)
        # Online documentation (GitHub Pages site, in the browser), F1 key.
        self.documentation = self._action(
            standard_icon(
                QIcon.ThemeIcon.HelpFaq,
                QStyle.StandardPixmap.SP_DialogHelpButton,
            ),
            tr("menu.help.documentation"),
            self.documentation_requested,
        )
        self.documentation.setShortcut(QKeySequence.StandardKey.HelpContents)
        # Presentation videos: YouTube channel of the project, in the browser.
        self.videos = self._action(QIcon(), tr("menu.help.videos"), self.videos_requested)
        # Action search (controllers/action_search.py). Shortcut for the whole application: the full screen
        # tab and the settings windows are other windows.
        self.search = self._action(
            standard_icon(QIcon.ThemeIcon.EditFind, QStyle.StandardPixmap.SP_FileDialogContentsView),
            tr("menu.help.search"), self.search_requested)
        self.search.setShortcuts([QKeySequence("F3"), QKeySequence("Ctrl+Shift+P")])
        self.search.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        # First steps: machine, connection, homing, framing (controllers/first_steps.py).
        self.first_steps = self._action(QIcon(), tr("menu.help.first_steps"), self.first_steps_requested)
        self.diagnostic_log = self._action(QIcon(), tr("menu.help.diagnostic"), self.diagnostic_log_requested)
        self.about = self._action(
            standard_icon(
                QIcon.ThemeIcon.HelpAbout,
                QStyle.StandardPixmap.SP_MessageBoxInformation,
            ),
            tr("menu.help.about"),
            self.about_requested,
        )

    def _create_image_actions(self):
        # Bundled Breeze icons, in the theme colour: the same as in the floating bars of
        # the vector editor (undo, rotate, delete…), whatever the desktop icon theme.
        # Loaded image: deletion, rotation. They act on the image of the shown tab (Separation,
        # Vectorisation, Relief).
        self.image_delete = self._action(
            bundled_icon(
                "edit-delete", QStyle.StandardPixmap.SP_TrashIcon
            ),
            tr("img.delete"),
            self.image_delete_requested,
        )
        self.image_rotate_left = self._action(
            bundled_icon(
                "object-rotate-left",
                QStyle.StandardPixmap.SP_ArrowBack,
            ),
            tr("img.rotate_left"),
            self.image_rotate_requested,
            False,
        )
        self.image_rotate_right = self._action(
            bundled_icon(
                "object-rotate-right",
                QStyle.StandardPixmap.SP_ArrowForward,
            ),
            tr("img.rotate_right"),
            self.image_rotate_requested,
            True,
        )
        # Active only with a loaded image, on a tab that
        # displays it (see update_image_actions_state).
        self.image_actions = (
            self.image_delete,
            self.image_rotate_left,
            self.image_rotate_right,
        )
        self.set_image_actions_enabled(False)

    def _create_gcode_actions(self):
        self.estimate = self._action(
            bundled_icon("chronometer", QStyle.StandardPixmap.SP_FileDialogInfoView),
            tr("gcode.estimate"),
            self.estimate_requested,
        )
        self.gcode_import = self._action(
            standard_icon(
                "document-import", QStyle.StandardPixmap.SP_FileIcon
            ),
            tr("gcode.import"),
            self.gcode_import_requested,
        )
        # Job menu: everyday actions from the keyboard. Ctrl+G is taken by "Grouper" (group) of the vector
        # editor: function keys, like "run" in code editors (F5).
        self.job_actions = []
        for name, key, shortcut, signal in (
            ("generate", "menu.job.generate", "F5", self.generate_requested),
            ("frame", "menu.job.frame", "F6", self.frame_requested),
            ("frame_contour", "menu.job.frame_contour", "Shift+F6", self.frame_contour_requested),
            ("send", "menu.job.send", "Ctrl+Return", self.send_job_requested),
            ("pause", "menu.job.pause", "F7", self.pause_requested),
            ("resume", "menu.job.resume", "F8", self.resume_requested),
        ):
            action = self._action(QIcon(), tr(key), signal)
            action.setShortcut(QKeySequence(shortcut))
            action.setObjectName(f"job_{name}")
            self.job_actions.append(action)
        # Emergency stop: F9 next to pause and resume. Not Esc, which cancels tools and windows and
        # which a window shortcut would steal from them.
        self.emergency_stop = self._action(QIcon(), tr("menu.job.emergency_stop"), self.emergency_stop_requested)
        self.emergency_stop.setShortcut(QKeySequence("F9"))
        self.emergency_stop.setObjectName("job_emergency_stop")
        self.emergency_stop.setEnabled(False)
