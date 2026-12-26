"""Model of the material profiles: each material is a list of layer settings ("layers" key), plus the old values of
image engraving and SVG cutting (sp_e, pw_e, sp_c, pw_c, pass_c).

The chosen material (`current`) follows the layers: each layer change is immediately saved in it by the window
(store), there is no "Enregistrer" (save) button any more.
"""
import copy

from PyQt6.QtCore import QObject, pyqtSignal

from laser_common.grbl.journal import exchange_logger
from laser_studio.core.debug_log import LOGGER_NAME
from laser_studio.i18n import tr

log = exchange_logger(f"{LOGGER_NAME}.modeles")


def _layers_diff(old, new):
    """Readable summary of the layer settings that differ between two materials (for the log)."""
    def key(entry):
        return entry.get("role") or entry.get("id") or entry.get("name")
    before = {key(e): e for e in (old or {}).get("layers") or []}
    parts = []
    for entry in (new or {}).get("layers") or []:
        prev = before.get(key(entry), {})
        diffs = [f"{k} {prev.get(k)!r} -> {v!r}" for k, v in entry.items()
                 if k not in ("role", "id", "name") and prev.get(k) != v]
        if diffs:
            parts.append(f"{entry.get('name') or key(entry)} : {', '.join(diffs)}")
    return " ; ".join(parts)


# Supplied profiles: their saved name (in French) -> the key of their name displayed in the chosen language.
BUILTIN_LABELS = {
    "Personnalisé": "material.builtin.custom",
    "Contreplaqué 3mm": "material.builtin.plywood_3mm",
    "MDF 4mm": "material.builtin.mdf_4mm",
    "Acrylique 3mm": "material.builtin.acrylic_3mm",
    "Ardoise / Carrelage": "material.builtin.slate_tile",
    "Cuir 2mm": "material.builtin.leather_2mm",
}


def material_label(name):
    """Displayed name of material `name`: translated for a supplied profile, as is for a user profile.

    Args:
        name: material name.

    Returns:
        The displayed name.
    """
    return tr(BUILTIN_LABELS[name]) if name in BUILTIN_LABELS else name


class MaterialsModel(QObject):
    """List of materials (name -> settings) and chosen material.

    Signals, emitted after the change:
    - materials_reset(): list entirely replaced (machine profile, project, import);
    - material_added(name), material_removed(name), material_changed(name);
    - current_changed(name): another material chosen;
    - changed(): after each of the previous signals.

    `complete`: function that completes a material (the three base layers, see
    controllers.materials.complete_material).
    """

    materials_reset = pyqtSignal()
    material_added = pyqtSignal(str)
    material_removed = pyqtSignal(str)
    material_changed = pyqtSignal(str)
    current_changed = pyqtSignal(str)
    changed = pyqtSignal()

    def __init__(self, materials=None, complete=None, parent=None):
        super().__init__(parent)
        self._complete = complete or (lambda m: dict(m))
        self.materials = {}
        self.current = None
        if materials:
            self.set_materials(materials)

    # -- reading

    def names(self):
        """Names of the materials, in order.

        Returns:
            The list of names.
        """
        return list(self.materials.keys())

    def get(self, name):
        """Settings of material `name`, or None.

        Args:
            name: material name.

        Returns:
            The settings, or None.
        """
        return self.materials.get(name)

    def current_material(self):
        """Settings of the chosen material, or None.

        Returns:
            The settings, or None.
        """
        return self.materials.get(self.current)

    def to_dict(self):
        """Copy of the list (to save it in a profile, a project).

        Returns:
            A deep copy.
        """
        return copy.deepcopy(self.materials)

    # -- modification

    def set_materials(self, materials, current=None):
        """Replace the whole list. The chosen material becomes `current` if it exists, otherwise the previous one if
        it still exists, otherwise the first.

        Args:
            materials: {name: settings}, or None.
            current: material to choose, or None.
        """
        self.materials = {name: self._complete(m) for name, m in (materials or {}).items()
                          if isinstance(m, dict)}
        wanted = current if current in self.materials else self.current
        self.current = wanted if wanted in self.materials else next(iter(self.materials), None)
        log.info("Matériaux : liste rechargée (%d matériaux), matériau choisi : %s",
                 len(self.materials), self.current)
        self.materials_reset.emit()
        self.changed.emit()

    def select(self, name):
        """Choose material `name`. Return True if it changed.

        Args:
            name: material name.

        Returns:
            True if the choice changed.
        """
        if name not in self.materials or name == self.current:
            return False
        old, self.current = self.current, name
        log.info("Matériaux : matériau choisi %r -> %r", old, name)
        self.current_changed.emit(name)
        self.changed.emit()
        return True

    def store(self, name, material):
        """Save `material` under `name`: added if it does not exist, replaced otherwise. Return True if something
        changed.

        Args:
            name: material name.
            material: its settings.

        Returns:
            True if something changed.
        """
        material = self._complete(material)
        old = self.materials.get(name)
        if old == material:
            return False
        self.materials[name] = material
        if old is None:
            log.info("Matériaux : ajout de %r", name)
            self.material_added.emit(name)
        else:
            log.info("Matériaux : %r mis à jour : %s", name, _layers_diff(old, material) or "réglages")
            self.material_changed.emit(name)
        self.changed.emit()
        return True

    def remove(self, name):
        """Delete material `name`; False if it does not exist.

        Args:
            name: material name.

        Returns:
            True if deleted.
        """
        if name not in self.materials:
            return False
        del self.materials[name]
        log.info("Matériaux : suppression de %r", name)
        if self.current == name:
            self.current = next(iter(self.materials), None)
        self.material_removed.emit(name)
        self.changed.emit()
        return True
