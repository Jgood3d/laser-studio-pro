"""Onglet « Gravure en relief » (vue ReliefTab), ses réglages (ReliefSettings) et sa logique (ReliefController),
reliés.

    tab, relief = build_relief_tab(job, placement, machine, dialogs, image_actions, parent)
"""
from laser_studio.controllers.relief import ReliefController
from laser_studio.i18n import tr
from laser_studio.models.relief import ReliefSettings
from laser_studio.ui.tabs.relief.tab import ReliefTab


def build_relief_tab(job, placement, machine, dialogs, image_actions, parent):
    """Le G-Code est généré par `job` (JobController.generate_relief) ; la résolution (lignes/mm) est celle de
    `placement` (JobPlacement), qu'elle suit ; taille réduite au plateau de `machine` ; pivoter et supprimer :
    inscrits dans `image_actions` (pas de miroirs : la carte du relief n'en tient pas compte). Renvoie (ReliefTab,
    ReliefController) ; les réglages sont `controller.settings`."""
    tab = ReliefTab()
    settings = ReliefSettings(parent)
    # Lignes/mm : celles du placement (« Graver une image » : focale du profil machine, DPI ou lignes/mm), reprises
    # à chaque changement, comme la matrice de test.
    settings.update(lines_mm=placement.lines_mm)
    placement.changed.connect(
        lambda changes: settings.update(lines_mm=changes["lines_mm"]) if "lines_mm" in changes else None)
    tab.bind_settings(settings)
    tab.position_box.bind_placement(placement)          # origine et décalage X / Y : ceux du job
    relief = ReliefController(settings, job, machine, dialogs, keep_ratio=tab.keep_ratio_check.isChecked,
                              tab_title=tr("relief.tab_title"), parent=parent)
    tab.load_requested.connect(relief.open_image)
    tab.image_dropped.connect(relief.load_path)
    tab.size_changed.connect(relief.dimension_changed)
    tab.generate_requested.connect(relief.generate)
    relief.source_changed.connect(tab.show_source)
    relief.source_changed.connect(image_actions.update_state)
    relief.preview_ready.connect(tab.show_relief)
    image_actions.add(
        tab, has_image=relief.has_image, mirrors=False, confirm_clear=True,
        rotate=lambda clockwise: relief.rotate_image(-90 if clockwise else 90),   # PIL : positif = antihoraire
        clear=relief.clear)
    return tab, relief
