"""Panneau machine sous les onglets : G-Code envoyé, connexion, pilotage,
actions de job."""

from PyQt6.QtGui import QFont, QFontMetrics
from PyQt6.QtWidgets import QHBoxLayout, QProgressBar, QSizePolicy, QVBoxLayout, QWidget

from laser_studio.i18n import tr
from laser_studio.models import machine_state as ms
from laser_studio.ui.machine.connection import ConnectionPanel
from laser_studio.ui.machine.controls import JogControlPanel
from laser_studio.ui.machine.job_actions import JobActionsPanel
from laser_studio.ui.machine.sent_gcode import SentGcodeLog


class MachinePanel(QWidget):
    """Assemble les panneaux de la machine, sous les onglets.

    Une rangée de quatre cadres (G-Code envoyé, connexion, pilotage,
    actions de job), puis la progression de la gravure. La position du job
    sur le plateau est dans l'onglet « Visualisation 2D G-Code ». L'état GRBL et la
    console directe sont dans le cadre « Connexion », la position X / Y / Z
    en bas du pilotage.

    Il ne pilote pas la machine : chaque sous-panneau émet ses signaux,
    auxquels la fenêtre (plus tard un contrôleur) s'abonne directement :

        panel = MachinePanel(ports_model, max_speed=6000)
        panel.connection_panel.connect_requested.connect(engraver.toggle_connection)
        panel.connection_panel.unlock_requested.connect(engraver.unlock)
        panel.jog_panel.jog_requested.connect(engraver.jog)
        panel.set_machine_state(False, connection.can)
        panel.set_status("Idle", 12.5, 30.0, 0.0)
        panel.sent_gcode_log.append_lines(["G21"])

    `ports_model` : modèle de la liste des ports, partagé avec la page des
    matériaux.
    """

    def __init__(self, ports_model, max_speed, parent=None):
        super().__init__(parent)
        self.sent_gcode_log = SentGcodeLog()
        self.connection_panel = ConnectionPanel(ports_model)
        self.jog_panel = JogControlPanel(max_speed)
        self.job_actions_panel = JobActionsPanel()
        self.progress_bar = self._progress_bar()
        self.progress_bar.setVisible(False)          # affichée pendant un envoi seulement (JobDisplay)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(self._machine_row())
        layout.addWidget(self.progress_bar)
        # Place libre en bas, pas dans les cadres
        layout.addStretch()

    # -- état reçu de la fenêtre / du contrôleur

    def set_machine_state(self, connected, can):
        """Boutons actifs d'après l'état du graveur : `can(action)` (MachineConnection.can, table de
        models/machine_state.py). Le bouton de connexion affiche « Connecter » ou « Déconnecter » selon
        `connected` ; le suivi du G-Code envoyé reste lisible.
        """
        self.connection_panel.set_connected(connected)
        self.connection_panel.connect_button.setEnabled(can(ms.CONNECT) or can(ms.DISCONNECT))
        self.connection_panel.console.set_connected(can(ms.CONSOLE))
        self.jog_panel.set_allowed(can)
        self.job_actions_panel.set_allowed(can)

    def set_status(self, state, x=0.0, y=0.0, z=0.0):
        """État GRBL (cadre Connexion) et position en mm (sous le pilotage).

        `state` à None (graveur déconnecté) : plus d'état ni de position
        connus, des tirets s'affichent.
        """
        self.connection_panel.set_state(state)
        self.jog_panel.set_position(None if state is None else x, y, z)

    # -- construction

    def _machine_row(self):
        """Quatre cadres côte à côte.

        G-Code envoyé à gauche, puis la connexion, le pilotage et les
        actions de job. Le pilotage et les actions gardent leur taille
        naturelle (leurs boutons ne grandissent pas) ; la place libre est
        partagée entre le G-Code envoyé et la connexion (champ de la
        console directe).
        """
        # Pas la connexion : toujours plus large que son titre, et sa largeur minimale suit le texte du bouton.
        for box in (self.sent_gcode_log, self.jog_panel, self.job_actions_panel):
            self._fit_box_width(box)
        # Sans facteur d'étirement : fenêtre étroite, la connexion garde d'abord sa taille naturelle (port lisible,
        # bouton entier) et le G-Code envoyé se contente du reste.
        expanding, preferred = QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred
        self.sent_gcode_log.setSizePolicy(expanding, preferred)
        self.sent_gcode_log.text_edit.setSizePolicy(QSizePolicy.Policy.Ignored, expanding)
        self.connection_panel.setSizePolicy(expanding, preferred)
        self.jog_panel.setSizePolicy(QSizePolicy.Policy.Maximum, preferred)
        self.job_actions_panel.setSizePolicy(QSizePolicy.Policy.Maximum, preferred)
        machine_row = QHBoxLayout()
        machine_row.addWidget(self.sent_gcode_log)
        machine_row.addWidget(self.connection_panel)
        machine_row.addWidget(self.jog_panel)
        machine_row.addWidget(self.job_actions_panel)
        return machine_row

    @staticmethod
    def _progress_bar():
        """Progression de la gravure en cours, ex. « Gravure : 42% ».

        La fenêtre la fait avancer au fil des lignes de G-Code acquittées par
        le graveur ; elle reste à 100 % une fois le job terminé.
        """
        bar = QProgressBar()
        # %p : pourcentage, remplacé par Qt.
        bar.setFormat(tr("ui.burn_progress").format(pct="%p"))
        bar.setValue(0)
        return bar

    @staticmethod
    def _fit_box_width(box, content_px=0):
        """Largeur minimale d'un cadre : son titre en entier, au moins.

        `content_px` : largeur demandée par le contenu. Le thème met les
        titres de cadre en gras et les décale (marge gauche + marges
        internes), ce que Qt ne compte pas dans la taille minimale du cadre :
        sans cette largeur, un cadre étroit voit son titre coupé à droite.
        """
        font = QFont(box.font())
        font.setBold(True)
        title_px = QFontMetrics(font).horizontalAdvance(box.title()) + 44
        box.setMinimumWidth(
            max(box.minimumSizeHint().width(), title_px, content_px)
        )
