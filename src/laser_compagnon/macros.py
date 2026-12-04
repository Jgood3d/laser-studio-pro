"""Macros enregistrées sur le Compagnon (data_dir/macros.yaml), au même format que celles de Laser Studio
(laser_common.grbl.macros) : la page web et l'appli mobile les lancent d'un clic."""
import os
import threading

from laser_common.files import atomic_write_text
from laser_common.grbl.macros import FILE_NAME, MacroError, dump_macros, load_macros, macro_from_dict, macro_to_dict
from laser_compagnon.machines import MachineError


class MacroStore:
    def __init__(self, data_dir):
        self.path = os.path.join(data_dir, FILE_NAME)
        os.makedirs(data_dir, mode=0o700, exist_ok=True)
        self._lock = threading.Lock()

    def macros(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                return load_macros(f.read())
        except FileNotFoundError:
            return []

    def listing(self):
        """Macros pour l'API : leur rang (identifiant), leurs champs, et si elles allument le laser."""
        return [{"id": index, **macro_to_dict(macro), "fires_laser": macro.fires_laser}
                for index, macro in enumerate(self.macros())]

    def get(self, index):
        macros = self.macros()
        if not 0 <= index < len(macros):
            raise MachineError("macro_not_found", f"macro inconnue : {index}", 404)
        return macros[index]

    def replace(self, entries):
        """Remplace toute la liste (comme l'éditeur de Laser Studio) ; MachineError si une macro est invalide."""
        try:
            macros = [macro_from_dict(entry, index) for index, entry in enumerate(entries, 1)]
        except MacroError as e:
            raise MachineError("invalid_macro", f"macro invalide ({e.code}, {e.info})", 400) from e
        with self._lock:
            atomic_write_text(self.path, dump_macros(macros))
        return self.listing()
