"""La vraie fenêtre (ui/app/main_window.py), hors écran : onglets, plein écran, panneau du bas,
outils de dessin, barre d'outils de l'image, génération et affichage du G-Code, résolution et
focale, thème et langue, fermeture, projet, export de Stencil Studio.

Les préférences sont en mémoire pendant toute la classe : rien n'est écrit chez l'utilisateur."""
import os
import sys
import tempfile
import time
import unittest
from unittest import mock

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from PIL import Image
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QDesktopServices, QKeySequence
    from PyQt6.QtWidgets import QApplication, QMessageBox, QToolBar
    from laser_studio.core import preferences
    from laser_studio.core.constants import HELP_HOME
    from laser_studio.ui.help import doc_url
    from laser_studio.i18n import language, tr
    from laser_studio.ui.app import main_window
    from job_fakes import destroy_window
except ImportError:  # PyQt6, Pillow manquants
    main_window = None

YES = "Yes"


@unittest.skipIf(main_window is None, "PyQt6 / Pillow non importables ici")
class MainWindowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls._memory = preferences.in_memory()
        cls.stores = cls._memory.__enter__()
        cls._language = language._current_lang
        language._current_lang = "fr"  # les tests lisent les textes français, quelle que soit la langue du poste
        # Sauvegarde automatique dans un dossier vide : celle d'un Laser Studio ouvert sur ce poste ferait
        # apparaître la question de récupération, qui attendrait une réponse sans fin.
        cls._autosave_dir = tempfile.mkdtemp()
        cls._autosave = mock.patch("laser_studio.controllers.project.get_autosave_dir", return_value=cls._autosave_dir)
        cls._autosave.start()
        cls.win = main_window.FullLaserStudio()
        cls.win.show()
        cls.app.processEvents()
        cls.folder = tempfile.mkdtemp()
        cls.image_path = os.path.join(cls.folder, "image.png")
        Image.new("L", (200, 100), 90).save(cls.image_path)

    @classmethod
    def tearDownClass(cls):
        cls._autosave.stop()
        destroy_window(cls)                # pas de close() : il demanderait d'enregistrer le projet
        language._current_lang = cls._language
        cls._memory.__exit__(None, None, None)

    def test_camera_tags_reach_the_real_vector_editor(self):
        """Assistant d'alignement de la caméra : « Ajouter les tags à l'éditeur » passe par le vrai contrôleur de
        l'éditeur vectoriel (un faux éditeur, dans test_camera_editor_targets, avait laissé passer un mauvais
        branchement : le clic plantait sans rien ajouter)."""
        from laser_studio.camera.workspace_alignment import generate_apriltag_targets
        win = self.win
        camera = win.window_controller.camera_controller()
        document = win.vector_editor.document
        before = len(document.objects)
        with mock.patch.object(camera, "_dialogs") as dialogs:
            self.assertTrue(camera.add_targets_to_editor(generate_apriltag_targets(300, 200)))
            dialogs.warning.assert_not_called()
        added = list(document.objects)[before:]
        self.addCleanup(document.remove_all, added)
        self.assertEqual(len(added), 4)

    def test_screenshot_tool_uses_existing_attributes(self):
        """tools/screenshots.py appelle la fenêtre (window.image.load_path, window.job.generate…) : chaque
        chemin qu'il emploie existe encore, sinon l'outil casse sans que personne ne le voie."""
        import re
        tool = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools", "screenshots.py")
        with open(tool, encoding="utf-8") as f:
            paths = set(re.findall(r"\bwindow((?:\.[A-Za-z_]\w*)+)", f.read()))
        self.assertTrue(paths)
        for path in paths:
            target = self.win
            for name in path.strip(".").split("."):
                self.assertTrue(hasattr(target, name), f"window{path}")
                target = getattr(target, name)

    def test_header_fits_1366_px_with_1_2_and_3_engravings(self):
        """Onglets de gravure aux longs noms de port : l'en-tête tient à 1366 px avec 1, 2 et 3 gravures, et
        l'arrêt d'urgence reste entier, à sa taille."""
        from PyQt6.QtWidgets import QWidget
        win, header = self.win, self.win.header
        emergency = win.app_actions.emergency_stop
        was_enabled = emergency.isEnabled()
        emergency.setEnabled(True)
        from laser_studio.models import engraver_badge as eb, launch_step as ls
        header.set_engraver_badge((eb.ENGRAVING, 100, ""))                    # pendant une gravure : tout montré
        header.set_pause_action(ls.RESUME)
        added = []
        try:
            for count in (1, 2, 3):
                tab = QWidget()
                added.append(tab)
                win.tabs.add_removable(tab, f"SIMULATION - Graveur simulé (LASER_STUDIO_SIMULATION) {count} — 42 %",
                                       on_close=lambda: True)
                win.resize(1366, 768)
                self.pump(0.2)
                with self.subTest(engravings=count):
                    self.assertLessEqual(header.minimumSizeHint().width(), 1366)
                    self.assertLessEqual(win.width(), 1366)
                    button = header.emergency_button
                    self.assertTrue(button.isVisible())
                    self.assertGreaterEqual(button.width(), button.sizeHint().width())     # entier
                    self.assertLessEqual(button.geometry().right(), header.width())
                    self.assertEqual(header.engravings_button is None, count == 1)
        finally:
            for tab in added:
                win.tabs.close(tab)
            emergency.setEnabled(was_enabled)
            header.set_engraver_badge(None)
            header.set_pause_action(None)
        self.assertIsNone(header.engravings_button)

    def test_one_material_chosen_in_prepare_or_configure(self):
        """Le matériau de Préparer est le profil matériau de Configurer : changer l'un change l'autre et applique
        ses réglages ; « Graver » montre ses couleurs (une indication seulement) ; le canevas reste neutre."""
        from laser_studio.gcode.preview import PREVIEW_MATERIALS
        win = self.win
        prepare, configure = win.tab_vector_editor.material_combo, win.layers_tab.material_combo
        before = win.materials.model.current
        brush = win.vector_canvas.grid.rect_item.brush()
        try:
            self.assertEqual([prepare.itemData(i) for i in range(prepare.count())], win.materials.model.names())
            index = prepare.findData("Ardoise / Carrelage")
            prepare.setCurrentIndex(index)
            prepare.activated.emit(index)
            self.assertEqual((win.materials.model.current, configure.currentText()),
                             ("Ardoise / Carrelage", "Ardoise / Carrelage"))
            preview = win.tab_vector_2d
            self.assertEqual(preview.material_value.text(), "Ardoise / Carrelage")
            self.assertEqual(preview.material_preset()["burn_rgb"], PREVIEW_MATERIALS["slate"]["burn_rgb"])
            self.assertEqual(win.vector_editor.images.material, "slate")
            self.assertFalse(hasattr(preview, "material_combo"))                # plus de liste dans « Graver »
            self.assertEqual(win.vector_canvas.grid.rect_item.brush(), brush)    # canevas neutre
            configure.setCurrentText("Cuir 2mm")                                # et dans l'autre sens
            configure.activated.emit(configure.currentIndex())
            self.assertEqual(prepare.currentText(), "Cuir 2mm")
            self.assertEqual(preview.material_value.text(), "Cuir 2mm")
        finally:
            win.materials.choose(before)

    def test_project_keeps_its_material(self):
        """Le matériau choisi est enregistré dans le projet et reprend la main à l'ouverture ; un ancien projet,
        sans matériau, garde le choix en cours."""
        w = self.win
        before = w.materials.model.current
        try:
            w.materials.choose("MDF 4mm")
            data, _image = w.state.capture_project(deferred=True)
            self.assertEqual(data["material"], "MDF 4mm")
            w.materials.choose("Cuir 2mm")
            w.state.restore_project(data, None)
            self.assertEqual(w.materials.model.current, "MDF 4mm")
            self.assertEqual((w.layers_tab.material_combo.currentText(),
                              w.tab_vector_editor.material_combo.currentText()), ("MDF 4mm", "MDF 4mm"))
            self.assertEqual(w.vector_editor.images.material, "wood")
            del data["material"]                                                   # ancien projet
            w.materials.choose("Cuir 2mm")
            w.state.restore_project(data, None)
            self.assertEqual(w.materials.model.current, "Cuir 2mm")
        finally:
            w.materials.choose(before)
            w.vector_document.load(None)

    def pump(self, seconds=0.05):
        end = time.time() + seconds
        while time.time() < end:
            self.app.processEvents()
            time.sleep(0.01)

    @property
    def tabs(self):
        return self.win.main_tabs_view

    def visible(self, tab):
        return self.tabs.isTabVisible(self.tabs.indexOf(tab))

    def close_button(self, tab):
        return self.tabs.tabBar().tabButton(self.tabs.indexOf(tab), self.tabs.tabBar().ButtonPosition.RightSide)

    @staticmethod
    def answer(name):
        return getattr(QMessageBox.StandardButton, name)

    def load_image(self):
        """Une image sur le canevas vide de « Préparer »."""
        self.win.vector_document.load(None)
        self.win.vector_editor.importer.import_file(self.image_path)
        self.pump(0.2)

    def test_window_title_is_translated(self):
        self.assertEqual(self.win.windowTitle(), tr("ui.window_title"))

    # -- onglets

    def test_console_and_queue_live_in_the_bottom_panel(self):
        w, actions, panel = self.win, self.win.app_actions, self.win.bottom_panel
        self.assertEqual(self.tabs.indexOf(w.tab_job_queue), -1)              # plus des onglets de travail
        self.assertEqual(self.tabs.indexOf(w.tab_console_gcode), -1)
        actions.job_queue.trigger()                                           # bouton de la barre d'outils
        self.assertEqual((panel.current_key(), panel.is_collapsed()), ("queue", False))
        self.assertIs(self.tabs.currentWidget(), w.tab_vector_2d)             # le panneau vit sous « Graver »
        self.assertTrue(actions.bottom_panel.isChecked())
        actions.bottom_panel.trigger()                                        # Ctrl+J : replié
        self.assertTrue(panel.is_collapsed())
        self.assertNotIn("bottom_panel_collapsed", self.stores[preferences.UI_CONFIG].values)   # plus mémorisé
        self.assertEqual(actions.bottom_panel.shortcut().toString(), "Ctrl+J")
        w.statusBar().machine_clicked.emit()                                  # clic sur la pastille du graveur
        self.assertEqual((panel.current_key(), panel.is_collapsed()), ("machine", False))

    def test_bottom_panel_only_under_the_engrave_step(self):
        w, panel = self.win, self.win.bottom_panel
        self.tabs.setCurrentWidget(w.tab_vector_editor)                       # Préparer
        self.assertFalse(panel.isVisibleTo(w))
        w.tabs._bottom_unfolded = False                                       # comme au démarrage
        panel.set_collapsed(True)
        self.tabs.setCurrentWidget(w.tab_vector_2d)                           # Graver : déplié par défaut
        self.assertTrue(panel.isVisibleTo(w))
        self.assertFalse(panel.is_collapsed())
        panel.set_collapsed(True)                                             # replié à la main : il le reste
        self.tabs.setCurrentWidget(w.tab_vector_editor)
        self.tabs.setCurrentWidget(w.tab_vector_2d)
        self.assertTrue(panel.is_collapsed())
        self.tabs.setCurrentWidget(w.tab_vector_editor)
        w.app_actions.bottom_panel.trigger()                                  # Ctrl+J ailleurs : va sous « Graver »
        self.assertIs(self.tabs.currentWidget(), w.tab_vector_2d)
        self.assertFalse(panel.is_collapsed())
        self.assertTrue(w.app_actions.bottom_panel.isChecked())

    def test_header_and_toolbar_share_one_row(self):
        """La barre d'outils, réduite, suit l'en-tête sur la même rangée : le dessin gagne une rangée."""
        w = self.win
        bar = w.findChild(QToolBar, "header_bar")
        self.assertIs(bar.widgetForAction(bar.actions()[0]), w.header)
        self.assertEqual(bar.geometry().top(), w.main_toolbar.geometry().top())
        self.assertLess(bar.geometry().right(), w.main_toolbar.geometry().left())

    def test_tools_menu_opens_a_hidden_tab(self):
        for name in ("tab_separation", "tab_relief"):
            tab = getattr(self.win, name)
            self.win.app_actions.main_tab_requested.emit(name)
            self.assertTrue(self.visible(tab))
            self.assertIs(self.tabs.currentWidget(), tab)

    def test_header_shows_the_project_and_the_steps(self):
        w = self.win
        self.assertEqual(w.header.name_edit.placeholderText(), tr("header.untitled"))
        w.header.name_edit.setText("Atelier")
        w.header.name_edit.editingFinished.emit()
        self.assertEqual(w.project.name, "Atelier")
        w.machine.update(bed_w=410.0)
        self.assertIn("410", w.header.subtitle.text())
        titles = [b.text() for b in w.header.buttons.values()]
        self.assertEqual(titles[:3], ["Préparer", "Configurer", "Graver"])
        w.project.set_name("")

    def test_enter_in_the_project_name_opens_the_save_dialog_with_it(self):
        from PyQt6.QtWidgets import QFileDialog
        w = self.win
        w.header.name_edit.setText("Boule")
        with mock.patch.object(QFileDialog, "getSaveFileName", return_value=("", "")) as dialog:
            w.header.name_edit.returnPressed.emit()
            w.header.name_edit.editingFinished.emit()          # Qt l'émet juste après : pas de seconde boîte
        dialog.assert_called_once()
        self.assertEqual(dialog.call_args.args[2], "Boule.lsp")
        w.project.set_name("")

    def test_image_tab_is_gone_and_the_steps_are_in_order(self):
        titles = [self.tabs.tabText(i) for i in range(self.tabs.count()) if self.tabs.isTabVisible(i)]
        self.assertEqual([t for t in titles if t in ("Préparer", "Configurer", "Graver")],
                         ["Préparer", "Configurer", "Graver"])                 # dans l'ordre du travail, sans numéro

    def test_bottom_panel_opens_on_the_engraver_when_an_alarm_comes(self):
        panel = self.win.bottom_panel
        panel.set_collapsed(True)
        self.win.job_display.show_machine_state("Idle", 0.0, 0.0, 0.0)
        self.assertTrue(panel.is_collapsed())
        self.win.job_display.show_machine_state("Alarm", 0.0, 0.0, 0.0)
        self.assertEqual((panel.current_key(), panel.is_collapsed()), ("machine", False))
        self.assertIs(self.tabs.currentWidget(), self.win.tab_vector_2d)     # amené sous « Graver »
        panel.set_collapsed(True)
        self.win.job_display.show_machine_state("Alarm", 0.0, 0.0, 0.0)       # toujours en alarme : rien
        self.assertTrue(panel.is_collapsed())
        self.win.job_display.show_machine_state(None, None, None, None)

    def test_fullscreen_of_a_tab_and_of_the_vector_editor(self):
        w = self.win
        self.tabs.setCurrentWidget(w.tab_vector_2d)
        w.app_actions.fullscreen.trigger()
        self.pump(0.1)
        self.assertEqual(self.tabs.indexOf(w.tab_vector_2d), -1)
        w.tab_vector_2d.window().close()
        self.pump(0.2)
        self.assertNotEqual(self.tabs.indexOf(w.tab_vector_2d), -1)
        self.tabs.setCurrentWidget(w.tab_vector_editor)
        w.app_actions.fullscreen.trigger()
        self.pump(0.1)
        self.assertEqual(self.tabs.indexOf(w.tab_vector_editor), -1)
        w.tab_vector_editor.window().close()
        self.pump(0.2)
        self.assertIs(self.tabs.currentWidget(), w.tab_vector_editor)

    # -- éditeur vectoriel

    def test_draw_tools_snap_and_work_area(self):
        w, tab = self.win, self.win.tab_vector_editor
        tab.draw_buttons["rect"].trigger()
        self.assertEqual(w.vector_canvas.draw_tool, "rect")
        self.assertEqual([k for k, b in tab.draw_buttons.items() if b.isChecked()], ["rect"])
        tab.draw_buttons[None].trigger()
        tab.snap_check.setChecked(True)
        tab.snap_step_spin.setValue(2.5)
        self.assertEqual((w.vector_canvas.snap_enabled, w.vector_canvas.snap_step_mm), (True, 2.5))
        tab.snap_check.setChecked(False)
        bed = w.machine.bed_w
        w.machine.update(bed_w=321.0)
        self.assertEqual(w.vector_canvas.work_w_mm, 321.0)               # suit le modèle de la machine
        w.machine.update(bed_w=bed)

    # -- barre d'outils de l'image

    def test_image_toolbar_on_the_separation_tab(self):
        w, actions = self.win, self.win.app_actions
        w.tabs.show(w.tab_separation)
        self.pump()
        self.assertTrue(w.separation_floating_toolbar.isHidden())      # sans image : rien à pivoter
        w.separation.load_path(self.image_path)                         # lue dans un fil, puis la tonalité
        end = time.monotonic() + 30
        while (w.separation.busy() or w.separation_image.current() is None) and time.monotonic() < end:
            self.pump()
        self.assertTrue(actions.image_rotate_left.isEnabled())
        self.assertFalse(w.separation_floating_toolbar.isHidden())
        with mock.patch.object(QMessageBox, "question", return_value=self.answer("No")):
            actions.image_delete.trigger()
        self.assertTrue(w.separation.has_image())
        with mock.patch.object(QMessageBox, "question", return_value=self.answer(YES)):
            actions.image_delete.trigger()
        self.assertFalse(w.separation.has_image())
        sent = w.separation_image.current()                             # la tonalité est sur le canevas
        self.assertIsNotNone(sent)
        self.assertEqual((sent.settings["invert"], sent.mirror_h), (True, True))
        w.vector_document.load(None)                                    # canevas vide pour les tests suivants

    # -- G-Code

    def test_generated_and_imported_gcode_are_shown(self):
        w = self.win
        self.load_image()
        w.job_display.last_gcode_text = None
        with mock.patch.object(QMessageBox, "question", return_value=self.answer(YES)), \
                mock.patch.object(QMessageBox, "warning", return_value=self.answer(YES)), \
                mock.patch.object(QMessageBox, "information"):
            w.job.generate()
        end = time.time() + 20
        while w.job_display.last_gcode_text is None and time.time() < end:
            self.pump(0.1)
        self.assertIn("image liée à sa pièce", w.tab_console_gcode.gcode())      # l'image du canevas est gravée
        self.assertIs(self.tabs.currentWidget(), w.tab_vector_2d)
        self.assertTrue(all(a.isEnabled() for a in w.app_actions.gcode_export_actions.values()))
        w.job_display.status_updated("Run", 5.0, 6.0, 0.0)
        self.assertEqual(list(w.tab_vector_2d.position_marker.getData()[0]), [5.0])
        w.job.imported.emit("G21\nG1 X1 Y1 S10\n", "/tmp/x.gcode")
        self.assertTrue(w.tab_console_gcode.gcode().startswith("G21"))

    # -- résolution, focale, comparaison

    def test_focal_drives_the_resolution_and_the_matrix(self):
        w = self.win
        focal = w.machine.focal
        w.tab_machine_params.focal_spin.setValue(0.2)                   # la résolution suit la focale
        self.pump()
        self.assertAlmostEqual(w.placement.lines_mm, 5.0, places=2)
        self.assertAlmostEqual(w.tab_matrix.lines_mm_spin.value(), 5.0, places=2)
        w.tab_machine_params.focal_spin.setValue(focal)

    # -- thème, langue, aide

    def test_theme_language_and_help(self):
        w = self.win
        w.app_actions.theme_selected.emit("new_dawn")
        self.assertEqual(self.stores[preferences.UI_CONFIG].values["app_theme"], "new_dawn")
        w.app_actions.theme_selected.emit("new_dusk")
        with mock.patch.object(QMessageBox, "information") as info:
            w.app_actions.language_selected.emit("en")
        self.assertEqual(info.call_count, 1)                            # appliquée au prochain démarrage
        self.assertEqual(self.stores[preferences.UI_CONFIG].values["language"], "en")
        language.set_language("fr")
        # F1 / Aide › Documentation : l'accueil de l'aide sur le site, dans le navigateur (remplacé ici).
        self.assertEqual(w.app_actions.documentation.shortcut(), QKeySequence(QKeySequence.StandardKey.HelpContents))
        with mock.patch.object(QDesktopServices, "openUrl", return_value=True) as open_url:
            w.app_actions.documentation.trigger()
        self.assertEqual(open_url.call_args.args[0], QUrl(doc_url(HELP_HOME)))
        # Sur l'onglet Séparation : sa page d'aide.
        w.tabs.show(w.tab_separation)
        with mock.patch.object(QDesktopServices, "openUrl", return_value=True) as open_url:
            w.app_actions.documentation.trigger()
        self.assertEqual(open_url.call_args.args[0], QUrl(doc_url("aide/outil-separation/")))
        w.tabs.show(w.tab_vector_editor)

    # -- fermeture, projet

    def test_cancelled_close_keeps_the_window_and_saves_the_settings(self):
        w = self.win
        w.vector_document.add_guide("h", 12)                        # projet modifié : la question est posée
        self.addCleanup(w.vector_document.set_guides, [])
        with mock.patch.object(QMessageBox, "question", return_value=self.answer("Cancel")):
            w.close()
        self.assertTrue(w.isVisible())
        self.assertIn("preview_2d_side_sizes", self.stores[preferences.UI_CONFIG].values)
        self.assertEqual(self.stores[preferences.MACHINE_CONFIG].values["machine_bed_w_mm"], w.machine.bed_w)

    def test_stale_gcode_notice_in_the_status_bar(self):
        w = self.win
        label = w.statusBar().stale_label
        # Fenêtre partagée par la classe : un test précédent peut avoir laissé le G-code périmé.
        w.job.gcode_stale_changed.emit(False)
        self.assertFalse(label.isVisibleTo(w))
        w.job.gcode_stale_changed.emit(True)                        # un réglage a changé après la génération
        self.assertTrue(label.isVisibleTo(w))
        w.job.gcode_stale_changed.emit(False)
        self.assertFalse(label.isVisibleTo(w))

    def test_job_menu_shortcuts(self):
        # Ctrl+G reste à « Grouper » de l'éditeur vectoriel : touches de fonction pour le job.
        w = self.win
        shortcuts = {a.objectName(): a.shortcut().toString() for a in w.app_actions.job_actions}
        self.assertEqual(shortcuts, {"job_generate": "F5", "job_frame": "F6", "job_frame_contour": "Shift+F6",
                                     "job_send": "Ctrl+Return",
                                     "job_pause": "F7", "job_resume": "F8"})
        self.assertEqual(w.app_menu_bar.job_menu.actions()[0], w.app_actions.job_actions[0])

    def test_project_round_trip(self):
        w = self.win
        # Ancien projet : une image dans l'onglet « Graver une image » (retiré), taille dans le placement.
        w.placement.update(width_mm=42.0, height_mm=21.0)
        w.machine.update(bed_w=410.0)
        w.grbl.update(safe_cut_order=False, piece_by_piece=True)
        w.job.set_cut_settings(260, 80, 4)
        w.job_position_box.offset_x_spin.setValue(12.0)
        w.job_position_box.origin_combo.setCurrentIndex(1)
        w.tab_vector_2d.optimize_path_check.setChecked(False)
        data, image = w.state.capture_project()
        self.assertIsNone(image)                                        # les images sont sur le canevas
        self.assertEqual((data["w_mm"], data["offset_x"], data["origin_pos"]), (42.0, 12.0, "center"))
        image = Image.open(self.image_path)
        w.placement.update(width_mm=77.0, offset_x=0.0, origin="bottom_left")
        w.machine.update(bed_w=300.0)
        w.grbl.update(safe_cut_order=True, piece_by_piece=False)
        w.job.set_cut_settings(300, 90, 2)
        w.state.restore_project(data, image)
        self.pump(0.3)
        self.assertAlmostEqual(w.placement.width_mm, 42.0)
        self.assertEqual((w.job_position_box.offset_x_spin.value(), w.placement.origin), (12.0, "center"))
        self.assertFalse(w.job.build_params().safe_cut_order)
        self.assertTrue(w.job.build_params().piece_by_piece)               # réimporté avec le projet
        self.assertFalse(w.placement.optimize_path)          # case liée au placement, lue par la génération
        self.assertEqual((w.machine.bed_w, w.grbl.safe_cut_order), (410.0, False))     # chaque modèle sa partie
        self.assertEqual((w.job.cut_speed, w.job.cut_power, w.job.cut_passes), (260, 80, 4))
        images = [obj for obj in w.vector_document.objects if obj.kind == "raster"]
        self.assertEqual(len(images), 1)                                # ancien projet : l'image sur le canevas
        self.assertAlmostEqual(images[0].width_mm, 42.0)
        self.assertEqual(w.state._material_autosave_pause, 0)
        w.vector_document.load(None)

    # -- Stencil Studio

    def test_stencil_studio_export_lands_in_the_vector_editor(self):
        """L'export téléchargé par la page du Studio est rangé dans les calques, sans moteur web."""
        w = self.win
        studio = w.window_controller.stencil()
        dialog = studio.dialog or studio._new_dialog()
        svg = os.path.join(tempfile.mkdtemp(prefix="stencil_studio_"), "export.svg")
        with open(svg, "w", encoding="utf-8") as f:
            f.write('<svg xmlns="http://www.w3.org/2000/svg" width="20mm" height="20mm" viewBox="0 0 20 20">'
                    '<g id="CUT"><path d="M1 1 L10 1 L10 10 Z"/></g></svg>')
        count = len(w.vector_document.objects)
        dialog.downloaded(svg)
        self.pump()
        self.assertGreater(len(w.vector_document.objects), count)
        self.assertFalse(os.path.exists(svg))                           # fichier temporaire supprimé
        self.assertIn("export.svg", w.statusBar().message_label.text())

    def test_stencil_studio_is_a_tool_of_the_generators_window(self):
        """Stencil Studio (version Qt) : un outil de la fenêtre des générateurs comme les autres ; « Importer » pose
        ses contours dans les calques en une étape d'annulation, supprime le SVG temporaire et garde ses réglages
        sous la clé des outils ; la page web n'est pas ouverte."""
        from PyQt6.QtCore import QTimer
        from laser_studio.ui.dialogs.generators import GeneratorsDialog
        from stencil_studio.ui.qt import StencilPage
        w = self.win
        w.vector_document.load(None)                       # canevas vide : pas de question « ajouter / remplacer »
        self.addCleanup(w.vector_document.load, None)
        image = os.path.join(REPO, "src", "stencil_studio", "exemple", "girl1.png")
        web = w.window_controller.stencil_studio
        web_dialog = web.dialog if web is not None else None
        seen = {}

        def drive():
            dialog = next(d for d in QApplication.topLevelWidgets()
                          if isinstance(d, GeneratorsDialog) and d.isVisible())
            seen["listed"] = not dialog.list.isHidden() and dialog.list.count() > 2
            page = dialog.page("stencil")
            seen["page"] = page
            page.open_path(image)
            end = time.time() + 120
            while time.time() < end and (page.worker.busy() or not page.page_state.ready):
                self.app.processEvents()
                time.sleep(0.02)
            dialog.import_button.click()
        QTimer.singleShot(0, drive)
        w.app_actions.generator_actions["stencil"].trigger()
        self.pump()
        self.assertTrue(seen["listed"])                                  # avec les autres outils, dans la liste
        self.assertIsInstance(seen["page"], StencilPage)
        self.assertTrue(w.vector_document.objects)
        self.assertFalse(os.path.exists(seen["page"].export_path))      # SVG temporaire supprimé
        self.assertEqual(w.vector_generators.saved_settings("stencil")["image"], image)
        w.vector_document.undo()                                         # une seule étape d'annulation
        self.assertFalse(w.vector_document.objects)
        web = w.window_controller.stencil_studio
        self.assertIs(web.dialog if web is not None else None, web_dialog)   # la page web n'a pas été ouverte

    def test_stencil_studio_web_version_stays_in_its_menu(self):
        """La version web reste dans Outils › « Stencil Studio » et ouvre toujours sa page."""
        w = self.win
        action = w.app_actions.stencil_studio
        self.assertEqual(action.text(), tr("menu.tools.stencil_studio"))
        self.assertIn(action, w.app_actions.tool_actions)
        studio = mock.Mock()
        with mock.patch.object(w.window_controller, "stencil", return_value=studio):
            action.trigger()
        studio.open.assert_called_once_with()

if __name__ == "__main__":
    unittest.main()
