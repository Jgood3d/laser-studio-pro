"""Main window of the application.

FullLaserStudio builds the window (init_ui), creates the models and controllers, connects the signals of its
panels and of the menu (_connect_app_actions) and handles its events (closing, drag and drop). What acts on the
window: controllers/window.py WindowController (settings, cross-cutting actions), MainTabs (tabs, full screen,
bottom panel), JobDisplay (results of the job, engraver state), ImageToolbarActions (toolbar actions on the
image).
"""
from types import SimpleNamespace

from PyQt6.QtWidgets import (QApplication, QHBoxLayout, QMainWindow, QScrollArea, QSplitter, QTabWidget,
                             QToolBar, QVBoxLayout, QWidget)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QDragEnterEvent, QDropEvent

from laser_studio.controllers.action_search import ActionSearchController
from laser_studio.controllers.app_update import AppUpdateController
from laser_studio.controllers.auto_compute import AutoComputeController
from laser_studio.controllers.compagnon import CompagnonController
from laser_studio.controllers.compagnon_files import CompagnonFilesController
from laser_studio.controllers.engraver import EngraverController
from laser_studio.controllers.first_steps import FirstStepsController
from laser_studio.controllers.job import JobController
from laser_studio.controllers.engraver_badge import EngraverBadgeController
from laser_studio.controllers.launch import LaunchController
from laser_studio.controllers.pause_all import PauseAllController
from laser_studio.controllers.separation_image import SeparationImage
from laser_studio.controllers.vector_import import IMAGE_EXTENSIONS, OPEN
from laser_studio.controllers.job_follow import JobFollowController
from laser_studio.controllers.machine_connection import MachineConnection
from laser_studio.controllers.project import PROJECT_EXTENSION, ProjectController
from laser_studio.core import update_check
from laser_studio.core.constants import HELP_HOME, INSTALL_PAGE
from laser_studio.core.debug_log import get_logger
from laser_studio.core.preferences import machine_preferences, ui_preferences
from laser_studio.i18n import tr
from laser_studio.gcode.rotary import RotaryConfig, surface_y
from laser_studio.models import auto_state
from laser_studio.models import machine_state as ms
from laser_studio.models.grbl import GrblConfig
from laser_studio.models.job_placement import JobPlacement
from laser_studio.models.layers import LayersModel
from laser_studio.models.machine import MachineConfig
from laser_studio.models.sheet import SheetConfig, sheet_name
from laser_studio.models.materials import material_label
from laser_studio.models.vector_document import VectorDocument
from laser_studio.ui.app.follow_tabs import connect_follow_tabs
from laser_studio.ui.app.image_actions import ImageToolbarActions
from laser_studio.ui.app.job_display import JobDisplay, set_homing_available
from laser_studio.ui.app.menu import AppActions, AppMenuBar, AppToolBar
from laser_studio.ui.app.bottom_panel import BottomPanel
from laser_studio.ui.app.header import AppHeader
from laser_studio.ui.app.search_entries import SearchEntries
from laser_studio.ui.app.tabs import MainTabs
from laser_studio.ui.app.theme import compact_density
from laser_studio.controllers.window import WindowController
from laser_studio.ui.app.window_forms import WindowForms
from laser_studio.ui.app.window_state import WindowState
from laser_studio.ui.binding import bind
from laser_studio.ui.machine.builder import build_machine_panel
from laser_studio.ui.machine.macros_builder import build_macros
from laser_studio.controllers.job_history import JobHistoryRecorder, duration_factor
from laser_studio.models.job_history import JobHistory
from laser_studio.ui.machine.job_position import JobPositionBox
from laser_studio.ui.dialogs.macros import MacroEditorDialog
from laser_studio.ui.settings.appearance import AppearancePage
from laser_studio.ui.settings.camera_page import CameraPage
from laser_studio.ui.settings.compagnon_page import CompagnonPage
from laser_studio.ui.settings.power_page import PowerPage
from laser_studio.controllers.power_inhibit import PowerInhibitController
from laser_studio.ui.settings.toolbar_page import ToolbarPage
from laser_studio.ui.settings.macros_page import MacrosPage
from laser_studio.ui.settings.grbl_config.builder import build_grbl_config_page
from laser_studio.ui.settings.machine_params.builder import build_machine_params_page
from laser_studio.ui.settings.test_matrix.builder import build_test_matrix_page
from laser_studio.ui.statusbar import StatusBar
from laser_studio.ui.tabs.compagnon import CompagnonTab
from laser_studio.ui.tabs.compagnon.tab import preview_thumbnail
from laser_studio.ui.tabs.console import ConsoleTab
from laser_studio.ui.tabs.job_queue.builder import build_job_queue_tab
from laser_studio.ui.tabs.layers.builder import build_layers_tab
from laser_studio.ui.tabs.png2svg.builder import build_png2svg_tab
from laser_studio.ui.tabs.preview_2d import Preview2DTab
from laser_studio.ui.tabs.preview_2d.launch_box import LaunchBox
from laser_studio.ui.tabs.relief import build_relief_tab
from laser_studio.ui.tabs.separation.builder import build_separation_tab
from laser_studio.ui.dialogs.first_steps import open_first_steps
from laser_studio.ui.user_dialogs import UserDialogs
from laser_studio.ui.wheel_guard import install_wheel_guard
from laser_studio.ui.vector_editor.builder import build_vector_editor, connect_plate_queue
from laser_studio.ui.widgets import FloatingToolBar
from laser_studio.ui.widgets.notice_bar import NoticeBar

log = get_logger()


class FullLaserStudio(QMainWindow):
    """Main window of Laser Studio Pro."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle(tr("ui.window_title"))
        self.resize(1600, 980)

        self.setAcceptDrops(True)
        # The wheel does not change a value when the mouse passes over it (ui/wheel_guard.py).
        install_wheel_guard(QApplication.instance())
        # State that is saved and restored: machine settings, profiles, project, chosen material.
        self.state = WindowState(self)

        # Dialogue with the engraver (port, threads, "homed" state); its
        # driving (connection, jog, sending a job, $$ configuration) is in
        # self.engraver, built further down.
        self.connection = MachineConnection(parent=self)
        # Dialogs of the controllers (messages, confirmations, files),
        # centred on the window: the controllers do not open QMessageBox
        # themselves, which allows testing them without a window.
        self.dialogs = UserDialogs(self)
        # Layers model (models/layers.py): single source of the layer settings.
        self.layer_manager = LayersModel(self)
        # Document of the vector editor (objects, undo / redo, clipboard);
        # the canvas (self.vector_canvas) is its view.
        self.vector_document = VectorDocument(self)
        # Machine settings (bed, spot, limits) and GRBL configuration: the settings
        # pages are bound to them (ui/binding.py), the logic reads them here.
        self.machine = MachineConfig(self)
        self.sheet = SheetConfig(self)             # sheet laid on the bed: size of the canvas
        self.grbl = GrblConfig(self)
        # Job placement (offset, origin, default lines/mm of images, path optimisation): the
        # fields of the "Position du job" (job position) box are bound to it, the logic reads it here.
        self.placement = JobPlacement(self)

        # Job: parameters, checks before generation, G-Code generation
        # (thread), estimate, export / import, test matrix. It reads the state
        # of the interface through the functions below; JobDisplay (created by
        # init_ui) displays its results: console, 2D preview.
        self.job = JobController(
            self.layer_manager, self.grbl, self.machine, self.placement, self.vector_document, self.dialogs,
            parent=self,
        )
        self.job.log.connect(self.log_message)
        self.job.status.connect(self.show_status_message)
        # Laser Studio Compagnon: pairing, and its machines offered as engravers ("compagnon:" ports).
        self.compagnon = CompagnonController(machine_preferences(), self.dialogs, parent=self)
        self.connection.remote_factory = self.compagnon.remote_for
        # Engraver: port, connection, driving, sending jobs, GRBL configuration.
        self.engraver = EngraverController(
            self.connection, self.grbl, self.dialogs,
            selected_port=lambda: self.machine_panel.connection_panel.selected_port(),
            selected_baudrate=lambda: self.machine_panel.connection_panel.selected_baudrate(),
            current_gcode=lambda: self.tab_console_gcode.gcode(),
            job_geometry=lambda: self.job.build_params(),
            set_homing_available=lambda available, tip: set_homing_available(
                (self.tab_grbl_config.homing_check, self.tab_matrix.homing_check), available, tip),
            gcode_stale=self.job.is_stale,
            launch_checks=self.job.launch_notes,
            computing=lambda: self.job.computing,
            remote_ports=self.compagnon.remote_ports,
            parent=self,
        )
        self.compagnon.machines_changed.connect(self.engraver.refresh_ports)
        # Parallel engravings: "Envoyer au laser" (send to laser) on a Compagnon's machine opens a follow-up tab.
        self.follows = JobFollowController(
            self.compagnon.remote_for, self.dialogs, upload_info=lambda text: self.connection.remote_upload_info(text),
            recorder_factory=lambda connection: self.job_history_recorder.for_connection(connection), parent=self)
        self.engraver.launch_remote = self.follows.launch
        self.engraver.launch_local = self.follows.launch_local
        self.engraver.follow_running = self.follows.follow_running
        self.follows.give_back = self.engraver.take_back
        self.engraver.busy_ports = self.follows.busy_ports
        self.follows.changed.connect(self.engraver.refresh_ports)

        # Automatic save of the project every 5 minutes, so as not to
        # lose anything in case of a crash or a power cut in the middle of a session.
        # Project file (save, open, recent, automatic
        # save); the state itself is read and applied again by
        # WindowState (capture_project / restore_project).
        self.project = ProjectController(
            self,
            capture=self.state.capture_project,
            restore=self.state.restore_project,
            show_recent_projects=lambda paths: (
                self.app_menu_bar.file_menu.set_recent_projects(paths),
                self.tab_vector_editor.empty_hint.set_recent_projects(paths),
            ),
            log_to_console=self.log_message,
            dialogs=self.dialogs,
            show_name=self._show_project,
            clear=self.state.clear_project, finish_edits=self.state.finish_edits,
        )
        self.autosave_timer = QTimer()
        self.autosave_timer.setInterval(5 * 60 * 1000)
        self.autosave_timer.timeout.connect(self.project.autosave)
        self.autosave_timer.start()

        self.init_ui()
        self.job_display.connect_machine(self.connection, self.engraver)
        self.job_display.follows_active = self.follows.any_active
        self.job_display.automatic = lambda: self.job.automatic
        self.follows.changed.connect(self.job_display.update_machine_state)
        self.follows.changed.connect(lambda: self.statusBar().set_engravings(
            sum(follow.active for follow in self.follows.follows)))
        connect_follow_tabs(self.follows, self.tabs, layer_colors=self.layer_manager.colors_by_name,
                            log=self.log_message, resume_in_panel=self.resume_followed_job,
                            material=lambda: (material_label(self.materials.model.current or ""),
                                              self.materials.current_look()),
                            countdown=self.engraver.countdown)
        # Engravings already running on the Compagnons: one tab each, once their machines are read.
        self.compagnon.machines_changed.connect(
            lambda: self.follows.follow_running_jobs(self.compagnon.running_jobs()))
        # Compagnons read again now, then regularly and on each refresh of the port list: a
        # Compagnon switched on after Laser Studio appears there.
        self.compagnon.watch()
        self.machine_panel.connection_panel.refresh_requested.connect(self.compagnon.rediscover)
        self.state.load_machine_settings()
        self.tabs.load_splitter_sizes()
        self.engraver.refresh_ports()
        # Deferred (instead of a direct call here): at this stage of __init__,
        # the window is not shown yet (main.py calls showMaximized()
        # after building FullLaserStudio, once the splash
        # screen has stayed a few seconds). A modal QMessageBox raised
        # now can therefore appear invisible/off screen before even
        # the window exists visually — the proposal is made on the first
        # display of the window (see showEvent).
        self._autosave_recovery_pending = True
        self.job_queue.load()
        self.project.mark_saved()                  # new project: nothing to save

    # -- Window construction

    def init_ui(self):
        """Build the menus, panels and tabs, and the models and controllers behind them."""
        self._build_app_menus()
        # "Pivoter" (rotate), "Supprimer" (delete), mirrors: act on the image of the shown tab
        # (each image tab registers there while being built).
        self.image_actions = ImageToolbarActions(
            self.app_actions, current_tab=lambda: self.main_tabs_view.currentWidget(),
            dialogs=self.dialogs, parent=self)

        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        main_layout = QHBoxLayout(main_widget)

        # No more left column: the settings pages open in windows ("Paramètres"
        # menu), the settings of an image are in the editor, the job position in the 2D preview.
        # The centre takes the whole width.
        # Job origin and offset, bound to the placement (shown in the "Graver" tab).
        self.job_position_box = JobPositionBox()
        self.job_position_box.bind_placement(self.placement)
        self._build_settings_pages()
        self.layers_tab, self.materials = build_layers_tab(
            self.layer_manager, self.machine, self.machines, self.state, self.dialogs, self)
        self.setStatusBar(StatusBar(self))

        center_widget = QWidget()
        center_panel = QVBoxLayout(center_widget)
        center_panel.setContentsMargins(0, 0, 0, 0)
        self.main_tabs_view = QTabWidget()
        self.main_tabs_view.setMovable(True)
        self.main_tabs_view.tabBar().setFocusPolicy(Qt.FocusPolicy.NoFocus)   # no focus frame (VS Code)
        self._build_center_tabs()
        center_bottom_scroll = self._build_machine_panel()
        # "Laser Studio Pro X.Y.Z is available": searched for by main.py once the window is shown.
        self.app_update_bar = NoticeBar(tr("app_update.open"))
        self.app_update = AppUpdateController(
            self.app_update_bar, lambda: self.window_controller.show_documentation(INSTALL_PAGE), parent=self)
        center_panel.addWidget(self.app_update_bar)
        center_panel.addWidget(self.center_v_splitter)
        self._build_job_tabs()

        # Bottom panel, like VS Code's: engraver, G-Code console and queue, under the
        # "Graver" tab only (MainTabs.keep_bottom_panel_on); folded or unfolded (Ctrl+J).
        self.tab_compagnon = self._build_compagnon_tab()
        self.bottom_panel = BottomPanel(
            [("machine", tr("panel.machine"), center_bottom_scroll),
             ("gcode", tr("ui.tab_console_gcode"), self.tab_console_gcode),
             ("queue", tr("ui.tab_job_queue"), self.tab_job_queue),
             ("compagnon", tr("compagnon.tab"), self.tab_compagnon)],
            self.center_v_splitter)
        self.center_v_splitter.addWidget(self.bottom_panel)
        self.center_v_splitter.setCollapsible(1, False)       # its tab bar always stays visible
        self.tabs = MainTabs(
            self.main_tabs_view, self,
            splitter=self.center_v_splitter, bottom_panel=self.bottom_panel,
            preview_splitter=self.tab_vector_2d.splitter,
            vector_editor=self.tab_vector_editor, recenter_vector_editor=self.vector_canvas.navigation.request_recenter,
            png2svg=self.tab_png2svg, parent=self,
        )
        # Header: badge, project name (editable in place) and the steps as buttons, instead of the tabs;
        # the reduced toolbar follows it on the same row (beyond its room, Qt stores the rest under "»").
        self.header = AppHeader()
        header_bar = QToolBar()
        header_bar.setObjectName("header_bar")
        header_bar.setMovable(False)
        header_bar.setFloatable(False)
        header_bar.toggleViewAction().setVisible(False)      # not in the right click of the bars: always there
        header_bar.addWidget(self.header)
        self.insertToolBar(self.main_toolbar, header_bar)
        self.tabs.bind_header(self.header)
        self.header.set_emergency_stop(self.app_actions.emergency_stop)
        if compact_density():                    # small screen: the menus behind ☰, the height to the canvas
            self.header.set_app_menus(self.app_menu_bar.fold())
        # Bottom panel (engraver, G-Code, queue): only in "Graver".
        self.tabs.keep_bottom_panel_on(self.tab_vector_2d)
        self.header.name_edited.connect(self.project.set_name)
        self.header.save_requested.connect(self.project.save_as)
        self._show_project(self.project.name, self.project.path)
        for model in (self.machine, self.sheet):
            model.changed.connect(lambda _changes: self._show_project(self.project.name, self.project.path))
        self._build_job_display()
        # "Séparation" (separation) tab shown: its previews, running late, are redone.
        self.main_tabs_view.currentChanged.connect(
            lambda index: (self.main_tabs_view.widget(index) is self.tab_separation
                           and self.separation.refresh_if_dirty()))
        self.main_tabs_view.currentChanged.connect(self.image_actions.update_state)
        # Tabs hidden at startup, opened on demand from the "Outils" menu (MainTabs.show).
        for tab in (self.tab_separation, self.tab_png2svg, self.tab_relief):
            self.main_tabs_view.setTabVisible(self.main_tabs_view.indexOf(tab), False)
        # Cross: closed, reopened from the "Outils" menu.
        self.tabs.set_closable((self.tab_separation, self.tab_png2svg, self.tab_relief))
        self._add_image_floating_toolbars()
        self.image_actions.update_state()

        # EXPLICIT minimum width of the centre. Without it, the minimum width would be computed
        # from the content: the vector editor toolbar (11 buttons, ~1500 px) and the
        # alignment row would impose about 1500 px on the window. Too narrow, the centre just
        # squeezes its buttons.
        center_widget.setMinimumWidth(480)
        # Splitters tabs / bottom panel and preview / statistics: positions stored.
        self.center_v_splitter.splitterMoved.connect(self.tabs.save_splitter_sizes)
        self.tab_vector_2d.splitter.splitterMoved.connect(self.tabs.save_splitter_sizes)

        main_layout.addWidget(center_widget)
        # Engraving history: each job sent (direct or queue) is recorded there when it ends.
        self.job_history = JobHistory(parent=self)
        self.job_history_recorder = JobHistoryRecorder(self.job_history, self.connection, context=lambda: {
            "profile": self.machines.current_name(), "max_speed": self.machine.max_speed,
            "accel": self.machine.accel, "s_max": self.grbl.smax, "laser_cmd": self.grbl.laser_cmd})
        self.engraver.stream_starting.connect(self.job_history_recorder.job_started)
        self.engraver.stream_ended.connect(self.job_history_recorder.job_ended)
        self.job.generated.connect(self.job_history_recorder.remember_estimate)
        # User macros: buttons of the job actions panel, filtered by machine profile.
        # "Gérer les macros" (manage macros): the "Macros" page of the "Paramètres" (settings) window.
        self.macros = build_macros(self.machine_panel.job_actions_panel, self.engraver,
                                   self.machines, self.dialogs, parent=self,
                                   manage=lambda: self.window_controller.show_settings_window("macros"))
        # Prevent sleep during an engraving (or as long as connected), according to the preferences.
        self.power_inhibit = PowerInhibitController(
            self.engraver, self.connection, log=self.log_message, other_jobs=self.follows.local_active, parent=self)
        self.follows.changed.connect(self.power_inhibit.refresh)
        # Actions that touch several parts of the window (theme, language, settings, camera, matrix,
        # Stencil Studio): created once all these parts are built, it receives them explicitly.
        self.window_controller = WindowController(
            self, forms=WindowForms(self), dialogs=self.dialogs, actions=self.app_actions, tabs=self.tabs,
            machine=self.machine, job=self.job, job_history=self.job_history,
            placement=self.placement, compagnon=self.compagnon,
            vector=SimpleNamespace(controller=self.vector_editor, canvas=self.vector_canvas,
                                   tab=self.tab_vector_editor),
            pages={"machine_params": self.tab_machine_params, "test_matrix": self.tab_matrix,
                   "matrix_image": self.matrix_image, "layers": self.layers_tab,
                   "preview": self.tab_vector_2d},
            settings_pages={"machine_params": (self.tab_machine_params, "tab.machine_params"),
                            "grbl": (self.tab_grbl_config, "tab.grbl_config"),
                            "appearance": (AppearancePage(self.app_actions.language_actions,
                                                          self.app_actions.theme_actions, updates=update_check),
                                           "settings.appearance"),
                            "camera": (CameraPage(lambda: self.window_controller.camera_controller()),
                                       "camera.dialog_title"),
                            "compagnon": (CompagnonPage(self.compagnon), "compagnon.title"),
                            "power": (PowerPage(self.power_inhibit), "settings.power"),
                            "toolbar": (ToolbarPage(self.app_actions,
                                                    on_apply=self.main_toolbar.rebuild),
                                        "settings.toolbar"),
                            "macros": (MacrosPage(lambda: MacroEditorDialog(*self.macros.editor_args()),
                                                  self.macros.save), "macros.title"),
                            "test_matrix": (self.tab_matrix, "tab.test_matrix")},
            main_tabs={"tab_png2svg": self.tab_png2svg, "tab_separation": self.tab_separation,
                       "tab_relief": self.tab_relief},
        )
        # Menus subscribed once the whole window is built.
        self._connect_app_actions(self.app_actions)
        self.project.refresh_recent_projects()
        self.vector_editor.importer.show_recent_files = self.app_menu_bar.file_menu.set_recent_files
        self.vector_editor.importer.refresh_recent_files()

    def _connect_app_actions(self, actions):
        """Subscribe the parts of the window to the signals of the menu and toolbar (AppActions)."""
        controller = self.window_controller
        # File
        actions.new_project_requested.connect(self.project.new)
        actions.save_project_requested.connect(self.project.save)
        actions.save_project_as_requested.connect(self.project.save_as)
        actions.gcode_export_requested.connect(
            lambda extension: self.job.export_gcode(extension, self.tab_console_gcode.gcode()))
        actions.vector_export_requested.connect(self.vector_editor.exporter.export)
        actions.open_project_requested.connect(self.project.open)
        actions.recent_project_requested.connect(self.project.open_path)
        self.tab_vector_editor.empty_hint.recent_requested.connect(self.project.open_path)
        self.tab_vector_editor.empty_hint.open_requested.connect(self.project.open)
        actions.quit_requested.connect(self.close)
        # Settings and tools
        actions.settings_window_requested.connect(controller.show_settings_window)
        self.main_toolbar.customize_requested.connect(
            lambda: controller.show_settings_window("toolbar")
        )
        actions.language_selected.connect(controller.select_language)
        actions.theme_selected.connect(controller.change_theme)
        actions.main_tab_requested.connect(controller.show_main_tab)
        actions.focus_laser_requested.connect(self.engraver.toggle_focus_laser)
        self.engraver.pointing_changed.connect(actions.set_focus_laser_on)
        in_editor, generators = controller.run_in_vector_editor, self.vector_generators
        actions.vector_import_requested.connect(lambda: in_editor(self.vector_editor.importer.open_dialog))
        importer, document = self.vector_editor.importer, self.vector_document
        actions.open_file_requested.connect(lambda: in_editor(lambda: importer.open_dialog(OPEN)))
        actions.add_file_requested.connect(lambda: in_editor(importer.add_dialog))
        actions.reload_file_requested.connect(lambda: in_editor(importer.reload_last))
        for signal in (document.object_added, document.object_removed, document.objects_reset):
            signal.connect(lambda *_args: actions.add_file.setEnabled(bool(document.objects)))
        actions.recent_file_requested.connect(
            lambda path: in_editor(lambda: importer.import_file(path)))
        actions.generator_requested.connect(lambda kind: in_editor(lambda: generators.open_generators(kind)))
        actions.camera_requested.connect(lambda: controller.show_settings_window("camera"))
        actions.camera_live_requested.connect(controller.open_camera_live)
        actions.history_requested.connect(controller.show_job_history)
        # View
        actions.fullscreen_requested.connect(self.tabs.toggle_current_fullscreen)
        panel = self.bottom_panel
        actions.job_queue_requested.connect(lambda: self.tabs.show_bottom_page("queue"))
        # Ctrl+J: window action (no more "Affichage" menu), as in VS Code; elsewhere than in
        # "Graver", the latter is shown first.
        self.addAction(actions.bottom_panel)
        actions.bottom_panel_toggled.connect(lambda shown: (
            self.tabs.toggle_bottom_panel(shown), actions.bottom_panel.setChecked(not panel.is_collapsed())))
        actions.bottom_panel.setChecked(not panel.is_collapsed())
        panel.collapsed_changed.connect(lambda collapsed: actions.bottom_panel.setChecked(not collapsed))
        self.statusBar().machine_clicked.connect(lambda: self.tabs.show_bottom_page("machine"))
        self.tab_vector_editor.vectorize_requested.connect(lambda: self.tabs.show(self.tab_png2svg))
        # Help
        # F1: the help page of the shown tab if it has one (HELP_PAGE), otherwise the help home page.
        actions.documentation_requested.connect(lambda: controller.show_documentation(
            getattr(self.main_tabs_view.currentWidget(), "HELP_PAGE", HELP_HOME)))
        self.first_steps = FirstStepsController(self.connection, {
            "machine": self.tab_machine_params.catalog_requested.emit,
            "connect": lambda: (self.tabs.show_bottom_page("machine"), self.engraver.ensure_connected()),
            "home": self.engraver.home,
            "frame": self.engraver.frame,
        }, ui_preferences(), parent=self)
        self.action_search = ActionSearchController(
            SearchEntries(self).all, lambda entries: controller.forms.action_search(
                entries, [actions.emergency_stop, actions.job_actions[4]]),            # F9 and F7 (pause)
            status=self.show_status_message, parent=self)
        actions.search_requested.connect(self.action_search.toggle)
        actions.first_steps_requested.connect(lambda: open_first_steps(self, self.first_steps))
        actions.videos_requested.connect(controller.show_videos)
        # Launch block of "Graver": each step calls the action of the existing buttons.
        self.auto_compute = AutoComputeController(
            self.job, current_gcode=self.tab_console_gcode.gcode, visible=self.tab_vector_2d.isVisible,
            burning=lambda: self.connection.is_streaming() or self.follows.local_active(), parent=self)
        self.launch = LaunchController(self.connection, self.engraver, self.job, self.placement,
                                       current_gcode=self.tab_console_gcode.gcode,
                                       generate=self.generate_current,
                                       is_empty=lambda: self.auto_compute.state == auto_state.EMPTY, parent=self)
        self.launch.changed.connect(self.launch_box.set_step)
        self.launch_box.set_step(self.launch.step)
        # Pause / Resume of the header: all engravings, on all pages, and nothing else.
        self.pause_all = PauseAllController(self.launch, self.follows, parent=self)
        self.pause_all.changed.connect(self.header.set_pause_action)
        self.header.set_pause_action(self.pause_all.action())
        self.header.pause_clicked.connect(self.pause_all.click)
        self.launch_box.run_requested.connect(self.launch.run)
        self.launch_box.skip_requested.connect(self.launch.launch_without_framing)
        self.launch_box.skip_home_requested.connect(self.launch.skip_homing)
        self.launch_box.skip_resume_requested.connect(self.launch.decline_resume)
        self.launch.resume_pending.connect(self.launch_box.set_resume_pending)
        self.launch.resume_second.connect(self.launch_box.set_resume_second)
        self.launch_box.resume_requested.connect(self.launch.resume_outdated_job)
        # Automatic computation of the G-Code when "Graver" is shown, and after each change.
        self.auto_compute.changed.connect(self.launch_box.set_auto)
        self.auto_compute.changed.connect(self.launch.refresh)
        for signal in (self.main_tabs_view.currentChanged, self.launch.changed, self.follows.changed):
            signal.connect(self.auto_compute.wake)
        self.tab_console_gcode.console_edit.textChanged.connect(self.auto_compute.console_edited)
        self.launch_box.cancel_requested.connect(self.auto_compute.cancel)
        self.launch_box.compute_requested.connect(self.generate_current)
        # Engraver status badge in the header; one click: "Graver", or the tab of the followed engraving.
        self.engraver_badge = EngraverBadgeController(self.connection, self.follows,
                                                      machine_name=self.machines.current_name, parent=self)
        self.engraver_badge.changed.connect(self.header.set_engraver_badge)
        self.header.badge_clicked.connect(self.show_engraver_badge_target)
        self.engraver_badge.refresh()
        # Computation problem in the block, and its button to the page where it is fixed.
        self.job.problem_changed.connect(self.launch_box.set_problem)
        self.launch_box.go_requested.connect(self.show_problem_target)
        # "Générer" (generate) from another page: we switch to "Graver", where the problem and its button are visible.
        # Never for an automatic computation, which the user did not ask for.
        self.job.problem_changed.connect(
            lambda text, _target: text and not self.job.automatic and self.tabs.show(self.tab_vector_2d))
        job_actions = self.machine_panel.job_actions_panel
        for signal in (job_actions.frame_requested, job_actions.frame_contour_requested, actions.frame_requested,
                       actions.frame_contour_requested):
            signal.connect(self.launch.note_framed)
        actions.about_requested.connect(controller.forms.about)
        actions.diagnostic_log_requested.connect(controller.forms.diagnostic_log)
        # Image
        actions.image_delete_requested.connect(self.image_actions.delete)
        actions.image_rotate_requested.connect(self.image_actions.rotate)
        # G-code
        actions.estimate_requested.connect(self.job.estimate)
        actions.generate_requested.connect(self.generate_current)
        actions.send_job_requested.connect(lambda: self.engraver.send_job())
        actions.frame_requested.connect(self.engraver.frame)
        actions.frame_contour_requested.connect(lambda: self.engraver.frame(contour=True))
        # F7 / F8 like the header Pause button: an engraving leaves in its follow-up tab, which takes the
        # link; the panel alone has nothing left to pause. F8 without a paused engraving: resume a job.
        actions.pause_requested.connect(self.pause_all.pause)
        actions.resume_requested.connect(lambda: self.pause_all.resume() or self.engraver.resume())
        actions.emergency_stop_requested.connect(self.engraver.emergency_stop)
        actions.emergency_stop_requested.connect(self.follows.emergency_stop_all)     # and all followed engravings
        # G-Code to regenerate: clickable mention in the status bar.
        self.job.gcode_stale_changed.connect(self.statusBar().set_gcode_stale)
        self.statusBar().regenerate_clicked.connect(self.generate_current)
        actions.gcode_import_requested.connect(self.job.import_gcode)

    def _build_app_menus(self):
        """Menu and toolbar: AppActions creates the shared actions and emits the signals, AppMenuBar and AppToolBar
        only arrange them (subscribed by _connect_app_actions).
        """
        self.app_actions = AppActions(self)
        self.app_menu_bar = AppMenuBar(self.app_actions)
        self.setMenuBar(self.app_menu_bar)
        self.main_toolbar = AppToolBar(self.app_actions, self)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.main_toolbar)

    def _build_job_display(self):
        """Display of the results of the job (JobController): status bar, console, statistics and 2D preview; the
        engraver state is added to it (JobDisplay.connect_machine).
        """
        self.job_display = JobDisplay(
            self.statusBar(), self.tab_console_gcode, self.tab_vector_2d, self.machine_panel,
            self.app_actions, self.dialogs,
            layers=self.layer_manager,
            test_matrix=lambda: self.job.last_test_matrix_params,
            show_preview=lambda: self.main_tabs_view.setCurrentWidget(self.tab_vector_2d),
            log=self.log_message,
            show_machine_panel=lambda: self.tabs.show_bottom_page("machine"),
            duration_factor=lambda: duration_factor(self.job_history.entries(), self.machines.current_name()),
            surface_y=lambda y: surface_y(y, RotaryConfig.from_settings(self.grbl)),
            parent=self,
        )
        display = self.job_display
        self.job.started.connect(display.generation_started)
        self.job.progress.connect(display.generation_progress)
        self.job.generated.connect(display.show_generated)
        self.job.failed.connect(display.generation_failed)
        self.job.stopped.connect(display.generation_stopped)
        self.job.reading.connect(display.show_reading)
        self.job.imported.connect(display.show_imported)
        self.job.cleared.connect(display.clear)
        self.tab_vector_2d.display_options_changed.connect(display.redraw)

    def _add_image_floating_toolbars(self):
        """Floating bars of the image tabs opened by the Tools menu: same shared actions (shared enabled state, see
        ImageToolbarActions.update_state), hidden as long as the tab has no image. Separation, PNG ⇒ SVG and
        relief: rotate, delete (mirrors and settings of the engraved image are those of the canvas image).
        """
        a = self.app_actions
        rotate = [a.image_rotate_left, a.image_rotate_right]
        self.separation_floating_toolbar = FloatingToolBar(
            [*rotate, None, a.image_delete], self.tab_separation.preview, top_margin=8)
        self.png2svg_floating_toolbar = FloatingToolBar(
            [*rotate, None, a.image_delete], self.tab_png2svg.converter.splitter)
        self.relief_floating_toolbar = FloatingToolBar(
            [*rotate, None, a.image_delete], self.tab_relief.preview_area, top_margin=34)
        # Without an image, nothing to rotate or delete: the bar does not hide the preview title.
        for bar in (self.separation_floating_toolbar, self.png2svg_floating_toolbar, self.relief_floating_toolbar):
            bar.setVisible(a.image_delete.isEnabled())
            a.image_delete.changed.connect(lambda bar=bar: bar.setVisible(a.image_delete.isEnabled()))

    def _show_project(self, name, path):
        """Project, sheet and bed at the top of the window."""
        sheet = self.sheet
        self.header.set_project(name, path, self.machine.bed_w, self.machine.bed_h,
                                "" if sheet.is_bed else sheet_name(sheet.width, sheet.height))

    def _build_machine_panel(self):
        """Machine panel (build_machine_panel), in a scrolling area: the "Engraver" tab of the bottom panel, under
        the tabs in `center_v_splitter`. Return the scroll area.

        Returns:
            The scroll area that holds the machine panel.
        """
        self.machine_panel = build_machine_panel(
            self.engraver, self.connection, self.machine.max_speed,
            max_speed_changed=self.tab_machine_params.max_speed_changed, help_parent=self)
        self.main_tabs_view.setMinimumHeight(150)
        # The machine panel (DRO, jog, direct console) needs ~400 px.
        # Reduced further down with the splitter, it scrolls instead of crushing its
        # frames until only their titles remain.
        center_bottom_scroll = QScrollArea()
        center_bottom_scroll.setWidget(self.machine_panel)
        center_bottom_scroll.setWidgetResizable(True)
        center_bottom_scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        center_bottom_scroll.setMinimumHeight(100)
        self.center_v_splitter = QSplitter(Qt.Orientation.Vertical)
        self.center_v_splitter.addWidget(self.main_tabs_view)       # then the bottom panel (init_ui)
        self.center_v_splitter.setStretchFactor(0, 3)
        self.center_v_splitter.setStretchFactor(1, 1)
        return center_bottom_scroll

    def _build_settings_pages(self):
        """Pages of the windows of the Settings menu (WindowController.show_settings_window): Engraver settings
        (machine profiles), Test matrix, GRBL configuration. The matrix follows the default lines/mm of the
        images (WindowController.sync_matrix_lines_mm).
        """
        # The window controller is created at the end of init_ui: the buttons call it at click time.
        self.tab_machine_params, self.machines = build_machine_params_page(
            self.machine, self.state, self.dialogs, self,
            link_layers_to_focal=lambda: self.layers_tab.link_all_to_focal(),
            focal_changed=lambda focal: self.window_controller.machine_focal_changed(focal))
        self.tab_matrix, self.matrix_image = build_test_matrix_page(
            self.placement.lines_mm, generate=lambda: self.window_controller.generate_test_matrix_and_show(),
            loaded_image=lambda: self.vector_editor.images.matrix_image(),
            image_settings=lambda: self.vector_editor.images.matrix_settings())
        self.tab_grbl_config = build_grbl_config_page(self.grbl, self.job, self.engraver, self.machines)
        # Default resolution of images taken up by the test matrix (same line density).
        self.placement.changed.connect(
            lambda changes: self.tab_matrix.set_lines_mm(changes["lines_mm"]) if "lines_mm" in changes else None)

    def _build_center_tabs(self):
        """Central tabs, in order: Relief engraving, Vectorization, Separation, vector editor, Layers, 2D view (the
        console and the queue come after the machine panel, on which they depend).
        """
        tabs = self.main_tabs_view
        self.tab_relief, self.relief = build_relief_tab(
            self.job, self.placement, self.machine, self.dialogs, self.image_actions, self)
        tabs.addTab(self.tab_relief, tr("relief.tab_title"))
        self.tab_png2svg, self.png2svg = build_png2svg_tab(
            self.layer_manager, self.machine, self.dialogs, self.image_actions, self,
            add_to_vector_editor=lambda objects: self.vector_editor.import_objects(objects))
        tabs.addTab(self.tab_png2svg, tr("png2svg.tab_title"))
        editor = build_vector_editor(
            self.vector_document, self.layer_manager, self.machine, self.dialogs, self,
            image_frame=lambda: self.vector_editor.images.frame(), overscan_margin=self.job.overscan_margin,
            status=self.show_status_message, show_tab=tabs.setCurrentWidget,
            job_offset=lambda: (self.placement.offset_x, self.placement.offset_y),
            set_job_offset=lambda x, y: self.placement.update(offset_x=x, offset_y=y), grbl=self.grbl,
            configure_focal=lambda: self.window_controller.goto_focal_settings(), sheet=self.sheet)
        self.tab_vector_editor, self.vector_canvas = editor.tab, editor.canvas
        self.vector_editor, self.vector_properties = editor.controller, editor.properties
        self.vector_generators, self.vector_layout = editor.generators, editor.layout
        # Camera background of the editor: capture and image projected on the canvas (WindowController, camera created
        # on first use).
        # Hint of the editor tool in the status bar (one line), as long as the editor is shown.
        editor.tab.hint_shown.connect(self.statusBar().set_hint)
        editor.tab.camera_background_toggled.connect(
            lambda enabled: self.window_controller.set_camera_background_enabled(enabled))
        editor.tab.camera_refresh_requested.connect(lambda: self.window_controller.refresh_camera_clicked())
        editor.tab.camera_settings_requested.connect(lambda: self.window_controller.camera_settings_clicked())
        # Separation: its tone becomes an image of the canvas (SeparationImage).
        self.separation_image = SeparationImage(self.vector_editor, overscan_margin=self.job.overscan_margin,
                                                parent=self)
        self.tab_separation, self.separation = build_separation_tab(
            self.separation_image, self.job, self.dialogs, self.image_actions, self,
            current_gcode=lambda: self.tab_console_gcode.gcode())
        tabs.addTab(self.tab_separation, tr("sep.tab_title"))
        tabs.addTab(self.tab_vector_editor, tr("ui.tab_vector_editor"))
        tabs.addTab(self.layers_tab, tr("tab.layers"))
        self.layers_tab.layer_widget.accepts_move = self.vector_editor.order_guard.accepts_layer_move
        # 2D view: generated or imported G-Code (JobDisplay.plot), head position and strokes
        # already engraved during a job; a click on a cell of the test matrix applies it.
        self.launch_box = LaunchBox()
        self.tab_vector_2d = Preview2DTab(self.job_position_box, launch_box=self.launch_box)
        bind(self.tab_vector_2d.optimize_path_check, self.placement, "optimize_path")
        # Machine bed in the 2D preview: a reference as long as no job is generated.
        self.tab_vector_2d.set_bed(self.machine.bed_w, self.machine.bed_h)
        self.machine.changed.connect(lambda changes: self.tab_vector_2d.set_bed(self.machine.bed_w, self.machine.bed_h)
                                     if {"bed_w", "bed_h"} & set(changes) else None)
        self.tab_vector_2d.plot_clicked.connect(self.job.apply_matrix_cell)
        # Material: the profile of "Configurer" (configure), also chosen in "Préparer" (prepare) (same choice, both
        # lists follow the model). "Graver" shows its colours; images never retouched take the preset
        # it offers. The canvas of "Préparer" stays neutral.
        materials, images = self.materials, self.vector_editor.images
        for show in (lambda: self.tab_vector_editor.show_materials(materials.model.names(), materials.model.current),
                     lambda: self.tab_vector_2d.show_material(material_label(materials.model.current or ""),
                                                                   materials.current_look()),
                     lambda: images.follow_material(materials.current_image_preset(), retune=False)):
            show()
            materials.model.changed.connect(show)
        materials.model.current_changed.connect(lambda _name: images.follow_material(materials.current_image_preset()))
        self.tab_vector_editor.material_chosen.connect(materials.choose)
        self.tab_vector_editor.material_chosen.connect(self.machines.schedule_persist)
        self.tab_vector_2d.log.connect(self.log_message)
        tabs.addTab(self.tab_vector_2d, tr("ui.tab_2d_preview"))

    def _build_compagnon_tab(self):
        """"Compagnon" tab: files and engravings of a paired Compagnon (controllers/compagnon_files.py)."""
        tab = CompagnonTab()
        files = self.compagnon_files = CompagnonFilesController(
            self.compagnon, self.dialogs, current_gcode=lambda: self.tab_console_gcode.gcode(),
            confirm_gcode=self.engraver.confirm_safe_gcode, thumbnail=lambda: preview_thumbnail(self.tab_vector_2d),
            parent=self)
        self.job.generated.connect(files.remember_estimate)
        self.connection.remote_upload_info = files.upload_info       # "Envoyer au laser" on a Compagnon
        tab.upload_requested.connect(files.upload)
        tab.compagnon_selected.connect(files.refresh)
        tab.start_requested.connect(files.start)
        tab.delete_requested.connect(files.delete)
        tab.rename_requested.connect(files.rename)
        tab.resume_requested.connect(files.resume)
        tab.thumbnail_needed.connect(files.thumbnail)
        files.compagnons_changed.connect(tab.set_compagnons)
        files.content_ready.connect(tab.set_content)
        files.thumbnail_ready.connect(tab.set_thumbnail)
        files.message.connect(tab.show_message)
        tab.set_compagnons(files.compagnons())
        return tab

    def _build_job_tabs(self):
        """Console / G-Code and Queue (tabs of the bottom panel), which sends its jobs through the engraver
        controller and follows the sending in the machine panel.
        """
        self.tab_console_gcode = ConsoleTab()
        self.tab_job_queue, self.job_queue = build_job_queue_tab(
            self.connection, self.engraver, self.dialogs, self,
            current_gcode=self.tab_console_gcode.gcode, log=self.log_message,
            sent_log=self.machine_panel.sent_gcode_log)
        # Drawing on several plates: all computed, then sent to the queue (bar above the canvas).
        self.plate_queue = connect_plate_queue(
            self.tab_vector_editor, self.vector_editor.plates, self.job, self.job_queue, self.dialogs, self,
            show_queue=lambda: self.tabs.show_bottom_page("queue"))

    # -- Window events

    def showEvent(self, event):
        """Offer to recover the automatic save once the window is shown.

        Args:
            event: Qt show event.
        """
        super().showEvent(event)
        if getattr(self, "_autosave_recovery_pending", False):
            self._autosave_recovery_pending = False
            QTimer.singleShot(0, self.project.offer_autosave_recovery)

    def closeEvent(self, event):
        """Save the settings, ask about an unsaved project, then stop the threads and close.

        Args:
            event: Qt close event, ignored if the user keeps the unsaved project open.
        """
        self.state.save_machine_settings()
        self.tabs.save_splitter_sizes()
        if not self.project.confirm_leave():       # cancelled, or saving cancelled or failed: we stay open
            event.ignore()
            return
        # Intentional close: the automatic save must not be offered for recovery at the next
        # startup.
        self.project.discard_autosave()
        self._flush_background_writes()
        if getattr(self, "power_inhibit", None) is not None:
            self.power_inhibit.shutdown()
        self.job.shutdown()
        self.engraver.laser_off_before_leaving()
        self.connection.shutdown()
        self.follows.shutdown()
        event.accept()

    def _flush_background_writes(self):
        """Wait (a few seconds at most) for the end of the background saves — queue, automatic save — before the
        process stops, otherwise a write in progress would be lost.
        """
        try:
            from laser_common.files import get_background_writer
            get_background_writer().wait_idle(10)
        except Exception:
            log.warning("Fermeture : écritures en arrière-plan non attendues", exc_info=True)

    def dragEnterEvent(self, event: QDragEnterEvent):
        """Accept dragged files.

        Args:
            event: drag event, accepted if it carries URLs.
        """
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: QDropEvent):
        """Open the dropped project, or import the dropped files.

        Args:
            event: drop event: opens a project file, or imports the first drawing or image.
        """
        for url in event.mimeData().urls():
            file_path = url.toLocalFile()
            if file_path.lower().endswith(PROJECT_EXTENSION):     # project: opened as with File › Open
                self.project.open_path(file_path)
                break
            # Drawing or image: on the canvas of "Préparer" (import_objects shows the tab).
            if file_path.lower().endswith(('.svg', '.dxf') + IMAGE_EXTENSIONS):
                self.vector_editor.importer.import_file(file_path)
                break

    def resume_followed_job(self, tab, follow):
        """"Resume from Engrave" of a follow tab stopped before the end: the tab closes as with its cross; over USB,
        it gives the serial link back to the panel with the resume point (EngraverController.take_back);
        Compagnon, the panel connects to the machine and reads there its last interrupted engraving. "Graver"
        opens, where the Launch block leads to Unlock, Homing, then "Reprendre le job" (resume the job, F8).
        Refused, with the reason, if the panel holds another engraver or if the USB port is not reopened: the
        cross would then close the link and the job would be lost.

        Args:
            tab: follow tab of the stopped engraving.
            follow: followed engraving (USB or Compagnon).
        """
        if self.connection.is_connected():
            self.dialogs.warning(tr("follow.resume_title"), tr("follow.resume_panel_busy"))
            return
        if not follow.local:
            # The engraving stays in the Compagnon's history: closing the tab loses nothing.
            if self.tabs.close(tab):
                self.engraver.connect_to(follow.port)
                self.tabs.show(self.tab_vector_2d)
            return
        if not follow.connection.is_connected() or follow.connection.state == ms.RECONNECTING:
            self.dialogs.warning(tr("follow.resume_title"), tr("follow.resume_port_closed"))
            return
        if self.tabs.close(tab):
            self.tabs.show(self.tab_vector_2d)

    def show_engraver_badge_target(self):
        """Click on the state pill: the tab of the followed engraving it shows, otherwise "Graver"."""
        follow = self.engraver_badge.shown_follow()
        view = self.main_tabs_view
        tabs = [view.widget(i) for i in range(view.count())]
        tab = next((t for t in tabs if follow is not None and getattr(t, "machine_label", None) == follow.label),
                   self.tab_vector_2d)
        self.tabs.show(tab)

    def show_problem_target(self, target):
        """Button of a problem of the Launch block: the page where to solve it.

        Args:
            target: "grbl" (settings window), "prepare" or "layers" (tab).
        """
        if target == "grbl":
            self.window_controller.show_settings_window("grbl")
        else:
            self.tabs.show({"prepare": self.tab_vector_editor, "layers": self.layers_tab}[target])

    def generate_current(self):
        """"Générer" (generate): the relief when the "Relief engraving" tab is displayed, otherwise the job."""
        if self.main_tabs_view.currentWidget() is self.tab_relief:
            self.relief.generate()
        else:
            self.job.generate()

    # -- Messages: status bar and log

    def show_status_message(self, text, tooltip=None):
        """Shortcut to StatusBar.show_info, used by the controllers and Stencil Studio.

        Args:
            text: message shown in the status bar.
            tooltip: tooltip of the message, or None.
        """
        self.statusBar().show_info(text, tooltip)

    def log_message(self, text):
        """Message of an action (connection, GRBL, queue, project…): status bar, and debug log for the history.
        Never in the console: it only contains the generated G-Code, read back by export and queue.

        Args:
            text: message, shown in the status bar and written in the debug log.
        """
        log.info("Message : %s", str(text).strip())
        self.statusBar().show_log(text)
