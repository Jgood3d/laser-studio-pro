"""Controller of the window: the actions which touch several parts of the window at once.

    controller = WindowController(window, forms=WindowForms(window), dialogs=dialogs, actions=app_actions, ...)

Theme, language, help, engraving history, Stencil Studio, camera (background of the vector editor), settings
windows, test matrix, job resolution following the focal.

It receives at creation what it uses (models, controllers, pages): the window creates it once all its parts are
built, and connects the menu and toolbar to these parts itself (FullLaserStudio._connect_app_actions). `parent`
(the window) only serves as Qt parent of the windows it has opened. It builds no window: `forms`
(ui/app/window_forms.py) opens them for it.
"""

from types import SimpleNamespace

from PyQt6.QtCore import QObject

from laser_studio.controllers.job_history import clear_history, export_history
from laser_studio.core.constants import HELP_HOME
from laser_studio.core.debug_log import get_logger
from laser_studio.core.preferences import ui_preferences
from laser_studio.i18n import get_current_language, set_language, tr
from laser_studio.ui.app.theme import current_theme_name, normalize_theme_name, page_colors
from stencil_studio.controllers.studio import StencilStudioController

log = get_logger()

# Pages gathered in the "Paramètres" (settings) window (list of categories on the left), in this order.
SETTINGS_CATEGORIES = ("machine_params", "grbl", "macros", "camera", "compagnon", "appearance", "power", "toolbar")


class WindowController(QObject):
    """`forms`: WindowForms; `dialogs`: UserDialogs; `actions`: AppActions (ticked theme, language); `tabs`:
    MainTabs; `machine`: MachineConfig; `job`: JobController; `job_history`: JobHistory; `vector`: vector editor
    (`controller`, `canvas`, `tab`); `pages`: pages and tabs (`machine_params`, `test_matrix`, `matrix_image`,
    `layers`, `preview`); `settings_pages`: {kind: (page, title key)} of the settings windows; `main_tabs`:
    {name: tab} which the Tools menu may ask for; `compagnon`: CompagnonController (cameras of the Compagnons).
    """

    def __init__(self, parent=None, *, forms, dialogs, actions=None, tabs=None, machine=None, job=None,
                 job_history=None, vector=None, pages=None, settings_pages=None, main_tabs=None,
                 placement=None, compagnon=None):
        super().__init__(parent)
        self.window = parent
        self.forms = forms
        self.dialogs = dialogs
        self.actions = actions
        self.tabs = tabs
        self.machine = machine
        self.job = job
        self.job_history = job_history
        self.placement = placement
        self.vector = vector
        self.pages = SimpleNamespace(**(pages or {}))
        self.settings_pages = dict(settings_pages or {})
        self._main_tabs = dict(main_tabs or {})
        self.camera = None
        self._camera_live = None           # live camera view (CameraLiveFeed), created on demand
        self.compagnon = compagnon          # CompagnonController: cameras of the Compagnons in the Camera window
        self.stencil_studio = None

    def stencil(self):
        """Controller of Stencil Studio, created at the first request. Its SVG / DXF exports arrive in the vector
        editor, stored into the layers (VectorImporter.import_stencil_export).

        Returns:
            The Stencil Studio controller.
        """
        if self.stencil_studio is None:
            self.stencil_studio = StencilStudioController(
                self.window, theme=lambda: page_colors(current_theme_name()), language=get_current_language(),
                dialogs=self.dialogs, parent=self)
            self.stencil_studio.export_ready.connect(self.vector.controller.importer.import_stencil_export)
        return self.stencil_studio

    def change_theme(self, theme_name):
        """Switch theme on the fly and remember the code.

        Possible codes: dark, light, dusk, warm.

        Args:
            theme_name: theme code.
        """
        theme_name = normalize_theme_name(theme_name)
        ui_preferences().set("app_theme", theme_name)
        self.forms.apply_theme(theme_name)
        self.actions.set_theme(theme_name)

        # Stencil Studio open: same theme as LSP
        if self.stencil_studio is not None:
            self.stencil_studio.set_theme(page_colors(theme_name))

    def select_language(self, lang_code):
        """Language chosen in the menu: applied at the next startup.

        Args:
            lang_code: language code.
        """
        set_language(lang_code)
        self.actions.set_language(lang_code)
        self.dialogs.info(tr("menu.language.restart_title"), tr("menu.language.restart_body"))

    def show_documentation(self, page=HELP_HOME):
        """Open the online documentation on `page` (link relative to the site), in the browser.

        Args:
            page: link relative to the documentation site.
        """
        self.forms.help(page)

    def show_videos(self):
        """Open the YouTube channel of the project (presentation videos) in the browser."""
        self.forms.videos()

    def show_main_tab(self, name):
        """Show the central tab registered under `name` (sent by the Tools menu); unknown name: nothing.

        Args:
            name: registered name of the tab.
        """
        tab = self._main_tabs.get(name)
        if tab is not None:
            self.tabs.show(tab)

    def run_in_vector_editor(self, command):
        """Show the "Graver une image vectorielle" (engrave a vector image) tab, then launch `command` (SVG / DXF
        import, box, puzzle, Christmas bauble generator).

        Args:
            command: function without argument.
        """
        self.tabs.show(self.vector.tab)
        command()

    def camera_controller(self):
        """The Camera controller (created once), connected to the background of the vector editor.

        Returns:
            The camera controller.
        """
        # Imported here: OpenCV is only loaded on first use.
        from laser_studio.controllers.camera import CameraController

        if self.camera is None:
            self.camera = CameraController(
                self.window,
                bed_size=lambda: (self.machine.bed_w, self.machine.bed_h),
                dialogs=self.dialogs,
                remote_cameras=self.compagnon.remote_cameras if self.compagnon else list,
                remote_capture=self.compagnon.remote_capture if self.compagnon else None,
                editor=self.vector.controller,
            )
            # The camera image (straightened on the bed) is displayed under the grid of the vector editor.
            canvas = self.vector.canvas
            self.camera.overlay_ready.connect(canvas.set_camera_background)
            self.camera.overlay_cleared.connect(canvas.camera.clear)
            self.camera.overlay_opacity_changed.connect(canvas.camera.set_opacity)
        return self.camera

    def show_job_history(self):
        """"Historique des gravures" (engraving history) window (not modal, only one at a time)."""
        history, dialogs = self.job_history, self.dialogs
        self.forms.job_history(history, on_export=lambda: export_history(history, dialogs),
                               on_clear=lambda: clear_history(history, dialogs))

    def open_camera_live(self):
        """Live camera view of the active camera (not modal window)."""
        from laser_studio.controllers.camera_live import CameraLiveFeed     # OpenCV: loaded on demand

        if self._camera_live is None:
            self._camera_live = CameraLiveFeed(self.camera_controller(), self.window)
        self.forms.camera_live(self._camera_live)

    def refresh_camera_background(self):
        """Capture the camera and put the image as background of the vector editor, with the thickness and offset
        correction set (see camera_background_settings): no question. Return True if the image is laid (False if
        the camera is not ready).

        Returns:
            True if the image is laid.
        """
        camera = self.camera_controller()
        profile = camera.profile
        if profile is None or not profile.is_ready:
            camera.refresh_overlay()                   # displays the "calibrate / align first" message
            return False
        with self.forms.busy():
            return self._camera_background_posted(camera, camera.refresh_overlay())

    def _camera_background_posted(self, camera, posted):
        """After a background is laid: settings applied in the View menu, and the message of the laying (thickness,
        corrected offset) in the status bar, to see that the correction is taken into account.

        Args:
            camera: camera controller.
            posted: result of the laying of the background.

        Returns:
            True if the image is laid.
        """
        if posted:
            self.vector.tab.set_camera_correction(camera.overlay_summary())
            self.dialogs.notify(camera.last_overlay_status)
        return bool(posted)

    def camera_background_settings(self):
        """"Réglages du fond caméra" (camera background settings): thickness of the object, correction of the X / Y
        offset and presets per thickness, remembered; then the background is refreshed to see the effect. Return
        True if the image is laid (False if cancelled).

        Returns:
            True if the image is laid.
        """
        camera = self.camera_controller()
        profile = camera.profile
        if profile is None or not profile.is_ready:
            camera.refresh_overlay()
            return False
        answer = self.dialogs.ask_camera_background(
            profile.alignment.tag_height_mm, camera.overlay_thickness_mm, camera.overlay_offset_mm,
            camera.overlay_offset_presets())
        if answer is None:
            return False
        thickness, offset_x, offset_y, presets = answer
        camera.set_overlay_offset_presets(presets)
        with self.forms.busy():
            posted = camera.refresh_overlay(thickness_mm=thickness, offset_mm=(offset_x, offset_y))
        log.info("Fond caméra : réglé à %g mm, X %+g Y %+g (image posée : %s) ; mémorisé : %s mm, %s, %s", thickness,
                 offset_x, offset_y, bool(posted), camera.overlay_thickness_mm, camera.overlay_offset_mm,
                 camera.overlay_offset_presets())
        return self._camera_background_posted(camera, posted)

    def set_camera_background_enabled(self, enabled):
        """"Fond caméra" (camera background) switch of the vector editor: capture and show, or remove the image.

        Args:
            enabled: state of the switch.
        """
        if enabled:
            if not self.refresh_camera_background():
                # No camera ready: the switch goes back to "off".
                self.vector.tab.show_camera_background(False)
        elif self.camera is not None:
            self.camera.clear_overlay()

    def refresh_camera_clicked(self):
        """"Actualiser l'image" (refresh the image) button: capture again, and switch on if the image is laid."""
        if self.refresh_camera_background():
            self.vector.tab.show_camera_background(True)

    def camera_settings_clicked(self):
        """"Réglages du fond caméra…": thickness and offset, then the background is refreshed and shown."""
        if self.camera_background_settings():
            self.vector.tab.show_camera_background(True)

    def show_settings_window(self, kind):
        """Open (or bring to the front) a settings window: "Settings" on the "Engraver settings" page
        (kind="machine_params") or "GRBL Configuration" (kind="grbl"), or the "Test Matrix" (kind="test_matrix"),
        a tool in its own window. Created at the first request, then reused.

        Args:
            kind: key of the page, unknown keys are ignored.
        """
        if kind not in self.settings_pages:
            return                     # page not (yet) built
        if kind in SETTINGS_CATEGORIES:
            pages = [(key, tr(self.settings_pages[key][1]), self.settings_pages[key][0])
                     for key in SETTINGS_CATEGORIES if key in self.settings_pages]
            self.forms.settings_categories(tr("menu.settings"), pages, kind)
            return
        page, title_key = self.settings_pages[kind]
        self.forms.settings_window(kind, tr(title_key), page)

    # -- test matrix

    def generate_test_matrix_and_show(self):
        """Generate the test matrix, then close its window and show the 2D preview, where the G-Code appears. On
        error, the window stays open to correct the settings.
        """
        # Lines/mm always identical to those of the job.
        self.sync_matrix_lines_mm()
        page = self.pages.test_matrix
        if not self.job.generate_test_matrix(page.matrix_params(), page.is_engraving(),
                                             page.image_test_enabled(), self.pages.matrix_image.build_tile,
                                             relief=page.is_relief()):
            return
        page.window().close()
        self.tabs.show(self.pages.preview)
        if self.window is not None:
            self.window.raise_()
            self.window.activateWindow()

    def sync_matrix_lines_mm(self):
        """Default lines/mm of the images carried over into the engraving test matrix: the test is made with the
        same line density as the real engraving.
        """
        self.pages.test_matrix.set_lines_mm(self.placement.lines_mm)

    # -- laser focal

    def machine_focal_changed(self, focal):
        """The focal is a physical characteristic of the laser: any change in the Machine Settings readjusts the
        default resolution of images and the quality of the fill step of the layers.

        Args:
            focal: new focal of the laser.
        """
        self.placement.follow_focal(focal)
        self.pages.layers.refresh_focal_quality()

    def goto_focal_settings(self):
        """Open the Machine Settings on the focal field (button of the resolution of an image)."""
        self.show_settings_window("machine_params")
        self.pages.machine_params.focal_spin.setFocus()
