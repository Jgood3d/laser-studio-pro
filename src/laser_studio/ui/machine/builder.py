"""Machine panel (under the tabs) connected to the engraver controller.

panel = build_machine_panel(engraver, connection, machine.max_speed,
                            max_speed_changed=page.max_speed_changed, help_parent=window)
"""
from PyQt6.QtGui import QStandardItemModel

from laser_studio.ui.machine.connection import port_help_dialog
from laser_studio.ui.machine.panel import MachinePanel


def build_machine_panel(engraver, connection, max_speed, *, max_speed_changed, help_parent):
    """The subpanels emit the requests of the user, passed to `engraver` (EngraverController). `max_speed` bounds
    the speed slider of the control, then follows `max_speed_changed` (Engraver settings). Buttons enabled
    according to the state of `connection` (MachineConnection.can, then JobDisplay.update_machine_state).

    Args:
        engraver: EngraverController that receives the requests of the user.
        connection: MachineConnection, whose state enables the buttons.
        max_speed: initial maximum of the speed slider in mm/min.
        max_speed_changed: signal giving the new maximum speed.
        help_parent: parent of the port help box and of the port list model.

    Returns:
        The MachinePanel.
    """
    panel = MachinePanel(QStandardItemModel(help_parent), max_speed)
    ports = panel.connection_panel
    ports.refresh_requested.connect(engraver.refresh_ports)
    ports.help_requested.connect(lambda: port_help_dialog(help_parent).exec())
    ports.connect_requested.connect(engraver.toggle_connection)
    ports.unlock_requested.connect(engraver.unlock)
    ports.command_submitted.connect(engraver.send_console_command)
    jog = panel.jog_panel
    jog.jog_requested.connect(engraver.jog)
    jog.home_requested.connect(engraver.home)
    jog.pause_requested.connect(engraver.pause)
    jog.resume_requested.connect(engraver.resume)
    jog.reset_requested.connect(engraver.reset)
    jog.emergency_stop_requested.connect(engraver.emergency_stop)
    jog.send_job_requested.connect(lambda: engraver.send_job())
    max_speed_changed.connect(jog.set_max_speed)
    job_actions = panel.job_actions_panel
    job_actions.frame_requested.connect(engraver.frame)
    job_actions.frame_contour_requested.connect(lambda: engraver.frame(contour=True))
    job_actions.point_center_requested.connect(engraver.point_center)
    job_actions.set_work_zero_requested.connect(engraver.set_work_zero)
    job_actions.go_to_work_zero_requested.connect(engraver.go_to_work_zero)
    job_actions.repeat_job_requested.connect(engraver.repeat_last_job)
    job_actions.resume_job_requested.connect(engraver.resume_job)
    engraver.resume_available.connect(job_actions.set_resume_enabled)
    # Buttons enabled according to the engraver state (then JobDisplay.update_machine_state)
    panel.set_machine_state(connection.is_connected(), connection.can)
    return panel
