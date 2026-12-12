"""Onglet « Séparation Couleur / Verre » (vue SeparationTab), ses réglages (SeparationSettings) et
sa logique (SeparationController), reliés à l'image du canevas qui reçoit la tonalité (SeparationImage).

    tab, separation = build_separation_tab(image, document, job, dialogs, image_actions, parent)
"""
from laser_studio.controllers.separation import SeparationController
from laser_studio.models.separation import SeparationSettings
from laser_studio.ui.tabs.separation.tab import SeparationTab
from laser_studio.ui.utils import busy_cursor


def build_separation_tab(image, document, job, dialogs, image_actions, parent):
    """La tonalité de l'image devient une image du canevas (`image`, SeparationImage), dont le calque noir revient
    aux aperçus ; ses réglages se changent dans le canevas (`document` prévient de chaque changement). Test du
    gain de point par `job`. Pivoter, miroirs, supprimer : inscrits dans `image_actions`.
    Renvoie (SeparationTab, SeparationController) ; les réglages sont `controller.settings`."""
    tab = SeparationTab()
    settings = SeparationSettings(parent)
    tab.bind_settings(settings)
    separation = SeparationController(
        settings, image,
        frame_args=tab.frame_args, engrave_lmm=image.lines_mm,
        dialogs=dialogs,
        engraved=image.engraved,
        current_preview=tab.preview_tabs.currentIndex,
        is_visible=tab.isVisible,
        busy=busy_cursor,
        parent=parent,
    )
    tab.load_requested.connect(separation.open_image)
    tab.image_dropped.connect(separation.load_path)
    tab.tone_changed.connect(separation.schedule_push)
    tab.preview_changed.connect(separation.schedule_previews)
    tab.gain_test_requested.connect(lambda: job.generate_gain_test(lines_mm=image.lines_mm(), mirror=image.mirror_h))
    tab.export_requested.connect(separation.export_files)
    tab.preview_tab_changed.connect(separation.render_current)
    separation.source_changed.connect(tab.set_source)
    separation.source_changed.connect(image_actions.update_state)
    image_actions.add(
        tab, has_image=separation.has_image,
        rotate=lambda clockwise: separation.rotate_image(-90 if clockwise else 90),   # PIL : positif = antihoraire
        clear=separation.clear, mirrors=False)
    separation.image_loaded.connect(tab.fit_plate_to_image)
    separation.image_rotated.connect(tab.swap_plate_size)
    separation.preview_ready.connect(tab.show_preview)
    separation.previews_invalidated.connect(separation.refresh_previews)
    separation.engrave_dpi_changed.connect(tab.set_engrave_dpi)
    separation.tone_ready.connect(image.show)
    # L'image du canevas a changé (nouvelle tonalité, réglages, miroirs) : calque noir et aperçus à refaire ; une
    # nouvelle résolution change aussi la densité de la tonalité, renvoyée.
    last_lines_mm = [image.lines_mm()]

    def canvas_changed(objects):
        obj = image.current()
        if obj is None or obj not in objects:
            return
        if image.lines_mm() != last_lines_mm[0]:
            last_lines_mm[0] = image.lines_mm()
            separation.resolution_changed()
        separation.engraved_changed()

    document.objects_changed.connect(canvas_changed)
    document.object_added.connect(lambda obj: canvas_changed([obj]))
    tab.set_engrave_dpi(separation.engrave_dpi())
    return tab, separation
