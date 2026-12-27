""""Engraver settings" page and its logic (machine profiles), connected.

page, machines = build_machine_params_page(machine, state, dialogs, parent,
                                           link_layers_to_focal=..., focal_changed=...)
"""
from PyQt6 import sip

from laser_studio.controllers.machine_profiles import MachineProfilesController, ProfileFields
from laser_studio.models.machine_catalog import load_machine_catalog, machine_catalog_roots
from laser_studio.ui.dialogs.machine_catalog import MachineCatalogDialog
from laser_studio.ui.settings.machine_params.page import MachineParamsPage


def build_machine_params_page(machine, state, dialogs, parent, *, link_layers_to_focal, focal_changed):
    """Page bound to `machine` (MachineConfig); profiles read and applied again by `state` (WindowState).
    `link_layers_to_focal()`: layers linked to the focal readjusted; `focal_changed(focal)`: focal typed. Returns
    (page, MachineProfilesController).

    Args:
        machine: MachineConfig model shown.
        state: WindowState that reads and applies the profiles.
        dialogs: dialogs of the application.
        parent: parent of the profile controller.
        link_layers_to_focal: function that readjusts the layers linked to the focal.
        focal_changed: function (focal) called when the focal is typed.

    Returns:
        The pair (MachineParamsPage, MachineProfilesController).
    """
    page = MachineParamsPage()
    machines = MachineProfilesController(
        parent,
        page.profile_combo,
        ProfileFields(
            capture=state.capture_machine_profile,
            apply=state.apply_machine_profile,
            apply_layers=state.apply_profile_layers,
            memory=state.machine_memory,
            profile_selected=state.after_machine_profile_selected,
            link_layers_to_focal=link_layers_to_focal,
        ),
        save_settings=state.save_machine_settings,
        dialogs=dialogs,
    )
    page.profile_selected.connect(machines.on_selected)
    page.new_profile_requested.connect(machines.new_profile)
    page.catalog_requested.connect(lambda: open_machine_catalog(page, machines))
    page.update_profile_requested.connect(machines.update_profile)
    page.delete_profile_requested.connect(machines.delete_profile)
    page.focal_changed.connect(focal_changed)
    page.bind_settings(machine)
    return page, machines


def open_machine_catalog(page, machines, roots=None):
    """Catalogue window (not modal, only one at a time); "Create the profile" creates a machine profile from the
    chosen model. Returns the window.

    Args:
        page: MachineParamsPage that owns the window.
        machines: MachineProfilesController that creates the profile.
        roots: catalogue folders, None for the standard ones.

    Returns:
        The catalogue window.
    """
    dialog = getattr(page, "_catalog_dialog", None)
    if dialog is not None and not sip.isdeleted(dialog):
        dialog.raise_()
        dialog.activateWindow()
        return dialog
    models = load_machine_catalog(machine_catalog_roots() if roots is None else roots)
    dialog = MachineCatalogDialog(models, page.window())

    def create():
        model = dialog.chosen()
        if model is not None:
            machines.new_profile_from_catalog(model)

    dialog.accepted.connect(create)
    page._catalog_dialog = dialog
    dialog.show()
    return dialog
