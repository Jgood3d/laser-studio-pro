""""Queue" tab connected to the queue (JobQueueController), which sends its jobs through the engraver controller.

    tab, job_queue = build_job_queue_tab(connection, engraver, dialogs, parent, current_gcode=..., ...)
"""
from laser_studio.controllers.job_queue import Engraver, JobQueueController
from laser_studio.models import machine_state as ms
from laser_studio.ui.tabs.job_queue.tab import JobQueueTab


def build_job_queue_tab(connection, engraver, dialogs, parent, *, current_gcode, log, sent_log):
    """`connection` (MachineConnection) and `engraver` (EngraverController): what the queue asks of the engraver;
    `current_gcode()`: G-Code of the console; `log(text)`: messages; `sent_log`: follow-up of the sent G-Code.
    Returns (JobQueueTab, JobQueueController).

    Args:
        connection: MachineConnection used to poll the engraver.
        engraver: EngraverController that sends the jobs.
        dialogs: dialogs of the application.
        parent: parent of the controller.
        current_gcode: function returning the G-Code of the console.
        log: function that shows a message.
        sent_log: follow-up of the sent G-Code.

    Returns:
        The pair (JobQueueTab, JobQueueController).
    """
    tab = JobQueueTab()
    machine = Engraver(
        is_connected=connection.is_connected,
        last_state=lambda: connection.last_state,
        confirm_homed=engraver.confirm_homed,
        start_stream=engraver.start_stream,
        stream_ended=engraver.end_stream,
        pause_status_poll=connection.pause_status_poll,
        resume_status_poll=connection.resume_status_poll,
        jobs_finished=engraver.notify_job_done,
        confirm_gcode=engraver.confirm_safe_gcode,
        countdown=engraver.countdown,
        may_send=lambda: engraver.allowed(ms.SEND_JOB, "queue.usb_connect"),
        run_in_tab=engraver.send_queue,
    )
    job_queue = JobQueueController(tab, parent, machine, current_gcode=current_gcode, log_to_console=log,
                                   sent_log=sent_log, dialogs=dialogs)
    tab.add_current_requested.connect(job_queue.add_current_gcode)
    tab.remove_selected_requested.connect(job_queue.remove_selected)
    tab.clear_requested.connect(job_queue.clear)
    tab.run_requested.connect(job_queue.run)
    tab.reordered.connect(job_queue.on_reordered)
    return tab, job_queue
