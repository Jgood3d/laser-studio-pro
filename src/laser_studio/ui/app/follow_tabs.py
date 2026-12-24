"""Onglets de suivi des gravures en parallèle : un JobFollowTab par gravure lancée (controllers/job_follow.py),
ajouté aux onglets du centre avec une croix. Fermer l'onglet passe par le contrôleur (confirmation si la gravure
n'est pas finie) et libère la machine. Une gravure finie sans erreur affiche « La gravure s'est terminée avec
succès » ; « OK » ferme son onglet.

    connect_follow_tabs(follows, main_tabs, layer_colors=layers.colors_by_name, log=window.log_message,
                        resume_in_panel=window.resume_followed_job)     # (onglet, suivi) : reprise depuis Graver
"""
from laser_studio.ui.app.job_display import beep_job_done
from laser_studio.ui.tabs.job_follow import JobFollowTab

ENDED = ("finished", "cancelled", "interrupted")
# États d'où « Reprendre depuis Graver » : USB, tout arrêt avant la fin ; Compagnon, interrompue seulement.
RESUMABLE_USB = ("cancelled", "interrupted")
RESUMABLE_COMPAGNON = ("interrupted",)


def connect_follow_tabs(follows, main_tabs, *, layer_colors, log, resume_in_panel=None, material=None):
    """Ouvre un onglet pour chaque gravure que `follows` (JobFollowController) annonce, et le relie à elle.
    `material` : () -> (nom, couleurs) du matériau au lancement, pour l'aperçu de l'onglet (comme « Graver »)."""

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

        if follow.queue:                                 # file d'attente : un seul onglet pour toute la file
            show_job()                                   # titre lu à l'ajout de l'onglet, ci-dessous
            follow.job_changed.connect(show_job)
            follow.job_changed.connect(refresh_title)
        tab.pause_requested.connect(follow.pause)
        tab.resume_requested.connect(follow.resume)
        tab.stop_requested.connect(follow.cancel)
        tab.emergency_stop_requested.connect(follow.emergency_stop)
        follow.state_changed.connect(tab.set_state)
        follow.state_changed.connect(refresh_title)
        follow.progress.connect(tab.set_progress)
        follow.progress.connect(refresh_title)
        follow.position.connect(tab.set_head_position)
        follow.log.connect(log)
        follow.state_changed.connect(lambda state: beep_job_done() if state in ENDED else None)

        def finished(state):
            if state == "finished":                      # fin propre : on la montre, « OK » libère la graveuse
                main_tabs.show(tab)
                tab.show_done()

        follow.state_changed.connect(finished)
        tab.done_acknowledged.connect(lambda: main_tabs.close(tab))
        main_tabs.add_removable(tab, tab.title(), on_close=lambda: follows.close(follow))

    follows.opened.connect(open_tab)
