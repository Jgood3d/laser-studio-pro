"""Onglet « Séparation couleur / verre » (vue SeparationTab), ses réglages (SeparationSettings) et
sa logique (SeparationController), reliés à l'image du canevas qui reçoit la tonalité (SeparationImage).

    tab, separation = build_separation_tab(image, job, dialogs, image_actions, parent,
                                           current_gcode=console.gcode)
"""
from laser_studio.controllers.separation import SeparationController
from laser_studio.core.preferences import ui_preferences
from laser_studio.models.separation import SeparationSettings
from laser_studio.ui.tabs.separation.tab import SeparationTab


def build_separation_tab(image, job, dialogs, image_actions, parent, current_gcode=lambda: ""):
    """La tonalité de l'image devient une image du canevas (`image`, SeparationImage), dont le calque noir revient
    aux aperçus ; ses réglages se changent dans le canevas (signaux de `image`). Grille de test de
    l'engraissement par `job`, après une question si « Graver » affiche déjà un G-Code (`current_gcode()`).
    Pivoter, miroirs, supprimer : inscrits dans `image_actions`. Réglages gardés dans les préférences.
    Renvoie (SeparationTab, SeparationController) ; les réglages sont `controller.settings`."""
    tab = SeparationTab()
    settings = SeparationSettings(parent)
    separation = SeparationController(
        settings, image,
        engrave_lmm=image.lines_mm,
        dialogs=dialogs,
        engraved_task=image.engraved_task,
        current_preview=tab.current_preview,
        is_visible=tab.isVisible,
        current_gcode=current_gcode,
        parent=parent,
    )
    separation.keep_settings(ui_preferences())          # avant la liaison : les champs prennent les réglages gardés
    tab.bind_settings(settings)
    tab.load_requested.connect(separation.open_image)
    tab.image_dropped.connect(separation.load_path)
    tab.gain_test_requested.connect(lambda: separation.request_gain_test(
        lambda: job.generate_gain_test(lines_mm=image.lines_mm(), mirror=image.mirror_h)))
    tab.export_requested.connect(separation.export_files)
    tab.reset_requested.connect(separation.reset_settings)
    tab.fit_a4_requested.connect(separation.fit_a4)
    tab.preview_tab_changed.connect(separation.render_current)
    separation.source_changed.connect(tab.set_source)
    separation.source_changed.connect(image_actions.update_state)
    separation.busy_changed.connect(tab.set_busy)
    image_actions.add(
        tab, has_image=separation.has_image,
        rotate=lambda clockwise: separation.rotate_image(-90 if clockwise else 90),   # PIL : positif = antihoraire
        clear=separation.clear)
    separation.preview_ready.connect(tab.show_preview)
    separation.engrave_dpi_changed.connect(tab.set_engrave_dpi)
    separation.tone_ready.connect(image.show)
    # L'image du canevas a changé : calque noir et aperçus à refaire ; sa résolution : tonalité renvoyée.
    image.resolution_changed.connect(separation.resolution_changed)
    image.engraved_changed.connect(separation.engraved_changed)
    tab.set_engrave_dpi(separation.engrave_dpi())
    return tab, separation
