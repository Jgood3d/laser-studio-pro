"""Panneau des actions de job : cadrage, centre de la gravure, zéro, aller au zéro, répétition, puis les macros de
l'utilisateur."""

from PyQt6.QtCore import QPointF, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QPen, QPolygonF
from PyQt6.QtWidgets import QGridLayout, QGroupBox, QPushButton, QStyle, QWidget

from laser_studio.models import machine_state as ms

from laser_studio.i18n import tr
from laser_studio.ui.utils import painted_icon, themed_icon, tool_button


class JobActionsPanel(QGroupBox):
    """Actions sur le job courant, à droite du panneau de pilotage.

    Comme JogControlPanel, il ne pilote pas la machine : chaque bouton émet
    un signal, auquel la fenêtre (plus tard un contrôleur) s'abonne.

        panel = JobActionsPanel()
        panel.frame_requested.connect(engraver.frame)

    Les boutons sont construits à partir d'une liste d'actions (voir
    _actions). Dessous, un bouton par macro de l'utilisateur (set_macros) :
    un clic émet macro_requested(rang) ; le bouton « Macros… » émet
    manage_macros_requested.
    """

    frame_requested = pyqtSignal()
    frame_contour_requested = pyqtSignal()
    point_center_requested = pyqtSignal()
    set_work_zero_requested = pyqtSignal()
    go_to_work_zero_requested = pyqtSignal()
    repeat_job_requested = pyqtSignal()
    resume_job_requested = pyqtSignal()
    macro_requested = pyqtSignal(int)
    manage_macros_requested = pyqtSignal()

    # Boutons de macros par ligne, et leur largeur maximale (px).
    MACRO_COLUMNS = 2
    # Boutons d'action par rangée : deux rangées étroites plutôt qu'une large qui tronquerait le cadre Connexion.
    ACTION_COLUMNS = 4
    MACRO_BUTTON_MAX_WIDTH = 140

    def __init__(self, parent=None):
        super().__init__(tr("ui.job_actions_box"), parent)
        self.buttons = {}
        self._can_send = True
        self._repeat_allowed = False
        self._resume_allowed = False
        self._can_resume = True
        grid = QGridLayout(self)
        grid.setSpacing(4)
        for position, (name, icon, key, signal) in enumerate(self._actions()):
            button = tool_button(icon, tr(key))
            button.clicked.connect(signal)
            self.buttons[name] = button
            grid.addWidget(button, position // self.ACTION_COLUMNS, position % self.ACTION_COLUMNS)
        manage = tool_button(themed_icon(self, QIcon.ThemeIcon.DocumentProperties,
                                         QStyle.StandardPixmap.SP_FileDialogDetailedView), tr("macros.manage_tip"))
        manage.clicked.connect(self.manage_macros_requested)
        position = len(self.buttons)
        self.buttons["macros"] = manage
        grid.addWidget(manage, position // self.ACTION_COLUMNS, position % self.ACTION_COLUMNS)
        rows = position // self.ACTION_COLUMNS + 1
        # Macros de l'utilisateur sous les actions, puis place libre.
        self.macro_area = QWidget()
        self._macro_grid = QGridLayout(self.macro_area)
        self._macro_grid.setContentsMargins(0, 0, 0, 0)
        self._macro_grid.setSpacing(4)
        self.macro_buttons = []
        grid.addWidget(self.macro_area, rows, 0, 1, self.ACTION_COLUMNS)
        grid.setRowStretch(rows + 1, 1)
        # Rien à répéter tant qu'aucun job n'a été envoyé.
        self.set_repeat_enabled(False)

    # -- état reçu de la fenêtre / du contrôleur

    def set_allowed(self, can):
        """`can(action)` (MachineConnection.can) : cadrage et zéros (ms.JOG), macros (ms.MACRO), « Répéter »
        (ms.SEND_JOB, une fois un job envoyé). Le bouton « Macros… » reste toujours actif : on prépare ses
        macros sans graveur branché."""
        for name, button in self.buttons.items():
            if name not in ("macros", "repeat", "resume"):
                button.setEnabled(can(ms.JOG))
        self.macro_area.setEnabled(can(ms.MACRO))
        self._can_send = can(ms.SEND_JOB)
        # « Reprendre » reste cliquable en alarme (cas normal après un arrêt d'urgence) : le clic explique qu'il faut
        # d'abord un homing ou un déverrouillage, au lieu d'un bouton grisé sans raison visible.
        self._can_resume = self._can_send or can(ms.UNLOCK)
        self._update_repeat()

    def set_repeat_enabled(self, enabled):
        """Active « Répéter le dernier job » une fois un job envoyé (si un job peut partir)."""
        self._repeat_allowed = enabled
        self._update_repeat()

    def set_resume_enabled(self, enabled):
        """Active « Reprendre » quand un job s'est arrêté avant la fin (si un job peut partir)."""
        self._resume_allowed = enabled
        self._update_repeat()

    def _update_repeat(self):
        self.buttons["repeat"].setEnabled(self._can_send and self._repeat_allowed)
        self.buttons["resume"].setEnabled(self._can_resume and self._resume_allowed)

    def set_macros(self, entries):
        """Boutons des macros : `entries` = (rang, nom, infobulle, allume le laser). Le rang est renvoyé par
        macro_requested. Une macro qui allume le laser est marquée d'un ⚠ ."""
        for button in self.macro_buttons:
            self._macro_grid.removeWidget(button)
            button.deleteLater()
        self.macro_buttons = []
        for position, (index, name, tooltip, laser) in enumerate(entries):
            label = ("⚠ " if laser else "") + name
            button = QPushButton()
            # Nom long : coupé (« … ») pour ne pas élargir le panneau ; le nom entier est dans l'infobulle.
            button.setMaximumWidth(self.MACRO_BUTTON_MAX_WIDTH)
            button.setText(button.fontMetrics().elidedText(label, Qt.TextElideMode.ElideRight,
                                                           self.MACRO_BUTTON_MAX_WIDTH - 16))
            button.setToolTip(f"{name}\n{tooltip}" if tooltip and tooltip != name else name)
            if laser:
                button.setToolTip(button.toolTip() + "\n" + tr("macros.laser_tip"))
            button.clicked.connect(lambda _checked=False, i=index: self.macro_requested.emit(i))
            self._macro_grid.addWidget(button, position // self.MACRO_COLUMNS, position % self.MACRO_COLUMNS)
            self.macro_buttons.append(button)
        self.macro_area.setVisible(bool(entries))

    # -- construction

    def _actions(self):
        """Liste des actions : (nom, icône, clé de l'infobulle, signal)."""
        return (
            ("frame", self._frame_icon(), "ui.frame", self.frame_requested),
            ("frame_contour", self._frame_contour_icon(), "ui.frame_contour", self.frame_contour_requested),
            (
                "set_work_zero",
                self._crosshair_icon(),
                "ui.zero_work",
                self.set_work_zero_requested,
            ),
            (
                "go_to_work_zero",
                self._crosshair_icon(with_arrow=True),
                "ui.go_zero",
                self.go_to_work_zero_requested,
            ),
            # 2e rangée (ACTION_COLUMNS = 4) : la 1re garde les cadrages et l'origine.
            ("point_center", self._point_center_icon(), "ui.point_center", self.point_center_requested),
            (
                "repeat",
                themed_icon(
                    self,
                    QIcon.ThemeIcon.MediaPlaylistRepeat,
                    QStyle.StandardPixmap.SP_BrowserReload,
                ),
                "ui.repeat_last_job",
                self.repeat_job_requested,
            ),
            (
                "resume",
                themed_icon(
                    self,
                    QIcon.ThemeIcon.MediaSeekForward,
                    QStyle.StandardPixmap.SP_MediaSeekForward,
                ),
                "ui.resume_job",
                self.resume_job_requested,
            ),
        )

    # -- icônes

    def _frame_icon(self):
        """Cadrage : rectangle en pointillés avec ses quatre coins marqués."""

        def draw(painter, color):
            painter.setPen(QPen(color, 2, Qt.PenStyle.DashLine))
            painter.drawRect(6, 6, 20, 20)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            for x, y in ((3, 3), (23, 3), (3, 23), (23, 23)):
                painter.drawRect(x, y, 6, 6)

        return painted_icon(self.palette(), draw)

    def _frame_contour_icon(self):
        """Cadrage au plus près : contour en pointillés d'une forme en L, qui suit son creux."""

        def draw(painter, color):
            painter.setPen(QPen(color, 2, Qt.PenStyle.DashLine))
            painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in
                                           ((5, 5), (17, 5), (17, 15), (27, 15), (27, 27), (5, 27))]))

        return painted_icon(self.palette(), draw)

    def _point_center_icon(self):
        """Centre de la gravure : un point blanc au milieu d'un rond (cerné, visible sur un thème clair)."""

        def draw(painter, color):
            painter.setPen(QPen(color, 2))
            painter.drawEllipse(QPointF(16, 16), 12, 12)
            painter.setPen(QPen(color, 1.5))
            painter.setBrush(QColor("white"))
            painter.drawEllipse(QPointF(16, 16), 4.5, 4.5)

        return painted_icon(self.palette(), draw)

    def _crosshair_icon(self, with_arrow=False):
        """Origine de travail : viseur.

        `with_arrow` : petite flèche qui y va (« Go zéro »).
        """

        def draw(painter, color):
            painter.setPen(QPen(color, 2))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            center = 20 if with_arrow else 16
            painter.drawEllipse(QPointF(center, center), 7, 7)
            painter.drawLine(
                QPointF(center - 11, center), QPointF(center + 11, center)
            )
            painter.drawLine(
                QPointF(center, center - 11), QPointF(center, center + 11)
            )
            if with_arrow:
                painter.drawLine(QPointF(2, 2), QPointF(11, 11))
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawPolygon(
                    QPolygonF(
                        [QPointF(13, 13), QPointF(5, 11), QPointF(11, 5)]
                    )
                )

        return painted_icon(self.palette(), draw)
