"""State of the window which is saved and restored: machine settings at startup and closing, fields of a machine
profile, state of a project, and automatic copy of the layers into the chosen material.

    state = WindowState(window)
    project = ProjectController(window, capture=state.capture_project,
                                restore=state.restore_project, ...)
    state.load_machine_settings()

WindowState reads and applies again the fields of the window; its methods are passed as functions to the
controllers which decide when to save (MachineProfilesController, ProjectController, MaterialsController).
"""
import copy
from contextlib import contextmanager

import numpy as np
from PyQt6.QtCore import QObject
from PyQt6.QtWidgets import QAbstractSpinBox, QLineEdit

from laser_studio.controllers.image_object_actions import legacy_image_object
from laser_studio.controllers.layer_memory import apply_saved_layers
from laser_studio.controllers.materials import (DEFAULT_MATERIALS_DB, apply_material_to_layers,
                                                capture_material_layers)
from laser_studio.core.preferences import machine_preferences
from laser_studio.models.image_settings import project_values


class WindowState(QObject):
    """Savable state of the window `window`, which is its assembly point: models, controllers and fields are read
    there at each use (some are built after WindowState).
    """

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        # > 0: layer changes are not copied into the chosen material (machine
        # profile, project or material being applied, see store_layers_in_material).
        self._material_autosave_pause = 0

    # -- Chosen material: current settings, automatic copy of the layers

    def job_settings(self):
        """Current settings, in the format of a material (see MaterialsController): those of each layer, and the old
        values of image engraving and SVG cutting.

        Returns:
            Dictionary with sp_e, pw_e, sp_c, pw_c, pass_c and "layers".
        """
        w = self.window
        return {
            "sp_e": w.job.engrave_speed,
            "pw_e": w.job.engrave_power,
            "sp_c": w.job.cut_speed,
            "pw_c": w.job.cut_power,
            "pass_c": w.job.cut_passes,
            "layers": capture_material_layers(w.layer_manager),
        }

    def apply_job_settings(self, material, layers=True):
        """Apply a material: cut of the former SVG mode, then (layers=True) the settings of the layers. Image
        engraving has no separate setting any more: it follows the engraving layer (an old material sp_e / pw_e
        is taken into this layer, see complete_material). layers=False: machine profile which has just restored
        its own layers, not to be overwritten. The table, canvas and profile follow the layers model.

        Args:
            material: material dictionary as returned by job_settings().
            layers: False to leave the current layers, already restored from a machine profile.
        """
        w = self.window
        w.job.set_cut_settings(material["sp_c"], material["pw_c"], material["pass_c"])
        if layers:
            with self.material_autosave_paused():
                apply_material_to_layers(w.layer_manager, material)

    @contextmanager
    def material_autosave_paused(self):
        """During the block, layer changes are not copied into the chosen material: they come from a machine
        profile, a project or the material itself.

        Yields:
            Nothing, the autosave is suspended inside the block.
        """
        self._material_autosave_pause += 1
        try:
            yield
        finally:
            self._material_autosave_pause -= 1

    def store_layers_in_material(self):
        """A layer changed: the chosen material takes the current settings (once startup is finished, and outside
        the loading of a profile, project or material).
        """
        w = self.window
        if self._material_autosave_pause or not w.machines.persist_ready:
            return
        w.materials.store_current_settings()

    # -- Machine settings: startup and closing

    def save_machine_settings(self):
        """Remember the machine settings (profiles, dimensions, image resolution) to find them again at the next
        launch, without reloading a project. The layers are stored in the profile of the active machine.
        """
        w = self.window
        prefs = machine_preferences()
        for key, value in w.machine.to_preferences().items():
            prefs.set(key, value)
        w.machines.store_memory()
        prefs.set("machine_profiles_json", w.machines.to_json())
        name = w.machines.current_name()
        if name is not None:
            prefs.set("last_machine_profile", name)

    def load_machine_settings(self):
        """Restore at startup the settings remembered by save_machine_settings."""
        w = self.window
        prefs = machine_preferences()
        w.machine.load_preferences(prefs.get)
        # As on each profile validation: the layers follow the focal
        # length from startup.
        w.layers_tab.link_all_to_focal()

        w.machines.load(
            prefs.get("machine_profiles_json", ""),
            prefs.get("last_machine_profile"),
            {"name": "Machine par défaut", "w": w.machine.bed_w,
             "h": w.machine.bed_h},
        )

        # Default resolution of images (test matrix, relief, image without its own resolution): that of the
        # focal of the laser.
        w.placement.follow_focal(w.machine.focal)
        # Only from here on is a layer change stored.
        w.machines.persist_ready = True

    # -- Machine profiles: fields of the window (see ProfileFields)

    def capture_machine_profile(self):
        """Fields of a machine profile: Engraver settings and GRBL Configuration pages, job position, materials (a
        copy, so that modifying those of one profile does not affect the others) and layers.

        Returns:
            Dictionary of the model fields, "materials_db", "material" ("" if none) and "layers".
        """
        w = self.window
        return {
            **{key: value for model in self._profile_models() for key, value in model.to_profile().items()},
            "materials_db": dict(w.materials.materials),
            "material": w.materials.model.current or "",
            "layers": w.layer_manager.persistent_list(),
        }

    def apply_machine_profile(self, profile):
        """Apply again the fields of a profile (layers apart).

        Args:
            profile: dictionary written by capture_machine_profile(), its layers being applied elsewhere.
        """
        w = self.window
        with self.material_autosave_paused():
            for model in self._profile_models():
                model.apply_profile(profile)
            # Materials specific to this machine (fallback on the default base for a profile
            # saved before this link), and material chosen on its last use
            # (selected without being applied).
            w.materials.model.set_materials(
                dict(profile.get("materials_db", DEFAULT_MATERIALS_DB)),
                current=profile.get("material"))
            # Layers: those stored in the profile, already applied; the material does not overwrite them.
            material = w.materials.model.current_material()
            if material is not None:
                self.apply_job_settings(material, layers=False)

    def _profile_models(self):
        """Models saved in a machine profile, each with to_profile / apply_profile: engraver, job origin, GRBL
        configuration.

        Returns:
            The tuple (machine, placement, grbl).
        """
        w = self.window
        return (w.machine, w.placement, w.grbl)

    def machine_memory(self):
        """Continuously remembered in the active profile: layers, materials (with the settings of their layers) and
        chosen material, mechanical settings (offset of the return lines, overscan, homing).

        Returns:
            Dictionary of "layers", "materials_db", "material" and the mechanical settings.
        """
        w = self.window
        return {"layers": w.layer_manager.persistent_list(),
                "materials_db": dict(w.materials.materials),
                "material": w.materials.model.current or "",
                **w.grbl.mechanical_values()}

    def apply_profile_layers(self, saved_layers, full=False):
        """Apply the remembered layers again (see apply_saved_layers), then update the Layers tab.

        Args:
            saved_layers: layers remembered by the profile.
            full: True to replace the whole list of layers, False to only take back their settings.
        """
        w = self.window
        with self.material_autosave_paused():
            if not apply_saved_layers(w.layer_manager, saved_layers, full):
                return
            # Layers linked to the focal length follow that of THIS machine.
            w.layers_tab.link_all_to_focal()

    def after_machine_profile_selected(self):
        """After a profile change: the default resolution of images follows the focal (even if it did not change, or
        if the profile has none), and the quality of the layers is recomputed.
        """
        w = self.window
        w.placement.follow_focal(w.machine.focal)
        with self.material_autosave_paused():
            w.layers_tab.refresh_focal_quality()

    # -- Project: state of the window

    def capture_project(self, deferred=False):
        """State of the project (for ProjectController): placement, machine, engraving and cutting, materials,
        layers, vector objects (images included). No separate image any more: None. `deferred`: to be formatted
        in another thread (laser_common.files.background_json), nothing is shared with the window.

        Args:
            deferred: True if the data will be written by another thread, so it is copied.

        Returns:
            The pair (project dictionary, None), the second being the former separate image.
        """
        w = self.window
        # Each model gives its part (to_project).
        data = {key: value for model in self._project_models() for key, value in model.to_project().items()}
        data.update({
            "materials_db": copy.deepcopy(w.materials.materials) if deferred else w.materials.materials,
            "material": w.materials.model.current or "",
            "raw_image_b64": None,  # filled by ProjectController
            "layers": w.layer_manager.to_list(),
            "vector_objects": w.vector_document.serialize(deferred),
            "vector_plates": w.vector_document.serialize_plates(deferred),
            "vector_guides": [list(guide) for guide in w.vector_document.guides],
            "vector_parameters": dict(w.vector_document.parameters),
        })
        return data, None

    def _project_models(self):
        """Models saved in a project, each with to_project / load_project."""
        w = self.window
        return (w.placement, w.machine, w.sheet, w.grbl, w.job, w.relief.settings)

    def restore_project(self, data, image):
        """Apply an opened project again (see _restore_project_state), without copying its layers into the chosen
        material. Unreadable project: the previous settings are put back and the error goes up; the drawing,
        replaced last and at once, has not moved.

        Args:
            data: project dictionary.
            image: PIL image of an old project, or None.
        """
        w = self.window
        before = {key: value for model in self._project_models() for key, value in model.to_project().items()}
        before.update(layers=w.layer_manager.to_list(), vector_guides=list(w.vector_document.guides),
                      vector_parameters=dict(w.vector_document.parameters))
        materials, current = w.materials.materials, w.materials.model.current
        with self.material_autosave_paused():
            try:
                self._restore_project_state(data, image)
            except Exception:
                self._restore_settings(before)
                w.materials.model.set_materials(materials, current=current)
                raise
        w.vector_document.clear_history()
        w.job.clear()

    def finish_edits(self):
        """Validate the input in progress (text typed on the canvas, project name, field): it counts in the project."""
        w = self.window
        w.vector_canvas.text_typing.commit()
        field = w.focusWidget()
        if isinstance(field, (QLineEdit, QAbstractSpinBox)):
            field.clearFocus()

    def clear_project(self):
        """"Nouveau" (new): no more drawing, guides, sketch parameters, history nor G-Code; job offsets to zero,
        anchor point of the machine profile. The machine, layers, materials and relief settings remain. A running
        engraving goes on: its G-Code has already been sent.
        """
        w = self.window
        document = w.vector_document
        w.vector_editor.choose_draw_tool(None)
        w.vector_canvas.nodes.exit()
        document.load([])
        document.set_guides([])
        document.set_parameters({})
        document.clear_history()
        w.placement.reset_position(w.machines.current_profile())
        w.job.clear()

    def _restore_project_state(self, data, image):
        """Apply an opened project again (see capture_project). Missing keys (old projects) take their default
        value.

        Args:
            data: project dictionary, missing keys taking their default.
            image: PIL image of an old project, turned into a canvas object, or None.
        """
        w = self.window
        self._restore_settings(data)
        legacy = None
        if image is not None:
            # Old project: the image of the "Graver une image" (engrave an image) tab, removed, becomes a canvas image.
            gray = np.asarray(image.convert("L"), dtype=np.uint8)
            legacy = legacy_image_object(
                gray, w.job.image_frame_vector(), project_values(data), w.placement.lines_mm,
                w.layer_manager.layer_for_role("engrave").id)
        w.vector_document.load(data.get("vector_objects"), data.get("vector_plates"))
        if legacy is not None:
            w.vector_canvas.add_object(legacy)

    def _restore_settings(self, data):
        """Everything a project contains, except the objects of the drawing."""
        w = self.window
        # Each model reads its part back (load_project); an absent key (old project) takes its default
        # value. Layers are reloaded further down: they prevail on the image engraving.
        for model in self._project_models():
            model.load_project(data)

        # Material of the chosen project (without being applied: the project layers prevail); an old project without
        # material keeps the current choice if it has this profile.
        if "materials_db" in data:
            w.materials.model.set_materials(data["materials_db"], current=data.get("material"))

        if "layers" in data:
            w.layer_manager.load_list(data["layers"])
        w.vector_document.set_guides(data.get("vector_guides"))
        w.vector_document.set_parameters(data.get("vector_parameters"))
