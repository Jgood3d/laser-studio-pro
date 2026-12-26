"""Macros of the user connected to the job actions panel, to the engraver and to the machine profiles.

macros = build_macros(panel.job_actions_panel, engraver, machines, dialogs, parent=window,
                      manage=lambda: window_controller.show_settings_window("macros"))
page = MacrosPage(lambda: MacroEditorDialog(*macros.editor_args()), macros.save)   # Settings window
"""
from laser_studio.controllers.macros import MacroController
from laser_studio.models.macros import MacrosModel


def build_macros(job_actions, engraver, machines, dialogs, *, parent, manage=lambda: None, model=None):
    """`job_actions`: JobActionsPanel (buttons of the macros); `engraver`: EngraverController (sending, engraver
    state); `machines`: MachineProfilesController (displayed profile, to filter the macros). `manage()`: opens
    the editor ("Macros" page of the Settings). `model`: MacrosModel (by default, macros.yaml of the user).

    Args:
        job_actions: JobActionsPanel that shows the macro buttons.
        engraver: EngraverController that sends the macros.
        machines: MachineProfilesController giving the displayed profile.
        dialogs: dialogs of the application.
        parent: parent object of the default model.
        manage: function that opens the macro editor.
        model: MacrosModel, None for the one stored in macros.yaml.

    Returns:
        The MacroController.
    """
    model = model if model is not None else MacrosModel(parent=parent)
    controller = MacroController(
        model, engraver, dialogs, profile_name=machines.current_name, profiles=machines.names)

    def refresh():
        job_actions.set_macros([(index, macro.name, macro.tooltip, macro.fires_laser)
                                for index, macro in controller.visible()])

    job_actions.macro_requested.connect(controller.run)
    job_actions.manage_macros_requested.connect(manage)
    model.changed.connect(refresh)
    machines.add_listener(refresh)
    refresh()
    return controller
