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


# Extensions proposées dans « Fichier > Enregistrer le G-Code », une par
# entrée.
GCODE_EXPORT_EXTENSIONS = (".gcode", ".nc", ".gc")
# Formats de l'export du dessin vectoriel (controllers/vector_export.py).
VECTOR_EXPORT_FORMATS = ("svg", "dxf")


class AppActions(QObject):
    """All actions of the menu and toolbar, and their signals.

    AppMenuBar and AppToolBar only arrange these actions. The window (later a controller) subscribes to the
    signals:

        actions = AppActions(window)
        actions.save_project_requested.connect(window.project.save)

    The state goes through set_… methods (language, theme, actions on the image, saving of the G-Code).
    """

    # Fichier
    new_project_requested = pyqtSignal()
    save_project_requested = pyqtSignal()
    save_project_as_requested = pyqtSignal()
    open_project_requested = pyqtSignal()
    recent_project_requested = pyqtSignal(str)  # chemin du projet
    gcode_export_requested = pyqtSignal(str)  # extension : ".gcode"…
    vector_export_requested = pyqtSignal(str)  # format du dessin vectoriel : "svg", "dxf"
    # Enregistrement du G-Code possible ou non (sous-menu du menu Fichier)
    gcode_export_enabled_changed = pyqtSignal(bool)
    quit_requested = pyqtSignal()
    # Paramètres et outils : "machine_params", "grbl",
    # "test_matrix"
    settings_window_requested = pyqtSignal(str)
    language_selected = pyqtSignal(str)  # code de langue : "fr", "en"…
    theme_selected = pyqtSignal(str)  # code de thème : "new_dusk", "new_dawn"…
    stencil_studio_requested = pyqtSignal()
    main_tab_requested = pyqtSignal(str)  # "tab_separation", "tab_png2svg", "tab_relief"
    # Outils de l'onglet « Graver une image vectorielle »
    vector_import_requested = pyqtSignal()
    # fenêtre des générateurs, sur « box », « puzzle », « ornament », « keychain », « coaster », « garland »
    generator_requested = pyqtSignal(str)
    camera_requested = pyqtSignal()  # page Caméra de la fenêtre Paramètres (barre d'outils)
    camera_live_requested = pyqtSignal()  # vue caméra en direct
    history_requested = pyqtSignal()  # historique des gravures
    # Affichage
    fullscreen_requested = pyqtSignal()  # onglet affiché en plein écran

    job_queue_requested = pyqtSignal()  # file d'attente : son onglet du panneau du bas
    bottom_panel_toggled = pyqtSignal(bool)  # True : panneau du bas déplié (Ctrl+J)
    # Aide
    documentation_requested = pyqtSignal()
    first_steps_requested = pyqtSignal()
    search_requested = pyqtSignal()           # recherche d'une action par son nom (F3)
    diagnostic_log_requested = pyqtSignal()   # journal de lancement et de connexion, à copier pour le support
    about_requested = pyqtSignal()      # « À propos et soutien » : présentation, support, communauté, ko-fi
    # Image
    image_delete_requested = pyqtSignal()
    image_rotate_requested = pyqtSignal(bool)  # True : sens horaire
    # G-code
    estimate_requested = pyqtSignal()
    generate_requested = pyqtSignal()
    gcode_import_requested = pyqtSignal()
    # Menu Job (raccourcis clavier valables dans toute la fenêtre)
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

    # -- état reçu de la fenêtre / du contrôleur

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

    # -- création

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
        # Pas StandardKey.SaveAs : vide sur certaines plateformes.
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
        # StandardKey.Quit est vide sous Windows (Alt+F4 y est géré par le
        # système) : Ctrl+Q en repli.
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
        # Rien à enregistrer avant la première génération.
        for action in self.gcode_export_actions.values():
            action.setEnabled(False)
        # Le dessin vectoriel s'exporte à tout moment (sans rien à générer d'abord).
        self.vector_export_icon = self.gcode_export_icon
        self.vector_export_actions = {
            fmt: self._action(QIcon(), f"{fmt.upper()}…", self.vector_export_requested, fmt)
            for fmt in VECTOR_EXPORT_FORMATS
        }

    def _create_view_actions(self):
        # Plein écran de l'onglet affiché, quel qu'il soit (barre d'outils,
        # à côté du bouton ko-fi ; F11).
        self.fullscreen = self._action(
            bundled_icon("view-fullscreen", QStyle.StandardPixmap.SP_TitleBarMaxButton),
            tr("ui.vector_fullscreen"),
            self.fullscreen_requested,
        )
        self.fullscreen.setShortcut(QKeySequence(Qt.Key.Key_F11))
        # Panneau du bas (graveur, G-Code, file d'attente) : déplié ou replié, Ctrl+J comme dans VS Code.
        self.bottom_panel = self._action(QIcon(), tr("menu.view.bottom_panel"))
        self.bottom_panel.setCheckable(True)
        self.bottom_panel.setShortcut(QKeySequence("Ctrl+J"))
        self.bottom_panel.toggled.connect(self.bottom_panel_toggled)
        # File d'attente (barre d'outils) : son onglet du panneau du bas.
        self.job_queue = self._action(
            standard_icon(
                "view-list-details",
                QStyle.StandardPixmap.SP_FileDialogDetailedView,
            ),
            tr("menu.view.job_queue"),
        )
        self.job_queue.triggered.connect(lambda: self.job_queue_requested.emit())

    def _create_settings_actions(self):
        # Pas d'entrée QIcon.ThemeIcon pour ces réglages : noms d'icônes
        # freedesktop.
        self.machine_params_window = self._action(
            standard_icon(
                "preferences-system", QStyle.StandardPixmap.SP_ComputerIcon
            ),
            tr("menu.file.settings"),           # fenêtre « Paramètres » (graveur, GRBL, langue et thème)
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

    def _create_tools_actions(self):
        # Icônes du pack Breeze embarqué, dans la couleur du thème : le thème
        # d'icônes du bureau (Adwaita…) n'a pas la plupart d'entre elles.
        # Grille de carrés de test ; « -symbolic » : seule variante présente
        # dans Adwaita.
        self.test_matrix_window = self._action(
            bundled_icon("view-grid-symbolic", QStyle.StandardPixmap.SP_FileDialogListView),
            tr("tab.test_matrix"),
            self.settings_window_requested,
            "test_matrix",
        )
        self.stencil_studio = self._action(
            bundled_icon("applications-graphics", QStyle.StandardPixmap.SP_DesktopIcon),
            tr("menu.tools.stencil_studio"),
            self.stencil_studio_requested,
        )
        # Raccourcis vers les onglets centraux ouverts à la demande (voir show_main_tab).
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
            self.test_matrix_window,
            self.stencil_studio,
            self.separation_tab,
            self.png2svg_tab,
            self.relief_tab,
        )

        # Outils de l'éditeur vectoriel : ouvrent d'abord son onglet.
        self.vector_import = self._action(
            bundled_icon("document-import", QStyle.StandardPixmap.SP_FileIcon),
            tr("menu.tools.import_vector"),
            self.vector_import_requested,
        )
        # Accès direct à chaque générateur : la fenêtre des générateurs, ouverte sur sa page.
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
        # Les pages « pour commencer » (bibliothèque) avant « Importer », les générateurs après.
        starts = [action for key, action in self.generator_actions.items() if tool_plugin(key).start]
        self.vector_tool_actions = (
            *starts,
            self.vector_import,
            *(action for action in self.generator_actions.values() if action not in starts),
        )
        # La vue caméra en direct (suivre la gravure) est dans le menu Job. L'historique des gravures est dans
        # le menu Fichier ; les macros et les réglages de la caméra (self.camera, gardée pour la barre d'outils)
        # dans la fenêtre Paramètres.

    def _create_help_actions(self, parent):
        # Version : icône de l'application (définie dans main.py).
        window_icon = (
            parent.windowIcon()
            if hasattr(parent, "windowIcon")
            else QApplication.windowIcon()
        )
        self.version = self._action(
            window_icon, f"{tr('menu.help.version')} {APP_VERSION}"
        )
        self.version.setEnabled(False)
        # Documentation en ligne (site GitHub Pages, dans le navigateur), touche F1.
        self.documentation = self._action(
            standard_icon(
                QIcon.ThemeIcon.HelpFaq,
                QStyle.StandardPixmap.SP_DialogHelpButton,
            ),
            tr("menu.help.documentation"),
            self.documentation_requested,
        )
        self.documentation.setShortcut(QKeySequence.StandardKey.HelpContents)
        # Recherche d'une action (controllers/action_search.py). Raccourci de toute l'application : l'onglet en plein
        # écran et les fenêtres de réglages sont d'autres fenêtres.
        self.search = self._action(
            standard_icon(QIcon.ThemeIcon.EditFind, QStyle.StandardPixmap.SP_FileDialogContentsView),
            tr("menu.help.search"), self.search_requested)
        self.search.setShortcuts([QKeySequence("F3"), QKeySequence("Ctrl+Shift+P")])
        self.search.setShortcutContext(Qt.ShortcutContext.ApplicationShortcut)
        # Premiers pas : machine, connexion, homing, cadrage (controllers/first_steps.py).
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
        # Icônes Breeze embarquées, dans la couleur du thème : les mêmes que dans les barres flottantes de
        # l'éditeur vectoriel (annuler, pivoter, supprimer…), quel que soit le thème d'icônes du bureau.
        # Image chargée : suppression, rotation. Elles agissent sur l'image de l'onglet affiché (Séparation,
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
        # Actives seulement avec une image chargée, sur un onglet qui
        # l'affiche (voir update_image_actions_state).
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
        # Menu Job : les actions de tous les jours au clavier. Ctrl+G est pris par « Grouper » de l'éditeur
        # vectoriel : touches de fonction, comme « lancer » dans les éditeurs de code (F5).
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
        # Arrêt d'urgence : F9 à côté de pause et reprise. Pas Échap, qui annule les outils et les fenêtres et
        # qu'un raccourci de la fenêtre leur volerait.
        self.emergency_stop = self._action(QIcon(), tr("menu.job.emergency_stop"), self.emergency_stop_requested)
        self.emergency_stop.setShortcut(QKeySequence("F9"))
        self.emergency_stop.setObjectName("job_emergency_stop")
        self.emergency_stop.setEnabled(False)
