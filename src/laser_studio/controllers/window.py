"""Contrôleur de la fenêtre : les actions qui touchent plusieurs parties de la fenêtre à la fois.

    controller = WindowController(window, forms=WindowForms(window), dialogs=dialogs, actions=app_actions, ...)

Thème, langue, aide, historique des gravures, Stencil Studio, caméra (fond de l'éditeur vectoriel),
fenêtres de réglages, matrice de test, résolution du job qui suit la focale.

Il reçoit à sa création ce dont il se sert (modèles, contrôleurs, pages) : la fenêtre le crée une fois
construites toutes ses parties, et branche elle-même le menu et la barre d'outils sur ces parties
(FullLaserStudio._connect_app_actions). `parent` (la fenêtre) ne sert que de parent Qt aux fenêtres
qu'il fait ouvrir. Il ne construit aucune fenêtre : `forms` (ui/app/window_forms.py) les ouvre pour lui.
"""

import json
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

# Pages réunies dans la fenêtre « Paramètres » (liste des catégories à gauche), dans cet ordre.
# Préférences de la version Qt de Stencil Studio : réglages de la page (JSON), taille de la fenêtre.
STENCIL_QT_SETTINGS = "stencil_qt/settings"
STENCIL_QT_GEOMETRY = "stencil_qt/geometry"
SETTINGS_CATEGORIES = ("machine_params", "grbl", "macros", "camera", "compagnon", "appearance", "power", "toolbar")


class WindowController(QObject):
    """`forms` : WindowForms ; `dialogs` : UserDialogs ; `actions` : AppActions (thème, langue cochés) ;
    `tabs` : MainTabs ; `machine` : MachineConfig ; `job` : JobController ;
    `job_history` : JobHistory ; `vector` : éditeur vectoriel (`controller`, `canvas`, `tab`) ;
    `pages` : pages et onglets (`machine_params`, `test_matrix`, `matrix_image`, `layers`,
    `preview`) ; `settings_pages` : {kind: (page, clé du titre)} des fenêtres de réglages ;
    `main_tabs` : {nom: onglet} que le menu Outils peut demander ; `compagnon` : CompagnonController (caméras des
    Compagnons)."""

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
        self._camera_live = None           # vue caméra en direct (CameraLiveFeed), créée à la demande
        self.compagnon = compagnon          # CompagnonController : caméras des Compagnons dans la fenêtre Caméra
        self.stencil_studio = None

    def stencil(self):
        """Contrôleur de Stencil Studio, créé à la première demande. Ses exports SVG / DXF arrivent
        dans l'éditeur vectoriel, rangés dans les calques (VectorImporter.import_stencil_export)."""
        if self.stencil_studio is None:
            self.stencil_studio = StencilStudioController(
                self.window, theme=lambda: page_colors(current_theme_name()), language=get_current_language(),
                dialogs=self.dialogs, parent=self)
            self.stencil_studio.export_ready.connect(self.vector.controller.importer.import_stencil_export)
        return self.stencil_studio

    def open_stencil_qt(self):
        """« Outils > Stencil Studio (nouvelle version) » : la page Qt du Studio ; ses contours arrivent dans l'éditeur
        vectoriel comme un export de la page web. Réglages et taille de la fenêtre gardés d'une ouverture à l'autre."""
        prefs = ui_preferences()
        try:
            saved = json.loads(prefs.get(STENCIL_QT_SETTINGS) or "null")
        except (TypeError, ValueError):            # réglages illisibles : la page repart de ses valeurs de départ
            saved = None
        path, settings, geometry = self.forms.stencil_qt(saved, prefs.get(STENCIL_QT_GEOMETRY))
        prefs.set(STENCIL_QT_SETTINGS, json.dumps(settings))
        prefs.set(STENCIL_QT_GEOMETRY, geometry)
        if path:
            self.vector.controller.importer.import_stencil_export(path)

    def change_theme(self, theme_name):
        """Bascule de thème à la volée et mémorise le code.

        Codes possibles : dark, light, dusk, warm.
        """
        theme_name = normalize_theme_name(theme_name)
        ui_preferences().set("app_theme", theme_name)
        self.forms.apply_theme(theme_name)
        self.actions.set_theme(theme_name)

        # Stencil Studio ouvert : même thème que LSP
        if self.stencil_studio is not None:
            self.stencil_studio.set_theme(page_colors(theme_name))

    def select_language(self, lang_code):
        """Langue choisie dans le menu : appliquée au prochain démarrage."""
        set_language(lang_code)
        self.actions.set_language(lang_code)
        self.dialogs.info(tr("menu.language.restart_title"), tr("menu.language.restart_body"))

    def show_documentation(self, page=HELP_HOME):
        """Ouvre la documentation en ligne sur `page` (lien relatif au site), dans le navigateur."""
        self.forms.help(page)

    def show_main_tab(self, name):
        """Affiche l'onglet central inscrit sous `name` (envoyé par le menu Outils) ; nom inconnu : rien."""
        tab = self._main_tabs.get(name)
        if tab is not None:
            self.tabs.show(tab)

    def run_in_vector_editor(self, command):
        """Affiche l'onglet « Graver une image vectorielle », puis lance
        `command` (import SVG / DXF, générateur de boîte, puzzle, boule de Noël)."""
        self.tabs.show(self.vector.tab)
        command()

    def camera_controller(self):
        """Le contrôleur Caméra (créé une fois), branché sur le fond de l'éditeur vectoriel."""
        # Importé ici : OpenCV n'est chargé qu'à la première utilisation.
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
            # L'image de la caméra (redressée sur le plateau) s'affiche sous la grille de l'éditeur vectoriel.
            canvas = self.vector.canvas
            self.camera.overlay_ready.connect(canvas.set_camera_background)
            self.camera.overlay_cleared.connect(canvas.camera.clear)
            self.camera.overlay_opacity_changed.connect(canvas.camera.set_opacity)
        return self.camera

    def show_job_history(self):
        """Fenêtre « Historique des gravures » (non modale, une seule à la fois)."""
        history, dialogs = self.job_history, self.dialogs
        self.forms.job_history(history, on_export=lambda: export_history(history, dialogs),
                               on_clear=lambda: clear_history(history, dialogs))

    def open_camera_live(self):
        """Vue caméra en direct de la caméra active (fenêtre non modale)."""
        from laser_studio.controllers.camera_live import CameraLiveFeed     # OpenCV : chargé à la demande

        if self._camera_live is None:
            self._camera_live = CameraLiveFeed(self.camera_controller(), self.window)
        self.forms.camera_live(self._camera_live)

    def refresh_camera_background(self):
        """Capture la caméra et met l'image en fond de l'éditeur vectoriel, avec l'épaisseur et la correction de
        décalage réglées (voir camera_background_settings) : aucune question. Renvoie True si l'image est posée
        (False si la caméra n'est pas prête)."""
        camera = self.camera_controller()
        profile = camera.profile
        if profile is None or not profile.is_ready:
            camera.refresh_overlay()                   # affiche le message « calibrez / alignez d'abord »
            return False
        with self.forms.busy():
            return self._camera_background_posted(camera, camera.refresh_overlay())

    def _camera_background_posted(self, camera, posted):
        """Après un fond posé : réglages appliqués dans le menu Affichage, et le message de la pose (épaisseur,
        décalage corrigé) dans la barre d'état, pour voir que la correction est bien prise en compte."""
        if posted:
            self.vector.tab.set_camera_correction(camera.overlay_summary())
            self.dialogs.notify(camera.last_overlay_status)
        return bool(posted)

    def camera_background_settings(self):
        """« Réglages du fond caméra » : épaisseur de l'objet, correction du décalage X / Y et préréglages par
        épaisseur, mémorisés ; puis le fond est actualisé pour voir l'effet. Renvoie True si l'image est posée
        (False si annulé)."""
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
        """Interrupteur « Fond caméra » de l'éditeur vectoriel : capture et affiche, ou retire l'image."""
        if enabled:
            if not self.refresh_camera_background():
                # Pas de caméra prête : l'interrupteur revient sur « éteint ».
                self.vector.tab.show_camera_background(False)
        elif self.camera is not None:
            self.camera.clear_overlay()

    def refresh_camera_clicked(self):
        """Bouton « Actualiser l'image » : recapture, et allume l'interrupteur si l'image est posée."""
        if self.refresh_camera_background():
            self.vector.tab.show_camera_background(True)

    def camera_settings_clicked(self):
        """« Réglages du fond caméra… » : épaisseur et décalage, puis le fond est actualisé et affiché."""
        if self.camera_background_settings():
            self.vector.tab.show_camera_background(True)

    def show_settings_window(self, kind):
        """Ouvre (ou ramène au premier plan) une fenêtre de réglages : « Paramètres » sur la page « Paramètres
        du graveur » (kind="machine_params") ou « Configuration GRBL » (kind="grbl"), ou la « Matrice de test »
        (kind="test_matrix"), un outil dans sa propre fenêtre. Créée à la première demande, puis réutilisée."""
        if kind not in self.settings_pages:
            return                     # page pas (encore) construite
        if kind in SETTINGS_CATEGORIES:
            pages = [(key, tr(self.settings_pages[key][1]), self.settings_pages[key][0])
                     for key in SETTINGS_CATEGORIES if key in self.settings_pages]
            self.forms.settings_categories(tr("menu.settings"), pages, kind)
            return
        page, title_key = self.settings_pages[kind]
        self.forms.settings_window(kind, tr(title_key), page)

    # -- matrice de test

    def generate_test_matrix_and_show(self):
        """Génère la matrice de test, puis ferme sa fenêtre et affiche
        l'aperçu 2D, où le G-Code apparaît. En cas d'erreur, la fenêtre
        reste ouverte pour corriger les réglages."""
        # Lignes/mm toujours identiques à celles du job.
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
        """Lignes/mm par défaut des images reportées dans la matrice de test
        gravure : le test est fait avec la même densité de lignes que la
        gravure réelle."""
        self.pages.test_matrix.set_lines_mm(self.placement.lines_mm)

    # -- focale du laser

    def machine_focal_changed(self, focal):
        """La focale est une caractéristique physique du laser : tout changement dans les Paramètres Machine
        recale la résolution par défaut des images et la qualité du pas de remplissage des calques."""
        self.placement.follow_focal(focal)
        self.pages.layers.refresh_focal_quality()

    def goto_focal_settings(self):
        """Ouvre les Paramètres Machine sur le champ de focale (bouton de la
        résolution d'une image)."""
        self.show_settings_window("machine_params")
        self.pages.machine_params.focal_spin.setFocus()
