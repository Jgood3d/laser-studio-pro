"""Header of the window: "LSP" badge, name of the project (editable in place) and what is known about it, then the
steps of the work as buttons, instead of the tab bar.

    header = AppHeader()
    header.name_edited.connect(project.set_name)
    header.save_requested.connect(project.save_as)
    header.set_project("Porte-clés atelier", "/chemin/porte-cles.lsp", 410.0, 400.0)
    header.set_steps([(tab, "Préparer", False), (relief, "Gravure en relief", True), (suivi, "Phecda — 42 %",
                      ENGRAVING)], current=tab)

It is a view: `step_requested(tab)` when a step is clicked, `close_requested(tab)` on its cross (closable tabs:
relief, vectorization, separation, follow of an engraving), `name_edited(name)` when the name is validated (Enter
or leaving the field), then `save_requested` if it is by Enter. As soon as there is more than one engraving tab
(ENGRAVING), they are grouped behind a single "Gravures (N) ▾" (engravings) button whose menu lists them (title
and progress); the same for the tools opened from the Tools menu, under "Outils (N) ▾" (tools); the cross beside
closes the displayed one. MainTabs.bind_header keeps it in agreement with the tabs. `set_emergency_stop(action)`
adds on the right the red emergency stop button (the F9 action), visible as long as the action is enabled. On its
left, the engraver state pill: `set_engraver_badge((kind, percentage, tooltip))` or None to hide it
(controllers/engraver_badge.py), `badge_clicked` on click. On a small screen, `set_app_menus(actions)` shows on
the left of the badge a ☰ button which opens the menus of the window. Between the two, `set_pause_action(action)`
shows "Pause" or "Reprendre" (resume) during engravings (`pause_clicked` on click, controllers/pause_all.py): one
click is enough, whatever the page.
"""
import os

from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import (QButtonGroup, QHBoxLayout, QLabel, QLineEdit, QMenu, QPushButton, QSizePolicy,
                             QToolButton, QVBoxLayout, QWidget)

from laser_studio.i18n import tr
from laser_studio.models import engraver_badge as eb
from laser_studio.models import launch_step as ls
from laser_studio.ui.machine.status.state import STATE_COLORS, UNRESPONSIVE_STATE

# Colour of the dot of each kind of badge: those of the GRBL states of the engraver panel. The text gives the state,
# the colour is only a cue.
BADGE_COLORS = {eb.CONNECTED: STATE_COLORS["Idle"], eb.ENGRAVING: STATE_COLORS["Run"],
                eb.PAUSED: STATE_COLORS["Hold"], eb.ALARM: STATE_COLORS["Alarm"],
                eb.UNRESPONSIVE: STATE_COLORS[UNRESPONSIVE_STATE], eb.RECONNECTING: STATE_COLORS[UNRESPONSIVE_STATE],
                eb.HOMING: STATE_COLORS["Home"], eb.BUSY: STATE_COLORS["Jog"]}

# Maximum width of the title of a closable tab (engraving follow-up, relief…), in pixels.
CLOSABLE_STEP_WIDTH = 190
# "Closable" step of an engraving tab (set_steps): grouped as soon as there is more than one.
ENGRAVING = "engraving"


def badge_text(kind, percent=None):
    """Text of the pill: "En gravure 42 %" (engraving) when the progress is known.

    Args:
        kind: state of the engraver, suffix of a "badge.…" text key.
        percent: progress from 0 to 100, None if unknown.

    Returns:
        The translated text of the pill, with the percentage only while engraving.
    """
    if kind == eb.ENGRAVING and percent is not None:
        return tr("badge.engraving_percent").format(percent=percent)
    return tr(f"badge.{kind}")


def _dot(color):
    pixmap = QPixmap(12, 12)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(color))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(1, 1, 10, 10)
    painter.end()
    return QIcon(pixmap)


class _EmergencyButton(QPushButton):
    """Emergency stop button, never narrower than its size. The theme imposes on buttons a minimum of 44 px, which
    lets the row clip a "Fixed" button; and it gives it its margins afterwards, so the right size is only known
    at polish time: the minimum is readjusted at each change of style or font.
    """

    def event(self, event):
        result = super().event(event)
        if event.type() in (QEvent.Type.Polish, QEvent.Type.StyleChange, QEvent.Type.FontChange):
            self.setMinimumWidth(0)
            self.setMinimumWidth(self.sizeHint().width())
            self.updateGeometry()
        return result


class AppHeader(QWidget):
    """Header of the main window."""

    step_requested = pyqtSignal(object)
    close_requested = pyqtSignal(object)
    name_edited = pyqtSignal(str)
    save_requested = pyqtSignal()      # Enter in the name: save the project under this name
    badge_clicked = pyqtSignal()       # engraver status badge
    pause_clicked = pyqtSignal()       # Pause / Resume button for all engravings

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("app_header")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)      # background of the style sheet
        row = QHBoxLayout(self)
        row.setContentsMargins(12, 8, 12, 8)
        row.setSpacing(10)

        # Small screen: the menus (File, Job, Tools, Help) behind this button, left of the badge, the menu
        # bar collapsed (set_app_menus). Hidden otherwise.
        self.menu_button = QToolButton()
        self.menu_button.setObjectName("header_menu")
        self.menu_button.setText("☰")
        self.menu_button.setToolTip(tr("header.menu_tip"))
        self.menu_button.setAccessibleName(tr("header.menu"))
        self.menu_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.menu_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.menu_button.hide()
        row.addWidget(self.menu_button)

        badge = QLabel("LSP")
        badge.setObjectName("app_badge")
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setToolTip(tr("ui.window_title"))
        row.addWidget(badge)

        names = QVBoxLayout()
        names.setSpacing(0)
        self.name_edit = QLineEdit()
        self.name_edit.setObjectName("project_name")
        self.name_edit.setPlaceholderText(tr("header.untitled"))
        self.name_edit.setToolTip(tr("header.rename_tip"))
        self.name_edit.setFrame(False)
        self.name_edit.editingFinished.connect(self._name_finished)
        self.name_edit.returnPressed.connect(self._name_entered)
        names.addWidget(self.name_edit)
        self.subtitle = QLabel()
        self.subtitle.setObjectName("project_subtitle")
        names.addWidget(self.subtitle)
        row.addLayout(names)

        row.addStretch(1)
        self.steps = QWidget()
        self.steps.setObjectName("step_bar")
        self.steps.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._steps_row = QHBoxLayout(self.steps)
        self._steps_row.setContentsMargins(3, 3, 3, 3)
        self._steps_row.setSpacing(2)
        row.addWidget(self.steps)
        row.addStretch(1)
        self._row = row
        self.engraver_badge = QPushButton()
        self.engraver_badge.setObjectName("engraver_badge")
        self.engraver_badge.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.engraver_badge.clicked.connect(self.badge_clicked)
        # Width of the longest text: the centre steps do not move when the state changes.
        metrics = self.engraver_badge.fontMetrics()
        widest = max(metrics.horizontalAdvance(badge_text(kind, 100)) for kind in eb.KINDS)
        self.engraver_badge.setFixedWidth(widest + 12 + 40)          # dot, button margins
        self.engraver_badge.hide()
        row.addWidget(self.engraver_badge)
        self.pause_button = QPushButton()
        self.pause_button.setObjectName("header_pause")
        self.pause_button.setToolTip(tr("header.pause_tip"))
        self.pause_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)    # Space / Enter stay in the current field
        self.pause_button.clicked.connect(self.pause_clicked)
        self.pause_button.hide()
        row.addWidget(self.pause_button)
        self.emergency_button = None
        self._group = QButtonGroup(self)
        self.buttons = {}                  # tab -> step button
        self.engravings_button = None      # "Gravures (N) ▾" (engravings), if there is more than one engraving tab
        self.tools_button = None           # "Outils (N) ▾" (tools), if more than one tool is open ("Outils" menu)
        self._shown_name = ""

    def set_app_menus(self, menus):
        """Small screen: ☰ button on the left of the badge, which opens the menus `menus` (actions of the menu bar,
        AppMenuBar.fold).

        Args:
            menus: actions of the menus of the menu bar, as returned by AppMenuBar.fold().
        """
        menu = QMenu(self.menu_button)
        menu.addActions(menus)
        self.menu_button.setMenu(menu)
        self.menu_button.show()

    def set_emergency_stop(self, action):
        """Red emergency stop button, on the right: it triggers `action` (F9, the same path as the keyboard, which
        also stops the engravings of the follow tabs), and shows as long as it is enabled (an engraver connected
        or an engraving followed). In the header, which cannot be hidden, unlike the toolbar.

        Args:
            action: emergency stop action, which the button triggers and follows for its visibility.
        """
        button = _EmergencyButton(tr("menu.job.emergency_stop_button"))
        button.setObjectName("header_emergency_stop")
        button.setProperty("role", "danger")              # red in all themes (theme.py)
        button.setToolTip(tr("menu.job.emergency_stop_tip"))
        button.setAccessibleName(tr("menu.job.emergency_stop"))
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)     # Space / Enter stay in the field being typed in
        button.clicked.connect(action.trigger)
        # Always whole, whatever the window width: never clipped by the steps. The Fixed
        # policy is enough (size = sizeHint, theme and font included): a minimum set here with the sizeHint from before
        # the theme would stay too small and let the header crush the button.
        button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        action.changed.connect(lambda: button.setVisible(action.isEnabled()))
        button.setVisible(action.isEnabled())
        self._row.addWidget(button)
        self.emergency_button = button

    def set_pause_action(self, step):
        """"Pause" or "Reprendre" (resume) button on the left of the emergency stop, on all pages, for all
        engravings (controllers/pause_all.py): ls.PAUSE, ls.RESUME, or None (hidden, no running engraving).

        Args:
            step: ls.PAUSE, ls.RESUME, or None to hide the button.
        """
        shown = step in (ls.PAUSE, ls.RESUME)
        self.pause_button.setVisible(shown)
        if shown:
            self.pause_button.setText(tr(f"launch.{step}"))
            self.pause_button.setAccessibleName(tr(f"launch.{step}"))

    def set_engraver_badge(self, badge):
        """Engraver state pill: (kind, percentage or None, tooltip), or None to hide it.

        Args:
            badge: (kind, percent or None, tooltip), or None to hide the pill.
        """
        self.engraver_badge.setVisible(badge is not None)
        if badge is None:
            return
        kind, percent, tooltip = badge
        text = badge_text(kind, percent)
        self.engraver_badge.setText(text)
        self.engraver_badge.setIcon(_dot(BADGE_COLORS[kind]))
        self.engraver_badge.setToolTip(tooltip)
        self.engraver_badge.setAccessibleName(tr("badge.accessible").format(state=text))

    # -- project name

    def set_project(self, name, path, bed_w, bed_h, sheet=""):
        """Name of the project (empty: "Sans titre" (untitled) greyed out); below, its file (`path`, "": not saved
        yet) and the size of the bed in mm.

        Args:
            name: project name, "" for untitled.
            path: project file, "" if not saved yet.
            bed_w: bed width in mm.
            bed_h: bed height in mm.
            sheet: name of the sheet laid on the bed, "" for none.
        """
        self._shown_name = name
        if not self.name_edit.hasFocus():
            self.name_edit.setText(name)
        saved = os.path.basename(path) if path else tr("header.not_saved")
        parts = [saved, *([tr("header.sheet").format(name=sheet)] if sheet else []),
                 tr("header.bed").format(w=bed_w, h=bed_h)]
        self.subtitle.setText(" · ".join(parts))
        self.subtitle.setToolTip(path)

    def _name_finished(self):
        name = self.name_edit.text().strip()
        if name != self._shown_name:
            self._shown_name = name
            self.name_edited.emit(name)

    def _name_entered(self):
        # The name first (returnPressed fires before editingFinished), so that it is proposed in the dialog.
        self._name_finished()
        self.save_requested.emit()

    # -- steps

    def set_steps(self, steps, current):
        """`steps`: (tab, title, closable) of the shown tabs, in order; `current`: the displayed tab. Closable:
        False (step), True, or ENGRAVING (engraving tab).

        Args:
            steps: list of (tab widget, title, closable) of the shown tabs in order, closable being False,
                True or ENGRAVING.
            current: displayed tab widget.
        """
        menu = next((group.menu() for group in (self.engravings_button, self.tools_button)
                     if group is not None and group.menu().isVisible()), None)
        if menu is not None:
            # Menu of an open group: only the titles (progress) change, without closing it under the mouse.
            titles = {tab: title for tab, title, _closable in steps}
            for item in menu.actions():
                if item.data() in titles:
                    item.setText(titles[item.data()])
            return
        for button in self._group.buttons():
            self._group.removeButton(button)
        while self._steps_row.count():
            widget = self._steps_row.takeAt(0).widget()
            if widget is not None:
                widget.hide()              # right away: deleteLater only acts on returning to the event loop
                widget.deleteLater()
        self.buttons = {}
        self.engravings_button = None
        self.tools_button = None
        # More than one open tool ("Outils" menu) or more than one engraving tab: one menu button per kind, so that
        # the header, and the emergency stop with it, fits in the width of a small screen.
        groups = [(key, items) for key, items in (
            ("tools_button", [(tab, title) for tab, title, closable in steps if closable is True]),
            ("engravings_button", [(tab, title) for tab, title, closable in steps if closable == ENGRAVING]))
            if len(items) > 1]
        grouped = {tab for _key, items in groups for tab, _title in items}
        steps = [step for step in steps if step[0] not in grouped]
        for tab, title, closable in steps:
            button = QToolButton()
            button.setObjectName("step_button")
            button.setText(title)
            button.setCheckable(True)
            button.setChecked(tab is current)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(lambda _checked=False, t=tab: self.step_requested.emit(t))
            self._group.addButton(button)
            self.buttons[tab] = button
            if not closable:
                self._steps_row.addWidget(button)
                continue
            # Tab opened from the "Outils" menu: the button and its cross, stuck together.
            cell = QWidget()
            cell_row = QHBoxLayout(cell)
            cell_row.setContentsMargins(0, 0, 0, 0)
            cell_row.setSpacing(0)
            button.setProperty("closable", True)
            # Follow-up tab with the technical port name: elided in the middle (progress, at the end, stays readable),
            # so that the badge, Pause and the emergency stop fit at 1366 px.
            button.setText(button.fontMetrics().elidedText(title, Qt.TextElideMode.ElideMiddle, CLOSABLE_STEP_WIDTH))
            button.setToolTip(title)
            cell_row.addWidget(button)
            close = QToolButton()
            close.setObjectName("step_close")
            close.setText("×")
            close.setToolTip(tr("header.close_step"))
            close.setAccessibleName(f"{tr('header.close_step')} {title}")
            close.clicked.connect(lambda _checked=False, t=tab: self.close_requested.emit(t))
            cell_row.addWidget(close)
            self._steps_row.addWidget(cell)
        for key, items in groups:
            self._add_group(key, items, current)

    def _add_group(self, key, items, current):
        """Several tabs of one kind (`key`: "engravings_button" or "tools_button", the attribute holding the
        button): a single "Gravures (N) ▾" or "Outils (N) ▾" button, whose menu lists them (title, with the
        progress of an engraving) and opens the chosen one; checked when one of them is displayed, with the cross
        which closes it.

        Args:
            key: "engravings_button" or "tools_button", attribute that holds the button.
            items: list of (tab widget, title, closable) of the group.
            current: displayed tab widget.
        """
        button = QToolButton()
        button.setObjectName("step_button")
        button.setProperty("closable", True)
        if key == "tools_button":
            text, tip = tr("header.tools").format(count=len(items)), tr("header.tools_tip")
        else:
            text, tip = tr("header.engravings").format(count=len(items)), tr("header.engravings_tip")
        button.setText(f"{text} ▾")
        button.setToolTip(tip)
        button.setCheckable(True)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        button.setStyleSheet("QToolButton::menu-indicator { image: none; width: 0px; }")    # the text's ▾ is enough
        menu = QMenu(button)
        for tab, title in items:
            item = menu.addAction(title)
            item.setData(tab)
            item.setCheckable(True)
            item.setChecked(tab is current)
            item.triggered.connect(lambda _checked=False, t=tab: self.step_requested.emit(t))
        button.setMenu(menu)
        self._group.addButton(button)
        shown = next(((tab, title) for tab, title in items if tab is current), None)
        button.setChecked(shown is not None)
        setattr(self, key, button)
        for tab, _title in items:
            self.buttons[tab] = button
        cell = QWidget()
        cell_row = QHBoxLayout(cell)
        cell_row.setContentsMargins(0, 0, 0, 0)
        cell_row.setSpacing(0)
        cell_row.addWidget(button)
        if shown is not None:
            close = QToolButton()
            close.setObjectName("step_close")
            close.setText("×")
            close.setToolTip(f"{tr('header.close_step')} {shown[1]}")
            close.setAccessibleName(f"{tr('header.close_step')} {shown[1]}")
            close.clicked.connect(lambda _checked=False, t=shown[0]: self.close_requested.emit(t))
            cell_row.addWidget(close)
        self._steps_row.addWidget(cell)
