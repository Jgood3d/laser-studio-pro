"""Display of the results of the job and of the engraver state.

    display = JobDisplay(status_bar, console, preview, machine_panel, actions, dialogs, ...)
    job.generated.connect(display.show_generated)
    display.connect_machine(connection, engraver)

JobController produces the G-Code, MachineConnection and EngraverController talk to the engraver; JobDisplay only
shows what they announce: progress bar and messages, G-Code console, statistics and 2D preview, state and
position of the engraver, tracking of the sending.
"""
from PyQt6.QtCore import QObject, QTimer
from PyQt6.QtWidgets import QApplication

from laser_studio.controllers.engraver import load_last_baudrate
from laser_studio.gcode import MATRIX_ENGRAVE
from laser_studio.i18n import tr
from laser_studio.i18n.durations import duration_text
from laser_studio.models import machine_state as ms
from laser_studio.ui.machine.status.state import UNRESPONSIVE_STATE



def set_homing_available(checkboxes, available, tip):
    """"Inclure $H" (include $H) boxes (GRBL Configuration, test matrix): greyed out and unticked if the engraver
    has no homing, tooltip `tip`. Return True if a ticked box was unticked (see EngraverController).

    Args:
        checkboxes: "include $H" check boxes to update.
        available: False if the engraver has no homing.
        tip: tooltip put on each box.

    Returns:
        True if a ticked box was unticked.
    """
    unchecked = False
    for checkbox in checkboxes:
        if not available and checkbox.isChecked():
            checkbox.setChecked(False)
            unchecked = True
        checkbox.setEnabled(available)
        checkbox.setToolTip(tip)
    return unchecked


def beep_job_done():
    """End of job sound (2 spaced beeps), to be warned even without looking at the screen (long engraving, user in
    another room).
    """
    QTimer.singleShot(0, QApplication.beep)
    QTimer.singleShot(250, QApplication.beep)


class JobDisplay(QObject):
    """Results of the job and state of the engraver, shown in the window.

    `status_bar`: StatusBar; `console`: G-Code console tab (ConsoleTab); `preview`: Preview2DTab;
    `machine_panel`: MachinePanel; `actions`: AppActions ("Save the G-Code"); `dialogs`: UserDialogs.

    - layers: LayersModel (colour of each layer in the preview);
    - test_matrix(): parameters of the last test matrix, or None;
    - show_preview(): shows the 2D preview tab;
    - log(text): message for the status bar and the log;
    - show_machine_panel(): expands the bottom panel on the "Engraver" tab (engraving launched, alarm).
    """

    def __init__(self, status_bar, console, preview, machine_panel, actions, dialogs, *,
                 layers, test_matrix, show_preview, log, show_machine_panel, duration_factor=lambda: None,
                 surface_y=None, parent=None):
        super().__init__(parent)
        self.status_bar = status_bar
        self.console = console
        self.preview = preview
        self.machine_panel = machine_panel
        self.actions = actions
        self.dialogs = dialogs
        self.layers = layers
        self._test_matrix = test_matrix
        self._show_preview = show_preview
        self._log = log
        # Position Y de la tête (rapportée par la machine) -> Y sur la surface : axe rotatif.
        self._surface_y = surface_y or (lambda y: y)
        self._show_machine_panel = show_machine_panel
        # (facteur, nombre de gravures) qui recale l'estimation sur les durées réelles, ou None (job_history).
        self._duration_factor = duration_factor
        self._last_state = None                  # état GRBL précédent (alarme qui survient)
        self.connection = None
        # G-Code dessiné dans l'aperçu 2D (généré, importé ou envoyé).
        self.last_gcode_text = None
        self._resume = None              # (job entier, décalage des lignes) d'une reprise qui démarre
        self._acked_offset = 0           # lignes envoyées -> lignes du G-Code affiché (reprise)
        # Gravures suivies dans leurs onglets (JobFollowController.any_active, posé par la fenêtre) : l'arrêt
        # d'urgence de la barre d'outils reste actif pour elles, même ce panneau déconnecté.
        self.follows_active = lambda: False
        # Calcul que l'utilisateur n'a pas demandé (JobController.automatic, posé par la fenêtre) : la page affichée
        # ne change pas.
        self.automatic = lambda: False

    # -- génération du G-Code (JobController)

    def generation_started(self):
        """Generation launched: progress bar, and the 2D preview is shown at once (it fills at the end, see
        show_generated).
        """
        self.status_bar.show_progress(0, tr("gen.in_progress"))
        if not self.automatic():
            self._show_preview()

    def generation_stopped(self):
        """Computation stopped without result: the preview and the console keep what they showed."""
        self.status_bar.hide_progress()

    def generation_progress(self, pct):
        """Show the progress of the generation.

        Args:
            pct: progress of the G-Code generation, from 0 to 100.
        """
        self.status_bar.show_progress(pct, tr("gen.in_progress_pct").format(pct=pct))

    def generation_failed(self, error_text):
        """Show the generation error.

        Args:
            error_text: error message of the generation.
        """
        self.status_bar.hide_progress()
        self._log(f"\n; ERREUR DE GÉNÉRATION :\n; {error_text}")
        self.dialogs.error(tr("gen.failed_title"), tr("gen.failed_body").format(error=error_text))

    def show_generated(self, gcode_str, num_lines, avg_power, seconds):
        """G-Code ready: console, statistics, 2D preview.

        Args:
            gcode_str: generated G-Code.
            num_lines: number of lines shown in the statistics.
            avg_power: average laser power shown in the statistics.
            seconds: estimated duration in seconds, before the correction from the history.
        """
        self.status_bar.show_progress(100, tr("gen.done"))
        self.status_bar.hide_progress(delay_ms=1500)
        self.console.set_gcode(gcode_str)
        correction = self._duration_factor()
        if correction is None:
            duration = tr("gen.stat_time").format(value=duration_text(seconds))
        else:
            factor, jobs = correction
            duration = tr("gen.stat_time_corrected").format(value=duration_text(seconds * factor), n=jobs)
        self.status_bar.set_duration(duration)
        self.preview.job_stats_panel.set_stats(tr("gen.stat_lines").format(n=num_lines),
                                               tr("gen.stat_power").format(value=f"{avg_power:.1f}"),
                                               duration)
        # « Fichier > Enregistrer le G-Code » : actif une fois le G-Code généré.
        self.actions.set_gcode_export_enabled(True)
        self.plot(gcode_str)
        if not self.automatic():
            self._show_preview()

    def show_reading(self, reading):
        """"Lecture du G-Code…" (reading the G-Code) in the status bar while an imported file is read
        (JobController.reading).

        Args:
            reading: True while an imported G-Code file is being read.
        """
        self.status_bar.show_busy(tr("gcode.reading") if reading else "")

    def show_imported(self, gcode_text, path):
        """Show an imported G-Code file (JobController.import_gcode) in the console and the 2D preview.

        Args:
            gcode_text: content of the imported file.
            path: file path, written in the log.
        """
        self.console.set_gcode(gcode_text)
        num_lines = len([line for line in gcode_text.split('\n') if line.strip()])
        self.preview.job_stats_panel.set_stats(tr("gen.stat_lines").format(n=num_lines),
                                               tr("gen.stat_power_imported"),
                                               tr("gen.stat_time_imported"))
        self.status_bar.set_duration(None)
        self.plot(gcode_text)
        # « Fichier > Enregistrer le G-Code » : le G-Code importé peut être réenregistré.
        self.actions.set_gcode_export_enabled(True)
        self._show_preview()
        self._log(tr("gcode.imported_from").format(path=path))

    def clear(self):
        """"Nouveau" (new) or project opened: no more G-Code to engrave nor to save. The preview of a running
        engraving remains.
        """
        self.status_bar.hide_progress()
        self.status_bar.set_duration(None)
        self.console.set_gcode("")
        self.actions.set_gcode_export_enabled(False)
        if self.connection is None or not self.connection.is_streaming():
            self.preview.job_stats_panel.set_stats(tr("ui.job_lines"), tr("ui.job_avg_power"),
                                                   tr("ui.job_estimated_time"))
            self.last_gcode_text = None
            self.preview.clear_gcode()

    def plot(self, gcode_text):
        """Draw `gcode_text` in the 2D preview (Preview2DTab.show_gcode).

        Args:
            gcode_text: G-Code to draw, kept in `last_gcode_text`; an analysis error is reported, not
                raised.
        """
        self.last_gcode_text = gcode_text
        matrix = self._test_matrix() or {}
        try:
            self.preview.show_gcode(gcode_text, self.layers.colors_by_name(),
                                    matrix_engrave=matrix.get("mode") == MATRIX_ENGRAVE)
        except Exception as e:
            # Ne jamais laisser l'aperçu 2D silencieusement vide : si le G-Code
            # (notamment un fichier importé d'un autre outil) contient une
            # ligne inattendue qui fait planter l'analyse, on le signale.
            self._log(f"\n; ERREUR aperçu 2D : {e}")
            self.dialogs.warning(tr("gen.preview_error_title"), tr("gen.preview_error_body").format(error=e))

    def redraw(self, *_args):
        """Display options of the 2D preview changed: preview drawn again.

        Args:
            _args: ignored arguments of the connected signals.
        """
        if self.last_gcode_text:
            self.plot(self.last_gcode_text)

    # -- graveur (MachineConnection, EngraverController)

    def connect_machine(self, connection, engraver):
        """Subscribe the display to the signals of the connection to the engraver and of its controller.

        Args:
            connection: connection to the engraver, whose signals are subscribed.
            engraver: EngraverController of that connection.
        """
        self.connection = connection
        panel = self.machine_panel
        c = connection
        c.connection_changed.connect(lambda _connected: self.update_machine_state())
        c.state_changed.connect(lambda _state: self.update_machine_state())
        c.status_updated.connect(self.status_updated)
        c.log.connect(self._log)
        c.position_lost.connect(lambda: self._log(tr("laser.position_lost_log")))
        c.stream_progress.connect(
            lambda current, total: panel.progress_bar.setValue(int((current / total) * 100) if total else 0))
        c.stream_lines_sent.connect(panel.sent_gcode_log.append_lines)
        c.stream_lines_acked.connect(lambda acked: self.preview.set_lines_acked(acked + self._acked_offset))
        c.reconnecting.connect(lambda: self._log(tr("laser.reconnecting")))
        c.port_lost.connect(self._port_lost)
        c.unresponsive_changed.connect(self._unresponsive_changed)
        e = engraver
        e.log.connect(self._log)
        e.ports_changed.connect(panel.connection_panel.set_ports)
        panel.connection_panel.set_baudrate(load_last_baudrate())
        e.busy_ports_changed.connect(panel.connection_panel.set_busy_ports)
        e.disconnected.connect(lambda: self.show_machine_state(None, None, None, None))
        e.direct_job_started.connect(self._direct_job_started)
        e.resume_starting.connect(lambda gcode_text, offset: setattr(self, "_resume", (gcode_text, offset)))
        e.stream_starting.connect(self._stream_starting)
        e.stream_ended.connect(self._stream_ended)
        e.gcode_restored.connect(self.console.set_gcode)
        e.job_done.connect(beep_job_done)
        self.update_machine_state()

    def update_machine_state(self):
        """Connection button, control, job actions, macros and direct console enabled according to the engraver
        state (MachinePanel.set_machine_state, table of models/machine_state.py): all greyed out when
        disconnected, only the real time commands during a job or a homing. The job position remains editable: it
        is also used to generate the G-Code offline.
        """
        connection = self.connection
        self.machine_panel.set_machine_state(connection.is_connected(), connection.can)
        follows = self.follows_active()
        self.actions.set_machine_state(connection.can(ms.REALTIME) or follows)

    def _port_lost(self):
        self._log(tr("laser.port_lost"))
        self.show_machine_state(None, None, None, None)

    def _unresponsive_changed(self, silent):
        """Silent engraver: "Ne répond pas" (not responding) instead of the GRBL state; on return, the polling shows
        the state again.

        Args:
            silent: True when the engraver stopped answering.
        """
        self._log(tr("laser.unresponsive_log" if silent else "laser.responding_again_log"))
        if silent:
            self.show_machine_state(UNRESPONSIVE_STATE, None, None, None)

    def status_updated(self, state, x, y, z):
        """State and position of the engraver (polling outside jobs, sending thread during a job): display, head
        position on the 2D preview, already engraved strokes in red during a job.

        Args:
            state: GRBL state name, or None when disconnected.
            x: head X in mm, or None.
            y: head Y in mm, or None.
            z: head Z in mm, or None.
        """
        self.show_machine_state(state, x, y, z)
        surface_y = self._surface_y(y)
        self.preview.set_head_position(x, surface_y)
        if self.connection.is_streaming():
            self.preview.update_burn(x, surface_y)

    def show_machine_state(self, state, x, y, z):
        """State (Connection frame) and position (under the control) in the machine panel (MachinePanel.set_status).

        Args:
            state: GRBL state name, "Ne répond pas" substitute, or None when disconnected.
            x: head X in mm, or None.
            y: head Y in mm, or None.
            z: head Z in mm, or None.
        """
        self.machine_panel.set_status(state, x, y, z)
        # Alarme qui survient : le panneau du graveur se déplie, avec son bouton « Déverrouiller ».
        if state == "Alarm" and self._last_state != "Alarm":
            self._show_machine_panel()
        self._last_state = state
        self.status_bar.set_machine(state, x, y)
        # Déconnecté : plus de position connue, le point de la tête disparaît de l'aperçu 2D.
        if state is None:
            self.preview.clear_head_position()

    def _direct_job_started(self):
        """"Envoyer au laser" (send to laser): "Repeat" available (once the job is finished, see
        update_machine_state), tracking of the sent G-Code reset.
        """
        panel = self.machine_panel
        panel.job_actions_panel.set_repeat_enabled(True)
        panel.sent_gcode_log.clear_lines()
        panel.sent_gcode_log.append_lines([tr("queue.sent_log_direct")])

    def _stream_starting(self, gcode_text):
        """A sending starts: progress bar shown, at zero; the 2D preview must show the sent G-Code (a job of the
        queue is not necessarily the displayed one) and the "already engraved" path starts again from zero.

        Args:
            gcode_text: G-Code that is going to be sent.
        """
        self.machine_panel.progress_bar.setValue(0)
        self.machine_panel.progress_bar.setVisible(True)
        self._show_machine_panel()           # gravure lancée : le panneau du graveur se déplie
        resume, self._resume = self._resume, None
        if resume is not None:
            # Reprise : l'aperçu garde le job entier (le reste seul s'affichait mal) et le tracé déjà gravé.
            whole, self._acked_offset = resume
            self.preview.stop_simulation()
            if whole != self.last_gcode_text:
                self.plot(whole)
            return
        self._acked_offset = 0
        if gcode_text != self.last_gcode_text:
            self.plot(gcode_text)
        else:
            self.preview.reset_burn()

    def _stream_ended(self, clean_finish):
        """A sending ends: end mark in the tracking, 2D preview; the progress bar disappears."""
        self.machine_panel.progress_bar.setVisible(False)
        self.machine_panel.sent_gcode_log.mark_end(clean_finish)
        self.preview.finish_burn(clean_finish)
