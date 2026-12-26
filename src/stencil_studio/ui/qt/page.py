"""Stencil Studio en widgets Qt : une page au contrat des pages des générateurs (PageState, pas de boutons à elle,
`settings()`, `reset_settings()`, « Importer » = `accept()`), faite pour être posée telle quelle dans la fenêtre des
générateurs : c'est la page de l'outil « stencil » (laser_studio_plugins/tools/stencil/).

À gauche, la colonne de réglages (settings_column.py) : Image, Rendu (rendu et style en boutons, style choisi
d'office d'après l'image), Forme et taille, Détails, Solidité (alerte avec correction), puis les rubriques repliées.
À droite, trois onglets : Photo (cadre et sujet, vue reprise de la branche feat/stencil), Pochoir (résultat ;
détails retirés en orange, attaches fragiles en bleu, ponts en rouge) et Rendu (bois, rétroéclairage).

Le calcul (controllers/service.py, le même que la page web) tourne en arrière-plan (BackgroundPreview) : 640 px
pendant un geste (curseur, cadre), 1 200 px au repos. « Importer » écrit les contours dans un SVG temporaire
(`export_path`), que l'outil range dans les calques de LSP comme un export de la page web.

    page = StencilPage(parent, saved=réglages_gardés)
    page.accepted.connect(lambda: importer(page.export_path))
"""
import json
import math
import os
import tempfile

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QKeySequence, QPalette, QShortcut
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel,
                             QPushButton, QScrollArea, QTabWidget, QToolButton, QVBoxLayout, QWidget)

from laser_studio.plugin_api import format_numbers, get_current_language
from laser_studio.plugin_ui import (Alert, BackgroundPreview, ChoiceButtons, PageState, PreviewPane,
                                    fit_scroll_width)

from ... import spec as spec_module
from ...controllers.service import StudioService
from ...core.colors import guess_style
from ...core.quality import REMOVED_RGB, THIN_RGB
from ...i18n import load_catalog
from ...models import frame as frame_model
from ...models.history import History, snapshot
from ...models.session import StudioSession
from .previews import ImagePreview, to_qimage
from .settings_column import QT_ITEMS, SettingsColumn
from .source_view import SourceView
from .stats import stats_message

# Rendus proposés, dans cet ordre (la gravure de photo reste dans la page web : l'onglet image de LSP la fait mieux).
MODES = ("stencil", "halftone", "lines", "lowpoly", "layers", "qr")
# Styles du pochoir en boutons ; « » : réglages de départ.
STENCIL_STYLES = ("", "portrait", "lineart", "cartoon", "silhouette")
STYLE_LABELS = {"": "Standard", "portrait": "Portrait", "lineart": "Line art", "cartoon": "Cartoon",
                "silhouette": "Silhouette"}
# Outils de la photo : (outil, libellé, seulement en isolant le sujet).
TOOLS = (("move", "Move frame", False), ("box", "Subject box", False), ("fg", "Subject (green)", True),
         ("bg", "Background (red)", True), ("erase", "Eraser", True))
FRAME_KEYS = ("shape", "aspect", "custom_w", "custom_h", "size_mm", "rot", "free", "zoom")
GESTURE_PX = 640                  # résolution de l'aperçu pendant un geste
REST_PX = 1200                    # au repos, et à l'import (celle de la page web)
HISTORY_DELAY_MS = 450
REFINE_MS = 250                   # après un aperçu de geste : 1 200 px dès que la souris est relâchée
TABS = ("photo", "stencil", "render")
THIN_WEB_MM = 0.8                 # trame, lignes : en dessous, matière entre deux trous à essayer sur une chute
BRIDGE_RGB = (230, 40, 40)
IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff)"


def _default_settings():
    s = spec_module.load()
    values = s.defaults()
    values.update({item["k"]: item["def"] for item in QT_ITEMS})
    values["style"] = ""
    return values


DEFAULT_SETTINGS = _default_settings()


def _rgb(color):
    return "#%02x%02x%02x" % color


class StencilPage(QDialog):
    """`saved` : réglages gardés (settings() d'une ouverture précédente) ; `language` : langue des textes (celle de
    LSP par défaut) ; `service` : calcul (un neuf par défaut)."""

    def __init__(self, parent=None, saved=None, language=None, service=None):
        super().__init__(parent)
        self.setWindowTitle("Stencil Studio")
        catalog = load_catalog(language or get_current_language())
        self.tr_ = lambda text, **kw: (catalog.get(text, text).format(**kw) if kw else catalog.get(text, text))
        self.page_state = PageState(self, reset_tip=self.tr_(
            "Puts every setting back to its starting value. The image and the frame stay."))
        self.spec = spec_module.load()
        self.service = service or StudioService(StudioSession())
        self.state = dict(DEFAULT_SETTINGS)
        saved = saved if isinstance(saved, dict) else {}
        self._restore_values(saved.get("values"))
        self.export_path = None
        self.image_path = ""
        self.last_stats = {}
        self._seq = 0
        self._moving = False
        self._gesture_result = False
        self.history = History()
        self._history_timer = QTimer(self, singleShot=True, interval=HISTORY_DELAY_MS)
        self._history_timer.timeout.connect(self._commit_history)
        self._refine = QTimer(self, singleShot=True, interval=REFINE_MS)
        self._refine.timeout.connect(self._refine_preview)

        self.column = SettingsColumn(self.spec, self.tr_)
        self.column.changed.connect(self._changed)
        self._build_image_rubric()
        self._build_render_rubric()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self.column)
        scroll.setMinimumWidth(340)
        fit_scroll_width(scroll)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._photo_tab(), self.tr_("Photo"))
        self.tabs.addTab(self._stencil_tab(), self.tr_("Stencil"))
        self.tabs.addTab(self._render_tab(), self.tr_("Render"))
        self.tabs.currentChanged.connect(self._tab_changed)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.addWidget(scroll)
        layout.addWidget(self.tabs, 1)

        self.worker = BackgroundPreview(self._prepare, self._deliver, delay_ms=140, parent=self)
        for pane in (self.stencil_pane, self.render_pane):
            pane.follow(self.worker)
            pane.busy_shown.connect(self._busy_shown)
        self.setAcceptDrops(True)
        QShortcut(QKeySequence.StandardKey.Undo, self, activated=self.undo)
        QShortcut(QKeySequence.StandardKey.Redo, self, activated=self.redo)

        self.column.set_expanded(saved.get("expanded"))
        self.quality_check.setChecked(bool(saved.get("show_quality", True)))
        for key, value in self.state.items():
            self.column.set_value(key, value)
        self._refresh()
        path = saved.get("image")
        if isinstance(path, str) and path and os.path.isfile(path):
            self.open_path(path, auto_style=False)
            tab = saved.get("tab")
            if tab in TABS:
                self.tabs.setCurrentIndex(TABS.index(tab))
        else:
            self._no_image()

    # -- construction

    def _build_image_rubric(self):
        form = self.column.sections["image"].form
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        self.open_button = QPushButton(self.tr_("Choose an image..."))
        self.open_button.clicked.connect(self.open_dialog)
        line.addWidget(self.open_button)
        self.image_label = QLabel()
        self.image_label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.image_label.setWordWrap(True)
        line.addWidget(self.image_label, 1)
        form.addRow(row)

    def _build_render_rubric(self):
        form = self.column.sections["render"].form
        labels = {m["id"]: self.tr_(m["label"]) for m in self.spec.modes}
        tips = {m["id"]: self.tr_(m["tip"]) for m in self.spec.modes}
        self.mode_buttons = ChoiceButtons(columns=3)
        for mode in MODES:
            self.mode_buttons.addItem(labels[mode], mode, tips[mode])
        self.mode_buttons.currentIndexChanged.connect(
            lambda _i: self._changed("output", self.mode_buttons.currentData()))
        form.addRow(self.mode_buttons)
        self.style_buttons = ChoiceButtons(columns=len(STENCIL_STYLES))
        for style in STENCIL_STYLES:
            self.style_buttons.addItem(self.tr_(STYLE_LABELS[style]), style)
        self.style_buttons.currentIndexChanged.connect(
            lambda _i: self.apply_style(self.style_buttons.currentData()))
        form.addRow(self.tr_("Style"), self.style_buttons)
        self.style_auto = QLabel()
        self.style_auto.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.style_auto.setWordWrap(True)
        form.addRow(self.style_auto)
        self.column.alerts["render"] = Alert(form)

    def _photo_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setContentsMargins(0, 4, 0, 0)
        head = QHBoxLayout()
        self.tool_buttons = ChoiceButtons()
        for tool, label, _only in TOOLS:
            self.tool_buttons.addItem(self.tr_(label), tool)
        self.tool_buttons.currentIndexChanged.connect(
            lambda _i: setattr(self.source_view, "tool", self.tool_buttons.currentData()))
        head.addWidget(self.tool_buttons)
        self.face_button = QPushButton(self.tr_("Frame on face"))
        self.face_button.clicked.connect(self.frame_on_face)
        head.addWidget(self.face_button)
        head.addStretch(1)
        self.undo_button, self.redo_button = QToolButton(), QToolButton()
        for button, text, tip, slot in ((self.undo_button, "\u21b6", "Undo (Ctrl+Z)", self.undo),
                                        (self.redo_button, "\u21b7", "Redo (Ctrl+Y)", self.redo)):
            button.setText(text)
            button.setToolTip(self.tr_(tip))
            button.setAutoRaise(True)
            button.setEnabled(False)
            button.clicked.connect(slot)
            head.addWidget(button)
        layout.addLayout(head)
        self.source_view = SourceView(self.state, self.tr_("Choose an image to start (or drop it on this window)."))
        self.source_view.frame_changed.connect(self._frame_moved)
        self.source_view.rotation_changed.connect(lambda angle: self._changed("rot", angle, from_view=True))
        self.source_view.subject_box_drawn.connect(self._subject_box_drawn)
        self.source_view.hints_painted.connect(self._hints_painted)
        self.source_view.custom_size_changed.connect(self._custom_size_changed)
        self.source_view.message.connect(lambda text: self.page_state.update(status=self.tr_(text), level=""))
        layout.addWidget(self.source_view, 1)
        self.photo_hint = QLabel(self.tr_("Drag the frame, wheel to resize it, the round handle to turn it."))
        self.photo_hint.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.photo_hint)
        return tab

    def _stencil_tab(self):
        self.stencil_view = ImagePreview(self.tr_("Choose an image to start (or drop it on this window)."))
        self.stencil_pane = PreviewPane(self.stencil_view, fit_tip=self.tr_("Fit the plate in the view"),
                                        shortcuts=self)
        self.quality_check = QCheckBox(self.tr_("Show what goes away"))
        self.quality_check.setToolTip(self.tr_("Removed details in orange, fragile links in blue."))
        self.quality_check.toggled.connect(self._quality_toggled)
        self.stencil_pane.add_tool(self.quality_check)
        return self.stencil_pane

    def _render_tab(self):
        self.render_view = ImagePreview(self.tr_("Choose an image to start (or drop it on this window)."))
        self.render_pane = PreviewPane(self.render_view, fit_tip=self.tr_("Fit the plate in the view"))
        self.material_combo = QComboBox()
        for value, label in self.spec.item("material")["opts"]:
            self.material_combo.addItem(self.tr_(label), value)
        self.material_combo.setCurrentIndex(max(0, self.material_combo.findData(self.state.get("material"))))
        self.material_combo.currentIndexChanged.connect(
            lambda _i: self._changed("material", self.material_combo.currentData()))
        self.render_pane.add_tool(self.material_combo)
        self.backlight_check = QCheckBox(self.tr_("Backlight"))
        self.backlight_check.setChecked(bool(self.state.get("backlight")))
        self.backlight_check.toggled.connect(lambda on: self._changed("backlight", on))
        self.render_pane.add_tool(self.backlight_check)
        self.render_pane.set_legend([])
        return self.render_pane

    # -- contrat de page

    def settings(self):
        """Réglages gardés pour la prochaine ouverture (valeurs simples)."""
        return {"values": dict(self.state), "expanded": self.column.expanded(), "image": self.image_path,
                "show_quality": self.quality_check.isChecked(), "tab": TABS[self.tabs.currentIndex()]}

    def reset_settings(self):
        """« Réinitialiser » : tous les réglages à leur valeur de départ ; l'image reste, le cadre est recentré."""
        self.state.clear()
        self.state.update(DEFAULT_SETTINGS)
        for key, value in self.state.items():
            self.column.set_value(key, value)
        self._sync_view_controls()
        self.source_view.refresh_frame()
        self._refresh()
        self.schedule()

    def accept(self):
        """« Importer » : les contours à la résolution d'export dans un SVG temporaire (`export_path`)."""
        if not self.page_state.ready or not self.service.session.has_image():
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            out = self.service.export_result(self._request(REST_PX, "result"))
        except Exception as error:      # calcul en échec : message dans le pied, la page reste ouverte
            self.page_state.update(ready=False, status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return
        finally:
            QApplication.restoreOverrideCursor()
        folder = tempfile.mkdtemp(prefix="stencil-qt-")
        self.export_path = os.path.join(folder, (out.get("name") or "stencil") + "_cut.svg")
        with open(self.export_path, "w", encoding="utf-8") as f:
            f.write(out["svg"])
        super().accept()

    def _restore_values(self, values):
        """Réglages gardés : seulement les clés connues, du même type que leur valeur de départ."""
        if not isinstance(values, dict):
            return
        for key, default in DEFAULT_SETTINGS.items():
            value = values.get(key)
            if value is None:
                continue
            if isinstance(default, bool) or isinstance(default, str):
                if type(value) is type(default):
                    self.state[key] = value
            elif isinstance(default, (int, float)) and isinstance(value, (int, float)) and not isinstance(value, bool):
                self.state[key] = value
        if self.state.get("output") not in MODES:
            self.state["output"] = "stencil"

    # -- image

    def open_dialog(self):
        path, _filter = QFileDialog.getOpenFileName(self, self.tr_("Choose an image..."),
                                                    os.path.dirname(self.image_path), IMAGE_FILTER)
        if path:
            self.open_path(path)

    def open_path(self, path, auto_style=True):
        try:
            with open(path, "rb") as f:
                self.load_image(f.read(), os.path.basename(path), auto_style)
        except OSError as error:
            self.page_state.update(ready=False, status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return
        if self.service.session.has_image():
            self.image_path = path

    def load_image(self, data, name, auto_style=True):
        """Image de la session (octets d'un fichier image) : cadre de départ, style choisi d'après l'image (pochoir),
        aperçu calculé."""
        try:
            self.service.load_image(data, name)
        except Exception as error:      # fichier illisible : message, la page reste utilisable
            self.page_state.update(ready=False, status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return
        session = self.service.session
        self.source_view.set_image(to_qimage(session.disp_rgb))
        w, h = session.img.size
        self.image_label.setText(f"{name}\n{w} × {h} px")
        self.style_auto.clear()
        if auto_style and self.state.get("output") == "stencil":
            style = guess_style(session.disp_rgb)
            self.style_auto.setText(self.tr_("Style chosen from the image: {s}", s=self.tr_(STYLE_LABELS[style])))
            self.apply_style(style)
        self.stencil_view.clear()
        self.render_view.clear()
        self._sync_zoom()
        self.history.reset(self._snapshot())
        self._history_buttons()
        if self.tabs.currentIndex() == 0 and auto_style:
            self.tabs.setCurrentIndex(TABS.index("stencil"))      # le résultat d'abord ; la photo à un clic
        self.worker.run_now()

    def _no_image(self):
        self.page_state.update(ready=False, status=self.tr_("Choose an image to start."), level="")

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            if url.toLocalFile():
                self.open_path(url.toLocalFile())
                break

    # -- réglages

    def _changed(self, key, value, from_view=False):
        """Un réglage a changé (colonne, boutons, souris sur la photo)."""
        previous_ratio = frame_model.aspect(self.state, self.source_view.iw, self.source_view.ih)
        self.state[key] = value
        if from_view:
            self.column.set_value(key, value)
        if key == "zoom":
            self.source_view.set_frame({**self.source_view.frame(), "w": float(value)})
        elif key == "img_mm" and self.source_view.iw:
            width = frame_model.width_for_image_mm(self.state, self.source_view.iw, self.source_view.ih, value)
            if width > 1 and not self.state.get("free"):     # image plus petite que le cadre : marges vides
                self.state["free"] = True
                self.column.set_value("free", True)
            self.source_view.set_frame({**self.source_view.frame(), "w": width})
        elif key == "aspect" and value == "custom" and self.state.get("shape") != "circle":
            self._fill_custom_size(previous_ratio)
        elif key in ("custom_w", "custom_h"):
            size = max(20.0, min(400.0, max(float(self.state["custom_w"]), float(self.state["custom_h"]))))
            self.state["size_mm"] = size
            self.column.set_value("size_mm", size)
        elif key == "size_mm" and self.state.get("aspect") == "custom" and self.state.get("shape") != "circle":
            self._fill_custom_size(frame_model.aspect(self.state, 1, 1))
        if key in FRAME_KEYS and key != "zoom":
            self.source_view.refresh_frame()
        if key == "output" and value == "qr" and not self.service.session.has_image():
            self._blank_image()
            return
        self._sync_zoom()
        self._refresh()
        self.schedule()

    def _fill_custom_size(self, ratio):
        size = float(self.state["size_mm"])
        cw, ch = (size, size / ratio) if ratio >= 1 else (size * ratio, size)
        for key, value in (("custom_w", round(cw, 1)), ("custom_h", round(ch, 1))):
            self.state[key] = value
            self.column.set_value(key, value)

    def apply_style(self, style):
        """Style du pochoir : ses réglages remplacent les actuels ; « Standard » remet les réglages de départ que
        les styles changent."""
        if style:
            values = self.spec.presets.get(style, {})
        else:
            keys = {k for name in STENCIL_STYLES if name for k in self.spec.presets[name]}
            values = {k: DEFAULT_SETTINGS[k] for k in keys if k in DEFAULT_SETTINGS}
        for key, value in values.items():
            self.state[key] = value
            self.column.set_value(key, value)
        self.state["style"] = style
        self.state["output"] = "stencil"
        self.source_view.refresh_frame()
        self._refresh()
        self.schedule()

    def _blank_image(self):
        """Le code QR n'a pas besoin de photo : une page blanche, comme la page web."""
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (1000, 1000), "white").save(buf, "PNG")
        self.load_image(buf.getvalue(), "qr.png", auto_style=False)
        self.image_label.setText(self.tr_("QR code"))

    def _sync_view_controls(self):
        """Boutons du rendu et du style, matière, rétroéclairage d'après `state`, sans émettre."""
        for widget, value in ((self.mode_buttons, self.state.get("output")),
                              (self.style_buttons, self.state.get("style", "")),
                              (self.material_combo, self.state.get("material"))):
            blocked = widget.blockSignals(True)
            widget.setCurrentIndex(max(0, widget.findData(value)))
            widget.blockSignals(blocked)
        blocked = self.backlight_check.blockSignals(True)
        self.backlight_check.setChecked(bool(self.state.get("backlight")))
        self.backlight_check.blockSignals(blocked)

    def _refresh(self):
        """Lignes affichées selon le rendu, outils du sujet, légende."""
        mode = self.state.get("output") or "stencil"
        self._sync_view_controls()
        self.column.show_mode(mode, self.state)
        form = self.column.sections["render"].form
        form.setRowVisible(self.style_buttons, mode == "stencil")
        form.setRowVisible(self.style_auto, mode == "stencil" and bool(self.style_auto.text()))
        isolate = bool(self.state.get("isolate"))
        for index, (tool, _label, only) in enumerate(TOOLS):
            self.tool_buttons.button(index).setVisible(isolate or not only)
        if not isolate and self.source_view.tool in ("fg", "bg", "erase"):
            self.tool_buttons.setCurrentIndex(0)
            self.source_view.tool = "move"
        self._legend()

    def _legend(self):
        tr = self.tr_
        if self.state.get("output") in ("halftone", "lines"):
            items = [("#000000", tr("material")), ("#ffffff", tr("holes"))]
        else:
            items = [("#000000", tr("material")), (_rgb(BRIDGE_RGB), tr("bridges"))]
        if self.quality_check.isChecked() and self.state.get("output") in ("stencil", "lowpoly"):
            items += [(_rgb(REMOVED_RGB), tr("removed")), (_rgb(THIN_RGB), tr("fragile"))]
        self.stencil_pane.set_legend(items)
        self.quality_check.setVisible(self.state.get("output") in ("stencil", "lowpoly"))

    def _quality_toggled(self, _on):
        self._legend()
        self.schedule()

    # -- cadre, sujet, visage

    def _sync_zoom(self):
        """« zoom » (largeur du cadre) et « img_mm » (largeur de la photo sur la plaque) d'après le cadre."""
        f = self.source_view.frame()
        zoom = round(f["w"], 2)
        self.state["zoom"] = zoom
        self.column.set_value("zoom", zoom)
        if self.source_view.iw:
            mm = frame_model.image_width_mm(self.state, self.source_view.iw, self.source_view.ih, f)
            self.state["img_mm"] = mm
            self.column.set_value("img_mm", mm)

    def _frame_moved(self, moving):
        self._moving = moving
        self._sync_zoom()
        self.schedule()

    def _custom_size_changed(self):
        for key in ("custom_w", "custom_h", "size_mm"):
            self.column.set_value(key, self.state[key])
        self._sync_zoom()

    def _subject_box_drawn(self, box):
        """Rectangle du sujet tracé : le sujet est isolé et le cadre se règle sur lui (comme la page web)."""
        if box and not self.state.get("isolate"):
            self.state["isolate"] = True
            self.column.set_value("isolate", True)
        if box:
            self.fit_frame_to_box(box)
        self._refresh()
        self.schedule()

    def fit_frame_to_box(self, box):
        """Cadre sur le rectangle du sujet, 8 % de marge ; hors cercle, au format usuel le plus proche."""
        iw, ih = self.source_view.iw, self.source_view.ih
        if self.state.get("shape") != "circle":
            target = (box["w"] * iw) / (box["h"] * ih)
            ratios = [o[0] for o in self.spec.item("aspect")["opts"] if o[0] not in ("full", "custom")]
            best = min(ratios, key=lambda r: abs(math.log(float(r) / target)))
            self.state["aspect"] = best
            self.column.set_value("aspect", best)
        a = frame_model.aspect(self.state, iw, ih)
        width = max(box["w"] * iw * 1.08, box["h"] * ih * 1.08 * a) / iw
        self.source_view.set_frame({"cx": box["x"] + box["w"] / 2, "cy": box["y"] + box["h"] / 2, "w": width})
        self._sync_zoom()

    def frame_on_face(self):
        """« Cadrer sur le visage », comme la page web : le cadre englobe le visage et les cheveux."""
        if not self.service.session.has_image():
            return
        face = self.service.face().get("face")
        if not face:
            self.page_state.update(status=self.tr_("No face found: frame manually or draw a Subject box."),
                                   level="")
            return
        x, y, w, h = face
        iw, ih = self.source_view.iw, self.source_view.ih
        a = frame_model.aspect(self.state, iw, ih)
        self.state["free"] = False
        self.column.set_value("free", False)
        width = max(w * 2.3 * iw, h * 2.3 * ih * a) / iw
        self.source_view.set_frame({"cx": x + w / 2, "cy": y + h * 0.42, "w": width})
        self._sync_zoom()
        self.tabs.setCurrentIndex(TABS.index("photo"))
        self.schedule()

    def _hints_painted(self, png):
        """Repères peints : passés au calcul sous son verrou, puis aperçu relancé."""
        with self.service.lock:
            self.service.set_hints(png)
        if self.state.get("isolate"):
            self.schedule()

    # -- annuler / refaire

    def _snapshot(self):
        return snapshot(self.state, self.source_view.frame(), self.source_view.subject_box, [], {"pts": [],
                                                                                                "edges": []})

    def _commit_history(self):
        if self.service.session.has_image():
            self.history.commit(self._snapshot())
            self._history_buttons()

    def _history_buttons(self):
        self.undo_button.setEnabled(self.history.can_undo())
        self.redo_button.setEnabled(self.history.can_redo())

    def undo(self):
        self._restore(self.history.undo(self._snapshot()))

    def redo(self):
        self._restore(self.history.redo(self._snapshot()))

    def _restore(self, snap):
        self._history_timer.stop()
        if snap is not None:
            o = json.loads(snap)
            self.state.update(o["S"])
            for key, value in self.state.items():
                self.column.set_value(key, value)
            self.source_view.subject_box = o["B"]
            self.source_view.set_frame(o["F"])
            self._sync_zoom()
            self._refresh()
            self.worker.schedule()
        self._history_buttons()

    # -- aperçu (arrière-plan)

    def schedule(self, *_args):
        self.worker.schedule()
        self._history_timer.start()

    def _tab_changed(self, _index):
        self.worker.run_now()

    def _view(self):
        return "render" if TABS[self.tabs.currentIndex()] == "render" else "result"

    def _request(self, work, view):
        s = self.state
        self._seq += 1
        frame = frame_model.request_frame(s, self.source_view.iw, self.source_view.ih, self.source_view.frame())
        params = self.spec.request_params(s)
        params.update({item["k"]: s.get(item["k"], item["def"]) for item in QT_ITEMS})
        return {"seq": self._seq, "params": params, "frame": frame, "isolate": bool(s.get("isolate")),
                "margin": s.get("margin"), "view": view, "work": work, "moving": self._moving,
                "box": self.source_view.subject_box, "quality": self.quality_check.isChecked(),
                "style": {"material": s.get("material"), "backlight": bool(s.get("backlight")),
                          "light": s.get("lightcolor"), "lang": get_current_language()}}

    def _prepare(self):
        """Dans le fil de l'interface, après le délai : la demande, et le calcul à faire dans le fil."""
        if not self.service.session.has_image():
            self._no_image()
            return None
        gesture = self._moving or QApplication.mouseButtons() != Qt.MouseButton.NoButton
        work = GESTURE_PX if gesture else REST_PX
        req = self._request(work, self._view())
        service = self.service
        return lambda: (work, req["view"], service.preview_result(req))

    def _deliver(self, result, error):
        if error is not None:
            self.page_state.update(ready=False, status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return
        work, view, out = result
        if out.get("stale"):
            return
        image = to_qimage(out["image"])
        (self.render_view if view == "render" else self.stencil_view).set_image(image)
        self.last_stats = out.get("stats") or {}
        self._show_stats(self.last_stats)
        if work == GESTURE_PX:
            self._refine.start()

    def _refine_preview(self):
        """Aperçu de geste affiché : le même à 1 200 px dès que la souris est relâchée."""
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton or self._moving:
            self._refine.start()
        else:
            self.worker.run_now()

    def _busy_shown(self, busy):
        if busy:
            self.page_state.update(status=self.tr_("Computing..."), level="busy")
        else:
            self._show_stats(self.last_stats)

    # -- état, alertes

    def _show_stats(self, stats):
        tr = self.tr_
        warnings, _parts = stats_message(stats, self.state, self.source_view.subject_box, self.spec.box_messages,
                                         tr)
        self.column.alerts["render"].show_alert(warnings)
        self._quality_alert(stats)
        parts = []
        if "holes" in stats:
            parts.append(tr("Holes: {n}", n=stats["holes"]))
        elif stats.get("contours") is not None:
            parts += [tr("Contours: {n}", n=stats["contours"]), tr("Bridges: {n}", n=stats.get("linked") or 0)]
        if stats.get("length_mm"):
            parts.append(format_numbers(tr("Cut: {m} m"), m=round(stats["length_mm"] / 1000, 1)))
        if stats.get("w_mm"):
            parts.append(format_numbers("{w} × {h} mm", w=round(stats["w_mm"], 1), h=round(stats["h_mm"], 1)))
        self.page_state.update(ready=True, status=" · ".join(parts), level="")

    def _quality_alert(self, stats):
        """Trame et lignes (Détails) : matière entre deux trous à essayer sur une chute. Pochoir (Solidité) : détails
        retirés (bouton : les garder avec des ponts), attaches fragiles (bouton : les élargir), morceaux qui tombent."""
        tr = self.tr_
        q = stats.get("quality") or {}
        mode = self.state.get("output")
        web = []
        if mode in ("halftone", "lines") and float(self.state.get("min_web_mm") or 0) < THIN_WEB_MM:
            web.append(format_numbers(tr("Only {mm} mm of material between two holes: try it on an offcut first."),
                                      mm=self.state.get("min_web_mm")))
        self.column.alerts["details"].show_alert(web)
        lines, fix = [], None
        if q.get("falling"):
            lines.append(tr("{n} pieces will fall out at cutting.", n=q["falling"]))
        if q.get("removed"):
            lines.append(format_numbers(tr("{n} details too small or too far for a bridge are removed "
                                           "({mm2} mm²), in orange."), n=q["removed"], mm2=q["removed_mm2"]))
            if float(self.state.get("min_island_mm2") or 0) > 0:
                fix = (tr("Keep them with bridges"), self._keep_small_details)
        if q.get("thin_mm"):
            lines.append(format_numbers(tr("About {mm} mm of material links are thinner than {d} mm and may break, "
                                           "in blue."), mm=round(q["thin_mm"]), d=self.state.get("min_feature_mm")))
            if not self.state.get("thicken_necks"):
                fix = (tr("Widen them"), lambda: self._changed("thicken_necks", True, from_view=True))
        self.column.alerts["solidity"].show_alert(lines, fix)

    def _keep_small_details(self):
        """Les petits détails ne sont plus retirés : ils sont reliés par des ponts quand c'est possible."""
        self._changed("min_island_mm2", 0.0, from_view=True)
