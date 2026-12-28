"""Stencil Studio en widgets Qt (ui/qt/page.py) : contrat de page des générateurs, parcours principal (image, style
choisi d'office, aperçu en arrière-plan, alertes de solidité, import), rubriques selon le rendu, réglages gardés,
cadre et sujet sur la photo, annuler, place dans la fenêtre des générateurs ; relief en couches (sans erreur, plaques
sur leurs calques, pipette), ponts manuels et guides, caisson lumineux, mes réglages, image du canevas. La page web
reste à côté (test_stencil_import, test_main_window)."""
import os
import shutil
import tempfile
import time
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import support  # noqa: F401

try:
    import cv2  # noqa: F401
    from PyQt6.QtCore import QPoint, QPointF, Qt
    from PyQt6.QtGui import QColor, QImage, QKeyEvent, QMouseEvent, QWheelEvent
    from PyQt6.QtWidgets import QApplication, QDialogButtonBox, QPushButton

    from stencil_studio.ui.qt import DEFAULT_SETTINGS, StencilPage
except ImportError:          # OpenCV or PyQt6 absent
    StencilPage = None

IMAGE = os.path.join(REPO, "src", "stencil_studio", "exemple", "girl1.png")


@unittest.skipIf(StencilPage is None, "environnement : OpenCV ou PyQt6 non importables ici")
class StencilPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def page(self, saved=None, canvas_picture=None):
        folder = tempfile.mkdtemp(prefix="stencil-presets-")
        self.addCleanup(shutil.rmtree, folder, True)
        page = StencilPage(saved=saved, language="fr", canvas_picture=canvas_picture,
                           presets_path=os.path.join(folder, "presets.json"))
        page.resize(1100, 620)
        page.show()
        self.addCleanup(page.deleteLater)
        return page

    def wait_preview(self, page, timeout=120):
        end = time.time() + timeout
        while time.time() < end and (page.worker.busy() or page.stencil_view.image is None):
            self.app.processEvents()
            time.sleep(0.02)
        self.assertIsNotNone(page.stencil_view.image)

    def settle(self, page):
        """Aperçu demandé (délai anti-rafale) puis livré."""
        for _ in range(20):
            self.app.processEvents()
            time.sleep(0.02)
        end = time.time() + 120
        while time.time() < end and page.worker.busy():
            self.app.processEvents()
            time.sleep(0.02)
        self.app.processEvents()

    @staticmethod
    def mouse(view, steps):
        """Glisser sur `view` : [(gestionnaire, point en px)] avec le bouton gauche."""
        for handler, point in steps:
            handler(QMouseEvent(QMouseEvent.Type.MouseMove, point, point, Qt.MouseButton.LeftButton,
                                Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))

    def test_page_contract(self):
        page = self.page()
        self.assertEqual(page.findChildren(QDialogButtonBox), [])         # neither OK nor Cancel in the page
        self.assertFalse(page.page_state.ready)                            # without image: Import greyed out
        self.assertEqual(page.settings()["values"], DEFAULT_SETTINGS)      # "Reset" goes back to a new page
        self.assertTrue(callable(page.reset_settings))

    def test_open_style_preview_quality_and_import(self):
        page = self.page()
        page.open_path(IMAGE)
        self.wait_preview(page)
        self.assertEqual(page.state["style"], "portrait")                  # photo: Portrait style by default
        self.assertTrue(page.page_state.ready)
        self.assertIn("Contours", page.page_state.status)
        alert = page.column.alerts["solidity"]
        self.assertFalse(alert.isHidden())                                 # details removed, shown and named
        self.assertIn("orange", alert.label.text())
        alert.button.click()                                               # "Keep them with tabs"
        self.assertEqual(page.state["min_island_mm2"], 0.0)
        accepted = []
        page.accepted.connect(lambda: accepted.append(page.export_path))
        page.accept()
        self.assertEqual(len(accepted), 1)
        with open(accepted[0], encoding="utf-8") as f:
            self.assertIn("<svg", f.read())

    def test_complete_statistics_under_the_tabs(self):
        from stencil_studio import core
        page = self.page()
        page.open_path(IMAGE)
        self.wait_preview(page)
        text = page.stats_label.text()
        for part in ("Contours :", "Ponts :", "Pièces supprimées :", "Seuil :", "Calculé à", f"v{core.VERSION}"):
            self.assertIn(part, text)
        self.assertNotIn("Seuil", page.page_state.status)                  # the footer keeps the essentials
        page.tabs.setCurrentIndex(2)
        page.render_views.setCurrentIndex(page.render_views.findData("box"))
        self.settle(page)
        self.assertIn("Caisson", page.stats_label.text())                  # lightbox summary

    def test_rubrics_follow_the_rendering(self):
        page = self.page()
        page.open_path(IMAGE)
        sections = page.column.sections
        self.assertFalse(sections["solidity"].isHidden())
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("halftone"))
        self.assertEqual(page.state["output"], "halftone")
        self.assertTrue(sections["solidity"].isHidden())                   # no tabs in a halftone
        self.assertFalse(sections["details"].isHidden())
        self.assertFalse(page.column.sections["render"].form.isRowVisible(page.style_buttons))
        self.wait_preview(page)
        self.assertFalse(page.column.alerts["details"].isHidden())         # 0.5 mm between holes: on an offcut
        self.assertIn("Trous", page.page_state.status)

    def test_styles_of_the_other_renderings(self):
        page = self.page()
        form = page.column.sections["render"].form
        self.assertEqual(sorted(page.mode_styles), ["halftone", "layers", "lines", "lowpoly", "qr"])
        for mode, buttons in page.mode_styles.items():
            page.mode_buttons.setCurrentIndex(page.mode_buttons.findData(mode))
            self.assertTrue(form.isRowVisible(buttons), mode)
            self.assertFalse(form.isRowVisible(page.style_buttons))
            self.assertTrue(all(not form.isRowVisible(b) for m, b in page.mode_styles.items() if m != mode))
            buttons.setCurrentIndex(1)                                     # the web page style
            for key, value in page.spec.presets[mode].items():
                self.assertEqual(page.state[key], value, (mode, key))
            self.assertEqual(page.state["style"], mode)
            buttons.setCurrentIndex(0)                                     # "Standard": starting settings
            for key in page.spec.presets[mode]:
                expected = mode if key == "output" else DEFAULT_SETTINGS[key]
                self.assertEqual(page.state[key], expected, (mode, key))
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("halftone"))
        page.mode_styles["halftone"].setCurrentIndex(1)
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("lines"))
        self.assertEqual(page.mode_styles["lines"].currentIndex(), 0)       # the style of another rendering: Standard

    def test_column_is_short(self):
        page = self.page()
        self.app.processEvents()
        self.assertLess(page.column.sizeHint().height(), 1000)            # web page: 2,714 px

    def test_search_in_the_settings(self):
        page = self.page()
        column = page.column
        shown = lambda key: column._rows[key][0].isRowVisible(column._rows[key][1])    # noqa: E731
        self.assertFalse(column.sections["advanced"].is_expanded())
        page.search.setText("PONTS")                                       # case-insensitive
        self.assertTrue(shown("bridge_mm"))
        self.assertFalse(shown("size_mm"))
        self.assertTrue(column.sections["render"].isHidden())              # section without a setting found
        page.search.setText("rotation")                                    # advanced setting: its section opens
        self.assertTrue(shown("rot"))
        self.assertTrue(column.sections["advanced"].is_expanded())
        self.assertFalse(page.settings()["expanded"]["advanced"])          # kept: the state from before the search
        page.search.clear()
        self.assertFalse(column.sections["advanced"].is_expanded())        # rendered as before
        self.assertTrue(shown("size_mm"))
        self.assertFalse(column.sections["render"].isHidden())

    def test_modified_setting_shows_reset_and_its_rubric_a_dot(self):
        page = self.page()
        column = page.column
        reset, header = column.resets["size_mm"], column.sections["shape"].header
        self.assertTrue(reset.isHidden())
        self.assertFalse(header.text().endswith("\u2022"))
        column.widgets["size_mm"].setValue(150)
        self.assertFalse(reset.isHidden())
        self.assertTrue(header.text().endswith("\u2022"))                 # "•" on the section
        reset.click()                                                      # ↺: starting value
        self.assertEqual(page.state["size_mm"], DEFAULT_SETTINGS["size_mm"])
        self.assertEqual(column.value("size_mm"), DEFAULT_SETTINGS["size_mm"])
        self.assertTrue(reset.isHidden())
        self.assertEqual(header.text(), page.tr_("Shape and size"))
        self.assertNotIn("img_mm", column.resets)                         # NO_RESET, like the page
        column.widgets["thicken_necks"].setChecked(False)                  # setting specific to the Qt version
        self.assertFalse(column.resets["thicken_necks"].isHidden())
        self.assertEqual(column.value("margin"), DEFAULT_SETTINGS["margin"])   # percentage as an integer field
        column.widgets["threshold"].setValue(90)                           # automatic threshold: setting greyed out
        self.assertFalse(column.resets["threshold"].isHidden())
        self.assertFalse(column.resets["threshold"].isEnabled())           # its ↺ too

    def test_saved_settings_come_back_and_bad_values_are_ignored(self):
        page = self.page()
        page.open_path(IMAGE)
        page.column.widgets["size_mm"].setValue(150)
        page.column.sections["hang"].set_expanded(True)
        saved = page.settings()
        saved["values"]["ring_mm"] = "large"                                # value from another version: ignored
        again = self.page(saved)
        self.assertEqual(again.state["size_mm"], 150)
        self.assertEqual(again.state["ring_mm"], DEFAULT_SETTINGS["ring_mm"])
        self.assertTrue(again.column.sections["hang"].is_expanded())
        self.assertEqual(again.image_path, IMAGE)                          # the image comes back too
        self.page({"values": {"output": "engrave"}, "image": 3})           # rendering absent from the page: stencil

    def test_reset_keeps_the_image(self):
        page = self.page()
        page.open_path(IMAGE)
        page.column.widgets["size_mm"].setValue(150)
        page.reset_settings()
        self.assertEqual(page.state["size_mm"], DEFAULT_SETTINGS["size_mm"])
        self.assertTrue(page.service.session.has_image())

    def test_frame_wheel_subject_box_and_undo(self):
        page = self.page()
        page.open_path(IMAGE)
        page.tabs.setCurrentIndex(0)
        view = page.source_view
        view.wheelEvent(QWheelEvent(QPointF(10, 10), QPointF(10, 10), QPoint(0, 0), QPoint(0, 600),
                                    Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier,
                                    Qt.ScrollPhase.NoScrollPhase, False))
        self.assertLess(view.frame()["w"], 1.0)                            # wheel: smaller frame
        self.assertEqual(page.state["zoom"], round(view.frame()["w"], 2))
        paint = [page.tool_buttons.button(i) for i in (2, 3, 4)]
        self.assertTrue(all(b.isHidden() for b in paint))                  # markers: only when isolating the subject
        page.tool_buttons.setCurrentIndex(1)                               # subject rectangle
        scale, ox, oy = view._view()
        for handler, (fx, fy) in ((view.mousePressEvent, (0.3, 0.15)), (view.mouseMoveEvent, (0.7, 0.6)),
                                  (view.mouseReleaseEvent, (0.7, 0.6))):
            point = QPointF(ox + fx * view.iw * scale, oy + fy * view.ih * scale)
            handler(QMouseEvent(QMouseEvent.Type.MouseMove, point, point, Qt.MouseButton.LeftButton,
                                Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier))
        self.assertTrue(page.state["isolate"])
        self.assertFalse(any(b.isHidden() for b in paint))
        page._commit_history()
        page.column.widgets["size_mm"].setValue(150)
        page._commit_history()
        page.undo()
        self.assertEqual((page.state["size_mm"], page.column.value("size_mm")), (100, 100))
        page.redo()
        self.assertEqual(page.state["size_mm"], 150)

    def test_frame_drag_alt_wheel_handles_and_image_width(self):
        from stencil_studio.models import frame as frame_model
        page = self.page()
        page.open_path(IMAGE)
        page.tabs.setCurrentIndex(0)
        view = page.source_view

        def wheel(dy, modifiers=Qt.KeyboardModifier.NoModifier):
            view.wheelEvent(QWheelEvent(QPointF(10, 10), QPointF(10, 10), QPoint(0, 0), QPoint(0, dy),
                                        Qt.MouseButton.NoButton, modifiers, Qt.ScrollPhase.NoScrollPhase, False))
        wheel(600)                                                         # frame smaller than the photo
        start, centre = view.frame()["cx"], QPointF(view.rect().center())
        self.mouse(view, [(view.mousePressEvent, centre), (view.mouseMoveEvent, centre + QPointF(40, 0)),
                          (view.mouseReleaseEvent, centre + QPointF(40, 0))])
        self.assertGreater(view.frame()["cx"], start)                      # dragged to the right
        wheel(-120, Qt.KeyboardModifier.AltModifier)                       # Alt + wheel: rotation
        self.assertEqual((page.state["rot"], page.column.value("rot")), (1.0, 1.0))
        page.column.widgets["rot"].setValue(0)
        page.column.widgets["shape"].setCurrentIndex(page.column.widgets["shape"].findData("rect"))
        page.column.widgets["aspect"].setCurrentIndex(page.column.widgets["aspect"].findData("custom"))
        scale, ox, oy = view._view()
        f = view.frame()
        fw, fh = frame_model.dims(page.state, view.iw, view.ih, f)
        corner = QPointF(ox + (f["cx"] * view.iw + fw / 2) * scale, oy + (f["cy"] * view.ih + fh / 2) * scale)
        inside = corner - QPointF(40, 40)
        width_before = page.state["custom_w"]
        self.mouse(view, [(view.mousePressEvent, corner), (view.mouseMoveEvent, inside),
                          (view.mouseReleaseEvent, inside)])
        self.assertLess(page.state["custom_w"], width_before)              # corner handle pulled inwards
        self.assertEqual(page.column.value("custom_w"), page.state["custom_w"])
        page.column.widgets["img_mm"].setValue(round(page.state["img_mm"] / 3))   # photo smaller than the frame
        self.assertTrue(page.state["free"])                                # free placement, empty margins

    def test_legend_and_backlight(self):
        page = self.page()
        legend = page.stencil_pane.legend.text
        self.assertIn(page.tr_("bridges"), legend())
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("halftone"))
        self.assertIn(page.tr_("holes"), legend())                         # halftone: holes, no tabs
        self.assertNotIn(page.tr_("bridges"), legend())
        on = bool(page.state["backlight"])
        page.backlight_check.click()
        self.assertEqual(page.state["backlight"], not on)
        self.assertEqual(page.light_combo.isHidden(), on)                  # light colour: backlit
        page.reset_settings()
        self.assertEqual(page.backlight_check.isChecked(), bool(DEFAULT_SETTINGS["backlight"]))

    def test_render_view_buttons_keep_their_whole_label(self):
        """Onglet « Rendu » étroit : les boutons de vue passent sur deux lignes au lieu d'être tronqués."""
        page = self.page()
        page.tabs.setCurrentIndex(2)
        page.show()                                             # Qt only lays out a shown window
        self.addCleanup(page.hide)
        rows = []
        for width in (1250, 1900):
            page.resize(width, 800)
            QApplication.processEvents()
            buttons = page.render_views.findChildren(QPushButton)
            for button in buttons:
                self.assertGreaterEqual(button.width(), button.sizeHint().width(), (width, button.text()))
            rows.append(len({button.y() for button in buttons}))
        self.assertEqual(rows, [2, 1])

    def test_in_the_generators_window_with_the_other_tools(self):
        """L'outil « stencil » : sa page dans la liste de la fenêtre des générateurs, « Importer » du pied commun ;
        le choix rend le SVG exporté et les réglages."""
        from PyQt6.QtCore import QTimer
        from laser_studio.plugin_loader import tool_plugins
        from laser_studio.ui.dialogs.generators import GeneratorsDialog
        from laser_studio.ui.vector_editor.forms import EditorForms

        self.assertIn("stencil", [tool.key for tool in tool_plugins()])
        seen = {}

        def drive():
            # Visible: a window of a previous test may still be waiting for its deletion.
            dialog = next(w for w in QApplication.topLevelWidgets()
                          if isinstance(w, GeneratorsDialog) and w.isVisible())
            seen["listed"] = not dialog.list.isHidden()
            page = dialog.page("stencil")
            page.open_path(IMAGE)
            self.wait_preview(page)
            seen["auto"] = page.style_auto.isVisible()                   # "Style chosen from the image"
            dialog.import_button.click()
        QTimer.singleShot(0, drive)
        key, choice = EditorForms(None).generators("stencil", {"stencil": (None,)})
        self.assertEqual(key, "stencil")
        self.assertTrue(seen["listed"] and seen["auto"])
        self.addCleanup(shutil.rmtree, os.path.dirname(choice.path), True)
        self.assertTrue(choice.path.endswith("_cut.svg"))
        self.assertEqual(choice.settings["image"], IMAGE)

    def test_settings_of_the_trial_entry_are_taken_back(self):
        """Réglages de l'ancienne entrée « nouvelle version, essai » (stencil_qt/settings) : repris tant que l'outil
        n'a pas les siens ; illisibles : ignorés."""
        from laser_studio.core import preferences
        from laser_studio.plugin_loader import tool_plugin
        request = tool_plugin("stencil").request
        with preferences.in_memory():
            self.assertEqual(request(None, None), (None, None))
            preferences.ui_preferences().set("stencil_qt/settings", '{"values": {"size_mm": 150}}')
            self.assertEqual(request(None, None), ({"values": {"size_mm": 150}}, None))
            self.assertEqual(request(None, {"image": ""}), ({"image": ""}, None))      # its own first
            preferences.ui_preferences().set("stencil_qt/settings", "{pas du json")
            self.assertEqual(request(None, None), (None, None))

    def test_layered_relief_opens_without_error_and_each_plate_has_its_layer(self):
        page = self.page()
        page.open_path(IMAGE)
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("layers"))
        self.settle(page)
        self.assertNotIn("ml_pin_skip", page.last_stats)              # border widened for the registration holes
        self.assertGreater(page.last_stats["ml_pins"], 0)
        self.assertTrue(page.column.alerts["render"].isHidden())
        self.assertEqual(page.page_state.level, "")
        self.assertTrue(page.column.sections["box"].isHidden())       # no lightbox on a stack
        page.accept()
        self.addCleanup(shutil.rmtree, os.path.dirname(page.export_path), True)
        with open(page.export_path, encoding="utf-8") as f:
            svg = f.read()
        for n in range(1, 5):
            self.assertIn(f'<g id="LAYER_{n}"', svg)                  # one group, therefore one layer, per plate
        page.tabs.setCurrentIndex(2)
        page.render_views.setCurrentIndex(page.render_views.findData("assembled"))   # stacked plates
        self.settle(page)
        self.assertIsNotNone(page.render_view.image)
        self.assertTrue(page.render_views.button(page.render_views.findData("box")).isHidden())

    def test_colour_picker_of_the_layered_relief(self):
        page = self.page()
        page.open_path(IMAGE)
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("layers"))
        page.column.widgets["ml_sep"].setCurrentIndex(page.column.widgets["ml_sep"].findData("color"))
        self.settle(page)
        self.assertTrue(page.column.sections["details"].form.isRowVisible(page.colors_panel))
        page.colors_panel.request_picker(True, None)
        self.assertEqual(page.tabs.currentIndex(), 0)                  # the photo, to click on it
        view = page.source_view
        scale, ox, oy = view._view()
        for fx, fy in ((0.5, 0.3), (0.9, 0.9)):          # mid grey, then almost black
            point = QPointF(ox + fx * view.iw * scale, oy + fy * view.ih * scale)
            self.mouse(view, [(view.mousePressEvent, point)])
        picks = page.state["ml_picks"].split(",")
        self.assertEqual(len(picks), 2)
        self.assertTrue(all(len(c) == 7 and c.startswith("#") for c in picks))
        self.assertEqual(page._request(640, "result")["params"]["ml_picks"], page.state["ml_picks"])
        page.keyPressEvent(QKeyEvent(QKeyEvent.Type.KeyPress, Qt.Key.Key_Escape, Qt.KeyboardModifier.NoModifier))
        self.assertFalse(view.picking)                                 # Escape stops the eyedropper
        self.assertTrue(page.isVisible())                              # without closing the page

    def test_shaded_photo_split_by_colour_shows_its_colours_and_can_be_reordered(self):
        folder = tempfile.mkdtemp(prefix="stencil-photo-")
        self.addCleanup(shutil.rmtree, folder, True)
        path = os.path.join(folder, "photo.png")
        # Shaded photo: red to blue across, with strong shading (used to switch to tones, therefore to wood).
        image = QImage(300, 300, QImage.Format.Format_RGB888)
        for y in range(300):
            for x in range(300):
                light = 0.35 + 0.65 * abs((x + 2 * y) % 60 - 30) / 30
                red, blue = (220, 40) if x < 150 else (40, 220)
                image.setPixelColor(x, y, QColor(int(red * light), int(40 * light), int(blue * light)))
        self.assertTrue(image.save(path))
        page = self.page()
        page.open_path(path)
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("layers"))
        page.column.widgets["ml_sep"].setCurrentIndex(page.column.widgets["ml_sep"].findData("color"))
        page.tabs.setCurrentIndex(2)
        for view in ("render", "assembled"):
            page.render_views.setCurrentIndex(page.render_views.findData(view))
            self.settle(page)
            shown = page.render_view.image
            pixels = [shown.pixelColor(x, y) for x in range(0, shown.width(), 9) for y in range(0, shown.height(), 9)]
            self.assertTrue(any(c.blue() > c.red() + 60 for c in pixels), view)      # no blue in wood
            self.assertTrue(page.material_combo.isHidden())
        palette = page.last_stats["ml_palette"]
        self.assertGreaterEqual(len(palette), 2)
        page.colors_panel.arrows[1].click()                            # first plate moved one step forward
        self.settle(page)
        self.assertEqual(page.last_stats["ml_palette"], [palette[1], palette[0]] + palette[2:])
        page._changed("ml_invert", True)                               # gives the automatic order back
        self.settle(page)
        self.assertEqual(page.last_stats["ml_palette"], palette[::-1])
        page.colors_panel.arrows[1].click()
        page.open_path(IMAGE)                                          # another photo: its own order
        self.assertEqual(page.state["ml_order"], "")

    def test_manual_bridge_added_moved_removed_and_undone(self):
        page = self.page()
        page.open_path(IMAGE)
        self.wait_preview(page)
        view = page.stencil_view
        page.overlay_buttons["bridge"].click()
        self.assertEqual(view.mode, "bridge")
        r = view.image_rect()

        def at(fx, fy):
            return QPointF(r.x() + fx * r.width(), r.y() + fy * r.height())
        page._commit_history()
        self.mouse(view, [(view.mousePressEvent, at(0.4, 0.5)), (view.mouseMoveEvent, at(0.45, 0.5)),
                          (view.mouseReleaseEvent, at(0.45, 0.5))])
        self.assertEqual(view.bridges, [[0.4, 0.5, 0.45, 0.5]])
        self.assertEqual(page._request(640, "result")["mbr"], view.bridges)
        self.assertFalse(page.overlay_buttons["clear_bridges"].isHidden())
        page._commit_history()
        self.mouse(view, [(view.mousePressEvent, at(0.42, 0.5)), (view.mouseMoveEvent, at(0.42, 0.6)),
                          (view.mouseReleaseEvent, at(0.42, 0.6))])
        self.assertEqual(view.bridges, [[0.4, 0.6, 0.45, 0.6]])        # dragged: moved
        page._commit_history()
        page.undo()
        self.assertEqual(view.bridges, [[0.4, 0.5, 0.45, 0.5]])
        page.undo()
        self.assertEqual(view.bridges, [])                             # "Cancel" removes the tab
        page.redo()
        self.assertEqual(len(view.bridges), 1)
        self.mouse(view, [(view.mousePressEvent, at(0.42, 0.5)), (view.mouseReleaseEvent, at(0.42, 0.5))])
        self.assertEqual(view.bridges, [])                             # click on it: removed
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("halftone"))
        self.assertIsNone(view.mode)                                   # no tab in a halftone
        self.assertTrue(page.overlay_buttons["bridge"].isHidden())

    def test_low_poly_guides(self):
        page = self.page()
        page.open_path(IMAGE)
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("lowpoly"))
        self.wait_preview(page)
        view = page.stencil_view
        self.assertFalse(page.overlay_buttons["guide"].isHidden())
        page.overlay_buttons["guide"].click()
        r = view.image_rect()
        point = QPointF(r.x() + 0.5 * r.width(), r.y() + 0.4 * r.height())
        self.mouse(view, [(view.mousePressEvent, point), (view.mouseReleaseEvent, point)])
        self.assertEqual(view.guides["pts"], [[0.5, 0.4]])
        self.assertEqual(page._request(640, "result")["lpg"]["pts"], [[0.5, 0.4]])
        self.settle(page)
        self.assertEqual(page.page_state.level, "")

    def test_saved_settings_under_a_name(self):
        page = self.page()
        page.column.widgets["size_mm"].setValue(150)
        self.assertTrue(page.save_preset("Grand"))
        self.assertEqual(page.preset_combo.currentData(), "Grand")
        page.column.widgets["size_mm"].setValue(80)
        page.apply_preset("Grand")
        self.assertEqual((page.state["size_mm"], page.column.value("size_mm")), (150, 150))
        again = StencilPage(language="fr", presets_path=page.presets.path)     # read back at the next opening
        self.addCleanup(again.deleteLater)
        self.assertEqual(again.preset_combo.findData("Grand"), 0)
        self.assertTrue(page.delete_preset("Grand"))
        self.assertEqual(page.presets.load(), {})
        self.assertEqual(page.preset_combo.count(), 0)

    def test_my_settings_exported_and_imported(self):
        import json
        page = self.page()
        page.column.widgets["size_mm"].setValue(150)
        page.save_preset("Grand")
        folder = tempfile.mkdtemp(prefix="stencil-export-")
        self.addCleanup(shutil.rmtree, folder, True)
        path = os.path.join(folder, "laser_presets.json")
        self.assertTrue(page.write_presets(path))
        other = self.page()
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        data["Bizarre"] = 3                                                # not settings: ignored
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
        self.assertTrue(other.read_presets(path))
        self.assertEqual(sorted(other.presets.load()), ["Grand"])
        self.assertEqual(other.preset_combo.findData("Grand"), 0)
        other.apply_preset("Grand")
        self.assertEqual(other.state["size_mm"], 150)
        for content, message in (("[1, 2]", "aucun réglage enregistré"),          # not settings
                                 ("{pas du json", "Impossible de lire"),
                                 ('{"format": "laser-stencil-studio", "S": {}}', "Charger les réglages")):
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.assertFalse(other.read_presets(path))
            self.assertEqual(other.page_state.level, "error")
            self.assertIn(message, other.page_state.status)                # says why
        self.assertEqual(sorted(other.presets.load()), ["Grand"])          # nothing changed

    def test_settings_file_in_the_format_of_the_web_page(self):
        import json
        page = self.page()
        page.open_path(IMAGE)
        page.column.widgets["size_mm"].setValue(150)
        page.source_view.set_frame({"cx": 0.4, "cy": 0.6, "w": 0.5})
        folder = tempfile.mkdtemp(prefix="stencil-settings-")
        self.addCleanup(shutil.rmtree, folder, True)
        path = os.path.join(folder, "girl1_settings.json")
        self.assertTrue(page.write_settings(path))
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual((data["format"], data["S"]["size_mm"]), ("laser-stencil-studio", 150))
        other = self.page()
        other.open_path(IMAGE)
        self.assertTrue(other.apply_settings(data))
        self.assertEqual((other.state["size_mm"], other.column.value("size_mm")), (150, 150))
        self.assertEqual(round(other.source_view.frame()["cx"], 2), 0.4)            # the frame too
        # Web page file: unknown keys and values of a wrong type ignored, no frame.
        self.assertTrue(other.apply_settings({"format": "laser-stencil-studio",
                                              "S": {"output": "halftone", "dot_gamma": 1.8, "inconnu": 3,
                                                    "ring_mm": "large"}}))
        self.assertEqual((other.state["output"], other.column.value("dot_gamma")), ("halftone", 1.8))
        self.assertNotIn("inconnu", other.state)
        self.assertEqual(other.state["ring_mm"], DEFAULT_SETTINGS["ring_mm"])
        self.assertFalse(other.apply_settings({"S": "pas un dictionnaire"}))

    def test_settings_file_subject_box_bounds_and_wrong_files(self):
        page = self.page()
        page.open_path(IMAGE)
        box = {"x": 0.3, "y": 0.2, "w": 0.4, "h": 0.5}
        page.source_view.subject_box = dict(box)
        folder = tempfile.mkdtemp(prefix="stencil-settings-")
        self.addCleanup(shutil.rmtree, folder, True)
        path = os.path.join(folder, "reglages.json")
        self.assertTrue(page.write_settings(path))
        other = self.page()
        other.open_path(IMAGE)
        self.assertTrue(other.open_settings(path))
        self.assertEqual(other.source_view.subject_box, box)                 # round trip of the subject rectangle
        # Out of bounds: brought back within bounds; unknown choice: starting value; the state equals the field.
        self.assertTrue(other.apply_settings({"S": {"size_mm": 5000, "threshold": -3, "margin": 0.0349,
                                                    "shape": "triangle", "style": "inconnu"}}))
        state, column = other.state, other.column
        self.assertEqual((state["size_mm"], state["threshold"], state["margin"]), (400, 0, 0.03))
        self.assertEqual(state["shape"], DEFAULT_SETTINGS["shape"])
        self.assertEqual(state["style"], "")
        for key in ("size_mm", "threshold", "margin", "shape"):
            self.assertEqual(state[key], column.value(key), key)
        for content, message in (("{pas du json", "Impossible de lire"),
                                 ('{"Grand": {"size_mm": 150}}', "pas un fichier de réglages")):   # my settings
            with open(path, "w", encoding="utf-8") as f:
                f.write(content)
            self.assertFalse(other.open_settings(path))
            self.assertEqual(other.page_state.level, "error")
            self.assertIn(message, other.page_state.status)
        self.assertFalse(other.open_settings(os.path.join(folder, "absent.json")))
        self.assertEqual(state["size_mm"], 400)                             # nothing changed

    def test_image_of_the_canvas(self):
        self.assertFalse(self.page().canvas_button.isEnabled())       # no image on the canvas
        picture = QImage(300, 200, QImage.Format.Format_ARGB32_Premultiplied)
        picture.fill(QColor(90, 90, 90))
        page = self.page(canvas_picture=lambda max_px: picture)
        self.assertTrue(page.canvas_button.isEnabled())
        page.canvas_button.click()
        self.assertTrue(page.service.session.has_image())
        self.assertEqual(page.service.session.img.size, (300, 200))
        self.assertEqual(page.image_path, "")                          # nothing to reopen next time
        empty = self.page(canvas_picture=lambda max_px: None)
        empty.canvas_button.click()
        self.assertFalse(empty.service.session.has_image())

    def test_light_box_parts_flexibility_test_and_diffuser(self):
        page = self.page()
        page.open_path(IMAGE)
        self.wait_preview(page)
        page.box_check.setChecked(True)
        page.flex_check.setChecked(True)
        self.assertNotEqual(page.page_state.import_text, "")
        folder = tempfile.mkdtemp(prefix="stencil-box-")
        self.addCleanup(shutil.rmtree, folder, True)
        pdf = os.path.join(folder, "diffuseur.pdf")
        self.assertTrue(page.write_file("diffuser_pdf", pdf))
        with open(pdf, "rb") as f:
            self.assertEqual(f.read(4), b"%PDF")
        for key, start in (("box_dxf", b"0\nSECTION"), ("flex_svg", b"<"), ("flex_dxf", b"0\nSECTION")):
            path = os.path.join(folder, key)                             # saved on their own, without the import
            self.assertTrue(page.write_file(key, path), key)
            with open(path, "rb") as f:
                self.assertTrue(f.read().lstrip().startswith(start), key)
        self.assertEqual(len(page.files_button.menu().actions()), 4)
        page.tabs.setCurrentIndex(2)
        page.render_views.setCurrentIndex(page.render_views.findData("box"))
        self.settle(page)
        self.assertIsNotNone(page.render_view.image)
        self.assertIn("box", page.last_stats)
        page.accept()
        self.addCleanup(shutil.rmtree, os.path.dirname(page.export_path), True)
        with open(page.export_path, encoding="utf-8") as f:
            svg = f.read()
        self.assertIn('<g id="CUT"', svg)
        self.assertIn('<g id="front_', svg)                            # lightbox pieces
        self.assertIn('<g id="test_1"', svg)                           # flexibility test
        self.assertNotIn("<text", svg)                                 # labels: they would be cut
        self.assertTrue(page.settings()["box_import"])

    def test_material_original_and_overlay_views(self):
        page = self.page()
        page.open_path(IMAGE)
        page.tabs.setCurrentIndex(2)
        self.assertFalse(page.material_combo.isHidden())                   # Plate view: material and light
        images = {}
        for view in ("render", "material", "original", "overlay"):
            page.render_view.clear()
            page.render_views.setCurrentIndex(page.render_views.findData(view))
            self.settle(page)
            self.assertIsNotNone(page.render_view.image, view)
            images[view] = page.render_view.image
            if view != "render":
                self.assertTrue(page.material_combo.isHidden())            # nothing to choose there
                self.assertTrue(page.backlight_check.isHidden())
        for view in ("material", "original", "overlay"):
            self.assertNotEqual(images[view], images["render"], view)      # not the wooden plate
        self.assertNotEqual(images["material"], images["original"])
        self.assertNotEqual(images["overlay"], images["original"])         # the result over the photo
        self.assertEqual(page.settings()["render_view"], "overlay")

    def test_hanging_loop_and_text_on_the_ring(self):
        page = self.page()
        page.open_path(IMAGE)
        self.wait_preview(page)
        page.column.widgets["hang"].setCurrentIndex(page.column.widgets["hang"].findData("top"))
        page.column.widgets["text_top"].setText("BONJOUR")
        page.column.widgets["text_top"].editingFinished.emit()
        self.settle(page)
        self.assertEqual(page.state["text_top"], "BONJOUR")
        self.assertTrue(page.last_stats.get("hang"))
        self.assertFalse(page.last_stats.get("text_ignored"))
        self.assertGreater(page.last_stats["h_mm"], page.last_stats["w_mm"])    # the hanging loop sticks out at the top

    def test_qr_code_needs_no_photo(self):
        page = self.page()
        column = page.column
        page.mode_buttons.setCurrentIndex(page.mode_buttons.findData("qr"))
        self.assertTrue(page.service.session.has_image())                  # white page, like the web page
        form, row = column._rows["qr_text"]
        self.assertTrue(form.isRowVisible(row))                            # its settings right away
        self.assertTrue(column.sections["solidity"].isHidden())
        self.wait_preview(page)


class StencilHelpersTests(unittest.TestCase):
    """Fonctions sans fenêtre de la page : statistiques et couleurs de la pipette, comme la page web."""

    def test_stats_like_the_page(self):
        from stencil_studio.ui.qt.stats import stats_message
        tr = lambda text, **kw: text.format(**kw)                       # noqa: E731
        warnings, parts = stats_message({"holes": 12, "dots_across": 40, "length_mm": 980.4, "w_mm": 100, "h_mm": 80,
                                         "subject_pct": 20.0, "text_scaled": True}, {}, None, {}, tr, "1")
        self.assertEqual(parts, ["Holes: 12", "Grid: 40 dots across", "Subject: 20.0 %", "Cut length: 980 mm",
                                 "Size: 100.0 x 80.0 mm", "v1"])
        self.assertEqual(len(warnings), 2)                              # reduced text, mask too small
        _warnings, parts = stats_message({"contours": 5, "linked": 2, "dropped": 1, "threshold": 127.6,
                                          "px": [800, 1200], "seconds": 0.4}, {}, None, {}, tr)
        self.assertIn("Threshold: 128", parts)
        self.assertIn("Computed at 1200 px", parts)

    @unittest.skipIf(StencilPage is None, "environnement : OpenCV ou PyQt6 non importables ici")
    def test_colour_helpers_like_the_page(self):
        import numpy as np
        from stencil_studio.ui.qt.layer_colors import merge_picks, pick_color, picks_list
        self.assertEqual(merge_picks(["#ff0000", "#fe0101", "#00ff00", "bad"]), ["#ff0000", "#00ff00"])   # close
        self.assertEqual(len(merge_picks([f"#{i:02x}0000" for i in range(0, 250, 40)] * 2)), 7)
        rgb = np.zeros((20, 20, 3), np.uint8)
        rgb[:, :10] = (200, 10, 10)
        self.assertEqual(pick_color(rgb, 4, 10), "#c80a0a")              # 7 × 7 median
        self.assertIsNone(pick_color(rgb, 30, 10))                       # outside the photo
        self.assertEqual(picks_list("#ff0000, oups,#00FF00"), ["#ff0000", "#00FF00"])


@unittest.skipIf(StencilPage is None, "environnement : OpenCV ou PyQt6 non importables ici")
class LayerColorsPanelTests(unittest.TestCase):
    """Plaques du relief en couches : pastilles et flèches sur des rangées qui passent à la ligne (une rangée unique
    élargissait la colonne de réglages)."""

    @classmethod
    def setUpClass(cls):
        cls.app = support.qapp()

    def make(self):
        from stencil_studio.ui.qt.layer_colors import LayerColorsPanel
        panel = LayerColorsPanel(lambda text, **kw: text.format(**kw) if kw else text)
        self.addCleanup(panel.deleteLater)
        palette = ["#000000", "#ff0000", "#00ff00", "#0000ff", "#ffff00", "#00ffff", "#ff00ff"]
        panel.show_colors(["#123456"] * 8, 7, palette, list(range(7)))
        return panel

    def test_seven_plates_fit_in_the_settings_column(self):
        self.assertLess(self.make().minimumSizeHint().width(), 300)       # 340 px column

    def test_an_arrow_moves_its_own_plate_once_per_preview(self):
        panel = self.make()
        orders = []
        panel.order_changed.connect(orders.append)
        panel.arrows[1].click()                                            # ▶ under plate 1
        self.assertEqual(orders, ["1,0,2,3,4,5,6"])
        self.assertFalse(any(arrow.isEnabled() for arrow in panel.arrows))  # up to the next palette


if __name__ == "__main__":
    unittest.main()
