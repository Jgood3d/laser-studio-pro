""""2D G-Code preview" tab: drawing of the G-Code preview (model: gcode/preview.py), position of the head and
strokes already engraved during a job.
"""

import math

import pyqtgraph as pg
from PyQt6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QColor, QPainterPath, QPolygonF
from PyQt6.QtWidgets import (
    QCheckBox, QFormLayout, QGraphicsPathItem, QGroupBox, QHBoxLayout, QLabel, QScrollArea, QSplitter,
    QToolBar, QVBoxLayout, QWidget,
)
import numpy as np

from laser_studio.gcode.preview import (
    DEFAULT_PREVIEW_MATERIAL, KIND_LABEL, KIND_LAYER, KIND_MATRIX, KIND_RASTER, KIND_RELIEF, KIND_SVG_CUT, KIND_UNKNOWN,
    PREVIEW_MATERIALS,
    BurnTracker, cut_contours, is_cut_group, is_raster_group,
    material_background_rect, parse_preview_cached, raster_image,
)
from laser_studio.i18n import tr
from laser_studio.ui.app.theme import theme_color
from laser_studio.ui.tabs.preview_2d.job_stats_panel import JobStatsPanel
from laser_studio.ui.utils import palette_icon, zoom_shortcuts
from laser_studio.ui.widgets.side_drawer import SideDrawer

# Écart entre la poignée du séparateur et les cadres de la colonne de droite.
SIDE_PANEL_LEFT_MARGIN = 6
BURN_COLOR = "#ff1a1a"     # traits déjà gravés pendant un job
# Simulation (bouton « Simuler ») : le parcours rejoué en SIMULATION_SECONDS, une image toutes les
# SIMULATION_TICK_MS, quelle que soit la taille du job.
SIMULATION_SECONDS = 15
# Durées proposées (secondes) par le bouton de vitesse : la plus lente laisse le temps de suivre l'ordre de coupe
# (une pièce qui se détache avant la fin des autres contours).
SIMULATION_DURATIONS = (15, 45, 120)
SIMULATION_TICK_MS = 30
RAPID_PEN_COLOR = "#555555"


class _SideScroll(QScrollArea):
    """Right column: it scrolls when height is missing, instead of crushing its frames. Never in width: the room of
    the vertical bar is always counted.
    """

    def __init__(self, panel):
        super().__init__()
        self.setWidget(panel)
        self.setWidgetResizable(True)
        self.setFrameShape(QScrollArea.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.viewport().setProperty("role", "sidebar")    # même fond que la colonne

    def minimumSizeHint(self):
        width = self.widget().minimumSizeHint().width() + self.verticalScrollBar().sizeHint().width()
        return QSize(width, super().minimumSizeHint().height())


class Preview2DTab(QWidget):
    """2D preview of the G-Code, with its options in a floating bar at the top of the plot (options_toolbar). On its
    right, on the other side of an adjustable separator, a narrow column which scrolls: the job position on the
    bed, then the job statistics (job_stats_panel).

    show_gcode() draws the G-Code (read by gcode.preview.parse_preview); set_head_position() places the laser
    head; during a job, the strokes already engraved turn red (set_lines_acked, update_burn, finish_burn). The
    options and the clicks emit signals:

        tab = Preview2DTab(job_position_box)
        tab.show_gcode(gcode, layer_colors={"Découpe": "#ff3b30"})
        tab.display_options_changed.connect(self.redraw_preview)
        tab.plot_clicked.connect(job.apply_matrix_cell)

    The boxes remain directly readable (flip_check, negative_check, hide_rapid_check, optimize_path_check).
    "Optimise the path", in its own "Generation" frame, is bound to the JobPlacement model by the window and
    applies to the next generation, not to the displayed preview.

    `job_position_box`: "Job position on the bed" frame (JobPositionBox), built with the image tab, placed at the
    top of the right column; None (follow-up tab of an engraving): neither this frame nor "Generation".
    """

    # Une option d'affichage a changé (inverser, négatif, déplacements
    # rapides) : l'aperçu est à redessiner.
    display_options_changed = pyqtSignal()
    # Clic sur l'aperçu, en mm dans le repère du lit.
    plot_clicked = pyqtSignal(float, float)
    # Message pour la console (partie de l'aperçu impossible à dessiner).
    log = pyqtSignal(str)

    def __init__(self, job_position_box, parent=None, launch_box=None):
        super().__init__(parent)
        self.job_position_box = job_position_box
        self.launch_box = launch_box        # bloc de lancement (LaunchBox), en tête de la colonne ; None : suivi
        # Suivi de la gravure du G-Code affiché, et son tracé rouge.
        self.burn = BurnTracker()
        self.burn_overlay = None
        # Plateau de la machine (largeur, profondeur en mm), dessiné sous le job (set_bed) ; la vue est cadrée
        # dessus tant qu'aucun G-Code n'est affiché.
        self._bed = None
        self._bed_item = None
        self._showing_gcode = False
        self.job_stats_panel = JobStatsPanel()
        self._create_options()
        self.side_panel = self._side_panel()
        # Comme l'éditeur vectoriel : le graphique, une barre verticale (loupes) contre
        # la colonne de droite (options d'affichage, position du job, statistiques).
        self.zoom_in_action = self._zoom_action("zoom-in", "ui.zoom_in_tip", self.zoom_in)
        self.zoom_out_action = self._zoom_action("zoom-out", "ui.zoom_out_tip", self.zoom_out)
        zoom_shortcuts(self, self.zoom_in, self.zoom_out)
        self.options_toolbar = QToolBar()
        self.options_toolbar.setOrientation(Qt.Orientation.Vertical)
        self.options_toolbar.setIconSize(QSize(20, 20))
        self.options_toolbar.addAction(self.zoom_in_action)
        self.options_toolbar.addAction(self.zoom_out_action)
        # Simulation : rejoue le parcours du laser (traits gravés dans l'ordre du G-Code) avant de lancer.
        play_icon = palette_icon("media-playback-start", self.palette())
        self.simulate_action = QAction(play_icon, tr("preview.simulate_tip"), self)
        self.simulate_action.setCheckable(True)
        self.simulate_action.toggled.connect(self._simulate)
        self.options_toolbar.addSeparator()
        self.options_toolbar.addAction(self.simulate_action)
        self._simulation_seconds = SIMULATION_SECONDS
        self.simulate_speed_action = QAction(self)
        self.simulate_speed_action.triggered.connect(self._cycle_simulation_duration)
        self.options_toolbar.addAction(self.simulate_speed_action)
        self._show_simulation_duration()
        self._simulation_step = 1
        self._simulation_timer = QTimer(self)
        self._simulation_timer.setInterval(SIMULATION_TICK_MS)
        self._simulation_timer.timeout.connect(self._simulation_tick)
        plot_area = QWidget()
        row = QHBoxLayout(plot_area)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(self._plot(), 1)
        row.addWidget(self.options_toolbar)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(plot_area)
        self.side_scroll = _SideScroll(self.side_panel)
        # Graver (pas le suivi d'une gravure) : colonne repliable en tiroir (Ctrl+B), l'aperçu prend la largeur.
        self.side_drawer = SideDrawer(self.side_scroll, "engrave") if job_position_box is not None else None
        self.splitter.addWidget(self.side_drawer or self.side_scroll)
        # Colonne de droite aussi étroite que possible : Qt la ramène à sa
        # largeur minimale. Elle garde sa largeur quand la fenêtre change de
        # taille ; le séparateur reste réglable.
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setSizes([100000, 1])
        layout = QVBoxLayout(self)
        layout.addWidget(self.splitter)

    # -- zoom

    # Facteur d'un clic sur les loupes (ou Ctrl++ / Ctrl+-), comme dans les autres vues.
    BUTTON_ZOOM_STEP = 1.25

    def changeEvent(self, event):
        """Follow a theme change.

        Args:
            event: Qt change event.
        """
        if event.type() == QEvent.Type.PaletteChange:      # thème changé à la volée
            self.plot_widget.setBackground(theme_color("canvas", "#111111"))
            self._label_axes()
            self._color_empty_state()
        super().changeEvent(event)

    def _label_axes(self):
        """Titles of the axes, in the colour of the ticks of the theme (white on themes without a setting)."""
        color = theme_color("canvas_label", "#ffffff").name()
        self.plot_widget.setLabel("bottom", tr("ui.plot_x"), color=color)
        self.plot_widget.setLabel("left", tr("ui.plot_y"), color=color)

    def zoom_in(self):
        """Zoom in."""
        self._zoom(1.0 / self.BUTTON_ZOOM_STEP)

    def zoom_out(self):
        """Zoom out."""
        self._zoom(self.BUTTON_ZOOM_STEP)

    def _zoom(self, scale):
        """Zoom around the middle of the plot (`scale` < 1: closer)."""
        self.plot_widget.getViewBox().scaleBy((scale, scale))

    def _zoom_action(self, icon, tip_key, slot):
        action = QAction(palette_icon(icon, self.palette()), tr(tip_key), self)
        action.setToolTip(tr(tip_key))
        action.triggered.connect(slot)
        return action

    # -- construction

    def _side_panel(self):
        """Launch block, display options, job position on the bed, generation, then job statistics."""
        panel = QWidget()
        panel.setProperty("role", "sidebar")              # panneau latéral (thèmes modernes)
        display = QGroupBox(tr("preview.display_box"))
        form = QFormLayout(display)
        form.addRow(self.material_label, self.material_value)
        for check in (self.flip_check, self.negative_check, self.hide_rapid_check):
            form.addRow(check)
        # Légende de l'aperçu dessiné : ici plutôt que sur le plateau, où elle cachait le dessin et se coupait.
        self.legend_label = QLabel()
        self.legend_label.setWordWrap(True)
        self.legend_label.setVisible(False)
        form.addRow(self.legend_label)
        # « Optimiser le chemin » change le G-Code généré, pas l'affichage : cadre à part.
        generation = QGroupBox(tr("preview.generation_box"))
        QFormLayout(generation).addRow(self.optimize_path_check)
        layout = QVBoxLayout(panel)
        # Marge à gauche : les cadres ne touchent pas la poignée du séparateur.
        layout.setContentsMargins(SIDE_PANEL_LEFT_MARGIN, 0, 0, 0)
        if self.launch_box is not None:
            layout.addWidget(self.launch_box)
        layout.addWidget(display)
        if self.job_position_box is not None:      # None : onglet de suivi d'une gravure, rien à préparer
            layout.addWidget(self.job_position_box)
            layout.addWidget(generation)
        layout.addWidget(self.job_stats_panel)
        layout.addStretch()
        return panel

    def _create_options(self):
        """Options of the preview, shown in the "Display" frame of the right column."""
        self.material_label = QLabel(tr("preview.material_label"))
        # Profil matériau, choisi dans « Préparer » ou « Configurer » : ici, une indication seulement (show_material).
        self._material_look = PREVIEW_MATERIALS[DEFAULT_PREVIEW_MATERIAL]
        self.material_value = QLabel()
        self.material_value.setToolTip(tr("preview.material_tip"))

        self.flip_check = self._option(
            "preview.flip", "preview.flip_tip", checked=False
        )
        # Décochée : aperçu réaliste (brûlure de la matière choisie sur les zones gravées).
        # Cochée, elle inverse zones gravées et non gravées : une gravure de texte en réserve
        # semblait alors inversée.
        self.negative_check = self._option(
            "preview.negative", "preview.negative_tip", checked=False
        )
        self.hide_rapid_check = self._option(
            "preview.hide_rapid", "preview.hide_rapid_tip"
        )
        for check in (
            self.flip_check,
            self.negative_check,
            self.hide_rapid_check,
        ):
            check.stateChanged.connect(self.display_options_changed)
        self.optimize_path_check = self._option(
            "ui.optimize_path", "ui.optimize_path_tip"
        )

    @staticmethod
    def _option(key, tip_key, checked=True):
        check = QCheckBox(tr(key))
        check.setToolTip(tr(tip_key))
        check.setChecked(checked)
        return check

    def _plot(self):
        """Drawing area, with the red dot of the head and the text shown while no G-Code is generated."""
        self.plot_widget = pg.PlotWidget(title=tr("ui.plot_title"))
        self.plot_widget.setBackground(theme_color("canvas", "#111111"))
        self.plot_widget.setAspectLocked(True)
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self._label_axes()
        self.plot_widget.scene().sigMouseClicked.connect(self._on_clicked)

        self.position_marker = pg.ScatterPlotItem(
            size=14,
            pen=pg.mkPen("#ffffff", width=2),
            brush=pg.mkBrush("#ff2d55"),
            symbol="o",
        )
        self.position_marker.setZValue(1000)
        self.plot_widget.addItem(self.position_marker)

        self._add_empty_state()
        return self.plot_widget

    def _add_empty_state(self):
        """Text of the empty bed, removed at the first drawn preview (the legend is in the right column); in the
        middle of the bed (set_bed), away from the axes.
        """
        self.info_text_item = pg.TextItem(anchor=(0.5, 0.5))
        self._color_empty_state()
        self.plot_widget.addItem(self.info_text_item)

    def _color_empty_state(self):
        """Text of the empty bed, in the colour of the canvas texts of the theme (readable in light as in dark)."""
        if not self._showing_gcode:
            color = theme_color("canvas_label", "#cccccc").name()
            self.info_text_item.setHtml(f'<div style="color: {color};">{tr("ui.plot_empty_state")}</div>')

    def set_bed(self, width, height):
        """Bed of the machine (mm): dotted outline, and view framed on it while no G-Code is shown (otherwise axes
        from -1 to 1 without reference).

        Args:
            width: bed width in mm.
            height: bed height in mm.
        """
        self._bed = (width, height)
        self._draw_bed()
        if not self._showing_gcode:
            self.info_text_item.setPos(width / 2, height / 2)
            self.plot_widget.setRange(QRectF(0.0, 0.0, width, height), padding=0.05)

    def _draw_bed(self):
        """(Re)draw the outline of the bed, without it counting in the automatic framing on the job."""
        if self._bed_item is not None:
            self.plot_widget.removeItem(self._bed_item)
            self._bed_item = None
        if self._bed is None:
            return
        width, height = self._bed
        pen = pg.mkPen(color=theme_color("canvas_edge", "#555555"), width=1, style=Qt.PenStyle.DashLine)
        self._bed_item = pg.PlotDataItem([0, width, width, 0, 0], [0, 0, height, height, 0], pen=pen)
        self._bed_item.setZValue(-10)
        self.plot_widget.addItem(self._bed_item, ignoreBounds=True)

    # -- événements

    def _on_clicked(self, event):
        """Convert the click position to mm, in the bed reference."""
        view_box = self.plot_widget.getPlotItem().vb
        pos = view_box.mapSceneToView(event.scenePos())
        self.plot_clicked.emit(pos.x(), pos.y())

    # -- options d'affichage

    def material_preset(self):
        """Colours of the displayed material: {"material_rgb", "burn_rgb"} (background, burn).

        Returns:
            Dictionary with "material_rgb" and "burn_rgb".
        """
        return self._material_look

    def show_material(self, name, look):
        """Show the material profile `name` and redraw the preview with its colours `look`
        (controllers/materials.material_look), if it changes.

        Args:
            name: name of the material profile.
            look: its colours, as given by controllers/materials.material_look.
        """
        if (name, look) == (self.material_value.text(), self._material_look):
            return
        self.material_value.setText(name)
        self._material_look = look
        self.display_options_changed.emit()

    def _negative(self):
        return self.negative_check.isChecked()

    # -- position de la tête

    def set_head_position(self, x, y):
        """Place the red dot of the head (work position: LaserUSBController.update_last_status removes the G92/G54
        offset from a machine position; visual follow-up mark, not a precision measure). Unknown position (NaN):
        the dot disappears. Ignored during a simulation, which moves the dot.

        Args:
            x: work X in mm, NaN if unknown.
            y: work Y in mm.
        """
        if self._simulation_timer.isActive():
            return
        if math.isnan(x):
            self.clear_head_position()
            return
        self.position_marker.setData([x], [y])

    def clear_head_position(self):
        """No more known position (engraver disconnected): the dot disappears."""
        self.position_marker.setData([], [])

    # -- suivi de la gravure en direct

    def _simulate(self, running):
        """"Simulate" button: replays the engraved strokes in the order of the G-Code, in SIMULATION_SECONDS, on the
        red path of the engraving follow-up, the head following the current stroke. Unticked: stop.

        Args:
            running: True to start the simulation, False to stop it.
        """
        if not running:
            self._simulation_timer.stop()
            return
        count = len(self.burn.segments)
        if self.burn_overlay is None or not count:
            self.simulate_action.setChecked(False)
            return
        self.burn.reset()
        self._simulation_step = self._steps_per_tick(count)
        self._simulation_timer.start()

    def _steps_per_tick(self, count):
        """Strokes replayed at each frame so that `count` strokes last `_simulation_seconds`; at least 1."""
        return max(1, count * SIMULATION_TICK_MS // (self._simulation_seconds * 1000))

    def _cycle_simulation_duration(self):
        """Duration button: go to the next duration (SIMULATION_DURATIONS), also during the simulation."""
        durations = SIMULATION_DURATIONS
        index = durations.index(self._simulation_seconds) if self._simulation_seconds in durations else -1
        self._simulation_seconds = durations[(index + 1) % len(durations)]
        self._show_simulation_duration()
        if self._simulation_timer.isActive():
            self._simulation_step = self._steps_per_tick(len(self.burn.segments))

    def _show_simulation_duration(self):
        self.simulate_speed_action.setText(f"{self._simulation_seconds} s")
        self.simulate_speed_action.setToolTip(tr("preview.simulate_speed_tip").format(seconds=self._simulation_seconds))

    def _simulation_tick(self):
        burn = self.burn
        burn.done = min(len(burn.segments), burn.done + self._simulation_step)
        x, y = burn.segments[burn.done - 1, 2:4]
        self.position_marker.setData([x], [y])
        self._draw_burn()
        if burn.done >= len(burn.segments):
            self.simulate_action.setChecked(False)

    def stop_simulation(self):
        """Stop the simulation (new G-Code, real engraving starting)."""
        self.simulate_action.setChecked(False)

    def reset_burn(self):
        """New job on the displayed G-Code: nothing is engraved any more."""
        self.stop_simulation()
        if self.burn_overlay is None:
            return
        self.burn.reset()
        self.burn_overlay.setData([], [])

    def set_lines_acked(self, acked):
        """Lines accepted by GRBL so far (GCodeStreamerThread.lines_acked).

        Args:
            acked: number of lines accepted by GRBL.
        """
        self.burn.lines_acked = acked

    def update_burn(self, x, y):
        """Advance the red path according to the head position.

        Args:
            x: head X in mm.
            y: head Y in mm.
        """
        if self.burn_overlay is not None and self.burn.update(x, y):
            self._draw_burn()

    def finish_burn(self, clean_finish):
        """End of the job: everything is red if it ended normally, otherwise the path shows how far the engraving
        went.

        Args:
            clean_finish: True if the job ended normally.
        """
        if self.burn_overlay is not None and self.burn.finish(clean_finish):
            self._draw_burn()

    def _draw_burn(self):
        xs, ys = self.burn.points()
        self.burn_overlay.setData(xs, ys, connect="finite")

    # -- dessin de l'aperçu

    def clear_gcode(self):
        """No more G-Code ("New", opened project): the empty bed, as at startup."""
        self.show_gcode("")
        self.plot_widget.removeItem(self.info_text_item)
        self.legend_label.setVisible(False)
        self._showing_gcode = False
        self._add_empty_state()
        if self._bed is not None:
            self.set_bed(*self._bed)

    def show_gcode(self, gcode_text, layer_colors=None, matrix_engrave=False):
        """Draw the G-Code. `layer_colors`: colour of each layer, by name; `matrix_engrave`: a test matrix is in
        engraving mode (shown as an image, otherwise as strokes).

        Args:
            gcode_text: G-Code to draw.
            layer_colors: dictionary {layer name: colour}, or None.
            matrix_engrave: True for a test matrix in engraving mode.
        """
        self.stop_simulation()
        plot = self.plot_widget
        plot.clear()
        self._bed_item = None                          # retiré par clear() : redessiné ci-dessous
        self._showing_gcode = True
        self._draw_bed()
        preview = parse_preview_cached(gcode_text, layer_colors)
        raster_keys = {g.key for g in preview.groups if is_raster_group(g, matrix_engrave)}
        raster_groups = [g for g in preview.groups if g.key in raster_keys]

        self.legend_label.setText(self._legend(preview, raster_keys))
        self.legend_label.setVisible(True)
        # plot.clear() a aussi retiré le point de la tête : on le remet, sans
        # qu'il compte dans le cadrage automatique de la vue.
        plot.addItem(self.position_marker, ignoreBounds=True)
        self.burn = BurnTracker(preview.burn_line_idx, preview.burn_segments)
        self.burn_overlay = pg.PlotDataItem(pen=pg.mkPen(color=BURN_COLOR, width=2.2), connect="finite")
        self.burn_overlay.setZValue(900)                # au-dessus des tracés, sous le point de la tête
        plot.addItem(self.burn_overlay, ignoreBounds=True)

        # Fond de matière : à l'intérieur des découpes (la pièce telle qu'elle sortira), les
        # zones non gravées de la gravure restant alors transparentes ; sans découpe, sous tout
        # le job. En négatif, toujours sous tout le job (vue inversée, opaque).
        material_inside_cut = False
        if raster_groups:
            if not self._negative():
                cut_segments = [(g.xs, g.ys) for g in preview.groups if is_cut_group(g)]
                material_inside_cut = self._draw_material_inside_cut(cut_segments)
            if not material_inside_cut:
                self._draw_material_background(raster_groups, preview.groups)

        for group in raster_groups:
            self._draw_raster(group, material_inside_cut)

        hide_rapid = self.hide_rapid_check.isChecked()
        rapid_pen = pg.mkPen(color=RAPID_PEN_COLOR, width=1, style=Qt.PenStyle.DotLine)
        if len(preview.rapid[0]) and not hide_rapid:
            plot.plot(*preview.rapid, pen=rapid_pen, connect="finite")
        if len(preview.travel[0]) and not hide_rapid:
            # G1 à puissance nulle : un déplacement, pas de la gravure — même style que le G0.
            plot.plot(*preview.travel, pen=rapid_pen, connect="finite")
        if len(preview.overscan[0]):
            # Sur une matrice de test tramée, des centaines de lignes de surbalayage se
            # superposent en barres rouges pleines qui cachent les bords des cases :
            # on les affiche plus fines et translucides pour garder l'image lisible.
            matrix_as_image = any(g.kind == KIND_MATRIX for g in raster_groups)
            ov_pen = (pg.mkPen(color=(255, 51, 85, 80), width=1, style=Qt.PenStyle.DashLine)
                      if matrix_as_image
                      else pg.mkPen(color="#ff3355", width=2, style=Qt.PenStyle.DashLine))
            plot.plot(*preview.overscan, pen=ov_pen, connect="finite")
        for group in preview.groups:
            if group.key not in raster_keys:
                plot.plot(group.xs, group.ys, pen=pg.mkPen(color=group.color, width=1.8), connect="finite")

        plot.enableAutoRange()
        plot.autoRange()

    @staticmethod
    def _group_label(group):
        if group.kind == KIND_RASTER:
            return tr("gen.legend_raster")
        if group.kind == KIND_RELIEF:
            return tr("gen.legend_relief")
        if group.kind == KIND_MATRIX:
            return tr("gen.legend_test_matrix")
        if group.kind == KIND_LABEL:
            return tr("gen.legend_matrix_labels")
        if group.kind == KIND_SVG_CUT:
            return tr("gen.legend_svg_cut")
        if group.kind == KIND_LAYER:
            return tr("gen.legend_layer").format(name=group.name)
        return tr("gen.legend_unknown")

    def _legend(self, preview, raster_keys):
        """Legend: moves, overscan, engraved strokes, then each group."""
        rows = (
            f'<div><span style="color:#888888">■</span> '
            f'{tr("gen.legend_g0").format(n=len(preview.rapid[0]) // 3)}</div>'
            f'<div><span style="color:#ff3355">■</span> '
            f'{tr("gen.legend_overscan").format(n=len(preview.overscan[0]) // 3)}</div>'
            f'<div><span style="color:{BURN_COLOR}">■</span> {tr("gen.legend_burned")}</div>'
        )
        if len(preview.travel[0]):
            rows += (f'<div><span style="color:#888888">■</span> '
                     f'{tr("gen.legend_g1_travel").format(n=len(preview.travel[0]) // 3)}</div>')
        # Pastille des images = couleurs du preset matière (fond + brûlure).
        preset = self.material_preset()
        mat_hex = "#{:02x}{:02x}{:02x}".format(*preset["material_rgb"])
        burn_hex = "#{:02x}{:02x}{:02x}".format(*preset["burn_rgb"])
        raster_swatch = f'<span style="color:{burn_hex}; background-color:{mat_hex}">■</span>'
        for group in preview.groups:
            label = self._group_label(group)
            n_segs = len(group.xs) // 3
            if group.key in raster_keys:
                swatch = (raster_swatch if group.kind in (KIND_RASTER, KIND_RELIEF, KIND_MATRIX, KIND_UNKNOWN)
                          else f'<span style="color:{group.color}">■</span>')
                rows += f'<div>{swatch} {tr("gen.legend_layer_raster_note").format(label=label, n=n_segs)}</div>'
            else:
                rows += (f'<div><span style="color:{group.color}">■</span> '
                         f'{tr("gen.legend_layer_segments").format(label=label, n=n_segs)}</div>')
        return rows

    def _draw_material_inside_cut(self, cut_segments):
        """Material inside the cuts only (the holes stay empty), like the part which will come out of the machine.
        False if there is no closed cut contour.

        Args:
            cut_segments: cutting strokes of the G-Code.

        Returns:
            True if closed contours were filled, False if there is none.
        """
        contours = cut_contours(cut_segments)
        if not contours:
            return False
        path = QPainterPath()
        path.setFillRule(Qt.FillRule.OddEvenFill)       # contour plein, trous vides
        for chain in contours:
            path.addPolygon(QPolygonF([QPointF(x, y) for x, y in chain]))
            path.closeSubpath()
        item = QGraphicsPathItem(path)
        item.setBrush(QColor(*self.material_preset()["material_rgb"]))
        item.setPen(pg.mkPen(None))
        item.setZValue(-60)                             # sous la gravure (-50)
        self.plot_widget.addItem(item)
        return True

    def _draw_material_background(self, raster_groups, groups):
        """Background of the colour of the material under the whole job, plus a margin. In negative, the colour of
        the areas not engraved (that of the burn).

        Args:
            raster_groups: groups drawn as images.
            groups: all the groups of the preview.
        """
        rect = material_background_rect([g.strokes for g in raster_groups], [(g.xs, g.ys) for g in groups])
        if rect is None:
            return
        preset = self.material_preset()
        rgb = preset["burn_rgb"] if self._negative() else preset["material_rgb"]
        background = pg.ImageItem(np.array([[rgb]], dtype=np.uint8))
        background.setLevels([0, 255])
        background.setRect(QRectF(*rect))
        background.setZValue(-60)                       # sous la gravure (-50)
        self.plot_widget.addItem(background)

    def _draw_raster(self, group, transparent_unburned):
        """Rebuilt image of the engraving of a group, under the paths."""
        try:
            preset = self.material_preset()
            # Image, matrice de test et G-Code importé sans repère : couleur de brûlure de la
            # matière ; un calque : teinté de sa couleur.
            if group.kind in (KIND_RASTER, KIND_RELIEF, KIND_MATRIX, KIND_UNKNOWN):
                burn_rgb = preset["burn_rgb"]
            else:
                burn_rgb = pg.mkColor(group.color).getRgb()[:3]
            # Matrice de test : faibles puissances relevées pour que chaque case reste visible.
            gamma = 0.5 if group.kind == KIND_MATRIX else 1.0
            result = raster_image(group.strokes, preset["material_rgb"], burn_rgb, gamma=gamma,
                                  negative=self._negative(), transparent_unburned=transparent_unburned,
                                  flip=self.flip_check.isChecked(), stacked=group.kind == KIND_RELIEF)
            if result is None:
                return
            pixels, rect = result
            image_item = pg.ImageItem(pixels)
            # Rendus déjà à l'échelle 0-255 : pas d'étirement automatique du contraste.
            image_item.setLevels([0, 255])
            image_item.setRect(QRectF(*rect))
            image_item.setZValue(-50)
            # Vue d'ensemble : pyqtgraph moyenne les pixels au lieu d'en prendre un sur N
            # (sinon un tramage fin devient un bruit gris illisible tant qu'on n'a pas zoomé).
            image_item.setAutoDownsample(True)
            self.plot_widget.addItem(image_item)
        except Exception as e:
            self.log.emit(f"; Aperçu image raster indisponible : {e}")
