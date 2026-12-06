"""Outils de l'éditeur vectoriel (boîte, puzzle, boules de Noël, porte-clés, dessous de verre, guirlande…) et
gabarit de placement. Les outils sont des plugins (laser_studio_plugins/tools/, voir plugin_api.py) : ils
partagent une fenêtre (EditorForms.generators), avec la page « Bibliothèque » ; le gabarit a la sienne.
Le contrôleur prépare le ToolContext, demande à l'outil les arguments de sa fenêtre puis lui fait fabriquer
ses pièces ; il garde les derniers réglages de chaque outil.

    generators = GeneratorsController(editor, layout, forms, image_frame=..., busy=busy_cursor)
    actions.generator_requested.connect(generators.open_generators)        # « box », « puzzle »…
"""
from contextlib import nullcontext

from laser_studio.i18n import tr
from laser_studio.i18n.errors import generator_error_text
from laser_studio.plugin_api import ToolContext
from laser_studio.plugin_loader import tool_plugin, tool_plugins
from laser_studio.vector import jig as jig_geometry
from laser_studio.vector import serial_duplicate as serial_dup
from laser_studio.vector.importers import jig_to_objects
from laser_studio.vector.serial_apply import object_bounds


class GeneratorsController:
    """`editor` : VectorEditorController (calques, machine, messages, sélection, ajout des objets) ;
    `layout` : LayoutController (taille de feuille, imbrication) ; `forms` : EditorForms. État de l'interface lu
    à chaque usage : `image_frame()` (x, y, largeur, hauteur) en mm de l'image à graver, pour caler le puzzle, ou
    None ; `busy()` : curseur d'attente pendant un calcul long ; `job_offset()` / `set_job_offset(x, y)` :
    « Position du job » (porte-clés, dessous de verre)."""

    def __init__(self, editor, layout, forms, image_frame=lambda: None, busy=nullcontext, library=None,
                 place_image=None, job_offset=None, set_job_offset=None):
        self.editor = editor
        self.layers = editor.layers
        self.machine = editor.machine
        self.dialogs = editor.dialogs
        self.layout = layout
        self.forms = forms
        self._image_frame = image_frame
        self._place_image = place_image      # porte-clés raster : (chemin, recadrage, l, h) -> cadre de l'image
        self._job_offset = job_offset        # () -> (X, Y) de « Position du job », en mm
        self._set_job_offset = set_job_offset  # (X, Y) -> change « Position du job »
        self._busy = busy
        self.library = library               # LibraryController : page « Bibliothèque » (None : sans)
        self.settings = {}                   # derniers réglages de chaque outil, par clé, repris à l'ouverture
        self.jig_settings = None
        self.last_generator = None           # la fenêtre rouvre sur le dernier utilisé (d'abord le premier outil)

    def commands(self):
        """Commandes de l'onglet (VectorEditorTab.command) que ce contrôleur traite."""
        return {"generators": self.open_generators, "jig": self.open_jig_generator,
                **{kind: (lambda kind=kind: self.open_generators(kind))
                   for kind in ("library", *(tool.key for tool in tool_plugins()))}}

    def context(self):
        """Ce que l'application prête aux outils (plugin_api.ToolContext), avec l'état actuel de l'interface."""
        return ToolContext(self.editor, self.layout, busy=self._busy, image_frame=self._image_frame,
                           job_offset=self._job_offset, set_job_offset=self._set_job_offset)

    def open_generators(self, kind=None):
        """Fenêtre des générateurs, ouverte sur `kind` (« library » ou la clé d'un outil ; par défaut le dernier
        utilisé) ; l'outil validé fabrique ses pièces (ou le modèle de la bibliothèque) et les ajoute à
        l'éditeur."""
        if not self.editor.require_layers():
            return
        ctx = self.context()
        requests = {tool.key: tool.request(ctx, self.settings.get(tool.key)) for tool in tool_plugins()}
        library = self.library.generator_request() if self.library is not None else None
        if library is not None:
            requests["library"] = library
        elif kind == "library":
            self.dialogs.info(tr("library.title"), tr("library.empty"))
            return
        start = kind or self.last_generator or next((tool.key for tool in tool_plugins()), "library")
        picked = self.forms.generators(start, requests)
        if picked is None:
            return
        kind, choice = picked
        self.last_generator = kind
        if kind == "library":
            self.library.import_choice(choice)
            return
        self.settings[kind] = choice.settings
        tool_plugin(kind).build(ctx, choice)

    def open_jig_generator(self):
        """Gabarit de placement : une plaque à découper avec une poche par objet (dimensions de la sélection, plus
        un jeu), pour poser les porte-clés, décapsuleurs, stylos... toujours au même endroit avant de les graver.
        Avec les mêmes colonnes et espacements que « Dupliquer en série », chaque exemplaire tombe dans sa poche."""
        if not self.editor.require_layers():
            return
        objects = self.editor.selected_objects()
        box = serial_dup.union_bounds([object_bounds(o) for o in objects]) if objects else None
        choice = self.forms.jig(self.layers.layers, (box[2] - box[0]) if box else 0.0,
                                (box[3] - box[1]) if box else 0.0, box is not None,
                                self.machine.bed_w, self.machine.bed_h, self.jig_settings)
        if choice is None:
            return
        self.jig_settings = choice.settings
        try:
            jig = jig_geometry.build_jig(choice.params)
        except jig_geometry.JigError as e:
            self.dialogs.warning(tr("jig.title"), generator_error_text("jig", e, generic_key=f"jig.err.{e.code}"))
            return
        mode = choice.position_mode
        if mode == "around" and box:
            origin_x, origin_y = jig_geometry.plate_origin_around(jig, box[0], box[1])
        elif mode == "beside" and box:
            origin_x, origin_y = box[2] + 10.0, box[1]
        else:
            origin_x, origin_y = choice.position_xy
        new_objects = jig_to_objects(jig, choice.cut_layer, origin_x, origin_y, choice.with_base)
        self.editor.add_objects(new_objects, show=False)
        message = tr("jig.done").format(count=jig.count, pw=f"{jig.pocket_w:.1f}", ph=f"{jig.pocket_h:.1f}",
                                        w=f"{jig.plate_w:.1f}", h=f"{jig.plate_h:.1f}")
        total_w = jig.plate_w * (2 if choice.with_base else 1) + (10.0 if choice.with_base else 0.0)
        if (origin_x < 0 or origin_y < 0 or origin_x + total_w > self.machine.bed_w
                or origin_y + jig.plate_h > self.machine.bed_h):
            message += "\n\n" + tr("jig.out_of_bed").format(bed_w=f"{self.machine.bed_w:.0f}",
                                                           bed_h=f"{self.machine.bed_h:.0f}")
        self.dialogs.info(tr("jig.title"), message)
