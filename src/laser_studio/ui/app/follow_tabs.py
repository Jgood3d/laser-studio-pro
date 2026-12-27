"""Follow tabs of parallel engravings: one JobFollowTab per launched engraving (controllers/job_follow.py), added to
the central tabs with a cross. Closing the tab goes through the controller (confirmation if the engraving is not
finished) and frees the machine. An engraving finished without error shows "La gravure s'est terminée avec
succès" (the engraving ended successfully); "OK" closes its tab.

    connect_follow_tabs(follows, main_tabs, layer_colors=layers.colors_by_name, log=window.log_message,
                        resume_in_panel=window.resume_followed_job)     # (tab, follow): resume from Engrave
"""
from laser_studio.ui.app.job_display import beep_job_done
from laser_studio.ui.tabs.job_follow import JobFollowTab

ENDED = ("finished", "cancelled", "interrupted")
# States allowing "Reprendre depuis Graver" (resume): USB, any stop before the end; Compagnon, interrupted only.
RESUMABLE_USB = ("cancelled", "interrupted")
RESUMABLE_COMPAGNON = ("interrupted",)


def connect_follow_tabs(follows, main_tabs, *, layer_colors, log, resume_in_panel=None, material=None,
                        countdown=lambda: True):
    """Open a tab for each engraving that `follows` (JobFollowController) announces, and bind it to it. `material`:
    () -> (name, colours) of the material at launch, for the preview of the tab (like "Graver").

    Args:
        follows: JobFollowController that announces the engravings.
        main_tabs: MainTabs that receives one tab per engraving.
        layer_colors: function returning the colours of the layers for the preview.
        log: function that shows a message.
        resume_in_panel: function (tab, follow) that resumes a stopped engraving from the Engrave tab,
            None to offer no such button.
        material: function returning the (name, colours) of the material at launch, or None.
        countdown: countdown before the laser starts again after a change of material; False if cancelled.
    """

    def open_tab(follow):
        resumable = () if resume_in_panel is None else RESUMABLE_USB if follow.local else RESUMABLE_COMPAGNON
        tab = JobFollowTab(follow.label, follow.gcode_text, layer_colors(), resumable=resumable)
        if material is not None:
            tab.preview.show_material(*material())
        if resume_in_panel is not None:
            tab.resume_in_panel_requested.connect(lambda: resume_in_panel(tab, follow))

        def refresh_title(*_args):
            main_tabs.set_title(tab, tab.title())

        def show_job():
            job = follow.queue[follow.index]
            tab.set_job(follow.gcode_text, follow.index + 1, len(follow.queue), job["name"])

        if follow.queue:                                 # queue: a single tab for the whole queue
            show_job()                                   # title read when the tab is added, below
            follow.job_changed.connect(show_job)
            follow.job_changed.connect(refresh_title)
        tab.pause_requested.connect(follow.pause)
        tab.resume_requested.connect(follow.resume)
        tab.continue_requested.connect(lambda: countdown() and follow.continue_queue())
        tab.stop_requested.connect(follow.cancel)
        tab.emergency_stop_requested.connect(follow.emergency_stop)
        follow.state_changed.connect(tab.set_state)
        follow.state_changed.connect(refresh_title)
        follow.progress.connect(tab.set_progress)
        follow.progress.connect(refresh_title)
        follow.position.connect(tab.set_head_position)
        follow.log.connect(log)
        follow.state_changed.connect(lambda state: beep_job_done() if state in (*ENDED, "waiting") else None)

        def finished(state):
            if state == "finished":                      # clean end: we show it, "OK" frees the engraver
                main_tabs.show(tab)
                tab.show_done()
            elif state == "waiting":                     # queue: material to change before the next job
                main_tabs.show(tab)
                tab.show_change_material()

        follow.state_changed.connect(finished)
        tab.done_acknowledged.connect(lambda: main_tabs.close(tab))
        main_tabs.add_removable(tab, tab.title(), on_close=lambda: follows.close(follow))

    follows.opened.connect(open_tab)
