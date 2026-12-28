"""Stencil Studio in Qt widgets: a page following the contract of the generator pages.

The contract: `PageState`, no buttons of its own, `settings()`, `reset_settings()`, "Import" = `accept()`. It
is made to be put as it is in the generator window: it is the page of the "stencil" tool
(`laser_studio_plugins/tools/stencil/`).

On the left, the search in the settings then the settings column (`settings_column.py`): Image, Rendering
(rendering and style as buttons, style chosen from the image; the other renderings have their style of the web
page), Shape and size, Details, Solidity (alert with a correction), then the folded sections. On the right,
three tabs: Photo (frame and subject, view taken from the branch `feat/stencil`; eyedropper for the colours of
the layered relief), Stencil (result; removed details in orange, fragile links in blue, bridges in red; manual
bridges and low poly guides drawn with the mouse) and Render (wood, backlight, stacked plates, box; material,
original and overlay to check the computation); below, the full statistics of the last computation.

Folded section "Lightbox": its parts and the flexibility test are added to the import, placed to the right of
the plate in the same SVG, or saved alone (SVG, DXF); the diffuser template is saved as a PDF (a document to
print, not outlines). "My settings": settings saved under a name (JSON file in the user data folder), exported
or imported; its ⋯ menu also saves and loads a settings file in the format of the web page (settings, frame,
subject).

The computation (`controllers/service.py`, the same as the web page) runs in the background
(`BackgroundPreview`): 640 px during a gesture (slider, frame), 1,200 px at rest. "Import" writes the outlines
into a temporary SVG (`export_path`), which the tool puts into the layers of the application like an export of
the web page.

    page = StencilPage(parent, saved=kept_settings, canvas_picture=ctx.image_picture)
    page.accepted.connect(lambda: do_import(page.export_path))
"""
import json
import math
import os
import tempfile

from PyQt6.QtCore import QBuffer, QEvent, QIODevice, Qt, QTimer
from PyQt6.QtGui import QImage, QKeySequence, QPainter, QPalette, QShortcut
from PyQt6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QInputDialog,
                             QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QScrollArea, QTabWidget, QToolButton,
                             QVBoxLayout, QWidget)

from laser_studio.plugin_api import format_numbers, get_current_language, user_data_dir
from laser_studio.plugin_ui import (Alert, BackgroundPreview, ChoiceButtons, PageState, PreviewPane,
                                    fit_scroll_width)

from ... import core, lightbox
from ... import spec as spec_module
from ...controllers.service import (SettingsFileError, StudioService, parse_settings, read_settings_file,
                                      write_settings_file)
from ...core.colors import guess_style
from ...core.export import side_by_side_svg
from ...core.quality import REMOVED_RGB, THIN_RGB
from ...i18n import load_catalog
from ...models import frame as frame_model
from ...models.history import History, snapshot
from ...models.presets import PresetsFileError, PresetsStore
from ...models.session import StudioSession
from .layer_colors import LayerColorsPanel, merge_picks, pick_color, picks_list
from .previews import ImagePreview, ResultView, to_qimage
from .settings_column import QT_ITEMS, SettingsColumn
from .source_view import SourceView
from .stats import stats_message

# Renderings offered, in this order (photo engraving stays in the web page: the LSP image tab does it better).
MODES = ("stencil", "halftone", "lines", "lowpoly", "layers", "qr")
# Stencil styles as buttons; "": initial settings. The other renderings have their web page style
# (spec.presets_for), under the same buttons.
STENCIL_STYLES = ("", "portrait", "lineart", "cartoon", "silhouette")
STYLE_LABELS = {"": "Standard", "portrait": "Portrait", "lineart": "Line art", "cartoon": "Cartoon",
                "silhouette": "Silhouette"}
# Photo tools: (tool, label, only when isolating the subject).
TOOLS = (("move", "Move frame", False), ("box", "Subject box", False), ("fg", "Subject (green)", True),
         ("bg", "Background (red)", True), ("erase", "Eraser", True))
FRAME_KEYS = ("shape", "aspect", "custom_w", "custom_h", "size_mm", "rot", "free", "zoom")
GESTURE_PX = 640                  # preview resolution during a gesture
REST_PX = 1200                    # at rest, and on import (that of the web page)
HISTORY_DELAY_MS = 450
REFINE_MS = 250                   # after a gesture preview: 1,200 px as soon as the mouse is released
TABS = ("photo", "stencil", "render")
THIN_WEB_MM = 0.8                 # screen, lines: below this, material between two holes to be tried on a scrap
BRIDGE_RGB = (230, 40, 40)
IMAGE_FILTER = "Images (*.png *.jpg *.jpeg *.bmp *.webp *.tif *.tiff)"
BRIDGE_MODES = ("stencil", "qr", "lowpoly")      # renderings where manual bridges are placed (like the web page)
# Views of the Rendering tab: (computation view, label). "box": not for the layered relief. Material, original and
# overlay (photo under the result): to check the computation, like the views of the web page.
RENDER_VIEWS = (("render", "Plate"), ("assembled", "Assembled"), ("box", "Box"), ("material", "Material"),
                ("original", "Original"), ("overlay", "Overlay"))
LOOK_VIEWS = ("render", "assembled")             # views where the chosen material and light show
ZOOM_ROOM = 150                   # header of the render: room of the zoom buttons and of the gaps (px)
CANVAS_PX = 2400                  # canvas image: long side (that of the computation's working copy)
PRESETS_FILE = "stencil_presets.json"
# Lightbox files saved alone (web page "Exporter" (Export) menu): (key of the file returned by the computation,
# label, "what" request, name suffix, filter).
BOX_FILES = (("box_svg", "Export box (SVG)", "box", "_box.svg", "SVG (*.svg)"),
             ("box_dxf", "Export box (DXF)", "box", "_box.dxf", "DXF (*.dxf)"),
             ("flex_svg", "Flexibility test (SVG)", "flextest", "_flex_test.svg", "SVG (*.svg)"),
             ("flex_dxf", "Flexibility test (DXF)", "flextest", "_flex_test.dxf", "DXF (*.dxf)"),
             ("diffuser_pdf", "Save the diffuser template (PDF)...", "box", "_diffuser.pdf", "PDF (*.pdf)"))


def _default_settings():
    """Starting values of every setting, web page and Qt version."""
    s = spec_module.load()
    values = s.defaults()
    values.update({item["k"]: item["def"] for item in QT_ITEMS})
    values["style"] = ""
    return values


DEFAULT_SETTINGS = _default_settings()


def _rgb(color):
    """"#rrggbb" name of an (r, g, b) tuple."""
    return "#%02x%02x%02x" % color


class StencilPage(QDialog):
    """Stencil Studio page.

    Args:
        parent: Parent widget.
        saved: Settings kept from a previous opening (`settings()`), or None.
        language: Language of the texts, or None for that of the application.
        service: Computation service, or None for a new one.
        canvas_picture: Function `canvas_picture(max_px)` returning the image of the canvas (QImage or None);
            None disables the button.
        presets_path: File of "My settings", or None for the one of the user data folder.
    """

    def __init__(self, parent=None, saved=None, language=None, service=None, canvas_picture=None,
                 presets_path=None):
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
        self.canvas_picture = canvas_picture
        self.presets = PresetsStore(presets_path or os.path.join(user_data_dir(), PRESETS_FILE))
        self._colors_shown = None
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
        self._build_colors_rows()
        self._build_box_rows()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self.column)
        scroll.setMinimumWidth(340)
        fit_scroll_width(scroll)
        self.search = QLineEdit()
        self.search.setPlaceholderText(self.tr_("Search a setting..."))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.column.set_filter)
        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.addWidget(self.search)
        left.addWidget(scroll, 1)
        self.tabs = QTabWidget()
        self.tabs.addTab(self._photo_tab(), self.tr_("Photo"))
        self.tabs.addTab(self._stencil_tab(), self.tr_("Stencil"))
        self.tabs.addTab(self._render_tab(), self.tr_("Render"))
        self.tabs.currentChanged.connect(self._tab_changed)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 0)
        # Full statistics of the last computation under the tabs (the footer only keeps the essentials).
        self.stats_label = QLabel()
        self.stats_label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.stats_label.setWordWrap(True)
        self.stats_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.addWidget(self.tabs, 1)
        right.addWidget(self.stats_label)
        layout.addLayout(left)
        layout.addLayout(right, 1)

        self.worker = BackgroundPreview(self._prepare, self._deliver, delay_ms=140, parent=self)
        for pane in (self.stencil_pane, self.render_pane):
            pane.follow(self.worker)
            pane.busy_shown.connect(self._busy_shown)
        self.setAcceptDrops(True)
        QShortcut(QKeySequence.StandardKey.Undo, self, activated=self.undo)
        QShortcut(QKeySequence.StandardKey.Redo, self, activated=self.redo)

        self.column.set_expanded(saved.get("expanded"))
        self.quality_check.setChecked(bool(saved.get("show_quality", True)))
        self.box_check.setChecked(saved.get("box_import") is True)
        self.flex_check.setChecked(saved.get("flex_import") is True)
        view = saved.get("render_view")
        self.render_views.setCurrentIndex(max(0, self.render_views.findData(view)))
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
        self.canvas_button = QPushButton(self.tr_("Canvas image"))
        self.canvas_button.setToolTip(self.tr_("Uses the image placed on the canvas of the editor.")
                                      if self.canvas_picture else self.tr_("No image on the canvas."))
        self.canvas_button.setEnabled(self.canvas_picture is not None)
        self.canvas_button.clicked.connect(self.open_canvas_image)
        line.addWidget(self.canvas_button)
        self.image_label = QLabel()
        self.image_label.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.image_label.setWordWrap(True)
        form.addRow(row)
        form.addRow(self.image_label)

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
        # Other renderings: their preset style of the web page ("Partir d'un style", Start from style) or "Standard".
        preset_labels = dict(self.spec.item("preset")["opts"])
        self.mode_styles = {}
        for mode in MODES[1:]:
            buttons = ChoiceButtons(columns=2)
            buttons.addItem(self.tr_("Standard"), "")
            for name in self.spec.presets_for(mode):
                buttons.addItem(self.tr_(preset_labels[name]), name)
            buttons.currentIndexChanged.connect(
                lambda _i, m=mode, b=buttons: self.apply_style(b.currentData(), m))
            form.addRow(self.tr_("Style"), buttons)
            self.mode_styles[mode] = buttons
        self.style_auto = QLabel()
        self.style_auto.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        self.style_auto.setWordWrap(True)
        form.addRow(self.style_auto)
        self.preset_combo = QComboBox()
        self.preset_combo.setPlaceholderText(self.tr_("My saved settings..."))
        self.preset_combo.activated.connect(lambda i: self.apply_preset(self.preset_combo.itemData(i)))
        more = QToolButton()
        more.setText("\u22ef")
        more.setToolTip(self.tr_("Save these settings under a name, delete them, or keep them in a file"))
        more.setAccessibleName(more.toolTip())
        more.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(more)
        menu.addAction(self.tr_("Save as..."), self._ask_save_preset)
        self.delete_preset_action = menu.addAction(self.tr_("Delete"), self._ask_delete_preset)
        menu.addAction(self.tr_("Export my settings..."), self.export_presets)
        menu.addAction(self.tr_("Import my settings..."), self.import_presets)
        menu.addSeparator()
        menu.addAction(self.tr_("Save settings"), self.save_settings)
        menu.addAction(self.tr_("Load settings"), self.load_settings)
        menu.aboutToShow.connect(lambda: self.delete_preset_action.setEnabled(bool(self.preset_combo.currentData())))
        more.setMenu(menu)
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(self.preset_combo, 1)
        line.addWidget(more)
        form.addRow(self.tr_("My settings"), row)
        self._fill_presets()
        self.column.alerts["render"] = Alert(form)

    def _build_colors_rows(self):
        """Eyedropper and plates of the relief split by colour, in the Details section."""
        self.colors_panel = LayerColorsPanel(self.tr_)
        self.colors_panel.picker_requested.connect(self._picker_requested)
        self.colors_panel.picks_changed.connect(self.set_picks)
        self.colors_panel.order_changed.connect(lambda order: self._changed("ml_order", order, from_view=True))
        self.column.sections["details"].form.addRow(self.colors_panel)

    def _build_box_rows(self):
        """End of the "Lightbox" section: parts and flexibility test at import, diffuser as PDF."""
        form = self.column.sections["box"].form
        self.box_check = QCheckBox(self.tr_("Add the parts of the light box to the import"))
        self.box_check.setToolTip(self.tr_("Front, diffuser, frames and back, placed to the right of the plate."))
        self.flex_check = QCheckBox(self.tr_("Add the flexibility test to the import"))
        self.flex_check.setToolTip(self.tr_("Strips to cut in your real material to choose the walls that bend "
                                            "best (finger joints)."))
        for check in (self.box_check, self.flex_check):
            check.toggled.connect(self._import_text)
            form.addRow(check)
        self.pdf_button = QPushButton(self.tr_("Save the diffuser template (PDF)..."))
        self.pdf_button.setToolTip(self.tr_("Diffuser at actual size: print at 100 % (no scaling)"))
        self.pdf_button.clicked.connect(lambda: self.save_file("diffuser_pdf"))
        self.files_button = QPushButton(self.tr_("Export"))
        self.files_button.setToolTip(self.tr_("Saves the box or the flexibility test alone, in SVG or DXF."))
        menu = QMenu(self.files_button)
        for key, label, _what, _suffix, _filter in BOX_FILES[:4]:
            menu.addAction(self.tr_(label), lambda k=key: self.save_file(k))
        self.files_button.setMenu(menu)
        row = QWidget()
        line = QHBoxLayout(row)
        line.setContentsMargins(0, 0, 0, 0)
        line.addWidget(self.pdf_button, 1)
        line.addWidget(self.files_button)
        form.addRow(row)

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
        self.source_view.point_picked.connect(self._color_picked)
        layout.addWidget(self.source_view, 1)
        self.photo_hint = QLabel(self.tr_("Drag the frame, wheel to resize it, the round handle to turn it."))
        self.photo_hint.setForegroundRole(QPalette.ColorRole.PlaceholderText)
        layout.addWidget(self.photo_hint)
        return tab

    def _stencil_tab(self):
        self.stencil_view = ResultView(self.tr_("Choose an image to start (or drop it on this window)."))
        self.stencil_view.edited.connect(self._overlay_edited)
        self.stencil_pane = PreviewPane(self.stencil_view, fit_tip=self.tr_("Fit the plate in the view"),
                                        shortcuts=self)
        self.overlay_buttons = {}
        for key, label, tip, slot in (
                ("bridge", "Manual bridge", "Drag a short line across a cut-out to keep it attached. Drag a bridge "
                 "to move it, click it to remove it.", lambda: self.set_overlay_mode("bridge")),
                ("guide", "Low poly guides", "Click to place a vertex (eye, nose, ear tip), drag to place an edge. "
                 "Click a guide to remove it.", lambda: self.set_overlay_mode("guide")),
                ("clear_bridges", "Clear manual bridges", "", self.clear_bridges),
                ("clear_guides", "Clear guides", "", self.clear_guides)):
            button = QToolButton()
            button.setText(self.tr_(label))
            if tip:
                button.setToolTip(self.tr_(tip))
            button.setCheckable(key in ("bridge", "guide"))
            button.clicked.connect(slot)
            self.stencil_pane.add_tool(button)
            self.overlay_buttons[key] = button
        self.quality_check = QCheckBox(self.tr_("Show what goes away"))
        self.quality_check.setToolTip(self.tr_("Removed details in orange, fragile links in blue."))
        self.quality_check.toggled.connect(self._quality_toggled)
        self.stencil_pane.add_tool(self.quality_check)
        return self.stencil_pane

    def _render_tab(self):
        self.render_view = ImagePreview(self.tr_("Choose an image to start (or drop it on this window)."))
        self.render_pane = PreviewPane(self.render_view, fit_tip=self.tr_("Fit the plate in the view"))
        self.render_views = ChoiceButtons(columns=math.ceil(len(RENDER_VIEWS) / 2))     # one row if there is room (eventFilter)
        for view, label in RENDER_VIEWS:
            self.render_views.addItem(self.tr_(label), view)
        self.render_views.currentIndexChanged.connect(self._render_view_changed)
        self.render_pane.add_tool(self.render_views)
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
        self.light_combo = QComboBox()
        self.light_combo.setToolTip(self.tr_("Light colour"))
        for value, label in self.spec.item("lightcolor")["opts"]:
            self.light_combo.addItem(self.tr_(label), value)
        self.light_combo.currentIndexChanged.connect(
            lambda _i: self._changed("lightcolor", self.light_combo.currentData()))
        self.render_pane.add_tool(self.light_combo)
        self.render_pane.set_legend([])
        self.render_pane.installEventFilter(self)
        return self.render_pane

    def eventFilter(self, watched, event):
        """Render tab too narrow for its whole header: the view buttons go on two rows, their labels stay whole.

        Args:
            watched: the watched widget.
            event: its event.
        """
        if event.type() == QEvent.Type.Resize and watched is self.render_pane:
            others = (self.material_combo, self.backlight_check, self.light_combo)
            needed = self.render_views.natural_width() + sum(w.sizeHint().width() for w in others) + ZOOM_ROOM
            rows = 1 if event.size().width() >= needed else 2
            self.render_views.set_columns(math.ceil(len(RENDER_VIEWS) / rows))
        return super().eventFilter(watched, event)

    # -- page contract

    def settings(self):
        """Settings kept for the next opening.

        Returns:
            A dictionary of plain values: settings, unfolded sections, image path, tab and view options.
        """
        return {"values": dict(self.state), "expanded": self.column.expanded(), "image": self.image_path,
                "show_quality": self.quality_check.isChecked(), "tab": TABS[self.tabs.currentIndex()],
                "box_import": self.box_check.isChecked(), "flex_import": self.flex_check.isChecked(),
                "render_view": self.render_views.currentData()}

    def reset_settings(self):
        """"Reset": every setting back to its starting value.

        Manual bridges, guides and box parts at import are removed; the image stays, the frame is centred again.
        """
        self.state.clear()
        self.state.update(DEFAULT_SETTINGS)
        self.stencil_view.bridges, self.stencil_view.guides = [], {"pts": [], "edges": []}
        self.box_check.setChecked(False)
        self.flex_check.setChecked(False)
        for key, value in self.state.items():
            self.column.set_value(key, value)
        self._sync_view_controls()
        self.source_view.refresh_frame()
        self._refresh()
        self.schedule()

    def accept(self):
        """"Import": write the outlines at export resolution into a temporary SVG (`export_path`).

        With the box check boxes, the box parts and the flexibility test are put to the right of the plate, in the
        same file (a single undo step in the editor). On failure the page stays open and the footer says why.
        """
        if not self.page_state.ready or not self.service.session.has_image():
            return
        box = self._box_wanted()
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            req = self._request(REST_PX, "result")
            if box:
                req["what"] = "box"
            out = self.service.export_result(req)
            svgs = [out["svg"]] + ([out["box_svg"]] if box else [])
            if self.flex_check.isChecked():
                params = core.Params.from_dict(req["params"])
                svgs.append(lightbox.flex_test_svg(lightbox.make_flex_test(params)))
        except Exception as error:      # failed computation: message in the footer, the page stays open
            self.page_state.update(ready=False, status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return
        finally:
            QApplication.restoreOverrideCursor()
        folder = tempfile.mkdtemp(prefix="stencil-qt-")
        self.export_path = os.path.join(folder, (out.get("name") or "stencil") + "_cut.svg")
        with open(self.export_path, "w", encoding="utf-8") as f:
            f.write(side_by_side_svg(svgs) if len(svgs) > 1 else svgs[0])
        super().accept()

    def _box_wanted(self):
        """Box parts at import: box checked, outside the layered relief (the box is made around one plate)."""
        return self.box_check.isChecked() and self.state.get("output") != "layers"

    def _import_text(self, *_args):
        extra = self._box_wanted() or self.flex_check.isChecked()
        self.page_state.update(import_text=self.tr_("Import the plate and the box") if extra else "")

    def _restore_values(self, values):
        """Restore settings coming from elsewhere (kept, saved, file).

        Only known keys with the type of their starting value, brought within their limits by `spec.clean` (what
        their field shows).
        """
        if not isinstance(values, dict):
            return
        spec_keys = {item["k"] for item in self.spec.items()}
        for key, default in DEFAULT_SETTINGS.items():
            value = values.get(key)
            if value is None:
                continue
            if isinstance(default, (bool, str)):
                if type(value) is not type(default):
                    continue
            elif not (isinstance(default, (int, float)) and isinstance(value, (int, float))
                      and not isinstance(value, bool)):
                continue
            self.state[key] = self.spec.clean(key, value) if key in spec_keys else value
        if self.state.get("output") not in MODES:
            self.state["output"] = "stencil"
        if self.state.get("style") not in self.spec.presets:
            self.state["style"] = ""

    # -- image

    def open_dialog(self):
        """Ask for an image file and open it."""
        path, _filter = QFileDialog.getOpenFileName(self, self.tr_("Choose an image..."),
                                                    os.path.dirname(self.image_path), IMAGE_FILTER)
        if path:
            self.open_path(path)

    def open_path(self, path, auto_style=True):
        """Open an image file.

        Args:
            path: Image file.
            auto_style: True to choose the stencil style from the image.
        """
        try:
            with open(path, "rb") as f:
                self.load_image(f.read(), os.path.basename(path), auto_style)
        except OSError as error:
            self.page_state.update(ready=False, status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return
        if self.service.session.has_image():
            self.image_path = path

    def load_image(self, data, name, auto_style=True):
        """Load the image of the session: starting frame, style chosen from the image (stencil), preview computed.

        Args:
            data: Content of an image file.
            name: Name of the file.
            auto_style: True to choose the stencil style from the image and show the result.
        """
        try:
            self.service.load_image(data, name)
        except Exception as error:      # unreadable file: message, the page stays usable
            self.page_state.update(ready=False, status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return
        session = self.service.session
        self.source_view.set_image(to_qimage(session.disp_rgb))
        w, h = session.img.size
        self.image_label.setText(f"{name}\n{w} × {h} px")
        self.style_auto.clear()
        if auto_style:                      # new photo: the plate order set by hand belonged to the previous one
            self.state["ml_order"] = ""
            self.column.set_value("ml_order", "")
        if auto_style and self.state.get("output") == "stencil":
            style = guess_style(session.disp_rgb)
            self.style_auto.setText(self.tr_("Style chosen from the image: {s}", s=self.tr_(STYLE_LABELS[style])))
            self.apply_style(style)
        self.stencil_view.clear()
        self.stencil_view.bridges, self.stencil_view.guides = [], {"pts": [], "edges": []}
        self.render_view.clear()
        self._sync_zoom()
        self.history.reset(self._snapshot())
        self._history_buttons()
        if self.tabs.currentIndex() == 0 and auto_style:
            self.tabs.setCurrentIndex(TABS.index("stencil"))      # the result first; the photo one click away
        self.worker.run_now()

    def _no_image(self):
        self.page_state.update(ready=False, status=self.tr_("Choose an image to start."), level="")

    def dragEnterEvent(self, event):
        """Accept the drag of files.

        Args:
            event: Drag event.
        """
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        """Open the first dropped local file.

        Args:
            event: Drop event.
        """
        for url in event.mimeData().urls():
            if url.toLocalFile():
                self.open_path(url.toLocalFile())
                break

    # -- settings

    def _changed(self, key, value, from_view=False):
        """A setting changed (column, buttons, mouse on the photo)."""
        previous_ratio = frame_model.aspect(self.state, self.source_view.iw, self.source_view.ih)
        self.state[key] = value
        if from_view:
            self.column.set_value(key, value)
        if key == "zoom":
            self.source_view.set_frame({**self.source_view.frame(), "w": float(value)})
        elif key == "img_mm" and self.source_view.iw:
            width = frame_model.width_for_image_mm(self.state, self.source_view.iw, self.source_view.ih, value)
            if width > 1 and not self.state.get("free"):     # image smaller than the frame: empty margins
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
        elif key == "ml_invert" and self.state.get("ml_order"):  # otherwise the order set by hand hides the change
            self.state["ml_order"] = ""
            self.column.set_value("ml_order", "")
        if key in FRAME_KEYS and key != "zoom":
            self.source_view.refresh_frame()
        if key == "output" and value == "qr" and not self.service.session.has_image():
            self._blank_image()                         # then the QR code lines, as for the other renderings
        self._sync_zoom()
        self._refresh()
        self.schedule()

    def _fill_custom_size(self, ratio):
        size = float(self.state["size_mm"])
        cw, ch = (size, size / ratio) if ratio >= 1 else (size * ratio, size)
        for key, value in (("custom_w", round(cw, 1)), ("custom_h", round(ch, 1))):
            self.state[key] = value
            self.column.set_value(key, value)

    def apply_style(self, style, mode="stencil"):
        """Apply a style of a rendering (presets of the web page): its settings replace the current ones.

        "Standard" ("") puts back the starting values of the settings that the styles of this rendering change.

        Args:
            style: Name of the preset, or "" for "Standard".
            mode: Rendering the style belongs to.
        """
        if style:
            values = self.spec.presets.get(style, {})
        else:
            names = STENCIL_STYLES if mode == "stencil" else self.spec.presets_for(mode)
            keys = {k for name in names if name for k in self.spec.presets[name]} - {"output"}
            values = {k: DEFAULT_SETTINGS[k] for k in keys if k in DEFAULT_SETTINGS}
        for key, value in values.items():
            self.state[key] = value
            self.column.set_value(key, value)
        self.state["style"] = style
        self.state["output"] = mode
        self.source_view.refresh_frame()
        self._sync_zoom()
        self._refresh()
        self.schedule()

    def _blank_image(self):
        """The QR code needs no photo: a white page, as in the web page."""
        import io
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (1000, 1000), "white").save(buf, "PNG")
        self.load_image(buf.getvalue(), "qr.png", auto_style=False)
        self.image_label.setText(self.tr_("QR code"))

    def _sync_view_controls(self):
        """Rendering and style buttons, material and backlight from `state`, without emitting."""
        for widget, value in ((self.mode_buttons, self.state.get("output")),
                              (self.style_buttons, self.state.get("style", "")),
                              (self.material_combo, self.state.get("material"))):
            blocked = widget.blockSignals(True)
            widget.setCurrentIndex(max(0, widget.findData(value)))
            widget.blockSignals(blocked)
        for buttons in self.mode_styles.values():
            blocked = buttons.blockSignals(True)
            buttons.setCurrentIndex(max(0, buttons.findData(self.state.get("style", ""))))
            buttons.blockSignals(blocked)
        blocked = self.backlight_check.blockSignals(True)
        self.backlight_check.setChecked(bool(self.state.get("backlight")))
        self.backlight_check.blockSignals(blocked)
        blocked = self.light_combo.blockSignals(True)
        self.light_combo.setCurrentIndex(max(0, self.light_combo.findData(self.state.get("lightcolor"))))
        self.light_combo.blockSignals(blocked)

    def _refresh(self):
        """Rows shown according to the rendering, subject tools, legend."""
        mode = self.state.get("output") or "stencil"
        self._sync_view_controls()
        self.column.show_mode(mode, self.state)
        form = self.column.sections["render"].form
        form.setRowVisible(self.style_buttons, mode == "stencil")
        for other, buttons in self.mode_styles.items():
            form.setRowVisible(buttons, other == mode)
        form.setRowVisible(self.style_auto, mode == "stencil" and bool(self.style_auto.text()))
        isolate = bool(self.state.get("isolate"))
        for index, (tool, _label, only) in enumerate(TOOLS):
            self.tool_buttons.button(index).setVisible(isolate or not only)
        if not isolate and self.source_view.tool in ("fg", "bg", "erase"):
            self.tool_buttons.setCurrentIndex(0)
            self.source_view.tool = "move"
        if mode == "layers":                                    # the lightbox is made on a plate, not a stack
            self.column.sections["box"].setVisible(False)
        self._render_tools()
        index = self.render_views.findData("box")
        self.render_views.button(index).setVisible(mode != "layers")
        if mode == "layers" and self.render_views.currentIndex() == index:
            self.render_views.setCurrentIndex(0)
        self._overlay_buttons()
        self._refresh_colors()
        self._import_text()
        self._legend()

    def _render_view_changed(self, _index):
        self._render_tools()
        self.worker.run_now()

    def _render_tools(self):
        """Material, backlight and light colour: only in the views where they show."""
        look = self.render_views.currentData() in LOOK_VIEWS
        by_color = self.state.get("output") == "layers" and self.state.get("ml_sep") == "color"
        self.material_combo.setVisible(look and not by_color)    # each plate then has its own colour
        self.backlight_check.setVisible(look)
        self.light_combo.setVisible(look and bool(self.state.get("backlight")))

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

    # -- frame, subject, face

    def _sync_zoom(self):
        """`zoom` (frame width) and `img_mm` (width of the photo on the plate) from the frame."""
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
        """Subject rectangle drawn: the subject is isolated and the frame fits it (as in the web page)."""
        if box and not self.state.get("isolate"):
            self.state["isolate"] = True
            self.column.set_value("isolate", True)
        if box:
            self.fit_frame_to_box(box)
        self._refresh()
        self.schedule()

    def fit_frame_to_box(self, box):
        """Put the frame on the subject rectangle with an 8 % margin, in the closest usual format outside a circle.

        Args:
            box: Rectangle `{x, y, w, h}` in fractions of the photo.
        """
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
        """"Frame on face", as in the web page: the frame holds the face and the hair."""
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
        """Painted marks: passed to the computation under its lock, then preview run again."""
        with self.service.lock:
            self.service.set_hints(png)
        if self.state.get("isolate"):
            self.schedule()

    # -- undo / redo

    def _snapshot(self):
        view = self.stencil_view
        return snapshot(self.state, self.source_view.frame(), self.source_view.subject_box, view.bridges, view.guides)

    def _commit_history(self):
        if self.service.session.has_image():
            self.history.commit(self._snapshot())
            self._history_buttons()

    def _history_buttons(self):
        self.undo_button.setEnabled(self.history.can_undo())
        self.redo_button.setEnabled(self.history.can_redo())

    def undo(self):
        """Go back one step in the history of settings, frame and drawings."""
        self._restore(self.history.undo(self._snapshot()))

    def redo(self):
        """Redo the last undone step."""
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
            self.stencil_view.bridges = o.get("MB") or []
            self.stencil_view.guides = o.get("GV") or {"pts": [], "edges": []}
            self._sync_zoom()
            self._refresh()
            self.worker.schedule()
        self._history_buttons()

    # -- preview (background)

    def schedule(self, *_args):
        """Ask for a new preview after a short delay, and record the history step."""
        self.worker.schedule()
        self._history_timer.start()

    def _tab_changed(self, _index):
        self.worker.run_now()

    def _view(self):
        return self.render_views.currentData() if TABS[self.tabs.currentIndex()] == "render" else "result"

    def _request(self, work, view):
        s = self.state
        self._seq += 1
        frame = frame_model.request_frame(s, self.source_view.iw, self.source_view.ih, self.source_view.frame())
        params = self.spec.request_params(s)
        params.update({item["k"]: s.get(item["k"], item["def"]) for item in QT_ITEMS})
        bridges = self.stencil_view.bridges if s.get("output") in BRIDGE_MODES else []
        return {"seq": self._seq, "params": params, "frame": frame, "isolate": bool(s.get("isolate")),
                "margin": s.get("margin"), "view": view, "work": work, "moving": self._moving,
                "mbr": bridges, "lpg": self.stencil_view.guides, "lang": get_current_language(),
                "box": self.source_view.subject_box, "quality": self.quality_check.isChecked(),
                "style": {"material": s.get("material"), "backlight": bool(s.get("backlight")),
                          "light": s.get("lightcolor"), "lang": get_current_language()}}

    def _prepare(self):
        """In the interface thread, after the delay: the request, and the computation to run in the thread."""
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
        (self.stencil_view if view == "result" else self.render_view).set_image(image)
        self.last_stats = out.get("stats") or {}
        self._show_stats(self.last_stats)
        self._refresh_colors()
        if work == GESTURE_PX:
            self._refine.start()

    def _refine_preview(self):
        """Gesture preview shown: the same at 1,200 px as soon as the mouse is released."""
        if QApplication.mouseButtons() != Qt.MouseButton.NoButton or self._moving:
            self._refine.start()
        else:
            self.worker.run_now()

    def _busy_shown(self, busy):
        if busy:
            self.page_state.update(status=self.tr_("Computing..."), level="busy")
        else:
            self._show_stats(self.last_stats)

    # -- status, alerts

    def _show_stats(self, stats):
        tr = self.tr_
        warnings, details = stats_message(stats, self.state, self.source_view.subject_box, self.spec.box_messages,
                                          tr, core.VERSION)
        self.stats_label.setText(" · ".join(str(part) for part in details) if stats else "")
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
        """Alerts on the manufacturing quality.

        Dot screen and lines (Details): material between two holes to try on an offcut. Stencil (Solidity): removed
        details (button: keep them with bridges), fragile links (button: widen them), pieces falling out.
        """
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
        """Small details are no longer removed: they are linked by bridges when possible."""
        self._changed("min_island_mm2", 0.0, from_view=True)

    # -- layered relief: eyedropper and plates (taken from feat/stencil)

    def _refresh_colors(self):
        """Eyedropper and plates: only for the layered relief split by colour.

        Redrawn when the picked colours or the palette of the computation change.
        """
        on = self.state.get("output") == "layers" and self.state.get("ml_sep") == "color"
        self.column.sections["details"].form.setRowVisible(self.colors_panel, on)
        panel = self.colors_panel
        if not on:
            if panel.picking:                                  # outside this mode: eyedropper stopped
                self._picker_requested(False, None)
            self._colors_shown = None
            return
        shown = (picks_list(self.state.get("ml_picks")), self.state.get("ml_layers"),
                 self.last_stats.get("ml_palette") or [], self.last_stats.get("ml_order_ids") or [],
                 panel.picking, panel.target)
        if shown != self._colors_shown:
            self._colors_shown = shown
            panel.show_colors(*shown[:4])

    def _picker_requested(self, active, target):
        """Eyedropper on (the photo is shown, a click gives a colour) or off."""
        panel = self.colors_panel
        panel.picking, panel.target = bool(active), target if active else None
        self.source_view.picking = bool(active)
        self.source_view.setCursor(Qt.CursorShape.CrossCursor if active else Qt.CursorShape.OpenHandCursor)
        if active:
            self.tabs.setCurrentIndex(TABS.index("photo"))
            self.page_state.update(status=self.tr_("Click a colour on the photo. Esc to stop."), level="")
        self._refresh_colors()

    def set_picks(self, colors):
        """Set the preferred colours (`setPicks`) and reset the order of the plates.

        Args:
            colors: "#rrggbb" colours; near duplicates are removed and 8 at most are kept.
        """
        self.state["ml_picks"] = ",".join(merge_picks(colors))
        self.state["ml_order"] = ""
        self.column.set_value("ml_picks", self.state["ml_picks"])
        self.column.set_value("ml_order", "")
        self._refresh()
        self.schedule()

    def _color_picked(self, x, y):
        """Eyedropper click: colour added, or plate refined (`pointerdown` in picker mode of the page)."""
        color = pick_color(self.service.session.disp_rgb, x, y)
        if color is None:
            return
        picks, target = picks_list(self.state.get("ml_picks")), self.colors_panel.target
        palette = self.last_stats.get("ml_palette") or []
        if target is not None and palette:
            if len(picks) < 2:
                picks = list(palette)
            picks[max(0, min(target, len(picks) - 1))] = color
            self._picker_requested(False, None)
            self.set_picks(list(dict.fromkeys(picks)))
        elif color not in picks:
            self.set_picks(picks + [color])

    def keyPressEvent(self, event):
        """Escape stops the eyedropper or the drawing (without closing the window).

        Args:
            event: Key event.
        """
        if event.key() == Qt.Key.Key_Escape and (self.colors_panel.picking or self.stencil_view.mode):
            if self.colors_panel.picking:
                self._picker_requested(False, None)
            else:
                self.set_overlay_mode(self.stencil_view.mode)
            return
        super().keyPressEvent(event)

    # -- manual bridges and low poly guides (drawn on the stencil)

    def set_overlay_mode(self, mode):
        """Start manual bridges or guides (`setMode` of the page); the same button stops it.

        Args:
            mode: "bridge" or "guide".
        """
        view = self.stencil_view
        view.mode = None if view.mode == mode else mode
        self._overlay_buttons()
        if view.mode == "bridge":
            self.page_state.update(status=self.tr_("Drag a short line across a cut-out to keep it attached. Drag a "
                                                   "bridge to move it, click it to remove it."), level="")
        elif view.mode == "guide":
            self.page_state.update(status=self.tr_("Click to place a vertex (eye, nose, ear tip), drag to place an "
                                                   "edge. Click a guide to remove it."), level="")
        else:
            self._show_stats(self.last_stats)

    def _overlay_buttons(self):
        """Bridge and guide buttons according to the rendering and what is drawn (`mbSyncUI`)."""
        view, buttons, mode = self.stencil_view, self.overlay_buttons, self.state.get("output")
        bridges_on, lowpoly = mode in BRIDGE_MODES, mode == "lowpoly"
        if (view.mode == "bridge" and not bridges_on) or (view.mode == "guide" and not lowpoly):
            view.mode = None
        view.show_guides = lowpoly
        buttons["bridge"].setChecked(view.mode == "bridge")
        buttons["guide"].setChecked(view.mode == "guide")
        buttons["bridge"].setVisible(bridges_on)
        buttons["guide"].setVisible(lowpoly)
        buttons["clear_bridges"].setVisible(bridges_on and bool(view.bridges))
        buttons["clear_guides"].setVisible(lowpoly and bool(view.guides["pts"] or view.guides["edges"]))
        view.update()

    def _overlay_edited(self):
        self._overlay_buttons()
        self.schedule()

    def clear_bridges(self):
        """Remove every manual bridge."""
        self.stencil_view.bridges = []
        self._overlay_edited()

    def clear_guides(self):
        """Remove every low poly guide."""
        self.stencil_view.guides = {"pts": [], "edges": []}
        self._overlay_edited()

    # -- canvas image

    def open_canvas_image(self):
        """Load the image placed on the canvas of the editor, like the puzzle does: flattened on a white background."""
        picture = self.canvas_picture(CANVAS_PX) if self.canvas_picture else None
        if picture is None or picture.isNull():
            self.page_state.update(status=self.tr_("No image on the canvas."), level="")
            return
        flat = QImage(picture.size(), QImage.Format.Format_RGB32)
        flat.fill(Qt.GlobalColor.white)                       # outside the image (corners of a rotated image): white
        painter = QPainter(flat)
        painter.drawImage(0, 0, picture)
        painter.end()
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        flat.save(buffer, "PNG")
        self.load_image(bytes(buffer.data()), "canvas.png")
        if self.service.session.has_image():
            self.image_path = ""                               # nothing to reopen: the image is not a file
            self.image_label.setText(f"{self.tr_('Canvas image')}\n{flat.width()} × {flat.height()} px")

    # -- lightbox: files saved alone (diffuser as PDF, parts, flexibility test)

    def save_file(self, key):
        """Ask where to save a file of the light box, then write it (see `write_file`).

        Args:
            key: Key of the file in `BOX_FILES`.
        """
        if not self.service.session.has_image():
            self.page_state.update(status=self.tr_("Choose an image to start."), level="")
            return
        _key, label, _what, suffix, file_filter = next(f for f in BOX_FILES if f[0] == key)
        name = os.path.splitext(self.service.session.name or "stencil")[0] + suffix
        path, _filter = QFileDialog.getSaveFileName(self, self.tr_(label),
                                                    os.path.join(os.path.dirname(self.image_path), name), file_filter)
        if path:
            self.write_file(key, path)

    def write_file(self, key, path):
        """Write a file of the light box (parts, flexibility test, diffuser PDF), computed at export resolution.

        Args:
            key: Key of the file in `BOX_FILES`.
            path: File to write.

        Returns:
            True if written, otherwise the reason is shown in the footer.
        """
        what = next(f[2] for f in BOX_FILES if f[0] == key)
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            req = self._request(REST_PX, "result")
            req["what"] = what
            content = self.service.export_result(req).get(key)
            if content:
                with open(path, "wb") as f:
                    f.write(content if isinstance(content, bytes) else content.encode("utf-8"))
        except Exception as error:      # failed computation or write: message in the footer
            self.page_state.update(status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return False
        finally:
            QApplication.restoreOverrideCursor()
        name = os.path.basename(path)
        if not content:
            message = ("No diffuser in this box: tick the diffuser sheet." if key == "diffuser_pdf"
                       else "Nothing to save: the computation gave no file for this box or this test.")
            self.page_state.update(status=self.tr_(message), level="")
            return False
        if key == "diffuser_pdf":
            self.page_state.update(status=self.tr_("Diffuser saved: {name}. Print it at 100 % (no scaling).",
                                                   name=name), level="")
        else:
            self.page_state.update(status=self.tr_("Saved: {name}", name=name), level="")
        return True

    # -- my saved settings

    def _fill_presets(self, select=None):
        self.preset_combo.clear()
        for name in sorted(self.presets.load(), key=str.casefold):
            self.preset_combo.addItem(name, name)
        self.preset_combo.setCurrentIndex(self.preset_combo.findData(select) if select else -1)

    def save_preset(self, name):
        """Save the current settings under a name (without the frame and subject, which belong to the image).

        Args:
            name: Name of the settings; spaces around are removed.

        Returns:
            True if written; False for an empty name or a write error.
        """
        name = name.strip()
        if not name:
            return False
        presets = self.presets.load()
        presets[name] = {k: v for k, v in self.state.items() if k not in self.spec.preset_skip}
        try:
            self.presets.save(presets)
        except OSError as error:        # read-only folder, full disk: message, nothing is lost
            self.page_state.update(status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return False
        self._fill_presets(select=name)
        return True

    def apply_preset(self, name):
        """Apply saved settings (known keys, values of the right type); the frame stays.

        Args:
            name: Name of the saved settings; an unknown one does nothing.
        """
        values = self.presets.load().get(name)
        if not isinstance(values, dict):
            return
        self._restore_values({k: v for k, v in values.items() if k not in self.spec.preset_skip})
        self._show_state()

    def _show_state(self):
        """Settings changed all at once (saved settings, settings file): column, frame and preview follow."""
        for key, value in self.state.items():
            self.column.set_value(key, value)
        self.source_view.refresh_frame()
        self._sync_zoom()
        self._refresh()
        self.schedule()

    def delete_preset(self, name):
        """Delete saved settings.

        Args:
            name: Name of the settings.

        Returns:
            True if deleted; False if unknown or on a write error.
        """
        presets = self.presets.load()
        if presets.pop(name, None) is None:
            return False
        try:
            self.presets.save(presets)
        except OSError as error:
            self.page_state.update(status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return False
        self._fill_presets()
        return True

    def export_presets(self):
        """Ask for a file and write all "My settings" to it."""
        path, _filter = QFileDialog.getSaveFileName(self, self.tr_("Export my settings..."), "laser_presets.json",
                                                    "JSON (*.json)")
        if path:
            self.write_presets(path)

    def write_presets(self, path):
        """Write all "My settings" to a file (`PresetsStore.export_to`).

        Args:
            path: File to write.

        Returns:
            True if written.
        """
        try:
            self.presets.export_to(path)
        except OSError as error:
            self.page_state.update(status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return False
        self.page_state.update(status=self.tr_("Saved: {name}", name=os.path.basename(path)), level="")
        return True

    def import_presets(self):
        """Ask for an exported file and add its settings to "My settings"."""
        path, _filter = QFileDialog.getOpenFileName(self, self.tr_("Import my settings..."), "", "JSON (*.json)")
        if path:
            self.read_presets(path)

    def read_presets(self, path):
        """Add the settings of an exported file to "My settings" (`PresetsStore.import_from`).

        Args:
            path: Exported file.

        Returns:
            True if read, otherwise the footer says why.
        """
        try:
            names = self.presets.import_from(path)
        except PresetsFileError as error:               # another kind of file: which one to open instead
            self.page_state.update(status=self.tr_(str(error)), level="error")
            return False
        except (OSError, ValueError) as error:          # unreadable file: nothing changed
            self.page_state.update(status=self.tr_("Cannot read this file: {msg}", msg=str(error)), level="error")
            return False
        self._fill_presets(select=names[0] if len(names) == 1 else None)
        self.page_state.update(status=self.tr_("Saved: {name}", name=", ".join(names)), level="")
        return True

    # -- settings file (web page format: "Enregistrer les réglages" (Save), "Charger les réglages" (Load))

    def save_settings(self):
        """Ask where to save the settings file, then write it (see `write_settings`)."""
        name = os.path.splitext(self.service.session.name or "stencil")[0] + "_settings.json"
        path, _filter = QFileDialog.getSaveFileName(self, self.tr_("Save settings"),
                                                    os.path.join(os.path.dirname(self.image_path), name),
                                                    "JSON (*.json)")
        if path:
            self.write_settings(path)

    def write_settings(self, path):
        """Write the settings, frame and subject box to a file (`service.write_settings_file`).

        Args:
            path: File to write.

        Returns:
            True if written.
        """
        try:
            write_settings_file(path, self.state, self.source_view.frame(), self.source_view.subject_box,
                                get_current_language())
        except OSError as error:        # read-only folder, full disk: message in the footer
            self.page_state.update(status=self.tr_("Error: {msg}", msg=str(error)), level="error")
            return False
        self.page_state.update(status=self.tr_("Saved: {name}", name=os.path.basename(path)), level="")
        return True

    def load_settings(self):
        """Ask for a settings file and apply it."""
        path, _filter = QFileDialog.getOpenFileName(self, self.tr_("Load settings"), os.path.dirname(self.image_path),
                                                    "JSON (*.json)")
        if path:
            self.open_settings(path)

    def open_settings(self, path):
        """Apply a settings file.

        Args:
            path: Settings file.

        Returns:
            True if applied, otherwise the footer says why (another kind of file, unreadable file) and nothing
            changes.
        """
        try:
            settings = read_settings_file(path)
        except SettingsFileError as error:
            self.page_state.update(status=self.tr_(str(error)), level="error")
            return False
        except (OSError, ValueError) as error:
            self.page_state.update(status=self.tr_("Cannot read this file: {msg}", msg=str(error)), level="error")
            return False
        self._apply_parsed_settings(settings)
        return True

    def apply_settings(self, data):
        """Apply the content of a settings file saved by the web page or by this page.

        Args:
            data: Dictionary already read.

        Returns:
            True if applied, False if `data` is not a settings file.
        """
        try:
            settings = parse_settings(data)
        except SettingsFileError:
            return False
        self._apply_parsed_settings(settings)
        return True

    def _apply_parsed_settings(self, settings):
        """Known settings with values of the right type; frame and subject box only with an image open."""
        self._restore_values(settings["S"])
        if self.service.session.has_image():
            if settings["F"]:
                self.source_view.set_frame(settings["F"])
            if "B" in settings:
                self.source_view.subject_box = settings["B"]
        self._show_state()

    def _ask_save_preset(self):
        current = self.preset_combo.currentData() or ""
        name, ok = QInputDialog.getText(self, self.tr_("Save as..."), self.tr_("Name for these settings:"),
                                        text=current)
        name = name.strip()
        if not ok or not name:
            return
        if name in self.presets.load() and name != current and QMessageBox.question(
                self, self.tr_("Save as..."), self.tr_('Replace the existing settings named "{n}"?', n=name)) \
                != QMessageBox.StandardButton.Yes:
            return
        self.save_preset(name)

    def _ask_delete_preset(self):
        name = self.preset_combo.currentData()
        if name and QMessageBox.question(self, self.tr_("Delete"), self.tr_('Delete the settings "{n}"?', n=name)) \
                == QMessageBox.StandardButton.Yes:
            self.delete_preset(name)
