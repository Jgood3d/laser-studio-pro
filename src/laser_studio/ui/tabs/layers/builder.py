""""Layers" tab and its material profiles, connected to the model of the layers and to the machine profiles.

tab, materials = build_layers_tab(layers, machine, machines, state, dialogs, parent)
"""
from laser_studio.controllers.materials import DEFAULT_MATERIALS_DB, MaterialsController
from laser_studio.ui.tabs.layers.tab import LayersTab


def build_layers_tab(layers, machine, machines, state, dialogs, parent):
    """Table of `layers` (LayersModel); no filling from the focal of `machine`. A material stores the settings of
    the layers (read and applied by `state`, WindowState); materials and layers are filed in the profile of the
    active machine (`machines`). Returns (LayersTab, MaterialsController).

    Args:
        layers: LayersModel shown.
        machine: MachineConfig giving the focal.
        machines: MachineProfilesController that files materials and layers.
        state: WindowState reading and applying the job settings.
        dialogs: dialogs of the application.
        parent: parent of the material controller.

    Returns:
        The pair (LayersTab, MaterialsController).
    """
    materials_db = dict(DEFAULT_MATERIALS_DB)
    tab = LayersTab(layers, materials_db.keys(), focal_getter=lambda: machine.focal)
    # Profils matériaux (barre d'outils de l'onglet) : un matériau mémorise les réglages des
    # calques ; le choisir dans la liste met le tableau à jour (WindowState.apply_job_settings).
    materials = MaterialsController(
        parent,
        tab.material_combo,
        materials_db,
        current_settings=state.job_settings,
        apply_settings=state.apply_job_settings,
        dialogs=dialogs,
    )
    tab.material_selected.connect(materials.apply_selected)
    tab.new_material_requested.connect(materials.new_material)
    tab.material_colors_requested.connect(materials.edit_colors)
    tab.delete_material_requested.connect(materials.delete_selected)
    tab.export_materials_requested.connect(materials.export_materials)
    tab.import_materials_requested.connect(materials.import_materials)
    # Matériaux et matériau choisi : rangés dans le profil de la machine active et écrits sur
    # disque (voir WindowState.machine_memory), pour les retrouver au prochain démarrage. Connecté après
    # le contrôleur : enregistré une fois la liste à jour.
    for signal in (tab.material_selected, tab.new_material_requested, tab.material_colors_requested,
                   tab.delete_material_requested, tab.import_materials_requested):
        signal.connect(machines.schedule_persist)
    # Chaque changement de calque est aussitôt recopié dans le matériau choisi (plus de bouton
    # « Enregistrer »), PUIS les calques et les matériaux sont rangés dans le profil de la
    # machine active.
    layers.changed.connect(state.store_layers_in_material)
    layers.changed.connect(machines.schedule_persist)
    return tab, materials
