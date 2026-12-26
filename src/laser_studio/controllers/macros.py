"""Macros of the user: send them to the engraver and edit them.

    macros = MacroController(model, engraver, dialogs, profile_name=machines.current_name,
                             edit=lambda macros, profiles, read, write: MacroEditorDialog(...).run())
    panel.macro_requested.connect(macros.run)

A macro is sent through EngraverController.send_direct (like zero or return to zero), only if the engraver state
allows it (models/machine_state.py: ready, no job, no homing, no alarm). A macro which switches the laser on is
always confirmed (No by default); the others only if the "Confirmer" (confirm) box is ticked.
"""
from laser_common.grbl.macros import MacroError, dump_macros, load_macros
from laser_studio.i18n import tr
from laser_studio.i18n.errors import generator_error_text
from laser_studio.models import machine_state as ms


def macro_error_text(error):
    """Translated message of a MacroError (key `macros.err.<code>`).

    Args:
        error: macro error.

    Returns:
        The message.
    """
    return generator_error_text("macros", error)


class MacroController:
    """`model`: MacrosModel; `engraver`: EngraverController; `dialogs`: UserDialogs. `profile_name()`: displayed
    machine profile; `profiles()`: names of the profiles (filter of the macros). The editor is the "Macros" page
    of the Settings window: it is filled by editor_args() and its validated list goes through save().
    """

    def __init__(self, model, engraver, dialogs, *, profile_name=lambda: None, profiles=list):
        self.model = model
        self.engraver = engraver
        self.dialogs = dialogs
        self._profile_name = profile_name
        self._profiles = profiles

    def visible(self):
        """(rank, macro) of the macros of the displayed machine profile.

        Returns:
            The pairs (rank, macro).
        """
        return self.model.visible_for(self._profile_name())

    def run(self, index):
        """Send the macro of rank `index` (rank in the complete list).

        Args:
            index: rank in the complete list.

        Returns:
            True if the macro was sent.
        """
        if not 0 <= index < len(self.model.macros):
            return False
        macro = self.model.macros[index]
        if not self.engraver.allowed(ms.MACRO, "laser.connect_via_usb"):
            return False
        gcode = "\n".join(macro.gcode)
        if macro.fires_laser:
            if not self.dialogs.confirm_default_no(tr("macros.title"),
                                                   tr("macros.confirm_laser").format(name=macro.name, gcode=gcode)):
                return False
        elif macro.confirm and not self.dialogs.confirm(
                tr("macros.title"), tr("macros.confirm").format(name=macro.name, gcode=gcode)):
            return False
        self.engraver.send_direct(list(macro.gcode))
        return True

    # -- modifier

    def editor_args(self):
        """(macros, profiles, read_file, write_file) to fill the editor; first warns if the macros file was
        unreadable (it is only replaced on saving).

        Returns:
            The tuple (macros, profiles, read_file, write_file).
        """
        if self.model.load_error is not None:
            self.dialogs.warning(tr("macros.title"), tr("macros.load_error").format(
                path=self.model.path, error=macro_error_text(self.model.load_error)))
        return list(self.model.macros), list(self._profiles()), self.read_file, self.write_file

    def save(self, macros):
        """The list validated in the editor replaces the old one and is saved; False on failure.

        Args:
            macros: new list of macros.

        Returns:
            True on success.
        """
        try:
            self.model.set_macros(macros)
        except OSError as error:
            self.dialogs.error(tr("macros.title"), tr("macros.save_error").format(path=self.model.path, error=error))
            return False
        return True

    @staticmethod
    def read_file(path):
        """Macros of a file to import; raises MacroError (message by macro_error_text) or OSError.

        Args:
            path: file to read.

        Returns:
            The macros of the file.
        """
        with open(path, encoding="utf-8") as f:
            return load_macros(f.read())

    @staticmethod
    def write_file(path, macros):
        """Export `macros` to `path` (OSError on failure).

        Args:
            path: file to write.
            macros: macros to export.
        """
        with open(path, "w", encoding="utf-8") as f:
            f.write(dump_macros(macros))


__all__ = ["MacroController", "MacroError", "macro_error_text"]
