""""GRBL configuration" page, connected to the engraver, the job and the machine profiles.

page = build_grbl_config_page(grbl, job, engraver, machines)
"""
from laser_studio.ui.settings.grbl_config.page import GrblConfigPage


def build_grbl_config_page(grbl, job, engraver, machines):
    """Page bound to `grbl` (GrblConfig); round trip pattern by `job`, $$ settings by `engraver`, storage in the
    active profile by `machines` (MachineProfilesController).

    Args:
        grbl: GrblConfig model shown.
        job: JobController generating the round trip pattern.
        engraver: EngraverController reading and writing the $$ settings.
        machines: MachineProfilesController storing the profile settings.

    Returns:
        The GrblConfigPage.
    """
    page = GrblConfigPage()
    page.bidir_test_requested.connect(job.generate_bidir_test)
    # Décalage aller/retour : mémorisé dans le profil de la machine.
    page.scan_offset_changed.connect(machines.schedule_persist)
    # « Inclure $H » : mémorisé aussi (décoché d'office pour un graveur
    # sans homing, il le reste aux démarrages suivants).
    page.homing_changed.connect(machines.schedule_persist)
    page.read_settings_requested.connect(engraver.read_settings)
    page.send_settings_requested.connect(engraver.send_settings)
    page.export_settings_requested.connect(engraver.export_settings)
    page.import_settings_requested.connect(engraver.import_settings)
    page.link_settings_to_profile_requested.connect(machines.update_profile)
    page.bind_settings(grbl)
    return page
