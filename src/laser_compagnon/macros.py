"""Macros saved on the Compagnon (data_dir/macros.yaml), in the same format as those of Laser Studio
(laser_common.grbl.macros): the web page and the mobile app run them with one click.
"""
import os
import threading

from laser_common.files import atomic_write_text
from laser_common.grbl.macros import FILE_NAME, MacroError, dump_macros, load_macros, macro_from_dict, macro_to_dict
from laser_compagnon.machines import MachineError


class MacroStore:
    """The macros saved on the Compagnon."""

    def __init__(self, data_dir):
        self.path = os.path.join(data_dir, FILE_NAME)
        os.makedirs(data_dir, mode=0o700, exist_ok=True)
        self._lock = threading.Lock()

    def macros(self):
        """Saved macros ([] without file).

        Returns:
            The list of macros, empty without file.
        """
        try:
            with open(self.path, encoding="utf-8") as f:
                return load_macros(f.read())
        except FileNotFoundError:
            return []

    def listing(self):
        """Macros for the API: their index (identifier), their fields, and whether they turn on the laser.

        Returns:
            The list of dictionaries with "id" (index), the fields of the macro and "fires_laser".
        """
        return [{"id": index, **macro_to_dict(macro), "fires_laser": macro.fires_laser}
                for index, macro in enumerate(self.macros())]

    def get(self, index):
        """Macro of this index.

        Args:
            index: position in the list, from 0.

        Returns:
            The macro.

        Raises:
            MachineError: no macro at this index.
        """
        macros = self.macros()
        if not 0 <= index < len(macros):
            raise MachineError("macro_not_found", f"macro inconnue : {index}", 404)
        return macros[index]

    def replace(self, entries):
        """Replace the whole list (like the editor of Laser Studio); MachineError if a macro is invalid.

        Args:
            entries: list of dictionaries of the macros, the complete new list.

        Returns:
            The new `listing()`.

        Raises:
            MachineError: a macro is invalid.
        """
        try:
            macros = [macro_from_dict(entry, index) for index, entry in enumerate(entries, 1)]
        except MacroError as e:
            raise MachineError("invalid_macro", f"macro invalide ({e.code}, {e.info})", 400) from e
        with self._lock:
            atomic_write_text(self.path, dump_macros(macros))
        return self.listing()
